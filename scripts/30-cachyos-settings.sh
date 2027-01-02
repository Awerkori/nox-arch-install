#!/usr/bin/env bash
# Stage 30: Paru (CachyOS), cachyos-settings, SCX LAVD, Ananicy, IRQBalance, GameMode, TRIM, Sudo.
set -Eeuo pipefail
source "${NOX_ROOT}/scripts/lib/common.sh"
source "${NOX_ROOT}/scripts/lib/hw-detect.sh"

nox_assert_target_context
if $NOX_DRY_RUN; then
  nox_info "[DRY-RUN] 30-cachyos-settings: instalaria paru/cachyos-settings/scx/ananicy/irqbalance/gamemode e sudo seguro."
  exit 0
fi

nox_wait_pacman_lock

# 1. Install Paru strictly from [cachyos] repo + CachyOS optimization stack
nox_step "Instalando Paru e otimizacoes CachyOS" "paru, scx-scheds, ananicy-cpp, gamemode"
nox_info "Instalando paru (CachyOS) e pacotes de otimizacao..."
pacman -S --needed --noconfirm \
  cachyos/paru \
  cachyos-settings \
  scx-scheds \
  scx-tools \
  ananicy-cpp \
  cachyos-ananicy-rules \
  irqbalance \
  gamemode \
  lib32-gamemode

# Verify paru provenance (must NOT be paru-git)
if pacman -Qq paru-git >/dev/null 2>&1; then
  nox_die "paru-git detectado no alvo; apenas paru estavel do CachyOS e permitido."
fi
paru --version

# 2. Configure scx_loader (scx_lavd Gaming), gamemode (with adaptive AMD GPU + Nox hook),
#    ananicy-cpp SCX compatibility, and complementary RAM-tier-adaptive performance sysctl
nox_atomic_install 0644 "${NOX_ROOT}/configs/scx_loader/config.toml" /etc/scx_loader/config.toml
nox_atomic_install 0755 "${NOX_ROOT}/configs/bin/nox-gamemode-hook" "${NOX_LIBEXEC_DIR}/nox-gamemode-hook"
nox_atomic_install 0644 "${NOX_ROOT}/configs/gamemode/gamemode.ini" /etc/gamemode.ini

IS_VM="$(nox_hw_get is_vm false)"
GPU_VENDOR="$(nox_hw_get gpu.vendor unknown)"
AMD_DPM_IDX="$(nox_hw_get gpu.amd_dpm_card_index "")"
if [[ "$IS_VM" == "false" && "$GPU_VENDOR" == "amd" && -n "$AMD_DPM_IDX" ]]; then
  cat >>/etc/gamemode.ini <<EOF

[gpu]
apply_gpu_optimisations=accept-responsibility
gpu_device=${AMD_DPM_IDX}
amd_performance_level=high
EOF
fi

if getent group gamemode >/dev/null 2>&1; then
  while IFS=: read -r uname _uid _gid _home _shell; do
    [[ -n "$uname" ]] && usermod -aG gamemode "$uname" >/dev/null 2>&1 || true
  done < <(nox_list_human_users)
fi

# Prevent ananicy-cpp nice/sched/latnice fighting with scx_lavd while preserving ionice/oom_score_adj/cgroup rules
if [[ -f /etc/ananicy.d/ananicy.conf ]]; then
  python3 - /etc/ananicy.d/ananicy.conf <<'PY'
import os, re, sys
p = sys.argv[1]
lines = open(p, "r", encoding="utf-8").read().splitlines()
desired = {
    "apply_nice": "false",
    "apply_sched": "false",
    "apply_latnice": "false",
    "apply_ionice": "true",
    "apply_oom_score_adj": "true",
    "apply_cgroup": "true",
}
out, seen = [], set()
for line in lines:
    m = re.match(r'^\s*#?\s*(apply_(?:nice|sched|latnice|ionice|oom_score_adj|cgroup))\s*=', line)
    if m and m.group(1) in desired and m.group(1) not in seen:
        k = m.group(1)
        out.append(f"{k} = {desired[k]}")
        seen.add(k)
    else:
        out.append(line)
for k, v in desired.items():
    if k not in seen:
        out.append(f"{k} = {v}")
tmp = p + ".nox.tmp"
with open(tmp, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
os.replace(tmp, p)
PY
fi

nox_atomic_install 0644 "${NOX_ROOT}/configs/sysctl/99-nox-performance.conf" /etc/sysctl.d/99-nox-performance.conf
RAM_GIB="$(nox_hw_get ram_gib 8)"
if ((RAM_GIB >= 16)); then
  cat >>/etc/sysctl.d/99-nox-performance.conf <<'EOF'

# Adaptive dirty writeback ceilings (>=16 GiB RAM: smooth continuous NVMe flush without D-state stalls)
vm.dirty_background_bytes = 67108864
vm.dirty_bytes = 268435456
EOF
else
  cat >>/etc/sysctl.d/99-nox-performance.conf <<'EOF'

# Adaptive dirty writeback ceilings (<16 GiB RAM)
vm.dirty_background_bytes = 33554432
vm.dirty_bytes = 134217728
EOF
fi

# Non-overlapping I/O queue tuning (NVMe/virtio-blk rq_affinity=2, zram read_ahead_kb=0)
nox_atomic_install 0644 "${NOX_ROOT}/configs/udev/65-nox-io.rules" /etc/udev/rules.d/65-nox-io.rules

# 3. Enable system services & timers (NetworkManager-wait-online handled in 40-network)
for unit in \
  scx_loader.service \
  ananicy-cpp.service \
  irqbalance.service \
  fstrim.timer \
  systemd-resolved.service \
  systemd-oomd.service; do
  systemctl enable "$unit"
done

# Ensure systemd-resolved stub symlink is created cleanly at early boot (preserving chroot DNS now)
mkdir -p /etc/tmpfiles.d
cat >/etc/tmpfiles.d/nox-resolv.conf <<'EOF'
L+ /etc/resolv.conf - - - - ../run/systemd/resolve/stub-resolv.conf
EOF

# 4. Sudo hardening & validation (wheel authenticated, zero NOPASSWD)
nox_atomic_install 0440 "${NOX_ROOT}/configs/sudoers/10-wheel" /etc/sudoers.d/10-wheel
visudo -cf /etc/sudoers >/dev/null || nox_die "Falha na validacao visudo de /etc/sudoers!"
visudo -cf /etc/sudoers.d/10-wheel >/dev/null || nox_die "Falha na validacao visudo de /etc/sudoers.d/10-wheel!"
if grep -rnE '^[^#]*NOPASSWD' /etc/sudoers /etc/sudoers.d/ 2>/dev/null; then
  nox_die "Detectado NOPASSWD nao autorizado em configuracao sudoers!"
fi

nox_info "Paru CachyOS, cachyos-settings, SCX LAVD, servicos e sudo validados."
