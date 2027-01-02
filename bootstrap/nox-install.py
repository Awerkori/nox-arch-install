#!/usr/bin/env python3
"""Interactive Obsidian Purple TUI & guided installer for Project Nox on the Arch Linux ISO.

Collects target disk, explicit wipe confirmation, user credentials, and optional system
customizations (hostname, locale, keyboard layout, timezone, CPU profile, and verified
Limine bootloader), runs network/mirror pre-diagnostics, and streams real-time stage
progress without inventing fake percentages.
"""

from __future__ import annotations

import argparse
import base64
import curses
import getpass
import hashlib
import hmac
import http.client
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

NOX_RELEASE_VERSION = "v1.2.1"
OFFICIAL_CONFIG_COMMIT = "c8aa306c99a1ae7d99521d8f875cd879c319414f"
DEFAULT_CONFIG_URL = (
    f"https://raw.githubusercontent.com/Awerkori/nox-arch-install/{OFFICIAL_CONFIG_COMMIT}/user_configuration.json"
)
OFFICIAL_CONFIG_SHA256 = "37cdd277c4adc693c5575992f6f1c62aadabc7c093dc6cf740c3d2dc7281f86e"
OFFICIAL_PAYLOAD_URL = (
    "https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/nox-archinstall-payload-v1.2.1.tar.gz"
)
OFFICIAL_PAYLOAD_SHA256 = "1824450b6f27b400d7b282ff47201426874d1712310be2681959f3c5d3527a32"

LEGACY_RC_TAG = "v1.0.0-rc10"
LEGACY_RC_PREFIX = "v1.0.0-rc"
HOMOLOGATED_ARCHINSTALL_SERIES = "4.5"
REQUIRED_ARCHINSTALL_FLAGS = ("--silent", "--config", "--creds", "--skip-version-check", "--skip-wifi-check")
MIN_DISK_BYTES = 20 * 1024 * 1024 * 1024  # 20 GiB safety floor
ESP_SIZE_MIB = 4096
ESP_START_MIB = 1
BTRFS_START_MIB = ESP_START_MIB + ESP_SIZE_MIB

SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
UNSAFE_URL_CHARS_RE = re.compile(r'[\s"\';|&$`<>\\\x00-\x1f]')
MUTABLE_BRANCH_URL_RE = re.compile(
    r"^https?://(?:raw\.githubusercontent\.com/[^/]+/[^/]+/(?:refs/heads/)?(?:main|master)/|"
    r"github\.com/[^/]+/[^/]+/(?:raw|blob)/(?:refs/heads/)?(?:main|master)/)",
    re.IGNORECASE,
)

RESERVED_USERS = {
    "root",
    "daemon",
    "bin",
    "sys",
    "sync",
    "games",
    "man",
    "lp",
    "mail",
    "news",
    "uucp",
    "proxy",
    "www-data",
    "backup",
    "list",
    "irc",
    "gnats",
    "nobody",
    "systemd-network",
    "systemd-resolve",
    "systemd-timesync",
    "systemd-oom",
    "messagebus",
    "dbus",
    "greeter",
    "noxbuild",
}
USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
HOSTNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$")
LOCALE_RE = re.compile(r"^[a-z]{2,3}_[A-Z]{2}\.UTF-8$")
TIMEZONE_RE = re.compile(r"^[A-Za-z_+-]+(?:/[A-Za-z0-9_+-]+)*$")

LOCALE_PRESETS: list[tuple[str, str]] = [
    ("en_CA.UTF-8", "Ingles (Canada) — en_CA.UTF-8 (Padrao Nox recomendado)"),
    ("en_US.UTF-8", "Ingles (Estados Unidos) — en_US.UTF-8"),
    ("pt_BR.UTF-8", "Portugues (Brasil) — pt_BR.UTF-8"),
]

KEYBOARD_PRESETS: list[dict[str, str]] = [
    {
        "id": "us-acentos",
        "label": "US Internacional com acentos e cedilha (Padrao Nox recomendado)",
        "vconsole": "us-acentos",
        "xkb_layout": "us",
        "xkb_variant": "intl",
        "xkb_options": "",
    },
    {
        "id": "br-abnt2",
        "label": "Portugues Brasil (ABNT2)",
        "vconsole": "br-abnt2",
        "xkb_layout": "br",
        "xkb_variant": "abnt2",
        "xkb_options": "",
    },
    {
        "id": "us",
        "label": "US Padrao (sem teclas mortas)",
        "vconsole": "us",
        "xkb_layout": "us",
        "xkb_variant": "",
        "xkb_options": "",
    },
]

TIMEZONE_PRESETS: list[tuple[str, str]] = [
    ("America/Sao_Paulo", "America/Sao_Paulo — Brasilia (Padrao Nox recomendado)"),
    ("America/Manaus", "America/Manaus — Amazonas"),
    ("America/Toronto", "America/Toronto — Eastern Time"),
    ("Europe/Lisbon", "Europe/Lisbon — Lisboa"),
    ("UTC", "UTC — Tempo Universal Coordenado"),
]

BOOTLOADER_OPTIONS: list[dict[str, Any]] = [
    {
        "id": "Limine",
        "label": "Limine + Snapper + Secure Boot sbctl (Padrao e Recomendado)",
        "available": True,
        "detail": "Unico caminho homologado: snapshots Btrfs no boot, tema Obsidian Purple e integridade BLAKE2b.",
    },
    {
        "id": "GRUB",
        "label": "GRUB [Indisponivel nesta versao]",
        "available": False,
        "detail": "Requer grub-btrfs + assinatura manual EFI sem paridade de enrollment (ver docs/BOOTLOADER-ROADMAP.md).",
    },
    {
        "id": "systemd-boot",
        "label": "systemd-boot [Indisponivel nesta versao]",
        "available": False,
        "detail": "Sem suporte nativo equivalente de rollback Snapper no menu de boot (ver docs/BOOTLOADER-ROADMAP.md).",
    },
]

KERNEL_OPTIONS: list[dict[str, Any]] = [
    {
        "id": "linux-cachyos",
        "label": "linux-cachyos (Kernel unico padrao — Recomendado)",
        "detail": "Kernel CachyOS principal otimizado com BORE e assinatura sbctl/Limine.",
        "available": True,
    },
    {
        "id": "linux-cachyos-lts",
        "label": "linux-cachyos-lts (Opcional adicional CachyOS LTS)",
        "detail": "Kernel CachyOS LTS extra no menu do Limine (nao instalado por padrao).",
        "available": True,
    },
    {
        "id": "linux-lts",
        "label": "linux-lts (Opcional adicional Arch LTS)",
        "detail": "Kernel LTS oficial do Arch Linux para fallback adicional no Limine.",
        "available": True,
    },
    {
        "id": "linux-zen",
        "label": "linux-zen (Opcional adicional Arch Zen)",
        "detail": "Kernel Arch Zen opcional no menu do Limine.",
        "available": True,
    },
    {
        "id": "linux-cachyos-eac",
        "label": "linux-cachyos-eac [Pos-instalacao via 'sudo eac-setup']",
        "detail": "Requer Secure Boot + TPM 2.0 + IOMMU e systemd-boot CachyOS (nao usar offline/Limine; ver docs/KERNELS-AND-EAC.md).",
        "available": False,
    },
]

BTRFS_COMPRESSION_OPTIONS: list[tuple[str, str]] = [
    ("zstd", "zstd (nivel padrao 3 — Recomendado Nox)"),
    ("zstd:1", "zstd:1 (mais rapido, menor compressao)"),
    ("zstd:6", "zstd:6 (compressao mais alta)"),
]

SWAP_MODE_OPTIONS: list[tuple[str, str]] = [
    ("auto", "Automatico (32 GiB @swap fisico / 2 GiB em VM + ZRAM — Padrao Nox)"),
    ("zram-only", "Somente ZRAM (sem swapfile @swap em disco)"),
    ("16g", "Swapfile @swap fixo de 16 GiB (+ ZRAM)"),
    ("32g", "Swapfile @swap fixo de 32 GiB (+ ZRAM)"),
]

HARDWARE_PERIPHERALS_OPTIONS: list[tuple[str, str]] = [
    ("auto", "Nox Hardware Profile (Samsung/AOC 165/100Hz + Fuxi H3 + 8BitDo U2W — Padrao)"),
    ("generic", "Generico (sem regras especificas Fuxi H3 / 8BitDo)"),
]

OPTIONAL_PACKAGE_CATEGORIES: list[dict[str, Any]] = [
    {
        "id": "browsers_comm",
        "title": "Navegadores & Comunicacao",
        "detail": "Nenhum selecionado por padrao (Firefox Pure ja vem instalado no Nox Padrao).",
        "packages": [
            {"pkg": "chromium", "desc": "Navegador Chromium (extra)", "source": "Arch extra"},
            {"pkg": "discord", "desc": "Cliente oficial Discord Desktop (opcional)", "source": "Arch extra"},
        ],
    },
    {
        "id": "gaming_stream",
        "title": "Jogos & Streaming",
        "detail": "ProtonPlus e discord-game-presence ja fazem parte do Nox; estes apps sao opcionais.",
        "packages": [
            {"pkg": "steam", "desc": "Cliente Steam (multilib)", "source": "Arch multilib"},
            {"pkg": "obs-studio", "desc": "Gravacao e transmissao de tela OBS Studio", "source": "CachyOS extra"},
            {"pkg": "mangohud", "desc": "Overlay Vulkan/OpenGL de metricas em jogos", "source": "CachyOS extra"},
            {"pkg": "gamescope", "desc": "Micro-compositor Wayland da Valve para jogos", "source": "CachyOS znver4"},
        ],
    },
    {
        "id": "peripherals_virt",
        "title": "Periféricos, Android & Flatpak",
        "detail": "Ferramentas graficas extras nao incluidas por padrao.",
        "packages": [
            {"pkg": "openrgb", "desc": "Controle grafico de iluminacao RGB", "source": "CachyOS extra"},
            {"pkg": "waydroid", "desc": "Container Android em Wayland", "source": "Arch extra"},
            {"pkg": "flatpak", "desc": "Suporte a pacotes Flatpak", "source": "CachyOS extra"},
            {"pkg": "scrcpy", "desc": "Espelhamento USB/Wi-Fi de dispositivos Android", "source": "CachyOS extra"},
        ],
    },
    {
        "id": "development",
        "title": "Desenvolvimento",
        "detail": "SDKs e ferramentas de codigo opcionais (consoles internos ficam ocultos da lista inicial).",
        "packages": [
            {"pkg": "code", "desc": "Code - OSS (editor de codigo)", "source": "Arch extra"},
            {"pkg": "jdk21-openjdk", "desc": "OpenJDK 21 Java Development Kit", "source": "CachyOS znver4"},
            {"pkg": "kotlin", "desc": "Compilador e REPL Kotlin", "source": "Arch extra"},
            {"pkg": "gradle", "desc": "Ferramenta de build Gradle", "source": "Arch extra"},
            {"pkg": "nodejs", "desc": "Runtime JavaScript Node.js", "source": "CachyOS znver4"},
            {"pkg": "npm", "desc": "Gerenciador de pacotes npm", "source": "Arch extra"},
            {"pkg": "yarn", "desc": "Gerenciador de pacotes Yarn", "source": "Arch extra"},
            {"pkg": "android-tools", "desc": "ADB e Fastboot (Android Platform Tools)", "source": "CachyOS extra"},
        ],
    },
    {
        "id": "media_office",
        "title": "Midia & Produtividade",
        "detail": "Aplicativos graficos opcionais adicionais.",
        "packages": [
            {"pkg": "vlc", "desc": "Reprodutor multimidia VLC", "source": "CachyOS extra"},
            {"pkg": "gimp", "desc": "Editor de imagens GIMP", "source": "CachyOS extra"},
            {"pkg": "libreoffice-fresh", "desc": "Suite de escritorio LibreOffice", "source": "CachyOS extra"},
        ],
    },
]

TRUSTED_OPTIONAL_PACKAGES: set[str] = {
    item["pkg"] for cat in OPTIONAL_PACKAGE_CATEGORIES for item in cat["packages"]
}
ALLOWED_OFFLINE_KERNELS: set[str] = {"linux-cachyos"}
ALLOWED_BTRFS_COMPRESSIONS: set[str] = {c for c, _ in BTRFS_COMPRESSION_OPTIONS}
ALLOWED_SWAP_MODES: set[str] = {s for s, _ in SWAP_MODE_OPTIONS}
ALLOWED_HW_PERIPHERALS: set[str] = {h for h, _ in HARDWARE_PERIPHERALS_OPTIONS}

NOX_STAGES_ORDER: list[tuple[str, str]] = [
    ("00-preflight", "Pre-verificacao de hardware e rede"),
    ("10-cachyos-repos", "Repositorios e keyring CachyOS"),
    ("20-cachyos-kernel", "Kernel linux-cachyos e Limine"),
    ("30-cachyos-settings", "Paru, otimizacoes CachyOS e sudo"),
    ("40-network", "Rede NetworkManager + iwd e BBR"),
    ("50-desktop", "Pollen Desktop (Umbriel, Luciole, Greeter) e ProtonPlus"),
    ("51-input-displays", "Teclado, idioma, monitores e Greeter"),
    ("52-audio", "Audio PipeWire, Bluetooth e Fuxi H3"),
    ("53-appearance", "Obsidian Purple, dock, launcher e fontes"),
    ("60-snapshots", "Snapshots Snapper, snap-pac e Limine"),
    ("70-memory", "ZRAM, swapfile @swap e OOMD"),
    ("80-validation", "Validacao integral do sistema"),
    ("90-first-boot", "Preparacao do primeiro boot"),
]


class SafeHTTPSRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject any HTTP redirect downgrade or unsupported scheme."""

    def __init__(self, allow_insecure_http: bool = False) -> None:
        super().__init__()
        self.allow_insecure_http = allow_insecure_http

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        parsed = urllib.parse.urlparse(newurl)
        scheme = (parsed.scheme or "").lower()
        if scheme == "http" and not self.allow_insecure_http:
            raise ValueError(f"Redirecionamento inseguro recusado (downgrade HTTPS->HTTP): {newurl}")
        if scheme not in ("https", "http") or not parsed.netloc:
            raise ValueError(f"Alvo de redirecionamento invalido ou esquema nao suportado: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class ThemePalette:
    """ANSI color helper with automatic fallback when NO_COLOR or non-TTY is active."""

    def __init__(self, use_color: bool) -> None:
        self.use_color = use_color
        self.purple = "\033[38;5;141m" if use_color else ""
        self.deep = "\033[38;5;93m" if use_color else ""
        self.gold = "\033[38;5;220m" if use_color else ""
        self.green = "\033[38;5;114m" if use_color else ""
        self.red = "\033[38;5;203m" if use_color else ""
        self.muted = "\033[38;5;246m" if use_color else ""
        self.bold = "\033[1m" if use_color else ""
        self.reset = "\033[0m" if use_color else ""

    def header(self, title: str, subtitle: str = "") -> str:
        line = "=" * 72
        out = [f"{self.deep}{line}{self.reset}"]
        out.append(f"{self.bold}{self.purple}  PROJECT NOX ARCHINSTALL {self.gold}{NOX_RELEASE_VERSION}{self.reset}  —  {self.bold}{title}{self.reset}")
        if subtitle:
            out.append(f"  {self.muted}{subtitle}{self.reset}")
        out.append(f"{self.deep}{line}{self.reset}")
        return "\n".join(out)


def supports_ansi_color() -> bool:
    if os.environ.get("NO_COLOR") is not None:
        return False
    term = os.environ.get("TERM", "")
    return sys.stdout.isatty() and term not in ("", "dumb")


def supports_curses_tui(no_tui_flag: bool = False) -> bool:
    if no_tui_flag or os.environ.get("NOX_NO_TUI") == "1":
        return False
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    term = os.environ.get("TERM", "")
    if term in ("", "dumb"):
        return False
    try:
        cols, rows = shutil.get_terminal_size((80, 24))
        return cols >= 74 and rows >= 22
    except OSError:
        return False


def verify_sha256_bytes(data: bytes, expected_sha256: str, label: str = "artefato") -> str:
    """Verify SHA-256 of raw bytes before parsing or executing content."""
    if not SHA256_RE.fullmatch(expected_sha256 or ""):
        raise ValueError(f"Formato de SHA-256 esperado invalido para {label}: {expected_sha256!r}")
    actual = hashlib.sha256(data).hexdigest()
    if not hmac.compare_digest(actual.lower(), expected_sha256.lower()):
        raise ValueError(
            f"Falha na verificacao SHA-256 de {label}: esperado={expected_sha256.lower()}, obtido={actual.lower()}"
        )
    return actual


def _fetch_url_bytes(url: str, allow_insecure_http: bool = False, timeout: int = 30) -> tuple[bytes, str]:
    """Download URL bytes over validated HTTPS with redirect protection and truncation detection."""
    if UNSAFE_URL_CHARS_RE.search(url or ""):
        raise ValueError(f"URL contem caracteres invalidos ou inseguros: {url!r}")
    parsed = urllib.parse.urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme == "http" and not allow_insecure_http:
        raise ValueError(f"URL insegura recusada (use https://): {url}")
    if scheme not in ("https", "http") or not parsed.netloc:
        raise ValueError(f"URL invalida ou esquema nao suportado: {url}")

    opener = urllib.request.build_opener(SafeHTTPSRedirectHandler(allow_insecure_http=allow_insecure_http))
    req = urllib.request.Request(url, headers={"User-Agent": f"nox-install/{NOX_RELEASE_VERSION}"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            final_url = resp.geturl() or url
            final_scheme = (urllib.parse.urlparse(final_url).scheme or "").lower()
            if final_scheme == "http" and not allow_insecure_http:
                raise ValueError(f"URL final apos redirecionamento usa HTTP inseguro: {final_url}")
            expected_len_hdr = resp.headers.get("Content-Length") if resp.headers else None
            raw_bytes = resp.read()
    except ValueError:
        raise
    except http.client.IncompleteRead as exc:
        raise RuntimeError(f"Download incompleto de {url}: {exc}") from exc
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Erro HTTP {exc.code} ao baixar {url}") from exc
    except ssl.SSLError as exc:
        raise RuntimeError(f"Erro TLS/SSL ao acessar {url}: {exc}") from exc
    except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
        raise RuntimeError(f"Falha de rede/DNS/timeout ao acessar {url}: {exc}") from exc

    if expected_len_hdr is not None:
        try:
            exp_len = int(expected_len_hdr.strip())
        except ValueError as exc:
            raise RuntimeError(f"Cabecalho Content-Length invalido em {url}: {expected_len_hdr!r}") from exc
        if len(raw_bytes) != exp_len:
            raise RuntimeError(
                f"Download truncado/incompleto de {url}: esperado={exp_len} bytes, recebido={len(raw_bytes)} bytes."
            )

    if not raw_bytes or not raw_bytes.strip():
        raise ValueError(f"Resposta vazia recebida de {url}.")
    return raw_bytes, final_url


def ensure_interactive_tty() -> None:
    """Ensure stdin reads from the interactive controlling TTY even if invoked via pipe."""
    if sys.stdin.isatty():
        return
    try:
        tty_file = open("/dev/tty", "r", encoding="utf-8")
        sys.stdin = tty_file
    except OSError as exc:
        raise RuntimeError(
            "stdin nao e um terminal interativo e /dev/tty nao esta disponivel. "
            "Baixe o instalador para um arquivo temporario antes de executar com python3."
        ) from exc


def ensure_arch_iso_environment(
    euid: int | None = None,
    efi_dir: Path = Path("/sys/firmware/efi"),
    archiso_dir: Path = Path("/run/archiso"),
) -> None:
    """Refuse execution outside the official UEFI Arch Linux live ISO environment."""
    actual_euid = os.geteuid() if euid is None else euid
    if actual_euid != 0:
        raise RuntimeError("execute o instalador como root na ISO oficial do Arch Linux.")
    if not efi_dir.is_dir():
        raise RuntimeError("sistema nao inicializado em modo UEFI.")
    if not archiso_dir.is_dir():
        raise RuntimeError(
            "este instalador deve ser executado na ISO live oficial do Arch Linux (/run/archiso)."
        )


def _lsblk_mounts_for_device(path: str) -> list[str]:
    """Query mountpoints for a block device and its partitions (fail-closed on error)."""
    res = subprocess.run(
        ["lsblk", "-nr", "-o", "MOUNTPOINT", path],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"Falha ao consultar lsblk MOUNTPOINT para '{path}' (exit={res.returncode}): {res.stderr.strip()}"
        )
    return sorted({m.strip() for m in res.stdout.splitlines() if m.strip()})


def list_candidate_disks() -> list[dict[str, Any]]:
    """Query lsblk and return eligible disks (>= 20 GiB), excluding live archiso media (fail-closed)."""
    res = subprocess.run(
        ["lsblk", "-d", "-b", "-J", "-o", "NAME,PATH,SIZE,MODEL,SERIAL,TRAN,TYPE,RM,MOUNTPOINTS"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Falha ao listar discos via lsblk (exit={res.returncode}): {res.stderr.strip()}")
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Saida JSON invalida de lsblk ao listar discos: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("blockdevices"), list):
        raise RuntimeError("Saida JSON invalida de lsblk ao listar discos.")
    disks: list[dict[str, Any]] = []
    by_id_map: dict[str, str] = {}
    by_id_dir = Path("/dev/disk/by-id")
    if by_id_dir.is_dir():
        for entry in sorted(by_id_dir.iterdir()):
            if entry.name.startswith(("dm-", "wwn-", "nvme-eui.")) or "-part" in entry.name:
                continue
            try:
                resolved = str(entry.resolve())
                by_id_map.setdefault(resolved, str(entry))
            except OSError:
                continue

    for dev in data.get("blockdevices", []):
        if dev.get("type") != "disk":
            continue
        path = str(dev.get("path") or "")
        size = int(dev.get("size") or 0)
        if not path or size < MIN_DISK_BYTES:
            continue
        mounts = _lsblk_mounts_for_device(path)
        if any(m.startswith("/run/archiso") for m in mounts):
            continue
        rm_raw = dev.get("rm")
        is_removable = bool(rm_raw) and str(rm_raw).lower() not in {"0", "false"}
        tran = (dev.get("tran") or "disk").strip().lower()
        disks.append(
            {
                "name": str(dev.get("name") or Path(path).name),
                "path": path,
                "size_bytes": size,
                "size_gib": size / (1024**3),
                "model": (dev.get("model") or "Desconhecido").strip(),
                "serial": (dev.get("serial") or "").strip(),
                "tran": tran,
                "removable": is_removable or tran == "usb",
                "mounts": mounts,
                "by_id": by_id_map.get(path, ""),
            }
        )
    return disks


def _collect_lsblk_tree(nodes: list[dict[str, Any]]) -> tuple[set[str], list[str]]:
    """Collect all device paths and mountpoints recursively from lsblk JSON blockdevices."""
    dev_paths: set[str] = set()
    mounts: list[str] = []
    for node in nodes:
        if not isinstance(node, dict):
            raise RuntimeError("Estrutura JSON invalida em lsblk blockdevices (no nao e objeto).")
        npath = node.get("path")
        nname = node.get("name")
        if isinstance(npath, str) and npath.strip():
            p = npath.strip()
            dev_paths.add(p)
            dev_paths.add(os.path.realpath(p))
        elif isinstance(nname, str) and nname.strip():
            p = f"/dev/{nname.strip()}"
            dev_paths.add(p)
            dev_paths.add(os.path.realpath(p))
        else:
            raise RuntimeError("Estrutura JSON incompleta em lsblk (ausente path/name).")
        mps = node.get("mountpoints")
        if mps is not None:
            if not isinstance(mps, list):
                raise RuntimeError("Campo mountpoints invalido no JSON do lsblk.")
            for mp in mps:
                if isinstance(mp, str) and mp.strip():
                    mounts.append(mp.strip())
        children = node.get("children")
        if children is not None:
            if not isinstance(children, list):
                raise RuntimeError("Campo children invalido no JSON do lsblk.")
            c_paths, c_mounts = _collect_lsblk_tree(children)
            dev_paths.update(c_paths)
            mounts.extend(c_mounts)
    return dev_paths, mounts


def verify_disk_safe_to_wipe(disk: dict[str, Any]) -> None:
    """Fail-closed safety validation of target disk identity, mounts, and active swap before wipe."""
    raw_path = str(disk.get("path") or "").strip()
    if not raw_path:
        raise RuntimeError("Caminho do disco selecionado vazio.")
    disk_path = Path(raw_path)
    if not disk_path.exists():
        raise RuntimeError(f"Disco selecionado '{raw_path}' nao esta mais presente.")

    canonical_disk = os.path.realpath(raw_path)
    if disk.get("by_id"):
        by_id_path = Path(str(disk["by_id"]))
        if not by_id_path.exists() or os.path.realpath(str(by_id_path)) != canonical_disk:
            raise RuntimeError(
                f"Identificador persistente '{disk['by_id']}' nao aponta mais para '{raw_path}' ({canonical_disk}). Abortando."
            )

    lsblk_json_proc = subprocess.run(
        ["lsblk", "-b", "-J", "-o", "NAME,PATH,SIZE,MODEL,SERIAL,TRAN,TYPE,RM,MOUNTPOINTS", raw_path],
        capture_output=True,
        text=True,
        check=False,
    )
    if lsblk_json_proc.returncode != 0:
        raise RuntimeError(
            f"Falha ao reidentificar '{raw_path}' via lsblk (exit={lsblk_json_proc.returncode}): "
            f"{lsblk_json_proc.stderr.strip()}"
        )
    try:
        lsblk_data = json.loads(lsblk_json_proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Saida JSON invalida de lsblk para '{raw_path}': {exc}") from exc

    if not isinstance(lsblk_data, dict) or not isinstance(lsblk_data.get("blockdevices"), list) or not lsblk_data["blockdevices"]:
        raise RuntimeError(f"Estrutura JSON incompleta de lsblk ao verificar '{raw_path}'.")

    top_dev = lsblk_data["blockdevices"][0]
    if not isinstance(top_dev, dict) or top_dev.get("type") != "disk":
        raise RuntimeError(f"Dispositivo '{raw_path}' nao e reconhecido como disco ('type=disk').")

    actual_path = str(top_dev.get("path") or "")
    actual_name = str(top_dev.get("name") or "")
    try:
        actual_size = int(top_dev.get("size"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Tamanho invalido retornado pelo lsblk para '{raw_path}'.") from exc

    if not actual_path or os.path.realpath(actual_path) != canonical_disk:
        raise RuntimeError(f"Caminho canonico divergente para '{raw_path}': obtido '{actual_path}'.")
    if disk.get("name") and actual_name != disk["name"]:
        raise RuntimeError(f"Nome do disco mudou entre selecao e formatacao: '{disk['name']}' -> '{actual_name}'.")
    if disk.get("size_bytes") is not None and int(disk["size_bytes"]) != actual_size:
        raise RuntimeError(
            f"Tamanho do disco '{raw_path}' mudou entre selecao e formatacao ({disk['size_bytes']} -> {actual_size})."
        )
    actual_model = str(top_dev.get("model") or "Desconhecido").strip()
    if disk.get("model") and actual_model != str(disk["model"]).strip():
        raise RuntimeError(
            f"Modelo do disco '{raw_path}' mudou entre selecao e formatacao ('{disk['model']}' -> '{actual_model}')."
        )
    actual_serial = str(top_dev.get("serial") or "").strip()
    if disk.get("serial") is not None and actual_serial != str(disk["serial"]).strip():
        raise RuntimeError(
            f"Serial do disco '{raw_path}' mudou entre selecao e formatacao ('{disk['serial']}' -> '{actual_serial}')."
        )
    actual_tran = str(top_dev.get("tran") or "disk").strip().lower()
    if disk.get("tran") and actual_tran != str(disk["tran"]).strip().lower():
        raise RuntimeError(
            f"Transporte do disco '{raw_path}' mudou entre selecao e formatacao ('{disk['tran']}' -> '{actual_tran}')."
        )

    dev_paths, json_mounts = _collect_lsblk_tree(lsblk_data["blockdevices"])

    flat_mounts = _lsblk_mounts_for_device(raw_path)
    all_mounts = sorted({*json_mounts, *flat_mounts})
    if any(m.startswith("/run/archiso") for m in all_mounts):
        raise RuntimeError(f"BLOQUEIO: '{raw_path}' contem ponto de montagem da midia Arch ISO (/run/archiso).")
    if all_mounts:
        raise RuntimeError(
            f"O disco '{raw_path}' possui pontos montados ou alvos ativos ({', '.join(all_mounts)}). "
            "Desmonte-os manualmente antes de prosseguir."
        )

    findmnt_proc = subprocess.run(
        ["findmnt", "-rn", "-o", "SOURCE,TARGET"],
        capture_output=True,
        text=True,
        check=False,
    )
    if findmnt_proc.returncode != 0:
        raise RuntimeError(
            f"Falha ao consultar findmnt antes de formatar '{raw_path}' (exit={findmnt_proc.returncode}): "
            f"{findmnt_proc.stderr.strip()}"
        )
    for line in findmnt_proc.stdout.splitlines():
        parts = line.split(None, 1)
        if not parts:
            continue
        src = parts[0].split("[", 1)[0].strip()
        target = parts[1].strip() if len(parts) > 1 else "?"
        if src in dev_paths or (src.startswith("/dev/") and os.path.realpath(src) in dev_paths):
            raise RuntimeError(
                f"Particao ou dispositivo '{src}' pertencente a '{raw_path}' esta montado em '{target}' via findmnt."
            )

    swapon_proc = subprocess.run(
        ["swapon", "--noheadings", "--raw", "--show=NAME"],
        capture_output=True,
        text=True,
        check=False,
    )
    if swapon_proc.returncode != 0:
        raise RuntimeError(
            f"Falha ao consultar swap ativo via swapon (exit={swapon_proc.returncode}): "
            f"{swapon_proc.stderr.strip()}"
        )
    for line in swapon_proc.stdout.splitlines():
        sw_dev = line.strip()
        if not sw_dev:
            continue
        if sw_dev in dev_paths or (sw_dev.startswith("/dev/") and os.path.realpath(sw_dev) in dev_paths):
            raise RuntimeError(
                f"Swap ativo detectado no disco/particao '{sw_dev}' (pertencente a '{raw_path}'). "
                "Execute 'swapoff' antes de continuar."
            )


def validate_username(name: str) -> tuple[bool, str]:
    cleaned = name.strip()
    if not cleaned:
        return False, "O nome de usuario nao pode ficar vazio."
    if cleaned in RESERVED_USERS:
        return False, f"O nome '{cleaned}' e reservado pelo sistema."
    if not USERNAME_RE.match(cleaned):
        return (
            False,
            "Use apenas letras minusculas, digitos, '_' ou '-', comecando por letra ou '_' (max. 32 caracteres).",
        )
    return True, cleaned


def validate_hostname(name: str) -> tuple[bool, str]:
    cleaned = name.strip()
    if not cleaned:
        return False, "O hostname nao pode ficar vazio."
    if len(cleaned) > 63:
        return False, "Hostname deve ter no maximo 63 caracteres."
    if cleaned.lower() in {"localhost", "localhost.localdomain"}:
        return False, "Nao use 'localhost' como nome da maquina."
    if not HOSTNAME_RE.match(cleaned):
        return False, "Use apenas letras, digitos e '-', sem comecar/terminar com '-'."
    return True, cleaned


def validate_locale(locale_str: str) -> tuple[bool, str]:
    cleaned = locale_str.strip()
    if not cleaned:
        return False, "Locale nao pode ficar vazio."
    if not LOCALE_RE.match(cleaned):
        return False, "Formato esperado: xx_YY.UTF-8 (ex: en_CA.UTF-8, pt_BR.UTF-8)."
    supported_file = Path("/usr/share/i18n/SUPPORTED")
    if supported_file.is_file():
        try:
            supported = supported_file.read_text(encoding="utf-8", errors="ignore")
            if f"{cleaned} UTF-8" not in supported:
                return False, f"Locale '{cleaned}' nao encontrado em /usr/share/i18n/SUPPORTED."
        except OSError:
            pass
    return True, cleaned


def validate_timezone(tz: str, zoneinfo_dir: Path = Path("/usr/share/zoneinfo")) -> tuple[bool, str]:
    cleaned = tz.strip()
    if not cleaned:
        return False, "Fuso horario nao pode ficar vazio."
    if ".." in cleaned or cleaned.startswith("/") or not TIMEZONE_RE.match(cleaned):
        return False, "Fuso horario invalido (ex: America/Sao_Paulo, UTC)."
    if zoneinfo_dir.is_dir():
        target = zoneinfo_dir / cleaned
        if not target.is_file():
            return False, f"Fuso '{cleaned}' nao encontrado em {zoneinfo_dir}."
    return True, cleaned


def resolve_keyboard_choice(choice_id: str) -> dict[str, str]:
    cleaned = choice_id.strip()
    for preset in KEYBOARD_PRESETS:
        if preset["id"] == cleaned:
            return dict(preset)
    if not cleaned or not re.fullmatch(r"[A-Za-z0-9._-]+", cleaned):
        raise ValueError(f"Layout de teclado invalido: {choice_id!r}")
    xkb_layout = cleaned.split("-", 1)[0]
    return {
        "id": cleaned,
        "label": f"Personalizado ({cleaned})",
        "vconsole": cleaned,
        "xkb_layout": xkb_layout,
        "xkb_variant": "",
        "xkb_options": "",
    }


def build_disk_config(
    disk_path: str,
    size_bytes: int,
    sector_size: int = 512,
    compression: str = "zstd",
) -> dict[str, Any]:
    """Build deterministic GPT + 4GiB ESP + Btrfs disk_config for the chosen disk."""
    if compression not in ALLOWED_BTRFS_COMPRESSIONS:
        raise ValueError(f"Compressao Btrfs nao suportada: {compression!r}")
    total_mib = size_bytes // (1024 * 1024)
    btrfs_mib = total_mib - BTRFS_START_MIB - 2
    if btrfs_mib < 16384:
        raise ValueError(f"Disco '{disk_path}' menor que o minimo necessario apos /boot de 4 GiB.")
    return {
        "config_type": "default_layout",
        "btrfs_options": {
            "snapshot_config": {
                "type": "Snapper",
            }
        },
        "device_modifications": [
            {
                "device": disk_path,
                "wipe": True,
                "partitions": [
                    {
                        "btrfs": [],
                        "dev_path": None,
                        "flags": ["boot", "esp"],
                        "fs_type": "fat32",
                        "mount_options": [],
                        "mountpoint": "/boot",
                        "obj_id": "11111111-1111-4111-8111-111111111101",
                        "size": {
                            "sector_size": {"unit": "B", "value": sector_size},
                            "unit": "MiB",
                            "value": ESP_SIZE_MIB,
                        },
                        "start": {
                            "sector_size": {"unit": "B", "value": sector_size},
                            "unit": "MiB",
                            "value": ESP_START_MIB,
                        },
                        "status": "create",
                        "type": "primary",
                    },
                    {
                        "btrfs": [
                            {"mountpoint": "/", "name": "@"},
                            {"mountpoint": "/home", "name": "@home"},
                            {"mountpoint": "/var/log", "name": "@log"},
                            {"mountpoint": "/var/cache/pacman/pkg", "name": "@pkg"},
                            {"mountpoint": "/.snapshots", "name": "@.snapshots"},
                        ],
                        "dev_path": None,
                        "flags": [],
                        "fs_type": "btrfs",
                        "mount_options": [f"compress={compression}"],
                        "mountpoint": None,
                        "obj_id": "11111111-1111-4111-8111-111111111102",
                        "size": {
                            "sector_size": {"unit": "B", "value": sector_size},
                            "unit": "MiB",
                            "value": btrfs_mib,
                        },
                        "start": {
                            "sector_size": {"unit": "B", "value": sector_size},
                            "unit": "MiB",
                            "value": BTRFS_START_MIB,
                        },
                        "status": "create",
                        "type": "primary",
                    },
                ],
            }
        ],
    }


def hash_password_sha512(password: str) -> str:
    return subprocess.check_output(
        ["openssl", "passwd", "-6", "-stdin"],
        input=password + "\n",
        text=True,
    ).strip()


def load_base_config(
    source: str,
    allow_insecure_http: bool = False,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Load and authenticate user_configuration.json before parsing JSON."""
    if not source or not source.strip():
        raise ValueError("Fonte de configuracao vazia.")

    is_official_source = source == DEFAULT_CONFIG_URL
    if is_official_source and MUTABLE_BRANCH_URL_RE.match(source):
        raise ValueError(f"Configuracao oficial nao pode apontar para branch mutavel: {source}")

    effective_sha256 = expected_sha256
    if is_official_source and effective_sha256 is None:
        effective_sha256 = OFFICIAL_CONFIG_SHA256

    if source.startswith(("http://", "https://")):
        if MUTABLE_BRANCH_URL_RE.match(source) and not effective_sha256 and not allow_insecure_http:
            raise ValueError(
                f"Configuracao remota em branch mutavel recusada sem --config-sha256: {source}"
            )
        raw_bytes, _final_url = _fetch_url_bytes(source, allow_insecure_http=allow_insecure_http, timeout=30)
    else:
        cfg_path = Path(source)
        if not cfg_path.is_file():
            raise FileNotFoundError(f"Arquivo de configuracao nao encontrado: {source}")
        raw_bytes = cfg_path.read_bytes()
        if not raw_bytes or not raw_bytes.strip():
            raise ValueError(f"Arquivo de configuracao vazio: {source}")

    if effective_sha256 is not None:
        verify_sha256_bytes(raw_bytes, effective_sha256, label="user_configuration.json")

    try:
        raw_text = raw_bytes.decode("utf-8")
        data = json.loads(raw_text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"user_configuration.json malformado ou JSON invalido: {exc}") from exc

    if not isinstance(data, dict) or not data.get("custom_commands"):
        raise ValueError("user_configuration.json invalido ou sem 'custom_commands'.")
    for req_key in ("bootloader_config", "locale_config", "network_config"):
        if req_key not in data:
            raise ValueError(f"user_configuration.json incompleto (ausente: '{req_key}').")
    for forbidden_key in ("disk_config", "auth_config", "users", "root_enc_password", "encryption_password"):
        if forbidden_key in data:
            raise ValueError(f"user_configuration.json contem chave proibida na base publica: '{forbidden_key}'.")
    return data


def override_payload_cmd(
    cfg: dict[str, Any],
    payload_url: str | None,
    payload_sha: str | None,
    allow_insecure_http: bool = False,
) -> None:
    if payload_url:
        if UNSAFE_URL_CHARS_RE.search(payload_url):
            raise ValueError(f"Payload URL contem caracteres invalidos: {payload_url!r}")
        if payload_url.startswith("http://") and not allow_insecure_http:
            raise ValueError(f"Payload URL HTTP recusada sem --allow-insecure-http: {payload_url}")
    if payload_sha and not SHA256_RE.fullmatch(payload_sha):
        raise ValueError(f"SHA-256 de payload invalido: {payload_sha}")
    if not payload_url and not payload_sha:
        return
    cmds = list(cfg.get("custom_commands") or [])
    new_cmds: list[str] = []
    for cmd in cmds:
        updated = cmd
        if payload_url:
            updated = re.sub(r'URL=\\?"[^"]+\\?"', f'URL="{payload_url}"', updated)
            if payload_url.startswith("http://") and allow_insecure_http:
                updated = updated.replace('--proto "=https" ', "").replace('--proto-redir "=https" ', "")
        if payload_sha:
            updated = re.sub(r'SHA=\\?"[0-9a-fA-F]{64}\\?"', f'SHA="{payload_sha}"', updated)
        new_cmds.append(updated)
    cfg["custom_commands"] = new_cmds


def extract_payload_spec(cfg: dict[str, Any]) -> tuple[str, str]:
    joined = "\n".join(cfg.get("custom_commands") or [])
    m_url = re.search(r'URL="([^"]*)"', joined)
    m_sha = re.search(r'SHA="([^"]*)"', joined)
    return (m_url.group(1) if m_url else "", m_sha.group(1) if m_sha else "")


def validate_payload_spec(
    cfg: dict[str, Any],
    allow_insecure_http: bool = False,
    allow_legacy_rc: bool = False,
    enforce_official_payload: bool = False,
) -> tuple[str, str]:
    url, sha = extract_payload_spec(cfg)
    if not url or not sha:
        raise ValueError("Nao foi possivel extrair URL/SHA-256 validos do payload em custom_commands.")
    if UNSAFE_URL_CHARS_RE.search(url):
        raise ValueError(f"URL do payload contem caracteres invalidos: {url!r}")
    if not SHA256_RE.fullmatch(sha):
        raise ValueError(f"Formato de SHA-256 do payload invalido em custom_commands: {sha!r}")

    parsed = urllib.parse.urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme == "http" and not allow_insecure_http:
        raise ValueError(f"Payload deve usar HTTPS: {url}")
    if scheme not in ("https", "http") or not parsed.netloc:
        raise ValueError(f"URL do payload invalida: {url}")
    if MUTABLE_BRANCH_URL_RE.match(url) and not allow_insecure_http:
        raise ValueError(f"Payload oficial nao pode apontar para branch mutavel: {url}")
    if (LEGACY_RC_TAG in url or LEGACY_RC_PREFIX in url) and not allow_legacy_rc:
        raise ValueError(
            f"Configuracao base aponta para payload RC legado ({url}). "
            "Utilize a configuracao vinculada a release oficial ou passe --payload-url/--payload-sha256."
        )
    if enforce_official_payload:
        if url != OFFICIAL_PAYLOAD_URL or not hmac.compare_digest(sha.lower(), OFFICIAL_PAYLOAD_SHA256.lower()):
            raise ValueError(
                "Configuracao incompativel com esta versao do bootstrap: URL ou SHA-256 do payload "
                f"diverge do manifesto oficial ({NOX_RELEASE_VERSION})."
            )
    return url, sha


def detect_archinstall_version(allow_untested: bool = False) -> str:
    res = subprocess.run(["archinstall", "--version"], capture_output=True, text=True, check=False)
    combined = (res.stdout + "\n" + res.stderr).strip()
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)", combined)
    if res.returncode != 0 or not m:
        raise RuntimeError(f"archinstall ausente ou versao ilegivel: {combined or res.returncode}")
    ver = m.group(1)
    if not (ver == HOMOLOGATED_ARCHINSTALL_SERIES or ver.startswith(HOMOLOGATED_ARCHINSTALL_SERIES + ".")):
        if not allow_untested:
            raise RuntimeError(
                f"Versao de archinstall '{ver}' nao homologada (homologado especificamente na serie {HOMOLOGATED_ARCHINSTALL_SERIES})."
            )
    help_res = subprocess.run(["archinstall", "--help"], capture_output=True, text=True, check=False)
    help_txt = (help_res.stdout or "") + "\n" + (help_res.stderr or "")
    for flag in REQUIRED_ARCHINSTALL_FLAGS:
        if flag not in help_txt:
            raise RuntimeError(f"Interface CLI do archinstall '{ver}' nao suporta a flag obrigatoria '{flag}'.")
    return ver


def detect_cpu_profile_default() -> str:
    try:
        txt = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "zen4"
    vendor, fam, model = "", None, None
    for line in txt.splitlines():
        if line.startswith("vendor_id"):
            vendor = line.split(":", 1)[1].strip()
        elif line.startswith("cpu family"):
            try:
                fam = int(line.split(":", 1)[1].strip())
            except ValueError:
                pass
        elif line.startswith("model") and not line.startswith("model name"):
            try:
                model = int(line.split(":", 1)[1].strip())
            except ValueError:
                pass
        if vendor and fam is not None and model is not None:
            break
    if vendor == "AuthenticAMD" and fam is not None and model is not None and (fam == 26 or (fam == 25 and model >= 96)):
        return "zen4"
    return "generic-v4"


def verify_cpu_isa_v4() -> None:
    """Fail-closed pre-wipe check that CPU/dynamic loader supports x86-64-v4."""
    loader = "/lib/ld-linux-x86-64.so.2"
    if not os.path.exists(loader):
        loader = "/usr/lib/ld-linux-x86-64.so.2"
    res = subprocess.run([loader, "--help"], capture_output=True, text=True, check=False)
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    if not re.search(r"x86-64-v4\s+\(supported,\s+searched\)", out):
        raise RuntimeError(
            "CPU ou dynamic loader nao suporta x86-64-v4 (obrigatorio para repositorios CachyOS znver4/v4). "
            "Instalacao abortada ANTES de tocar nos discos."
        )


def select_tmpfs_dir(mounts_file: Path = Path("/proc/mounts")) -> str:
    """Return a verified in-memory tmpfs directory (/dev/shm, /run, or /tmp) for temporary credentials."""
    mounts: dict[str, str] = {}
    try:
        for line in mounts_file.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 3:
                mounts[parts[1]] = parts[2]
    except OSError:
        pass
    for candidate in ("/dev/shm", "/tmp", "/run"):
        if mounts.get(candidate) == "tmpfs" and os.path.isdir(candidate) and os.access(candidate, os.W_OK | os.X_OK):
            return candidate
    raise RuntimeError("Nenhum filesystem temporario em RAM (tmpfs) disponivel para armazenar credenciais temporarias.")


def scrub_persisted_archinstall_credentials(
    log_dirs: tuple[Path, ...] = (Path("/var/log/archinstall"), Path("/mnt/var/log/archinstall")),
) -> None:
    """Ensure archinstall log directories never retain user_credentials.json or world-readable logs."""
    for log_dir in log_dirs:
        if not log_dir.is_dir():
            continue
        try:
            os.chmod(log_dir, 0o700)
        except OSError:
            pass
        for cred_name in ("user_credentials.json", "nox_creds.json", "creds.json"):
            cand = log_dir / cred_name
            if cand.exists():
                try:
                    cand.unlink()
                except OSError:
                    pass


def _first_active_mirror(mirrorlist_path: Path = Path("/etc/pacman.d/mirrorlist")) -> str | None:
    if not mirrorlist_path.is_file():
        return None
    try:
        for line in mirrorlist_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if re.match(r"^Server\s*=", stripped):
                raw = stripped.split("=", 1)[1].strip()
                url = raw.replace("$repo", "core").replace("$arch", "x86_64").rstrip("/")
                if url.startswith(("https://", "http://")):
                    return f"{url}/core.db"
    except OSError:
        pass
    return None


def run_network_diagnostics(
    payload_url: str,
    allow_insecure_http: bool = False,
    mirrorlist_path: Path = Path("/etc/pacman.d/mirrorlist"),
) -> list[dict[str, Any]]:
    """Run structured network, DNS, mirror, and HTTPS payload diagnostics."""
    results: list[dict[str, Any]] = []

    # 1. DNS check
    for host in ("archlinux.org", "mirror.cachyos.org"):
        try:
            infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ip = infos[0][4][0] if infos else "ok"
            results.append({"name": f"DNS ({host})", "ok": True, "detail": f"Resolvido ({ip})", "hint": ""})
        except OSError as exc:
            results.append(
                {
                    "name": f"DNS ({host})",
                    "ok": False,
                    "detail": f"Falha DNS: {exc}",
                    "hint": "Verifique cabo/Wi-Fi ('iwctl') ou /etc/resolv.conf.",
                }
            )

    # 2. HTTPS checks (payload, Arch, CachyOS, first mirror)
    opener = urllib.request.build_opener(SafeHTTPSRedirectHandler(allow_insecure_http=allow_insecure_http))
    targets: list[tuple[str, str]] = [
        ("Payload Nox", payload_url),
        ("Arch Linux", "https://archlinux.org"),
        ("CachyOS Repo", "https://mirror.cachyos.org/repo/x86_64/cachyos/"),
    ]
    mirror = _first_active_mirror(mirrorlist_path)
    if mirror:
        targets.append(("Mirror Pacman ativo", mirror))

    for label, test_url in targets:
        req = urllib.request.Request(
            test_url,
            method="HEAD",
            headers={"User-Agent": f"nox-install/{NOX_RELEASE_VERSION}"},
        )
        try:
            with opener.open(req, timeout=12) as resp:
                final_url = resp.geturl() or test_url
                final_scheme = (urllib.parse.urlparse(final_url).scheme or "").lower()
                if final_scheme == "http" and not allow_insecure_http:
                    results.append(
                        {
                            "name": label,
                            "ok": False,
                            "detail": f"Downgrade HTTPS->HTTP bloqueado ({final_url})",
                            "hint": "Use apenas espelhos HTTPS validos.",
                        }
                    )
                elif resp.status >= 400:
                    results.append(
                        {
                            "name": label,
                            "ok": False,
                            "detail": f"HTTP {resp.status}",
                            "hint": "Atualize mirrors com 'reflector --latest 10 --sort rate --save /etc/pacman.d/mirrorlist'.",
                        }
                    )
                else:
                    results.append({"name": label, "ok": True, "detail": f"HTTP {resp.status}", "hint": ""})
        except urllib.error.HTTPError as exc:
            if exc.code == 405:
                results.append({"name": label, "ok": True, "detail": "HTTP 405 (servidor ativo)", "hint": ""})
            else:
                results.append(
                    {
                        "name": label,
                        "ok": False,
                        "detail": f"HTTP {exc.code}",
                        "hint": "Mirror/URL indisponivel no momento; tente atualizar /etc/pacman.d/mirrorlist.",
                    }
                )
        except ssl.SSLError as exc:
            results.append(
                {
                    "name": label,
                    "ok": False,
                    "detail": f"Erro TLS/relogio: {exc}",
                    "hint": "Sincronize a data/hora com 'timedatectl set-ntp true'.",
                }
            )
        except Exception as exc:
            results.append(
                {
                    "name": label,
                    "ok": False,
                    "detail": f"Sem resposta: {exc}",
                    "hint": "Verifique conexao de rede e DNS antes de iniciar.",
                }
            )
    return results


def verify_network_preflight(payload_url: str, allow_insecure_http: bool = False) -> None:
    opener = urllib.request.build_opener(SafeHTTPSRedirectHandler(allow_insecure_http=allow_insecure_http))
    for test_url in (payload_url, "https://archlinux.org"):
        req = urllib.request.Request(
            test_url,
            method="HEAD",
            headers={"User-Agent": f"nox-install/{NOX_RELEASE_VERSION}"},
        )
        try:
            with opener.open(req, timeout=12) as resp:
                final_url = resp.geturl() or test_url
                final_scheme = (urllib.parse.urlparse(final_url).scheme or "").lower()
                if final_scheme == "http" and not allow_insecure_http:
                    raise RuntimeError(f"Redirecionamento inseguro para HTTP detectado em {test_url} -> {final_url}")
                if resp.status >= 400:
                    raise RuntimeError(f"Falha HTTP {resp.status} ao verificar {test_url}")
        except urllib.error.HTTPError as exc:
            if exc.code == 405:
                continue
            raise RuntimeError(f"Falha de rede/repositorio em {test_url}: HTTP {exc.code}") from exc
        except Exception as exc:
            raise RuntimeError(f"Sem conectividade ou falha HTTPS ao acessar {test_url}: {exc}") from exc


def classify_install_error(log_text: str) -> tuple[str, str, list[str]]:
    """Classify installation failure into actionable diagnostic categories."""
    low = (log_text or "").lower()
    if any(
        k in low
        for k in (
            "invalid or corrupted package (pgp signature)",
            "unknown trust",
            "marginal trust",
            "signature from",
            "gpg: keyserver receive failed",
            "gpg: no valid openpgp data",
            "ssl certificate",
            "certificate verify failed",
            "falha ao importar chave",
        )
    ):
        return (
            "assinatura_gpg",
            "Erro de assinatura PGP/GPG ou relogio dessincronizado.",
            [
                "Sincronize o relogio na ISO: timedatectl set-ntp true",
                "Atualize os keyrings no alvo: arch-chroot /mnt pacman -Sy --noconfirm archlinux-keyring cachyos-keyring",
                "Retome sem reformatar com: nox-install --resume-chroot (ou install.sh --resume)",
            ],
        )
    if any(
        k in low
        for k in (
            "could not resolve host",
            "failed retrieving file",
            "operation timed out",
            "connection timed out",
            "network is unreachable",
            "error 404",
            "the requested url returned error",
            "curl: (",
        )
    ):
        return (
            "rede_mirror",
            "Falha de rede, DNS ou mirror durante download de pacotes.",
            [
                "Teste a rede e DNS: ping -c 2 archlinux.org",
                "Atualize os espelhos: reflector --latest 10 --sort rate --save /etc/pacman.d/mirrorlist",
                "Se o erro ocorreu apos pacstrap, retome o estagio Nox sem reformatar o disco.",
            ],
        )
    if any(k in low for k in ("breaks dependency", "unresolvable package conflicts", "soname", "could not satisfy dependencies")):
        return (
            "dependencia_abi",
            "Conflito de dependencia ou dessincronizacao de mirror entre repositorios.",
            [
                "Sincronize pacotes completos no chroot: arch-chroot /mnt pacman -Syyu --noconfirm",
                "Retome o estagio Nox sem reformatar o disco.",
            ],
        )
    if any(k in low for k in ("target not found", "failed to clone", "makepkg", "pacote nao encontrado")):
        return (
            "pacote_indisponivel",
            "Pacote indisponivel no mirror atual ou falha temporaria ao compilar pacote AUR.",
            [
                "Verifique acesso a aur.archlinux.org e mirrors ativos.",
                "Retome com --resume apos corrigir a conectividade.",
            ],
        )
    if any(
        k in low
        for k in (
            "nox-limine-integrity",
            "nox-secureboot-verify",
            "limine-install",
            "sbctl status",
            "stage 4/5 (firmware status)",
        )
    ):
        return (
            "boot_secureboot",
            "Falha na configuracao ou verificacao do Limine, ESP (/boot) ou Secure Boot UEFI (sbctl).",
            [
                "Confirme boot UEFI valido e variaveis EFI acessiveis (/sys/firmware/efi/efivars).",
                "Inspecione /mnt/boot/limine.conf e /mnt/var/log/nox-archinstall/stages/20-cachyos-kernel.log.",
                "Apos corrigir, retome sem reformatar com: nox-install --resume-chroot",
            ],
        )
    if any(k in low for k in ("no space left on device", "espaco livre insuficiente", "pontos montados", "swap ativo")):
        return (
            "disco_espaco",
            "Espaco insuficiente ou ponto de montagem/swap bloqueando operacao em disco.",
            [
                "Verifique espaco e montagens com: lsblk -f && df -h",
                "Desmonte particoes ocupadas antes de tentar novamente.",
            ],
        )
    return (
        "erro_instalacao",
        "Falha durante execucao do instalador.",
        [
            "Consulte /dev/shm/nox-install-session.log e /mnt/var/log/nox-archinstall/install.log.",
            "Se a fase Nox ja iniciou, retome com --resume sem reformatar discos.",
        ],
    )


def build_default_install_state(
    base_cfg: dict[str, Any],
    cli_args: argparse.Namespace | None = None,
) -> dict[str, Any]:
    """Return a clean Nox Padrao — Recomendado state dictionary."""
    raw_host = getattr(cli_args, "hostname", None) if cli_args else None
    raw_loc = getattr(cli_args, "locale", None) if cli_args else None
    raw_kb = getattr(cli_args, "keymap", None) if cli_args else None
    raw_tz = getattr(cli_args, "timezone", None) if cli_args else None
    raw_cpu = getattr(cli_args, "cpu_profile", None) if cli_args else None
    return {
        "profile_name": "nox-default",
        "disk": None,
        "disk_confirmed_name": "",
        "username": "",
        "password": "",
        "hostname": raw_host or str(base_cfg.get("hostname") or "Nox-Device-PC"),
        "locale": raw_loc or "en_CA.UTF-8",
        "keyboard": raw_kb or "us-acentos",
        "timezone": raw_tz or "America/Sao_Paulo",
        "cpu_profile": raw_cpu or "auto",
        "bootloader": "Limine",
        "kernels": ["linux-cachyos"],
        "default_kernel": "linux-cachyos",
        "optional_packages": [],
        "btrfs_compression": "zstd",
        "swap_mode": "auto",
        "hardware_peripherals": "auto",
    }


def detect_resumable_target(mnt_root: Path = Path("/mnt")) -> dict[str, Any] | None:
    """Detect an existing partially installed Nox target in /mnt safe for --resume."""
    payload_sh = mnt_root / "var/lib/nox-archinstall/payload/install.sh"
    if not payload_sh.is_file():
        return None
    stages_dir = mnt_root / "var/lib/nox-archinstall/stages"
    done_stages = sorted(p.stem for p in stages_dir.glob("*.done")) if stages_dir.is_dir() else []
    status_file = mnt_root / "var/lib/nox-archinstall/status.json"
    status_data: dict[str, Any] = {}
    if status_file.is_file():
        try:
            status_data = json.loads(status_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            status_data = {}
    return {
        "install_sh": "/var/lib/nox-archinstall/payload/install.sh",
        "done_stages": done_stages,
        "status": status_data,
    }


def build_final_configs(
    base_cfg: dict[str, Any],
    disk: dict[str, Any],
    username: str,
    enc_password: str,
    sector_size: int = 512,
    hostname: str = "Nox-Device-PC",
    locale: str = "en_CA.UTF-8",
    keyboard_preset: str = "us-acentos",
    timezone: str = "America/Sao_Paulo",
    cpu_profile: str = "auto",
    bootloader: str = "Limine",
    kernels: list[str] | tuple[str, ...] = ("linux-cachyos",),
    default_kernel: str = "linux-cachyos",
    optional_packages: list[str] | tuple[str, ...] = (),
    btrfs_compression: str = "zstd",
    swap_mode: str = "auto",
    hardware_peripherals: str = "auto",
    profile_name: str = "nox-default",
) -> tuple[dict[str, Any], dict[str, Any]]:
    if bootloader != "Limine":
        raise ValueError(f"Bootloader '{bootloader}' indisponivel nesta versao; apenas Limine esta homologado.")

    clean_kernels: list[str] = []
    for k in kernels or ("linux-cachyos",):
        ks = str(k).strip()
        if not ks:
            continue
        if ks == "linux-cachyos-eac":
            raise ValueError("'linux-cachyos-eac' nao e instalado offline; configure pos-instalacao via 'sudo eac-setup'.")
        if ks not in ALLOWED_OFFLINE_KERNELS:
            raise ValueError(
                f"O Nox instala exclusivamente 'linux-cachyos' offline (recebido: {ks!r}); "
                "kernels adicionais podem ser gerenciados pos-instalacao via pacman + nox-kernel-ctl."
            )
        if ks not in clean_kernels:
            clean_kernels.append(ks)
    if not clean_kernels:
        clean_kernels = ["linux-cachyos"]
    if default_kernel not in clean_kernels:
        default_kernel = clean_kernels[0]

    clean_optional: list[str] = []
    for pkg in optional_packages or ():
        ps = str(pkg).strip()
        if not ps:
            continue
        if ps not in TRUSTED_OPTIONAL_PACKAGES:
            raise ValueError(f"Pacote opcional fora do catalogo confiavel Nox: {ps!r}")
        if ps not in clean_optional:
            clean_optional.append(ps)

    if btrfs_compression not in ALLOWED_BTRFS_COMPRESSIONS:
        raise ValueError(f"Compressao Btrfs invalida: {btrfs_compression!r}")
    if swap_mode not in ALLOWED_SWAP_MODES:
        raise ValueError(f"Modo @swap invalido: {swap_mode!r}")
    if hardware_peripherals not in ALLOWED_HW_PERIPHERALS:
        raise ValueError(f"Perfil de perifericos invalido: {hardware_peripherals!r}")

    kb = resolve_keyboard_choice(keyboard_preset)
    effective_profile = detect_cpu_profile_default() if cpu_profile == "auto" else cpu_profile
    if effective_profile not in ("zen4", "generic-v4"):
        raise ValueError(f"Perfil de CPU invalido: {effective_profile}")

    cfg = json.loads(json.dumps(base_cfg))
    cfg.pop("auth_config", None)
    cfg["hostname"] = hostname
    cfg["timezone"] = timezone
    cfg["locale_config"] = {
        "console_font": "default8x16",
        "kb_layout": kb["vconsole"],
        "sys_enc": "UTF-8",
        "sys_lang": locale,
    }
    cfg["bootloader_config"] = {
        "bootloader": "Limine",
        "removable": False,
        "uki": False,
    }
    cfg["disk_config"] = build_disk_config(
        disk["path"],
        int(disk["size_bytes"]),
        sector_size=sector_size,
        compression=btrfs_compression,
    )

    choices_payload = {
        "profile": profile_name,
        "hostname": hostname,
        "locale": locale,
        "timezone": timezone,
        "vconsole_keymap": kb["vconsole"],
        "xkb_layout": kb["xkb_layout"],
        "xkb_variant": kb["xkb_variant"],
        "xkb_options": kb["xkb_options"],
        "cpu_profile": effective_profile,
        "bootloader": "Limine",
        "kernels": clean_kernels,
        "default_kernel": default_kernel,
        "optional_packages": clean_optional,
        "btrfs_compression": btrfs_compression,
        "swap_mode": swap_mode,
        "hardware_peripherals": hardware_peripherals,
    }
    choices_b64 = base64.b64encode((json.dumps(choices_payload, indent=2) + "\n").encode("utf-8")).decode("ascii")

    # Preserve official URL/SHA extraction in custom_commands while writing install-choices.json and passing --profile
    cmds = list(cfg.get("custom_commands") or [])
    new_cmds: list[str] = []
    for cmd in cmds:
        injected = cmd
        pre_hook = (
            "mkdir -p /etc/nox-archinstall; "
            f"printf '%s' '{choices_b64}' | base64 -d > /etc/nox-archinstall/install-choices.json; "
            "chmod 0644 /etc/nox-archinstall/install-choices.json; "
        )
        if "exec /var/lib/nox-archinstall/payload/install.sh --stage target-offline" in injected:
            injected = injected.replace(
                "exec /var/lib/nox-archinstall/payload/install.sh --stage target-offline",
                f"{pre_hook}exec /var/lib/nox-archinstall/payload/install.sh --stage target-offline --profile {effective_profile}",
            )
        new_cmds.append(injected)
    cfg["custom_commands"] = new_cmds

    creds: dict[str, Any] = {
        "root_enc_password": None,
        "users": [
            {
                "enc_password": enc_password,
                "groups": ["wheel"],
                "sudo": True,
                "username": username,
            }
        ],
    }
    return cfg, creds


def _read_disk_sector_size(path: str) -> int:
    try:
        out = subprocess.check_output(["blockdev", "--getss", path], text=True).strip()
        val = int(out)
        return val if val in (512, 4096) else 512
    except Exception:
        return 512


def _read_progress_snapshot(progress_file: Path) -> tuple[dict[str, dict[str, str]], dict[str, Any] | None]:
    stages: dict[str, dict[str, str]] = {}
    latest: dict[str, Any] | None = None
    if not progress_file.is_file():
        return stages, latest
    try:
        for line in progress_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            sid = str(rec.get("stage", ""))
            if sid:
                stages[sid] = {
                    "state": str(rec.get("state", "running")),
                    "operation": str(rec.get("operation", "")),
                    "detail": str(rec.get("detail", "")),
                }
            latest = rec
    except OSError:
        pass
    return stages, latest


ANSI_ESC_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])")
CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
PROGRESS_BAR_NOISE_RE = re.compile(r"^(?:[\[#\-=#>\]\s0-9%]+|\d{1,3}%\s*|[|/\\\-]+)$")
PACMAN_PROGRESS_LINE_RE = re.compile(r"\[[#\-=coCo>\s]{6,}\]\s*\d{1,3}%")
PACMAN_TOTAL_DONE_RE = re.compile(r"^Total\s*\(\s*(\d+/\d+)\s*\).*\[[#\-=coCo>\s]{6,}\]\s*100%")
COUNTDOWN_NOISE_RE = re.compile(r"^(?:Starting device modifications in|(?:\d\.\.\.)+\d?)$")
ARCHINSTALL_PHASE_RANKS = {
    "Preparando particoes e subvolumes Btrfs": 1,
    "Baixando e instalando base Arch Linux (pacstrap)": 2,
    "Configurando bootloader base e initramfs": 3,
    "Aplicando conta, hostname e localizacao base": 4,
    "Iniciando orquestrador Project Nox (target-offline)": 5,
}
_PACMAN_LINE_PREFIX_RE = re.compile(r"^(?:\(\s*\d+/\d+\)|::|->|gpg:|==>|Total\s*\(|Optional dependencies|Creating (?:user|group) '|Created symlink)")


def _sanitize_stream_line(raw_line: str) -> str:
    """Strip ANSI CSI/OSC escapes and control chars, collapse whitespace, drop pacman progress bars."""
    cleaned = ANSI_ESC_RE.sub("", raw_line)
    cleaned = CTRL_CHARS_RE.sub("", cleaned)
    cleaned = " ".join(cleaned.split())
    if len(cleaned) < 3 or PROGRESS_BAR_NOISE_RE.fullmatch(cleaned) or COUNTDOWN_NOISE_RE.fullmatch(cleaned):
        return ""
    total_done = PACMAN_TOTAL_DONE_RE.match(cleaned)
    if total_done:
        return f"Pacotes baixados ({total_done.group(1)})"
    if PACMAN_PROGRESS_LINE_RE.search(cleaned):
        return ""
    return cleaned


def _truncate_display_line(text: str, max_cols: int) -> str:
    """Clamp line to max_cols visible columns at a clean word boundary without cutting escapes."""
    limit = max(20, max_cols)
    if len(text) <= limit:
        return text
    cut = text[: limit - 3]
    sp = cut.rfind(" ")
    if sp >= limit // 2:
        cut = cut[:sp]
    return cut.rstrip(" |:-") + "..."


def _infer_archinstall_phase(line: str) -> str | None:
    stripped = line.strip()
    if not stripped:
        return None
    low = stripped.lower()
    if "executing custom command" in low:
        return "Iniciando orquestrador Project Nox (target-offline)"
    if any(k in low for k in ("installing packages:", "pacstrap", "synchronizing package databases")):
        return "Baixando e instalando base Arch Linux (pacstrap)"
    if any(k in low for k in ("installing bootloader", "configuring bootloader", "generating initramfs")):
        return "Configurando bootloader base e initramfs"
    # Ignore pacman transaction, hook, sysusers, package-table, and transfer lines
    if _PACMAN_LINE_PREFIX_RE.match(stripped) or any(
        tok in low
        for tok in (
            "[installed]",
            "mib/s",
            "kib/s",
            "b/s",
            "installing ",
            "upgrading ",
            "downloading...",
            "checking ",
            "loading package files",
            "resolving dependencies",
            "looking for conflicting",
            "creating system user accounts",
            "updating linux initcpios",
        )
    ):
        return None
    if any(k in low for k in ("wiping partitions", "creating partitions", "creating subvolumes", "formatting ", "mounting ")):
        return "Preparando particoes e subvolumes Btrfs"
    if "limine" in low:
        return "Configurando bootloader base e initramfs"
    if any(k in low for k in ("setting hostname", "setting timezone", "setting locale")) or (
        low.startswith("creating user ") and not low.startswith("creating user '")
    ):
        return "Aplicando conta, hostname e localizacao base"
    return None


def execute_archinstall(
    cmd: list[str],
    session_log_path: Path,
    progress_file: Path = Path("/mnt/var/lib/nox-archinstall/progress.jsonl"),
    nox_log_file: Path = Path("/mnt/var/log/nox-archinstall/install.log"),
    theme: ThemePalette | None = None,
) -> tuple[int, str]:
    """Run archinstall while streaming clean, ANSI-stripped, VT-clamped progress and writing session log."""
    theme = theme or ThemePalette(supports_ansi_color())
    collected: list[str] = []

    if os.environ.get("NOX_FORCE_SUBPROCESS_RUN") == "1" or not hasattr(subprocess, "Popen"):
        res = subprocess.run(cmd, check=False)
        return res.returncode, ""

    # Check if subprocess.run was monkeypatched in tests without mocking Popen
    if getattr(subprocess.run, "__module__", "") != "subprocess":
        res = subprocess.run(cmd, check=False)
        return res.returncode, ""

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=False,
        bufsize=0,
    )

    state_lock = threading.Lock()
    state = {"phase": "Iniciando archinstall...", "last_line": "", "done": False}

    def reader_loop() -> None:
        import select as _select

        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        log_fd = os.open(str(session_log_path), flags, 0o600)
        pending = b""
        assert proc.stdout is not None
        out_fd = proc.stdout.fileno()
        try:
            with os.fdopen(log_fd, "wb") as lf:
                while True:
                    timeout = 0.2 if proc.poll() is None else 0.05
                    rlist, _, _ = _select.select([out_fd], [], [], timeout)
                    if rlist:
                        chunk = os.read(out_fd, 4096)
                        if not chunk:
                            break
                        lf.write(chunk)
                        lf.flush()
                        pending += chunk
                        while True:
                            pos_r = pending.find(b"\r")
                            pos_n = pending.find(b"\n")
                            if pos_r == -1 and pos_n == -1:
                                break
                            if pos_r != -1 and (pos_n == -1 or pos_r < pos_n):
                                raw_frame = pending[:pos_r]
                                pending = pending[pos_r + 1 :]
                            else:
                                raw_frame = pending[:pos_n]
                                pending = pending[pos_n + 1 :]
                            clean = _sanitize_stream_line(raw_frame.decode("utf-8", errors="replace"))
                            if clean:
                                next_phase = _infer_archinstall_phase(clean)
                                with state_lock:
                                    collected.append(clean)
                                    if len(collected) > 400:
                                        del collected[:-400]
                                    state["last_line"] = clean
                                    if next_phase is not None:
                                        cur_rank = ARCHINSTALL_PHASE_RANKS.get(state["phase"], 0)
                                        next_rank = ARCHINSTALL_PHASE_RANKS.get(next_phase, 0)
                                        if next_rank >= cur_rank:
                                            state["phase"] = next_phase
                    elif proc.poll() is not None:
                        break
                if pending:
                    clean = _sanitize_stream_line(pending.decode("utf-8", errors="replace"))
                    if clean:
                        next_phase = _infer_archinstall_phase(clean)
                        with state_lock:
                            collected.append(clean)
                            state["last_line"] = clean
                            if next_phase is not None:
                                cur_rank = ARCHINSTALL_PHASE_RANKS.get(state["phase"], 0)
                                next_rank = ARCHINSTALL_PHASE_RANKS.get(next_phase, 0)
                                if next_rank >= cur_rank:
                                    state["phase"] = next_phase
        finally:
            try:
                proc.stdout.close()
            except OSError:
                pass
            with state_lock:
                state["done"] = True

    t = threading.Thread(target=reader_loop, daemon=True)
    t.start()

    last_rendered = ""
    while True:
        with state_lock:
            done = state["done"]
            cur_phase = state["phase"]
            cur_last = state["last_line"]
        stages_map, latest = _read_progress_snapshot(progress_file)
        if latest:
            idx = latest.get("stage_index", "?")
            tot = latest.get("stage_total", len(NOX_STAGES_ORDER))
            st_title = latest.get("title", latest.get("stage", ""))
            op = latest.get("operation", "")
            det = latest.get("detail", "")
            det_s = f" ({det})" if det else ""
            done_cnt = sum(1 for v in stages_map.values() if v.get("state") == "done")
            snap = f"[Nox {idx}/{tot} | concluidas: {done_cnt}/{tot}] {st_title}: {op}{det_s}"
        else:
            snap = f"[Archinstall Base] {cur_phase}" + (f" | {cur_last}" if cur_last else "")

        term_cols = max(60, shutil.get_terminal_size((80, 24)).columns)
        plain_line = _truncate_display_line(f">>> {snap}", term_cols - 1)
        if plain_line != last_rendered:
            colored = f"{theme.purple}>>>{theme.reset}{plain_line[3:]}"
            print(colored, flush=True)
            last_rendered = plain_line
        if done and not t.is_alive():
            break
        time.sleep(0.5)

    rc = proc.wait()
    t.join(timeout=2)
    if nox_log_file.is_file():
        try:
            extra = nox_log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-120:]
            with state_lock:
                collected.extend(extra)
        except OSError:
            pass
    with state_lock:
        return rc, "\n".join(collected[-250:])


# --- Curses Obsidian Purple TUI ---


def _init_curses_colors() -> dict[str, int]:
    pairs = {"header": 0, "accent": 0, "gold": 0, "ok": 0, "err": 0, "sel": 0, "muted": 0}
    if not curses.has_colors():
        return pairs
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK
    # Use high-contrast ANSI pairs on 8/16-color Linux VT consoles (avoiding black-on-brown/yellow)
    # and true Obsidian Purple tones on 256-color terminals.
    if getattr(curses, "COLORS", 8) >= 256:
        curses.init_pair(1, 231, 54)   # white on deep obsidian purple header
        curses.init_pair(2, 141, bg)   # soft violet accent
        curses.init_pair(3, 220, bg)   # gold
        curses.init_pair(4, 78, bg)    # emerald ok
        curses.init_pair(5, 203, bg)   # crisp red warning
        curses.init_pair(6, 231, 92)   # bright white on electric purple selected row
        curses.init_pair(7, 250, bg)   # clean light gray readable muted text
        return {
            "header": curses.color_pair(1) | curses.A_BOLD,
            "accent": curses.color_pair(2) | curses.A_BOLD,
            "gold": curses.color_pair(3) | curses.A_BOLD,
            "ok": curses.color_pair(4) | curses.A_BOLD,
            "err": curses.color_pair(5) | curses.A_BOLD,
            "sel": curses.color_pair(6) | curses.A_BOLD,
            "muted": curses.color_pair(7),
        }
    curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_MAGENTA)
    curses.init_pair(2, curses.COLOR_MAGENTA, bg)
    curses.init_pair(3, curses.COLOR_YELLOW, bg)
    curses.init_pair(4, curses.COLOR_GREEN, bg)
    curses.init_pair(5, curses.COLOR_RED, bg)
    curses.init_pair(6, curses.COLOR_WHITE, curses.COLOR_MAGENTA)
    curses.init_pair(7, curses.COLOR_WHITE, bg)
    return {
        "header": curses.color_pair(1) | curses.A_BOLD,
        "accent": curses.color_pair(2) | curses.A_BOLD,
        "gold": curses.color_pair(3) | curses.A_BOLD,
        "ok": curses.color_pair(4) | curses.A_BOLD,
        "err": curses.color_pair(5) | curses.A_BOLD,
        "sel": curses.color_pair(6) | curses.A_BOLD,
        "muted": curses.color_pair(7),
    }


def _safe_addnstr(stdscr: Any, y: int, x: int, text: str, max_chars: int, attr: int = 0) -> None:
    if max_chars <= 0 or y < 0 or x < 0:
        return
    try:
        stdscr.addnstr(y, x, text, max_chars, attr)
    except curses.error:
        pass


def _wrap_explanation(explanation: str, width: int) -> list[str]:
    out: list[str] = []
    wrap_w = max(30, width)
    for raw_line in explanation.splitlines():
        if not raw_line.strip():
            out.append("")
        else:
            out.extend(textwrap.wrap(raw_line, width=wrap_w, break_long_words=False, replace_whitespace=False) or [raw_line])
    return out


def _tui_draw_frame(
    stdscr: Any,
    colors: dict[str, int],
    step_idx: int,
    step_titles: list[str],
    title: str,
    explanation: str,
    footer_hint: str,
    done_flags: list[bool] | None = None,
) -> int:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()
    w = max(40, max_x - 2)
    banner = f" PROJECT NOX ARCHINSTALL {NOX_RELEASE_VERSION}  |  {title} "
    _safe_addnstr(stdscr, 0, 0, banner.ljust(max(1, max_x - 1)), max_x - 1, colors["header"])

    # Step / readiness indicators on a single row when terminal width permits, colored per pill
    row = 2
    cx = 2
    for i, st in enumerate(step_titles):
        is_done = done_flags[i] if (done_flags and i < len(done_flags)) else (i < step_idx)
        if is_done and i != step_idx:
            pill, attr = f"[✓] {st}", colors["ok"]
        elif i == step_idx:
            pill, attr = f"[▶] {st}", colors["gold"]
        else:
            pill, attr = f"[ ] {st}", colors["muted"]
        if cx > 2 and cx + len(pill) >= max_x - 2:
            row += 1
            cx = 2
        _safe_addnstr(stdscr, row, cx, pill, max(1, max_x - cx - 2), attr)
        cx += len(pill) + 2
    row += 1
    try:
        stdscr.hline(row, 1, curses.ACS_HLINE, max(1, max_x - 2))
    except curses.error:
        pass
    row += 1
    max_expl_row = max(row + 1, max_y // 2)
    for line in _wrap_explanation(explanation, w - 2):
        if row < min(max_expl_row, max_y - 5):
            upper_l = line.upper()
            line_attr = colors["err"] if any(k in upper_l for k in ("APAGAR TUDO", "APAGADAS PERMANENTEMENTE", "AVISO:")) else colors["muted"]
            _safe_addnstr(stdscr, row, 2, line, w - 2, line_attr)
            row += 1
    try:
        stdscr.hline(max(0, max_y - 2), 1, curses.ACS_HLINE, max(1, max_x - 2))
    except curses.error:
        pass
    _safe_addnstr(stdscr, max(0, max_y - 1), 2, footer_hint, w - 2, colors["accent"])
    return row + 1


def _tui_menu(
    stdscr: Any,
    colors: dict[str, int],
    step_idx: int,
    step_titles: list[str],
    title: str,
    explanation: str,
    items: list[dict[str, Any]],
    initial_idx: int = 0,
    allow_back: bool = True,
    done_flags: list[bool] | None = None,
) -> tuple[str, int]:
    if not items:
        return "back", 0
    cur = max(0, min(initial_idx, len(items) - 1))
    top = 0
    while True:
        start_row = _tui_draw_frame(
            stdscr,
            colors,
            step_idx,
            step_titles,
            title,
            explanation,
            "↑/↓: navegar | Enter: selecionar | Esc/b: voltar | q: sair",
            done_flags=done_flags,
        )
        max_y, max_x = stdscr.getmaxyx()
        avail_rows = max(2, (max_y - 3) - start_row)

        # Compute variable item heights (label + optional detail) to keep cursor visible
        def _item_height(it: dict[str, Any]) -> int:
            return 2 if it.get("detail") else 1

        if cur < top:
            top = cur
        while True:
            used = sum(_item_height(items[j]) for j in range(top, cur + 1))
            if used <= avail_rows or top >= cur:
                break
            top += 1

        row = start_row
        rendered_end = top
        for i in range(top, len(items)):
            item = items[i]
            h = _item_height(item)
            if row + 1 > max_y - 3 or (row + h > max_y - 2 and i > top):
                break
            enabled = item.get("enabled", True)
            prefix = "▶ " if i == cur else "  "
            badge = f"[{item['badge']}] " if item.get("badge") else ""
            raw_label = f"{prefix}{badge}{item['label']}"
            row_w = max(10, max_x - 6)
            label = raw_label.ljust(row_w) if i == cur else raw_label
            attr = colors["sel"] if i == cur else (colors["muted"] if not enabled else curses.A_NORMAL)
            _safe_addnstr(stdscr, row, 3, label, row_w, attr)
            row += 1
            detail = item.get("detail", "")
            if detail and row < max_y - 2:
                _safe_addnstr(stdscr, row, 7, detail, max_x - 10, colors["muted"])
                row += 1
            rendered_end = i + 1

        if len(items) > (rendered_end - top):
            scroll_hint = f"[{cur + 1}/{len(items)}]"
            _safe_addnstr(stdscr, max(0, max_y - 3), max(2, max_x - len(scroll_hint) - 3), scroll_hint, len(scroll_hint), colors["gold"])

        stdscr.refresh()
        ch = stdscr.getch()
        if ch in (curses.KEY_UP, ord("k")):
            cur = (cur - 1) % len(items)
        elif ch in (curses.KEY_DOWN, ord("j")):
            cur = (cur + 1) % len(items)
        elif ch == curses.KEY_PPAGE:
            cur = max(0, cur - 5)
        elif ch == curses.KEY_NPAGE:
            cur = min(len(items) - 1, cur + 5)
        elif ch in (10, 13, curses.KEY_ENTER):
            if items[cur].get("enabled", True):
                return "ok", cur
        elif ch in (27, ord("b")) and allow_back:
            return "back", cur
        elif ch == ord("q"):
            return "quit", cur


def _tui_checklist(
    stdscr: Any,
    colors: dict[str, int],
    step_idx: int,
    step_titles: list[str],
    title: str,
    explanation: str,
    items: list[dict[str, Any]],
    selected_ids: set[str],
    min_selected: int = 0,
    done_flags: list[bool] | None = None,
) -> tuple[str, set[str]]:
    cur = 0
    top = 0
    chosen = set(selected_ids)
    err_msg = ""
    while True:
        start_row = _tui_draw_frame(
            stdscr,
            colors,
            step_idx,
            step_titles,
            f"{title} ({len(chosen)} selecionado(s))",
            explanation,
            "↑/↓: navegar | Espaco: marcar/desmarcar | Enter: confirmar | Esc/b: cancelar",
            done_flags=done_flags,
        )
        max_y, max_x = stdscr.getmaxyx()
        avail_rows = max(2, (max_y - 4) - start_row)

        if cur < top:
            top = cur
        while True:
            used = sum(2 if items[j].get("detail") else 1 for j in range(top, cur + 1))
            if used <= avail_rows or top >= cur:
                break
            top += 1

        row = start_row
        for i in range(top, len(items)):
            item = items[i]
            h = 2 if item.get("detail") else 1
            if row + 1 > max_y - 3 or (row + h > max_y - 3 and i > top):
                break
            enabled = item.get("enabled", True)
            mark = "[x]" if item["id"] in chosen else ("[ ]" if enabled else "[-]")
            prefix = "▶ " if i == cur else "  "
            label = f"{prefix}{mark} {item['label']}"
            attr = colors["sel"] if i == cur else (colors["muted"] if not enabled else curses.A_NORMAL)
            _safe_addnstr(stdscr, row, 3, label, max_x - 6, attr)
            row += 1
            detail = item.get("detail", "")
            if detail and row < max_y - 3:
                _safe_addnstr(stdscr, row, 9, detail, max_x - 12, colors["muted"])
                row += 1
        if err_msg:
            _safe_addnstr(stdscr, max(0, max_y - 3), 3, f"AVISO: {err_msg}", max_x - 6, colors["err"])
        stdscr.refresh()
        ch = stdscr.getch()
        if ch in (curses.KEY_UP, ord("k")):
            cur = (cur - 1) % len(items)
            err_msg = ""
        elif ch in (curses.KEY_DOWN, ord("j")):
            cur = (cur + 1) % len(items)
            err_msg = ""
        elif ch == ord(" "):
            item = items[cur]
            if not item.get("enabled", True):
                err_msg = "Opcao indisponivel neste modo."
            elif item["id"] in chosen:
                if len(chosen) <= min_selected:
                    err_msg = f"Mantenha pelo menos {min_selected} item selecionado."
                else:
                    chosen.remove(item["id"])
                    err_msg = ""
            else:
                chosen.add(item["id"])
                err_msg = ""
        elif ch in (10, 13, curses.KEY_ENTER):
            if len(chosen) < min_selected:
                err_msg = f"Selecione pelo menos {min_selected} item."
                continue
            return "ok", chosen
        elif ch in (27, ord("b")):
            return "back", selected_ids
        elif ch == ord("q"):
            return "quit", selected_ids


def _tui_prompt_input(
    stdscr: Any,
    colors: dict[str, int],
    step_idx: int,
    step_titles: list[str],
    title: str,
    explanation: str,
    prompt_label: str,
    default_val: str = "",
    secret: bool = False,
    validator: Any = None,
    allow_back: bool = True,
) -> tuple[str, str]:
    buf = default_val
    err_msg = ""
    while True:
        start_row = _tui_draw_frame(
            stdscr,
            colors,
            step_idx,
            step_titles,
            title,
            explanation,
            "Digite e pressione Enter | Esc: voltar | Backspace: apagar",
        )
        max_y, max_x = stdscr.getmaxyx()
        _safe_addnstr(stdscr, start_row + 1, 3, prompt_label, max_x - 6, colors["gold"])
        shown = ("*" * len(buf)) if secret else buf
        _safe_addnstr(stdscr, start_row + 2, 3, f"> {shown}_", max_x - 6, curses.A_BOLD)
        if err_msg:
            _safe_addnstr(stdscr, min(max(0, max_y - 2), start_row + 4), 3, f"ERRO: {err_msg}", max_x - 6, colors["err"])
        stdscr.refresh()
        try:
            ch = stdscr.get_wch()
        except curses.error:
            continue
        if ch in ("\x1b", 27) and allow_back:
            return "back", ""
        if ch in ("\n", "\r", 10, 13, curses.KEY_ENTER):
            if validator is None:
                return "ok", buf.strip()
            ok, res = validator(buf)
            if ok:
                return "ok", res
            err_msg = res
        elif ch in (curses.KEY_BACKSPACE, "\x7f", "\b", 127, 8):
            buf = buf[:-1]
            err_msg = ""
        elif isinstance(ch, str) and ch.isprintable():
            buf += ch
            err_msg = ""


def _sync_profile_badge(state: dict[str, Any]) -> None:
    is_default = (
        state["kernels"] == ["linux-cachyos"]
        and state["default_kernel"] == "linux-cachyos"
        and not state["optional_packages"]
        and state["btrfs_compression"] == "zstd"
        and state["swap_mode"] == "auto"
        and state["hardware_peripherals"] == "auto"
        and state["cpu_profile"] == "auto"
    )
    if state.get("profile_name") != "nox-custom-manual":
        state["profile_name"] = "nox-default" if is_default else "nox-custom"


def _run_curses_wizard(
    disks: list[dict[str, Any]],
    net_diag: list[dict[str, Any]],
    base_cfg: dict[str, Any],
    config_mode_label: str,
    payload_url: str,
    payload_sha: str,
    archinstall_ver: str,
    cli_args: argparse.Namespace | None = None,
) -> dict[str, Any] | None:
    step_titles = [
        "Disco",
        "Conta",
        "Hostname",
        "Regiao",
        "Extras",
        "Resumo",
    ]

    def _done_flags(st: dict[str, Any]) -> list[bool]:
        return [
            bool(st["disk"] and st["disk_confirmed_name"] == st["disk"]["name"]),
            bool(st["username"] and st["password"]),
            True,
            True,
            True,
            False,
        ]

    def _pick_disk_and_confirm(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> bool:
        items = []
        cur_idx = 0
        for idx_d, d in enumerate(disks):
            kind = "USB/REMOVIVEL" if d["removable"] else "INTERNO"
            mnt = f" | MONTADO: {','.join(d['mounts'])}" if d["mounts"] else ""
            items.append(
                {
                    "label": f"[{kind}] {d['path']} ({d['size_gib']:.1f} GiB) — {d['model']} [{d['tran']}]",
                    "detail": f"Serial: {d['serial'] or 'N/A'}{mnt}",
                    "enabled": not bool(d["mounts"]),
                }
            )
            if st["disk"] and st["disk"]["path"] == d["path"]:
                cur_idx = idx_d
        act, idx = _tui_menu(
            stdscr,
            colors,
            0,
            step_titles,
            "Selecao de Disco",
            "Ao escolher um disco, TODAS as particoes dele serao apagadas para criar /boot (4 GiB) e Btrfs.\nDiscos com particoes montadas ou a midia da ISO ficam protegidos.",
            items,
            initial_idx=cur_idx,
            done_flags=_done_flags(st),
        )
        if act != "ok":
            return False
        chosen = disks[idx]
        act_c, _typed = _tui_prompt_input(
            stdscr,
            colors,
            0,
            step_titles,
            "Confirmacao Destrutiva",
            f"Disco alvo: {chosen['path']} ({chosen['size_gib']:.1f} GiB | {chosen['model']})\nAVISO: Todos os dados deste disco serao apagados permanentemente!",
            f"Digite exatamente '{chosen['name']}' para confirmar:",
            validator=lambda s: (True, s.strip()) if s.strip() == chosen["name"] else (False, f"Digite exatamente '{chosen['name']}'."),
        )
        if act_c != "ok":
            return False
        st["disk"] = chosen
        st["disk_confirmed_name"] = chosen["name"]
        return True

    def _pick_account(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> bool:
        act, uname = _tui_prompt_input(
            stdscr,
            colors,
            1,
            step_titles,
            "Conta de Usuario",
            "Usuario = sua conta pessoal de login e administracao via sudo (o root fica bloqueado por seguranca).",
            "Nome de usuario (minusculas, ex: awerkori):",
            default_val=st["username"],
            validator=validate_username,
        )
        if act != "ok":
            return False
        act1, pw1 = _tui_prompt_input(
            stdscr,
            colors,
            1,
            step_titles,
            "Senha do Usuario",
            f"Defina a senha para '{uname}' (tambem autoriza sudo; gravada apenas em tmpfs RAM).",
            f"Senha para '{uname}':",
            secret=True,
            validator=lambda s: (True, s) if s else (False, "A senha nao pode ficar vazia."),
        )
        if act1 != "ok":
            return False
        act2, _pw2 = _tui_prompt_input(
            stdscr,
            colors,
            1,
            step_titles,
            "Confirmar Senha",
            "Repita a senha para evitar erros de digitacao.",
            "Confirme a senha:",
            secret=True,
            validator=lambda s: (True, s) if s == pw1 else (False, "As senhas nao coincidem."),
        )
        if act2 != "ok":
            return False
        st["username"] = uname
        st["password"] = pw1
        return True

    def _menu_storage(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> None:
        while True:
            act, idx = _tui_menu(
                stdscr,
                colors,
                4,
                step_titles,
                "Armazenamento Btrfs & @swap",
                "Padrao Nox recomendado: compress=zstd e @swap=auto (+ ZRAM). Altere apenas se desejar personalizar.",
                [
                    {"label": f"Compressao Btrfs : {st['btrfs_compression']}", "detail": "Nivel zstd dos subvolumes Btrfs."},
                    {"label": f"Politica @swap   : {st['swap_mode']}", "detail": "Tamanho do swapfile Btrfs complementar ao ZRAM."},
                    {"label": "Voltar", "detail": ""},
                ],
                done_flags=_done_flags(st),
            )
            if act != "ok" or idx == 2:
                return
            if idx == 0:
                c_items = [{"label": lbl, "detail": code, "value": code} for code, lbl in BTRFS_COMPRESSION_OPTIONS]
                c_init = next((i for i, (c, _) in enumerate(BTRFS_COMPRESSION_OPTIONS) if c == st["btrfs_compression"]), 0)
                a_c, ci = _tui_menu(stdscr, colors, 4, step_titles, "Compressao Btrfs", "Escolha o nivel zstd da particao raiz.", c_items, initial_idx=c_init, done_flags=_done_flags(st))
                if a_c == "ok":
                    st["btrfs_compression"] = c_items[ci]["value"]
            elif idx == 1:
                s_items = [{"label": lbl, "detail": f"modo={code}", "value": code} for code, lbl in SWAP_MODE_OPTIONS]
                s_init = next((i for i, (c, _) in enumerate(SWAP_MODE_OPTIONS) if c == st["swap_mode"]), 0)
                a_s, si = _tui_menu(stdscr, colors, 4, step_titles, "Politica de @swap", "Controla o tamanho do swapfile em @swap + ZRAM.", s_items, initial_idx=s_init, done_flags=_done_flags(st))
                if a_s == "ok":
                    st["swap_mode"] = s_items[si]["value"]
            _sync_profile_badge(st)

    def _menu_region(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> None:
        while True:
            act, idx = _tui_menu(
                stdscr,
                colors,
                3,
                step_titles,
                "Idioma, Teclado e Fuso Horario",
                "Ajuste idioma (fallback en_US.UTF-8 sempre incluido), layout do teclado e fuso horario.",
                [
                    {"label": f"Idioma / Locale : {st['locale']}", "detail": "Idioma principal e formato regional."},
                    {"label": f"Layout Teclado  : {st['keyboard']}", "detail": "Usado no console TTY, Greeter e Umbriel."},
                    {"label": f"Fuso Horario    : {st['timezone']}", "detail": "Relogio do sistema, Snapper e Pollen Desktop."},
                    {"label": "Voltar ao Menu Principal", "detail": ""},
                ],
                done_flags=_done_flags(st),
            )
            if act != "ok" or idx == 3:
                return
            if idx == 0:
                loc_items = [{"label": lbl, "detail": code, "value": code} for code, lbl in LOCALE_PRESETS]
                loc_items.append({"label": "Outro locale (digitar manualmente)", "detail": "Ex: en_GB.UTF-8", "value": "__custom__"})
                act_l, l_idx = _tui_menu(stdscr, colors, 3, step_titles, "Idioma e Localizacao", "Escolha um preset ou digite manualmente.", loc_items, done_flags=_done_flags(st))
                if act_l == "ok":
                    chosen_loc = loc_items[l_idx]["value"]
                    if chosen_loc == "__custom__":
                        a_c, custom_loc = _tui_prompt_input(stdscr, colors, 3, step_titles, "Locale Personalizado", "Informe um locale UTF-8 valido.", "Locale:", default_val=st["locale"], validator=validate_locale)
                        if a_c == "ok":
                            st["locale"] = custom_loc
                    else:
                        st["locale"] = chosen_loc
            elif idx == 1:
                kb_items = [{"label": p["label"], "detail": f"console={p['vconsole']} xkb={p['xkb_layout']}({p['xkb_variant'] or 'padrao'})", "value": p["id"]} for p in KEYBOARD_PRESETS]
                kb_init = next((i for i, p in enumerate(KEYBOARD_PRESETS) if p["id"] == st["keyboard"]), 0)
                act_k, k_idx = _tui_menu(stdscr, colors, 3, step_titles, "Layout de Teclado", "Configura teclado no console e no Umbriel.", kb_items, initial_idx=kb_init, done_flags=_done_flags(st))
                if act_k == "ok":
                    st["keyboard"] = kb_items[k_idx]["value"]
            elif idx == 2:
                tz_items = [{"label": lbl, "detail": code, "value": code} for code, lbl in TIMEZONE_PRESETS]
                tz_items.append({"label": "Outro fuso horario (digitar manualmente)", "detail": "Ex: America/Fortaleza", "value": "__custom__"})
                act_t, t_idx = _tui_menu(stdscr, colors, 3, step_titles, "Fuso Horario", "Escolha um fuso ou digite manualmente.", tz_items, done_flags=_done_flags(st))
                if act_t == "ok":
                    chosen_tz = tz_items[t_idx]["value"]
                    if chosen_tz == "__custom__":
                        a_tz, custom_tz = _tui_prompt_input(stdscr, colors, 3, step_titles, "Fuso Personalizado", "Informe uma zona IANA valida.", "Fuso horario:", default_val=st["timezone"], validator=validate_timezone)
                        if a_tz == "ok":
                            st["timezone"] = custom_tz
                    else:
                        st["timezone"] = chosen_tz

    def _menu_hardware(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> None:
        while True:
            eff_cpu = detect_cpu_profile_default() if st["cpu_profile"] == "auto" else st["cpu_profile"]
            act, idx = _tui_menu(
                stdscr,
                colors,
                4,
                step_titles,
                "Perfil de Hardware (CPU & Perifericos)",
                "Padrao Nox detecta automaticamente a CPU (znver4/v4) e inclui regras Fuxi H3 / 8BitDo / monitores.",
                [
                    {"label": f"Perfil de CPU   : {st['cpu_profile']} (efetivo: {eff_cpu})", "detail": "Tier de otimizacao CachyOS."},
                    {"label": f"Perifericos Nox : {st['hardware_peripherals']}", "detail": "Regras udev/WirePlumber especificas ou genericas."},
                    {"label": "Voltar", "detail": ""},
                ],
                done_flags=_done_flags(st),
            )
            if act != "ok" or idx == 2:
                return
            if idx == 0:
                cpu_items = [
                    {"label": f"Automatico (detectado: {detect_cpu_profile_default()})", "detail": "Seleciona znver4 ou x86-64-v4 conforme CPU.", "value": "auto"},
                    {"label": "AMD Zen 4 / Zen 5 (znver4)", "detail": "Otimizacoes especificas znver4.", "value": "zen4"},
                    {"label": "Generico x86-64-v4", "detail": "Compativel com CPUs x86-64-v4 fora Zen 4/5.", "value": "generic-v4"},
                ]
                a_c, ci = _tui_menu(stdscr, colors, 4, step_titles, "Perfil de CPU", "Escolha o tier de pacotes CachyOS.", cpu_items, done_flags=_done_flags(st))
                if a_c == "ok":
                    st["cpu_profile"] = cpu_items[ci]["value"]
            elif idx == 1:
                hw_items = [{"label": lbl, "detail": f"modo={code}", "value": code} for code, lbl in HARDWARE_PERIPHERALS_OPTIONS]
                a_h, hi = _tui_menu(stdscr, colors, 4, step_titles, "Perifericos & Hardware", "Define inclusao das regras udev/WirePlumber especificas.", hw_items, done_flags=_done_flags(st))
                if a_h == "ok":
                    st["hardware_peripherals"] = hw_items[hi]["value"]
            _sync_profile_badge(st)

    def _menu_optional_packages(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> None:
        chosen_set = set(st["optional_packages"])
        while True:
            items = []
            for cat in OPTIONAL_PACKAGE_CATEGORIES:
                cat_pkgs = [p["pkg"] for p in cat["packages"]]
                cnt = sum(1 for p in cat_pkgs if p in chosen_set)
                items.append(
                    {
                        "label": f"{cat['title']}  [{cnt}/{len(cat_pkgs)} selecionado(s)]",
                        "detail": cat["detail"],
                        "cat": cat,
                    }
                )
            items.append({"label": "Limpar todos os aplicativos opcionais", "detail": f"Atualmente: {len(chosen_set)} selecionado(s).", "cat": "clear"})
            items.append({"label": "Voltar", "detail": "", "cat": None})
            act, idx = _tui_menu(
                stdscr,
                colors,
                4,
                step_titles,
                "Aplicativos Opcionais",
                "Nenhum app extra e instalado por padrao. Selecione apenas o que desejar incluir.",
                items,
                done_flags=_done_flags(st),
            )
            if act != "ok":
                return
            sel_cat = items[idx]["cat"]
            if sel_cat is None:
                return
            if sel_cat == "clear":
                chosen_set.clear()
            else:
                cat_pkgs = [p["pkg"] for p in sel_cat["packages"]]
                sub_items = [
                    {
                        "id": p["pkg"],
                        "label": f"{p['pkg']}  ({p['source']})",
                        "detail": p["desc"],
                        "enabled": True,
                    }
                    for p in sel_cat["packages"]
                ]
                cur_cat_sel = {p for p in cat_pkgs if p in chosen_set}
                a_sub, new_cat_sel = _tui_checklist(
                    stdscr,
                    colors,
                    4,
                    step_titles,
                    sel_cat["title"],
                    sel_cat["detail"],
                    sub_items,
                    cur_cat_sel,
                    min_selected=0,
                    done_flags=_done_flags(st),
                )
                if a_sub == "ok":
                    for p in cat_pkgs:
                        chosen_set.discard(p)
                    chosen_set.update(new_cat_sel)
            st["optional_packages"] = [
                p["pkg"]
                for cat in OPTIONAL_PACKAGE_CATEGORIES
                for p in cat["packages"]
                if p["pkg"] in chosen_set
            ]
            _sync_profile_badge(st)

    def _menu_additional_options(stdscr: Any, colors: dict[str, int], st: dict[str, Any]) -> None:
        net_ok = sum(1 for d in net_diag if d.get("ok"))
        net_total = len(net_diag)
        net_lbl = f"{net_ok}/{net_total} checks OK" if net_total else "Preflight OK / --dry-run"
        while True:
            eff_cpu = detect_cpu_profile_default() if st["cpu_profile"] == "auto" else st["cpu_profile"]
            opt_cnt = len(st["optional_packages"])
            opt_txt = f"{opt_cnt} selecionado(s)" if opt_cnt else "nenhum (padrao limpo)"
            items = [
                {"label": f"Aplicativos Opcionais   : {opt_txt}", "detail": "Escolha opcional por categorias (Steam, Discord, OBS, IDEs).", "action": "optional"},
                {"label": f"Armazenamento Btrfs/@swap : compress={st['btrfs_compression']} | @swap={st['swap_mode']}", "detail": "Compressao Btrfs e politica de swapfile (padrao recomendado).", "action": "storage"},
                {"label": f"Hardware (CPU/Perifericos): {st['cpu_profile']} ({eff_cpu}) | hw={st['hardware_peripherals']}", "detail": "Otimizacao CachyOS e regras especificas dos perifericos.", "action": "hardware"},
                {"label": f"Rede & O que o Nox instala: {net_lbl}", "detail": "Kernel unico linux-cachyos, Limine + Snapper + sbctl, Pollen Desktop.", "action": "info"},
                {"label": "Restaurar padroes recomendados Nox", "detail": "Mantem disco, conta e hostname; restaura extras ao padrao.", "action": "reset"},
                {"label": "Voltar ao Menu Principal", "detail": "", "action": "back"},
            ]
            act, idx = _tui_menu(
                stdscr,
                colors,
                4,
                step_titles,
                "Opcoes Adicionais (Opcional)",
                "Os padroes homologados do Nox ja estao selecionados. Ajuste somente o que quiser personalizar.",
                items,
                done_flags=_done_flags(st),
            )
            if act != "ok":
                return
            action = items[idx]["action"]
            if action == "back":
                return
            if action == "optional":
                _menu_optional_packages(stdscr, colors, st)
            elif action == "storage":
                _menu_storage(stdscr, colors, st)
            elif action == "hardware":
                _menu_hardware(stdscr, colors, st)
            elif action == "info":
                info_items = [
                    {
                        "label": f"[{'OK' if item['ok'] else 'FALHA'}] {item['name']}",
                        "detail": f"{item['detail']}" + (f" -> {item['hint']}" if item.get("hint") else ""),
                        "enabled": True,
                    }
                    for item in (net_diag or [{"name": "Preflight", "ok": True, "detail": "Sem falhas reportadas (--skip-net-check/--dry-run)", "hint": ""}])
                ]
                info_expl = (
                    f"Configuracao : {config_mode_label} | Archinstall {archinstall_ver}\n"
                    "Sistema base : kernel unico linux-cachyos + Limine (Snapper + sbctl) + Pollen Desktop Obsidian Purple.\n"
                    "Kernels extras no futuro: suportados pos-instalacao via pacman + nox-kernel-ctl (ver docs/KERNELS-AND-EAC.md)."
                )
                _tui_menu(stdscr, colors, 4, step_titles, "Rede & Arquitetura do Sistema", info_expl, info_items, done_flags=_done_flags(st))
            elif action == "reset":
                defaults = build_default_install_state(base_cfg, cli_args)
                for k in ("cpu_profile", "bootloader", "kernels", "default_kernel", "optional_packages", "btrfs_compression", "swap_mode", "hardware_peripherals", "profile_name"):
                    st[k] = defaults[k]

    def _wizard(stdscr: Any) -> dict[str, Any] | None:
        try:
            curses.set_escdelay(25)
        except Exception:
            pass
        curses.curs_set(0)
        stdscr.keypad(True)
        colors = _init_curses_colors()
        state = build_default_install_state(base_cfg, cli_args)
        last_idx = 0

        while True:
            d = state["disk"]
            disk_ok = bool(d and state["disk_confirmed_name"] == d["name"])
            disk_txt = f"{d['path']} ({d['size_gib']:.1f} GiB) [CONFIRMADO]" if disk_ok else "[PENDENTE — obrigatorio]"
            user_ok = bool(state["username"] and state["password"])
            user_txt = f"{state['username']} (sudo)" if user_ok else "[PENDENTE — obrigatorio]"
            extras_parts = []
            if state["optional_packages"]:
                extras_parts.append(f"{len(state['optional_packages'])} app(s)")
            if state["btrfs_compression"] != "zstd" or state["swap_mode"] != "auto":
                extras_parts.append(f"{state['btrfs_compression']}/{state['swap_mode']}")
            if state["cpu_profile"] != "auto" or state["hardware_peripherals"] != "auto":
                extras_parts.append(f"{state['cpu_profile']}/{state['hardware_peripherals']}")
            extras_txt = ", ".join(extras_parts) if extras_parts else "padrao Nox recomendado"

            menu_items = [
                {"label": f"Disco de Instalacao   : {disk_txt}", "detail": "Seleciona o SSD alvo e confirma apagamento destrutivo.", "action": "disk"},
                {"label": f"Conta de Usuario      : {user_txt}", "detail": "Cria usuario comum com sudo (conta root bloqueada).", "action": "account"},
                {"label": f"Nome do Computador    : {state['hostname']}", "detail": "Hostname na rede e terminal (padrao: Nox-Device-PC).", "action": "hostname"},
                {"label": f"Idioma/Teclado/Fuso   : {state['locale']} | {state['keyboard']} | {state['timezone']}", "detail": "Localizacao, layout de teclado e fuso horario.", "action": "region"},
                {"label": f"Opcoes Adicionais     : {extras_txt}", "detail": "Apps opcionais, armazenamento Btrfs/@swap, hardware e rede.", "action": "extras"},
                {"label": ">>> INSTALAR PROJECT NOX AGORA <<<", "detail": "Revisa o resumo completo e inicia a instalacao.", "action": "install"},
                {"label": "Cancelar e Sair", "detail": "Sai sem modificar nenhum disco.", "action": "quit"},
            ]

            expl = (
                f"Nox Padrao: kernel unico linux-cachyos + Limine (Snapper + sbctl) + Pollen Desktop Obsidian Purple.\n"
                f"Payload {payload_sha[:10]}... | Navegue livremente pelas opcoes e selecione INSTALAR quando estiver pronto."
            )
            cur_step = 5 if (disk_ok and user_ok) else (0 if not disk_ok else 1)
            act, idx = _tui_menu(
                stdscr,
                colors,
                cur_step,
                step_titles,
                "Menu Principal (Obsidian Purple)",
                expl,
                menu_items,
                initial_idx=last_idx,
                allow_back=False,
                done_flags=_done_flags(state),
            )
            last_idx = idx
            if act == "quit":
                return None
            choice = menu_items[idx]["action"]
            if choice == "quit":
                return None
            if choice == "disk":
                _pick_disk_and_confirm(stdscr, colors, state)
            elif choice == "account":
                _pick_account(stdscr, colors, state)
            elif choice == "hostname":
                act_h, host = _tui_prompt_input(
                    stdscr,
                    colors,
                    2,
                    step_titles,
                    "Nome do Computador (Hostname)",
                    "Hostname identifica este computador na rede e no terminal (diferente do usuario).\nSugestao padrao: 'Nox-Device-PC' — altere livremente se quiser.",
                    "Hostname do sistema:",
                    default_val=state["hostname"],
                    validator=validate_hostname,
                )
                if act_h == "ok":
                    state["hostname"] = host
            elif choice == "region":
                _menu_region(stdscr, colors, state)
            elif choice == "extras":
                _menu_additional_options(stdscr, colors, state)
            elif choice == "install":
                if not (state["disk"] and state["disk_confirmed_name"] == state["disk"]["name"]):
                    if not _pick_disk_and_confirm(stdscr, colors, state):
                        continue
                if not (state["username"] and state["password"]):
                    if not _pick_account(stdscr, colors, state):
                        continue
                d_final = state["disk"]
                eff_cpu = detect_cpu_profile_default() if state["cpu_profile"] == "auto" else state["cpu_profile"]
                summary = (
                    f"Disco alvo     : {d_final['path']} ({d_final['model']}, {d_final['size_gib']:.1f} GiB) — APAGAR TUDO\n"
                    f"Usuario / Host : {state['username']} (sudo/wheel, root bloqueado) @ {state['hostname']}\n"
                    f"Idioma / Teclado: {state['locale']} | {state['keyboard']} | Fuso: {state['timezone']}\n"
                    f"Sistema Nox    : linux-cachyos (unico) | Limine (Snapper + sbctl) | Pollen Desktop\n"
                    f"Extras         : Btrfs={state['btrfs_compression']} | @swap={state['swap_mode']} | CPU={eff_cpu} | Apps={', '.join(state['optional_packages']) or 'nenhum'}"
                )
                act_f, f_idx = _tui_menu(
                    stdscr,
                    colors,
                    5,
                    step_titles,
                    "Resumo Final Antes de Formatar",
                    summary,
                    [
                        {"label": "CONFIRMAR E INICIAR INSTALACAO AGORA", "detail": "Apagara o disco confirmado e instalara o Project Nox.", "enabled": True},
                        {"label": "Voltar ao Menu Principal", "detail": "Permite revisar ou editar qualquer opcao antes de formatar.", "enabled": True},
                        {"label": "Cancelar instalacao e sair", "detail": "Encerra sem modificar discos.", "enabled": True},
                    ],
                    done_flags=_done_flags(state),
                )
                if act_f == "quit" or (act_f == "ok" and f_idx == 2):
                    return None
                if act_f == "ok" and f_idx == 0:
                    return state

    return curses.wrapper(_wizard)


def _run_linear_wizard(
    disks: list[dict[str, Any]],
    net_diag: list[dict[str, Any]],
    base_cfg: dict[str, Any],
    config_mode_label: str,
    payload_url: str,
    payload_sha: str,
    archinstall_ver: str,
    theme: ThemePalette,
    cli_args: argparse.Namespace,
) -> dict[str, Any] | None:
    print(theme.header("Menu Interativo (Modo Texto)", "Instalacao enxuta e personalizavel do Project Nox"))
    print(f"  * Sistema padrao : linux-cachyos (unico) + Limine (Snapper + sbctl) + Pollen Desktop")
    print(f"  * Configuracao   : {config_mode_label}")
    print(f"  * Payload        : {payload_url} ({payload_sha[:16]}...) | Archinstall {archinstall_ver}")
    if net_diag:
        for item in net_diag:
            tag = f"{theme.green}OK{theme.reset}" if item["ok"] else f"{theme.red}FALHA{theme.reset}"
            print(f"  [{tag}] {item['name']}: {item['detail']}")

    state = build_default_install_state(base_cfg, cli_args)

    def _linear_pick_disk() -> None:
        print("\nDiscos disponiveis (o disco escolhido sera formatado em GPT + Btrfs):")
        for idx, d in enumerate(disks, 1):
            kind_tag = "USB/REMOVIVEL" if d["removable"] else "INTERNO"
            mnt_str = f" | MONTADO: {','.join(d['mounts'])}" if d["mounts"] else ""
            print(f"  [{idx}] [{kind_tag}] {d['path']} ({d['size_gib']:.1f} GiB) | {d['model']} [{d['tran']}]{mnt_str}")
        while True:
            raw = input("Numero do disco alvo (ou Enter para cancelar): ").strip()
            if not raw:
                return
            if not raw.isdigit() or not (1 <= int(raw) <= len(disks)):
                print("Selecao invalida.")
                continue
            cand = disks[int(raw) - 1]
            if cand["mounts"]:
                print(f"AVISO: '{cand['path']}' possui particoes montadas ({', '.join(cand['mounts'])}).")
                continue
            confirm_name = input(f"CONFIRMACAO DESTRUTIVA — Digite exatamente '{cand['name']}' para confirmar apagar tudo: ").strip()
            if confirm_name != cand["name"]:
                print("Confirmacao nao corresponde. Disco nao confirmado.")
                return
            state["disk"] = cand
            state["disk_confirmed_name"] = cand["name"]
            return

    def _linear_pick_account() -> None:
        while True:
            raw_user = input(f"Nome de usuario [{state['username'] or 'ex: awerkori'}]: ").strip() or state["username"]
            ok, res = validate_username(raw_user)
            if ok:
                uname = res
                break
            print(f"Nome invalido: {res}")
        while True:
            pw1 = getpass.getpass(f"Senha para '{uname}' (sudo): ")
            if not pw1:
                print("A senha nao pode ficar vazia.")
                continue
            pw2 = getpass.getpass("Confirme a senha: ")
            if pw1 != pw2:
                print("As senhas nao coincidem.")
                continue
            state["username"] = uname
            state["password"] = pw1
            return

    def _linear_pick_optional() -> None:
        chosen = set(state["optional_packages"])
        print("\nCategorias de aplicativos opcionais (Padrao Nox: nenhum selecionado):")
        flat: list[tuple[str, str, str]] = []
        idx_num = 1
        for cat in OPTIONAL_PACKAGE_CATEGORIES:
            print(f"  -- {cat['title']} --")
            for p in cat["packages"]:
                mark = "x" if p["pkg"] in chosen else " "
                print(f"  [{idx_num:2d}] [{mark}] {p['pkg']} ({p['source']}) — {p['desc']}")
                flat.append((cat["id"], p["pkg"], p["desc"]))
                idx_num += 1
        raw = input("Digite os numeros separados por virgula para alternar, 'limpar' ou Enter para voltar: ").strip().lower()
        if not raw:
            return
        if raw == "limpar":
            chosen.clear()
        else:
            for tok in raw.replace(" ", ",").split(","):
                if tok.isdigit():
                    pos = int(tok)
                    if 1 <= pos <= len(flat):
                        pkg = flat[pos - 1][1]
                        if pkg in chosen:
                            chosen.remove(pkg)
                        else:
                            chosen.add(pkg)
        state["optional_packages"] = [p for _, p, _ in flat if p in chosen]
        _sync_profile_badge(state)

    def _linear_additional_options() -> None:
        while True:
            eff_cpu = detect_cpu_profile_default() if state["cpu_profile"] == "auto" else state["cpu_profile"]
            print("\n--- Opcoes Adicionais (Opcional) ---")
            print(f"  [1] Aplicativos opcionais : {', '.join(state['optional_packages']) or 'nenhum'}")
            print(f"  [2] Armazenamento Btrfs   : compress={state['btrfs_compression']} | @swap={state['swap_mode']}")
            print(f"  [3] Perfil de hardware    : cpu={state['cpu_profile']} ({eff_cpu}) | hw={state['hardware_peripherals']}")
            print("  [4] Restaurar padroes recomendados Nox")
            print("  [0] Voltar ao menu principal")
            sub = input("Escolha [0-4]: ").strip()
            if sub in {"", "0"}:
                return
            if sub == "1":
                _linear_pick_optional()
            elif sub == "2":
                c_in = input(f"Compressao Btrfs (zstd / zstd:1 / zstd:6) [{state['btrfs_compression']}]: ").strip() or state["btrfs_compression"]
                if c_in in ALLOWED_BTRFS_COMPRESSIONS:
                    state["btrfs_compression"] = c_in
                s_in = input(f"Modo @swap (auto / zram-only / 16g / 32g) [{state['swap_mode']}]: ").strip() or state["swap_mode"]
                if s_in in ALLOWED_SWAP_MODES:
                    state["swap_mode"] = s_in
                _sync_profile_badge(state)
            elif sub == "3":
                raw_c = input(f"Perfil CPU (auto / zen4 / generic-v4) [{state['cpu_profile']}]: ").strip() or state["cpu_profile"]
                if raw_c in ("auto", "zen4", "generic-v4"):
                    state["cpu_profile"] = raw_c
                raw_hw = input(f"Perifericos Nox (auto / generic) [{state['hardware_peripherals']}]: ").strip() or state["hardware_peripherals"]
                if raw_hw in ALLOWED_HW_PERIPHERALS:
                    state["hardware_peripherals"] = raw_hw
                _sync_profile_badge(state)
            elif sub == "4":
                defaults = build_default_install_state(base_cfg, cli_args)
                for k in ("cpu_profile", "bootloader", "kernels", "default_kernel", "optional_packages", "btrfs_compression", "swap_mode", "hardware_peripherals", "profile_name"):
                    state[k] = defaults[k]

    while True:
        d = state["disk"]
        disk_ok = bool(d and state["disk_confirmed_name"] == d["name"])
        eff_cpu = detect_cpu_profile_default() if state["cpu_profile"] == "auto" else state["cpu_profile"]
        print("\n" + "=" * 72)
        print("  PROJECT NOX ARCHINSTALL — MENU PRINCIPAL")
        print("=" * 72)
        print(f"  [1] Disco de destino    : {d['path'] + ' [CONFIRMADO]' if disk_ok else '[PENDENTE]'}")
        print(f"  [2] Usuario & Senha     : {state['username'] + ' (sudo)' if (state['username'] and state['password']) else '[PENDENTE]'}")
        print(f"  [3] Hostname            : {state['hostname']}")
        print(f"  [4] Idioma/Teclado/Fuso : {state['locale']} | {state['keyboard']} | {state['timezone']}")
        print(f"  [5] Opcoes adicionais   : apps={len(state['optional_packages'])} | btrfs={state['btrfs_compression']} | @swap={state['swap_mode']} | {eff_cpu}")
        print("  [6] Confirmar resumo e INSTALAR | [q] Sair sem alterar disco")
        cmd = input("Escolha uma opcao [1-6/q]: ").strip().lower()
        if cmd in {"q", "quit", "sair", "exit"}:
            return None
        if cmd == "1":
            _linear_pick_disk()
        elif cmd == "2":
            _linear_pick_account()
        elif cmd == "3":
            raw_h = input(f"Hostname [{state['hostname']}]: ").strip() or state["hostname"]
            ok_h, res_h = validate_hostname(raw_h)
            if ok_h:
                state["hostname"] = res_h
            else:
                print(f"Hostname invalido: {res_h}")
        elif cmd == "4":
            raw_l = input(f"Locale [{state['locale']}]: ").strip() or state["locale"]
            ok_l, res_l = validate_locale(raw_l)
            if ok_l:
                state["locale"] = res_l
            raw_k = input(f"Teclado (us-acentos / br-abnt2 / us) [{state['keyboard']}]: ").strip() or state["keyboard"]
            try:
                resolve_keyboard_choice(raw_k)
                state["keyboard"] = raw_k
            except ValueError as exc:
                print(f"Teclado invalido: {exc}")
            raw_t = input(f"Fuso horario [{state['timezone']}]: ").strip() or state["timezone"]
            ok_t, res_t = validate_timezone(raw_t)
            if ok_t:
                state["timezone"] = res_t
        elif cmd == "5":
            _linear_additional_options()
        elif cmd == "6":
            if not (state["disk"] and state["disk_confirmed_name"] == state["disk"]["name"]):
                _linear_pick_disk()
                if not (state["disk"] and state["disk_confirmed_name"] == state["disk"]["name"]):
                    continue
            if not (state["username"] and state["password"]):
                _linear_pick_account()
                if not (state["username"] and state["password"]):
                    continue
            d_fin = state["disk"]
            print("\n" + "=" * 72)
            print("  RESUMO FINAL ANTES DE FORMATAR")
            print("=" * 72)
            print(f"  Disco alvo        : {d_fin['path']} ({d_fin['model']}, {d_fin['size_gib']:.1f} GiB) — APAGAR TUDO")
            print(f"  Usuario / Host    : {state['username']} (sudo/wheel) @ {state['hostname']}")
            print(f"  Idioma / Teclado  : {state['locale']} | {state['keyboard']} | {state['timezone']}")
            print("  Sistema Nox       : linux-cachyos (unico) | Limine (Snapper + sbctl)")
            print(f"  Extras / Hardware : Btrfs={state['btrfs_compression']} | @swap={state['swap_mode']} | CPU={eff_cpu} | hw={state['hardware_peripherals']}")
            print(f"  Apps opcionais    : {', '.join(state['optional_packages']) or 'nenhum'}")
            print("=" * 72)
            final_ans = input("Confirmar e iniciar a instalacao agora? [s/N]: ").strip().lower()
            if final_ans in {"s", "sim", "y", "yes"}:
                return state


def _ensure_resume_fstab(mnt_root: Path) -> bool:
    """Populate missing root/@home/@log/@pkg//boot entries in /mnt/etc/fstab after aborted archinstall."""
    fstab_path = mnt_root / "etc/fstab"
    existing_lines = fstab_path.read_text(encoding="utf-8").splitlines() if fstab_path.is_file() else []
    existing_targets: set[str] = set()
    existing_swaps: set[str] = set()
    has_root = False
    for raw in existing_lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        cols = stripped.split()
        if len(cols) >= 3:
            if cols[2] == "swap":
                existing_swaps.add(cols[0])
            else:
                existing_targets.add(cols[1])
                if cols[1] == "/":
                    has_root = True
    if has_root:
        return False
    if not shutil.which("genfstab"):
        return False
    res = subprocess.run(["genfstab", "-U", str(mnt_root)], capture_output=True, text=True, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return False
    to_append: list[str] = []
    for raw in res.stdout.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        cols = stripped.split()
        if len(cols) < 3:
            continue
        if cols[2] == "swap":
            if cols[0] in existing_swaps:
                continue
            existing_swaps.add(cols[0])
        else:
            if cols[1] in existing_targets:
                continue
            existing_targets.add(cols[1])
        to_append.append(stripped)
    if not to_append:
        return False
    merged = list(existing_lines)
    if merged and merged[-1].strip():
        merged.append("")
    merged.append("# Added by nox-install --resume-chroot (genfstab -U)")
    merged.extend(to_append)
    fstab_path.parent.mkdir(parents=True, exist_ok=True)
    fstab_path.write_text("\n".join(merged) + "\n", encoding="utf-8")
    return True


def resume_chroot_main(mnt_root: Path = Path("/mnt")) -> int:
    if os.geteuid() != 0:
        print("ERRO: --resume-chroot deve ser executado como root.", file=sys.stderr)
        return 1
    info = detect_resumable_target(mnt_root)
    if not info:
        print("ERRO: nenhuma instalacao Nox retomavel encontrada em /mnt.", file=sys.stderr)
        return 1
    profile_arg: list[str] = []
    choices_file = mnt_root / "etc/nox-archinstall/install-choices.json"
    if choices_file.is_file():
        try:
            saved = json.loads(choices_file.read_text(encoding="utf-8"))
            prof = str(saved.get("cpu_profile", "")).strip()
            if prof in ("zen4", "generic-v4"):
                profile_arg = ["--profile", prof]
        except (OSError, json.JSONDecodeError):
            pass
    print(f"Retomando instalacao Nox em {mnt_root} (etapas concluidas: {len(info['done_stages'])})...")
    cmd = ["arch-chroot", str(mnt_root), info["install_sh"], "--stage", "target-offline", "--resume", *profile_arg]
    prev_umask = os.umask(0o022)
    try:
        proc = subprocess.run(cmd, check=False)
        if proc.returncode == 0:
            _ensure_resume_fstab(mnt_root)
        return proc.returncode
    finally:
        os.umask(prev_umask)
        scrub_persisted_archinstall_credentials()


def interactive_main(args: argparse.Namespace) -> int:
    if sys.version_info < (3, 11):
        print("ERRO: Python 3.11+ necessario.", file=sys.stderr)
        return 1

    if getattr(args, "resume_chroot", False):
        return resume_chroot_main()

    try:
        ensure_interactive_tty()
    except RuntimeError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    archinstall_ver = "dry-run"
    if not args.dry_run:
        try:
            ensure_arch_iso_environment()
            verify_cpu_isa_v4()
            archinstall_ver = detect_archinstall_version()
        except RuntimeError as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 1

    theme = ThemePalette(supports_ansi_color())
    is_official_config = (
        args.config == DEFAULT_CONFIG_URL
        and args.config_sha256 is None
        and not args.payload_url
        and not args.payload_sha256
    )
    config_mode_label = (
        f"OFICIAL AUTENTICADA ({NOX_RELEASE_VERSION}, SHA-256 verificado)"
        if is_official_config
        else "PERSONALIZADA PELO OPERADOR (--config / override)"
    )

    net_diag: list[dict[str, Any]] = []
    try:
        base_cfg = load_base_config(
            args.config,
            allow_insecure_http=args.allow_insecure_http,
            expected_sha256=args.config_sha256,
        )
        override_payload_cmd(
            base_cfg,
            args.payload_url,
            args.payload_sha256,
            allow_insecure_http=args.allow_insecure_http,
        )
        payload_url, payload_sha = validate_payload_spec(
            base_cfg,
            allow_insecure_http=args.allow_insecure_http,
            allow_legacy_rc=args.allow_legacy_rc,
            enforce_official_payload=is_official_config,
        )
        if not args.dry_run and not args.skip_net_check:
            net_diag = run_network_diagnostics(payload_url, allow_insecure_http=args.allow_insecure_http)
            required_names = {"Payload Nox", "Arch Linux"}
            failed_req = [item for item in net_diag if item["name"] in required_names and not item["ok"]]
            if failed_req:
                first_err = failed_req[0]
                raise RuntimeError(f"Falha de rede/repositorio em {first_err['name']}: {first_err['detail']}")
    except Exception as exc:
        print(f"ERRO DE PRE-VALIDACAO: {exc}", file=sys.stderr)
        if net_diag:
            for item in net_diag:
                if not item["ok"]:
                    print(f"  * {item['name']}: {item['detail']} -> {item['hint']}", file=sys.stderr)
        return 1

    disks = list_candidate_disks()
    if not disks:
        print("ERRO: nenhum disco elegivel (>= 20 GiB) encontrado.", file=sys.stderr)
        return 1

    use_tui = supports_curses_tui(getattr(args, "no_tui", False))
    if use_tui:
        selection = _run_curses_wizard(
            disks, net_diag, base_cfg, config_mode_label, payload_url, payload_sha, archinstall_ver, cli_args=args
        )
    else:
        selection = _run_linear_wizard(
            disks, net_diag, base_cfg, config_mode_label, payload_url, payload_sha, archinstall_ver, theme, args
        )

    if selection is None:
        return 130

    chosen = selection["disk"]
    username = selection["username"]
    password = selection["password"]
    selection["password"] = ""
    enc_pw = hash_password_sha512(password)
    del password

    try:
        verify_disk_safe_to_wipe(chosen)
    except RuntimeError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    sector_sz = _read_disk_sector_size(chosen["path"])
    cfg, creds = build_final_configs(
        base_cfg,
        chosen,
        username,
        enc_pw,
        sector_size=sector_sz,
        hostname=selection["hostname"],
        locale=selection["locale"],
        keyboard_preset=selection["keyboard"],
        timezone=selection["timezone"],
        cpu_profile=selection["cpu_profile"],
        bootloader=selection["bootloader"],
        kernels=selection.get("kernels", ("linux-cachyos",)),
        default_kernel=selection.get("default_kernel", "linux-cachyos"),
        optional_packages=selection.get("optional_packages", ()),
        btrfs_compression=selection.get("btrfs_compression", "zstd"),
        swap_mode=selection.get("swap_mode", "auto"),
        hardware_peripherals=selection.get("hardware_peripherals", "auto"),
        profile_name=selection.get("profile_name", "nox-default"),
    )

    tmp_root = select_tmpfs_dir()
    with tempfile.TemporaryDirectory(prefix="nox-install-", dir=tmp_root) as tmp_dir:
        os.chmod(tmp_dir, 0o700)
        tmp_path = Path(tmp_dir)
        cfg_file = tmp_path / "nox_cfg.json"
        creds_file = tmp_path / "nox_creds.json"
        cfg_file.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        creds_file.write_text(json.dumps(creds, indent=2) + "\n", encoding="utf-8")
        os.chmod(cfg_file, 0o600)
        os.chmod(creds_file, 0o600)

        cmd = [
            "archinstall",
            "--silent",
            "--config",
            str(cfg_file),
            "--creds",
            str(creds_file),
            "--skip-version-check",
            "--skip-wifi-check",
        ]
        if args.dry_run:
            cmd.append("--dry-run")
        try:
            verify_disk_safe_to_wipe(chosen)
        except RuntimeError as exc:
            print(f"ERRO CRITICO (revalidacao final antes de archinstall): {exc}", file=sys.stderr)
            return 1

        if use_tui and sys.stdout.isatty():
            sys.stdout.write("\x1b[2J\x1b[H")
            sys.stdout.flush()
        print("\nIniciando instalacao Project Nox com monitoramento por etapa...")
        session_log = Path(tmp_root) / "nox-install-session.log"
        install_started_at = time.time()
        prev_umask = os.umask(0o022)
        try:
            rc, log_tail = execute_archinstall(cmd, session_log_path=session_log, theme=theme)
        finally:
            os.umask(prev_umask)
            scrub_persisted_archinstall_credentials()

        if rc != 0:
            diag_text = log_tail
            failed_stage = ""
            status_json = Path("/mnt/var/lib/nox-archinstall/status.json")
            if status_json.is_file():
                try:
                    if status_json.stat().st_mtime >= install_started_at - 1.0:
                        st_obj = json.loads(status_json.read_text(encoding="utf-8"))
                        if st_obj.get("status") == "FAILED":
                            failed_stage = str(st_obj.get("failed_stage") or "").strip()
                except (OSError, json.JSONDecodeError):
                    failed_stage = ""
            if failed_stage:
                stage_log = Path(f"/mnt/var/log/nox-archinstall/stages/{failed_stage}.log")
                if stage_log.is_file():
                    try:
                        stage_txt = stage_log.read_text(encoding="utf-8", errors="ignore")
                        if stage_txt.strip():
                            diag_text = stage_txt
                    except OSError:
                        pass

            cat, summary, hints = classify_install_error(diag_text)
            print(f"\n{theme.red}=== FALHA NA INSTALACAO (exit={rc}, categoria={cat}) ==={theme.reset}", file=sys.stderr)
            if failed_stage:
                print(f"Etapa com falha: {failed_stage}", file=sys.stderr)
            print(f"Diagnostico: {summary}", file=sys.stderr)
            for h in hints:
                print(f"  - {h}", file=sys.stderr)
            tail_lines = [ln for ln in (diag_text or "").splitlines() if ln.strip()][-20:]
            if tail_lines:
                print("Ultimas linhas relevantes do erro:", file=sys.stderr)
                for ln in tail_lines:
                    print(f"  | {ln}", file=sys.stderr)
            print(f"Log da sessao: {session_log}", file=sys.stderr)
            resumable = detect_resumable_target()
            if resumable:
                print(
                    f"Retomada segura disponivel (sem reformatar disco): "
                    f"arch-chroot /mnt {resumable['install_sh']} --stage target-offline --resume",
                    file=sys.stderr,
                )
        return rc


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Project Nox guided TUI Arch ISO installer")
    parser.add_argument("--config", default=DEFAULT_CONFIG_URL, help="Path or URL to user_configuration.json")
    parser.add_argument(
        "--config-sha256",
        default=None,
        help="Expected SHA-256 for custom --config (defaults to pinned OFFICIAL_CONFIG_SHA256 for official config)",
    )
    parser.add_argument("--payload-url", default=None, help="Optional override payload URL for lab testing")
    parser.add_argument("--payload-sha256", default=None, help="Optional override payload SHA-256")
    parser.add_argument("--allow-insecure-http", action="store_true", help="Allow http:// URLs for local lab HTTP servers")
    parser.add_argument("--allow-legacy-rc", action="store_true", help="Allow legacy v1.0.0-rc10 payload URL if unchanged")
    parser.add_argument("--skip-net-check", action="store_true", help="Skip preflight HEAD/DNS diagnostics")
    parser.add_argument("--dry-run", action="store_true", help="Pass --dry-run to archinstall")
    parser.add_argument("--no-tui", action="store_true", help="Use clean linear text wizard instead of curses TUI")
    parser.add_argument("--resume-chroot", action="store_true", help="Resume interrupted target-offline stage in /mnt safely")
    parser.add_argument("--hostname", default=None, help="Default/preselected hostname (default: Nox-Device-PC)")
    parser.add_argument("--locale", default=None, help="Default/preselected UTF-8 locale (default: en_CA.UTF-8)")
    parser.add_argument("--keymap", default=None, help="Default/preselected keyboard preset (default: us-acentos)")
    parser.add_argument("--timezone", default=None, help="Default/preselected timezone (default: America/Sao_Paulo)")
    parser.add_argument("--cpu-profile", default="auto", choices=("auto", "zen4", "generic-v4"), help="CPU profile")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(interactive_main(parse_args()))
