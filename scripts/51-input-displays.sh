#!/usr/bin/env bash
# Stage 51: Keyboard (us/intl + vconsole), Umbriel config, displays, Kitty, and Noctalia Greeter.
set -Eeuo pipefail
source "${NOX_ROOT}/scripts/lib/common.sh"

nox_assert_target_context
if $NOX_DRY_RUN; then
  nox_info "[DRY-RUN] 51-input-displays: configuraria us/intl, Umbriel TOML, Kitty e Noctalia Greeter."
  exit 0
fi

HW_PERIPHERALS="$(nox_read_install_choice "hardware_peripherals" "auto")"

nox_step "Configurando idioma, teclado, monitores e Greeter" "locale, xkb, umbriel, greetd"
# 1. Install helper tools & peripheral udev rules
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-display-profile" "${NOX_LIBEXEC_DIR}/nox-display-profile"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-first-boot" "${NOX_LIBEXEC_DIR}/nox-first-boot"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-session-init" "${NOX_LIBEXEC_DIR}/nox-session-init"
ln -sf "${NOX_LIBEXEC_DIR}/nox-display-profile" /usr/local/bin/nox-display-profile
if [[ "$HW_PERIPHERALS" == "auto" ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/udev/71-8bitdo-u2w.rules" /etc/udev/rules.d/71-8bitdo-u2w.rules
else
  nox_info "Perfil hardware_peripherals='${HW_PERIPHERALS}': omitindo regra udev especifica 8BitDo."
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

# System-wide session environment (language + RADV + Qt theme + large shader cache)
touch /etc/environment
python3 - /etc/environment "$NOX_LOCALE" "$NOX_LANGUAGE" <<'PY'
import os, re, sys
p, lang_val, language_val = sys.argv[1], sys.argv[2], sys.argv[3]
desired = {
    "LANG": lang_val,
    "LC_MESSAGES": lang_val,
    "LANGUAGE": language_val,
    "QT_QPA_PLATFORMTHEME": "qt5ct:qt6ct",
    "AMD_VULKAN_ICD": "RADV",
    "MESA_SHADER_CACHE_MAX_SIZE": "12G",
}
lines = open(p, "r", encoding="utf-8").read().splitlines()
out, seen = [], set()
for line in lines:
    m = re.match(r'^\s*([A-Z0-9_]+)\s*=', line)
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
include themes/noctalia.conf
EOF

printf 'kitty.desktop\n' >/etc/skel/.config/xdg-terminals.list

# 4. Umbriel main configuration + safe outputs.toml baseline + optional local override template
nox_atomic_install 0644 "${NOX_ROOT}/configs/umbriel/config.toml" /etc/skel/.config/umbriel/config.toml
python3 - /etc/skel/.config/umbriel/config.toml "$NOX_LOCALE" "$NOX_LANGUAGE" "$NOX_XKB_LAYOUT" "$NOX_XKB_VARIANT" "$NOX_XKB_OPTIONS" <<'PY'
import os, re, sys
p, loc, lang_chain, k_layout, k_variant, k_opts = sys.argv[1:]
txt = open(p, "r", encoding="utf-8").read()
txt = re.sub(r'(?m)^LANG = ".*"$', f'LANG = "{loc}"', txt, count=1)
txt = re.sub(r'(?m)^LC_MESSAGES = ".*"$', f'LC_MESSAGES = "{loc}"', txt, count=1)
txt = re.sub(r'(?m)^LANGUAGE = ".*"$', f'LANGUAGE = "{lang_chain}"', txt, count=1)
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
  elif ! grep -qx 'include themes/noctalia.conf' "${uhome}/.config/kitty/kitty.conf"; then
    printf '\ninclude themes/noctalia.conf\n' >>"${uhome}/.config/kitty/kitty.conf"
    chown "${uid}:${gid}" "${uhome}/.config/kitty/kitty.conf"
  fi
  nox_atomic_install 0644 /etc/skel/.config/xdg-terminals.list "${uhome}/.config/xdg-terminals.list"
  chown "${uid}:${gid}" "${uhome}/.config/xdg-terminals.list"
  nox_atomic_install 0644 /etc/skel/.XCompose "${uhome}/.XCompose"
  chown "${uid}:${gid}" "${uhome}/.XCompose"
done < <(nox_list_human_users)

# 5. Configure greetd + Noctalia Greeter (SDDM excluded)
for dm in sddm gdm lightdm lxdm; do
  if systemctl is-enabled "${dm}.service" >/dev/null 2>&1; then
    systemctl disable "${dm}.service" || true
  fi
done

id -u greeter >/dev/null 2>&1 || nox_die "Usuario de sistema 'greeter' nao encontrado."
grep -q '^Exec=start-umbriel' /usr/share/wayland-sessions/umbriel.desktop ||
  nox_die "Session file /usr/share/wayland-sessions/umbriel.desktop invalido ou ausente."

nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-greeter-session" "${NOX_LIBEXEC_DIR}/nox-greeter-session"
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-noctalia-layout" "${NOX_LIBEXEC_DIR}/nox-noctalia-layout"

cat >/etc/greetd/config.toml <<'EOF'
[terminal]
vt = 1

[default_session]
command = "/usr/local/libexec/nox/nox-greeter-session"
user = "greeter"
EOF
chmod 0644 /etc/greetd/config.toml

mkdir -p /etc/tmpfiles.d
cat >/etc/tmpfiles.d/noctalia-greeter.conf <<'EOF'
d /var/lib/noctalia-greeter 0750 greeter greeter -
EOF
systemd-tmpfiles --create /etc/tmpfiles.d/noctalia-greeter.conf || true

if command -v noctalia-greeter-apply-appearance >/dev/null 2>&1; then
  GREETER_USER=greeter noctalia-greeter-apply-appearance --setup-system || true
fi

nox_atomic_install 0644 "${NOX_ROOT}/configs/greeter/greeter.toml" /var/lib/noctalia-greeter/greeter.toml
if [[ -f "${NOX_ROOT}/configs/greeter/sync.toml" ]]; then
  nox_atomic_install 0644 "${NOX_ROOT}/configs/greeter/sync.toml" /var/lib/noctalia-greeter/sync.toml
fi
FIRST_HUMAN_USER="$(nox_list_human_users | head -n1 | cut -d: -f1 || true)"
if [[ -n "$FIRST_HUMAN_USER" ]]; then
  printf '\n[user]\ndefault = "%s"\n' "$FIRST_HUMAN_USER" >>/var/lib/noctalia-greeter/greeter.toml
fi
# 6. Prevent systemd-logind automatic idle suspend/power-off (manual suspend/power still work)
install -d -m 0755 /etc/systemd/logind.conf.d
nox_atomic_install 0644 "${NOX_ROOT}/configs/systemd/99-nox-no-idle.conf" /etc/systemd/logind.conf.d/99-nox-no-idle.conf

chown -R greeter:greeter /var/lib/noctalia-greeter
chmod 0750 /var/lib/noctalia-greeter

systemctl enable greetd.service
nox_info "Teclado us/intl, Umbriel, Kitty e Noctalia Greeter configurados."
