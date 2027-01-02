# Matriz de Migração de Atalhos: Umbriel + Pollen Desktop (`v1.2.1`)

Na **`v1.2.1`**, todos os comandos IPC do shell utilizam **`pollen-msg`** e ações nativas do compositor **Umbriel** integrado ao `pollen-git` (fonte canônica: [`configs/umbriel/config.toml`](../configs/umbriel/config.toml)), agora com animações `[animation.springs]` responsivas e regra flutuante Picture-in-Picture (PiP).

> No Umbriel, definir `[keybinds]` substitui integralmente o conjunto built-in do compositor; por isso não existem atalhos inventados (`Mod+Return` ou `Mod+K` para terminal não são definidos).

## 1. Atalhos Ativos (Migrados de Hyprland/Ambxst → Noctalia → Pollen Desktop)

| Atalho Hyprland/Ambxst | Equivalente `v1.2.0` (Umbriel / Pollen Desktop) | Ação |
|---|---|---|
| `SUPER + Q` | `"Mod+Q" = { action = "spawn kitty", repeat = false }` | Abrir terminal **Kitty** |
| `SUPER + E` / `CTRL + E` | `"Mod+E"`, `"Ctrl+E" = { action = "spawn luciole", repeat = false }` | Abrir gerenciador de arquivos **Luciole** |
| `SUPER` (tap release) | `"Mod" = "spawn pollen-msg panel-toggle launcher"` | Abrir/fechar **Launcher** minimalista |
| `SUPER + R` | `"Mod+R" = { action = "spawn pollen-msg panel-toggle launcher", repeat = false }` | Abrir/fechar **Launcher** minimalista |
| `SUPER + C` | `"Mod+C" = { action = "window-close", repeat = false }` | Fechar janela focada |
| `SUPER + M` | `"Mod+M" = { action = "session-quit", repeat = false }` | Encerrar sessão |
| `SUPER + ESCAPE` | `"Mod+Escape" = { action = "spawn pollen-msg panel-toggle session", repeat = false }` | Menu de sessão / energia |
| `SUPER + L` | `"Mod+L" = { action = "session-lock", repeat = false }` | Bloquear tela (**Pollen Lock Screen**) |
| `SUPER + D` | `"Mod+D" = { action = "spawn pollen-msg panel-toggle control-center", repeat = false }` | Central de controle |
| `SUPER + V` | `"Mod+V" = { action = "spawn pollen-msg panel-toggle clipboard", repeat = false }` | Histórico da área de transferência |
| `SUPER + PERIOD` | `"Mod+Period" = { action = "spawn pollen-msg panel-toggle launcher /emo", repeat = false }` | Seletor de emoji no launcher |
| `SUPER + COMMA` | `"Mod+Comma" = { action = "spawn pollen-msg panel-toggle wallpaper", repeat = false }` | Seletor de wallpaper |
| `SUPER + TAB` | `"Mod+Tab" = { action = "overview-toggle", repeat = false }` | Visão geral de workspaces |
| `SUPER + SHIFT + C` | `"Mod+Shift+C" = { action = "spawn pollen-msg settings-toggle", repeat = false }` | **Pollen Settings** (`980x700` centralizado) |
| `SUPER + SHIFT + S` | `"Mod+Shift+S" = { action = "spawn pollen-msg screenshot-region", repeat = false }` | Captura de região |
| `SUPER + SHIFT + A` | `"Mod+Shift+A" = { action = "spawn pollen-msg screenshot-annotate", repeat = false }` | Captura com anotação |
| `SUPER + SHIFT + B` | `"Mod+Shift+B" = { action = "spawn pollen-msg bar-toggle", repeat = false }` | Alternar barra superior |
| `SUPER + ALT + B` | `"Mod+Alt+B" = { action = "spawn sh -c 'umbriel msg config-reload && pollen-msg config-reload'", repeat = false }` | Recarregar Umbriel + Pollen |
| `SUPER + SPACE` | `"Mod+Space" = { action = "window-toggle-floating", repeat = false }` | Alternar janela flutuante |
| `SUPER + F` | `"Mod+F" = { action = "window-toggle-fullscreen", repeat = false }` | Tela cheia |
| `SUPER + SHIFT + F` | `"Mod+Shift+F" = { action = "window-toggle-maximize-to-edges", repeat = false }` | Maximizar até as bordas |
| `SUPER + CTRL + F` | `"Mod+Ctrl+F" = { action = "window-toggle-maximize", repeat = false }` | Maximizar |
| `SUPER + J` | `"Mod+J" = { action = "layout-toggle-split", repeat = false }` | Alternar split Dwindle |
| `SUPER + CTRL + SPACE` | `"Mod+Ctrl+Space" = { action = "window-center", repeat = false }` | Centralizar janela flutuante |
| `SUPER + SHIFT + V` | `"Mod+Shift+V" = { action = "scratchpad-toggle", repeat = false }` | Alternar scratchpad |
| `SUPER + ALT + V` | `"Mod+Alt+V" = { action = "window-move-to-scratchpad", repeat = false }` | Mover janela para scratchpad |
| `SUPER + Arrows` / `CTRL+H/J/K/L/Z/X` | `window-focus-left/right/up/down` | Foco direcional Dwindle |
| `SUPER + SHIFT + Arrows/H/J/K/L` | `window-move-left/right/up/down` | Mover janela no Dwindle |
| `SUPER + ALT + Arrows/H/J/K/L` | `window-modify-primary/secondary-extent ±0.05` | Redimensionar janela |
| `SUPER + 1..9, 0` | `workspace-switch 1..10` | Trocar workspace `1..10` |
| `SUPER + SHIFT/ALT + 1..9, 0` | `window-move-to-workspace 1..10` | Mover janela para workspace `1..10` |
| `SUPER + Z / X` / `SHIFT+Z/X` | `workspace-previous` / `workspace-next` | Workspace anterior/próximo |
| `SUPER + WheelDown / WheelUp` | `workspace-previous` / `workspace-next` (`cooldown_ms = 120`) | Workspace anterior/próximo |
| `SUPER + LMB` / `SUPER + RMB` | Built-in Umbriel (`mod_key = "Super"`) | Mover / redimensionar com mouse |
| `XF86AudioRaise/LowerVolume` | `spawn pollen-msg volume-up/down 10` (`allow_when_locked = true`) | Volume ±10% |
| `XF86AudioMute` / `MicMute` | `spawn pollen-msg volume-mute-toggle` / `mic-mute-toggle` | Mutar saída / microfone |
| `XF86AudioPlay/Pause/Stop/Next/Prev` | `spawn pollen-msg media-toggle/stop/next/previous` | Controle de mídia MPRIS |
| `XF86MonBrightnessUp/Down` | `spawn pollen-msg brightness-up/down 5` | Brilho ±5% |

## 2. Notas de Migração (`v1.1.0` → `v1.2.0` → `v1.2.1`)

- `Mod+L` passou de `spawn noctalia msg session lock` para a ação nativa **`session-lock`** do Umbriel (integrada ao bloqueio de tela do Pollen Desktop).
- `Pollen Settings` (`dev.noctalia.Pollen.Settings`) possui regra flutuante `980x700` centralizada para evitar colisão com a barra superior ou recorte inferior em telas menores (`1280x800`).
- `Mod+R` / `Mod` abrem o launcher do Pollen carregando o plugin **`nox/launcher-hidden`** (retornando `{}` imediatamente para busca vazia e buscando naturalmente jogos Steam/Bottles, apps Android Waydroid, OpenJDK, Qt, Obsidian e ZAP sem prefixos).
- Na `v1.2.1`, `input.mouse.scroll_wheel_step` (chave removida no Umbriel `1.3.1`) foi eliminado; o ajuste de rolagem do compositor utiliza `scroll_factor` (padrão `1.0`).
- Capturas (`Mod+Shift+S` / `Mod+Shift+A`) continuam salvando e copiando normalmente, com toasts automáticos de confirmação silenciados seletivamente em [`configs/pollen/nox-notifications.toml`](../configs/pollen/nox-notifications.toml) enquanto erros críticos permanecem visíveis.
