#!/usr/bin/env bash
# Stage 51: Keyboard (us/intl + vconsole), Umbriel config, displays, Kitty, and Pollen Greeter/Login.
set -Eeuo pipefail
source "${NOX_ROOT}/scripts/lib/common.sh"
source "${NOX_ROOT}/scripts/lib/hw-detect.sh"

nox_assert_target_context
if $NOX_DRY_RUN; then
  nox_info "[DRY-RUN] 51-input-displays: configuraria us/intl, Umbriel TOML, Kitty e Pollen Login/Greeter."
  exit 0
fi

HW_PERIPHERALS="$(nox_read_install_choice "hardware_peripherals" "auto")"

nox_step "Configurando idioma, teclado, monitores e Pollen Greeter" "locale, xkb, umbriel, pollen-login"
# 1. Install helper tools & peripheral udev rules
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-display-profile" "${NOX_LIBEXEC_DIR}/nox-display-profile"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-first-boot" "${NOX_LIBEXEC_DIR}/nox-first-boot"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-session-init" "${NOX_LIBEXEC_DIR}/nox-session-init"
ln -sf "${NOX_LIBEXEC_DIR}/nox-display-profile" /usr/local/bin/nox-display-profile
if [[ "$HW_PERIPHERALS" == "auto" ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/udev/71-8bitdo-u2w.rules" /etc/udev/rules.d/71-8bitdo-u2w.rules
  nox_atomic_install 0644 "${NOX_ROOT}/configs/udev/70-nox-input-power.rules" /etc/udev/rules.d/70-nox-input-power.rules
else
  nox_info "Perfil hardware_peripherals='${HW_PERIPHERALS}': omitindo regras udev especificas 8BitDo/HID."
fi

# 2. System locale, Timezone, Keyboard + Cedilla (.XCompose) — honors install-choices.json or Nox defaults
NOX_LOCALE="$(nox_read_install_choice "locale" "en_CA.UTF-8")"
NOX_TIMEZONE="$(nox_read_install_choice "timezone" "America/Sao_Paulo")"
NOX_VCONSOLE_KEYMAP="$(nox_read_install_choice "vconsole_keymap" "us-acentos")"
NOX_XKB_LAYOUT="$(nox_read_install_choice "xkb_layout" "us")"
NOX_XKB_VARIANT="$(nox_read_install_choice "xkb_variant" "intl")"
NOX_XKB_OPTIONS="$(nox_read_install_choice "xkb_options" "")"

if [[ "$NOX_LOCALE" == en_CA* ]]; then
  NOX_LANGUAGE="en_CA:en_US:en"
elif [[ "$NOX_LOCALE" == pt_BR* ]]; then
  NOX_LANGUAGE="pt_BR:pt:en_US:en"
else
  NOX_LANGUAGE="${NOX_LOCALE%%.*}:en_US:en"
fi

if [[ -f /etc/locale.gen ]]; then
  for loc in "${NOX_LOCALE} UTF-8" "en_US.UTF-8 UTF-8"; do
    loc_esc="${loc//./\\.}"
    sed -i "s/^#[[:space:]]*\(${loc_esc}\)/\1/" /etc/locale.gen
    if ! grep -Eq "^[[:space:]]*${loc_esc}" /etc/locale.gen; then
      printf '%s\n' "$loc" >>/etc/locale.gen
    fi
  done
fi
locale-gen >/dev/null 2>&1 || locale-gen
cat >/etc/locale.conf <<EOF
LANG=${NOX_LOCALE}
LC_MESSAGES=${NOX_LOCALE}
LANGUAGE=${NOX_LANGUAGE}
EOF
chmod 0644 /etc/locale.conf

if [[ -f "/usr/share/zoneinfo/${NOX_TIMEZONE}" ]]; then
  ln -sf "/usr/share/zoneinfo/${NOX_TIMEZONE}" /etc/localtime
elif [[ -f /usr/share/zoneinfo/America/Sao_Paulo ]]; then
  ln -sf /usr/share/zoneinfo/America/Sao_Paulo /etc/localtime
fi

# System-wide session environment (language + RADV + large shader cache).
# Do NOT set QT_QPA_PLATFORMTHEME here so Pollen Desktop can manage Qt theming natively.
touch /etc/environment
python3 - /etc/environment "$NOX_LOCALE" "$NOX_LANGUAGE" <<'PY'
import os, re, sys
p, lang_val, language_val = sys.argv[1], sys.argv[2], sys.argv[3]
desired = {
    "LANG": lang_val,
    "LC_MESSAGES": lang_val,
    "LANGUAGE": language_val,
    "AMD_VULKAN_ICD": "RADV",
    "MESA_SHADER_CACHE_MAX_SIZE": "12G",
}
drop = {"QT_QPA_PLATFORMTHEME", "QT_STYLE_OVERRIDE"}
lines = open(p, "r", encoding="utf-8").read().splitlines()
out, seen = [], set()
for line in lines:
    m = re.match(r'^\s*([A-Z0-9_]+)\s*=', line)
    if m and m.group(1) in drop:
        continue
    if m and m.group(1) in desired:
        k = m.group(1)
        if k not in seen:
            out.append(f"{k}={desired[k]}")
            seen.add(k)
    else:
        out.append(line)
for k, v in desired.items():
    if k not in seen:
        out.append(f"{k}={v}")
tmp = p + ".nox.tmp"
with open(tmp, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
os.replace(tmp, p)
PY

# Console keymap & localectl X11 keymap
cat >/etc/vconsole.conf <<EOF
KEYMAP=${NOX_VCONSOLE_KEYMAP}
FONT=default8x16
EOF

# Cedilla support (' + c -> ç) for US International dead keys
cat >/etc/skel/.XCompose <<'EOF'
include "%L"
<dead_acute> <C> : "Ç" Ccedilla
<dead_acute> <c> : "ç" ccedilla
EOF
chmod 0644 /etc/skel/.XCompose

mkdir -p /etc/X11/xorg.conf.d
cat >/etc/X11/xorg.conf.d/00-keyboard.conf <<EOF
Section "InputClass"
        Identifier "system-keyboard"
        MatchIsKeyboard "on"
        Option "XkbLayout" "${NOX_XKB_LAYOUT}"
        Option "XkbVariant" "${NOX_XKB_VARIANT}"
EndSection
EOF

# 3. Kitty config + xdg-terminals.list
mkdir -p /etc/skel/.config/kitty
cat >/etc/skel/.config/kitty/kitty.conf <<'EOF'
font_family      JetBrainsMono Nerd Font
bold_font        auto
italic_font      auto
bold_italic_font auto
font_size        11.0
shell            /usr/bin/bash
confirm_os_window_close 0
background_opacity 0.94
include themes/pollen.conf
EOF

printf 'kitty.desktop\n' >/etc/skel/.config/xdg-terminals.list

# 4. Umbriel main configuration + safe outputs.toml baseline + optional local override template
nox_atomic_install 0644 "${NOX_ROOT}/configs/umbriel/config.toml" /etc/skel/.config/umbriel/config.toml
IS_VM="$(nox_hw_get is_vm false)"
HW_CURSOR_VAL="true"
[[ "$IS_VM" == "true" ]] && HW_CURSOR_VAL="false"
python3 - /etc/skel/.config/umbriel/config.toml "$NOX_LOCALE" "$NOX_LANGUAGE" "$NOX_XKB_LAYOUT" "$NOX_XKB_VARIANT" "$NOX_XKB_OPTIONS" "$HW_CURSOR_VAL" <<'PY'
import os, re, sys
p, loc, lang_chain, k_layout, k_variant, k_opts, hw_cursor = sys.argv[1:]
txt = open(p, "r", encoding="utf-8").read()
txt = re.sub(r'(?m)^LANG = ".*"$', f'LANG = "{loc}"', txt, count=1)
txt = re.sub(r'(?m)^LC_MESSAGES = ".*"$', f'LC_MESSAGES = "{loc}"', txt, count=1)
txt = re.sub(r'(?m)^LANGUAGE = ".*"$', f'LANGUAGE = "{lang_chain}"', txt, count=1)
txt = re.sub(r'(?m)^hardware_cursor = (true|false)$', f'hardware_cursor = {hw_cursor}', txt, count=1)
txt = re.sub(
    r'(?ms)(\[input\.keyboard\]\n)(.*?)(?=\n\[)',
    lambda m: m.group(1)
    + re.sub(r'(?m)^variant = ".*"$', f'variant = "{k_variant}"',
      re.sub(r'(?m)^options = ".*"$', f'options = "{k_opts}"',
        re.sub(r'(?m)^layout = ".*"$', f'layout = "{k_layout}"', m.group(2), count=1),
      count=1),
    count=1),
    txt,
    count=1,
)
tmp = p + ".nox.tmp"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(txt)
os.replace(tmp, p)
PY
cat >/etc/skel/.config/umbriel/outputs.local.toml <<'EOF'
# Optional manual monitor overrides (loaded after outputs.toml, preserved across updates/logins).
# Uncomment and adjust if you need a fine vertical offset on physical hardware:
# [output."HDMI-A-1"]
# position = [2560, -350]
EOF
chmod 0644 /etc/skel/.config/umbriel/outputs.local.toml
"${NOX_LIBEXEC_DIR}/nox-display-profile" \
  --profile "${NOX_CFG_DIR}/hardware.json" \
  --output /etc/skel/.config/umbriel/outputs.toml || true

# Validate Umbriel TOML config directly with umbriel binary
if command -v umbriel >/dev/null 2>&1; then
  umbriel config validate -c /etc/skel/.config/umbriel/config.toml ||
    nox_die "Falha na validacao sintatica do config.toml do Umbriel!"
fi

# Deploy configs to existing human users without overwriting unrelated files
while IFS=: read -r uname uid gid uhome _shell; do
  [[ -n "$uname" && -d "$uhome" ]] || continue
  install -d -m 0755 -o "$uid" -g "$gid" "${uhome}/.config/umbriel" "${uhome}/.config/kitty"
  nox_atomic_install 0644 /etc/skel/.config/umbriel/config.toml "${uhome}/.config/umbriel/config.toml"
  chown "${uid}:${gid}" "${uhome}/.config/umbriel/config.toml"
  if [[ -f /etc/skel/.config/umbriel/outputs.toml ]]; then
    nox_atomic_install 0644 /etc/skel/.config/umbriel/outputs.toml "${uhome}/.config/umbriel/outputs.toml"
    chown "${uid}:${gid}" "${uhome}/.config/umbriel/outputs.toml"
  fi
  if [[ ! -f "${uhome}/.config/umbriel/outputs.local.toml" ]]; then
    nox_atomic_install 0644 /etc/skel/.config/umbriel/outputs.local.toml "${uhome}/.config/umbriel/outputs.local.toml"
    chown "${uid}:${gid}" "${uhome}/.config/umbriel/outputs.local.toml"
  fi
  if [[ ! -f "${uhome}/.config/kitty/kitty.conf" ]]; then
    nox_atomic_install 0644 /etc/skel/.config/kitty/kitty.conf "${uhome}/.config/kitty/kitty.conf"
    chown "${uid}:${gid}" "${uhome}/.config/kitty/kitty.conf"
  elif ! grep -qx 'include themes/pollen.conf' "${uhome}/.config/kitty/kitty.conf"; then
    sed -i 's|^include themes/noctalia\.conf$|include themes/pollen.conf|' "${uhome}/.config/kitty/kitty.conf"
    grep -qx 'include themes/pollen.conf' "${uhome}/.config/kitty/kitty.conf" || printf '\ninclude themes/pollen.conf\n' >>"${uhome}/.config/kitty/kitty.conf"
    chown "${uid}:${gid}" "${uhome}/.config/kitty/kitty.conf"
  fi
  nox_atomic_install 0644 /etc/skel/.config/xdg-terminals.list "${uhome}/.config/xdg-terminals.list"
  chown "${uid}:${gid}" "${uhome}/.config/xdg-terminals.list"
  nox_atomic_install 0644 /etc/skel/.XCompose "${uhome}/.XCompose"
  chown "${uid}:${gid}" "${uhome}/.XCompose"
done < <(nox_list_human_users)

# 5. Configure Pollen Login & Pollen Greeter (replaces greetd/sddm/gdm/lightdm/lxdm)
for dm in greetd sddm gdm lightdm lxdm; do
  if systemctl is-enabled "${dm}.service" >/dev/null 2>&1; then
    systemctl disable "${dm}.service" || true
  fi
done

# Ensure pollen-greeter account & /var/lib/pollen-greeter (0700) exist via sysusers/tmpfiles
systemd-sysusers /usr/lib/sysusers.d/pollen-greeter.conf || systemd-sysusers || true
id -u pollen-greeter >/dev/null 2>&1 || nox_die "Usuario de sistema 'pollen-greeter' nao encontrado apos systemd-sysusers."

# Override upstream pollen-git pkgrel=3 tmpfiles mismatch (-Dgreeter_user=greeter vs sysusers pollen-greeter)
install -d -m 0755 -o root -g root /etc/tmpfiles.d
cat >/etc/tmpfiles.d/pollen-greeter.conf <<'EOF'
d /var/lib/pollen-greeter 0700 pollen-greeter pollen-greeter - -
EOF
chmod 0644 /etc/tmpfiles.d/pollen-greeter.conf
systemd-tmpfiles --create /etc/tmpfiles.d/pollen-greeter.conf || true
install -d -m 0700 -o pollen-greeter -g pollen-greeter /var/lib/pollen-greeter

# Validate PAM policies & Pollen Wayland session entry before enabling pollen-login
for pamf in /etc/pam.d/pollen-login /etc/pam.d/pollen-login-greeter; do
  [[ -s "$pamf" && ! -L "$pamf" ]] || nox_die "Politica PAM ausente ou invalida: $pamf"
done
[[ -f /usr/share/wayland-sessions/pollen.desktop && ! -L /usr/share/wayland-sessions/pollen.desktop ]] ||
  nox_die "Session file /usr/share/wayland-sessions/pollen.desktop ausente ou invalido!"

# Install /etc/pollen-greeter/config.toml strictly root:root 0644 in 0755 dir (no symlinks)
rm -rf /etc/pollen-greeter
install -d -m 0755 -o root -g root /etc/pollen-greeter
nox_atomic_install 0644 "${NOX_ROOT}/configs/pollen-greeter/config.toml" /etc/pollen-greeter/config.toml
chown root:root /etc/pollen-greeter/config.toml
chmod 0644 /etc/pollen-greeter/config.toml

nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-pollen-layout" "${NOX_LIBEXEC_DIR}/nox-pollen-layout"

# 6. Prevent systemd-logind automatic idle suspend/power-off (manual suspend/power still work)
install -d -m 0755 /etc/systemd/logind.conf.d
nox_atomic_install 0644 "${NOX_ROOT}/configs/systemd/99-nox-no-idle.conf" /etc/systemd/logind.conf.d/99-nox-no-idle.conf

systemctl enable pollen-login.service
nox_info "Teclado us/intl, Umbriel, Kitty e Pollen Login/Greeter configurados."
