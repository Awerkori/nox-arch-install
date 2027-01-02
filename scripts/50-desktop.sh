#!/usr/bin/env bash
# Stage 50: Pollen Desktop (Umbriel + Luciole + Portal + Greeter + Login + Settings), Kitty, Mesa/RADV, Firefox Pure, ProtonPlus.
set -Eeuo pipefail
source "${NOX_ROOT}/scripts/lib/common.sh"
source "${NOX_ROOT}/scripts/lib/aur.sh"

NOX_POLLEN_DEFAULT_COMMIT="bdf3d3a38ce0e934a2dd4437a054a87a18befe7a"
NOX_POLLEN_HOMOLOGATED_VERSION="1.3.1.r1142.gbdf3d3a38-1"

nox_assert_target_context
if $NOX_DRY_RUN; then
  nox_info "[DRY-RUN] 50-desktop: instalaria Pollen Desktop (pollen-git), Kitty, Mesa, fontes, Firefox Pure e ProtonPlus."
  exit 0
fi

nox_wait_pacman_lock

# Remove legacy standalone stack if somehow pre-installed so pollen-git installs cleanly with zero conflicts
for legacy_pkg in noctalia noctalia-greeter greetd polkit-gnome umbriel luciole-git xdg-desktop-portal-umbriel nwg-look; do
  if pacman -Qq "$legacy_pkg" >/dev/null 2>&1; then
    nox_warn "Removendo pacote legado conflitante/substituido pelo Pollen: ${legacy_pkg}"
    pacman -Rdd --noconfirm "$legacy_pkg" || true
  fi
done

PKGS=(
  # Graphics & Mesa/RADV/Vulkan/VA-API (64 + 32-bit) & XWayland (+ Vulkan/GL diagnostics)
  mesa
  lib32-mesa
  vulkan-radeon
  lib32-vulkan-radeon
  vulkan-icd-loader
  lib32-vulkan-icd-loader
  vulkan-mesa-layers
  lib32-vulkan-mesa-layers
  vulkan-tools
  mesa-utils
  libva
  lib32-libva
  xorg-xwayland
  # Portals, polkit, accounts & Pollen optional runtime helpers
  xdg-desktop-portal
  xdg-desktop-portal-gtk
  xdg-terminal-exec
  polkit
  accountsservice
  gvfs
  libheif
  ffmpeg
  ffmpegthumbnailer
  poppler
  bat
  bubblewrap
  7zip
  glib-networking
  # Terminal, shell, video wallpaper & utilities
  mpvpaper
  socat
  kitty
  bash
  bash-completion
  xdg-utils
  xdg-user-dirs
  # Dark mode & theming base
  adw-gtk-theme
  gnome-themes-extra
  # Fonts (Latin, CJK, Emoji + monospace for Kitty)
  noto-fonts
  noto-fonts-cjk
  noto-fonts-emoji
  ttf-jetbrains-mono-nerd
  # Clipboard, Wayland, browser & standard CLI tools
  wl-clipboard
  jq
  firefox-pure
  btop
  rocm-smi-lib
  fastfetch
  protonplus
  proton-cachyos-slr
)

nox_step "Instalando pilha grafica e dependencias base" "mesa, vulkan, firefox-pure, kitty, protonplus"
nox_info "Instalando stack grafico e base do Pollen (Mesa/RADV + Kitty + Firefox Pure + Btop + Fastfetch + ProtonPlus + Proton-CachyOS SLR)..."
pacman -S --needed --noconfirm "${PKGS[@]}"

# Build & install integrated Pollen Desktop (umbriel + luciole + portal + desktop + greeter + login + settings + session)
# and Discord Game Presence from AUR as unprivileged user (noxbuild).
# Clean installs pin the homologated commit by default for reproducibility (NOX_POLLEN_COMMIT=HEAD opts out).
POLLEN_TARGET_COMMIT="${NOX_POLLEN_COMMIT:-$NOX_POLLEN_DEFAULT_COMMIT}"
if [[ "$POLLEN_TARGET_COMMIT" == "HEAD" ]]; then
  POLLEN_TARGET_COMMIT=""
fi
nox_step "Compilando e instalando Pollen Desktop (pollen-git)" "commit=${POLLEN_TARGET_COMMIT:-HEAD}"
nox_aur_install_pkg "pollen-git" "$POLLEN_TARGET_COMMIT"
nox_aur_install_pkg "discord-game-presence"
nox_aur_cleanup_user

# Record installed & homologated Pollen revision for reproducible rollback via nox-pollen-ctl
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-pollen-ctl" /usr/local/bin/nox-pollen-ctl
POLLEN_INSTALLED_VER="$(pacman -Q pollen-git 2>/dev/null | awk '{print $2}' || true)"
POLLEN_COMMIT_SHORT="$(printf '%s' "$POLLEN_INSTALLED_VER" | sed -n 's/.*\.g\([0-9a-fA-F]\{7,40\}\).*/\1/p')"
POLLEN_RECORD_COMMIT="${POLLEN_TARGET_COMMIT:-${POLLEN_COMMIT_SHORT:-$NOX_POLLEN_DEFAULT_COMMIT}}"
install -d -m 0755 "${NOX_CFG_DIR}"
cat >"${NOX_CFG_DIR}/pollen-homologated.env" <<EOF
POLLEN_HOMOLOGATED_VERSION="${NOX_POLLEN_HOMOLOGATED_VERSION}"
POLLEN_HOMOLOGATED_COMMIT="${POLLEN_RECORD_COMMIT}"
POLLEN_INSTALLED_VERSION="${POLLEN_INSTALLED_VER}"
POLLEN_INSTALLED_COMMIT="${POLLEN_COMMIT_SHORT:-$NOX_POLLEN_DEFAULT_COMMIT}"
EOF
chmod 0644 "${NOX_CFG_DIR}/pollen-homologated.env"

# Guard against CachyOS vs Arch rebuild skew without performing partial/selective package promotions.
NOX_AUDITED_DESKTOP_BINS=(
  /usr/bin/mpvpaper
  /usr/bin/mpv
  /usr/bin/ffmpeg
  /usr/bin/ffmpegthumbnailer
  /usr/bin/pollen-desktop
  /usr/bin/pollen-msg
  /usr/bin/pollen-theme
  /usr/bin/pollen-greeter
  /usr/bin/pollen-login
  /usr/bin/pollen-settings
  /usr/bin/pollen-polkit
  /usr/bin/pollen-session
  /usr/bin/umbriel
  /usr/bin/luciole
  /usr/bin/kitty
  /usr/bin/firefox
  /usr/lib/glycin-loaders/2+/glycin-jxl
  /usr/lib/glycin-loaders/2+/glycin-svg
  /usr/lib/glycin-loaders/2+/glycin-image-rs
)

nox_core_bins_missing_libs() {
  local b
  for b in "${NOX_AUDITED_DESKTOP_BINS[@]}"; do
    [[ -x "$b" ]] || continue
    if grep -q "not found" < <(ldd "$b" 2>/dev/null); then
      return 0
    fi
  done
  return 1
}

nox_log_missing_lib_diagnostics() {
  local b missing_lines owner_pkg
  for b in "${NOX_AUDITED_DESKTOP_BINS[@]}"; do
    [[ -x "$b" ]] || continue
    missing_lines="$(ldd "$b" 2>/dev/null | grep "not found" || true)"
    [[ -n "$missing_lines" ]] || continue
    owner_pkg="$(pacman -Qoq "$b" 2>/dev/null || echo "desconhecido")"
    nox_error "Binario com SONAME ausente: $b (pacote: $owner_pkg)"
    while IFS= read -r line; do
      [[ -n "$line" ]] && nox_error "  ldd: $line"
    done <<<"$missing_lines"
    if [[ "$owner_pkg" != "desconhecido" ]]; then
      pacman -Qi "$owner_pkg" 2>/dev/null | grep -E '^(Name|Version|Repository|Installed From|Depends On)' | while IFS= read -r qi; do
        nox_error "  pacman -Qi: $qi"
      done || true
      pacman -Si "$owner_pkg" 2>/dev/null | grep -E '^(Repository|Name|Version|Depends On)' | while IFS= read -r si; do
        nox_error "  pacman -Si: $si"
      done || true
    fi
  done
}

nox_step "Verificando integridade ABI/SONAME dos binarios" "ldd, pollen, umbriel, mpvpaper"
if nox_core_bins_missing_libs; then
  nox_warn "Detectada dessincronizacao de SONAME/ABI apos instalacao do desktop; registrando diagnostico e executando apenas atualizacao completa coerente (pacman -Syyu)..."
  nox_log_missing_lib_diagnostics
  pacman -Syyu --noconfirm
  nox_step "Verificando integridade ABI/SONAME dos binarios" "ldd, pollen, umbriel, mpvpaper"
  if nox_core_bins_missing_libs; then
    nox_log_missing_lib_diagnostics
    nox_die "Incompatibilidade de SONAME/ABI persiste apos pacman -Syyu completo. Abortando sem aplicar promocao seletiva/parcial de pacotes."
  fi
fi

# Functional execution verification of critical Pollen and multimedia components
pollen-desktop --version >/dev/null 2>&1 || nox_die "Falha funcional ao executar pollen-desktop --version."
pollen-msg --help >/dev/null 2>&1 || nox_die "Falha funcional ao executar pollen-msg --help."
pollen-theme --help >/dev/null 2>&1 || nox_die "Falha funcional ao executar pollen-theme --help."
mpvpaper --help >/dev/null 2>&1 || nox_die "Falha funcional ao carregar mpvpaper."
mpv --version >/dev/null 2>&1 || nox_die "Falha funcional ao carregar mpv."
ffmpeg -version >/dev/null 2>&1 || nox_die "Falha funcional ao carregar ffmpeg."

# Verify discord-game-presence & enable user systemd service per human user (never --global or root/greeter)
pacman -Qq discord-game-presence >/dev/null 2>&1 || nox_die "discord-game-presence nao foi instalado!"
[[ -x /usr/bin/discord-game-presence ]] || nox_die "Binario /usr/bin/discord-game-presence ausente!"
nox_enable_user_systemd_unit /usr/lib/systemd/user/discord-game-presence.service

# Verify bash is login shell for all human accounts and valid in /etc/shells
grep -qxF '/bin/bash' /etc/shells || printf '/bin/bash\n' >>/etc/shells
grep -qxF '/usr/bin/bash' /etc/shells || printf '/usr/bin/bash\n' >>/etc/shells
while IFS=: read -r uname _uid _gid _home ushell; do
  [[ -n "$uname" ]] || continue
  if [[ "$ushell" != "/bin/bash" && "$ushell" != "/usr/bin/bash" ]]; then
    nox_info "Ajustando shell de login de '$uname' para /usr/bin/bash..."
    chsh -s /usr/bin/bash "$uname"
  fi
done < <(nox_list_human_users)

# Optional user-selected packages from the TUI menu (default: empty / zero extra apps)
mapfile -t OPTIONAL_PKGS < <(nox_read_install_choice_lines "optional_packages")

# Verify firefox-pure is installed as sole browser and no forbidden/legacy desktops crept in
# (exempt optional packages explicitly selected by the user so --resume stays idempotent).
pacman -Qq firefox-pure >/dev/null 2>&1 || nox_die "firefox-pure nao foi instalado!"
for forbidden in noctalia noctalia-greeter greetd polkit-gnome luciole-git hyprland sddm nemo plasma-desktop gnome-shell chromium steam discord yay paru-git hushmic-bin htop glances neofetch macchina topgrade topgrade-bin; do
  if grep -qxF "$forbidden" < <(printf '%s\n' "${OPTIONAL_PKGS[@]}"); then
    continue
  fi
  if pacman -Qq "$forbidden" >/dev/null 2>&1; then
    nox_die "Pacote proibido ou legado detectado no alvo: $forbidden"
  fi
done

APPROVED_OPTIONAL_PKGS=()
for opt_pkg in "${OPTIONAL_PKGS[@]}"; do
  [[ -n "$opt_pkg" ]] || continue
  case "$opt_pkg" in
    chromium | discord | steam | obs-studio | mangohud | gamescope | openrgb | waydroid | flatpak | scrcpy | code | jdk21-openjdk | kotlin | gradle | nodejs | npm | yarn | android-tools | vlc | gimp | libreoffice-fresh)
      APPROVED_OPTIONAL_PKGS+=("$opt_pkg")
      ;;
    *)
      nox_die "Pacote opcional fora do catalogo confiavel Nox: ${opt_pkg}"
      ;;
  esac
done

if ((${#APPROVED_OPTIONAL_PKGS[@]} > 0)); then
  nox_step "Instalando pacotes opcionais selecionados pelo usuario" "${APPROVED_OPTIONAL_PKGS[*]}"
  pacman -S --needed --noconfirm "${APPROVED_OPTIONAL_PKGS[@]}"
else
  nox_info "Nenhum pacote opcional extra selecionado (perfil Nox Padrao limpo)."
fi

nox_info "Stack Pollen Desktop base instalado e auditado com sucesso (${POLLEN_INSTALLED_VER})."
