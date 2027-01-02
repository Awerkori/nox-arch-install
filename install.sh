#!/usr/bin/env bash
# Nox Archinstall — Main Orchestrator
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export NOX_ROOT="$SCRIPT_DIR"

# shellcheck source=scripts/lib/common.sh
source "${NOX_ROOT}/scripts/lib/common.sh"

STAGE="target-offline"
RESUME=false
FROM_STAGE=""
CHECK_ONLY=false
PROFILE_EXPLICIT=false

usage() {
  cat <<EOF
Uso: $0 [opcoes]
  --stage <target-offline|first-boot|all>   Estagio de execucao (padrao: target-offline)
  --profile <zen4|generic-v4>               Perfil de CPU (padrao: zen4)
  --resume                                  Retoma pulando etapas ja concluidas
  --from-stage <NN>                         Executa a partir da etapa NN (ex: 50)
  --dry-run                                 Valida contexto e mostra plano sem mutacoes
  --check-only                              Executa apenas preflight e validacao
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --stage)
      STAGE="$2"
      shift 2
      ;;
    --profile)
      export NOX_PROFILE="$2"
      PROFILE_EXPLICIT=true
      shift 2
      ;;
    --resume)
      RESUME=true
      shift
      ;;
    --from-stage)
      FROM_STAGE="$2"
      shift 2
      ;;
    --dry-run)
      export NOX_DRY_RUN=true
      shift
      ;;
    --check-only)
      CHECK_ONLY=true
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "Opcao desconhecida: $1" >&2
      usage
      exit 2
      ;;
  esac
done

stage_human_title() {
  case "$1" in
    00-preflight) echo "Pre-verificacao de hardware, discos e rede" ;;
    10-cachyos-repos) echo "Repositorios e keyring CachyOS" ;;
    20-cachyos-kernel) echo "Kernel linux-cachyos, Limine e boot" ;;
    30-cachyos-settings) echo "Paru, otimizacoes CachyOS, SCX e sudo" ;;
    40-network) echo "Rede NetworkManager + iwd e TCP BBR" ;;
    50-desktop) echo "Pollen Desktop (Umbriel, Luciole, Greeter), Firefox Pure e ProtonPlus" ;;
    51-input-displays) echo "Teclado, localizacao, monitores e Greeter" ;;
    52-audio) echo "Audio PipeWire, WirePlumber, Bluetooth e Fuxi H3" ;;
    53-appearance) echo "Tema Obsidian Purple, dock, launcher e fontes" ;;
    60-snapshots) echo "Snapshots Btrfs Snapper, snap-pac e Limine sync" ;;
    70-memory) echo "ZRAM, swapfile @swap e protecao OOMD" ;;
    80-validation) echo "Validacao integral do sistema instalado" ;;
    90-first-boot) echo "Preparacao do primeiro boot" ;;
    *) echo "$1" ;;
  esac
}

CURRENT_STAGE="init"
CURRENT_STAGE_IDX=0
CURRENT_STAGE_TOTAL=1
on_err() {
  local rc=$?
  local title
  title="$(stage_human_title "$CURRENT_STAGE")"
  local stage_log="${NOX_LOG_DIR}/stages/${CURRENT_STAGE}.log"
  local diag_raw diag_cat diag_hint
  diag_raw="$(nox_classify_error "$stage_log")"
  diag_cat="${diag_raw%%|*}"
  diag_hint="${diag_raw#*|}"

  nox_error "Falha na etapa '${CURRENT_STAGE}' (exit=${rc}, categoria=${diag_cat})."
  if ! $NOX_DRY_RUN; then
    nox_emit_progress "$CURRENT_STAGE_IDX" "$CURRENT_STAGE_TOTAL" "$CURRENT_STAGE" "$title" "error" "Falha (${diag_cat})" "exit=${rc}"
    nox_write_status "FAILED" "$CURRENT_STAGE" "exit_code=${rc};category=${diag_cat}" || true
  fi
  if [[ -f "$stage_log" ]]; then
    echo "--- Ultimas 20 linhas de ${stage_log} ---" >&2
    tail -n 20 "$stage_log" >&2 || true
  fi
  sync || true
  cat >&2 <<EOF
====================================================================
[NOX ARCHINSTALL] ERRO CRITICO NA ETAPA: ${CURRENT_STAGE} — ${title} (exit ${rc})
Categoria provavel : ${diag_cat}
Acao recomendada   : ${diag_hint}
NAO REINICIE AINDA se estiver na instalacao inicial.
Log principal      : ${NOX_LOG_DIR}/install.log
Log da etapa       : ${stage_log}
Para retomar com seguranca sem reformatar discos:
  arch-chroot /mnt ${NOX_ROOT}/install.sh --stage ${STAGE} --resume
====================================================================
EOF
  exit "$rc"
}
trap on_err ERR

nox_assert_target_context
if ! $PROFILE_EXPLICIT; then
  SAVED_PROFILE="$(nox_read_install_choice "cpu_profile" "")"
  if [[ "$SAVED_PROFILE" == "zen4" || "$SAVED_PROFILE" == "generic-v4" ]]; then
    export NOX_PROFILE="$SAVED_PROFILE"
  fi
fi
if ! $NOX_DRY_RUN; then
  nox_init_dirs
  nox_write_status "RUNNING" "$STAGE" "started"
fi

TARGET_OFFLINE_SCRIPTS=(
  "00-preflight.sh"
  "10-cachyos-repos.sh"
  "20-cachyos-kernel.sh"
  "30-cachyos-settings.sh"
  "40-network.sh"
  "50-desktop.sh"
  "51-input-displays.sh"
  "52-audio.sh"
  "53-appearance.sh"
  "60-snapshots.sh"
  "70-memory.sh"
  "80-validation.sh"
  "90-first-boot.sh"
)

run_list=()
if $CHECK_ONLY; then
  run_list=("00-preflight.sh" "80-validation.sh")
elif [[ "$STAGE" == "target-offline" || "$STAGE" == "all" ]]; then
  run_list=("${TARGET_OFFLINE_SCRIPTS[@]}")
elif [[ "$STAGE" == "first-boot" ]]; then
  run_list=("90-first-boot.sh")
else
  nox_die "Estagio invalido: $STAGE"
fi

TOTAL_STAGES="${#run_list[@]}"
export NOX_PROGRESS_TOTAL="$TOTAL_STAGES"
CURRENT_STAGE_TOTAL="$TOTAL_STAGES"

skip_until_reached=false
if [[ -n "$FROM_STAGE" ]]; then
  skip_until_reached=true
fi

stage_num=0
for script_name in "${run_list[@]}"; do
  ((stage_num++)) || true
  stage_id="${script_name%.sh}"
  stage_title="$(stage_human_title "$stage_id")"
  CURRENT_STAGE_IDX="$stage_num"
  export NOX_PROGRESS_IDX="$stage_num"
  export NOX_PROGRESS_STAGE="$stage_id"
  export NOX_PROGRESS_TITLE="$stage_title"

  if $skip_until_reached; then
    if [[ "$stage_id" == ${FROM_STAGE}* ]]; then
      skip_until_reached=false
    else
      nox_info "Pulando etapa anterior a --from-stage ${FROM_STAGE}: ${stage_id}"
      nox_emit_progress "$stage_num" "$TOTAL_STAGES" "$stage_id" "$stage_title" "skipped" "Pulada (--from-stage)" ""
      continue
    fi
  fi

  if $RESUME && nox_stage_done "$stage_id"; then
    nox_info "Etapa '${stage_id}' ja concluida (--resume); pulando."
    nox_emit_progress "$stage_num" "$TOTAL_STAGES" "$stage_id" "$stage_title" "done" "Ja concluida (--resume)" ""
    continue
  fi

  CURRENT_STAGE="$stage_id"
  script_path="${NOX_ROOT}/scripts/${script_name}"
  [[ -x "$script_path" ]] || chmod +x "$script_path"

  nox_info ">>> [${stage_num}/${TOTAL_STAGES}] Executando etapa: ${stage_id} (${stage_title})"
  nox_emit_progress "$stage_num" "$TOTAL_STAGES" "$stage_id" "$stage_title" "running" "Iniciando ${stage_title}" ""
  start_s=$(date +%s)
  if ! $NOX_DRY_RUN && [[ -d "${NOX_LOG_DIR}/stages" ]]; then
    stage_log="${NOX_LOG_DIR}/stages/${stage_id}.log"
    "$script_path" 2>&1 | tee -a "$stage_log"
  else
    "$script_path"
  fi
  end_s=$(date +%s)
  elapsed=$((end_s - start_s))
  nox_info "<<< [${stage_num}/${TOTAL_STAGES}] Etapa '${stage_id}' concluida em ${elapsed}s."
  nox_emit_progress "$stage_num" "$TOTAL_STAGES" "$stage_id" "$stage_title" "done" "Concluida em ${elapsed}s" "${elapsed}s"

  if ! $NOX_DRY_RUN; then
    sha="$(sha256sum "$script_path" | awk '{print $1}')"
    nox_mark_stage_done "$stage_id" "$sha"
  fi
done

if ! $NOX_DRY_RUN; then
  nox_write_status "SUCCESS" "" "completed_${STAGE}"
fi

cat <<EOF
====================================================================
[NOX ARCHINSTALL] ESTAGIO '${STAGE}' CONCLUIDO COM SUCESSO!
Logs: ${NOX_LOG_DIR}/install.log
Logs por etapa: ${NOX_LOG_DIR}/stages/
Status: ${NOX_STATE_DIR}/status.json
Pode finalizar e reiniciar normalmente.
====================================================================
EOF
