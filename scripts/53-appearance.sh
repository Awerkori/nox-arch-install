#!/usr/bin/env bash
# Stage 53: Pollen Desktop Obsidian Purple identity, templates (GTK/Qt/Luciole/Calc/Umbriel/Kitty/btop),
# XDG defaults (Luciole + Firefox Pure), minimalist launcher filter + Luau search provider, fonts cache & session units.
set -Eeuo pipefail
source "${NOX_ROOT}/scripts/lib/common.sh"

nox_assert_target_context
if $NOX_DRY_RUN; then
  nox_info "[DRY-RUN] 53-appearance: configuraria Pollen Obsidian Purple, templates, mimeapps, launcher, btop/fastfetch e font cache."
  exit 0
fi

nox_step "Aplicando identidade Obsidian Purple, barra e launcher (Pollen)" "pollen, gtk, qt, fontes"
# 1. Verify Luciole and Firefox Pure desktop entries exist
LUCIOLE_DESKTOP=""
for f in /usr/share/applications/dev.noctalia.luciole.desktop /usr/share/applications/luciole.desktop; do
  if [[ -f "$f" ]]; then
    LUCIOLE_DESKTOP="$(basename "$f")"
    break
  fi
done
[[ -n "$LUCIOLE_DESKTOP" ]] || nox_die "Desktop entry do Luciole nao encontrado em /usr/share/applications/!"

FIREFOX_DESKTOP="firefox.desktop"
[[ -f "/usr/share/applications/${FIREFOX_DESKTOP}" ]] || nox_die "Desktop entry do Firefox Pure (/usr/share/applications/${FIREFOX_DESKTOP}) nao encontrado!"

# 2. Install Project Nox Obsidian Purple identity assets, fonts, icons, wallpapers, bundled Pollen plugins,
#    Firefox Pure dark defaults, GTK3/4, btop, fastfetch & Pollen configs
install -d -m 0755 \
  /usr/share/nox-archinstall/wallpapers \
  /usr/share/nox-archinstall/icons \
  /usr/share/nox-archinstall/pollen-plugins \
  /usr/share/nox-archinstall/firefox \
  /usr/share/fonts/nox \
  /etc/skel/.config/gtk-3.0 \
  /etc/skel/.config/gtk-4.0 \
  /etc/skel/.config/kitty/themes \
  /etc/skel/.config/btop/themes \
  /etc/skel/.config/fastfetch \
  /etc/skel/.config/umbriel \
  /etc/skel/.config/luciole \
  /etc/skel/.config/pollen-calc \
  /etc/skel/.config/pollen/palettes \
  /etc/skel/.config/pollen/templates \
  /etc/skel/.local/share/color-schemes

# Wallpapers (static masters + animated runtime WebM loops)
for wp in \
  obsidian-purple.png \
  nox-g5.png \
  nox-g5-runtime.webm \
  nox-aoc.png \
  nox-aoc-runtime.webm \
  nox-lockscreen.png \
  nox-greeter.png \
  nox-limine.png; do
  if [[ -f "${NOX_ROOT}/configs/wallpapers/${wp}" ]]; then
    nox_atomic_install 0644 "${NOX_ROOT}/configs/wallpapers/${wp}" "/usr/share/nox-archinstall/wallpapers/${wp}"
  fi
done

# Emblems & animated lockscreen GIF sticker
for ic in \
  nox-emblem.png \
  nox-lockscreen-emblem.gif \
  emblema-mestre-1254.png; do
  if [[ -f "${NOX_ROOT}/configs/icons/${ic}" ]]; then
    nox_atomic_install 0644 "${NOX_ROOT}/configs/icons/${ic}" "/usr/share/nox-archinstall/icons/${ic}"
  fi
done

# OFL Fonts (Outfit + Plus Jakarta Sans)
if [[ -d "${NOX_ROOT}/configs/fonts" ]]; then
  for ff in "${NOX_ROOT}/configs/fonts"/*; do
    [[ -f "$ff" ]] || continue
    nox_atomic_install 0644 "$ff" "/usr/share/fonts/nox/$(basename "$ff")"
  done
fi

# Bundled Pollen plugins (catalog.toml + mpvpaper + launcher-hidden)
rm -rf /usr/share/nox-archinstall/pollen-plugins/*
if [[ -d "${NOX_ROOT}/configs/pollen/plugins" ]]; then
  cp -a "${NOX_ROOT}/configs/pollen/plugins/." /usr/share/nox-archinstall/pollen-plugins/
  chmod -R a+rX /usr/share/nox-archinstall/pollen-plugins
fi

# Firefox Pure dark defaults + userChrome/userContent Obsidian Purple CSS
if [[ -d /usr/lib/firefox/browser/defaults/preferences ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/firefox/nox-theme.js" /usr/lib/firefox/browser/defaults/preferences/nox-theme.js
fi
nox_atomic_install 0644 "${NOX_ROOT}/configs/firefox/userChrome.css" /usr/share/nox-archinstall/firefox/userChrome.css
nox_atomic_install 0644 "${NOX_ROOT}/configs/firefox/userContent.css" /usr/share/nox-archinstall/firefox/userContent.css

nox_atomic_install 0644 "${NOX_ROOT}/configs/gtk/settings.ini" /etc/skel/.config/gtk-3.0/settings.ini
nox_atomic_install 0644 "${NOX_ROOT}/configs/gtk/settings.ini" /etc/skel/.config/gtk-4.0/settings.ini
nox_atomic_install 0644 "${NOX_ROOT}/configs/gtk/gtk.css" /etc/skel/.config/gtk-3.0/gtk.css
nox_atomic_install 0644 "${NOX_ROOT}/configs/gtk/gtk.css" /etc/skel/.config/gtk-4.0/gtk.css
nox_atomic_install 0644 "${NOX_ROOT}/configs/btop/btop.conf" /etc/skel/.config/btop/btop.conf
nox_atomic_install 0644 "${NOX_ROOT}/configs/fastfetch/config.jsonc" /etc/skel/.config/fastfetch/config.jsonc
if [[ -f "${NOX_ROOT}/configs/fastfetch/nox-logo.txt" ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/fastfetch/nox-logo.txt" /etc/skel/.config/fastfetch/nox-logo.txt
fi
if [[ -f "${NOX_ROOT}/configs/bin/nox-fastfetch" ]]; then
  nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-fastfetch" /usr/local/bin/fastfetch
fi

nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/nox-launcher.toml" /etc/skel/.config/pollen/nox-launcher.toml
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/nox-power.toml" /etc/skel/.config/pollen/nox-power.toml
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/nox-theme.toml" /etc/skel/.config/pollen/nox-theme.toml
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/nox-appearance.toml" /etc/skel/.config/pollen/nox-appearance.toml
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/nox-notifications.toml" /etc/skel/.config/pollen/nox-notifications.toml
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/palettes/ObsidianPurple.json" /etc/skel/.config/pollen/palettes/ObsidianPurple.json
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/templates/kitty.in" /etc/skel/.config/pollen/templates/kitty.in
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen/templates/btop.in" /etc/skel/.config/pollen/templates/btop.in
if [[ -f "${NOX_ROOT}/configs/luciole/settings.toml" ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/luciole/settings.toml" /etc/skel/.config/luciole/settings.toml
fi

nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-system-tools-list" "${NOX_LIBEXEC_DIR}/nox-system-tools-list"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-system-tools-launch" "${NOX_LIBEXEC_DIR}/nox-system-tools-launch"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-launcher-filter" "${NOX_LIBEXEC_DIR}/nox-launcher-filter"
ln -sf "${NOX_LIBEXEC_DIR}/nox-launcher-filter" /usr/local/bin/nox-launcher-filter

# Pre-render Pollen built-in and user Obsidian Purple templates into /etc/skel
if command -v pollen-theme >/dev/null 2>&1; then
  POLLEN_TMPL_DIR=""
  for cand in /usr/share/pollen-desktop/assets/templates /usr/share/pollen-desktop/templates /usr/share/pollen/templates; do
    if [[ -d "$cand" ]]; then
      POLLEN_TMPL_DIR="$cand"
      break
    fi
  done
  render_args=(
    --custom ObsidianPurple
    --dark
    -r /etc/skel/.config/pollen/templates/kitty.in:/etc/skel/.config/kitty/themes/pollen.conf
    -r /etc/skel/.config/pollen/templates/btop.in:/etc/skel/.config/btop/themes/pollen.theme
  )
  if [[ -n "$POLLEN_TMPL_DIR" ]]; then
    [[ -f "${POLLEN_TMPL_DIR}/gtk/gtk3.css" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/gtk/gtk3.css:/etc/skel/.config/gtk-3.0/pollen-theme.css")
    [[ -f "${POLLEN_TMPL_DIR}/gtk/gtk4.css" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/gtk/gtk4.css:/etc/skel/.config/gtk-4.0/pollen-theme.css")
    [[ -f "${POLLEN_TMPL_DIR}/qt/kcolorscheme.colors" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/qt/kcolorscheme.colors:/etc/skel/.local/share/color-schemes/pollen-theme.colors")
    [[ -f "${POLLEN_TMPL_DIR}/colors.toml" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/colors.toml:/etc/skel/.config/luciole/colors.toml")
    [[ -f "${POLLEN_TMPL_DIR}/colors.toml" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/colors.toml:/etc/skel/.config/pollen-calc/colors.toml")
    [[ -f "${POLLEN_TMPL_DIR}/umbriel/umbriel.toml" ]] && render_args+=(-r "${POLLEN_TMPL_DIR}/umbriel/umbriel.toml:/etc/skel/.config/umbriel/pollen-theme.toml")
  fi
  XDG_CONFIG_HOME=/etc/skel/.config pollen-theme "${render_args[@]}"
fi

# 3b. XDG mimeapps.list: Luciole (directories) + Firefox Pure (HTTP/HTTPS/HTML)
mkdir -p /etc/skel/.config
cat >/etc/skel/.config/mimeapps.list <<EOF
[Default Applications]
inode/directory=${LUCIOLE_DESKTOP}
x-scheme-handler/http=${FIREFOX_DESKTOP}
x-scheme-handler/https=${FIREFOX_DESKTOP}
x-scheme-handler/about=${FIREFOX_DESKTOP}
x-scheme-handler/unknown=${FIREFOX_DESKTOP}
text/html=${FIREFOX_DESKTOP}
application/xhtml+xml=${FIREFOX_DESKTOP}

[Added Associations]
inode/directory=${LUCIOLE_DESKTOP};
x-scheme-handler/http=${FIREFOX_DESKTOP};
x-scheme-handler/https=${FIREFOX_DESKTOP};
text/html=${FIREFOX_DESKTOP};
application/xhtml+xml=${FIREFOX_DESKTOP};
EOF

# 3c. Ensure Firefox Pure displays visually as "Firefox" if upstream desktop Name differs
install -d -m 0755 /etc/skel/.local /etc/skel/.local/share /etc/skel/.local/share/applications
ff_name="$(grep -m1 '^Name=' "/usr/share/applications/${FIREFOX_DESKTOP}" | cut -d= -f2- || true)"
if [[ -n "$ff_name" && "$ff_name" != "Firefox" ]]; then
  cp -f "/usr/share/applications/${FIREFOX_DESKTOP}" "/etc/skel/.local/share/applications/${FIREFOX_DESKTOP}"
  sed -i 's/^Name=.*/Name=Firefox/' "/etc/skel/.local/share/applications/${FIREFOX_DESKTOP}"
  chmod 0644 "/etc/skel/.local/share/applications/${FIREFOX_DESKTOP}"
else
  rm -f "/etc/skel/.local/share/applications/${FIREFOX_DESKTOP}"
fi

# 4. Install user session unit & event-driven launcher filter watcher globally for umbriel-session.target / default.target
nox_atomic_install 0644 "${NOX_ROOT}/configs/systemd/nox-session-setup.service" \
  /etc/systemd/user/nox-session-setup.service
nox_atomic_install 0644 "${NOX_ROOT}/configs/systemd/nox-launcher-filter.service" \
  /etc/systemd/user/nox-launcher-filter.service
nox_atomic_install 0644 "${NOX_ROOT}/configs/systemd/nox-launcher-filter.path" \
  /etc/systemd/user/nox-launcher-filter.path
mkdir -p /etc/systemd/user/umbriel-session.target.wants /etc/systemd/user/default.target.wants
ln -sf /etc/systemd/user/nox-session-setup.service \
  /etc/systemd/user/umbriel-session.target.wants/nox-session-setup.service
rm -f /etc/systemd/user/umbriel-session.target.wants/nox-launcher-filter.path
ln -sf /etc/systemd/user/nox-launcher-filter.path \
  /etc/systemd/user/default.target.wants/nox-launcher-filter.path

# 5. Apply to all existing human users
while IFS=: read -r uname uid gid uhome _shell; do
  [[ -n "$uname" && -d "$uhome" ]] || continue
  install -d -m 0755 -o "$uid" -g "$gid" "${uhome}/.config" "${uhome}/.local/share/color-schemes"
  for rel in \
    gtk-3.0/settings.ini \
    gtk-3.0/gtk.css \
    gtk-3.0/pollen-theme.css \
    gtk-4.0/settings.ini \
    gtk-4.0/gtk.css \
    gtk-4.0/pollen-theme.css \
    kitty/themes/pollen.conf \
    btop/btop.conf \
    btop/themes/pollen.theme \
    fastfetch/config.jsonc \
    fastfetch/nox-logo.txt \
    umbriel/pollen-theme.toml \
    luciole/colors.toml \
    luciole/settings.toml \
    pollen-calc/colors.toml \
    pollen/nox-launcher.toml \
    pollen/nox-power.toml \
    pollen/nox-theme.toml \
    pollen/nox-appearance.toml \
    pollen/nox-notifications.toml \
    pollen/palettes/ObsidianPurple.json \
    pollen/templates/kitty.in \
    pollen/templates/btop.in \
    mimeapps.list; do
    [[ -f "/etc/skel/.config/${rel}" ]] || continue
    install -d -m 0755 -o "$uid" -g "$gid" "${uhome}/.config/$(dirname "$rel")"
    nox_atomic_install 0644 "/etc/skel/.config/${rel}" "${uhome}/.config/${rel}"
    chown "${uid}:${gid}" "${uhome}/.config/${rel}"
  done
  if [[ -f /etc/skel/.local/share/color-schemes/pollen-theme.colors ]]; then
    nox_atomic_install 0644 /etc/skel/.local/share/color-schemes/pollen-theme.colors \
      "${uhome}/.local/share/color-schemes/pollen-theme.colors"
    chown "${uid}:${gid}" "${uhome}/.local/share/color-schemes/pollen-theme.colors"
  fi
done < <(nox_list_human_users)

# 5b. Sync minimalist Pollen launcher XDG user overlays & search cache (called again in 60-snapshots after limine-snapper-sync install)
nox_sync_hidden_tech_desktops

# 6. Rebuild font cache
fc-cache -f >/dev/null 2>&1 || fc-cache -f
nox_info "Tema Obsidian Purple, Pollen Desktop, templates, Luciole + Firefox Pure XDG, launcher inteligente, btop/fastfetch e font cache configurados."
