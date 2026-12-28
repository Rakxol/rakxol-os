#!/usr/bin/env bash
set -euo pipefail

# Uso:
#   ./optimize-kernel.sh status         # Muestra hardware detectado y estado actual del kernel
#   ./optimize-kernel.sh apply-base     # Perfil moderno (NVMe, RAM >= 16 GiB, gaming)
#   ./optimize-kernel.sh apply-laptop   # Perfil portátil (ahorro en batería + fluidez)
#   ./optimize-kernel.sh apply-lowram   # Perfil ligero (RAM < 8 GiB / equipos antiguos)
#   ./optimize-kernel.sh install-cachy  # (Opcional) Repos CachyOS (x86-64-v3/v4) + linux-cachyos

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
AIROOTFS_SRC="$APP_ROOT/archiso/airootfs"
BACKUP_ROOT="$HOME/.rakxol-backups"

detect_cpu_level() {
  if command -v /lib64/ld-linux-x86-64.so.2 >/dev/null 2>&1; then
    local out
    out="$(/lib64/ld-linux-x86-64.so.2 --help 2>/dev/null || true)"
    if echo "$out" | grep -qE 'x86-64-v4.*\(supported, searched\)'; then
      echo "x86-64-v4"
      return
    elif echo "$out" | grep -qE 'x86-64-v3.*\(supported, searched\)'; then
      echo "x86-64-v3"
      return
    elif echo "$out" | grep -qE 'x86-64-v2.*\(supported, searched\)'; then
      echo "x86-64-v2"
      return
    fi
  fi
  echo "x86-64"
}

show_storage_schedulers() {
  local found=0
  for devpath in /sys/block/*; do
    local name rot sched active
    name="$(basename "$devpath")"
    [[ "$name" =~ ^(loop|ram|zram|sr|dm-|md) ]] && continue
    [[ -f "$devpath/queue/scheduler" ]] || continue
    rot="$(cat "$devpath/queue/rotational" 2>/dev/null || echo "?")"
    sched="$(cat "$devpath/queue/scheduler" 2>/dev/null || echo "N/D")"
    active="$(echo "$sched" | grep -oE '\[[^]]+\]' || echo "$sched")"
    if [[ "$name" == nvme* ]]; then
      echo "  - $name (NVMe): $active"
    elif [[ "$rot" == "1" ]]; then
      echo "  - $name (HDD) : $active"
    else
      echo "  - $name (SSD) : $active"
    fi
    found=1
  done
  [[ "$found" -eq 0 ]] && echo "  - Sin discos detectados"
}

show_status() {
  local ram_kb ram_gb scaling_drv nv_modeset
  ram_kb="$(awk '/^MemTotal:/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)"
  ram_gb="$(awk -v k="$ram_kb" 'BEGIN {printf "%.1f", k/1048576}')"
  scaling_drv="$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver 2>/dev/null || echo N/D)"
  nv_modeset="$(cat /sys/module/nvidia_drm/parameters/modeset 2>/dev/null || echo N/A)"

  echo "=== Estado del Kernel y Hardware ==="
  echo "Kernel activo      : $(uname -r)"
  echo "Nivel microarq.    : $(detect_cpu_level)"
  echo "RAM total          : ${ram_gb} GiB"
  echo "Driver CPU freq    : $scaling_drv"
  echo "nvidia_drm.modeset : $nv_modeset"
  echo "vm.swappiness      : $(sysctl -n vm.swappiness 2>/dev/null || echo N/D)"
  echo "vm.dirty_bytes     : $(sysctl -n vm.dirty_bytes 2>/dev/null || echo N/D)"
  echo "vm.laptop_mode     : $(sysctl -n vm.laptop_mode 2>/dev/null || echo N/D)"
  echo "vm.max_map_count   : $(sysctl -n vm.max_map_count 2>/dev/null || echo N/D)"
  echo "split_lock_mitigate: $(sysctl -n kernel.split_lock_mitigate 2>/dev/null || echo N/D)"
  echo "nmi_watchdog       : $(sysctl -n kernel.nmi_watchdog 2>/dev/null || echo N/D)"
  echo "Congestión TCP     : $(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || echo N/D)"
  echo "Disciplina cola    : $(sysctl -n net.core.default_qdisc 2>/dev/null || echo N/D)"
  echo "Planificadores I/O :"
  show_storage_schedulers
  if command -v zramctl >/dev/null 2>&1; then
    echo "ZRAM               :"
    zramctl || true
  fi
}

backup_system_files() {
  local stamp dest
  stamp="$(date +%Y%m%d-%H%M%S)"
  dest="$BACKUP_ROOT/${stamp}-kernel-opt"
  mkdir -p "$dest"
  local -a sys_files=(
    "/etc/sysctl.d/99-rakxol-desktop.conf"
    "/etc/udev/rules.d/60-ioschedulers.rules"
    "/etc/systemd/zram-generator.conf"
    "/etc/modules-load.d/rakxol-net.conf"
  )
  for f in "${sys_files[@]}"; do
    if [[ -e "$f" ]]; then
      mkdir -p "$dest$(dirname "$f")"
      sudo cp -a "$f" "$dest$f"
    fi
  done
  echo "==> Respaldo previo guardado en: $dest"
}

write_sysctl_for_profile() {
  local profile="$1"
  local tmpfile
  tmpfile="$(mktemp)"
  case "$profile" in
    modern)
      cat "$AIROOTFS_SRC/etc/sysctl.d/99-rakxol-desktop.conf" > "$tmpfile"
      ;;
    laptop)
      cat <<'EOF' > "$tmpfile"
# Perfil portátil (ahorro en batería + fluidez)
# Archivo: /etc/sysctl.d/99-rakxol-desktop.conf

# Memoria virtual y ZRAM (zstd)
vm.swappiness = 100
vm.page-cluster = 0
vm.vfs_cache_pressure = 50

# Escrituras en caché espaciadas para reducir despertares de disco y consumo
vm.dirty_bytes = 134217728
vm.dirty_background_bytes = 33554432
vm.dirty_writeback_centisecs = 1500
vm.laptop_mode = 5

# Juegos modernos (Proton / Wine / Steam)
vm.max_map_count = 2147483642
fs.file-max = 2097152

# Menor latencia y menos despertares de CPU
kernel.nmi_watchdog = 0
kernel.split_lock_mitigate = 0

# Pila de red moderna (tcp_bbr y sch_cake)
net.core.default_qdisc = cake
net.ipv4.tcp_congestion_control = bbr
EOF
      ;;
    lowram)
      cat <<'EOF' > "$tmpfile"
# Perfil ligero (RAM < 8 GiB / equipos antiguos)
# Archivo: /etc/sysctl.d/99-rakxol-desktop.conf

# ZRAM agresivo (zstd) para ganar margen con poca RAM física
vm.swappiness = 150
vm.page-cluster = 0
vm.vfs_cache_pressure = 100

# Límites de caché bajos para evitar bloqueos y tirones en SSD/HDD
vm.dirty_bytes = 67108864
vm.dirty_background_bytes = 16777216

# Compatibilidad con juegos / launchers modernos
vm.max_map_count = 2147483642
fs.file-max = 1048576

# Menos sobrecarga de monitoreo en CPU antigua
kernel.nmi_watchdog = 0

# Pila de red moderna (tcp_bbr y sch_cake)
net.core.default_qdisc = cake
net.ipv4.tcp_congestion_control = bbr
EOF
      ;;
    *)
      rm -f "$tmpfile"
      echo "[ERROR] Perfil desconocido: $profile"
      exit 1
      ;;
  esac
  sudo install -Dm644 "$tmpfile" /etc/sysctl.d/99-rakxol-desktop.conf
  rm -f "$tmpfile"
}

write_zram_for_profile() {
  local profile="$1"
  local tmpfile
  tmpfile="$(mktemp)"
  if [[ "$profile" == "lowram" ]]; then
    cat <<'EOF' > "$tmpfile"
# Configuración ZRAM ligera/agresiva (compresión zstd, hasta 8 GiB)
# Archivo: /etc/systemd/zram-generator.conf
[zram0]
zram-size = min(ram, 8192)
compression-algorithm = zstd
swap-priority = 100
fs-type = swap
EOF
  else
    cat "$AIROOTFS_SRC/etc/systemd/zram-generator.conf" > "$tmpfile"
  fi
  sudo install -Dm644 "$tmpfile" /etc/systemd/zram-generator.conf
  rm -f "$tmpfile"
}

apply_profile() {
  local profile="$1"
  local label
  if [[ ! -d "$AIROOTFS_SRC/etc" ]]; then
    echo "[ERROR] No se encontró $AIROOTFS_SRC/etc"
    exit 1
  fi

  case "$profile" in
    modern) label="Base (Equipos recientes / NVMe / Gaming)" ;;
    laptop) label="Portátil (Batería + Fluidez)" ;;
    lowram) label="Ligero (RAM < 8 GiB / Equipos antiguos)" ;;
  esac

  echo "Se aplicará el perfil: $label"
  echo "  - /etc/sysctl.d/99-rakxol-desktop.conf"
  echo "  - /etc/udev/rules.d/60-ioschedulers.rules (none NVMe, mq-deadline SSD, bfq HDD)"
  echo "  - /etc/systemd/zram-generator.conf (compresión zstd)"
  echo "  - /etc/modules-load.d/rakxol-net.conf (tcp_bbr, sch_cake)"
  echo ""
  read -rp "¿Aplicar configuración ahora (requiere sudo)? [s/N] " ans
  [[ "$ans" =~ ^[sS]$ ]] || { echo "Cancelado."; exit 0; }

  backup_system_files

  write_sysctl_for_profile "$profile"
  write_zram_for_profile "$profile"
  sudo install -Dm644 "$AIROOTFS_SRC/etc/udev/rules.d/60-ioschedulers.rules" /etc/udev/rules.d/60-ioschedulers.rules
  sudo install -Dm644 "$AIROOTFS_SRC/etc/modules-load.d/rakxol-net.conf" /etc/modules-load.d/rakxol-net.conf

  sudo modprobe tcp_bbr sch_cake 2>/dev/null || true
  sudo sysctl --system >/dev/null || echo "[AVISO] Revisa 'sudo sysctl --system' por si tu kernel omitió alguna clave."
  sudo udevadm control --reload-rules
  sudo udevadm trigger --subsystem-match=block

  if systemctl list-unit-files | grep -q '^systemd-zram-setup@'; then
    sudo systemctl daemon-reload
    sudo systemctl restart systemd-zram-setup@zram0.service 2>/dev/null || \
      echo "[INFO] El nuevo tamaño de ZRAM se aplicará por completo al reiniciar."
  fi

  echo ""
  echo "[OK] Perfil '$profile' aplicado correctamente."
  show_status
}

install_cachy() {
  local level
  level="$(detect_cpu_level)"
  if [[ "$level" != "x86-64-v3" && "$level" != "x86-64-v4" ]]; then
    echo "[ERROR] Tu CPU reporta '$level'. Los repositorios optimizados de CachyOS requieren al menos x86-64-v3."
    exit 1
  fi

  echo "Tu CPU soporta: $level"
  echo "Este paso descarga e instala el keyring y mirrorlist oficial de CachyOS para usar"
  echo "paquetes compilados con $level + LTO y el kernel linux-cachyos (BORE/EEVDF + sched-ext)."
  if [[ -d /sys/module/nvidia ]] || lspci 2>/dev/null | grep -qiE 'VGA.*NVIDIA|3D.*NVIDIA'; then
    echo "[AVISO NVIDIA] Usa nvidia-dkms o nvidia-open-dkms (según generación) para que el módulo"
    echo "               se recompile con linux-cachyos-headers. Mantén linux-lts como respaldo."
  fi
  echo "[AVISO] Esto añade repositorios de terceros a /etc/pacman.conf."
  read -rp "¿Deseas continuar con la instalación de repositorios y kernel CachyOS? [s/N] " ans
  [[ "$ans" =~ ^[sS]$ ]] || { echo "Cancelado."; exit 0; }

  local tmpdir
  tmpdir="$(mktemp -d)"
  trap 'rm -rf "$tmpdir"' EXIT

  curl -fsSL "https://mirror.cachyos.org/cachyos-repo.tar.xz" -o "$tmpdir/cachyos-repo.tar.xz"
  tar -xvf "$tmpdir/cachyos-repo.tar.xz" -C "$tmpdir"
  (cd "$tmpdir/cachyos-repo" && sudo ./cachyos-repo.sh)
  sudo pacman -S --needed linux-cachyos linux-cachyos-headers scx-scheds
  echo "[OK] Kernel linux-cachyos instalado. Si usas Limine, verifica sus entradas antes de reiniciar."
}

case "${1:-status}" in
  apply-base)
    apply_profile modern
    ;;
  apply-laptop)
    apply_profile laptop
    ;;
  apply-lowram)
    apply_profile lowram
    ;;
  status)
    show_status
    ;;
  install-cachy)
    install_cachy
    ;;
  *)
    echo "Uso: $0 {status | apply-base | apply-laptop | apply-lowram | install-cachy}"
    exit 1
    ;;
esac
