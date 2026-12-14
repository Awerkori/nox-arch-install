<p align="center">
  <img src="configs/icons/nox-emblem.png" alt="Nox Archinstall" width="132" />
</p>

<h1 align="center">Nox-Arch-Install</h1>

<p align="center">
  <em>Instalação pessoal automatizada de Arch Linux · Kernel CachyOS znver4, Limine, Btrfs Snapper, Secure Boot e Umbriel / Noctalia</em>
</p>

<p align="center">
  <a href="https://github.com/Awerkori/nox-arch-install/actions/workflows/ci.yml"><img src="https://github.com/Awerkori/nox-arch-install/actions/workflows/ci.yml/badge.svg?branch=main" alt="Nox Archinstall CI" /></a>
  <a href="https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0"><img src="https://img.shields.io/badge/release-v1.1.0%20pronta-7c3aed?style=flat-square" alt="Candidata v1.1.0" /></a>
  <a href="https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2"><img src="https://img.shields.io/badge/anterior-v1.0.2%20est%C3%A1vel-4c1d95?style=flat-square" alt="Release estável v1.0.2" /></a>
  <img src="https://img.shields.io/badge/arch-x86--64--v4%20%C2%B7%20linux--cachyos-5b21b6?style=flat-square" alt="Arquitetura x86-64-v4 e linux-cachyos" />
  <img src="https://img.shields.io/badge/boot-Limine%20%C2%B7%20BLAKE2B%20%C2%B7%20sbctl-a855f7?style=flat-square" alt="Limine BLAKE2B e sbctl" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-AGPL--3.0-1f1635?style=flat-square" alt="Licença AGPL-3.0" /></a>
</p>

<p align="center">
  <img src="docs/screenshots/03-desktop-showcase.png" alt="Nox Archinstall — Desktop Umbriel + Noctalia Shell + Kitty/Fastfetch (Obsidian Purple)" width="100%" />
</p>

**Nox Archinstall** (internamente *Project Nox*) é o instalador pessoal e reproduzível do meu próprio desktop Arch Linux — não uma distribuição genérica — projetado especificamente para plataforma **AMD Zen 4/5 (`x86-64-v4`)**, placa-mãe **MSI PRO B650M-P**, **Ryzen 5 7500F**, **Radeon RX 9060 XT** e **Intel AX210**.

Ele parte da **ISO oficial do Arch Linux** (`archinstall 4.5`) para garantir base limpa e auditável, automatizando em seguida todo o pós-instalação: repositório CachyOS `znver4`, kernel único **`linux-cachyos`**, compositor Wayland **`Umbriel`** com **`Noctalia Shell`** (`Obsidian Purple`), layout Btrfs resiliente com **snapshots PRE/POST automáticos** (`Snapper` + `snap-pac` + `limine-snapper-sync`) e **restauração assistida** (`Limine` / `limine-snapper-restore`), além de cadeia UEFI **`sbctl`** com verificação **BLAKE2B** do `limine.conf`.

---

## Galeria do Sistema

| Bootloader Limine (`Project Nox`) | Login Gráfico (`Noctalia Greeter`) |
| :---: | :---: |
| ![Boot Limine](docs/screenshots/01-limine-boot.png) | ![Noctalia Greeter](docs/screenshots/02-noctalia-greeter.png) |
| **Launcher Minimalista (`Obsidian Purple`)** | **Bloqueio de Sessão (`Noctalia Lock Screen`)** |
| ![Noctalia Launcher](docs/screenshots/04-noctalia-launcher.png) | ![Noctalia Lock Screen](docs/screenshots/05-noctalia-lockscreen.png) |

---

## Recursos Instalados

| Camada | Especificação Técnica |
|---|---|
| **Sistema Base** | Arch Linux oficial (`en_CA.UTF-8`, `America/Sao_Paulo`, `sudo` via `wheel`, `root` bloqueado) |
| **Kernel** | **`linux-cachyos` único** por padrão (`x86-64-v4` / `znver4`), com suporte pós-instalação a múltiplos kernels padrão no Limine (`nox-kernel-ctl`) e guia EAC Linux v2 ([`KERNELS-AND-EAC.md`](docs/KERNELS-AND-EAC.md)) |
| **Armazenamento** | GPT UEFI (`/boot` 4 GiB FAT32 + Btrfs configurável: `zstd`, `zstd:1` ou `zstd:6` — `@`, `@home`, `@log`, `@pkg`, `@.snapshots`, `@swap` configurável + `zram0`) |
| **Boot** | **Limine** com verificação **BLAKE2B** de kernel/initramfs/`limine.conf` (`nox-limine-integrity`), assinatura automática multi-kernel (`95-nox-sbctl-fallback`) |
| **Segurança** | Chaves locais individuais via **`sbctl`**, `UMASK 022` isolado no alvo e verificações fail-closed |
| **Snapshots** | **Snapshots PRE/POST automáticos** (`Snapper` `root` máx. 2, proteção `important=yes` + falha + consolidação multi-transação `paru` + `limine-snapper-sync`) e **restauração assistida** (`Limine` / `limine-snapper-restore`) |
| **Desktop** | **Umbriel** (`dwindle`, `165 Hz` + `100 Hz` Samsung/AOC), **Noctalia Shell** (barra superior e dock transparentes reproduzidos do PC real), Greeter, Lock Screen e `mpvpaper` |
| **Aplicativos e Launcher** | **Firefox Pure**, **Kitty**, **Luciole**, **btop**, **fastfetch**, **ProtonPlus** (`proton-cachyos-slr`), **`discord-game-presence`**, pacotes opcionais sob escolha (todos desmarcados por padrão), filtro inteligente (`nox-launcher-filter`: lista inicial limpa mantendo jogos Steam, apps Waydroid e ferramentas técnicas pesquisáveis globalmente sem duplicatas) e atualizações nativas via **`pacman`/`paru`** (sem Topgrade) |
| **Periféricos** | Regras udev/WirePlumber dedicadas para headset **HAVIT Fuxi H3** (`040b:0897`) e controle **8BitDo Ultimate 2 Wireless** (`2dc8:6012` DInput / Steam Input) |

---

## Como Instalar (`v1.1.0` Candidata · Estável Anterior `v1.0.2`)

> **Estado das versões:** a versão **`v1.1.0`** encontra-se homologada em VM limpa (notas em [`docs/RELEASE-NOTES-v1.1.0.md`](docs/RELEASE-NOTES-v1.1.0.md) e cadeia em [`manifests/release.json`](manifests/release.json)) aguardando aprovação e criação de tag/release no GitHub. A release publicada imutável vigente no momento é a **[`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2)**, e as versões **[`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1)** e **[`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0)** permanecem preservadas no histórico.

> **AVISO DESTRUTIVO:** O disco selecionado durante a instalação será **formatado integralmente** e **todos os dados existentes serão apagados permanentemente**. Faça backup antes de continuar.

Na **ISO oficial do Arch Linux** (`archlinux-x86_64.iso` com **`archinstall 4.5`**, modo UEFI 64 bits, Secure Boot temporariamente desativado na BIOS e rede ativa), execute este **único comando oficial da `v1.1.0`** (ou utilize os artefatos publicados da `v1.0.2` listados em [`docs/INSTALLATION.md`](docs/INSTALLATION.md) enquanto a tag `v1.1.0` não é publicada):

```bash
sh -c 'set -eu; d=$(umask 077; mktemp -d); trap "rm -rf \"$d\"" EXIT INT TERM; \
curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL https://github.com/Awerkori/nox-arch-install/releases/download/v1.1.0/nox-install.py -o "$d/nox-install.py"; \
printf "%s  %s/nox-install.py\n" "bd67be43249223c2639d34a27465c6544a8a519d0a230cbeb9e52772792adaaf" "$d" | sha256sum -c -; \
curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL https://github.com/Awerkori/nox-arch-install/releases/download/v1.1.0/user_configuration.json -o "$d/nox-cfg.json"; \
printf "%s  %s/nox-cfg.json\n" "8ae44c9cdc7ae32dc14bd531a0900d20cb72480588540e1e1ca3414ec40c5f64" "$d" | sha256sum -c -; \
umask 022; python3 "$d/nox-install.py" --config "$d/nox-cfg.json"'
```

O novo assistente **TUI Obsidian Purple** no estilo do Archinstall (com menus e submenus livres, fallback em texto `--no-tui` / `NO_COLOR` e perfil padrão **Nox Padrão — Recomendado**) permite personalizar **Perfil Base**, **Disco** (com confirmação exata do dispositivo), **Armazenamento (`zstd`/`zstd:1`/`zstd:6` e `@swap`)**, **Usuário/Senha**, **Hostname editável** (padrão `Nox-Device-PC`), **Idioma/Teclado/Fuso**, **Kernels & Bootloader** (`linux-cachyos` único por padrão + escolha opcional de outros kernels padrão + **Limine** homologado), **CPU & Periféricos** (`auto`/`zen4`/`generic-v4` e perfil de periféricos) e **Pacotes Opcionais categorizados** (nenhum selecionado por padrão), exibindo o resumo completo, progresso real (`1/13`–`13/13`) e retomada segura `--resume-chroot`. Consulte [`docs/INSTALLATION.md`](docs/INSTALLATION.md) e [`docs/KERNELS-AND-EAC.md`](docs/KERNELS-AND-EAC.md).

---

## Documentação

| Guia | Assunto |
|---|---|
| [`docs/INSTALLATION.md`](docs/INSTALLATION.md) | Guia passo a passo da TUI, Wi-Fi `iwctl` e hashes `v1.1.0` / `v1.0.2` / `v1.0.1` / `v1.0.0` |
| [`docs/KERNELS-AND-EAC.md`](docs/KERNELS-AND-EAC.md) | Gerenciamento pós-instalação de múltiplos kernels no Limine (`nox-kernel-ctl`) e fluxo oficial EAC Linux v2 (`eac-setup`) |
| [`docs/BOOTLOADER-ROADMAP.md`](docs/BOOTLOADER-ROADMAP.md) | Arquitetura atual **Limine** e análise de viabilidade para GRUB / systemd-boot |
| [`docs/KEYBINDS_MIGRATION.md`](docs/KEYBINDS_MIGRATION.md) | Atalhos completos do compositor **Umbriel** e launcher **Noctalia** |
| [`docs/SECURE-BOOT-MSI.md`](docs/SECURE-BOOT-MSI.md) | Guia físico para **MSI PRO B650M-P** (`FQ0001`, `--microsoft`, `JBAT1`, Fases A–F) |
| [`docs/SECURE-BOOT.md`](docs/SECURE-BOOT.md) | Arquitetura geral de **Secure Boot**, `sbctl` e fluxo de 5 estágios |
| [`docs/RECOVERY.md`](docs/RECOVERY.md) | Manual de recuperação em 10 cenários (`pacman`/`paru`, `limine.conf`, `arch-chroot`) |
| [`docs/POST_INSTALL_CHECKS.md`](docs/POST_INSTALL_CHECKS.md) | Checklist físico pós-instalação (`RX 9060 XT`, monitores 165/100 Hz, `AX210`, `Fuxi H3`, `8BitDo`) |
| [`docs/INSTALLED-COMPONENTS.md`](docs/INSTALLED-COMPONENTS.md) | Inventário de pacotes ([`INSTALLED-PACKAGES.tsv`](docs/INSTALLED-PACKAGES.tsv)) e unidades `systemd` |
| [`docs/TOPGRADE-PROTON-INTEGRATION.md`](docs/TOPGRADE-PROTON-INTEGRATION.md) | Aviso de remoção do Topgrade e fluxo vigente (`pacman` + `paru` + `ProtonPlus`) |
| [`docs/FINAL-AUDIT-REPORT.md`](docs/FINAL-AUDIT-REPORT.md) | Relatório técnico de auditoria, testes de contrato e homologação em VMs limpas |
| [`docs/CREDITS-AND-LICENSES.md`](docs/CREDITS-AND-LICENSES.md) | Autoria própria (`AGPL-3.0`) e créditos dos projetos upstream |
| [`docs/RELEASE-NOTES-v1.1.0.md`](docs/RELEASE-NOTES-v1.1.0.md) | Notas da versão `v1.1.0` (TUI, remoção Topgrade, Noctalia/Umbriel, periféricos, launcher) |
| [`docs/RELEASE-NOTES-v1.0.2.md`](docs/RELEASE-NOTES-v1.0.2.md) | Notas da release publicada `v1.0.2` (`discord-game-presence` + keyring PGP isolado AUR) |

---

## Limitações Conhecidas

- **Hardware-alvo específico:** exige CPU **`x86-64-v4`** (AMD Zen 4 / Zen 5) e **UEFI 64 bits**; perfis calibrados para **MSI PRO B650M-P (`MS-7E27`)**, **Ryzen 5 7500F**, **Radeon RX 9060 XT**, **Intel AX210** e monitores Samsung Odyssey G5 (`DP-1`) + AOC 24B35 (`HDMI-A-1`).
- **ISO homologada:** validado sobre a ISO oficial do Arch Linux com **`archinstall 4.5`** (`archlinux-2026.11.01-x86_64.iso` na `v1.0.1`/`v1.0.2` e ISO oficial atual `archlinux-x86_64.iso` com `archinstall 4.5` na `v1.1.0`).
- **Validação física pendente:** toda a validação ponta a ponta (incluindo Boot 1 + Boot 2 na `v1.1.0` e Secure Boot ativo com rollback durável PRE na `v1.0.1`) foi comprovada em VMs QEMU/KVM OVMF; testes presenciais em hardware real (`RX 9060 XT`, taxas físicas `165 Hz`/`100 Hz` nos monitores DP/HDMI, Wi-Fi/Bluetooth `AX210`, dongle físico do headset `Fuxi H3`, botões traseiros/giroscópio físico do `8BitDo Ultimate 2 Wireless` no Steam Input, teclado `AULA F75` e política `FQ0001` na BIOS MSI PRO B650M-P) permanecem pendentes em [`docs/POST_INSTALL_CHECKS.md`](docs/POST_INSTALL_CHECKS.md).
- **Modelo de confiança:** sem chave PGP offline pré-instalada na ISO do Arch Linux, a integridade baseia-se em HTTPS/TLSv1.2+ sem downgrade e verificação SHA-256 explícita antes da execução.

---

## Créditos e Licença

Scripts, hooks, assistente e identidade visual originais deste repositório são licenciados sob **[GNU Affero General Public License v3.0 (AGPL-3.0)](LICENSE)**. Créditos integrais dos componentes upstream pertencem aos projetos **Arch Linux**, **CachyOS**, **Limine**, **Umbriel**, **Noctalia Shell**, **sbctl**, **Snapper**, **snap-pac**, **limine-snapper-sync**, **ProtonPlus** e **discord-game-presence** ([`docs/CREDITS-AND-LICENSES.md`](docs/CREDITS-AND-LICENSES.md)).
