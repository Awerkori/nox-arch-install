<p align="center">
  <img src="configs/icons/nox-emblem.png" alt="Nox Archinstall" width="132" />
</p>

<h1 align="center">Nox-Arch-Install</h1>

<p align="center">
  <em>Instalação pessoal automatizada de Arch Linux · Kernel CachyOS znver4, Limine, Btrfs Snapper, Secure Boot e Pollen Desktop (Umbriel + Luciole)</em>
</p>

<p align="center">
  <a href="https://github.com/Awerkori/nox-arch-install/actions/workflows/ci.yml"><img src="https://github.com/Awerkori/nox-arch-install/actions/workflows/ci.yml/badge.svg?branch=main" alt="Nox Archinstall CI" /></a>
  <a href="https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.1"><img src="https://img.shields.io/badge/release-v1.2.1%20est%C3%A1vel-7c3aed?style=flat-square" alt="Release v1.2.1" /></a>
  <a href="https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.0"><img src="https://img.shields.io/badge/anterior-v1.2.0%20est%C3%A1vel-4c1d95?style=flat-square" alt="Release estável v1.2.0" /></a>
  <img src="https://img.shields.io/badge/arch-x86--64--v4%20%C2%B7%20linux--cachyos-5b21b6?style=flat-square" alt="Arquitetura x86-64-v4 e linux-cachyos" />
  <img src="https://img.shields.io/badge/boot-Limine%20%C2%B7%20BLAKE2B%20%C2%B7%20sbctl-a855f7?style=flat-square" alt="Limine BLAKE2B e sbctl" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-AGPL--3.0-1f1635?style=flat-square" alt="Licença AGPL-3.0" /></a>
</p>

<p align="center">
  <img src="docs/screenshots/03-desktop-showcase.png" alt="Nox Archinstall — Pollen Desktop (Umbriel 1.3.1 + Kitty/Fastfetch, Obsidian Purple)" width="100%" />
</p>

**Nox Archinstall** (*Project Nox*) é o instalador pessoal e reproduzível do meu desktop Arch Linux — projetado especificamente para plataforma **AMD Zen 4/5 (`x86-64-v4`)**, **MSI PRO B650M-P**, **Ryzen 5 7500F**, **Radeon RX 9060 XT** e **Intel AX210**.

Ele parte da **ISO oficial do Arch Linux** (`archinstall 4.5`) e automatiza toda a configuração pós-instalação: repositórios CachyOS `znver4`, kernel único **`linux-cachyos`**, ecossistema integrado **`Pollen Desktop`** (`pollen-git` — **Umbriel**, **Luciole**, Shell, Greeter, Login, Settings, Polkit e portal XDG) em identidade **Obsidian Purple**, Btrfs com **snapshots PRE/POST automáticos** (`Snapper` + `snap-pac` + `limine-snapper-sync`), restauração pelo **Limine** e cadeia UEFI **`sbctl`** com verificação **BLAKE2B**.

---

## Galeria do Sistema

| Bootloader Limine (`Project Nox`) | Login Gráfico (`Pollen Greeter`) |
| :---: | :---: |
| ![Boot Limine](docs/screenshots/01-limine-boot.png) | ![Pollen Greeter](docs/screenshots/02-pollen-greeter.png) |
| **Launcher Minimalista (`Obsidian Purple`)** | **Bloqueio de Sessão (`Pollen Lock Screen`)** |
| ![Pollen Launcher](docs/screenshots/04-pollen-launcher.png) | ![Pollen Lock Screen](docs/screenshots/05-pollen-lockscreen.png) |

---

## O que a `v1.2.1` inclui

| Camada | Especificação Técnica |
|---|---|
| **Instalador & Sistema Base** | Arch Linux oficial (`en_CA.UTF-8`, `America/Sao_Paulo`, `sudo` via `wheel`, `root` bloqueado) com assistente **TUI Obsidian Purple** de alto contraste em VT (`--no-tui` em modo texto), sanitizador monotônico de progresso do `pacman`/`archinstall 4.5` e `_ensure_resume_fstab()` para retomada segura |
| **Kernel** | **`linux-cachyos` único** por padrão (`x86-64-v4` / `znver4`); infraestrutura preservada para gerenciar manualmente múltiplos kernels no Limine (`nox-kernel-ctl`) e guia de requisitos EAC Linux v2 ([`KERNELS-AND-EAC.md`](docs/KERNELS-AND-EAC.md)) |
| **Armazenamento & Snapshots** | GPT UEFI (`/boot` 4 GiB FAT32 + Btrfs `zstd`: `@`, `@home`, `@log`, `@pkg`, `@.snapshots`, `@swap` + `zram0`), snapshots PRE/POST automáticos (`Snapper` máx. 2 + consolidação `paru`) e restauração assistida (`Limine` / `limine-snapper-restore` compatível com `Choice [r/l/c]:`) |
| **Boot & Segurança** | **Limine** com verificação **BLAKE2B** (`nox-limine-integrity --fast-check`), chaves individuais via **`sbctl`**, `UMASK 022` isolado no alvo e verificações fail-closed |
| **Desktop Integrado (`Pollen`)** | **`pollen-git`** homologado no commit `bdf3d3a38ce0e934a2dd4437a054a87a18befe7a` (`1.3.1.r1142.gbdf3d3a38-1`) integrando **Umbriel** (`dwindle`, Samsung `2560x1440@165Hz` + AOC `1920x1080@100Hz` vertical `90°`), **Luciole** (`settings.toml`), Shell (barra superior e dock transparentes), **notificações seletivas & OSD minimalista** (`nox-notifications.toml`), Greeter (`user = "pollen-greeter"` + `tmpfiles.d`), Login, Settings, Polkit, portal XDG, plugins Luau (`nox/mpvpaper` com auto-pause, `nox/launcher-hidden`) e **`nox-pollen-ctl`** |
| **Launcher & Aplicativos** | **Firefox Pure**, **Kitty**, **Luciole**, **btop**, **fastfetch**, **ProtonPlus** (`proton-cachyos-slr`), **`discord-game-presence`**, filtro dinâmico **`nox-launcher-filter`** (corrigindo `md.obsidian.Obsidian.desktop`, `org.zaproxy.ZAP.desktop`, `io.mpv.Mpv.desktop`, Bottles/Wine e duplicata Fluxer, com pesquisa natural sem prefixos e proteção anti-loop) e atualizações nativas via **`pacman`/`paru`** |
| **Periféricos & Desempenho** | Perfil adaptativo (`hw-detect.sh`), `TCP BBR` + `tcp_slow_start_after_idle=0`, `99-nox-dns.conf`, `vm.dirty_bytes` por faixa de RAM, `user-.slice` OOM protection, `65-nox-io.rules`, `70-nox-input-power.rules`, `80-nox-r8169-eee.rules`, `ananicy-cpp` sem conflito com `scx_lavd`, `nox-gamemode-hook`, regras **HAVIT Fuxi H3** / **8BitDo Ultimate 2 Wireless** e boot **`1.089s` kernel / `1.868s` userspace** (6 GiB / 4 vCPU, **-64.4%** vs `v1.2.0`) |

---

## Instalação Rápida (`v1.2.1`)

> **AVISO DESTRUTIVO:** O disco escolhido durante a instalação será **formatado integralmente** e **todos os dados existentes serão apagados permanentemente**. Faça backup antes de continuar.

Inicie pela **ISO oficial do Arch Linux** (`archlinux-x86_64.iso` com **`archinstall 4.5`**) em modo UEFI 64 bits, com Secure Boot temporariamente desativado na BIOS e rede ativa (para Wi-Fi via `iwctl`, veja [`docs/INSTALLATION.md`](docs/INSTALLATION.md)), e execute o comando oficial da release **`v1.2.1`**:

```bash
curl --proto '=https' -fsSL https://raw.githubusercontent.com/Awerkori/nox-arch-install/v1.2.1/i | sh
```

**Segurança e fluxo do instalador:**
- O iniciador oficial [`i`](i) na tag imutável **`v1.2.1`** baixa e valida por **HTTPS + SHA-256** o assistente [`nox-install.py`](bootstrap/nox-install.py), que por sua vez valida [`user_configuration.json`](user_configuration.json) e o payload `v1.2.1` antes de qualquer ação em disco (cadeia completa em [`manifests/release.json`](manifests/release.json)).
- No assistente **TUI Obsidian Purple**, você escolhe **Disco** (com confirmação exata do dispositivo), **Usuário e Senha** (`sudo` automático), **Hostname** (sugestão `Nox-Device-PC`), **Idioma / Teclado / Fuso** e, se desejar, ajusta extras discretos em **Opções Adicionais** (apps opcionais desmarcados por padrão, Btrfs/`@swap` e perfil de hardware) antes do resumo final, com progresso por etapa (`1/13`–`13/13`) e retomada segura (`--resume-chroot`).
- Prefere o **método manual com hashes explícitos (`sha256sum -c -`)** ou precisa consultar as releases anteriores ([`v1.2.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.0), [`v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0), [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1), [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0))? Veja [`docs/INSTALLATION.md`](docs/INSTALLATION.md).

---

## Documentação

| Guia | Assunto |
|---|---|
| [`docs/INSTALLATION.md`](docs/INSTALLATION.md) | Guia completo (Wi-Fi `iwctl`, método manual com `sha256sum`, TUI, `nox-pollen-ctl` e hashes `v1.2.1`–`v1.0.0`) |
| [`docs/KERNELS-AND-EAC.md`](docs/KERNELS-AND-EAC.md) | Kernels futuros no Limine (`nox-kernel-ctl`) e requisitos oficiais EAC Linux v2 (`eac-setup`) |
| [`docs/BOOTLOADER-ROADMAP.md`](docs/BOOTLOADER-ROADMAP.md) | Arquitetura atual **Limine** e análise de viabilidade para GRUB / `systemd-boot` |
| [`docs/KEYBINDS_MIGRATION.md`](docs/KEYBINDS_MIGRATION.md) | Atalhos do compositor **Umbriel** e IPC **`pollen-msg`** |
| [`docs/SECURE-BOOT-MSI.md`](docs/SECURE-BOOT-MSI.md) | Ativação física do Secure Boot na **MSI PRO B650M-P** (`FQ0001`, `--microsoft`, Fases A–F) |
| [`docs/SECURE-BOOT.md`](docs/SECURE-BOOT.md) | Arquitetura de **Secure Boot**, `sbctl` e fluxo de 5 estágios |
| [`docs/RECOVERY.md`](docs/RECOVERY.md) | Manual de recuperação em 10 cenários (`pacman`/`paru`, `nox-pollen-ctl rollback`, `limine.conf`, `arch-chroot`) |
| [`docs/POST_INSTALL_CHECKS.md`](docs/POST_INSTALL_CHECKS.md) | Checklist físico pós-instalação (`RX 9060 XT`, monitores 165/100 Hz, `HDR`/`VRR`, `AX210`, `Fuxi H3`, `8BitDo`) |
| [`docs/INSTALLED-COMPONENTS.md`](docs/INSTALLED-COMPONENTS.md) | Inventário de pacotes ([`INSTALLED-PACKAGES.tsv`](docs/INSTALLED-PACKAGES.tsv)), serviços, plugins e hooks |
| [`docs/TOPGRADE-PROTON-INTEGRATION.md`](docs/TOPGRADE-PROTON-INTEGRATION.md) | Remoção do Topgrade e fluxo vigente (`pacman` + `paru` + `nox-pollen-ctl` + `ProtonPlus`) |
| [`docs/FINAL-AUDIT-REPORT.md`](docs/FINAL-AUDIT-REPORT.md) | Auditoria de engenharia, comparativo `v1.2.0` × `v1.2.1` e homologação em VMs limpas |
| [`docs/CREDITS-AND-LICENSES.md`](docs/CREDITS-AND-LICENSES.md) | Autoria (`AGPL-3.0`) e créditos dos projetos upstream |
| [`docs/RELEASE-NOTES-v1.2.1.md`](docs/RELEASE-NOTES-v1.2.1.md) | Notas completas da release `v1.2.1` |
| [`docs/RELEASE-NOTES-v1.2.0.md`](docs/RELEASE-NOTES-v1.2.0.md) | Notas da release anterior `v1.2.0` |
| [`docs/RELEASE-NOTES-v1.1.0.md`](docs/RELEASE-NOTES-v1.1.0.md) | Notas da release anterior `v1.1.0` |

---

## Limitações Conhecidas

- **Hardware-alvo específico:** exige CPU **`x86-64-v4`** (AMD Zen 4 / Zen 5) e **UEFI 64 bits**; calibrado para **MSI PRO B650M-P (`MS-7E27`)**, **Ryzen 5 7500F**, **Radeon RX 9060 XT**, **Intel AX210** e monitores Samsung Odyssey G5 (`DP-1`) + AOC 24B35 (`HDMI-A-1`).
- **ISO homologada:** validado sobre a ISO oficial do Arch Linux com **`archinstall 4.5`** (`archlinux-x86_64.iso`).
- **Validação física pendente:** toda a validação ponta a ponta da `v1.2.1` foi executada em VMs QEMU/KVM OVMF (`6 GiB` e `12 GiB`, `ISO → Boot 1 → Boot 2 → Rollback/Update`); verificações presenciais no hardware físico (`RX 9060 XT`, captura de tela nativa com EGL de hardware, decodificação VA-API do `mpvpaper`, taxas reais `165 Hz`/`100 Hz`, HDR/VRR, `AX210`, dongle `Fuxi H3`, botões extras/giroscópio do `8BitDo Ultimate 2 Wireless`, `AULA F75`, desempenho real de jogos e política `FQ0001`/EAC com TPM 2.0 na BIOS) seguem documentadas em [`docs/POST_INSTALL_CHECKS.md`](docs/POST_INSTALL_CHECKS.md).
- **Modelo de confiança:** sem chave PGP pré-instalada na ISO oficial do Arch Linux, a cadeia apoia-se na tag imutável `v1.2.1`, HTTPS estrito e verificação SHA-256 em cada estágio.

---

## Créditos e Licença

Scripts, hooks, assistente e identidade visual originais deste repositório são licenciados sob **[GNU Affero General Public License v3.0 (AGPL-3.0)](LICENSE)**. Créditos integrais dos componentes upstream pertencem aos projetos **Arch Linux**, **CachyOS**, **Limine**, **Pollen Desktop** (**Umbriel**, **Luciole**, **Pollen Shell**, **Greeter**, **Login**, **Settings**, **Polkit**), **sbctl**, **Snapper**, **snap-pac**, **limine-snapper-sync**, **ProtonPlus** e **discord-game-presence** ([`docs/CREDITS-AND-LICENSES.md`](docs/CREDITS-AND-LICENSES.md)).
