# Relatório Final de Auditoria de Engenharia, Hardening de Segurança e Homologação — Nox Archinstall (`v1.2.1` + Histórico `v1.0.1` / `v1.0.2` / `v1.1.0` / `v1.2.0`)

> **Histórico e versões:**
> - Pré-release [`v1.0.0-rc10`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0-rc10): preservada integralmente em [`docs/history/FINAL-AUDIT-REPORT-v1.0.0-rc10.md`](history/FINAL-AUDIT-REPORT-v1.0.0-rc10.md).
> - Release estável publicada [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0): documentada em [`docs/history/FINAL-AUDIT-REPORT-v1.0.0.md`](history/FINAL-AUDIT-REPORT-v1.0.0.md) (artefatos, tag e commit `73c21a171e4c672662feb35756dd7c46e54036c2` preservados sem alteração retroativa).
> - Release estável publicada [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) ([PR #1](https://github.com/Awerkori/nox-arch-install/pull/1), commit `efc8e9018a2c4bf15ff3493af1f36d0b7eddc84a`, payload SHA-256 `52008f9c454c8b39c91d6e51b3546f6a76546f021c3c6a0850dc7a55d5bf92b2`).
> - Release estável publicada [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2) ([PR #3](https://github.com/Awerkori/nox-arch-install/pull/3), commit `badeda3120d107c0a43deab53c25c808cd38f1f5`) — integra `discord-game-presence` (`0.2-1`, AUR).
> - Release estável publicada [`v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0) ([PR #5](https://github.com/Awerkori/nox-arch-install/pull/5)) — preservada integralmente em [`docs/RELEASE-NOTES-v1.1.0.md`](RELEASE-NOTES-v1.1.0.md).
> - Release estável **`v1.2.0`** ([`docs/RELEASE-NOTES-v1.2.0.md`](RELEASE-NOTES-v1.2.0.md)): migração integral para **`Pollen Desktop`** (`pollen-git` commit `88110a43c013b7ecfbd0af9b19cd27378c9fb0e4`, `1.3.1.r1139.g88110a43c-1`), preservada integralmente.
> - Release estável **`v1.2.1`** ([`docs/RELEASE-NOTES-v1.2.1.md`](RELEASE-NOTES-v1.2.1.md)): otimização global adaptativa (`hw-detect.sh`), notificações seletivas & OSD minimalista (`nox-notifications.toml`), correção definitiva do launcher (corpus sanitizado 90 entradas + teste de rajada 150 arquivos), fix `pollen-greeter`/`tmpfiles.d`, sanitizador monotônico de progresso do `archinstall 4.5`, `_ensure_resume_fstab()`, hardening do `nox-pollen-ctl` (`pollen-git` **`bdf3d3a38ce0e934a2dd4437a054a87a18befe7a`**, `1.3.1.r1142.gbdf3d3a38-1`) e homologação real em VMs QEMU/KVM OVMF (`6 GiB` e `12 GiB`).

---

## 0. Homologação Vigente (`v1.2.1` — Otimização Global, Notificações Seletivas & Hardening)

### Cadeia Acíclica de Commits Imutáveis e Hashes SHA-256 (`v1.2.1` em `manifests/release.json`)

| Estágio | Artefato | Commit de Origem Imutável | SHA-256 |
|---|---|---|---|
| **Estágio 1 (Iniciador)** | [`i`](../i) | `52893e5e3265f9ec3f2144db3a55194e0ac22309` | `5451afa6833ac1437a7ba3d697e46bb93d085625922bc8183887fdbdf12c1c1a` |
| **Estágio 2 (Bootstrap)** | [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `6b674bcf34619df2720d2c9ec9da7cd3dda3abf7` | `9f62681b0a90bc4ac096b69c4d8f066f5c588af73e590ec3ee28be722d36cf00` |
| **Estágio 3 (Configuração)** | [`user_configuration.json`](../user_configuration.json) | `c8aa306c99a1ae7d99521d8f875cd879c319414f` | `37cdd277c4adc693c5575992f6f1c62aadabc7c093dc6cf740c3d2dc7281f86e` |
| **Estágio 4 (Payload)** | `nox-archinstall-payload-v1.2.1.tar.gz` | `c8aa306c99a1ae7d99521d8f875cd879c319414f` | `1824450b6f27b400d7b282ff47201426874d1712310be2681959f3c5d3527a32` |
| **Arquivo `.sha256`** | `nox-archinstall-payload-v1.2.1.tar.gz.sha256` | `—` | `6f70e327ff9c587a0dc145f035776e67f96e6934f731f2960dc1ae0d2d5dcb98` |

### Comparativo Real em VM Limpa (`6 GiB` RAM / `4 vCPU`, desktop ativo)

| Critério | `v1.2.0` (Baseline) | `v1.2.1` (Pollen `bdf3d3a38`) | Classificação |
|---|---:|---:|---|
| **Boot kernel / userspace / `graphical.target`** | `1.550s` / `5.252s` / `5.248s` | **`1.089s` / `1.868s` / `1.868s`** (**-29.7% / -64.4%**) | `PASS_REAL` |
| **RAM usada / Processos / Serviços (sys/user)** | `1302.2 MiB` / `194` (`21/11`) | **`1266.9 MiB` / `186` (`20/10`)** | `PASS_REAL` |
| **Launcher `sync` / `toggle` / `hidden-launch`** | `180.6` / `110.2` / `187.5 ms` | **`130.4` / `41.7` / `131.6 ms`** (**-27.8% / -62.2% / -29.8%**) | `PASS_REAL` |
| **`kitty` / `luciole` / `pollen-settings`** | `677.3` / `444.7` / `606.2 ms` | **`518.5` / `359.1` / `419.8 ms`** | `PASS_REAL` |
| **`fio` rand4k read / write IOPS** | `442.8` / `198.1` | **`583.4` / `259.1`** (**+31.8% / +30.8%**) | `PASS_REAL` |
| **Notificações seletivas & OSD (`DND=false`)** | Pop-ups redundantes | 7 eventos silenciados; Discord/Telegram/WhatsApp/Critical/OSD preservados | `PASS_REAL` |
| **Launcher real + rajada 150 arquivos** | Gaps Obsidian/ZAP Flatpak | `4` apps base limpos; `jdk21`/`qt6-tools` pesquisáveis; 150 arquivos em 1 execução (`127 ms`, `14.5 MiB`) | `PASS_REAL` |
| **Corpus sanitizado (90 entradas reais)** | N/A | `20` apps convencionais visíveis, `50` ocultos pelo Nox (`Obsidian`/`ZAP` Flatpak, Wine, Bottles, Steam, Waydroid, JDK, Qt), `16` upstream intactos | `PASS_COMPLEMENTARY` |
| **Soak test 50 ciclos + Multi-res (`1360x768`, `1920x1080`, `1280x800`)** | N/A | `pollen_rss 268.8→273.4 MiB`, `umbriel_rss 238.5→228.6 MiB`, `0` falhas, `0` coredumps | `PASS_REAL` |
| **Ciclo `nox-pollen-ctl` (`r1142 → r1139 → r1150 → r1142` + 3 reboots)** | Sem pin padrão | Downgrade/upgrade/rollback padrão verificados (`bdf3d3a38ce0`, plugins carregados, `0` falhas, `ROLLBACK_TMPDIR_CLEANED`) | `PASS_REAL` |
| **Limine Snapshot Boot + Restauração Durável + Dirty Marker** | `Choice:` legado | `pacman -Syu` + `linux-cachyos` (PRE `#13`/POST `#14`), boot `Ponto de Segurança` (`overlay`, `BEFORE_TX`), restore durável (`subvol=/@`, backup `#15`, `BEFORE_TX`), fix `Choice [r/l/c]:`, `nox-limine-integrity --repair-if-dirty` limpou `.dirty` + `OK` | `PASS_REAL` |
| **Sanitizador `archinstall 4.5` (6320 frames reais)** | Barras vazando | `0` barras vazadas, 4 fases monotônicas | `PASS_AUTOMATED` |
| **Decodificação VA-API `mpvpaper` / `screenshot-all` EGL** | Software `virtio-vga` | `pause=true` derruba CPU de software para `0.50%`; HW decode/EGL dependem da RX 9060 XT | `HARDWARE_PHYSICAL_REQUIRED` |

---

## 0.1. Histórico Homologado (`v1.2.0` — Migração Pollen Desktop)

### Cadeia Acíclica de Commits Imutáveis e Hashes SHA-256 (`v1.2.0` em `manifests/release.json`)

| Estágio | Artefato | Commit de Origem Imutável | SHA-256 |
|---|---|---|---|
| **Estágio 1 (Iniciador)** | [`i`](../i) | `0e22c8eae17efb163ef2763a85b61a0732aac8c5` | `4d880e7965960e83042e5c82877bc4a89cab4f84e6672680f922c8e1686dd340` |
| **Estágio 2 (Bootstrap)** | [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `73fa025b96ee0f6081a9121d3e177d7bf984c902` | `994bc1a2186aec429a1c51789709cc01e106f7b361b57be8552e1cdb3c8da714` |
| **Estágio 3 (Configuração)** | [`user_configuration.json`](../user_configuration.json) | `f24461166cc0580c388b6390fdf9ccf228f7f1ab` | `f0ba095bc995aedc04286a9bad64c48ca495bd0b7dbc90a48f66ddfc2c735f01` |
| **Estágio 4 (Payload)** | `nox-archinstall-payload-v1.2.0.tar.gz` | `f24461166cc0580c388b6390fdf9ccf228f7f1ab` | `c74ed62a4182346ae8769e6e4ebbf74d16dd8929a0fd57fd937b7dc4b4e2f9b2` |
| **Arquivo `.sha256`** | `nox-archinstall-payload-v1.2.0.tar.gz.sha256` | `—` | `58b3ff3199cd5c79f521090e568f23acc822d55677645faed6881a25b57a19e0` |

### Comparativo Real em VM Limpa (6 GiB / 6 vCPU / 40 GiB) e Resultados Testes A–F

| Critério | `v1.1.0` (Teste A) | `v1.2.0` (Pollen `88110a43c`) | Classificação |
|---|---|---|---|
| **Instalação limpa ISO → `vda`** | `844s` (excl. stall de mirror) | `FINAL_RC=0`, `13/13` etapas, `status.json = SUCCESS`, `/etc/fstab` automático completo, `0` OOM (`4034s` total em VM 6 GiB sem swap; etapas `00`–`40` em `~4m`) | `PASS_REAL` |
| **Boot total / Userspace** | `21.048s` / `12.173s` | **`10.860s` / `3.075s`** (**-48.4% / -74.7%**) | `PASS_REAL` |
| **Reboot real (`boot_id`)** | N/A | `c6d94f81-...` → `c94a9175-...` | `PASS_REAL` |
| **Pacotes base / Pós-`pacman -Syu`** | `697` | **`680`** / **`681`** (`108` explícitos, `573` deps, `2` AUR) | `PASS_REAL` |
| **Unidades com falha (`system`/`user`)** | `0` / `1` | **`0` / `0`** (`SYS_RUNNING=18`, `USER_RUNNING=19`, `0` coredumps) | `PASS_REAL` |
| **Erros EGL/compositor no journal** | `4` | **`0`** (apenas aviso KVM `virt/tdx`) | `PASS_REAL` |
| **Pollen Desktop + `mpvpaper` + Greeter** | Legado Noctalia | `pollen-login` 2 passos, `umbriel@pollen`, `pollen-desktop`, `pollen-polkit`, `mpvpaper` animado no boot, `pollen-desktop config validate` e `umbriel config validate` OK | `PASS_REAL` |
| **Qt / GTK / XWayland / Portais / Áudio / Clipboard** | Legado `qt5ct`/`qt6ct` | `QT_QPA_PLATFORMTHEME=kde` + `Fusion`, `DISPLAY=:0` OpenGL 4.6, portais `gtk`/`luciole`/`umbriel`/`pollen`, PipeWire/WirePlumber, `wl-copy`/`wl-paste`, `notify-send` | `PASS_REAL` |
| **Launcher vazio + apps reais** | Base anterior | Base limpa (`4` apps: `Firefox`, `kitty`, `Luciole`, `ProtonPlus`), `jdk21-openjdk`/`qt6-tools`/`obsidian`/`zaproxy`/`flatpak` ocultos na tela vazia e pesquisáveis, `Obsidian` aberto ao vivo, `pacman -Qkk` `0` alterações | `PASS_REAL` |
| **Fixtures Steam / Waydroid no Launcher** | N/A | `Hollow Knight`, `Hades`, `TEKKEN 7`, `Project Zomboid`, `Honkai Impact 3rd`, `Mihon`, `Firefox`, `Google Play Store` ocultos e pesquisáveis sem duplicatas | `PASS_COMPLEMENTARY` |
| **`pacman -Syu`, `paru -S ed`, `linux-lts`, `snapper undochange`** | Parcial | PRE/POST + cleanup automáticos, `linux-lts` add/remove preservando `//Project Nox`, `undochange` removeu `/etc/nox-recovery-canary`, `nox-limine-integrity --verify` e `nox-secureboot-verify` `PASS` | `PASS_REAL` |
| **Captura nativa `pollen-msg screenshot-all`** | N/A | Na VM `llvmpipe`, helper offscreen `fx_renderer` rejeita software rendering sem `WLR_RENDERER_ALLOW_SOFTWARE` (não inserido em `/etc/environment` para preservar GPU real) | `HARDWARE_PHYSICAL_REQUIRED` |

---

## 1. Identificação da Versão Analisada (`v1.1.0` Candidata + Cadeias Preservadas)

- **Projeto:** Nox Archinstall / Project Nox (`https://github.com/Awerkori/nox-arch-install`)
- **Versão em validação (`v1.1.0`):** branch `feat/v1.1.0-installer-refinement` (manifesto em [`manifests/release.json`](../manifests/release.json), schema v2)
- **ISO oficial homologada:** `archlinux-2026.11.01-x86_64.iso` (`v1.0.1`/`v1.0.2`) e ISO oficial Arch Linux `archlinux-x86_64.iso` (`archinstall 4.5` — homologação `v1.1.0`)
- **Manifesto de integridade:** [`manifests/release.json`](../manifests/release.json) (schema v2)
- **Evidências públicas sanitizadas:** [`docs/evidence/v1.0.1/`](evidence/v1.0.1/MANIFEST.sha256) e [`docs/evidence/v1.0.2/`](evidence/v1.0.2/MANIFEST.sha256)

### Cadeia Acíclica de Commits Imutáveis e Hashes SHA-256 (`v1.1.0` em `manifests/release.json`)

| Estágio | Artefato | Commit de Origem Imutável | SHA-256 |
|---|---|---|---|
| **Estágio 1 (Iniciador)** | [`i`](../i) | `eed4d6b7a7ed15b9d1c277f8ed480f9b5d84546e` | `bb0103f18d83f9c0b7b94c8a4d479e2cdb40a1600f8e2a316ac8d94ab691560e` |
| **Estágio 2 (Bootstrap)** | [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `eb51c51ea8ed1cc1b05faa4fdd9a843c4754ff3d` | `eabf47192b44e68a21fa2d91895999f6b788ddae3cf8b4e80bb74d820d86b5d9` |
| **Estágio 3 (Configuração)** | [`user_configuration.json`](../user_configuration.json) | `ee5dd2a4cfe9d3cab717f797fd881f8c340d9e7b` | `acf42fdf968d17d50d2f35026aee80e3ae897edc850c567dfa9d684391114921` |
| **Estágio 4 (Payload)** | `nox-archinstall-payload-v1.1.0.tar.gz` | `ee5dd2a4cfe9d3cab717f797fd881f8c340d9e7b` | `d7169aba595a483848193598dc35d7409e78c62ace35327e77caab3f3065951c` |
| **Arquivo `.sha256`** | `nox-archinstall-payload-v1.1.0.tar.gz.sha256` | `—` | `41ce9d306293775ba0f73ba7872c54d67808f8c68dbf2c4a6dc3bbe44f91d8d7` |

*(Cadeia publicada e imutável da **`v1.0.2`** preservada: `i` `761725f7279fc11b086f76ab806bef204aec5eba` (`a517cb46a9a1079a1370234dd1be6c9b37a87782be055364932ed58571e7ba05`) → `bootstrap/nox-install.py` `f9f6c46ba7461d5b6166d34706a5bd868ad628c6` (`6d0bf5a220badb5c67d057d7ae81947ff90fca6011c4de4b7a2f442bf8042ddf`) → `user_configuration.json` `e50bab32d642dee85ede329100ba451d2f82f491` (`c7c27cbb719d2dce415c68b2c1926fcafd4656045cfe966ebb3331fb2ffe8775`) → `nox-archinstall-payload-v1.0.2.tar.gz` (`723c46bb9d6ae2965988e99d25b3198340feb24bdf7a71b5f4b0c1179fe5a774`), `.sha256` `249dd2367c6b7bec1f7145b798a8577f8988f0c2c02ef8603c61f27d71969d1f`.)*

*(Cadeia publicada e imutável da **`v1.0.1`** preservada: `i` `978c1f1892d19a42d3b1eb3bc0c2a9f1e9b093db` (`ebd6a651...`) → `bootstrap/nox-install.py` `46d3835b05ab43252454ce1648dd054f110857d5` (`fa6c2a3b...`) → `user_configuration.json` `83624813f3f32fd8608ee881b21b7ab6ec92cf3e` (`9cb32121...`) → `nox-archinstall-payload-v1.0.1.tar.gz` (`52008f9c...`), `.sha256` `c6d52792...`.)*

### Validação Limpa da Revisão `v1.1.0` (QEMU/KVM OVMF SecBoot — Instalação Limpa + Boot 1 + Boot 2 + Testes Unitários)
- **TUI PTY smoke + Instalação limpa (`ISO → vda` com `hostname=Nox-VM-Homolog`):** `TUI_HAS_NOX=True`, `TUI_HAS_MENU=True`, `TUI_HAS_EXTRAS=True`, `INSTALL_EXIT_CODE=0`, `13/13` etapas `.done`, `status.json = SUCCESS`, `progress.jsonl` populado, `install-choices.json` com `kernels=["linux-cachyos"]` e `optional_packages=[]`, `user_credentials.json` ausente de `/mnt/var/log/archinstall/`.
- **Boot 1 (`linux-cachyos 7.3.8-1`, `0` falhas `systemd`):** `DEFAULT_SINGLE_KERNEL=PASS`, `NO_EXTRA_DEFAULT_KERNELS=PASS`, `LIMINE_INTEGRITY=PASS`, `SBCTL_STAGE3=PASS`, `TOPGRADE_ABSENT=PASS`, `TOPGRADE_BIN_ABSENT=PASS`, `TOPGRADE_WRAPPER_ABSENT=PASS`, `TOPGRADE_DIR_ABSENT=PASS`, `UNREQUESTED_APPS_ABSENT=PASS`, teste real multi-kernel (`pacman -S linux-lts` → `MULTI_KERNEL_ADD=PASS` mantendo `default_entry: Arch Linux/Project Nox` + remoção limpa `pacman -Rns linux-lts` removendo `//linux-lts`), transação `paru -S ed` + remoção com Snapper PRE/POST máx. 2 snapshots (`#5`/`#6`, `#7`/`#8`) + `LIMINE_POST_TXN=PASS` + `SBCTL_POST_TXN=PASS`, `noctalia config validate` `PASS` (`background_opacity = 0.0`, dock limpo), `umbriel config validate` `PASS` (`VM_NO_FORCED_90=PASS`, fixture Samsung/AOC emitindo `2560x1440@164.835` e `1920x1080@100`), regras Fuxi H3 (`040b:0897`) e 8BitDo (`2dc8:6012`), filtro inteligente e pesquisa global Noctalia (`LAUNCHER_GLOBAL_TRUE=PASS`, `nox-launcher-filter.path` `enabled`/`active`, `AUTO_PATH_WATCHER=PASS`, `NEW_APP_VISIBLE=PASS`, `SEARCH_STEAM_GAME=PASS`, `SEARCH_WAYDROID_APP=PASS`, `SEARCH_JAVA_TOOL=PASS`, `SEARCH_KOTLIN_TOOL=PASS`, `SEARCH_ANDROID_DISAMBIG=PASS`, `SEARCH_NO_DUPLICATES=PASS`, `SAFE_LAUNCH_DRYRUN=PASS`, `ALLOW_EXCEPTION=PASS`, `ALLOW_NO_DUPLICATE_IN_SEARCH=PASS`, `MAIN_APPS_VISIBLE=PASS`).
- **Boot 2 consecutivo:** `BOOT2_LIMINE=PASS`, `BOOT2_NOCTALIA=PASS`, `BOOT2_UMBRIEL=PASS`, `BOOT2_ALLOW_PERSIST=PASS`, `BOOT2_STEAM_HIDDEN_PERSIST=PASS`, `BOOT2_WAYDROID_HIDDEN_PERSIST=PASS`, `BOOT2_SEARCH_PERSIST=PASS`, `BOOT2_UDEV_PERSIST=PASS`, `0` falhas `systemd`.
- **Suite unitária e de contratos:** `74/74` testes aprovados (`tests/unit/test_nox.py`).

---

## 2. Correções de Hardening e Confiabilidade Aplicadas em `v1.0.1`

### 2.1. Cadeia de Confiança, Reprodutibilidade e Escopo de CI
1. **Estágio 1 (`i`), Estágio 2 (`bootstrap/nox-install.py`) e `bootstrap/nox-bootstrap.sh` — Isolamento de `umask 077`:**
   - **Problema detectado durante a homologação limpa na ISO:** executar o iniciador sob `umask 077` propagava `0077` para o `archinstall`, `pacstrap` e `systemd-nspawn`, fazendo `/mnt/etc` nascer com modo `0700` e derrubando o `dbus-broker-launch` dentro do container temporário de instalação (`Permission denied`).
   - **Correção:** arquivos temporários continuam protegidos em `0700`/`0600` explicitamente (`chmod 700`/`0o600`), mas `i`, `bootstrap/nox-install.py` (imediatamente antes de chamar `archinstall`, restaurando no `finally`) e `bootstrap/nox-bootstrap.sh` (antes da extração e execução de `install.sh`) garantem `umask 022` para o sistema-alvo.
2. **Construção determinística e verificação de cadeia (`scripts/build-release.sh` e `manifests/release.json`):**
   - `build-release.sh` gera `generated_at_utc` real em UTC (`date -u`), reproduz integralmente o manifesto **schema v2**, empacota estritamente arquivos rastreados do runtime via `git ls-files` com `--format=gnu --sort=name --mtime='UTC 2026-01-01' --owner=0 --group=0 --numeric-owner --mode='a+rX,u+w,go-w'` e `GZIP=-n` (garantindo hash idêntico entre Arch Linux local e `ubuntu-latest` no GitHub Actions).
   - Adicionadas as flags `--pin-bootstrap`, `--pin-launcher` e `--verify-only` (esta última valida `payload_sha256`, schema v2, hashes de trabalho e blobs em `git cat-file -p` para toda a cadeia `i → nox-install.py → user_configuration.json → payload`).
3. **CI e detecção de segredos (`.github/workflows/ci.yml`):**
   - Removido `--exclude-dir=.github` do scan de segredos (mantendo apenas `.git`, `dist`, `reports` e `__pycache__`), configurado `fetch-depth: 0` no `actions/checkout` (`v7.0.1`) e adicionado `./scripts/build-release.sh --verify-only` como portão obrigatório.

### 2.2. Correções Fail-Closed de Disco, Snapper, Limine e Secure Boot
1. **`bootstrap/nox-install.py` (`list_candidate_disks` e `verify_disk_safe_to_wipe`):**
   - Verificação fail-closed dos códigos de saída de `lsblk -b -J`, `lsblk -nr -o MOUNTPOINT`, `findmnt -rn -o SOURCE,TARGET` e `swapon --noheadings --raw --show=NAME`.
   - Travessia recursiva da árvore de partições descendentes (`_collect_lsblk_tree`), bloqueio contra alvos `/run/archiso*`, pontos montados ou swap ativo, e reidentificação de `path`/`realpath`/nome/tamanho/modelo/serial/transporte imediatamente antes de invocar o `archinstall`.
2. **`configs/bin/nox-snapper-cleanup` (`_cleanup_lock`):**
   - Falha na abertura/criação do arquivo de lock (`os.open`) ou na aquisição de `fcntl.flock(..., LOCK_EX)` agora aborta **fail-closed** com saída não zero antes de qualquer consulta ou mutação no Snapper (garantindo fechamento do descritor e remoção de lock no `finally`). Modo `--dry-run` sem `--lock-file` permanece somente leitura.
3. **`configs/bin/nox-limine-integrity` e `configs/boot-hooks/95-nox-sbctl-fallback`:**
   - Pré-checagem de todos os binários obrigatórios antes de iniciar mutações, remoção de mascaramento de erros, pós-checagem de `/boot/limine.conf`, inscrição BLAKE2B em ambos os EFIs, assinatura UEFI e `nox-secureboot-verify --ignore-dirty-marker`, preservando `/run/nox-limine-tx.dirty` em qualquer falha (`NOX_PRESERVE_DIRTY_MARKER=1`).
   - Adicionados modos explícitos `--verify`/`--check` (verificação somente leitura) e separação fail-closed quando `/boot/limine.conf` está ausente: preserva `.dirty` e retorna erro sob transação interrompida, modos `--force`/`--repair`/`--verify`/`--check`, ou presença de artefatos Limine instalados; aceita ausência apenas em pré-inicialização limpa antes do `limine-install`.
4. **`configs/bin/nox-secureboot-verify` e `configs/bin/nox-secureboot-enroll`:**
   - Captura real do código de saída de `sbctl status --json` e validação estrita de schema/tipos booleanos em Python (`UNKNOWN` / falha imediata em saída inválida, vazia ou erro).
   - `nox-secureboot-enroll` exige `Setup Mode` válido antes de tocar a NVRAM, valida retorno de todas as etapas sem pular erros e confirma transição pós-enrollment para `User Mode` (`setup_mode == false`), diferenciando `Estágio 4 PASS` (inscrito) de `Estágio 5 PASS` (`--require-active`).
5. **Eliminação de `fatal library error, lookup self` no `pacstrap` (`user_configuration.json` + `scripts/60-snapshots.sh`):**
   - Causa raiz identificada no `/var/log/pacman.log`: `user_configuration.json` pré-instalava `"snapper"` e `"snap-pac"` já no `pacstrap` inicial do `archinstall`, acionando `zz-snap-pac-post.hook` (`ps -p <ppid>` via `libproc2`) em ambiente chroot antes da configuração do Snapper.
   - Removidos `"snapper"` e `"snap-pac"` da lista base de `pacstrap` em `user_configuration.json` (mantendo ambos instalados explicitamente via `SNAP_PAC_SKIP=y pacman -S` no estágio `60-snapshots.sh`, após montagem e configuração completas do sistema-alvo).
6. **Eliminação de colisão em hooks pós-boot e encaminhamento interativo real de TTY no restore (`configs/boot-hooks/95-nox-sbctl-fallback`, `configs/bin/nox-limine-integrity` e `configs/bin/nox-limine-snapper-restore`):**
   - Serialização exclusiva por `flock` e diretório temporário isolado (`mktemp -d`) por execução em `95-nox-sbctl-fallback` e lock dedicado (`202`) em `nox-limine-integrity`, eliminando a colisão `BOOTX64.EFI.nox.tmp` / `unrecognized PE machine` durante transações simultâneas.
   - Correção do código de retorno (`repair_rc`) em `nox-limine-snapper-restore`, supressão de reparo concorrente disparado pelo `limine-snapper-watcher` enquanto `/run/lock/limine-snapper-restore.lock` está ativo, e encaminhamento real do descritor TTY (`3<&0`) no helper PTY até o prompt final `Reboot now? [Y/n]:` (sem ser capturado pelo pipe do heredoc `<<'PY'`).
7. **Integridade de documentação, hashes `v1.0.0` e logs de evidência em `.gitignore`/CI:**
   - Corrigidos URL e hashes congelados da release estável `v1.0.0` em [`docs/INSTALLATION.md`](INSTALLATION.md), unificada a apresentação visual do [`README.md`](../README.md) com captura real do desktop e único comando ativo da release publicada `v1.0.0`, e adicionada exceção `!docs/evidence/**/*.log` em `.gitignore` com checagem `sha256sum -c MANIFEST.sha256` no CI.

---

## 3. Evidência em Testes Unitários, Contratos e Estáticos (Escopo: Local + GitHub Actions)

- **Workflow remoto (`.github/workflows/ci.yml`):**
  - Verificação estática e sintática em **todos os 31 scripts shell** (`bash -n`, `sh -n` para POSIX, `shellcheck -x -P .` e `shfmt -i 2 -ci -d`): **PASS (31/31)**.
  - Validação sintática JSON (`jq empty`) em `user_configuration.json`, `manifests/release.json`, `profiles/hardware.json` e `configs/pollen/palettes/ObsidianPurple.json` (`configs/noctalia/...` nas releases até `v1.1.0`): **PASS (4/4)**.
  - Verificação da cadeia criptográfica (`./scripts/build-release.sh --verify-only`): **`VERIFY_RELEASE_CHAIN=PASS`** (tarball determinístico idêntico localmente e no runner Ubuntu).
  - Scan de segredos incluindo `.github/`: **PASS** (validado em teste unitário com canário injetado em `.github/workflows/canary.yml`).
  - Suite unitária e de contrato (`python3 -B -m unittest discover -s tests/unit -p 'test_*.py' -v`): **PASS (`58/58` testes aprovados, `0` falhas, `0` ignorados)** — incluindo matrizes fail-closed de lock/concorrência Snapper, disco/wipe, JSON do `sbctl`, estados e modo `--verify` do `nox-limine-integrity`, teste PTY interativo completo de `nox-limine-snapper-restore` até `Reboot now? [Y/n]:`, inibição de colisão com `limine-snapper-restore.lock`, diferimento do `snap-pac` fora do `pacstrap`, propagação de `umask 022`, consistência do manifesto schema v2 e checagem documental (`README.md`, `docs/`, `MANIFEST.sha256`). *(Nota: os testes unitários cobrem lógica, contratos, documentos e wrappers com mocks de comandos de sistema onde aplicável; o fluxo real ponta a ponta foi validado separadamente nas VMs limpas abaixo.)*
  - Verificação de integridade das evidências públicas (`cd docs/evidence/v1.0.1 && sha256sum -c MANIFEST.sha256`): **PASS (`41/41` arquivos `OK`)**.

---

## 4. Homologação Real Ponta a Ponta em Duas Instalações Limpas (`ACCEPT-A-CLEAN` e `ACCEPT-B-CLEAN`)

Para eliminar qualquer resíduo de VMs reaproveitadas, foram criadas **duas novas VMs QEMU/KVM do zero** (`nox-archinstall-lab-acceptA-clean` e `nox-archinstall-lab-acceptB-clean`, 6 vCPUs `host-passthrough`, 8 GiB RAM, discos QCOW2 novos de 60 GiB, NVRAM OVMF independente sem chaves pré-inscritas), inicializadas diretamente pela ISO oficial `archlinux-2026.11.01-x86_64.iso` preservando intactas todas as VMs e evidências anteriores (`acceptA`, `acceptB`, `dev1`, `finalA`, `finalB` e `evidence/v1.0.1/`).

> **Transparência de laboratório (`--payload-url`):** Como a tag e os assets da release `v1.0.1` ainda não estão publicados no GitHub (aguardando aprovação humana deste PR), o fluxo real interativo `i` → `bootstrap/nox-install.py` → `user_configuration.json` baixou `i` e `bootstrap/nox-install.py` + `user_configuration.json` diretamente dos commits imutáveis no GitHub com validação SHA-256 completa e utilizou `--payload-url http://192.168.122.1:18443/nox-archinstall-payload-v1.0.1.tar.gz --payload-sha256 5db77939a83f50ceb30b812dfb0d669867c1a0f21ee05fb253dc3137bd0764b4 --allow-insecure-http` apenas para entregar o tarball determinístico gerado pelo próprio `build-release.sh` sobre a rede NAT local do laboratório.

### 4.1. Matriz de Critérios Validados após Boot Real em Disco Instalado

| Critério Verificado | `ACCEPT-A-CLEAN` (Setup Mode) | `ACCEPT-B-CLEAN` (Secure Boot Ativo) | Resultado |
|---|---|---|---|
| **Instalação limpa ISO → `vda`** | `EXIT_CODE=0` em `470s` | `EXIT_CODE=0` em `640s` | **PASS** |
| **Boot Limine direto do disco (`hd`)** | `Project Nox`, `7.3.5-1-cachyos`, `01-limine-boot.png` | `Project Nox`, `7.3.5-2-cachyos`, entrada `Arch-Linux.Project-Nox` | **PASS** |
| **Noctalia Greeter (`greetd`) & Login** | Login gráfico completo (`02-noctalia-greeter.png`) | Login gráfico + lockscreen (`04-lockscreen-clean.png`) | **PASS** |
| **Umbriel (`dwindle`) + Noctalia + Obsidian Purple** | `umbriel`, `noctalia`, `mpvpaper`, `03-desktop-clean.png` | `umbriel`, `noctalia`, `mpvpaper`, `Mod+L` lockscreen | **PASS** |
| **Firefox Pure & Luciole & Kitty/Fastfetch** | `/etc/firefox/policies/policies.json`, `user.js`, `/usr/bin/luciole`, `/usr/bin/kitty`, `/usr/local/bin/fastfetch` | Idênticos (`0` diferenças de pacotes/config) | **PASS** |
| **Kernel único e sistema base** | Apenas `linux-cachyos 7.3.5-1` (`kernel_count=1`) | Apenas `linux-cachyos 7.3.5-2` (`kernel_count=1`) | **PASS** |
| **Btrfs + ZRAM + Swapfile NOCOW** | `@`, `@home`, `@log`, `@pkg`, `@.snapshots`, `@swap` (`compress=zstd:3`), `zram0` `7.7G` (`prio 100`), `/nox-swap/swapfile` `2G` `+C` (`prio 10`) | Idêntico (`zram0` + `/nox-swap/swapfile` `+C`) | **PASS** |
| **Systemd health & root segurança** | `0` falhas (`system` e `user`), `passwd -S root` = `L` (locked) | `0` falhas (`system` e `user`), `passwd -S root` = `L` (locked) | **PASS** |
| **Locale, Fuso & Teclado** | `en_CA.UTF-8`, `America/Sao_Paulo` (`NTP active`), `us-acentos` + `us(intl)` + `.XCompose` | Idênticos | **PASS** |
| **Audio PipeWire + WirePlumber** | `pipewire`, `pipewire-pulse`, `wireplumber` ativos com sink/source | Idênticos | **PASS** |
| **Secure Boot (`Setup Mode` vs `User Mode` / `--require-active`)** | `Setup Mode: Enabled`: Estágios 1–3 `PASS` (`EXIT=0`); `--require-active` falha (`EXIT=1`, esperado antes do enroll) | Após `nox-secureboot-enroll --yes-enroll-uefi-keys --ignore-immutable` + reboot OVMF: `Secure Boot: enabled (user)`, Estágios 1–5 **`PASS` (`EXIT=0`)** | **PASS** |
| **Snapper PRE/POST + Hook `pacman` + Limine Sync** | Config `root` pronta (`current`) | Pares `1-2`, `3-4` e transação real `pacman -S --noconfirm ethtool` (`#5`/`#6`): hook `zzz-99-nox-snapper-cleanup.hook` podou antigos mantendo estritamente **2** snapshots (`#5`+`#6`), normalizou `/boot/limine.conf` (`///Ponto de Segurança` / `///Estado Atualizado`) e revalidou `--require-active` com **`EXIT=0`** | **PASS** |
| **Rollback durável PRE via Limine com Secure Boot ativo** | N/A | Snapshot `PRE #7` restaurado com backup `#10` (`nox-a5-backup`) após mutações descartáveis (`/etc/nox-disposable-rollback-test`, `/usr/local/share/nox-disposable-dir`) e reboot real pelo Limine: mutações ausentes (`PASS_ABSENT`), `/home` sentinel (`147365d8...`) preservado em `@home`, `nox-limine-integrity --verify` **`EXIT=0`**, `nox-secureboot-verify --require-active` **Estágio 5 `PASS` (`EXIT=0`)**, `pacman -Qk linux-cachyos` (`0` ausentes) e `systemd` `0` falhas | **PASS** |

### 4.2. Comparação de Pacotes e Unidades (`ACCEPT-A-CLEAN` vs `ACCEPT-B-CLEAN` vs Inventário)

- **`pacman -Qq` (todos os pacotes):** **`711` vs `711`** — `diff -u` = **0 diferenças** (e **0 diferenças** contra [`INSTALLED-PACKAGES.tsv`](INSTALLED-PACKAGES.tsv)).
- **`pacman -Qqe` (explícitos):** **`100` vs `100`** — `diff -u` = **0 diferenças**.
- **`pacman -Qqm` (AUR):** **`2` vs `2`** (`luciole-git`, `topgrade-bin`) — **0 diferenças**.
- **`systemctl list-unit-files --state=enabled` (sistema):** **`22` vs `22`** — **0 diferenças**.
- **`systemctl --user list-unit-files --state=enabled` (usuário):** **`7` vs `7`** — **0 diferenças**.

*(Registro histórico separado: as evidências anteriores à limpeza permanecem isoladas no laboratório local. A bateria intermediária `ACCEPT-A-CLEAN` / `ACCEPT-B-CLEAN` validou o payload `5db77939...` e os respectivos artefatos seguem preservados em `docs/evidence/v1.0.1/logs/accept*-clean-*`. Após os ajustes finais de boot/restore, o payload definitivo congelado **`52008f9c454c8b39c91d6e51b3546f6a76546f021c3c6a0850dc7a55d5bf92b2`** (`I_URL` no commit `978c1f1892d19a42d3b1eb3bc0c2a9f1e9b093db`, `I_SHA256` `ebd6a6515dad718530486bb8a14d7ce4e3f45d25bd0c7b364ba5b16996f5ce31`) foi integralmente rehomologado do zero em **duas novas instalações limpas independentes (`ACCEPT-A-V101-FINAL` e `ACCEPT-B-V101-FINAL`)**.)*

### 4.3. Homologação Definitiva sobre o Payload Congelado Final (`ACCEPT-A-V101-FINAL` e `ACCEPT-B-V101-FINAL`)

| Critério Verificado | `ACCEPT-A-V101-FINAL` (Setup Mode) | `ACCEPT-B-V101-FINAL` (Secure Boot Ativo) | Resultado |
|---|---|---|---|
| **Instalação limpa ISO → `vda`** | `EXIT_CODE=0`, zero erros `lookup self` (`pacman.log=0`, `install.log=0`, `tty.log=0`) | `EXIT_CODE=0`, zero erros `lookup self` (`pacman.log=0`, `install.log=0`, `tty.log=0`) | **PASS** |
| **Boot em disco (`hd`) + Greeter + Umbriel + Noctalia + mpvpaper** | `7.3.5-2-cachyos`, `SYS_FAILED=0`, `USR_FAILED=0`, `FIRST_BOOT_DONE` | Idêntico, `SYS_FAILED=0`, `USR_FAILED=0`, `FIRST_BOOT_DONE` | **PASS** |
| **Paridade exata A × B** | `711` pacotes / `100` explícitos / `2` AUR / `22` sys units / `7` user units | `diff -u` = **`0` diferenças** entre A e B | **PASS** |
| **Secure Boot (`Setup Mode` → `User Mode` → `--require-active`)** | Estágios 1–3 `PASS`, `nox-limine-integrity --verify` `PASS` | `nox-secureboot-enroll` (`Stage 4`) + reboot OVMF → **Estágio 5 `PASS`** | **PASS** |
| **Snapshot manual + `pacman -S/-Rns tree` + `journalctl`** | N/A | Snapshot `1` (`nox-manual-keep`) preservado após install+remove de `tree`; `0` erros de `95-nox-sbctl-fallback`, `repair_rc` ou colisão no `journalctl` | **PASS** |
| **Rollback durável PRE via `/usr/local/bin/limine-snapper-restore` + 2 reboots** | N/A | `PRE #6` restaurado via PTY interativo até `Reboot now? [Y/n]: n` (`RESTORE_PTY_EXIT=0`, `JOURNAL_FALLBACK_ERRORS_POST_RESTORE=0`); após Reboot 1: mutações descartáveis ausentes, `/home` sentinel (`ab53c5a359bd...`) íntegro, `Stage 5 PASS`; após Reboot 2 consecutivo: `linux-cachyos: 7843 total files, 0 missing files`, GUI ativa, `nox-limine-integrity --verify` `EXIT=0`, **Estágio 5 `PASS`**, `SYS_FAILED=0`, `USR_FAILED=0` | **PASS** |

---

## 5. Evidências Públicas Sanitizadas (`docs/evidence/v1.0.1/`)

Todas as evidências abaixo foram verificadas quanto à ausência de senhas, tokens, chaves privadas, seriais de hardware, endereços MAC e SSIDs Wi-Fi, acompanhadas de [`evidence/v1.0.1/MANIFEST.sha256`](evidence/v1.0.1/MANIFEST.sha256) (`41/41 OK`):

- **Capturas reais das VMs limpas (`docs/evidence/v1.0.1/screenshots/`):**
  1. [`01-limine-boot.png`](evidence/v1.0.1/screenshots/01-limine-boot.png) — Boot pelo Limine (`Project Nox`, kernel `linux-cachyos`, timeout `5s`).
  2. [`02-noctalia-greeter.png`](evidence/v1.0.1/screenshots/02-noctalia-greeter.png) — Noctalia Greeter (`greetd`, sessão `Umbriel`, tema Obsidian Purple).
  3. [`03-desktop-clean.png`](evidence/v1.0.1/screenshots/03-desktop-clean.png) — Desktop limpo inicial com Umbriel, Noctalia Shell e wallpaper animado `mpvpaper`.
  4. [`04-lockscreen-clean.png`](evidence/v1.0.1/screenshots/04-lockscreen-clean.png) — Noctalia Lock Screen na instalação limpa (`Mod+L`).
- **Logs e paridade da rodada intermediária (`docs/evidence/v1.0.1/logs/`):**
  - Resultados de instalação limpa (`acceptA-clean-install-result.txt`, `acceptB-clean-install-result.txt`), pós-boot (`acceptA-clean-verify.log`, `acceptB-clean-verify.log`), listas `pkg-*`/`units-*`, Secure Boot + Snapper + rollback (`acceptB-clean-secureboot-enroll.log`, `acceptB-clean-secureboot-active-and-snapper.log`, `acceptB-clean-snap-pac-and-cleanup.log`, `acceptB-clean-durable-rollback.log`).
- **Logs e paridade da rodada definitiva sobre o payload congelado `52008f9c...` (`docs/evidence/v1.0.1/logs/`):**
  - Resultados de instalação limpa e auditoria zero `lookup self` (`acceptA-v101-final-install-result.txt`, `acceptB-v101-final-install-result.txt`, `accept-v101-final-lookup-self-summary.txt`).
  - Pós-boot e paridade completa A × B (`acceptA-v101-final-verify.log`, `acceptB-v101-final-verify.log`, `accept*-v101-final-pkg-*`, `accept*-v101-final-units-*`).
  - Enrollment UEFI, Stage 5 ativo + `pacman -S/-Rns tree` + rollback durável PRE via PTY interativo e dois reboots consecutivos (`acceptB-v101-final-secureboot-enroll.log`, `acceptB-v101-final-stage5-and-restore.log`, `acceptB-v101-final-reboot1.log`, `acceptB-v101-final-reboot2.log`).

---

## 6. Limitações Conhecidas e Itens Pendentes de Validação Física (`PENDENTE-HARDWARE`)

### 6.1. Limitações Arquiteturais Documentadas
1. **Pinagem de hashes SHA-256 sem chave pública offline pré-instalada na ISO:** A ISO oficial do Arch Linux não inclui chaves públicas do proprietário do Project Nox. A cadeia de confiança utiliza commits imutáveis no GitHub sobre HTTPS/TLSv1.2+ e verificação SHA-256 explícita em cada estágio a partir do comando inicial copiado da documentação.
2. **Releases imutáveis no GitHub (`immutable_releases`):** Proteção da branch `main`, ruleset de tags `refs/tags/v*` (`active`) e **Immutable Releases** (`enabled: true`) habilitados na publicação da `v1.0.1`.

### 6.2. Checklist de Validação Física (`PENDENTE-HARDWARE`)
Os itens abaixo dependem exclusivamente do hardware físico de destino (`PENDENTE-HARDWARE`, procedimento detalhado em [`docs/POST_INSTALL_CHECKS.md`](POST_INSTALL_CHECKS.md)):

- [ ] **GPU ASRock AMD Radeon RX 9060 XT:** aceleração Vulkan/RADV real (`vulkaninfo`, `rocm-smi-lib`, `btop` GPU meter) e vídeo GOP no POST com Secure Boot ativo.
- [ ] **Monitores Samsung Odyssey G5 (`DP-1`, `2560x1440@165Hz`) + AOC 24B35 (`HDMI-A-1`, `1920x1080@100Hz` vertical `90°`):** alinhamento `[2560, -350]` e confirmação presencial das taxas reais de `165 Hz` e `100 Hz` após login físico (a VM QEMU valida apenas saída `Virtual-1` e simulação sobre `--input-json`).
- [ ] **Placa Wi-Fi / Bluetooth Intel AX210 (`iwlwifi` + `iwd`):** conexão Wi-Fi real, `regdomain BR` e pareamento Bluetooth A2DP.
- [ ] **Headset HAVIT Fuxi H3:** teste físico prolongado no dongle `040b:0897` confirmando estabilidade sem suspensão USB (`power/control=on`) nem suspensão de microfone no WirePlumber (`session.suspend-timeout-seconds = 0`), além de `PCM Playback Volume` = 100.
- [ ] **Controle 8BitDo Ultimate 2 Wireless:** pareamento/inicialização física em modo DInput (`B + Home` fora da base) validando botões traseiros (`PL`/`PR`), `L4`/`R4` e giroscópio no Steam Input (a VM valida apenas presença e sintaxe de `/etc/udev/rules.d/71-8bitdo-u2w.rules`).
- [ ] **Microfone analógico P2:** detecção e seleção padrão no WirePlumber sem dispositivo virtual residual.
- [ ] **Teclado AULA F75:** layout `us(intl)` e cedilha (`' + c → ç`) sem chattering.
- [ ] **Secure Boot efetivamente ativo na UEFI da MSI PRO B650M-P (`MS-7E27`, BIOS `1.I2`):** execução presencial das Fases A–E de [`docs/SECURE-BOOT-MSI.md`](SECURE-BOOT-MSI.md), política `FQ0001` (`Deny Execute`) e rejeição física de mídia não assinada.
