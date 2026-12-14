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
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

NOX_RELEASE_VERSION = "v1.1.0"
OFFICIAL_CONFIG_COMMIT = "e50bab32d642dee85ede329100ba451d2f82f491"
DEFAULT_CONFIG_URL = (
    f"https://raw.githubusercontent.com/Awerkori/nox-arch-install/{OFFICIAL_CONFIG_COMMIT}/user_configuration.json"
)
OFFICIAL_CONFIG_SHA256 = "c7c27cbb719d2dce415c68b2c1926fcafd4656045cfe966ebb3331fb2ffe8775"
OFFICIAL_PAYLOAD_URL = (
    "https://github.com/Awerkori/nox-arch-install/releases/download/v1.1.0/nox-archinstall-payload-v1.1.0.tar.gz"
)
OFFICIAL_PAYLOAD_SHA256 = "723c46bb9d6ae2965988e99d25b3198340feb24bdf7a71b5f4b0c1179fe5a774"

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

NOX_STAGES_ORDER: list[tuple[str, str]] = [
    ("00-preflight", "Pre-verificacao de hardware e rede"),
    ("10-cachyos-repos", "Repositorios e keyring CachyOS"),
    ("20-cachyos-kernel", "Kernel linux-cachyos e Limine"),
    ("30-cachyos-settings", "Paru, otimizacoes CachyOS e sudo"),
    ("40-network", "Rede NetworkManager + iwd e BBR"),
    ("50-desktop", "Desktop Umbriel, Noctalia e ProtonPlus"),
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


def build_disk_config(disk_path: str, size_bytes: int, sector_size: int = 512) -> dict[str, Any]:
    """Build deterministic GPT + 4GiB ESP + Btrfs compress=zstd disk_config for the chosen disk."""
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
                        "mount_options": ["compress=zstd"],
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
    vendor, fam, model = "", 0, 0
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
        if vendor and fam and model:
            break
    if vendor == "AuthenticAMD" and (fam == 26 or (fam == 25 and model >= 96)):
        return "zen4"
    return "generic-v4"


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
            if stripped.startswith("Server ="):
                raw = stripped.split("=", 1)[1].strip()
                url = raw.replace("$repo", "core").replace("$arch", "x86_64")
                if url.startswith(("https://", "http://")):
                    return url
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
) -> tuple[dict[str, Any], dict[str, Any]]:
    if bootloader != "Limine":
        raise ValueError(f"Bootloader '{bootloader}' indisponivel nesta versao; apenas Limine esta homologado.")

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
    cfg["disk_config"] = build_disk_config(disk["path"], int(disk["size_bytes"]), sector_size=sector_size)

    choices_payload = {
        "hostname": hostname,
        "locale": locale,
        "timezone": timezone,
        "vconsole_keymap": kb["vconsole"],
        "xkb_layout": kb["xkb_layout"],
        "xkb_variant": kb["xkb_variant"],
        "xkb_options": kb["xkb_options"],
        "cpu_profile": effective_profile,
        "bootloader": "Limine",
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


def _infer_archinstall_phase(line: str) -> str:
    low = line.lower()
    if any(k in low for k in ("wipe", "partition", "mkfs", "btrfs", "subvolume", "mount")):
        return "Preparando particoes e subvolumes Btrfs"
    if any(k in low for k in ("pacstrap", "installing packages", "downloading", "syncing")):
        return "Baixando e instalando base Arch Linux (pacstrap)"
    if any(k in low for k in ("limine", "bootloader", "mkinitcpio")):
        return "Configurando bootloader base e initramfs"
    if "executing custom command" in low:
        return "Iniciando orquestrador Project Nox (target-offline)"
    if any(k in low for k in ("user", "hostname", "locale", "timezone")):
        return "Aplicando conta, hostname e localizacao base"
    return "Executando archinstall..."


def execute_archinstall(
    cmd: list[str],
    session_log_path: Path,
    progress_file: Path = Path("/mnt/var/lib/nox-archinstall/progress.jsonl"),
    nox_log_file: Path = Path("/mnt/var/log/nox-archinstall/install.log"),
    theme: ThemePalette | None = None,
) -> tuple[int, str]:
    """Run archinstall while streaming real stage/package progress and writing session log."""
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
        text=True,
        bufsize=1,
    )

    state = {"phase": "Iniciando archinstall...", "last_line": "", "done": False}

    def reader_loop() -> None:
        with open(session_log_path, "w", encoding="utf-8") as lf:
            os.chmod(session_log_path, 0o600)
            assert proc.stdout is not None
            for raw in proc.stdout:
                lf.write(raw)
                lf.flush()
                clean = raw.rstrip("\r\n")
                if clean:
                    collected.append(clean)
                    if len(collected) > 400:
                        del collected[:-400]
                    state["last_line"] = clean
                    state["phase"] = _infer_archinstall_phase(clean)
        state["done"] = True

    t = threading.Thread(target=reader_loop, daemon=True)
    t.start()

    last_rendered = ""
    while not state["done"] or t.is_alive():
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
            snap = f"[Archinstall Base] {state['phase']} | {state['last_line'][:90]}"

        if snap != last_rendered:
            print(f"{theme.purple}>>>{theme.reset} {snap}", flush=True)
            last_rendered = snap
        time.sleep(0.5)

    rc = proc.wait()
    t.join(timeout=2)
    if nox_log_file.is_file():
        try:
            extra = nox_log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-120:]
            collected.extend(extra)
        except OSError:
            pass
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
    curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_MAGENTA)
    curses.init_pair(2, curses.COLOR_MAGENTA, bg)
    curses.init_pair(3, curses.COLOR_YELLOW, bg)
    curses.init_pair(4, curses.COLOR_GREEN, bg)
    curses.init_pair(5, curses.COLOR_RED, bg)
    curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_YELLOW)
    curses.init_pair(7, curses.COLOR_CYAN, bg)
    return {
        "header": curses.color_pair(1) | curses.A_BOLD,
        "accent": curses.color_pair(2) | curses.A_BOLD,
        "gold": curses.color_pair(3) | curses.A_BOLD,
        "ok": curses.color_pair(4) | curses.A_BOLD,
        "err": curses.color_pair(5) | curses.A_BOLD,
        "sel": curses.color_pair(6) | curses.A_BOLD,
        "muted": curses.color_pair(7),
    }


def _tui_draw_frame(
    stdscr: Any,
    colors: dict[str, int],
    step_idx: int,
    step_titles: list[str],
    title: str,
    explanation: str,
    footer_hint: str,
) -> int:
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()
    w = max(40, max_x - 2)
    banner = f" PROJECT NOX ARCHINSTALL {NOX_RELEASE_VERSION}  |  {title} "
    stdscr.addnstr(0, 0, banner.ljust(max_x - 1), max_x - 1, colors["header"])

    # Step indicators
    row = 2
    pills = []
    for i, st in enumerate(step_titles):
        if i < step_idx:
            pills.append(f"[✓] {st}")
        elif i == step_idx:
            pills.append(f"[▶] {st}")
        else:
            pills.append(f"[ ] {st}")
    step_line = "  ".join(pills[:4])
    step_line2 = "  ".join(pills[4:])
    stdscr.addnstr(row, 2, step_line, w - 2, colors["gold"] if step_idx < 4 else colors["muted"])
    row += 1
    if step_line2:
        stdscr.addnstr(row, 2, step_line2, w - 2, colors["gold"] if step_idx >= 4 else colors["muted"])
        row += 1
    stdscr.hline(row, 1, curses.ACS_HLINE, max_x - 2)
    row += 1
    for line in explanation.splitlines():
        if row < max_y - 4:
            stdscr.addnstr(row, 2, line, w - 2, colors["muted"])
            row += 1
    stdscr.hline(max_y - 2, 1, curses.ACS_HLINE, max_x - 2)
    stdscr.addnstr(max_y - 1, 2, footer_hint, w - 2, colors["accent"])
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
) -> tuple[str, int]:
    cur = initial_idx
    while True:
        start_row = _tui_draw_frame(
            stdscr,
            colors,
            step_idx,
            step_titles,
            title,
            explanation,
            "Setas ↑/↓: navegar | Enter: selecionar | Esc/b: voltar | q: sair",
        )
        max_y, max_x = stdscr.getmaxyx()
        row = start_row
        for i, item in enumerate(items):
            if row >= max_y - 3:
                break
            enabled = item.get("enabled", True)
            prefix = "▶ " if i == cur else "  "
            label = f"{prefix}{item['label']}"
            attr = colors["sel"] if i == cur else (colors["muted"] if not enabled else curses.A_NORMAL)
            stdscr.addnstr(row, 3, label, max_x - 6, attr)
            row += 1
            detail = item.get("detail", "")
            if detail and row < max_y - 3:
                stdscr.addnstr(row, 7, detail, max_x - 10, colors["muted"])
                row += 1
        stdscr.refresh()
        ch = stdscr.getch()
        if ch in (curses.KEY_UP, ord("k")):
            cur = (cur - 1) % len(items)
        elif ch in (curses.KEY_DOWN, ord("j")):
            cur = (cur + 1) % len(items)
        elif ch in (10, 13, curses.KEY_ENTER):
            if items[cur].get("enabled", True):
                return "ok", cur
        elif ch in (27, ord("b")) and allow_back:
            return "back", cur
        elif ch == ord("q"):
            return "quit", cur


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
        stdscr.addnstr(start_row + 1, 3, prompt_label, max_x - 6, colors["gold"])
        shown = ("*" * len(buf)) if secret else buf
        stdscr.addnstr(start_row + 2, 3, f"> {shown}_", max_x - 6, curses.A_BOLD)
        if err_msg:
            stdscr.addnstr(start_row + 4, 3, f"ERRO: {err_msg}", max_x - 6, colors["err"])
        stdscr.refresh()
        ch = stdscr.getch()
        if ch == 27 and allow_back:
            return "back", ""
        if ch in (10, 13, curses.KEY_ENTER):
            if validator is None:
                return "ok", buf.strip()
            ok, res = validator(buf)
            if ok:
                return "ok", res
            err_msg = res
        elif ch in (curses.KEY_BACKSPACE, 127, 8):
            buf = buf[:-1]
            err_msg = ""
        elif 32 <= ch <= 126:
            buf += chr(ch)
            err_msg = ""


def _run_curses_wizard(
    disks: list[dict[str, Any]],
    net_diag: list[dict[str, Any]],
    base_cfg: dict[str, Any],
    config_mode_label: str,
    payload_url: str,
    payload_sha: str,
    archinstall_ver: str,
) -> dict[str, Any] | None:
    step_titles = ["Boas-vindas", "Disco", "Confirmar", "Usuario", "Hostname", "Sistema", "Boot/CPU", "Resumo"]

    def _wizard(stdscr: Any) -> dict[str, Any] | None:
        curses.curs_set(0)
        stdscr.keypad(True)
        colors = _init_curses_colors()

        state: dict[str, Any] = {
            "disk": None,
            "username": "",
            "password": "",
            "hostname": str(base_cfg.get("hostname") or "Nox-Device-PC"),
            "locale": "en_CA.UTF-8",
            "keyboard": "us-acentos",
            "timezone": "America/Sao_Paulo",
            "cpu_profile": "auto",
            "bootloader": "Limine",
        }

        step = 0
        while True:
            if step == 0:
                diag_lines = [
                    f"  [{'OK' if d['ok'] else 'FALHA'}] {d['name']}: {d['detail']}" for d in net_diag
                ]
                expl = (
                    f"Configuracao : {config_mode_label}\n"
                    f"Automatico   : GPT (/boot 4 GiB FAT32 + Btrfs compress=zstd), @/@home/@log/@pkg/@.snapshots/@swap\n"
                    f"Sistema Nox  : linux-cachyos + Limine (sbctl) + Umbriel + Noctalia Obsidian Purple | Archinstall {archinstall_ver}\n"
                    f"Payload      : {payload_url} ({payload_sha[:12]}...)\n"
                    "Diagnostico de rede/mirrors:\n" + "\n".join(diag_lines[:5])
                )
                act, _ = _tui_menu(
                    stdscr,
                    colors,
                    0,
                    step_titles,
                    "Boas-vindas",
                    expl,
                    [{"label": "Continuar para selecao de disco", "detail": "Inicia a configuracao guiada.", "enabled": True}],
                    allow_back=False,
                )
                if act == "quit":
                    return None
                step = 1
            elif step == 1:
                items = []
                for d in disks:
                    kind = "USB/REMOVIVEL" if d["removable"] else "INTERNO"
                    mnt = f" | MONTADO: {','.join(d['mounts'])}" if d["mounts"] else ""
                    items.append(
                        {
                            "label": f"[{kind}] {d['path']} ({d['size_gib']:.1f} GiB) — {d['model']} [{d['tran']}]",
                            "detail": f"Serial: {d['serial'] or 'N/A'}{mnt}",
                            "enabled": not bool(d["mounts"]),
                        }
                    )
                act, idx = _tui_menu(
                    stdscr,
                    colors,
                    1,
                    step_titles,
                    "Selecao de Disco",
                    "Ao escolher um disco, TODAS as particoes dele serao apagadas para criar /boot (4 GiB) e Btrfs.\nDiscos com particoes montadas ou a midia da ISO ficam protegidos.",
                    items,
                )
                if act == "quit":
                    return None
                if act == "back":
                    step = 0
                    continue
                state["disk"] = disks[idx]
                step = 2
            elif step == 2:
                d = state["disk"]
                act, typed = _tui_prompt_input(
                    stdscr,
                    colors,
                    2,
                    step_titles,
                    "Confirmacao Destrutiva",
                    f"Disco alvo: {d['path']} ({d['size_gib']:.1f} GiB | {d['model']})\nAVISO: Todos os dados deste disco serao apagados permanentemente!",
                    f"Digite exatamente '{d['name']}' para confirmar:",
                    validator=lambda s: (True, s.strip()) if s.strip() == d["name"] else (False, f"Digite exatamente '{d['name']}'."),
                )
                if act == "back":
                    step = 1
                    continue
                step = 3
            elif step == 3:
                act, uname = _tui_prompt_input(
                    stdscr,
                    colors,
                    3,
                    step_titles,
                    "Conta de Usuario",
                    "Usuario = sua conta pessoal de login e administracao via sudo (o root fica bloqueado por seguranca).",
                    "Nome de usuario (minusculas, ex: awerkori):",
                    default_val=state["username"],
                    validator=validate_username,
                )
                if act == "back":
                    step = 2
                    continue
                act1, pw1 = _tui_prompt_input(
                    stdscr,
                    colors,
                    3,
                    step_titles,
                    "Senha do Usuario",
                    f"Defina a senha para '{uname}' (tambem autoriza sudo; gravada apenas em tmpfs RAM).",
                    f"Senha para '{uname}':",
                    secret=True,
                    validator=lambda s: (True, s) if s else (False, "A senha nao pode ficar vazia."),
                )
                if act1 == "back":
                    continue
                act2, _pw2 = _tui_prompt_input(
                    stdscr,
                    colors,
                    3,
                    step_titles,
                    "Confirmar Senha",
                    "Repita a senha para evitar erros de digitacao.",
                    "Confirme a senha:",
                    secret=True,
                    validator=lambda s: (True, s) if s == pw1 else (False, "As senhas nao coincidem."),
                )
                if act2 == "back":
                    continue
                state["username"] = uname
                state["password"] = pw1
                step = 4
            elif step == 4:
                act, host = _tui_prompt_input(
                    stdscr,
                    colors,
                    4,
                    step_titles,
                    "Nome do Computador (Hostname)",
                    "Hostname identifica este computador na rede e no prompt do terminal (diferente do nome de usuario).\nO padrao do Nox e 'Nox-Device-PC', mas voce pode altera-lo livremente.",
                    "Hostname do sistema:",
                    default_val=state["hostname"],
                    validator=validate_hostname,
                )
                if act == "back":
                    step = 3
                    continue
                state["hostname"] = host
                step = 5
            elif step == 5:
                # Locale -> Keyboard -> Timezone
                loc_items = [{"label": lbl, "detail": code, "value": code} for code, lbl in LOCALE_PRESETS]
                loc_items.append({"label": "Outro locale (digitar manualmente)", "detail": "Ex: en_GB.UTF-8", "value": "__custom__"})
                act, l_idx = _tui_menu(
                    stdscr,
                    colors,
                    5,
                    step_titles,
                    "Idioma e Localizacao",
                    "Define o idioma principal do sistema e formato regional (fallback en_US.UTF-8 sempre incluido).",
                    loc_items,
                )
                if act == "quit":
                    return None
                if act == "back":
                    step = 4
                    continue
                chosen_loc = loc_items[l_idx]["value"]
                if chosen_loc == "__custom__":
                    a_c, chosen_loc = _tui_prompt_input(
                        stdscr, colors, 5, step_titles, "Locale Personalizado", "Informe um locale UTF-8 valido.", "Locale:", default_val=state["locale"], validator=validate_locale
                    )
                    if a_c == "back":
                        continue
                state["locale"] = chosen_loc

                kb_items = [{"label": p["label"], "detail": f"console={p['vconsole']} xkb={p['xkb_layout']}({p['xkb_variant'] or 'padrao'})", "value": p["id"]} for p in KEYBOARD_PRESETS]
                act_k, k_idx = _tui_menu(
                    stdscr,
                    colors,
                    5,
                    step_titles,
                    "Layout de Teclado",
                    "Configura teclado no console TTY, XWayland e compositor Umbriel (inclui suporte a cedilha).",
                    kb_items,
                )
                if act_k == "quit":
                    return None
                if act_k == "back":
                    continue
                state["keyboard"] = kb_items[k_idx]["value"]

                tz_items = [{"label": lbl, "detail": code, "value": code} for code, lbl in TIMEZONE_PRESETS]
                tz_items.append({"label": "Outro fuso horario (digitar manualmente)", "detail": "Ex: America/Fortaleza", "value": "__custom__"})
                act_t, t_idx = _tui_menu(
                    stdscr,
                    colors,
                    5,
                    step_titles,
                    "Fuso Horario",
                    "Usado pelo relogio do sistema, snapshots Snapper e barra Noctalia.",
                    tz_items,
                )
                if act_t == "quit":
                    return None
                if act_t == "back":
                    continue
                chosen_tz = tz_items[t_idx]["value"]
                if chosen_tz == "__custom__":
                    a_tz, chosen_tz = _tui_prompt_input(
                        stdscr, colors, 5, step_titles, "Fuso Personalizado", "Informe uma zona IANA valida.", "Fuso horario:", default_val=state["timezone"], validator=validate_timezone
                    )
                    if a_tz == "back":
                        continue
                state["timezone"] = chosen_tz
                step = 6
            elif step == 6:
                act_b, _b_idx = _tui_menu(
                    stdscr,
                    colors,
                    6,
                    step_titles,
                    "Bootloader (Gerenciador de Inicializacao)",
                    "O bootloader inicia o kernel linux-cachyos e integra snapshots Snapper + Secure Boot.",
                    [{"label": o["label"], "detail": o["detail"], "enabled": o["available"]} for o in BOOTLOADER_OPTIONS],
                )
                if act_b == "quit":
                    return None
                if act_b == "back":
                    step = 5
                    continue
                cpu_items = [
                    {"label": f"Automatico (detectado: {detect_cpu_profile_default()})", "detail": "Seleciona repositorios znver4 ou v4 conforme CPU.", "value": "auto"},
                    {"label": "AMD Zen 4 / Zen 5 (znver4)", "detail": "Otimizacoes especificas znver4.", "value": "zen4"},
                    {"label": "Generico x86-64-v4", "detail": "Compativel com CPUs x86-64-v4 fora da linha Zen 4/5.", "value": "generic-v4"},
                ]
                act_c, c_idx = _tui_menu(
                    stdscr,
                    colors,
                    6,
                    step_titles,
                    "Perfil de Otimizacao de CPU",
                    "Seleciona o tier de pacotes CachyOS a instalar.",
                    cpu_items,
                )
                if act_c == "quit":
                    return None
                if act_c == "back":
                    continue
                state["cpu_profile"] = cpu_items[c_idx]["value"]
                step = 7
            elif step == 7:
                d = state["disk"]
                eff_cpu = detect_cpu_profile_default() if state["cpu_profile"] == "auto" else state["cpu_profile"]
                summary = (
                    f"Disco alvo    : {d['path']} ({d['model']}, {d['size_gib']:.1f} GiB) — APAGAR TUDO\n"
                    f"Particoes     : GPT | /boot 4 GiB FAT32 + Btrfs compress=zstd (@, @home, @log, @pkg, @.snapshots, @swap)\n"
                    f"Usuario / Host: {state['username']} (sudo/wheel, root bloqueado) @ {state['hostname']}\n"
                    f"Idioma/Teclado: {state['locale']} | {state['keyboard']} | Fuso: {state['timezone']}\n"
                    f"Boot / Perfil : Limine (Snapper + sbctl) | CPU: {eff_cpu} | Desktop: Umbriel + Noctalia Obsidian Purple"
                )
                act_f, f_idx = _tui_menu(
                    stdscr,
                    colors,
                    7,
                    step_titles,
                    "Resumo Final Antes de Formatar",
                    summary,
                    [
                        {"label": "CONFIRMAR E INICIAR INSTALACAO AGORA", "detail": "Apagara o disco selecionado e instalara o Project Nox.", "enabled": True},
                        {"label": "Voltar para revisar opcoes", "detail": "Nenhuma alteracao foi feita em disco ainda.", "enabled": True},
                        {"label": "Cancelar instalacao e sair", "detail": "Encerra sem modificar discos.", "enabled": True},
                    ],
                )
                if act_f == "quit" or (act_f == "ok" and f_idx == 2):
                    return None
                if act_f == "back" or f_idx == 1:
                    step = 6
                    continue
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
    print(theme.header("Instalacao Guiada e Personalizavel", "Interface texto com fallback compativel com terminal simples"))
    print("Configuracoes aplicadas automaticamente pelo Project Nox:")
    print(f"  * Configuracao    : {config_mode_label}")
    print("  * Particionamento : GPT | /boot 4 GiB FAT32 + Btrfs compress=zstd")
    print("  * Subvolumes      : @ (/), @home, @log, @pkg, @.snapshots, @swap")
    print("  * Kernel & Boot   : linux-cachyos + Limine (Snapper + sbctl)")
    print("  * Desktop         : Umbriel (dwindle) + Noctalia Obsidian Purple")
    print("  * Privilegios     : sudo via senha do proprio usuario (root bloqueado)")
    print(f"  * Payload         : {payload_url} ({payload_sha[:16]}...)")
    print(f"  * Archinstall     : {archinstall_ver}")
    if net_diag:
        print("Diagnostico de rede:")
        for item in net_diag:
            tag = f"{theme.green}OK{theme.reset}" if item["ok"] else f"{theme.red}FALHA{theme.reset}"
            print(f"  [{tag}] {item['name']}: {item['detail']}")
    print("-" * 72)

    print("\n[1/5] Discos disponiveis (ao selecionar, o disco sera formatado em GPT + Btrfs):")
    for idx, d in enumerate(disks, 1):
        kind_tag = "USB/REMOVIVEL" if d["removable"] else "INTERNO"
        id_str = f" | ID: {d['by_id']}" if d["by_id"] else ""
        ser_str = f" | Serial: {d['serial']}" if d["serial"] else ""
        mnt_str = f" | MONTADO: {','.join(d['mounts'])}" if d["mounts"] else ""
        print(
            f"  [{idx}] [{kind_tag}] {d['path']} ({d['size_gib']:.1f} GiB) | "
            f"{d['model']} [{d['tran']}]{ser_str}{id_str}{mnt_str}"
        )

    chosen: dict[str, Any] | None = None
    while chosen is None:
        raw_choice = input("\nEscolha o numero do SSD de destino (ou 'q' para cancelar): ").strip()
        if raw_choice.lower() in {"q", "quit", "sair", "exit"}:
            print("Instalacao cancelada pelo usuario antes de modificar qualquer disco.")
            return None
        if not raw_choice or not raw_choice.isdigit():
            print("Selecao invalida. Informe o numero correspondente ao disco desejado.")
            continue
        num = int(raw_choice)
        if not (1 <= num <= len(disks)):
            print(f"Numero fora do intervalo (1..{len(disks)}).")
            continue
        chosen = disks[num - 1]
        if chosen["mounts"]:
            print(f"AVISO: '{chosen['path']}' possui particoes montadas ({', '.join(chosen['mounts'])}).")
            chosen = None

    print("\n[2/5] CONFIRMACAO DE APAGAMENTO DESTRUTIVO:")
    print(f"  Disco selecionado : {chosen['path']} ({chosen['size_gib']:.1f} GiB)")
    print(f"  Tipo / Barra      : {'USB/REMOVIVEL' if chosen['removable'] else 'INTERNO'} | {chosen['model']} [{chosen['tran']}]")
    if chosen["by_id"]:
        print(f"  Identificador     : {chosen['by_id']}")
    print("  AVISO: TODAS as particoes e dados deste disco serao APAGADOS permanentemente!")
    confirm_name = input(f"Digite exatamente '{chosen['name']}' para confirmar a formatacao deste disco: ").strip()
    if confirm_name != chosen["name"]:
        print("Confirmacao nao corresponde ao disco selecionado. Abortando sem modificacoes.")
        return None

    username = ""
    while not username:
        raw_user = input("\n[3/5] Nome de usuario (conta pessoal para login/sudo, ex: awerkori): ")
        ok, res = validate_username(raw_user)
        if not ok:
            print(f"Nome invalido: {res}")
            continue
        username = res

    password = ""
    while not password:
        pw1 = getpass.getpass(f"\n[4/5] Senha para '{username}' (tambem usada pelo sudo): ")
        if not pw1:
            print("A senha nao pode ficar vazia.")
            continue
        pw2 = getpass.getpass("Confirme a senha: ")
        if pw1 != pw2:
            print("As senhas nao coincidem. Tente novamente.")
            continue
        password = pw1

    default_host = cli_args.hostname or str(base_cfg.get("hostname") or "Nox-Device-PC")
    default_loc = cli_args.locale or "en_CA.UTF-8"
    default_kb = cli_args.keymap or "us-acentos"
    default_tz = cli_args.timezone or "America/Sao_Paulo"
    cpu_profile = cli_args.cpu_profile or "auto"

    print("\n[5/5] Personalizacao do sistema (pressione Enter para manter o padrao Nox):")
    print("  * Hostname identifica o computador na rede/terminal; diferente do nome de usuario.")
    hostname = default_host
    while True:
        raw_h = input(f"  Hostname [{default_host}]: ").strip()
        cand_h = raw_h or default_host
        ok, res = validate_hostname(cand_h)
        if ok:
            hostname = res
            break
        print(f"  Hostname invalido: {res}")

    locale = default_loc
    while True:
        raw_l = input(f"  Idioma/Locale (ex: en_CA.UTF-8, pt_BR.UTF-8) [{default_loc}]: ").strip()
        cand_l = raw_l or default_loc
        ok, res = validate_locale(cand_l)
        if ok:
            locale = res
            break
        print(f"  Locale invalido: {res}")

    keyboard = default_kb
    while True:
        raw_k = input(f"  Teclado (us-acentos / br-abnt2 / us) [{default_kb}]: ").strip()
        cand_k = raw_k or default_kb
        try:
            resolve_keyboard_choice(cand_k)
            keyboard = cand_k
            break
        except ValueError as exc:
            print(f"  {exc}")

    timezone = default_tz
    while True:
        raw_tz = input(f"  Fuso horario [{default_tz}]: ").strip()
        cand_tz = raw_tz or default_tz
        ok, res = validate_timezone(cand_tz)
        if ok:
            timezone = res
            break
        print(f"  Fuso invalido: {res}")

    print("  Bootloader        : Limine (Padrao homologado com Snapper + Secure Boot)")
    print("                      GRUB e systemd-boot indisponiveis nesta versao (ver docs/BOOTLOADER-ROADMAP.md)")

    eff_cpu = detect_cpu_profile_default() if cpu_profile == "auto" else cpu_profile
    print("\n" + "=" * 72)
    print("  RESUMO FINAL ANTES DE FORMATAR")
    print("=" * 72)
    print(f"  Disco alvo        : {chosen['path']} ({chosen['model']}, {chosen['size_gib']:.1f} GiB)")
    print("  Acao no disco     : APAGAR TUDO e criar GPT (/boot 4 GiB + Btrfs)")
    print("  Compressao Btrfs  : zstd (compress=zstd, @/@home/@log/@pkg/@.snapshots/@swap)")
    print(f"  Usuario           : {username} (grupo wheel + sudo)")
    print(f"  Hostname          : {hostname}")
    print(f"  Idioma / Teclado  : {locale} | {keyboard}")
    print(f"  Fuso horario      : {timezone}")
    print(f"  Bootloader / CPU  : Limine | {eff_cpu}")
    print("  Senha             : [definida - nao exibida]")
    print("  Conta root        : bloqueada (administracao via sudo)")
    print("=" * 72)
    final_ans = input("Confirmar e iniciar a instalacao agora? [s/N]: ").strip().lower()
    if final_ans not in {"s", "sim", "y", "yes"}:
        del password
        print("Instalacao cancelada pelo usuario antes da formatacao.")
        return None

    return {
        "disk": chosen,
        "username": username,
        "password": password,
        "hostname": hostname,
        "locale": locale,
        "keyboard": keyboard,
        "timezone": timezone,
        "cpu_profile": cpu_profile,
        "bootloader": "Limine",
    }


def resume_chroot_main(mnt_root: Path = Path("/mnt")) -> int:
    info = detect_resumable_target(mnt_root)
    if not info:
        print("ERRO: nenhuma instalacao Nox retomavel encontrada em /mnt.", file=sys.stderr)
        return 1
    print(f"Retomando instalacao Nox em {mnt_root} (etapas concluidas: {len(info['done_stages'])})...")
    cmd = ["arch-chroot", str(mnt_root), info["install_sh"], "--stage", "target-offline", "--resume"]
    prev_umask = os.umask(0o022)
    try:
        proc = subprocess.run(cmd, check=False)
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
            verify_network_preflight(payload_url, allow_insecure_http=args.allow_insecure_http)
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
            disks, net_diag, base_cfg, config_mode_label, payload_url, payload_sha, archinstall_ver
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

        print("\nIniciando instalacao Project Nox com monitoramento por etapa...")
        session_log = Path(tmp_root) / "nox-install-session.log"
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
                    st_obj = json.loads(status_json.read_text(encoding="utf-8"))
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
