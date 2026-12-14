# Inventário Completo — Nox Archinstall (`v1.1.0`)

> Documento de referência das instalações e configurações automatizadas pelo **Nox Archinstall** na versão **`v1.1.0`**, preservando o histórico comparativo das releases imutáveis **`v1.0.2`**, **`v1.0.1`** e **`v1.0.0`**.
> Listagem de pacotes base disponível em [`INSTALLED-PACKAGES.tsv`](INSTALLED-PACKAGES.tsv) (`topgrade-bin` removido na `v1.1.0`).

## Metadados da Revisão Documentada

- **Repositório:** `https://github.com/Awerkori/nox-arch-install`
- **Versão vigente (`v1.1.0` — Release Estável):** [`releases/tag/v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0), payload SHA-256 `4439900fa6b5bb76ff5e8053d3aca85ca03533ca38156957591acf066bd2f8f1`, notas em [`RELEASE-NOTES-v1.1.0.md`](RELEASE-NOTES-v1.1.0.md).
- **Releases anteriores preservadas:** [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2) (payload SHA-256 `723c46bb9d6ae2965988e99d25b3198340feb24bdf7a71b5f4b0c1179fe5a774`, notas em [`RELEASE-NOTES-v1.0.2.md`](RELEASE-NOTES-v1.0.2.md)), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) (payload SHA-256 `52008f9c454c8b39c91d6e51b3546f6a76546f021c3c6a0850dc7a55d5bf92b2`) e [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) (payload SHA-256 `08fbf62a2325b2a3a4b30a3d7ec4b986bc17f412970ba25f83839624444d6fd9`)
- **Base de comprovação:** Instalações limpas em VMs QEMU/KVM OVMF (`ACCEPT-A-V101-FINAL` / `ACCEPT-B-V101-FINAL` para `v1.0.1`, `dev1-v102` para `v1.0.2`, e homologação limpa ISO → Boot 1 + Boot 2 para `v1.1.0`).

### Contagem Base de Referência (`v1.0.2` Medido em `dev1-v102` · na `v1.1.0` `topgrade-bin` foi removido)

| Métrica | Quantidade (`v1.0.2`) | Observações (`v1.1.0`) |
|---|---:|---|
| **Total instalado (referência base)** | **717** | Na `v1.1.0`, **`topgrade-bin` foi removido** (`AUR/foreign` passa de 3 para 2: `luciole-git` e `discord-game-presence`) |
| **Instalados explicitamente (`pacman -Qqe`)** | **102** | Base `archinstall` + módulos Nox + `protonplus` + `proton-cachyos-slr` + `discord-game-presence` + `python-pytest` (sem `topgrade-bin`) |
| **Instalados como dependências (`pacman -Qd`)** | **615** | Bibliotecas (`libadwaita`, `mpv`, `lib32-*`), deps Python (`pytest`), toolchains e dependências transitivas |
| **Origem `cachyos-extra-znver4`** | 329 | Otimizados Zen 4 (`x86-64-v4`) |
| **Origem `cachyos-core-znver4`** | 119 | Núcleo otimizado Zen 4 |
| **Origem `extra` (Arch)** | 76 | Repositório oficial Arch (inclui `python-pytest` + 4 deps Python) |
| **Origem `multilib` (Arch 32-bit)** | 72 | Suporte 32 bits (`lib32-*`) |
| **Origem `cachyos-znver4`** | 48 | Pacotes específicos Zen 4 (`linux-cachyos`, `firefox-pure`, Mesa) |
| **Origem `core` (Arch)** | 35 | Base Arch |
| **Origem `cachyos`** | 35 | Keyring, mirrorlists, `paru`, `limine*`, `umbriel*`, `cachyos-settings`, `protonplus`, `proton-cachyos-slr`, `mpvpaper` |
| **Origem `AUR/foreign`** | 2 na `v1.1.0` (`3` na `v1.0.2`) | `luciole-git` e `discord-game-presence` (compilados em sandbox não-privileged `noxbuild` com `validpgpkeys` isolado; `topgrade-bin` removido na `v1.1.0`) |

---

## 1. Sistema Base, Kernel, Firmware e Microcode

| Componente | Função | Pacote | Origem | Classificação |
|---|---|---|---|---|
| Sistema Base | Conjunto mínimo Arch Linux | `base` (`3-3`) | Arch (`core`) | **Obrigatório** |
| Kernel Otimizado | Kernel CachyOS Zen 4 (com `BORE`/otimizações) | `linux-cachyos` (`7.3.5-1`) | `cachyos-znver4` | **Obrigatório** |
| Kernel Headers | Cabeçalhos para módulos/ferramentas de kernel | `linux-cachyos-headers` (`7.3.5-1`) | `cachyos-znver4` | **Obrigatório** |
| Initramfs | Gerador de initramfs (`zstd`, hook `sd-btrfs-overlayfs`) | `mkinitcpio` (`42.2-1`) | Arch (`core`) | **Obrigatório** |
| Firmware Linux | Blobs de firmware Wi-Fi/GPU/rede/periféricos | `linux-firmware` (`1:20261019-1`) | `cachyos` | **Obrigatório** |
| Microcode AMD | Atualizações de microcode para CPUs AMD | `amd-ucode` (`1:20261019-1`) | `cachyos` | **Obrigatório** |
| Compilação Base | Toolchain GCC/Make para pacotes e AUR | `base-devel` (`1-2`), `git` (`2.56.1-1.1`), `python` (`3.14.10-2`) | `core` / `cachyos-extra-znver4` / `cachyos-znver4` | **Obrigatório** |
| Privilégios | Elevação via grupo `wheel` com senha (sem `NOPASSWD`) | `sudo` (`1.9.17.p2-7.1`) | `cachyos-core-znver4` | **Obrigatório** |

> **Observação de estágio:** O kernel bootstrap `linux-zen` do `archinstall` é removido em `20-cachyos-kernel.sh` após a instalação de `linux-cachyos` + `linux-cachyos-headers`.

---

## 2. Gerenciadores de Pacotes e Repositórios

| Componente | Função | Pacote / Arquivo | Origem | Classificação |
|---|---|---|---|---|
| Pacman (fork CachyOS) | Gerenciador nativo com `Architecture = auto`, `Color`, `ParallelDownloads = 5` | `pacman` (dependência de `base`, fork `cachyos`) | `cachyos` | **Obrigatório** |
| Helper AUR | Assistente AUR oficial compilado pelo projeto CachyOS | `paru` (`2.2.0-2`) | `cachyos` | **Obrigatório** |
| Chaves & Mirrors | Chaves GPG CachyOS e listas padrão / Zen 4 | `cachyos-keyring`, `cachyos-mirrorlist`, `cachyos-v4-mirrorlist`, `cachyos-rate-mirrors` | `cachyos` | **Obrigatório** |

**Ordem de prioridade configurada em `/etc/pacman.conf`:**
1. `[cachyos-znver4]`
2. `[cachyos-core-znver4]`
3. `[cachyos-extra-znver4]`
4. `[cachyos]`
5. `[core]` → `[extra]` → `[multilib]`

> `paru-git`, `yay`, `hushmic-bin`, `htop`, `glances`, `neofetch`, `macchina`, `grub`, `grub-btrfs`, `os-prober`, `hyprland` e `sddm` são explicitamente proibidos na validação (`80-validation.sh`).

---

## 3. Interface Gráfica, Wayland e Sessão

| Componente | Função | Pacote | Origem | Classificação |
|---|---|---|---|---|
| Compositor Wayland | Compositor `wlroots` com layout padrão `dwindle` | `umbriel` (`0.1.0.r1569.88ba829-1`) | `cachyos` | **Obrigatório** |
| Shell Desktop | Barra superior e dock transparentes (`configs/noctalia/nox-appearance.toml`: `background_opacity = 0.0`, cápsula `group:g1` `clock`+`media`, `smart_auto_hide = true`, `icon_size = 49`), central de controle, notificações, lockscreen animada (`nox-lockscreen-emblem.gif`), filtro inteligente de launcher (`nox-launcher.toml` com provedor global pesquisável `system-tools` + `nox-launcher-filter` mantendo lista inicial limpa sem duplicatas) e timeouts de inatividade desativados | `noctalia` (`5.6.0+`), `mpvpaper` (`1.9-1`), `socat` (`1.8.1.3-2.1`) | `cachyos-extra-znver4` / `cachyos` | **Obrigatório** |
| Greeter & Display Manager | Tela de login (`greetd` na VT1 via `nox-greeter-session` + `NOCTALIA_GREETER_ASSETS_DIR`) com tema Obsidian Purple | `greetd` (`0.10.3-2.1`), `noctalia-greeter` (`1.7.0-1.1`) | `cachyos-extra-znver4` | **Obrigatório** |
| Portais XDG | File picker, screencast e integração desktop Wayland/GTK | `xdg-desktop-portal`, `xdg-desktop-portal-umbriel`, `xdg-desktop-portal-gtk` | `cachyos-extra-znver4` / `cachyos` | **Obrigatório** |
| Polkit | Agente de autenticação gráfica de privilégios | `polkit`, `polkit-gnome` (`0.105-12.1`) | `cachyos-extra-znver4` | **Obrigatório** |
| Compatibilidade X11 | Camada XWayland para aplicativos legados | `xorg-xwayland` (`24.1.15-1.1`) | `cachyos-extra-znver4` | **Obrigatório** |

---

## 4. Aplicativos Instalados e Visibilidade no Launcher Noctalia

### 4.1 Aplicativos visíveis na listagem inicial (`All`)

| Aplicativo | Função | Pacote | Origem | Launcher (`All`) | Pesquisa | Classificação |
|---|---|---|---|---|---|---|
| **Firefox** (`Firefox Pure`) | Navegador web padrão (`http`/`https`/`html`, `MOZ_ENABLE_WAYLAND=1`, `userChrome.css`/`userContent.css` Obsidian Purple) | `firefox-pure` (`160.0-1`) | `cachyos-znver4` | **Visível** | Visível | **Obrigatório** |
| **kitty** | Terminal padrão com `JetBrainsMono Nerd Font`, Bash, dashboard Fastfetch e opacidade 0.94 | `kitty` (`0.50.0-1.1`) | `cachyos-extra-znver4` | **Visível** | Visível | **Obrigatório** |
| **Luciole** | Gerenciador de arquivos padrão (`inode/directory`, `Mod+E` / `Ctrl+E`) | `luciole-git` (`0.1.0.r363.g0b37f2cc7-1`) | AUR (`makepkg` `noxbuild`) | **Visível** | Visível | **Obrigatório** |
| **ProtonPlus** | Gerenciador gráfico de camadas Proton (detecta Steam/Lutris/Heroic/Bottles/Faugus após instalados pelo usuário) | `protonplus` (`0.6.8-2`) + `proton-cachyos-slr` (`1:11.0.20261015-1`) | `cachyos` | **Visível** (4º app) | Visível | **Obrigatório** |

> O launcher Noctalia exibe **estritamente 4 aplicativos** na instalação base (`Firefox`, `kitty`, `Luciole`, `ProtonPlus`). Novos aplicativos pessoais instalados pelo usuário aparecem automaticamente.

### 4.2 Ferramentas padrão CLI e aplicativos técnicos ocultos da listagem inicial

As entradas `.desktop` técnicas, consoles OpenJDK/SDK, atalhos individuais de jogos Steam e aplicativos Android exportados pelo Waydroid são ocultadas da lista inicial via overlays/atributos XDG gerenciados pelo `nox-launcher-filter` (preservando os originais em `/usr/share/applications/`), **permanecendo integralmente pesquisáveis** na busca global normal do Noctalia (sem duplicatas com os apps já visíveis e com desambiguação de nomes colidentes, ex.: `Firefox (Android)`) ou via prefixo `/tools`:

| Aplicativo / Ferramenta | Função | Pacote | Origem | Launcher Inicial | Pesquisa (`system-tools` / `/tools`) | Classificação |
|---|---|---|---|---|---|---|
| **`pacman` + `paru`** (atualizações) | Atualização nativa do sistema e AUR (`sudo pacman -Syu` / `paru -Syu`) com lock e consolidação de transações Paru no Snapper (`topgrade-bin` **removido** na `v1.1.0`) | `pacman` + `paru` + `nox-snapper-cleanup` | `cachyos` / Projeto | Sem `.desktop` extra | CLI (`sudo pacman -Syu` / `paru -Syu`) | **Obrigatório** |
| **discord-game-presence** (`v1.0.2+`) | Daemon de presença de jogos (Discord RPC sem Steam/client pré-instalados) via `discord-game-presence.service` (`WantedBy=default.target`, symlink por usuário humano) | `discord-game-presence` | AUR (`noxbuild` + PGP isolado) | Sem `.desktop` | Daemon `--user` + CLI (`discord-game-presence`) | **Obrigatório** (`v1.0.2+`) |
| **btop** (`btop++`) | Monitor de recursos padrão no Kitty (`CPU/RAM/Swap/Disks/Net/Proc` + AMD GPU) | `btop` (`1.4.8-1.1`) + `rocm-smi-lib` (`10.1-1.1`) | `cachyos-extra-znver4` | Oculto | Pesquisável (`btop++`) e CLI (`btop`) | **Obrigatório** |
| **fastfetch** | Informações do sistema no Kitty (logo Braille 28 cols Obsidian Purple via `nox-logo.txt`) | `fastfetch` (`2.71.0-1.1`) | `cachyos-extra-znver4` | Sem `.desktop` | CLI manual (`fastfetch`) | **Obrigatório** |
| **Noctalia** | Painel de configurações do shell Noctalia (`noctalia msg settings-open`) | `noctalia` (`5.5.0-1.1`) | `cachyos-extra-znver4` | Oculto | Pesquisável (`Noctalia`) | **Obrigatório** |
| **Limine-snapper-restore** | Utilitário gráfico de restauração de snapshots Btrfs | `limine-snapper-sync` (`1.32.1-1`) | `cachyos` | Oculto | Pesquisável (`Limine-snapper-restore`) | **Obrigatório** |
| **Qt5 Settings** / **Qt6 Settings** | Temas e plugins de plataforma Qt5/Qt6 (`darker` + `Fusion`) | `qt5ct` (`1.9-2.1`), `qt6ct` (`0.11-9.1`) | `cachyos-extra-znver4` | Oculto | Pesquisável (`Qt5`/`Qt6 Settings`) | **Obrigatório** |
| **GTK Settings** | Editor visual de tema GTK3 (`Adwaita-dark`) | `nwg-look` (`1.2.1-1.1`) | `cachyos-extra-znver4` | Oculto | Pesquisável (`GTK Settings`) | **Opcional visual** (ferramenta técnica mantida) |
| **Volume Control** | Controle gráfico de entradas/saídas PulseAudio/PipeWire | `pavucontrol` (`1:6.2-2.1`) | `cachyos-extra-znver4` | Oculto | Pesquisável (`Volume Control`) | **Opcional visual** (útil em diagnósticos) |
| **mpv** / **lstopo** / **Qt V4L2** | Utilitários trazidos por dependências gráficas/topologia (`mpvpaper`, `hwloc`, `ffmpeg`) | `mpv`, `hwloc`, `v4l-utils` | `cachyos-extra-znver4` | Oculto | Pesquisável (`/tools`) | **Dependência** |

---

## 5. Aparência, Temas e Fontes

| Componente | Função | Pacote | Origem | Classificação |
|---|---|---|---|---|
| Tema & Paleta Nox | Identidade visual própria **Obsidian Purple** (preto cósmico, roxo profundo/vibrante, acento dourado discreto) via paleta Noctalia v2 + wallpaper exclusivo (`obsidian-purple.png`) + template Qt6/GTK3/GTK4/Kitty/Btop | Configs Nox (`ObsidianPurple.json` + templates) | Projeto | **Obrigatório** |
| Tema GTK Escuro | Tema `Adwaita-dark` em GTK3/GTK4 (`gtk-application-prefer-dark-theme=1`) | `adw-gtk-theme` (`6.5-1`), `gnome-themes-extra` (`1:3.28-1`) | Arch (`extra`) | **Obrigatório** |
| Configuração GTK/Qt | Ferramentas de esquema escuro (`darker` + `Fusion` + `QT_QPA_PLATFORMTHEME`) | `nwg-look`, `qt5ct`, `qt6ct` | `cachyos-extra-znver4` | **Obrigatório** (plugins Qt) |
| Fontes do Sistema | Suporte completo Latim, CJK, Emojis, fonte monoespaçada Nerd e tipografias OFL do tema (`Outfit`, `Plus Jakarta Sans`) | `noto-fonts`, `noto-fonts-cjk`, `noto-fonts-emoji`, `ttf-jetbrains-mono-nerd`, fontes em `/usr/share/fonts/nox/` | Arch (`extra`) / Projeto | **Obrigatório** |
| Miniaturas / PDF / Arquivos | Suporte para Luciole (`gvfs`, PDFs, thumbnails de vídeo e compactação) | `gvfs`, `ffmpegthumbnailer`, `poppler`, `7zip` | Arch (`extra`) / `cachyos-extra-znver4` | **Obrigatório** (`7zip`/`gvfs`/preview) |
| Builddeps do Luciole | Instalados pelo `makepkg` durante o build do `luciole-git` | `meson`, `ninja`, `nlohmann-json`, `stb` | Arch (`extra`) / `cachyos-extra-znver4` | **Dependência de build** |

---

## 6. Boot, Secure Boot, Btrfs e Snapshots

| Componente | Função | Pacote | Origem | Classificação |
|---|---|---|---|---|
| Bootloader Limine | Menu gráfico UEFI (`[-] Arch Linux` → `Project Nox` + `[+] Snapshots`) | `limine` (`12.10.0-1`), `efibootmgr` (`18-4.1`) | `cachyos` / `cachyos-core-znver4` | **Obrigatório** |
| Integração Kernel & Snapshots | Hooks `mkinitcpio`/Limine, sync automático com Snapper e verificação BLAKE2 | `limine-mkinitcpio-hook` (`1.40.0-1`), `limine-snapper-sync` (`1.32.1-1`), `xxhash` | `cachyos` / `extra` | **Obrigatório** |
| Secure Boot | Gerenciamento de chaves UEFI exclusivas por máquina e assinatura EFI | `sbctl` (`0.18-2.1`) | `cachyos-extra-znver4` | **Obrigatório** |
| Snapshots Btrfs | Ferramentas Btrfs, Snapper (`root`), hooks `pacman` `PRE`/`POST` e watcher inotify | `btrfs-progs`, `snapper`, `snap-pac`, `inotify-tools` | `core` / `extra` / `cachyos-extra-znver4` | **Obrigatório** |

---

## 7. Rede, Áudio e Periféricos

| Componente | Função | Pacote | Origem | Classificação |
|---|---|---|---|---|
| Gerenciamento de Rede | NetworkManager + backend `iwd` (`wifi_backend.conf`, roaming, Wi-Fi powersave off) | `networkmanager` (`1.58.1-3`), `iwd` (`3.12-2.1`), `iw`, `ethtool` | `extra` / `cachyos-core-znver4` / `cachyos-extra-znver4` | **Obrigatório** |
| Áudio PipeWire | Servidor PipeWire + compatibilidade Pulse/ALSA/JACK/GStreamer e políticas WirePlumber | `pipewire`, `pipewire-pulse`, `pipewire-alsa`, `pipewire-jack`, `gst-plugin-pipewire`, `wireplumber`, `alsa-utils`, `libpulse` | `extra` / `cachyos-extra-znver4` | **Obrigatório** |
| Bluetooth | Pilha BlueZ (`FastConnectable = true`, `AutoEnable = true`, `ReconnectAttempts = 7`) | `bluez`, `bluez-utils` (`5.88-1.1`) | `cachyos-extra-znver4` | **Obrigatório** |
| Fix Headset Fuxi H3 | Regra udev de energia (`99-fuxi-h3-power.rules`, restrita a `040b:0897` `power/control="on"`), regra WirePlumber anti-suspensão de microfone (`99-fuxi-h3-mic.conf`, `session.suspend-timeout-seconds = 0`), watcher e `nox-fuxi-h3-fix` | `/etc/udev/rules.d/99-fuxi-h3-power.rules` + `~/.config/wireplumber/wireplumber.conf.d/99-fuxi-h3-mic.conf` + `85-nox-fuxi-h3.rules` | Projeto | **Obrigatório** (preventivo/hardware-gated) |
| Controle 8BitDo Ultimate 2 Wireless | Permissão `hidraw` `MODE="0660", TAG+="uaccess"` para modo DInput (`2dc8:6012` 2.4 GHz/USB e `*2DC8:6012*` Bluetooth) permitindo botões PL/PR/L4/R4 e giroscópio no Steam Input (`B + Home` para parear/ligar em DInput); preserva XInput (`2dc8:310b`) e receptor (`2dc8:6013`) | `/etc/udev/rules.d/71-8bitdo-u2w.rules` | Projeto | **Obrigatório** (regra udev) |
| Teclado ANSI (`us-intl`) & Energia | Umbriel `layout = "us"`, `variant = "intl"`, `repeat_rate = 25`, `repeat_delay = 600` + `~/.XCompose` (`' + c → ç`) e `logind` (`IdleAction=ignore`) | `configs/umbriel/config.toml`, `99-nox-no-idle.conf`, `.XCompose` | Projeto | **Obrigatório** |

> **HushMic removido:** `hushmic-bin` não é instalado e quaisquer resquícios de configuração/serviço são limpos automaticamente.

---

## 8. Otimizações (CPU, GPU, RAM, ZRAM, Scheduler e Armazenamento)

| Componente | Função | Pacote / Arquivo | Origem | Classificação |
|---|---|---|---|---|
| Drivers GPU AMD 64 + 32 bits | Mesa + RADV Vulkan + VA-API + ferramentas Vulkan/GLX (`AMD_VULKAN_ICD=RADV`, cache `12G`; `libva-utils` ausente) | `mesa`, `lib32-mesa`, `vulkan-radeon`, `lib32-vulkan-radeon`, `vulkan-icd-loader`, `lib32-vulkan-icd-loader`, `vulkan-mesa-layers`, `lib32-vulkan-mesa-layers`, `libva`, `lib32-libva`, `vulkan-tools`, `mesa-utils` | `cachyos-znver4` / `cachyos-extra-znver4` / `multilib` | **Obrigatório** |
| Scheduler `sched_ext` | `scx_loader` configurado com `scx_lavd` (modo `Gaming`) | `scx-scheds` (`1.1.4-2`), `scx-tools` (`1.1.3-1.1`) | `extra` / `cachyos-extra-znver4` | **Obrigatório** |
| Prioridade & IRQ & Jogos | Regras de prioridade, balanceamento IRQ e GameMode (usuário no grupo `gamemode`) | `ananicy-cpp`, `cachyos-ananicy-rules`, `irqbalance`, `gamemode`, `lib32-gamemode` | `cachyos-extra-znver4` / `cachyos` / `extra` / `multilib` | **Obrigatório** |
| Configurações CachyOS + ZRAM | ZRAM unificada (`zram-size = ram`, `zstd`, prioridade 100) + sysctls base | `cachyos-settings` (`1:1.4.4-1`) + `zram-generator` (dep.) | `cachyos` / `cachyos-extra-znver4` | **Obrigatório** |
| Swapfile em Subvolume Btrfs | Subvolume `@swap` (`/nox-swap/swapfile`, `nodatacow`, prioridade 10): 32 GiB físico (`RAM >= 24 GiB` e `>= 64 GiB` livres) ou 2 GiB em disco restrito/VM | Provisionado por `70-memory.sh` via `btrfs-progs` | — | **Obrigatório** (adaptativo) |
| Proteção OOMD & TRIM | `systemd-oomd` nos slices de usuários humanos (`user-<uid>.slice.d`) e `fstrim.timer` | `systemd` (base) | Arch (`core`) | **Obrigatório** |
| Sysctl Rede & Performance | `TCP BBR + fq` (`/etc/sysctl.d/99-bbr.conf`), tuning memória/IO (`/etc/sysctl.d/99-nox-performance.conf`) | Configs Nox + `modules-bbr.conf` | Projeto | **Obrigatório** |

---

## 9. Serviços, Hooks, Autostarts e Scripts do Sistema

### Serviços de Sistema Habilitados (`systemctl list-unit-files --state=enabled`)
- **Núcleo & Sessão:** `greetd.service`, `getty@.service`, `systemd-resolved.service`, `systemd-timesyncd.service`, `systemd-oomd.service`, `systemd-userdbd.socket`, `remote-fs.target`.
- **Rede & Bluetooth:** `NetworkManager.service`, `NetworkManager-dispatcher.service` (`NetworkManager-wait-online.service` e `iwd.service` desabilitados), `bluetooth.service`, `cachyos-iw-set-regdomain.path`.
- **Otimização & Manutenção:** `scx_loader.service`, `ananicy-cpp.service`, `irqbalance.service`, `limine-snapper-sync.service`, `cachyos-rate-mirrors.timer`, `fstrim.timer`, `snapper-cleanup.timer` (`snapper-timeline.timer` e `snapper-boot.timer` mascarados).

### Serviços de Usuário Habilitados e Autostarts
- **User units (`umbriel-session.target.wants` / `default.target.wants` / socket activation):**
  - `nox-launcher-filter.path` (`WantedBy=default.target`) → reage automaticamente a novos arquivos `.desktop` nos diretórios XDG de sistema, `/usr/local`, Flatpak e usuário (`~/.local/share/applications`) ou alterações em `~/.config/nox/launcher-policy.toml`, mantendo ferramentas Java/SDK, duplicatas de console, jogos Steam e apps Android Waydroid fora da visualização inicial enquanto permanecem pesquisáveis na busca global (sem duplicatas) via `nox-system-tools-list`/`nox-system-tools-launch`.
  - `nox-session-setup.service` → executa `/usr/local/libexec/nox/nox-session-init` (aguarda socket do Umbriel e aplica `nox-display-profile`, idioma/locale, esquema escuro, XDG padrão `firefox.desktop` + `dev.noctalia.luciole.desktop`, ajuste de áudio sem HushMic e sync inicial do launcher).
  - `discord-game-presence.service` (`v1.0.2+`) → habilitado exclusivamente via symlink em `~/.config/systemd/user/default.target.wants/` para usuários humanos e `/etc/skel` (sem `--global`, sem `linger`, inativo para `root`/`greeter`).
  - `nox-fuxi-h3.path` / `nox-fuxi-h3.service` → reage ao hotplug do headset Havit Fuxi H3.
  - `pipewire.socket`, `pipewire-pulse.socket`, `wireplumber.service`, `xdg-user-dirs.service`, `p11-kit-server.socket`.
- **XDG Autostart (`/etc/xdg/autostart/`):** `at-spi-dbus-bus.desktop`, `limine-restore-notify.desktop`, `limine-snapper-notify.desktop`, `xdg-user-dirs.desktop`.

### Hooks e Utilitários Próprios (`Nox Archinstall`)
- **Boot hooks (`/etc/boot/hooks/{pre.d,post.d}`):**
  - `05-nox-limine-naming-pre` & `85-nox-limine-naming-post` → preservam `//Project Nox`, `timeout: 5`, `default_entry: Arch Linux/Project Nox` e `remember_last_entry: no` sem quebrar `kernel-id=linux-cachyos`.
  - `95-nox-sbctl-fallback` → garante assinatura de `/boot/EFI/BOOT/BOOTX64.EFI` + `/boot/EFI/limine/limine_x64.efi` após `90-limine-enroll-config`.
- **Pacman hooks (`/etc/pacman.d/hooks/`):**
  - `90-mkinitcpio-install.hook` (`limine-mkinitcpio-hook`)
  - `zzz-99-nox-snapper-cleanup.hook` → mantém somente o par `PRE`+`POST` mais recente de snapshots em `root` via `nox-snapper-cleanup`.
- **Binários/helpers em `/usr/local/bin/` e `/usr/local/libexec/nox/`:**
  `nox-secureboot-enroll`, `nox-secureboot-verify`, `nox-kernel-ctl`, `nox-display-profile`, `nox-fuxi-h3-fix`, `nox-first-boot`, `nox-session-init`, `nox-noctalia-layout`, `nox-greeter-session`, `nox-limine-normalize`, `nox-snapper-cleanup`, `nox-launcher-filter`, `nox-system-tools-list`, `nox-system-tools-launch`.
- **Suporte opcional em tempo de instalação (`v1.1.0`):** apenas `linux-cachyos` é instalado offline; aplicativos opcionais categorizados (`browsers_comm`, `gaming_stream`, `peripherals_virt`, `development`, `media_office`) permanecem **desmarcados por padrão** em `Opções Adicionais`. Kernels adicionados manualmente no futuro pelo proprietário são gerenciados automaticamente no Limine via `nox-limine-normalize`, `95-nox-sbctl-fallback` e `nox-kernel-ctl` (veja [`KERNELS-AND-EAC.md`](KERNELS-AND-EAC.md) para EAC Linux v2).

---

## 10. Diferenças: Instalação Física vs. Laboratório Virtual (QEMU/VM)

| Aspecto | Instalação Física Alvo (Zen 4 + RDNA + AX210) | Laboratório Virtual (`ACCEPT-A` / `ACCEPT-B`) |
|---|---|---|
| **Saídas de vídeo (`nox-display-profile`)** | Detecta `DP-1` (`2560x1440@165`, `[0, 0]`) + `HDMI-A-1` (`1920x1080@100`, `[2560, -350]`, `transform = "90"`) | Detecta saída única `Virtual-1` (`[0, 0]`, `normal`), evitando referências quebradas |
| **Swapfile `@swap` (`70-memory.sh`)** | **32 GiB** quando `RAM >= 24 GiB` e `>= 64 GiB` livres em `/` | **2 GiB** proporcionais na VM de 8 GiB RAM / 75 GiB Btrfs |
| **Placa Wi-Fi & Fuxi H3** | `10-iwlwifi.link` (casamento restrito `Driver=iwlwifi`), `iwlwifi-ax210.conf` e regra `85-nox-fuxi-h3.rules` ativos no hardware real | Regras presentes e inócuas na VM (sem interface `iwlwifi` nem headset USB/BT conectado) |
| **Chaves Secure Boot (`sbctl`)** | Geradas e registradas localmente no firmware físico da placa-mãe | Geradas e registradas isoladamente no NVRAM OVMF de cada VM (`ACCEPT-A` e `ACCEPT-B` com `Owner GUID` distintos) |
| **GPU acelerada (`btop` / Vulkan)** | `rocm-smi-lib` + Mesa/RADV na GPU AMD Radeon | Mesa `llvmpipe` / Virtio GPU 1.0 na VM |
| **Componentes exclusivos do harness de lab** | **Não instalados no sistema alvo** | Scripts em `lab/` no host (`vm_exec.py`, `send_keys.py`, `serve_lab.py`) e disco sentinela `/dev/vdb` |
