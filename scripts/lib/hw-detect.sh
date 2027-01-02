#!/usr/bin/env bash
# Shared non-sensitive hardware capability detector for Nox Arch Install (sourced by stages 20/30/40/51/52/70).
# Outputs/writes /etc/nox-archinstall/detected-hardware.json without MACs, IPs, SSIDs, UUIDs, or serials.

nox_detect_hardware_json() {
  local tz="${1:-America/Sao_Paulo}"
  python3 - "$tz" <<'PY'
import glob, json, os, re, subprocess
from pathlib import Path

tz = __import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "America/Sao_Paulo"

def read_text(p: str) -> str:
    try:
        return Path(p).read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return ""

# Virtualization
is_vm = False
virt_type = "none"
try:
    r = subprocess.run(["systemd-detect-virt"], capture_output=True, text=True, check=False)
    vt = (r.stdout or "").strip()
    if r.returncode == 0 and vt and vt != "none":
        is_vm = True
        virt_type = vt
except OSError:
    pass

# Laptop / battery / chassis
has_battery = bool(glob.glob("/sys/class/power_supply/BAT*"))
chassis_type = read_text("/sys/class/dmi/id/chassis_type")
is_laptop = has_battery or chassis_type in {"8", "9", "10", "14", "30", "31", "32"}

# CPU topology
cpuinfo = read_text("/proc/cpuinfo")
vendor_m = re.search(r"^vendor_id\s*:\s*(\S+)", cpuinfo, re.M)
cpu_vendor = vendor_m.group(1) if vendor_m else "unknown"
threads = os.cpu_count() or 1
cores_set = set()
l3_domains = set()
for cpu_dir in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*")):
    pkg = read_text(f"{cpu_dir}/topology/physical_package_id") or "0"
    cid = read_text(f"{cpu_dir}/topology/core_id")
    if cid:
        cores_set.add((pkg, cid))
    l3 = read_text(f"{cpu_dir}/cache/index3/shared_cpu_list")
    if l3:
        l3_domains.add(l3)
cores = len(cores_set) if cores_set else threads
amd_pstate_supported = os.path.isdir("/sys/devices/system/cpu/amd_pstate") or (
    cpu_vendor == "AuthenticAMD" and "cppc" in cpuinfo
)
sched_ext_supported = os.path.exists("/sys/kernel/sched_ext/state")

# GPU detection via /sys/class/drm/card*/device
gpu_vendor = "unknown"
amd_dpm_card_index = None
vram_mib = 0
rebar = False
for card_path in sorted(glob.glob("/sys/class/drm/card[0-9]")):
    dev = Path(card_path) / "device"
    if not dev.is_dir():
        continue
    vend = read_text(str(dev / "vendor")).lower()
    card_idx = int(Path(card_path).name[4:])
    if vend == "0x1002":
        gpu_vendor = "amd"
        dpm = dev / "power_dpm_force_performance_level"
        if dpm.exists() and amd_dpm_card_index is None:
            amd_dpm_card_index = card_idx
        vt = read_text(str(dev / "mem_info_vram_total"))
        vv = read_text(str(dev / "mem_info_vis_vram_total"))
        if vt.isdigit():
            vram_mib = int(vt) // (1024 * 1024)
            if vv.isdigit() and int(vv) >= int(vt) * 0.9:
                rebar = True
        break
    if vend == "0x8086" and gpu_vendor == "unknown":
        gpu_vendor = "intel"
    elif vend == "0x10de" and gpu_vendor == "unknown":
        gpu_vendor = "nvidia"
    elif vend == "0x1af4" and gpu_vendor == "unknown":
        gpu_vendor = "virtio"

# RAM GiB
mem_kib = 0
m_mem = re.search(r"^MemTotal:\s*(\d+)", read_text("/proc/meminfo"), re.M)
if m_mem:
    mem_kib = int(m_mem.group(1))
ram_gib = (mem_kib + 524288) // 1048576

# Storage types
has_nvme = False
has_sata_ssd = False
has_virtio_blk = False
for blk in sorted(glob.glob("/sys/block/*")):
    name = os.path.basename(blk)
    if name.startswith("nvme"):
        has_nvme = True
    elif name.startswith("vd"):
        has_virtio_blk = True
    elif name.startswith("sd") and read_text(f"{blk}/queue/rotational") == "0":
        has_sata_ssd = True

# Network PCI devices (vendor:device only, never MAC/IP)
has_r8169_8125 = False
has_iwlwifi_ax210 = False
for pdev in glob.glob("/sys/bus/pci/devices/*"):
    v = read_text(f"{pdev}/vendor").lower()
    d = read_text(f"{pdev}/device").lower()
    if v == "0x10ec" and d == "0x8125":
        has_r8169_8125 = True
    if v == "0x8086" and d == "0x2725":
        has_iwlwifi_ax210 = True

# Timezone -> wireless regulatory domain ISO-3166 alpha-2 (best effort)
tz_regdom = {
    "America/Sao_Paulo": "BR",
    "America/Fortaleza": "BR",
    "America/Recife": "BR",
    "America/Bahia": "BR",
    "America/Belem": "BR",
    "America/Manaus": "BR",
    "America/Cuiaba": "BR",
    "America/Campo_Grande": "BR",
    "America/Porto_Velho": "BR",
    "America/Boa_Vista": "BR",
    "America/Rio_Branco": "BR",
    "America/Maceio": "BR",
    "America/Araguaina": "BR",
    "America/Santarem": "BR",
    "America/Noronha": "BR",
    "America/New_York": "US",
    "America/Chicago": "US",
    "America/Denver": "US",
    "America/Los_Angeles": "US",
    "America/Toronto": "CA",
    "America/Vancouver": "CA",
    "Europe/Lisbon": "PT",
    "Europe/London": "GB",
    "Europe/Berlin": "DE",
    "Europe/Paris": "FR",
    "Europe/Madrid": "ES",
}
regdom = tz_regdom.get(tz, "")

out = {
    "schema_version": 1,
    "is_vm": is_vm,
    "virt_type": virt_type,
    "is_laptop": is_laptop,
    "cpu": {
        "vendor": cpu_vendor,
        "cores": cores,
        "threads": threads,
        "l3_domains": len(l3_domains) if l3_domains else 1,
        "amd_pstate_supported": amd_pstate_supported,
        "sched_ext_supported": sched_ext_supported,
    },
    "gpu": {
        "vendor": gpu_vendor,
        "amd_dpm_card_index": amd_dpm_card_index,
        "vram_mib": vram_mib,
        "rebar": rebar,
    },
    "ram_gib": ram_gib,
    "storage": {
        "has_nvme": has_nvme,
        "has_sata_ssd": has_sata_ssd,
        "has_virtio_blk": has_virtio_blk,
    },
    "network": {
        "has_r8169_8125": has_r8169_8125,
        "has_iwlwifi_ax210": has_iwlwifi_ax210,
    },
    "regdom": regdom,
}
print(json.dumps(out, indent=2))
PY
}

nox_write_detected_hardware() {
  local dest="${1:-/etc/nox-archinstall/detected-hardware.json}"
  local tz="${2:-}"
  if [[ -z "$tz" ]]; then
    if declare -F nox_read_install_choice >/dev/null 2>&1; then
      tz="$(nox_read_install_choice "timezone" "America/Sao_Paulo")"
    else
      tz="America/Sao_Paulo"
    fi
  fi
  mkdir -p "$(dirname "$dest")"
  local tmp="${dest}.nox.tmp.$$"
  nox_detect_hardware_json "$tz" >"$tmp"
  chmod 0644 "$tmp"
  mv -f "$tmp" "$dest"
}

nox_hw_get() {
  local path="$1"
  local default_val="${2:-}"
  local file="${3:-/etc/nox-archinstall/detected-hardware.json}"
  if [[ ! -f "$file" ]]; then
    nox_write_detected_hardware "$file" >/dev/null 2>&1 || true
  fi
  python3 - "$file" "$path" "$default_val" <<'PY' 2>/dev/null || printf '%s' "$default_val"
import json, sys
p, key, dflt = sys.argv[1:]
try:
    cur = json.loads(open(p, encoding="utf-8").read())
    for k in key.split("."):
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            print(dflt)
            raise SystemExit(0)
    if cur is None:
        print(dflt)
    elif isinstance(cur, bool):
        print("true" if cur else "false")
    else:
        print(cur)
except SystemExit:
    raise
except Exception:
    print(dflt)
PY
}
