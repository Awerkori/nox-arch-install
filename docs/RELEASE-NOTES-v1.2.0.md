# Release Notes — Nox Archinstall `v1.2.0` (Pollen Desktop)

> **Estado:** Release oficial estável `v1.2.0` — migração integral do ecossistema gráfico fragmentado (Umbriel + Noctalia + Greeter + Luciole + portais/polkit separados) para o **`Pollen Desktop`** (`pollen-git`), preservando a identidade visual **Obsidian Purple**, corrigindo **16 defeitos reais** identificados na homologação em VM, reformulando o launcher e reduzindo drasticamente o tempo de boot.
> **Repositório oficial:** [`Awerkori/nox-arch-install`](https://github.com/Awerkori/nox-arch-install). As releases imutáveis anteriores [`v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0), [`v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2), [`v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1) e [`v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0) permanecem integralmente preservadas.

## 1. Principais Mudanças da `v1.2.0`

### Migração Integral para Pollen Desktop
- **Substituição de pacotes legados:** removidos `umbriel`, `luciole-git`, `noctalia`, `noctalia-greeter`, `greetd`, `xdg-desktop-portal-umbriel`, `polkit-gnome`, `nwg-look`, `qt5ct` e `qt6ct` em favor do pacote integrado **`pollen-git`**.
- **Revisão homologada do Pollen:** **`88110a43c013b7ecfbd0af9b19cd27378c9fb0e4`** (`pollen-git 1.3.1.r1139.g88110a43c-1`), que inclui o suporte upstream a *optimized blur* nos materiais do shell e em screenshots (`a297512a5`, `88110a43c`). Testes intermediários B–F foram validados sobre `5170d9106d160d2fac4ae7caa4628ad8bb8d58fd` (`1.3.1.r1137.g5170d9106-1`).
- **Ciclo de vida e rollback:** adicionado [`nox-pollen-ctl`](../configs/bin/nox-pollen-ctl) (`status`, `update` via `paru`, `rollback [commit]`) com registro do commit homologado em `/etc/nox-archinstall/pollen-homologated.env`, permitindo acompanhar o desenvolvimento futuro do Pollen e reverter regressões sem reinstalar o sistema.
- **Identidade Obsidian Purple & Plugins Luau:** barra superior e dock transparentes, relógio `%a, %d %b · %H:%M`, paleta `ObsidianPurple.json`, theming nativo Qt (`QT_QPA_PLATFORMTHEME=kde` + `QT_STYLE_OVERRIDE=Fusion`), GTK3/4, Kitty, btop, Fastfetch, **Pollen Greeter** em 2 passos com emblema Nox, **Pollen Lock Screen**, **Pollen Settings** `980x700` centralizado e plugins empacotados `nox/mpvpaper` (wallpaper animado persistente) e `nox/launcher-hidden` (busca natural de apps ocultos).
- **IPC 1:1:** todos os atalhos e scripts migrados de `noctalia msg` para **`pollen-msg`** e ações nativas do Umbriel (`Mod+L` → `session-lock`).

### Reformulação do Launcher
- **Lista inicial limpa (4 apps na base: `Firefox`, `kitty`, `Luciole`, `ProtonPlus`)** preservando novos aplicativos convencionais instalados futuramente (`pacman`, AUR, Flatpak, Steam, Waydroid).
- **Ocultação dinâmica e busca natural sem prefixos:** jogos individuais Steam/Lutris/Heroic, apps Android exportados pelo Waydroid, Google Play Store, ferramentas OpenJDK (`jconsole`/`jshell`), utilitários Qt (`assistant`, `designer`, `linguist`, `qdbusviewer`), `vkcube`/`vkcubepp`, `Obsidian`, `ZAP` e utilitários técnicos permanecem ocultos quando a busca está vazia e **aparecem instantaneamente** ao digitar na pesquisa principal, sem duplicatas nem modificação de `/usr/share/applications/`.
- **Resiliência:** `nox-launcher-filter.path` agora tolera rajadas de instalação/atualização do `pacman` sem entrar em `start-limit-hit`.

### Desempenho & Robustez do Instalador
- **Mirror CachyOS rápido:** `scripts/10-cachyos-repos.sh` prioriza `cdn77.cachyos.org` quando acessível via IPv4 HTTPS (mantendo todos os mirrors ranqueados abaixo como fallbacks), eliminando gargalos de geo-redirect (~31 KB/s → ~25 MB/s).
- **Build AUR adaptativo à RAM:** `scripts/lib/aur.sh` ajusta o paralelismo (`ninja` shim + `MAKEFLAGS` + `OPTIONS+=(!lto)` quando `< 10 GiB` livres), eliminando OOM kills ao compilar `pollen-git` em VMs de 6 GiB sem swap enquanto preserva `-j12` + LTO em desktops de 30 GiB.
- **TUI Obsidian Purple corrigida:** contraste 8/16-color de VT Linux corrigido (branco sobre magenta em vez de ciano sobre marrom), barra de etapas em linha única, destaque full-width, aviso destrutivo vermelho e versão `v1.2.0` no cabeçalho.

## 2. Comparativo Real de Desempenho (`v1.1.0` × `v1.2.0`, VM 6 GiB / 6 vCPU / 40 GiB)

| Métrica | `v1.1.0` (Baseline Teste A) | `v1.2.0` (Pollen — Final Boot #2) | Variação |
|---|---:|---:|---|
| **Boot total (`systemd-analyze`)** | `21.048s` | **`10.860s`** | **-48.4% mais rápido** |
| **Userspace (`systemd-analyze`)** | `12.173s` | **`3.075s`** | **-74.7% mais rápido** |
| **Pacotes instalados (base limpa)** | `697` | **`680`** (`681` pós-`pacman -Syu`) | **-17 pacotes** |
| **Serviços de sistema ativos** | `20` | **`18`** (`19` pré-reboot) | **-2 serviços** |
| **Unidades com falha (`system`/`user`)** | `0` / `1` (`nox-session-setup`) | **`0` / `0`** | **Corrigido** |
| **Erros EGL / compositor no journal** | `4` (`noctalia-greeter-compositor`) | **`0`** | **Corrigido** |
| **Coredumps** | `0` | **`0`** | **Limpo** |
| **Uso de disco (base `/`)** | `9.5G / 36G` | **`9.4G / 36G`** | **-0.1G** |

## 3. Os 16 Problemas Encontrados e Corrigidos na Homologação

1. `lutris-hades.desktop` vazava no launcher (`nox-launcher-filter` regex ampliada para `lutris:rungame(?:id)?/`).
2. Caminho de templates Pollen incorreto em `scripts/53-appearance.sh` (adicionado `/usr/share/pollen-desktop/assets/templates`).
3. Chave obsoleta `scroll_wheel_step = 60` removida de `configs/umbriel/config.toml`.
4. Ordenação systemd em `nox-session-setup.service` (`After=` inclui `pollen-desktop.service`).
5. Categorias `Game` e `Console` adicionadas a `configs/pollen/plugins/launcher-hidden/{plugin.toml,launcher.luau}`.
6. Gargalo no mirror `download.cachyos.org` mitigado com `cdn77.cachyos.org` preferencial em `scripts/10-cachyos-repos.sh`.
7. Contraste/wrap da TUI em VT Linux corrigidos em `bootstrap/nox-install.py` + versão `v1.2.0`.
8. OOM kill em `pollen-git` em VM de 6 GiB resolvido com shim `ninja`, paralelismo por RAM e `!lto` em `scripts/lib/aur.sh`.
9. `pollen-theme --palette-json` substituído por `--custom ObsidianPurple --dark` em `scripts/53-appearance.sh`.
10. `empty_color = "surface_variant"` inválido corrigido para `"outline_variant"` em `configs/pollen/nox-appearance.toml`.
11. `mpvpaper` sobrescrevia `assignments.json` vazio no primeiro boot (`loadAssignments()` chamado em `onIpc("reapply")`).
12. `nox-launcher-filter.path` sofria `start-limit-hit` em rajadas do `pacman` (`StartLimitIntervalSec=0`, `TriggerLimitIntervalSec=0`, `TriggerLimitBurst=0`, `ExecStartPre=/usr/bin/sleep 0.6`).
13. `vkcube.desktop`, `vkcubepp.desktop` e `vkcube-wayland.desktop` adicionados a `KNOWN_TECHNICAL_IDS`.
14. `Pollen Settings` redimensionado de `1040x860` para `980x700` centralizado (elimina colisão com barra e corte inferior em `1280x800`).
15. Barra superior refinada (`widget_spacing = 10`, ícones `scale = 1.0`, relógio `%a, %d %b · %H:%M`).
16. Busca de apps ocultos no launcher trocada para correspondência exata/substring + fuzzy estrito só no título (sem falsos positivos nem badges reduzidos).

## 4. Cadeia Congelada Verificada (`manifests/release.json`)

| Artefato | Commit Imutável | SHA-256 |
|---|---|---|
| [`i`](../i) | `0e22c8eae17efb163ef2763a85b61a0732aac8c5` | `4d880e7965960e83042e5c82877bc4a89cab4f84e6672680f922c8e1686dd340` |
| [`bootstrap/nox-install.py`](../bootstrap/nox-install.py) | `73fa025b96ee0f6081a9121d3e177d7bf984c902` | `994bc1a2186aec429a1c51789709cc01e106f7b361b57be8552e1cdb3c8da714` |
| [`user_configuration.json`](../user_configuration.json) | `f24461166cc0580c388b6390fdf9ccf228f7f1ab` | `f0ba095bc995aedc04286a9bad64c48ca495bd0b7dbc90a48f66ddfc2c735f01` |
| `nox-archinstall-payload-v1.2.0.tar.gz` | `f24461166cc0580c388b6390fdf9ccf228f7f1ab` | `c74ed62a4182346ae8769e6e4ebbf74d16dd8929a0fd57fd937b7dc4b4e2f9b2` |
| `nox-archinstall-payload-v1.2.0.tar.gz.sha256` | `—` | `58b3ff3199cd5c79f521090e568f23acc822d55677645faed6881a25b57a19e0` |

## 5. Classificação de Qualidade e Pendências Físicas

- **`PASS_REAL`:** instalação limpa ISO → `vda` (`13/13` etapas, `FINAL_RC=0`, `status.json = SUCCESS`, `/etc/fstab` completo), Limine, Pollen Login (2 passos), Pollen Desktop + `mpvpaper`, launcher vazio + apps reais (`jdk21-openjdk`, `qt6-tools`, `obsidian`, `zaproxy`, `flatpak`), execução real de app oculto (`Obsidian`), `pacman -Syu`, `paru -S ed`, multi-kernel `linux-lts`, `snapper undochange`, reboot real (`BOOT_ID_1 → BOOT_ID_2`, `10.860s`), `0` falhas `systemd` e `0` coredumps.
- **`PASS_COMPLEMENTARY`:** fixtures sanitizadas de atalhos Steam (`Hollow Knight`, `Hades`, `TEKKEN 7`, `Project Zomboid`, `Honkai Impact 3rd`) e Waydroid (`Mihon`, `Firefox`, `Google Play Store`).
- **`HARDWARE_PHYSICAL_REQUIRED`:** captura nativa `pollen-msg screenshot-all` (na VM `llvmpipe`, o helper `fx_renderer` do Pollen exige `WLR_RENDERER_ALLOW_SOFTWARE`; validado sem alterar `/etc/environment`), GPU `RX 9060 XT`, taxas reais `165 Hz`/`100 Hz`, HDR/VRR, `AX210`, `Fuxi H3`, `8BitDo U2W`, `AULA F75`, desempenho real de jogos e Secure Boot/TPM na BIOS MSI PRO B650M-P (`FQ0001`). Consulte [`POST_INSTALL_CHECKS.md`](POST_INSTALL_CHECKS.md).
- **Observação cosmética documentada:** durante o log rolável do `archinstall --silent` (`05-tui-progress.png`), o `pacman` pode gerar colisão visual de `\r` na linha de progresso de download; não afeta a instalação nem os logs estruturados.
