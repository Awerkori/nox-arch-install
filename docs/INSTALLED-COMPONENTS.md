# Inventário Completo — Nox Archinstall (`v1.2.1`)

> Documento de referência das instalações e configurações automatizadas pelo **Nox Archinstall** na versão **`v1.2.1`** (ecossistema integrado **Pollen Desktop** / `pollen-git` com otimizações adaptativas, notificações seletivas e launcher definitivo), preservando o histórico comparativo das releases imutáveis **`v1.2.0`**, **`v1.1.0`**, **`v1.0.2`**, **`v1.0.1`** e **`v1.0.0`**.
> Listagem completa e real de pacotes instalada disponível em [`INSTALLED-PACKAGES.tsv`](INSTALLED-PACKAGES.tsv).

## Metadados da Revisão Documentada

- **Repositório:** `https://github.com/Awerkori/nox-arch-install`
- **Versão vigente (`v1.2.1` — Release Estável):** [`releases/tag/v1.2.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.1), payload SHA-256 `cf5c38ba22e87cabb66e19c2ff1b4af4615b10935c29370be1c6f122f6fcacd3`, notas em [`RELEASE-NOTES-v1.2.1.md`](RELEASE-NOTES-v1.2.1.md).
- **Pollen Desktop homologado:** `pollen-git 1.3.1.r1142.gbdf3d3a38-1` — commit **`bdf3d3a38ce0e934a2dd4437a054a87a18befe7a`** (fixado por padrão em instalações limpas; registrado em `/etc/nox-archinstall/pollen-homologated.env`).
- **Novos artefatos `v1.2.1`:** `scripts/lib/hw-detect.sh`, `configs/pollen/nox-notifications.toml`, `configs/luciole/settings.toml`, `configs/bin/nox-gamemode-hook`, `configs/network/99-nox-dns.conf`, `configs/udev/65-nox-io.rules`, `configs/udev/70-nox-input-power.rules`, `configs/udev/80-nox-r8169-eee.rules`, `/etc/tmpfiles.d/pollen-greeter.conf` e `/etc/systemd/system/user-.slice.d/90-oom-protection.conf`.
- **Releases anteriores preservadas:**
  - [`v1.2.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.0) (payload SHA-256 `c74ed62a4182346ae8769e6e4ebbf74d16dd8929a0fd57fd937b7dc4b4e2f9b2`, notas em [`RELEASE-NOTES-v1.2.0.md`](RELEASE-NOTES-v1.2.0.md))
  - [`v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0) (payload SHA-256 `d7169aba595a483848193598dc35d7409e78c62ace35327e77caab3f3065951c`)
  - [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2) (payload SHA-256 `723c46bb9d6ae2965988e99d25b3198340feb24bdf7a71b5f4b0c1179fe5a774`)
  - [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) (payload SHA-256 `52008f9c454c8b39c91d6e51b3546f6a76546f021c3c6a0850dc7a55d5bf92b2`)
  - [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) (payload SHA-256 `08fbf62a2325b2a3a4b30a3d7ec4b986bc17f412970ba25f83839624444d6fd9`)

### Contagem Base Medida (`v1.2.0` em VM Limpa `Nox-VM-v120`)

| Métrica | Quantidade (`v1.2.0`) | Observações |
|---|---:|---|
| **Total instalado (base limpa / pós-`pacman -Syu`)** | **680 / 681** | **-17 pacotes** vs referência `v1.1.0` (`697`); `+1` após split `lib32-zlib` → `lib32-zlib-ng` + `lib32-zlib-ng-compat` |
| **Instalados explicitamente (`pacman -Qqe`)** | **108** | Base `archinstall` + módulos Nox + `pollen-git` + `protonplus` + `proton-cachyos-slr` + `discord-game-presence` |
| **Instalados como dependências (`pacman -Qd`)** | **573** | Bibliotecas gráficas, multimídia, `lib32-*` e dependências transitivas |
| **Origem `cachyos-extra-znver4`** | 300 | Otimizados Zen 4 (`x86-64-v4`) |
| **Origem `cachyos-core-znver4`** | 117 | Núcleo otimizado Zen 4 |
| **Origem `extra` (Arch)** | 72 | Repositório oficial Arch |
| **Origem `multilib` (Arch 32-bit)** | 71 | Suporte 32 bits (`lib32-*`) |
| **Origem `cachyos-znver4`** | 51 | Kernel `linux-cachyos`, `firefox-pure`, Mesa |
| **Origem `core` (Arch)** | 35 | Base Arch |
| **Origem `cachyos`** | 33 | Keyring, mirrorlists, `paru`, `limine*`, `cachyos-settings`, `protonplus`, `proton-cachyos-slr`, `mpvpaper` |
| **Origem `AUR/foreign`** | **2** | **`pollen-git`** e **`discord-game-presence`** (compilados sem root via `noxbuild` com paralelismo adaptativo à RAM e `!lto` quando `< 10 GiB`) |

---

## 1. Sistema Base, Kernel, Firmware e Microcode

- **`base`**, **`linux-cachyos`** (`7.4.0-6`) + **`linux-cachyos-headers`** (`cachyos-znver4`), **`mkinitcpio`** (`sd-btrfs-overlayfs`), **`linux-firmware`**, **`amd-ucode`**, **`base-devel`**, **`git`**, **`python`**, **`sudo`** (`wheel`, sem `NOPASSWD`, `root` bloqueado).
- O kernel bootstrap `linux-zen` do `archinstall` é removido em `20-cachyos-kernel.sh`.

---

## 2. Gerenciadores de Pacotes e Repositórios

- **`pacman`** (fork CachyOS), **`paru`** (CachyOS), **`cachyos-keyring`**, **`cachyos-mirrorlist`**, **`cachyos-v4-mirrorlist`**, **`cachyos-rate-mirrors`**.
- **Ordem em `/etc/pacman.conf`:** `cachyos-znver4` → `cachyos-core-znver4` → `cachyos-extra-znver4` → `cachyos` → `core` → `extra` → `multilib`.
- **`scripts/10-cachyos-repos.sh`** prioriza `cdn77.cachyos.org` quando acessível via IPv4 HTTPS, preservando todos os espelhos classificados abaixo como fallbacks.

---

## 3. Interface Gráfica Integrada — Pollen Desktop (`v1.2.0`)

Na `v1.2.0`, os pacotes fragmentados legados (`umbriel`, `luciole-git`, `noctalia`, `noctalia-greeter`, `greetd`, `xdg-desktop-portal-umbriel`, `polkit-gnome`, `nwg-look`, `qt5ct`, `qt6ct`) foram **removidos** e substituídos pelo ecossistema integrado **`pollen-git`**:

| Componente Integrado | Função | Binário / Config / Unidade |
|---|---|---|
| **Compositor Wayland** | Compositor `dwindle` (`wlroots`) com regra `Pollen Settings` `980x700` centralizada | `/usr/bin/umbriel`, `umbriel@pollen.service`, `~/.config/umbriel/config.toml` |
| **Shell Desktop** | Barra superior transparente (`background_opacity = 0.0`, `widget_spacing = 10`, relógio `%a, %d %b · %H:%M`), dock transparente flutuante, central de controle, notificações, OSD e lock screen | `/usr/bin/pollen-desktop`, `pollen-desktop.service`, `~/.config/pollen/nox-appearance.toml` |
| **Login & Greeter** | Display manager em 2 passos (`Continue` → `Password`) com emblema Nox e tema Obsidian Purple | `/usr/bin/pollen-login`, `/usr/bin/pollen-greeter`, `pollen-login.service`, `/etc/pollen-greeter/config.toml` |
| **Gerenciador de Arquivos** | **Luciole** (`inode/directory`, `Mod+E` / `Ctrl+E`) | `/usr/bin/luciole`, `dev.noctalia.luciole.desktop` |
| **Configurações & Polkit** | Painel de configurações gráficas e agente Polkit integrado | `/usr/bin/pollen-settings`, `/usr/bin/pollen-polkit`, `pollen-polkit.service` |
| **Portais XDG & XWayland** | `org.freedesktop.impl.portal.desktop.{pollen,umbriel,luciole,gtk}` + `xorg-xwayland` | `xdg-desktop-portal`, `xdg-desktop-portal-gtk`, `xorg-xwayland` |
| **Temas Nativos Qt & GTK** | Integração nativa Pollen Qt (`QT_QPA_PLATFORMTHEME=kde`, `QT_STYLE_OVERRIDE=Fusion`, sem overrides legados `qt5ct`/`qt6ct`) + GTK3/4 (`adw-gtk-theme`, `pollen-theme.css`) | `pollen-theme --custom ObsidianPurple --dark` (`/usr/share/pollen-desktop/assets/templates/`) |
| **Plugins Luau Empacotados** | Wallpaper animado persistente (**`nox/mpvpaper`**) e pesquisa natural de apps ocultos (**`nox/launcher-hidden`**) | `/usr/share/nox-archinstall/pollen-plugins/{catalog.toml,mpvpaper/*,launcher-hidden/*}` |
| **Gestão de Ciclo de Vida** | Status, atualização via `paru` e rollback ao commit homologado | `/usr/local/bin/nox-pollen-ctl`, `/etc/nox-archinstall/pollen-homologated.env` |

---

## 4. Aplicativos Base e Launcher Inteligente (`nox-launcher-filter` + `nox/launcher-hidden`)

- **Visíveis na lista inicial limpa (4 aplicativos base):** **Firefox** (`firefox-pure`), **kitty**, **Luciole**, **ProtonPlus** (`protonplus` + `proton-cachyos-slr`).
- **Ocultos da lista inicial, mas pesquisáveis naturalmente sem prefixos:** jogos individuais Steam/Lutris/Heroic, aplicativos Android exportados pelo Waydroid (incluindo Google Play Store), consoles OpenJDK (`jconsole`/`jshell`), ferramentas Qt (`assistant`, `designer`, `linguist`, `qdbusviewer`), `vkcube`/`vkcubepp`, `Obsidian`, `ZAP`, `btop++`, `Limine Snapshot Restore`, `pavucontrol`, `mpv`, `Pollen Settings`/`Calculator`.
- **`nox-launcher-filter.path`:** watcher resistente a rajadas de `pacman -S` (`StartLimitIntervalSec=0`, `TriggerLimitIntervalSec=0`, `TriggerLimitBurst=0`, `ExecStartPre=/usr/bin/sleep 0.6`) monitorando diretórios XDG de sistema, `/usr/local`, Flatpak e usuário (`~/.local/share/applications`) mais `~/.config/nox/launcher-policy.toml`, sem modificar arquivos de `/usr/share/applications/`.
- **Background CLI/Daemons:** `discord-game-presence.service` (`--user`, sem `--global`), `btop` + `rocm-smi-lib`, `fastfetch` (`nox-logo.txt` Obsidian Purple).

---

## 5. Boot, Secure Boot, Btrfs, Rede, Áudio, Periféricos e Otimizações

- **Boot & Snapshots:** `limine`, `limine-mkinitcpio-hook`, `limine-snapper-sync`, `sbctl`, `btrfs-progs`, `snapper`, `snap-pac`, `xxhash`, `inotify-tools`.
- **Rede, Áudio & Bluetooth:** `networkmanager`, `iwd` (backend), `iw`, `ethtool`, `pipewire`, `pipewire-pulse`, `pipewire-alsa`, `pipewire-jack`, `gst-plugin-pipewire`, `wireplumber`, `alsa-utils`, `libpulse`, `bluez`, `bluez-utils`.
- **Periféricos:** regras **HAVIT Fuxi H3** (`040b:0897`, `99-fuxi-h3-power.rules` + `99-fuxi-h3-mic.conf` + `nox-fuxi-h3-fix`), **8BitDo Ultimate 2 Wireless** (`71-8bitdo-u2w.rules`: `2dc8:6012` DInput / `2dc8:6013`), **Intel AX210** (`10-iwlwifi.link` + `iwlwifi-ax210.conf`).
- **Performance & Memória:** `mesa`/`vulkan-radeon`/`libva` (64+32 bits), `scx-scheds` (`scx_lavd` Gaming), `ananicy-cpp`, `cachyos-ananicy-rules`, `irqbalance`, `gamemode`/`lib32-gamemode`, `cachyos-settings`, ZRAM (`zstd`, prio 100), `@swap` swapfile NOCOW (prio 10, 32 GiB físico / 2 GiB VM), `systemd-oomd`, `fstrim.timer`, `TCP BBR + fq`.

---

## 6. Serviços Habilitados (`v1.2.0` Medido em `Nox-VM-v120`)

### Sistema (`systemctl list-unit-files --state=enabled`)
`ananicy-cpp.service`, `bluetooth.service`, `cachyos-iw-set-regdomain.path`, `cachyos-rate-mirrors.timer`, `fstrim.timer`, `getty@.service`, `irqbalance.service`, `limine-snapper-sync.service`, `NetworkManager-dispatcher.service`, `NetworkManager.service`, `nox-limine-integrity-shutdown.service`, **`pollen-login.service`**, `remote-fs.target`, `scx_loader.service`, `snapper-cleanup.timer`, `systemd-oomd.service`, `systemd-resolved.service`, `systemd-timesyncd.service` (além dos sockets padrão do `systemd`; `NetworkManager-wait-online.service`, `iwd.service` e `snapper-timeline.timer` desabilitados).

### Usuário (`systemctl --user list-unit-files --state=enabled` + static ativos)
- **Habilitados:** `discord-game-presence.service`, `nox-fuxi-h3.path`, `nox-launcher-filter.path`, `nox-session-setup.service`, `p11-kit-server.socket`, `pipewire-pulse.socket`, `pipewire.socket`, `systemd-ptybrokerd.socket`, `systemd-storage-fs.socket`, `wireplumber.service`, `xdg-user-dirs.service`.
- **Ativos na sessão Pollen (`static`):** `umbriel@pollen.service`, `pollen-desktop.service`, `pollen-polkit.service`.

### Helpers Próprios (`/usr/local/bin/` e `/usr/local/libexec/nox/`)
`nox-pollen-ctl`, `nox-pollen-layout`, `nox-session-init`, `nox-display-profile`, `nox-gamemode-hook`, `nox-launcher-filter`, `nox-system-tools-list`, `nox-system-tools-launch`, `nox-limine-normalize`, `nox-limine-integrity`, `nox-limine-snapper-restore`, `nox-secureboot-enroll`, `nox-secureboot-verify`, `nox-kernel-ctl`, `nox-snapper-cleanup`, `nox-fuxi-h3-fix`, `nox-first-boot`, `fastfetch`.
