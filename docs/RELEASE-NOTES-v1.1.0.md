# Release Notes — Nox Archinstall `v1.1.0`

> **Estado:** Candidata a release `v1.1.0` homologada em VM QEMU/KVM OVMF SecBoot e submetida via Pull Request na branch `feat/v1.1.0-installer-refinement` (sem publicação ou tag antes da aprovação do proprietário).  
> **Repositório oficial:** [`Awerkori/nox-arch-install`](https://github.com/Awerkori/nox-arch-install). As releases imutáveis anteriores [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) e [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) permanecem integralmente preservadas.

## 1. Melhorias da Versão `v1.1.0` (Pontos 01 a 07)

1. **Ponto 01 — Novo Assistente de Instalação (`bootstrap/nox-install.py`, `install.sh`, `scripts/lib/common.sh`):**
   - Interface interativa TUI em `curses` com identidade **Obsidian Purple** (roxo escuro e destaques dourados) + fallback linear automático (`--no-tui`, `NO_COLOR`, terminais sem suporte ou não-TTY).
   - Personalização completa com valores recomendados pré-selecionados: disco de destino (mantendo confirmação exata do dispositivo + confirmação destrutiva final), usuário, senha em `tmpfs` (`0700`/`0600`), **hostname editável** (padrão `Nox-Device-PC`), idioma/locale (padrão `en_CA.UTF-8`), teclado (`us-acentos` / `br-abnt2` / `us`), fuso horário (padrão `America/Sao_Paulo`), perfil de CPU (`auto`/`zen4`/`generic-v4`) e roadmap explícito de bootloaders em [`docs/BOOTLOADER-ROADMAP.md`](BOOTLOADER-ROADMAP.md) (mantendo **Limine** como único caminho homologado com Snapper + Secure Boot).
   - Progresso real por etapa e operação (`progress.jsonl` + stream do `archinstall` sem `Executing custom command` opaco e sem percentuais fictícios), pré-diagnóstico de rede/DNS/mirrors, classificação objetiva de falhas, logs separados em `/var/log/nox-archinstall/stages/` e retomada segura com `nox-install --resume-chroot` sem reformatar discos.
2. **Ponto 02 — Remoção Completa do Topgrade e Preservação de Pacman/Paru + Snapper:**
   - Removidos `topgrade-bin`, wrapper `nox-topgrade`, arquivos `configs/topgrade/*` e referências ativas ao Topgrade.
   - Mantidos integralmente `sudo pacman -Syu`, `paru -Syu`, Snapper PRE/POST (`root` máx. 2 snapshots), consolidação de múltiplas transações do `paru` em [`configs/bin/nox-snapper-cleanup`](../configs/bin/nox-snapper-cleanup), `snap-pac`, `limine-snapper-sync`, `protonplus` e `proton-cachyos-slr`.
3. **Ponto 03 — Reprodução do Visual Real do Noctalia Shell ([`configs/noctalia/nox-appearance.toml`](../configs/noctalia/nox-appearance.toml)):**
   - Capturadas diretamente da estação física e integradas sem cache, credenciais ou apps não solicitados: barra superior transparente (`background_opacity = 0.0`), cápsula central `group:g1` (`clock`, `media`), dock transparente em `overlay` (`smart_auto_hide = true`, `icon_size = 49`, `magnification_scale = 1.5`, `pinned = ["firefox"]`), preferências de OSD e escalas individuais de widgets.
4. **Ponto 04 — Correção Definitiva dos Monitores no Umbriel (`165 Hz` + `100 Hz`):**
   - Corrigida a causa raiz em [`configs/bin/nox-display-profile`](../configs/bin/nox-display-profile): suporte à chave `refresh_mhz` do `umbriel outputs --json`, eliminação da preferência indevida pelo modo `preferred` de `60 Hz` do AOC `24B35HM2`, preservação de `@100`/`@165` mesmo sobre modos sysfs sem sufixo e escopo restrito ao perfil Samsung + AOC (não aplicando `transform = "90"` a monitores ou VMs diferentes).
   - Removida a chave obsoleta `scroll_wheel_step = 60` de [`configs/umbriel/config.toml`](../configs/umbriel/config.toml), validando com `umbriel config validate`.
5. **Ponto 05 — Headset Fuxi H3 (Autosuspend USB e Microfone):**
   - Adicionadas as regras preventivas [`99-fuxi-h3-power.rules`](../configs/udev/99-fuxi-h3-power.rules) (`/etc/udev/rules.d/99-fuxi-h3-power.rules`, restrita a `040b:0897`) e [`99-fuxi-h3-mic.conf`](../configs/wireplumber/99-fuxi-h3-mic.conf) (`~/.config/wireplumber/wireplumber.conf.d/99-fuxi-h3-mic.conf` com `session.suspend-timeout-seconds = 0`).
6. **Ponto 06 — Controle 8BitDo Ultimate 2 Wireless (`DInput` / Steam Input):**
   - Adicionada a regra udev [`71-8bitdo-u2w.rules`](../configs/udev/71-8bitdo-u2w.rules) (`/etc/udev/rules.d/71-8bitdo-u2w.rules`, `MODE="0660", TAG+="uaccess"` para `2dc8:6012` USB/2.4 GHz e `*2DC8:6012*` Bluetooth), preservando XInput (`2dc8:310b`) e documentando inicialização DInput (`B + Home`).
7. **Ponto 07 — Limpeza Inteligente do Launcher Noctalia:**
   - Provedor `/tools` isolado da pesquisa global (`global = false` em [`nox-launcher.toml`](../configs/noctalia/nox-launcher.toml)).
   - Adicionado [`nox-launcher-filter`](../configs/bin/nox-launcher-filter) acionado sob demanda via unidade `systemd --user` [`nox-launcher-filter.path`](../configs/systemd/nox-launcher-filter.path) (`WantedBy=default.target`), ocultando não destrutivamente exportações Android do Waydroid (preservando `Waydroid.desktop`), atalhos individuais de jogos Steam (preservando `steam.desktop`), `jconsole`/`jshell`, duplicatas de console (`scrcpy-console.desktop`) e ferramentas técnicas, mantendo aplicativos convencionais futuros visíveis e suportando exceções em `~/.config/nox/launcher-policy.toml`.

## 2. Cadeia Congelada Verificada (`manifests/release.json`)

| Artefato | Commit Imutável | SHA-256 |
|---|---|---|
| [`i`](../i) | `f88a6452635b9a8c4a159eb9091d04edec0074b1` | `2601c192d929f3142db294cf5f2e263fc91f589e702e7e617b366bf7d26e8025` |
| [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `174b165f7a74800100ea1f55ae36ccb643c352e7` | `bd67be43249223c2639d34a27465c6544a8a519d0a230cbeb9e52772792adaaf` |
| [`user_configuration.json`](../user_configuration.json) | `548f9ce3aca89813aa959d8e84c61132e8e448c9` | `8ae44c9cdc7ae32dc14bd531a0900d20cb72480588540e1e1ca3414ec40c5f64` |
| `nox-archinstall-payload-v1.1.0.tar.gz` | `548f9ce3aca89813aa959d8e84c61132e8e448c9` | `ae656607bc3a3abe0b54cdf2f0ad54a89f5c90dc05b8e0a5beab134fcc891473` |
| `nox-archinstall-payload-v1.1.0.tar.gz.sha256` | `—` | `afddb47a584c6ade51089d23a953fdc13d5cf5c0fa575de92134955d6dd19713` |

## 3. Resumo de Validação e Limitações Físicas

- **VM limpa QEMU/KVM OVMF SecBoot (`archlinux-x86_64.iso`, `archinstall 4.5`):** instalação completa com `INSTALL_EXIT_CODE=0` (`Nox-VM-Homolog`), fumaça TUI PTY (`TUI_HAS_NOX=True`), `Boot 1` e `Boot 2` consecutivos 100% `PASS` (`linux-cachyos 7.3.8-1`, `0` falhas `systemd`, transações reais `pacman` + `paru` + Snapper PRE/POST + `nox-limine-integrity --verify`, `noctalia config validate`, `umbriel config validate`, `nox-launcher-filter.path` ativo automaticamente).
- **Limitações de testes físicos documentadas:** taxas reais de `165 Hz`/`100 Hz` nos monitores Samsung/AOC, estabilidade prolongada do dongle físico Fuxi H3 e reconhecimento físico dos botões `PL`/`PR`/`L4`/`R4` e giroscópio do 8BitDo Ultimate 2 Wireless no Steam Input dependem do hardware físico real e seguem registrados para conferência em [`POST_INSTALL_CHECKS.md`](POST_INSTALL_CHECKS.md).
