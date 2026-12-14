# Release Notes — Nox Archinstall `v1.1.0`

> **Estado:** Release oficial estável `v1.1.0` publicada via [PR #5](https://github.com/Awerkori/nox-arch-install/pull/5) após homologação completa em VM QEMU/KVM OVMF SecBoot e aprovação integral no CI.
> **Repositório oficial:** [`Awerkori/nox-arch-install`](https://github.com/Awerkori/nox-arch-install). As releases imutáveis anteriores [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) e [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) permanecem integralmente preservadas.

## 1. Melhorias da Versão `v1.1.0`

1. **Instalador Interativo Project Nox (`bootstrap/nox-install.py`, `install.sh`, `scripts/lib/common.sh`):**
   - Interface interativa TUI em `curses` com identidade **Obsidian Purple**, simples e equilibrada (com fallback em menu texto `--no-tui` / `NO_COLOR`): **Disco de Instalação** (confirmação exata do dispositivo), **Conta de Usuário & Senha** (`sudo` automático, `root` bloqueado, `tmpfs` `0700`/`0600`), **Hostname editável** (sugestão `Nox-Device-PC`), **Idioma / Teclado / Fuso Horário** e menu discreto **Opções Adicionais** agrupando aplicativos opcionais categorizados (0 por padrão), compressão Btrfs (`zstd`/`zstd:1`/`zstd:6`) + `@swap`, perfil CPU/periféricos e diagnóstico pré-voo de rede/mirrors.
   - Progresso real por etapa e operação (`progress.jsonl`, `1/13`–`13/13`, sem percentuais fictícios), classificação objetiva de falhas, logs separados em `/var/log/nox-archinstall/stages/` e retomada segura `--resume-chroot` sem reformatar discos.
2. **Kernel Único `linux-cachyos`, Suporte Futuro Multi-Kernel/EAC e Remoção do Topgrade:**
   - Instalação padrão e offline instala estritamente **`linux-cachyos`** (+ headers), mantendo repositórios Arch/CachyOS oficiais homologados sem gerenciador arbitrário de repos.
   - Infraestrutura pronta para kernels padrão adicionados manualmente no futuro pelo usuário via **Limine** ([`nox-limine-normalize`](../configs/bin/nox-limine-normalize), [`95-nox-sbctl-fallback`](../configs/boot-hooks/95-nox-sbctl-fallback), [`nox-kernel-ctl`](../configs/bin/nox-kernel-ctl)) + documentação dedicada ao **CachyOS EAC Linux v2** em [`KERNELS-AND-EAC.md`](KERNELS-AND-EAC.md).
   - Removidos `topgrade-bin`, wrapper `nox-topgrade` e arquivos `configs/topgrade/*`, preservando `sudo pacman -Syu`, `paru -Syu`, política Snapper PRE/POST (máx. 2 automáticos, consolidação multi-transação do `paru`, proteção `important=yes`), `snap-pac`, `limine-snapper-sync`, `protonplus` e `proton-cachyos-slr`.
3. **Ponto 03 — Reprodução do Visual Real do Noctalia Shell ([`configs/noctalia/nox-appearance.toml`](../configs/noctalia/nox-appearance.toml)):**
   - Capturadas diretamente da estação física e integradas sem cache, credenciais ou apps não solicitados: barra superior transparente (`background_opacity = 0.0`), cápsula central `group:g1` (`clock`, `media`), dock transparente em `overlay` (`smart_auto_hide = true`, `icon_size = 49`, `magnification_scale = 1.5`, `pinned = ["firefox"]`), preferências de OSD e escalas individuais de widgets.
4. **Ponto 04 — Correção Definitiva dos Monitores no Umbriel (`165 Hz` + `100 Hz`):**
   - Corrigida a causa raiz em [`configs/bin/nox-display-profile`](../configs/bin/nox-display-profile): suporte à chave `refresh_mhz` do `umbriel outputs --json`, eliminação da preferência indevida pelo modo `preferred` de `60 Hz` do AOC `24B35HM2`, preservação de `@100`/`@165` mesmo sobre modos sysfs sem sufixo e escopo restrito ao perfil Samsung + AOC (não aplicando `transform = "90"` a monitores ou VMs diferentes).
   - Removida a chave obsoleta `scroll_wheel_step = 60` de [`configs/umbriel/config.toml`](../configs/umbriel/config.toml), validando com `umbriel config validate`.
5. **Ponto 05 — Headset Fuxi H3 (Autosuspend USB e Microfone):**
   - Adicionadas as regras preventivas [`99-fuxi-h3-power.rules`](../configs/udev/99-fuxi-h3-power.rules) (`/etc/udev/rules.d/99-fuxi-h3-power.rules`, restrita a `040b:0897`) e [`99-fuxi-h3-mic.conf`](../configs/wireplumber/99-fuxi-h3-mic.conf) (`~/.config/wireplumber/wireplumber.conf.d/99-fuxi-h3-mic.conf` com `session.suspend-timeout-seconds = 0`).
6. **Ponto 06 — Controle 8BitDo Ultimate 2 Wireless (`DInput` / Steam Input):**
   - Adicionada a regra udev [`71-8bitdo-u2w.rules`](../configs/udev/71-8bitdo-u2w.rules) (`/etc/udev/rules.d/71-8bitdo-u2w.rules`, `MODE="0660", TAG+="uaccess"` para `2dc8:6012` USB/2.4 GHz e `*2DC8:6012*` Bluetooth), preservando XInput (`2dc8:310b`) e documentando inicialização DInput (`B + Home`).
7. **Ponto 07 (Esclarecido na v1.1.0) — Limpeza Inicial do Launcher Noctalia com Pesquisa Global Sem Duplicatas:**
   - Lista inicial (`default_view = "all"`) permanece organizada apenas com aplicativos gráficos convencionais (preservando `Waydroid`, `Steam`, `OpenRGB`, apps de periféricos e futuros apps instalados via Pacman/Paru/Flatpak/AppImage).
   - Entradas técnicas, consoles OpenJDK (`jconsole`/`jshell`), utilitários Android SDK/Kotlin/Gradle, duplicatas de console (`scrcpy-console.desktop`), atalhos individuais de jogos Steam e aplicativos Android exportados pelo Waydroid são ocultadas da lista inicial por [`nox-launcher-filter`](../configs/bin/nox-launcher-filter) (ativado sob demanda via [`nox-launcher-filter.path`](../configs/systemd/nox-launcher-filter.path) monitorando todos os diretórios XDG de sistema, Flatpak e usuário), **permanecendo integralmente pesquisáveis** ao digitar normalmente no launcher (`global = true` no provedor [`nox-launcher.toml`](../configs/noctalia/nox-launcher.toml) → [`nox-system-tools-list`](../configs/bin/nox-system-tools-list) → execução segura sem shell via [`nox-system-tools-launch`](../configs/bin/nox-system-tools-launch)) com **zero duplicatas** e desambiguação de nomes colidentes (`Firefox (Android)`), além de exceções manuais em `~/.config/nox/launcher-policy.toml`.

## 2. Cadeia Congelada Verificada (`manifests/release.json`)

| Artefato | Commit Imutável | SHA-256 |
|---|---|---|
| [`i`](../i) | `a786765accbe469935dd46e8ff004f7071ee9733` | `dd2a0b5ea2a29e8bc4415273a735bd35c07a15721333edb74e5e9e7797b826a0` |
| [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `54c1e5e162cb39a42be8d9e31092cb54dca0e5b1` | `a466ad4956319ab4dfba9518d8f7b16668009e30532986ac03a08c67de47487c` |
| [`user_configuration.json`](../user_configuration.json) | `f29a93dd447e4dfb425409fe8ccfb748b3016b9b` | `14239405088252dcf82ba5cc042299521064ce3b5096d68dcc8275365ec22aba` |
| `nox-archinstall-payload-v1.1.0.tar.gz` | `f29a93dd447e4dfb425409fe8ccfb748b3016b9b` | `4439900fa6b5bb76ff5e8053d3aca85ca03533ca38156957591acf066bd2f8f1` |
| `nox-archinstall-payload-v1.1.0.tar.gz.sha256` | `—` | `1d7bb6c77762cddcba87e08fe74054e970cbc94a7c4dfb1cecdb00a1fedeb569` |

## 3. Resumo de Validação e Limitações Físicas

- **VM limpa QEMU/KVM OVMF SecBoot (`archlinux-x86_64.iso`, `archinstall 4.5`):** instalação completa com `INSTALL_EXIT_CODE=0` (`Nox-VM-Homolog`), fumaça TUI PTY (`TUI_HAS_NOX=True`, `TUI_HAS_MENU=True`, `TUI_HAS_EXTRAS=True`), kernel único padrão `linux-cachyos 7.3.8-1`, adição/remoção ao vivo de `linux-lts` preservando `//Project Nox` como padrão e integridade Limine/sbctl (`MULTI_KERNEL_ADD=PASS`), `Boot 1` e `Boot 2` consecutivos 100% `PASS` (`0` falhas `systemd`, `paru -S ed` + remoção com Snapper PRE/POST + `nox-limine-integrity --verify`, `noctalia config validate`, `umbriel config validate`, `nox-launcher-filter.path` ativo + pesquisa global encontrando Java/Kotlin/Undertale/Mihon/`Firefox (Android)` sem duplicatas) e `74/74` testes unitários aprovados.
- **Limitações de testes físicos documentadas:** taxas reais de `165 Hz`/`100 Hz` nos monitores Samsung/AOC, estabilidade prolongada do dongle físico Fuxi H3 e reconhecimento físico dos botões `PL`/`PR`/`L4`/`R4` e giroscópio do 8BitDo Ultimate 2 Wireless no Steam Input dependem do hardware físico real e seguem registrados para conferência em [`POST_INSTALL_CHECKS.md`](POST_INSTALL_CHECKS.md).
