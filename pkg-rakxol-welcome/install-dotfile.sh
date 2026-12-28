#!/usr/bin/env bash
set -euo pipefail

# Uso:
#   ./install-dotfile.sh install <id>
#   ./install-dotfile.sh restore <ruta_respaldo>
#   ./install-dotfile.sh list-backups

if (( EUID == 0 )); then
  echo "[ERROR] No ejecutes este script como root ni con sudo."
  echo "        El script elevará privilegios solo cuando haga falta."
  exit 1
fi

BACKUP_ROOT="$HOME/.rakxol-backups"
WORK_DIR="$HOME/.cache/rakxol-dotfiles-src"
mkdir -p "$BACKUP_ROOT" "$WORK_DIR"

has_nvidia() {
  command -v lspci >/dev/null 2>&1 && lspci | grep -qiE '(vga|3d|display).*nvidia'
}

create_snapper_snapshot() {
  local label="$1"
  if command -v snapper >/dev/null 2>&1 && [[ -f /etc/snapper/configs/root ]]; then
    echo "==> Creando snapshot Btrfs (Snapper) previo a: $label"
    sudo snapper -c root create -d "rakxol: antes de $label" \
      || echo "[AVISO] No se pudo crear el snapshot de Snapper; continuando con respaldo de \$HOME."
  else
    echo "[INFO] Snapper (/etc/snapper/configs/root) no configurado; se omite snapshot de raíz."
  fi
}

backup_paths() {
  local id="$1"
  shift
  local stamp dest
  stamp="$(date +%Y%m%d-%H%M%S)"
  dest="$BACKUP_ROOT/${stamp}-${id}"
  mkdir -p "$dest"
  : > "$dest/manifest.txt"

  for rel in "$@"; do
    if [[ -e "$HOME/$rel" || -L "$HOME/$rel" ]]; then
      echo "EXISTED:$rel" >> "$dest/manifest.txt"
      mkdir -p "$dest/$(dirname "$rel")"
      cp -a "$HOME/$rel" "$dest/$rel"
    else
      echo "ABSENT:$rel" >> "$dest/manifest.txt"
    fi
  done

  echo "==> Respaldo guardado en: $dest"
  echo "    Para revertir luego: $0 restore \"$dest\""
}

restore_backup() {
  local src="${1:-}"
  if [[ -z "$src" || ! -f "$src/manifest.txt" ]]; then
    echo "[ERROR] Ruta de respaldo inválida (falta manifest.txt): $src"
    exit 1
  fi

  echo "==> Restaurando desde: $src"
  while IFS= read -r line; do
    local status="${line%%:*}"
    local rel="${line#*:}"
    if [[ "$status" == "EXISTED" ]]; then
      if [[ ! -e "$src/$rel" && ! -L "$src/$rel" ]]; then
        echo "  [AVISO] Falta en el respaldo: $rel (se omite para no borrar tu copia actual)."
        continue
      fi
      rm -rf "$HOME/$rel"
      mkdir -p "$HOME/$(dirname "$rel")"
      cp -a "$src/$rel" "$HOME/$rel"
      echo "  [OK] Restaurado: ~/$rel"
    elif [[ "$status" == "ABSENT" && ( -e "$HOME/$rel" || -L "$HOME/$rel" ) ]]; then
      read -rp "  [?] ~/$rel no existía antes. ¿Eliminarlo? [s/N] " ans
      if [[ "$ans" =~ ^[sS]$ ]]; then
        rm -rf "$HOME/$rel"
        echo "  [OK] Eliminado: ~/$rel"
      fi
    fi
  done < "$src/manifest.txt"

  echo "==> Restauración terminada. Cierra sesión y vuelve a entrar para aplicar."
}

clone_fresh() {
  local url="$1" name="$2"
  local dest="$WORK_DIR/$name"
  if [[ "$dest" == "$WORK_DIR/"* && -n "$name" ]]; then
    rm -rf "$dest"
  fi
  git clone --depth 1 "$url" "$dest"
  printf '%s\n' "$dest"
}

run_install() {
  local id="${1:-}"
  [[ -n "$id" ]] || { echo "Uso: $0 install <id>"; exit 1; }

  # Avisos generales de GPU y sesión
  if has_nvidia; then
    echo "[AVISO GPU] Se detectó gráfica NVIDIA."
    echo "            Evita Sway en Wayland propietario; en Hyprland/Niri usa variables NVIDIA recomendadas."
  fi

  # Carpetas candidatas a respaldar según el dotfile
  local -a targets=(".config/hypr" ".config/niri" ".config/quickshell" ".config/waybar" ".config/kitty" ".config/rofi" ".config/fish" ".config/gtk-3.0" ".config/gtk-4.0")
  case "$id" in
    caelestia-kde)
      targets=(".config/plasma-org.kde.plasma.desktop-appletsrc" ".config/plasmarc" ".config/kwinrc" ".config/kdeglobals" ".config/caelestia" ".config/quickshell" ".config/autostart")
      if [[ "${XDG_SESSION_TYPE:-}" != "wayland" ]]; then
        echo "[ERROR] caelestia-kde solo soporta KDE Plasma 6 en Wayland (sesión actual: ${XDG_SESSION_TYPE:-desconocida})."
        exit 1
      fi
      ;;
    cyberarch-shell)
      targets+=(".config/qylock" ".config/ags")
      if [[ -z "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
        echo "[ERROR] CyberArch-Shell requiere ejecutarse dentro de una sesión Hyprland activa."
        exit 1
      fi
      ;;
    gh0stzk)
      targets=(".config/bspwm" ".config/sxhkd" ".config/polybar" ".config/picom" ".config/rofi" ".config/dunst" ".config/eww" ".config/kitty" ".config/alacritty" ".zshrc")
      ;;
    ryoku)
    echo "==> Ryoku (Amaterasu): ejecutando primero --dry-run para revisar cambios..."
    curl -fsSL https://raw.githubusercontent.com/ryoku-dev/ryoku/main/ryoku-shell-installer/install.sh | bash -s -- --dry-run
    echo ""
    read -rp "¿Continuar con la instalación real de Ryoku? [s/N] " ans
    if [[ "$ans" =~ ^[sS]$ ]]; then
      curl -fsSL https://raw.githubusercontent.com/ryoku-dev/ryoku/main/ryoku-shell-installer/install.sh | bash
    else
      echo "Instalación cancelada."
    fi
    ;;
  inir)
      targets+=(".config/inir")
      ;;
    ml4w-lightcrimson)
      targets+=(".config/ml4w" ".config/dotswitch")
      ;;
  esac

  echo ""
  echo "Vas a instalar: $id"
  echo "Se creará un snapshot Btrfs (si Snapper está activo) y respaldo de \$HOME."
  read -rp "¿Continuar? [s/N] " confirm
  [[ "$confirm" =~ ^[sS]$ ]] || { echo "Cancelado."; exit 0; }

  create_snapper_snapshot "$id"
  backup_paths "$id" "${targets[@]}"

  case "$id" in
    caelestia-kde)
      local dir
      dir="$(clone_fresh "https://github.com/caelestia-kde/caelestia.git" "caelestia-kde")"
      echo "[INFO] Actualizar el sistema previamente evita que 00a-system-update.sh aborte."
      (cd "$dir" && SKIP_SYSTEM_UPDATE=true INSTALL_SDDM="${INSTALL_SDDM:-false}" SDDM_THEME_VARIANT="${SDDM_THEME_VARIANT:-full}" bash scripts/setup.sh)
      ;;
    end-4)
      local dir
      dir="$(clone_fresh "https://github.com/end-4/dots-hyprland.git" "end-4")"
      (cd "$dir" && ./setup install)
      ;;
    serpantinum)
      local tmp="$WORK_DIR/serpantinum-install.sh"
      curl -fsSL "https://install.serpantinum.dev" -o "$tmp"
      echo "[AVISO] Script descargado en: $tmp"
      read -rp "¿Ejecutar el instalador de Serpantinum ahora? [s/N] " go
      [[ "$go" =~ ^[sS]$ ]] || { echo "Puedes revisarlo primero en: $tmp"; exit 0; }
      bash "$tmp"
      ;;
    jakoolit)
      local dir
      dir="$(clone_fresh "https://github.com/LinuxBeginnings/Hyprland-Dots.git" "jakoolit")"
      echo "[AVISO] Hyprland-Dots solo copia configuraciones (no instala paquetes)."
      if [[ -x "$dir/copy.sh" || -f "$dir/copy.sh" ]]; then
        (cd "$dir" && bash ./copy.sh)
      else
        echo "[ERROR] No se encontró copy.sh en LinuxBeginnings/Hyprland-Dots; revisa $dir."
        exit 1
      fi
      ;;
    dux-shell)
      sudo pacman -S --needed dux-shell
      echo "[INFO] Inicia el shell con: dms run"
      ;;
    ml4w-lightcrimson)
      local dir
      dir="$(clone_fresh "https://github.com/yurihikari/ml4w-lightcrimson-dotfiles.git" "ml4w-lightcrimson")"
      echo "[AVISO] Este instalador corre primero ML4W oficial y enmascara SwayNC."
      (cd "$dir" && bash install.sh)
      ;;
    inir)
      local dir
      dir="$(clone_fresh "https://github.com/snowarch/iNiR.git" "inir")"
      (cd "$dir" && ./setup install)
      ;;
    gh0stzk)
      local tmp="$WORK_DIR/RiceInstaller"
      echo "[AVISO] El README oficial distribuye RiceInstaller vía HTTP (sin TLS)."
      curl -fSL "http://gh0stzk.github.io/dotfiles/RiceInstaller" -o "$tmp"
      chmod +x "$tmp"
      read -rp "¿Ejecutar RiceInstaller descargado en $tmp? [s/N] " go
      [[ "$go" =~ ^[sS]$ ]] || { echo "Revisa el script en: $tmp"; exit 0; }
      bash "$tmp"
      ;;
    cyberarch-shell)
      local dir
      dir="$(clone_fresh "https://github.com/ARCANGEL0/CyberArch-Shell.git" "cyberarch-shell")"
      echo "[AVISO] Responde N en el prompt de Display Manager si no quieres usar SDDM netwatch."
      echo "[AVISO] El hook de pacman también pregunta y/N antes de instalarse."
      (cd "$dir" && bash ./install.sh)
      ;;
    *)
      echo "[ERROR] ID desconocido: $id"
      exit 1
      ;;
  esac
}

case "${1:-}" in
  install)
    run_install "${2:-}"
    ;;
  restore)
    restore_backup "${2:-}"
    ;;
  list-backups)
    ls -1d "$BACKUP_ROOT"/*/ 2>/dev/null || echo "No hay respaldos todavía."
    ;;
  *)
    echo "Uso: $0 {install <id> | restore <ruta_respaldo> | list-backups}"
    exit 1
    ;;
esac
