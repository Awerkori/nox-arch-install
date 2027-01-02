#!/usr/bin/env bash
# Safe unprivileged AUR build & install helpers (never runs makepkg as root).

NOX_AUR_USER="${NOX_AUR_USER:-noxbuild}"
NOX_AUR_HOME="${NOX_AUR_HOME:-/var/tmp/noxbuild-home}"
_NOX_AUR_LIB_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
_NOX_COMMON_LIB_PATH="$(dirname "$_NOX_AUR_LIB_PATH")/common.sh"
_NOX_AUR_VISITED="${_NOX_AUR_VISITED:-}"

nox_aur_setup_user() {
  if ! id -u "$NOX_AUR_USER" >/dev/null 2>&1; then
    useradd --system --home-dir "$NOX_AUR_HOME" --create-home --shell /usr/bin/bash "$NOX_AUR_USER"
  fi
  mkdir -p "$NOX_AUR_HOME"
  chown -R "${NOX_AUR_USER}:${NOX_AUR_USER}" "$NOX_AUR_HOME"
  chmod 750 "$NOX_AUR_HOME"
}

nox_aur_cleanup_user() {
  if [[ -d "${NOX_AUR_HOME}/.gnupg" ]]; then
    gpgconf --homedir "${NOX_AUR_HOME}/.gnupg" --kill all >/dev/null 2>&1 || true
  fi
  if id -u "$NOX_AUR_USER" >/dev/null 2>&1; then
    userdel -r "$NOX_AUR_USER" >/dev/null 2>&1 || userdel "$NOX_AUR_USER" >/dev/null 2>&1 || true
  fi
  rm -rf "$NOX_AUR_HOME"
}

nox_aur_import_pgp_keys() {
  local gnupghome="$1"
  shift
  [[ $# -gt 0 ]] || return 0
  mkdir -p "$gnupghome"
  chmod 700 "$gnupghome"
  local key ks imported
  for key in "$@"; do
    [[ -n "$key" ]] || continue
    if GNUPGHOME="$gnupghome" gpg --list-keys "$key" >/dev/null 2>&1; then
      continue
    fi
    imported=false
    for ks in "hkps://keyserver.ubuntu.com" "hkps://keys.openpgp.org"; do
      if GNUPGHOME="$gnupghome" gpg --batch --keyserver-options timeout=15 --keyserver "$ks" --recv-keys "$key" >/dev/null 2>&1 &&
        GNUPGHOME="$gnupghome" gpg --list-keys "$key" >/dev/null 2>&1; then
        imported=true
        break
      fi
    done
    $imported || nox_die "Falha ao importar chave PGP '${key}' declarada em validpgpkeys."
  done
}

nox_aur_inspect_pkgbuild() {
  local pkgbuild="$1"
  [[ -f "$pkgbuild" ]] || nox_die "PKGBUILD ausente: $pkgbuild"
  if grep -Eq 'curl\s+.*\|\s*(ba)?sh|wget\s+.*\|\s*(ba)?sh|--skipchecksums|--skippgpcheck' "$pkgbuild"; then
    nox_die "PKGBUILD reprovado na inspecao de seguranca: $pkgbuild"
  fi
  bash -n "$pkgbuild" || nox_die "Erro sintatico no PKGBUILD: $pkgbuild"
}

nox_aur_patch_pkgbuild_commit() {
  local pkgbuild="$1"
  local sha="$2"
  local pkgname="${3:-}"
  python3 - "$pkgbuild" "$sha" "$pkgname" <<'PY'
import re, sys

path, sha, pkgname = sys.argv[1:]
if not re.fullmatch(r"[0-9a-fA-F]{7,40}", sha):
    raise SystemExit(f"Commit invalido: {sha}")

txt = open(path, "r", encoding="utf-8").read()
m_src = re.search(r"(?ms)^(source(?:_x86_64)?\s*=\s*\()(.*?)(\n\)|(?<!\\)\))", txt)
if not m_src:
    raise SystemExit(f"ERRO fail-closed: bloco source=() nao encontrado em {path}")

body = m_src.group(2)
patched_count = 0

def patch_token(match: re.Match[str]) -> str:
    global patched_count
    tok = match.group(0)
    if "git+" not in tok:
        return tok
    if pkgname and patched_count > 0:
        return tok
    if re.search(r"#(?:branch|tag|commit)=[^\"'\s)]+", tok):
        tok_new = re.sub(r"#(?:branch|tag|commit)=[^\"'\s)]+", f"#commit={sha}", tok, count=1)
    elif tok.endswith(('"', "'")):
        tok_new = tok[:-1] + f"#commit={sha}" + tok[-1]
    else:
        tok_new = tok + f"#commit={sha}"
    patched_count += 1
    return tok_new

new_body = re.sub(r'["\']?[^\s"\')]*git\+[^\s"\')]*["\']?', patch_token, body)
if patched_count == 0 or f"#commit={sha}" not in new_body:
    raise SystemExit(f"ERRO fail-closed: nao foi possivel fixar #commit={sha} no source=() de {path}")

new_txt = txt[: m_src.start(2)] + new_body + txt[m_src.end(2) :]
open(path, "w", encoding="utf-8").write(new_txt)
PY
}

nox_aur_dep_satisfied_or_official() {
  local dep="$1"
  if pacman -T "$dep" >/dev/null 2>&1; then
    printf 'satisfied\n'
    return 0
  fi
  local base_dep
  base_dep="$(printf '%s' "$dep" | sed -E 's/[<>=].*$//')"
  if pacman -Si "$base_dep" >/dev/null 2>&1 || pacman -Sp "$base_dep" >/dev/null 2>&1; then
    printf 'official\n'
  else
    printf 'aur\n'
  fi
}

nox_aur_install_pkg() {
  local pkgname="$1"
  local pin_commit="${2:-}"
  if [[ ! "$pkgname" =~ ^[a-z0-9@._+-]+$ ]]; then
    nox_die "Nome de pacote AUR invalido: '$pkgname'"
  fi
  if [[ " ${_NOX_AUR_VISITED} " == *" ${pkgname} "* ]]; then
    nox_die "Ciclo de dependencias AUR detectado envolvendo '$pkgname' (${_NOX_AUR_VISITED})."
  fi
  local _NOX_AUR_VISITED="${_NOX_AUR_VISITED} ${pkgname}"
  local workdir="${NOX_AUR_HOME}/${pkgname}"

  if [[ "$pkgname" == "pollen-git" && -z "$pin_commit" && -n "${NOX_POLLEN_COMMIT:-}" ]]; then
    pin_commit="${NOX_POLLEN_COMMIT}"
  fi

  if pacman -Qq "$pkgname" >/dev/null 2>&1; then
    if [[ -z "$pin_commit" ]]; then
      nox_info "Pacote AUR '$pkgname' ja instalado; pulando rebuild."
      return 0
    fi
    local inst_ver short_pin
    inst_ver="$(pacman -Q "$pkgname" 2>/dev/null | awk '{print $2}' || true)"
    short_pin="${pin_commit:0:7}"
    if grep -qiF ".g${short_pin}" <<<"$inst_ver"; then
      nox_info "Pacote AUR '$pkgname' ja instalado no commit fixado (${inst_ver}); pulando rebuild."
      return 0
    fi
  fi

  nox_aur_setup_user
  rm -rf "$workdir"
  mkdir -p "$workdir/pkg" "$workdir/srcdest" "$workdir/build"
  cat >"${NOX_AUR_HOME}/.gitconfig" <<'EOF'
[http]
	version = HTTP/1.1
	lowSpeedLimit = 1024
	lowSpeedTime = 20
EOF
  chown -R "${NOX_AUR_USER}:${NOX_AUR_USER}" "$workdir" "${NOX_AUR_HOME}/.gitconfig"

  nox_step "Clonando pacote AUR" "$pkgname"
  nox_info "Clonando AUR '$pkgname' como usuario nao-root '$NOX_AUR_USER'..."
  local clone_ok=false attempt
  for attempt in 1 2 3; do
    rm -rf "${workdir}/src"
    if su -s /usr/bin/bash "$NOX_AUR_USER" -c "
      export HOME='${NOX_AUR_HOME}' GIT_CONFIG_GLOBAL='${NOX_AUR_HOME}/.gitconfig'
      timeout 45 git clone --depth 1 -4 'https://aur.archlinux.org/${pkgname}.git' '${workdir}/src'
    "; then
      clone_ok=true
      break
    fi
    rm -rf "${workdir:?}/src" "${workdir:?}/${pkgname}"
    if su -s /usr/bin/bash "$NOX_AUR_USER" -c "
      set -euo pipefail
      curl -fsSL -4 --connect-timeout 15 --max-time 45 'https://aur.archlinux.org/cgit/aur.git/snapshot/${pkgname}.tar.gz' -o '${workdir}/${pkgname}.tar.gz'
      tar -xzf '${workdir}/${pkgname}.tar.gz' -C '${workdir}'
      mv '${workdir}/${pkgname}' '${workdir}/src'
      rm -f '${workdir}/${pkgname}.tar.gz'
    "; then
      clone_ok=true
      break
    fi
    nox_warn "Tentativa ${attempt}/3 de clonar AUR '${pkgname}' falhou; aguardando 3s..."
    sleep 3
  done
  $clone_ok || nox_die "Falha ao clonar repositorio AUR '${pkgname}' apos 3 tentativas."

  local pkgbuild="${workdir}/src/PKGBUILD"
  nox_aur_inspect_pkgbuild "$pkgbuild"

  if [[ -n "$pin_commit" ]]; then
    if [[ ! "$pin_commit" =~ ^[0-9a-fA-F]{7,40}$ ]]; then
      nox_die "Commit fixado invalido para '$pkgname': '$pin_commit'"
    fi
    nox_info "Fixando source git de '$pkgname' no commit '${pin_commit}'..."
    nox_aur_patch_pkgbuild_commit "$pkgbuild" "$pin_commit" "$pkgname"
    chown "${NOX_AUR_USER}:${NOX_AUR_USER}" "$pkgbuild"
    nox_aur_inspect_pkgbuild "$pkgbuild"
  fi

  # Resolve official repo dependencies (preserving version specifiers + *_x86_64 arrays)
  local deps_raw
  deps_raw="$(su -s /usr/bin/bash "$NOX_AUR_USER" -c "
    cd '${workdir}/src'
    python3 - <<'PY'
import subprocess
out = subprocess.check_output(
    ['bash', '-c', 'source PKGBUILD; printf \"%s\\n\" \"\${depends[@]}\" \"\${depends_x86_64[@]}\" \"\${makedepends[@]}\" \"\${makedepends_x86_64[@]}\" \"\${checkdepends[@]}\" \"\${checkdepends_x86_64[@]}\"'],
    text=True,
)
seen = set()
for line in out.splitlines():
    spec = line.strip().split(':', 1)[0].strip()
    if spec and spec not in seen:
        seen.add(spec)
        print(spec)
PY
  ")"

  local pgp_keys=() pgp_key
  while IFS= read -r pgp_key; do
    [[ -n "$pgp_key" ]] && pgp_keys+=("$pgp_key")
  done < <(su -s /usr/bin/bash "$NOX_AUR_USER" -c "
    cd '${workdir}/src'
    bash -c 'source PKGBUILD; printf \"%s\\n\" \"\${validpgpkeys[@]}\"'
  ")

  if ((${#pgp_keys[@]} > 0)); then
    local quoted_pgp_keys
    printf -v quoted_pgp_keys '%q ' "${pgp_keys[@]}"
    nox_info "Importando chaves PGP declaradas para '$pkgname' em keyring isolado..."
    su -s /usr/bin/bash "$NOX_AUR_USER" -c "
      set -euo pipefail
      export HOME='${NOX_AUR_HOME}'
      export GNUPGHOME='${NOX_AUR_HOME}/.gnupg'
      source '${_NOX_COMMON_LIB_PATH}'
      source '${_NOX_AUR_LIB_PATH}'
      nox_aur_import_pgp_keys '${NOX_AUR_HOME}/.gnupg' ${quoted_pgp_keys}
    "
  fi

  local repo_deps=()
  local aur_deps=()
  local dep_state base_dep
  while IFS= read -r dep; do
    [[ -n "$dep" ]] || continue
    dep_state="$(nox_aur_dep_satisfied_or_official "$dep")"
    base_dep="$(printf '%s' "$dep" | sed -E 's/[<>=].*$//')"
    case "$dep_state" in
      satisfied)
        continue
        ;;
      official)
        repo_deps+=("$base_dep")
        ;;
      aur)
        aur_deps+=("$base_dep")
        ;;
    esac
  done <<<"$deps_raw"

  if ((${#aur_deps[@]} > 0)); then
    for adep in "${aur_deps[@]}"; do
      nox_info "Resolvendo dependencia AUR '$adep' para '$pkgname'..."
      nox_aur_install_pkg "$adep"
    done
  fi

  if ((${#repo_deps[@]} > 0)); then
    nox_wait_pacman_lock
    pacman -S --needed --noconfirm "${repo_deps[@]}"
  fi

  local cpus avail_gib mem_avail_gib max_jobs jobs makepkg_conf build_path_prefix
  cpus="$(nproc 2>/dev/null || echo 2)"
  mem_avail_gib="$(awk '/^MemAvailable:/ {printf "%d", $2/1048576}' /proc/meminfo 2>/dev/null || echo 4)"
  avail_gib="$(awk '/^(MemAvailable|SwapFree):/ {s+=$2} END {printf "%d", s/1048576}' /proc/meminfo 2>/dev/null || echo 4)"
  if ((avail_gib < 10)); then
    max_jobs=$((avail_gib / 2))
  else
    max_jobs=$(((avail_gib * 2) / 3))
  fi
  ((max_jobs < 1)) && max_jobs=1
  if ((cpus > max_jobs)); then
    jobs="$max_jobs"
  else
    jobs="$cpus"
  fi

  makepkg_conf="${NOX_AUR_HOME}/makepkg.conf"
  cp -f /etc/makepkg.conf "$makepkg_conf"
  cat >>"$makepkg_conf" <<EOF
PKGDEST="${workdir}/pkg"
SRCDEST="${workdir}/srcdest"
BUILDDIR="${workdir}/build"
MAKEFLAGS="-j${jobs}"
EOF
  if ((mem_avail_gib < 14)); then
    printf 'OPTIONS+=(!lto)\n' >>"$makepkg_conf"
  fi
  chown "${NOX_AUR_USER}:${NOX_AUR_USER}" "$makepkg_conf"

  build_path_prefix=""
  if ((jobs < cpus)); then
    mkdir -p "${NOX_AUR_HOME}/bin"
    cat >"${NOX_AUR_HOME}/bin/ninja" <<'EOF'
#!/usr/bin/env bash
args=()
skip_next=0
for a in "$@"; do
  if ((skip_next == 1)); then
    skip_next=0
    continue
  fi
  case "$a" in
    -j) skip_next=1 ;;
    -j*) ;;
    *) args+=("$a") ;;
  esac
done
exec /usr/bin/ninja "${args[@]}" -j"${NOX_AUR_JOBS:-2}"
EOF
    chmod 0755 "${NOX_AUR_HOME}/bin/ninja"
    chown -R "${NOX_AUR_USER}:${NOX_AUR_USER}" "${NOX_AUR_HOME}/bin"
    build_path_prefix="${NOX_AUR_HOME}/bin:"
  fi

  nox_step "Compilando pacote AUR via makepkg" "$pkgname"
  nox_info "Compilando '$pkgname' via makepkg sem root (jobs=${jobs}/${cpus}, avail=${avail_gib}GiB)..."
  local build_ok=false b_attempt extra_clean=""
  for b_attempt in 1 2 3; do
    ((b_attempt > 1)) && extra_clean="-C"
    if su -s /usr/bin/bash "$NOX_AUR_USER" -c "
      set -euo pipefail
      export HOME='${NOX_AUR_HOME}'
      export GNUPGHOME='${NOX_AUR_HOME}/.gnupg'
      export GIT_CONFIG_GLOBAL='${NOX_AUR_HOME}/.gitconfig'
      export PATH='${build_path_prefix}'\"\$PATH\"
      export NOX_AUR_JOBS='${jobs}'
      export MAKEFLAGS='-j${jobs}'
      export CMAKE_BUILD_PARALLEL_LEVEL='${jobs}'
      cd '${workdir}/src'
      makepkg --config '${makepkg_conf}' -sf ${extra_clean} --noconfirm --nodeps
    "; then
      build_ok=true
      break
    fi
    nox_warn "Tentativa ${b_attempt}/3 de makepkg para '${pkgname}' falhou; aguardando 4s..."
    sleep 4
  done
  $build_ok || nox_die "Falha em makepkg para '${pkgname}' apos 3 tentativas."

  local built_pkgs=()
  while IFS= read -r f; do
    built_pkgs+=("$f")
  done < <(find "${workdir}/pkg" "${workdir}/src" -maxdepth 1 -type f -name '*.pkg.tar.*' ! -name '*.sig' ! -name '*-debug-*' | sort -u)

  if ((${#built_pkgs[@]} == 0)); then
    nox_die "Nenhum pacote compilado encontrado para '$pkgname'."
  fi

  nox_step "Instalando pacote AUR compilado" "$pkgname"
  nox_wait_pacman_lock
  pacman -U --noconfirm "${built_pkgs[@]}"

  if [[ -n "$pin_commit" ]]; then
    local installed_after short_after
    installed_after="$(pacman -Q "$pkgname" 2>/dev/null | awk '{print $2}' || true)"
    short_after="${pin_commit:0:7}"
    if ! grep -qiF ".g${short_after}" <<<"$installed_after"; then
      nox_die "Verificacao pos-instalacao falhou: '$pkgname' instalado (${installed_after}) nao corresponde ao commit fixado '${pin_commit}'."
    fi
  fi

  rm -rf "$workdir"
  nox_info "Pacote AUR '$pkgname' compilado e instalado com sucesso."
}
