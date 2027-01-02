# Release Notes — Nox Archinstall `v1.2.1` (Otimização Global, Notificações Seletivas, Launcher Definitivo & Hardening)

> **Estado:** Release oficial estável `v1.2.1` — rodada profunda de otimização de ponta a ponta, reformulação seletiva das notificações/OSDs, correção definitiva do filtro do launcher, hardening de `nox-pollen-ctl`/Pollen Greeter/`--resume-chroot`, correção da exibição de progresso do `pacman`/`archinstall` na TUI e homologação real em VMs QEMU/KVM + OVMF (`6 GiB` e `12 GiB`).
> **Repositório oficial:** [`Awerkori/nox-arch-install`](https://github.com/Awerkori/nox-arch-install). As releases anteriores [`v1.2.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.0), [`v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0), [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) e [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) permanecem integralmente preservadas.

## 1. Comparativo Real de Desempenho (`v1.2.0` × `v1.2.1`, VM `6 GiB` RAM / `4 vCPU`, desktop ativo)

| Métrica | `v1.2.0` (Baseline) | `v1.2.1` (Candidata) | Delta |
|---|---:|---:|---:|
| **Boot kernel** | `1.550 s` | **`1.089 s`** | **−29.7%** |
| **Boot userspace (`systemd-analyze`)** | `5.252 s` | **`1.868 s`** | **−64.4%** |
| **`graphical.target`** | `5.248 s` | **`1.868 s`** | **−64.4%** |
| **RAM usada em repouso (desktop ativo)** | `1302.2 MiB` | **`1266.9 MiB`** | **−35.3 MiB** |
| **Processos / Serviços ativos (sys/user)** | `194` (`21` / `11`) | **`186` (`20` / `10`)** | **−8 procs / −2 serviços** |
| **`launcher-filter sync` (mediana)** | `180.6 ms` | **`130.4 ms`** | **−27.8%** |
| **`launcher toggle` (mediana / p95)** | `110.2` / `175.8 ms` | **`41.7` / `92.5 ms`** | **−62.2%** |
| **`nox-system-tools-launch --dry-run` (mediana)** | `187.5 ms` | **`131.6 ms`** | **−29.8%** |
| **Abertura `kitty` (mediana / p95)** | `677.3` / `1078.7 ms` | **`518.5` / `810.8 ms`** | **−23.4%** |
| **Abertura `luciole` (mediana / p95)** | `444.7` / `464.9 ms` | **`359.1` / `400.5 ms`** | **−19.2%** |
| **Abertura `pollen-settings` (mediana)** | `606.2 ms` | **`419.8 ms`** | **−30.7%** |
| **`fio` rand4k read IOPS (p99 lat)** | `442.8` (`6914 us`) | **`583.4` (`5734 us`)** | **+31.8% IOPS / −17% lat** |
| **`fio` rand4k write IOPS (p99 lat)** | `198.1` (`6586 us`) | **`259.1` (`6062 us`)** | **+30.8% IOPS / −8% lat** |
| **`mpvpaper` fullscreen CPU (auto-pause)** | `0.33%` | **`0.33%`** | Auto-pause preservado |
| **Coredumps / Unidades `failed`** | `0` / `0` | **`0` / `0`** | Limpo |

> **Nota em `12 GiB` RAM / `8 vCPU`:** boot userspace de **`1.031 s`** (`graphical.target`: **`1.028 s`**, kernel: **`1.080 s`**). Os números de `mpvpaper` visível (`~360%` em 4 vCPU / `~560%` em 8 vCPU) refletem decodificação por software sob `virtio-vga`; em hardware físico com GPU AMD Radeon RX 9060 XT aplica-se `hwdec=auto-safe` via VA-API.

## 2. Principais Melhorias e Correções

### Notificações Seletivas & OSD Minimalista (`configs/pollen/nox-notifications.toml`)
- **Silenciados automaticamente (Low/Normal, preservando Critical com toast + histórico + som):** avisos internos de baixa/normal prioridade do `Pollen Desktop`, utilitários de captura/clipboard (`flameshot`, `grim`, `satty`, `spectacle`, `swappy`, `slurp`, `wl-copy`, `cliphist`, `copyq`), categorias/players MPRIS (`x-gnome.music`, `media`, `Spotify`, `VLC`, `mpv`, `Rhythmbox`, `Strawberry`, `Amberol`, `Cider`, `Lollypop`, `Audacious`, `Elisa`, `playerctl`) e wallpaper (`mpvpaper`, `Video Wallpaper`, `waypaper`, `swww`).
- **Preservados integralmente:** `Discord`, `Telegram Desktop`, `WhatsApp`, demais aplicativos convencionais, alertas **Critical** internos do Pollen e do sistema, e **OSDs discretos** apenas para volume, microfone e brilho (`DND` permanece `false`).

### Otimização Global Adaptativa (`scripts/lib/hw-detect.sh`)
- **CPU / Scheduler / GameMode:** `ananicy-cpp` configurado com `apply_nice/sched/latnice = false` mantendo `ionice/oom_score_adj/cgroup = true` (evita conflito com `scx_lavd`), hook `nox-gamemode-hook`, e `[gpu]` no `gamemode.ini` habilitado somente em GPUs AMD DPM físicas.
- **Memória / I/O / NVMe / Boot:** `vm.dirty_bytes` e `vm.dirty_background_bytes` dimensionados por faixa de RAM (sem duplicar chaves do `cachyos-settings`), `vm.watermark_scale_factor = 125`, template slice `user-.slice.d/90-oom-protection.conf`, `nvme_core.default_ps_max_latency_us=5500` em NVMe físico não-notebook, `65-nox-io.rules`, `nox-limine-integrity --fast-check` com stamp no shutdown, e remoção de `network-online.target` do `nox-first-boot.service`.
- **Rede & Periféricos:** `TCP BBR` + `tcp_slow_start_after_idle = 0`, `tcp_notsent_lowat = 131072`, buffers TCP `16 MiB`, `99-nox-dns.conf`, `80-nox-r8169-eee.rules` (EEE desligado na RTL8125), `WIRELESS_REGDOM` adaptativo e `70-nox-input-power.rules` (isenção de autosuspend USB HID).
- **Áudio:** drop-ins PipeWire/PipeWire-Pulse adaptativos (`256/64` físico, `512/256` VM; no ambiente VM o `pipewire.conf` upstream aplica piso `min-quantum = 1024` automaticamente para segurança contra estalos).
- **Pollen / Umbriel / `mpvpaper`:** `[animation.springs]` responsivos, `weather.enabled = false`, `fetch_exchange_rates = false`, `nvidia_sync_workaround = false`, polling dinâmico `2s/10s/30s` + `hwdec=auto-safe` + `no-config` + `onSuspend`/`onResume` + correção de `queryMpvBoolProp` no `mpvpaper_service.luau`, e `nox-session-init` sem jobs `&` órfãos.

### Reformulação Definitiva do Launcher (`nox-launcher-filter` + `launcher.luau`)
- Corrigida ocultação de `md.obsidian.Obsidian.desktop`, `org.zaproxy.ZAP.desktop`, `io.mpv.Mpv.desktop`, jogos Flatpak Bottles, `steam -applaunch`, subdiretórios recursivos Wine e duplicata `app.fluxer.FluxerDesktop.desktop`.
- Limpeza automática de overlays órfãos quando upstream muda `NoDisplay=true`, busca preservando todos os `Name[*]` (incluindo português sob `en_CA.UTF-8`), cache-first O(1) em `nox-system-tools-launch`, stamp SHA-256 anti-varredura e `launcher.luau` retornando `{}` para busca vazia.
- **Teste de rajada:** 150 arquivos `.desktop` gravados em `17.0 ms` foram coalescidos em uma única execução (`127 ms` CPU, `14.5 MiB` pico, `0/SUCCESS`, zero loop).

### Bugs Críticos Encontrados na Homologação Real & Corrigidos na Fonte
1. **Incompatibilidade upstream `pollen-git` `pkgrel=3` (`pollen-login` crash):** o pacote AUR passou `-Dgreeter_user=greeter` enquanto seu `sysusers` criava `pollen-greeter`, derrubando `pollen-login.service` no boot. Corrigido com `[greeter] user = "pollen-greeter"` e `state_dir = "/var/lib/pollen-greeter"` em [`configs/pollen-greeter/config.toml`](../configs/pollen-greeter/config.toml) + override `/etc/tmpfiles.d/pollen-greeter.conf` em `scripts/51-input-displays.sh` (eliminando também o erro `systemd-tmpfiles` do journal).
2. **Chave inválida no Umbriel `1.3.1`:** `input.mouse.scroll_wheel_step = 60` reprovava `umbriel config validate` na etapa `51-input-displays`. Removida de [`configs/umbriel/config.toml`](../configs/umbriel/config.toml).
3. **Filtro de progresso do `pacman` / oscilações de fase na TUI:** `bootstrap/nox-install.py` ainda deixava vazar `5228` de `6320` frames reais do `archinstall 4.5` (`[####---] NN%`) e oscilava fases ao casar `mkinitcpio`/`btrfs-progs`/`Creating user 'git'`. Corrigido com sanitizador + inferência monotônica por rank (`0` barras vazadas no replay completo de 6320 frames) + limpeza de tela `\x1b[2J\x1b[H` ao sair do curses.
4. **`--resume-chroot` sem `genfstab` após aborto:** adicionado `_ensure_resume_fstab()` em `bootstrap/nox-install.py` para mesclar entradas ausentes (`/`, `/home`, `/var/log`, `/var/cache/pacman/pkg`, `/boot`) sem duplicar `/.snapshots` ou `/nox-swap`.
5. **Bug de escopo `trap EXIT` + LTO via ZRAM em `nox-pollen-ctl` / `aur.sh`:** corrigido `local tmpdir` inacessível no `trap EXIT` sob `set -u` (agora `_NOX_TMPDIR` global + `cd "$tmpdir"`), adicionados `--skipreview --sudoloop --mflags` no `cmd_update`, e gate de `OPTIONS+=(!lto)` ajustado para `MemAvailable < 14 GiB` **físico** (excluindo swap ZRAM, preservando LTO completo em desktops 16–32 GiB).
6. **Compatibilidade de prompt no `nox-limine-snapper-restore`:** o upstream `limine-snapper-restore` passou a exibir `Choice [r/l/c]:` (em vez de `Choice:`), travando o encaminhamento TTY do wrapper. Atualizado [`configs/bin/nox-limine-snapper-restore`](../configs/bin/nox-limine-snapper-restore) para responder `r` quando `Snapshot ID` coincidir com a escolha pré-validada, devolver controle ao TTY com `l` caso divirja, e manter suporte legado a `Choice:`.

### Recuperação Real Validada em VM (`v121-cand`, `PASS_REAL`)
- **Ciclo completo `nox-pollen-ctl`:** `r1142 (bdf3d3a38)` → `rollback 88110a43c (r1139)` + Reboot 1 → `update` via `paru` (`r1150.g6f6e6f421`) + Reboot 2 → `rollback` padrão sem argumentos (`r1142.gbdf3d3a38`) + Reboot 3 (`pollen-desktop 1.3.1 (bdf3d3a38ce0)`, plugins `nox/launcher-hidden` e `nox/mpvpaper` ativos, `0` falhas system/user, `0` coredumps, `0` erros `systemd-tmpfiles`).
- **Atualização + Boot de Snapshot + Restauração Durável + Dirty Marker:** `pacman -Syu` (13 upgrades reais) + reinstalação `linux-cachyos` (Snapper PRE `#13` / POST `#14`); boot direto via menu Limine `//Snapshots → ///Ponto de Segurança` (`btrfs-overlayfs`, sentinela `BEFORE_TX` confirmada sobre `AFTER_TX`); restauração durável (`subvol=/@`, backup `#15`, sentinela `BEFORE_TX` persistente após reboot, `nox-limine-integrity --verify` e `nox-secureboot-verify` `OK`); recuperação `/run/nox-limine-tx.dirty` via `--repair-if-dirty` (`DIRTY_MARKER_CLEARED=OK`).

## 3. Cadeia Congelada Verificada (`manifests/release.json`)

> **Homologação do Pollen:** `pollen-git 1.3.1.r1142.gbdf3d3a38-1` (`bdf3d3a38ce0e934a2dd4437a054a87a18befe7a`) fixado por padrão nas instalações limpas (`NOX_POLLEN_COMMIT=HEAD` opt-out).
> **Ciclo `nox-pollen-ctl` validado em VM real:** `r1142 (bdf3d3a38)` → `rollback 88110a43c` (`r1139`) + reboot → `update` via `paru` (`r1150.g6f6e6f421`) + reboot → `rollback` padrão (`r1142.gbdf3d3a38`) + reboot.

| Estágio | Artefato | Commit de Origem Imutável | SHA-256 |
|---|---|---|---|
| **Estágio 1 (Iniciador)** | [`i`](../i) | `1bb31e4b644363aad93555dd68657e687995fcde` | `d1396532122a18a4c4f1ed2274fc48bf227b3e416597f8ffa0a2fc5e6fbf04a7` |
| **Estágio 2 (Bootstrap)** | [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `a1acd475f3290c0e8a271f0635ddeffb8d971bd6` | `27b6727b0ae658b1d38c07d6ace52a7605d3e028752462296c943b8c030aa70f` |
| **Estágio 3 (Configuração)** | [`user_configuration.json`](../user_configuration.json) | `6af344c95ee1b5a31fda07dacc9deb5d730b1555` | `df0ee6e845e05de8e5f97413d07f1c36311c3a0005efe6dc4754f8d1c010a758` |
| **Estágio 4 (Payload)** | `nox-archinstall-payload-v1.2.1.tar.gz` | `6af344c95ee1b5a31fda07dacc9deb5d730b1555` | `cf5c38ba22e87cabb66e19c2ff1b4af4615b10935c29370be1c6f122f6fcacd3` |
| **Arquivo `.sha256`** | `nox-archinstall-payload-v1.2.1.tar.gz.sha256` | `—` | `0524e13fe6c9bdfeb63ae687fa568743b23db79f9b19b642365fea162049222e` |
