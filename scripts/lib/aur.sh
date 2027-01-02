#!/usr/bin/env bash
# Safe unprivileged AUR build & install helpers (never runs makepkg as root).

NOX_AUR_USER="${NOX_AUR_USER:-noxbuild}"
NOX_AUR_HOME="${NOX_AUR_HOME:-/var/tmp/noxbuild-home}"
_NOX_AUR_LIB_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
_NOX_COMMON_LIB_PATH="$(dirname "$_NOX_AUR_LIB_PATH")/common.sh"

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
  # Reject suspicious constructs before running makepkg
  if grep -Eq 'curl\s+.*\|\s*(ba)?sh|wget\s+.*\|\s*(ba)?sh|--skipchecksums|--skippgpcheck' "$pkgbuild"; then
    nox_die "PKGBUILD reprovado na inspecao de seguranca: $pkgbuild"
  fi
  bash -n "$pkgbuild" || nox_die "Erro sintatico no PKGBUILD: $pkgbuild"
}

nox_aur_dep_satisfied_or_official() {
  local dep="$1"
  if pacman -T "$dep" >/dev/null 2>&1; then
    printf 'satisfied\n'
  elif pacman -Sq --print "$dep" >/dev/null 2>&1; then
    printf 'official\n'
  elif pacman -Ssq "^${dep}$" >/dev/null 2>&1; then
    printf 'official\n'
  else
    printf 'aur\n'
  fi
}

nox_aur_install_pkg() {
  local pkgname="$1"
  local pin_commit="${2:-}"
  local workdir="${NOX_AUR_HOME}/${pkgname}"

  if [[ "$pkgname" == "pollen-git" && -z "$pin_commit" && -n "${NOX_POLLEN_COMMIT:-}" ]]; then
    pin_commit="${NOX_POLLEN_COMMIT}"
  fi

  if [[ -z "$pin_commit" ]] && pacman -Qq "$pkgname" >/dev/null 2>&1; then
    nox_info "Pacote AUR '$pkgname' ja instalado; pulando rebuild."
    return 0
  fi

  nox_aur_setup_user
  rm -rf "$workdir"
  mkdir -p "$workdir"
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
    su -s /usr/bin/bash "$NOX_AUR_USER" -c "
      python3 - '${pkgbuild}' '${pin_commit}' <<'PY'
import re, sys
p, sha = sys.argv[1], sys.argv[2]
txt = open(p, 'r', encoding='utf-8').read()
if '#branch=' in txt:
    txt = re.sub(r'#branch=[^\"'\''\s)]+', f'#commit={sha}', txt, count=1)
elif '#commit=' in txt:
    txt = re.sub(r'#commit=[^\"'\''\s)]+', f'#commit={sha}', txt, count=1)
else:
    txt = re.sub(r'(\.git)([\"'\''])', rf'\1#commit={sha}\2', txt, count=1)
open(p, 'w', encoding='utf-8').write(txt)
PY
    "
    nox_aur_inspect_pkgbuild "$pkgbuild"
  fi

  # Resolve official repo dependencies (depends, makedepends, checkdepends) without root
  local deps_raw
  deps_raw="$(su -s /usr/bin/bash "$NOX_AUR_USER" -c "
    cd '${workdir}/src'
    python3 - <<'PY'
import subprocess, re
out = subprocess.check_output(['bash', '-c', 'source PKGBUILD; printf \"%s\\n\" \"\${depends[@]}\" \"\${makedepends[@]}\" \"\${checkdepends[@]}\"'], text=True)
seen = set()
for line in out.splitlines():
    pkg = re.split(r'[<>=:]', line.strip())[0]
    if pkg and pkg not in seen:
        seen.add(pkg)
        print(pkg)
PY
  ")"

  # Extract validpgpkeys cleanly without root and import into isolated NOX_AUR_HOME/.gnupg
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
  local dep_state
  while IFS= read -r dep; do
    [[ -n "$dep" ]] || continue
    dep_state="$(nox_aur_dep_satisfied_or_official "$dep")"
    case "$dep_state" in
      satisfied)
        continue
        ;;
      official)
        repo_deps+=("$dep")
        ;;
      aur)
        aur_deps+=("$dep")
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

  local cpus avail_gib max_jobs jobs makepkg_conf build_path_prefix
  cpus="$(nproc 2>/dev/null || echo 2)"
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
  printf '\nMAKEFLAGS="-j%s"\n' "$jobs" >>"$makepkg_conf"
  if ((avail_gib < 10)); then
    printf 'OPTIONS+=(!lto)\n' >>"$makepkg_conf"
  fi
  chown "${NOX_AUR_USER}:${NOX_AUR_USER}" "$makepkg_conf"

  build_path_prefix=""
  if ((jobs < cpus)); then
    mkdir -p "${NOX_AUR_HOME}/bin"
    cat >"${NOX_AUR_HOME}/bin/ninja" <<'EOF'
#!/usr/bin/env bash
exec /usr/bin/ninja -j"${NOX_AUR_JOBS:-2}" "$@"
EOF
    chmod 0755 "${NOX_AUR_HOME}/bin/ninja"
    chown -R "${NOX_AUR_USER}:${NOX_AUR_USER}" "${NOX_AUR_HOME}/bin"
    build_path_prefix="${NOX_AUR_HOME}/bin:"
  fi

  nox_step "Compilando pacote AUR via makepkg" "$pkgname"
  nox_info "Compilando '$pkgname' via makepkg sem root (jobs=${jobs}/${cpus}, avail=${avail_gib}GiB)..."
  local build_ok=false b_attempt
  for b_attempt in 1 2 3; do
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
      makepkg --config '${makepkg_conf}' --noconfirm --nodeps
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
  done < <(find "${workdir}/src" -maxdepth 1 -type f -name '*.pkg.tar.*' ! -name '*.sig' ! -name '*-debug-*' | sort)

  if ((${#built_pkgs[@]} == 0)); then
    nox_die "Nenhum pacote compilado encontrado para '$pkgname'."
  fi

  nox_step "Instalando pacote AUR compilado" "$pkgname"
  nox_wait_pacman_lock
  pacman -U --noconfirm "${built_pkgs[@]}"
  rm -rf "$workdir"
  nox_info "Pacote AUR '$pkgname' compilado e instalado com sucesso."
}
