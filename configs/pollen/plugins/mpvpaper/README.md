# Video Wallpaper (`nox/mpvpaper`)

Animated and video wallpapers for **Pollen Desktop**, powered by `mpvpaper`.

Ported from `noctalia/mpvpaper` to Pollen `plugin_api = 1` with dual-monitor phase synchronization for Project Nox.

## IPC Commands

```sh
pollen-msg plugin-dispatch nox/mpvpaper:service all pause [connector]
pollen-msg plugin-dispatch nox/mpvpaper:service all resume [connector]
pollen-msg plugin-dispatch nox/mpvpaper:service all toggle [connector]
pollen-msg plugin-dispatch nox/mpvpaper:service all clear <connector>
pollen-msg plugin-dispatch nox/mpvpaper:service all clear-all
pollen-msg plugin-dispatch nox/mpvpaper:service all reapply
pollen-msg plugin-dispatch nox/mpvpaper:service all slideshow <minutes>
```
