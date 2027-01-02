#!/usr/bin/env bash
# Shared logging, state tracking, context guards, and atomic file helpers.

NOX_VERSION="1.2.0"
NOX_STATE_DIR="${NOX_STATE_DIR:-/var/lib/nox-archinstall}"
NOX_LOG_DIR="${NOX_LOG_DIR:-/var/log/nox-archinstall}"
NOX_CFG_DIR="${NOX_CFG_DIR:-/etc/nox-archinstall}"
export NOX_LIBEXEC_DIR="/usr/local/libexec/nox"
NOX_DRY_RUN="${NOX_DRY_RUN:-false}"
NOX_PROFILE="${NOX_PROFILE:-zen4}"
NOX_PROGRESS_IDX="${NOX_PROGRESS_IDX:-0}"
NOX_PROGRESS_TOTAL="${NOX_PROGRESS_TOTAL:-13}"
NOX_PROGRESS_STAGE="${NOX_PROGRESS_STAGE:-init}"
NOX_PROGRESS_TITLE="${NOX_PROGRESS_TITLE:-Inicializacao}"

nox_ts() {
  date -u +"%Y-%m-%dT%H:%M:%SZ"
}

nox_log() {
  local level="$1"
  shift
  local msg="$*"
  local line
  line="[$(nox_ts)] [$level] $msg"
  printf '%s\n' "$line" >&2
  if [[ -d "$NOX_LOG_DIR" && -w "$NOX_LOG_DIR" ]]; then
    printf '%s\n' "$line" >>"${NOX_LOG_DIR}/install.log" 2>/dev/null || true
  fi
}

nox_info() { nox_log "INFO" "$*"; }
nox_warn() { nox_log "WARN" "$*"; }
nox_error() { nox_log "ERROR" "$*"; }

nox_die() {
  nox_error "$*"
  exit 1
}

nox_init_dirs() {
  mkdir -p "$NOX_STATE_DIR/stages" "$NOX_LOG_DIR" "$NOX_LOG_DIR/stages" "$NOX_CFG_DIR"
  chmod 755 "$NOX_STATE_DIR" "$NOX_STATE_DIR/stages" "$NOX_LOG_DIR" "$NOX_LOG_DIR/stages" "$NOX_CFG_DIR"
}

nox_emit_progress() {
  local idx="$1"
  local total="$2"
  local stage="$3"
  local title="$4"
  local state="$5"
  local operation="$6"
  local detail="${7:-}"
  if $NOX_DRY_RUN; then
    return 0
  fi
  mkdir -p "$NOX_STATE_DIR" 2>/dev/null || return 0
  python3 - "$NOX_STATE_DIR/progress.jsonl" "$idx" "$total" "$stage" "$title" "$state" "$operation" "$detail" "$(nox_ts)" <<'PY' 2>/dev/null || true
import json, sys
out, idx, total, stage, title, state, op, detail, ts = sys.argv[1:]
rec = {
    "timestamp": ts,
    "stage_index": int(idx),
    "stage_total": int(total),
    "stage": stage,
    "title": title,
    "state": state,
    "operation": op,
    "detail": detail,
}
with open(out, "a", encoding="utf-8") as f:
    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
PY
}

nox_step() {
  local op="$1"
  local detail="${2:-}"
  if [[ -n "$detail" ]]; then
    nox_info "[$NOX_PROGRESS_STAGE] $op ($detail)"
  else
    nox_info "[$NOX_PROGRESS_STAGE] $op"
  fi
  nox_emit_progress "$NOX_PROGRESS_IDX" "$NOX_PROGRESS_TOTAL" "$NOX_PROGRESS_STAGE" "$NOX_PROGRESS_TITLE" "running" "$op" "$detail"
}

nox_read_install_choice() {
  local key="$1"
  local default_val="${2:-}"
  local choices_file="${NOX_CFG_DIR}/install-choices.json"
  if [[ ! -f "$choices_file" ]]; then
    printf '%s' "$default_val"
    return 0
  fi
  python3 - "$choices_file" "$key" "$default_val" <<'PY' 2>/dev/null || printf '%s' "$default_val"
import json, sys
path, key, default_val = sys.argv[1:]
try:
    data = json.loads(open(path, "r", encoding="utf-8").read())
    val = data
    for part in key.split("."):
        if isinstance(val, dict) and part in val:
            val = val[part]
        else:
            val = None
            break
    print(default_val if val is None or val == "" else str(val))
except Exception:
    print(default_val)
PY
}

nox_read_install_choice_lines() {
  local key="$1"
  local default_val="${2:-}"
  local choices_file="${NOX_CFG_DIR}/install-choices.json"
  if [[ ! -f "$choices_file" ]]; then
    [[ -n "$default_val" ]] && printf '%s\n' "$default_val"
    return 0
  fi
  python3 - "$choices_file" "$key" "$default_val" <<'PY' 2>/dev/null
import json, sys
path, key, default_val = sys.argv[1:]
try:
    data = json.loads(open(path, "r", encoding="utf-8").read())
    val = data
    for part in key.split("."):
        if isinstance(val, dict) and part in val:
            val = val[part]
        else:
            val = None
            break
    if isinstance(val, list):
        items = [str(x).strip() for x in val if str(x).strip()]
        if items:
            for item in items:
                print(item)
        elif default_val:
            print(default_val)
    elif val not in (None, ""):
        print(str(val))
    elif default_val:
        print(default_val)
except Exception:
    if default_val:
        print(default_val)
PY
}

nox_classify_error() {
  local log_file="${1:-}"
  [[ -f "$log_file" ]] || {
    echo "desconhecido|Consulte os logs da etapa para detalhes completos."
    return 0
  }
  local tail_txt
  tail_txt="$(tail -n 120 "$log_file" 2>/dev/null || true)"
  if grep -qiE 'could not resolve host|failed retrieving file|operation timed out|connection timed out|network is unreachable|ssl certificate|curl: \([0-9]+\)' <<<"$tail_txt"; then
    echo "rede_mirror|Verifique internet/DNS e mirrors (ex: 'ping -c1 archlinux.org' ou 'reflector --latest 10 --sort rate --save /etc/pacman.d/mirrorlist') e execute --resume."
  elif grep -qiE 'invalid or corrupted package \(PGP signature\)|unknown trust|marginal trust|signature from .* is invalid|gpg.*failed' <<<"$tail_txt"; then
    echo "assinatura_gpg|Sincronize o relogio ('timedatectl set-ntp true') e atualize os keyrings ('pacman -Sy --noconfirm archlinux-keyring cachyos-keyring') antes de retomar."
  elif grep -qiE 'breaks dependency|unresolvable package conflicts|soname|not found|could not satisfy dependencies' <<<"$tail_txt"; then
    echo "dependencia_abi|Possivel dessincronizacao de mirror. Rode 'pacman -Syyu' no chroot e retome com --resume."
  elif grep -qiE 'target not found|failed to clone|makepkg.*failed|nao foi encontrado|pacote .* nao encontrado' <<<"$tail_txt"; then
    echo "pacote_indisponivel|Pacote ou repositorio AUR temporariamente indisponivel. Verifique conexao com aur.archlinux.org e mirrors antes de retomar."
  elif grep -qiE 'nox-limine-integrity|nox-secureboot-verify|limine-install|sbctl status|stage 4/5 \(firmware status\)' <<<"$tail_txt"; then
    echo "boot_secureboot|Verifique variaveis UEFI (/sys/firmware/efi/efivars), /boot/limine.conf e assinatura sbctl antes de retomar com --resume."
  elif grep -qiE 'no space left on device|espaco livre insuficiente|nao e possivel|busy|montado' <<<"$tail_txt"; then
    echo "disco_espaco|Verifique espaco disponivel e montagens em '/' e '/boot' com 'df -h' e 'findmnt'."
  else
    echo "erro_etapa|Consulte o log da etapa e o log principal para o erro exato antes de retomar com --resume."
  fi
}

nox_is_chroot() {
  if [[ -r /proc/1/root/. && -r /. ]]; then
    local root_dev init_dev
    root_dev="$(stat -Lc '%d:%i' / 2>/dev/null || true)"
    init_dev="$(stat -Lc '%d:%i' /proc/1/root 2>/dev/null || true)"
    if [[ -n "$root_dev" && -n "$init_dev" && "$root_dev" != "$init_dev" ]]; then
      return 0
    fi
  fi
  if command -v systemd-detect-virt >/dev/null 2>&1; then
    if systemd-detect-virt -r >/dev/null 2>&1; then
      return 0
    fi
  fi
  return 1
}

nox_assert_target_context() {
  if $NOX_DRY_RUN; then
    nox_info "DRY-RUN ativo: ignorando alteracoes no sistema."
    return 0
  fi
  if [[ "$EUID" -ne 0 ]]; then
    nox_die "Este estagio precisa executar como root dentro do sistema alvo."
  fi
  # Guard against accidental execution on the user's live desktop host.
  if [[ "${NOX_ALLOW_TARGET_EXEC:-}" != "1" ]]; then
    if ! nox_is_chroot && [[ ! -f "${NOX_STATE_DIR}/target-armed" ]]; then
      nox_die "BLOQUEIO DE SEGURANCA: contexto nao reconhecido como chroot/alvo autorizado (defina NOX_ALLOW_TARGET_EXEC=1 apenas dentro de VM/alvo)."
    fi
  fi
}

nox_stage_done() {
  local stage="$1"
  [[ -f "${NOX_STATE_DIR}/stages/${stage}.done" ]]
}

nox_mark_stage_done() {
  local stage="$1"
  local checksum="${2:-}"
  printf '{"stage":"%s","status":"ok","timestamp":"%s","version":"%s","checksum":"%s"}\n' \
    "$stage" "$(nox_ts)" "$NOX_VERSION" "$checksum" >"${NOX_STATE_DIR}/stages/${stage}.done"
}

nox_write_status() {
  local status="$1"
  local failed_stage="${2:-}"
  local detail="${3:-}"
  mkdir -p "$NOX_STATE_DIR"
  python3 - "$NOX_STATE_DIR/status.json" "$status" "$failed_stage" "$detail" "$NOX_VERSION" "$(nox_ts)" <<'PY'
import json, sys, os
out, status, stage, detail, ver, ts = sys.argv[1:]
data = {
    "status": status,
    "failed_stage": stage or None,
    "detail": detail or None,
    "version": ver,
    "timestamp": ts,
}
tmp = out + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
os.replace(tmp, out)
PY
}

nox_atomic_install() {
  local mode="$1"
  local src="$2"
  local dest="$3"
  local dir
  dir="$(dirname "$dest")"
  mkdir -p "$dir"
  local tmp="${dest}.nox.tmp.$$"
  install -m "$mode" "$src" "$tmp"
  mv -f "$tmp" "$dest"
}

nox_wait_pacman_lock() {
  local lock="/var/lib/pacman/db.lck"
  local tries=0
  while [[ -e "$lock" ]]; do
    if pgrep -x pacman >/dev/null 2>&1 || pgrep -x paru >/dev/null 2>&1; then
      if ((tries >= 30)); then
        nox_die "Transacao pacman/paru ainda ativa apos espera; /var/lib/pacman/db.lck ocupado. Nao removendo lock."
      fi
      nox_warn "Aguardando termino de transacao pacman ativa..."
      sleep 2
      ((tries++))
    else
      nox_die "Encontrado /var/lib/pacman/db.lck sem processo ativo. Investigue manualmente antes de remover o lock."
    fi
  done
}

nox_list_human_users() {
  # Lists non-system local accounts with valid interactive shells (UID >= 1000, < 65000)
  awk -F: '$3 >= 1000 && $3 < 65000 && $7 !~ /(nologin|false|sync)$/ { print $1 ":" $3 ":" $4 ":" $6 ":" $7 }' /etc/passwd
}

nox_check_isa_v4() {
  if [[ -x /lib/ld-linux-x86-64.so.2 ]]; then
    if /lib/ld-linux-x86-64.so.2 --help 2>/dev/null | grep -q 'x86-64-v4 (supported, searched)'; then
      return 0
    fi
  fi
  return 1
}

nox_check_zen4_or_5() {
  # Detects AMD Zen 4 (family 25, model >= 0x60) or Zen 5 (family 26) from /proc/cpuinfo
  awk '
    /^vendor_id/ { v=$3 }
    /^cpu family/ { f=$4 }
    /^model[[:space:]]*:/ { m=$3 }
    END {
      if (v == "AuthenticAMD" && (f == 26 || (f == 25 && m >= 96))) exit 0;
      exit 1;
    }
  ' /proc/cpuinfo
}

nox_sync_hidden_tech_desktops() {
  # Hide technical/maintenance tools, games and Waydroid apps from Pollen normal view
  # via XDG overlays and rebuild the instant JSON search cache without editing /usr/share/applications.
  if [[ -x "${NOX_LIBEXEC_DIR}/nox-launcher-filter" ]]; then
    install -d -m 0755 /etc/skel/.local/share/applications /etc/skel/.config/nox /etc/skel/.cache/nox
    "${NOX_LIBEXEC_DIR}/nox-launcher-filter" sync \
      --user-dir /etc/skel/.local/share/applications \
      --policy /etc/skel/.config/nox/launcher-policy.toml \
      --cache-dir /etc/skel/.cache/nox || true

    local uname uid gid uhome _shell
    while IFS=: read -r uname uid gid uhome _shell; do
      [[ -n "$uname" && -d "$uhome" ]] || continue
      install -d -m 0755 -o "$uid" -g "$gid" \
        "${uhome}/.local" "${uhome}/.local/share" "${uhome}/.local/share/applications" \
        "${uhome}/.config" "${uhome}/.config/nox" "${uhome}/.cache" "${uhome}/.cache/nox"
      "${NOX_LIBEXEC_DIR}/nox-launcher-filter" sync \
        --user-dir "${uhome}/.local/share/applications" \
        --policy "${uhome}/.config/nox/launcher-policy.toml" \
        --cache-dir "${uhome}/.cache/nox" || true
      chown -R "${uid}:${gid}" "${uhome}/.local/share/applications" "${uhome}/.config/nox" "${uhome}/.cache/nox"
    done < <(nox_list_human_users)
    return 0
  fi

  local -a hidden_tech_desktops=(
    dev.noctalia.Pollen.Settings.desktop
    dev.noctalia.Pollen.Calculator.desktop
    obsidian.desktop
    nwg-look.desktop
    qt5ct.desktop
    qt6ct.desktop
    qv4l2.desktop
    qvidcap.desktop
    lstopo.desktop
    mpv.desktop
    limine-snapper-restore.desktop
    org.pulseaudio.pavucontrol.desktop
    btop.desktop
  )
  install -d -m 0755 /etc/skel/.local /etc/skel/.local/share /etc/skel/.local/share/applications
  local dfile src dname ov base uname uid gid uhome _shell
  for dfile in "${hidden_tech_desktops[@]}"; do
    src="/usr/share/applications/${dfile}"
    [[ -f "$src" ]] || continue
    dname="$(grep -m1 '^Name=' "$src" | cut -d= -f2- || true)"
    [[ -n "$dname" ]] || dname="${dfile%.desktop}"
    cat >"/etc/skel/.local/share/applications/${dfile}" <<EOF
[Desktop Entry]
Type=Application
Name=${dname}
NoDisplay=true
X-Nox-Managed-Hidden=true
EOF
    chmod 0644 "/etc/skel/.local/share/applications/${dfile}"
  done

  while IFS=: read -r uname uid gid uhome _shell; do
    [[ -n "$uname" && -d "$uhome" ]] || continue
    install -d -m 0755 -o "$uid" -g "$gid" \
      "${uhome}/.local" "${uhome}/.local/share" "${uhome}/.local/share/applications"
    for ov in /etc/skel/.local/share/applications/*.desktop; do
      [[ -f "$ov" ]] || continue
      base="$(basename "$ov")"
      nox_atomic_install 0644 "$ov" "${uhome}/.local/share/applications/${base}"
      chown "${uid}:${gid}" "${uhome}/.local/share/applications/${base}"
    done
  done < <(nox_list_human_users)
}

nox_enable_user_systemd_unit() {
  local unit_src="$1"
  local skel_dir="${2:-/etc/skel}"
  local unit_name
  unit_name="$(basename "$unit_src")"
  [[ -f "$unit_src" ]] || nox_die "Unidade systemd ausente: $unit_src"

  local wanted_raw target
  wanted_raw="$(grep -E '^WantedBy=' "$unit_src" | cut -d= -f2- | tr ' ' '\n' | sed '/^[[:space:]]*$/d' || true)"
  [[ -n "$wanted_raw" ]] || nox_die "Unidade $unit_src nao declara WantedBy valido."

  local current_uid
  current_uid="$(id -u)"

  while IFS= read -r target; do
    [[ "$target" =~ ^[A-Za-z0-9@._-]+\.target$ ]] || nox_die "Alvo WantedBy invalido em $unit_src: '$target'"
    install -d -m 0755 \
      "${skel_dir}/.config" \
      "${skel_dir}/.config/systemd" \
      "${skel_dir}/.config/systemd/user" \
      "${skel_dir}/.config/systemd/user/${target}.wants"
    ln -sfn "$unit_src" "${skel_dir}/.config/systemd/user/${target}.wants/${unit_name}"

    local uname uid gid uhome _shell
    while IFS=: read -r uname uid gid uhome _shell; do
      [[ -n "$uname" && -d "$uhome" ]] || continue
      if [[ "$current_uid" == "0" ]]; then
        install -d -m 0755 -o "$uid" -g "$gid" \
          "${uhome}/.config" \
          "${uhome}/.config/systemd" \
          "${uhome}/.config/systemd/user" \
          "${uhome}/.config/systemd/user/${target}.wants"
        ln -sfn "$unit_src" "${uhome}/.config/systemd/user/${target}.wants/${unit_name}"
        chown -h "${uid}:${gid}" "${uhome}/.config/systemd/user/${target}.wants/${unit_name}"
      else
        install -d -m 0755 \
          "${uhome}/.config" \
          "${uhome}/.config/systemd" \
          "${uhome}/.config/systemd/user" \
          "${uhome}/.config/systemd/user/${target}.wants"
        ln -sfn "$unit_src" "${uhome}/.config/systemd/user/${target}.wants/${unit_name}"
      fi
    done < <(nox_list_human_users)
  done <<<"$wanted_raw"
}
