#!/usr/bin/env python3
"""Welcome App local para gestionar dotfiles, paquetes, kernel, consejos por hardware y respaldos."""

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

APP_DIR = Path(__file__).resolve().parent
WEB_DIR = APP_DIR / "web"
PREVIEWS_DIR = WEB_DIR / "previews"
DOTFILES_PATH = APP_DIR / "dotfiles.json"
INSTALL_SCRIPT = APP_DIR / "scripts" / "install-dotfile.sh"
KERNEL_SCRIPT = APP_DIR / "scripts" / "optimize-kernel.sh"
BACKUP_ROOT = Path.home() / ".rakxol-backups"
AUTOSTART_FILE = Path.home() / ".config" / "autostart" / "rakxol-welcome.desktop"

SESSION_TOKEN = secrets.token_urlsafe(24)
MAX_BODY_BYTES = 65536

PREVIEW_EXTS = {
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
}
SAFE_PREVIEW_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*\.(webp|png|jpg|jpeg|svg)$")
NVIDIA_LEGACY_RE = re.compile(
    r"\b(9400m|mcp79|geforce\s*[89]\d{2,3}|geforce\s*210|gt\s*[23456]\d{2}|gt\s*7[123]0|"
    r"gtx\s*[456]\d{2}|gtx\s*7[678]0|nvs\s*\d+)\b",
    re.IGNORECASE,
)

APPS_CATALOG = [
    {
        "category": "Navegadores",
        "items": [
            {"pkg": "firefox", "label": "Firefox", "desc": "Estándar abierto y estable", "source": "repo"},
            {"pkg": "zen-browser-bin", "label": "Zen Browser", "desc": "Basado en Firefox, productividad", "source": "aur"},
            {"pkg": "brave-origin-bin", "label": "Brave Origin", "desc": "Navegador minimalista de Brave", "source": "aur"},
        ],
    },
    {
        "category": "Edición, Audio y Streaming",
        "items": [
            {"pkg": "obs-studio", "label": "OBS Studio", "desc": "Grabación y streaming", "source": "repo"},
            {"pkg": "kdenlive", "label": "Kdenlive", "desc": "Edición de video multipista", "source": "repo"},
            {"pkg": "gimp", "label": "GIMP", "desc": "Edición de imagen y miniaturas", "source": "repo"},
            {"pkg": "ocenaudio-bin", "label": "ocenaudio", "desc": "Edición rápida de audio", "source": "aur"},
        ],
    },
    {
        "category": "Gaming y Rendimiento",
        "items": [
            {"pkg": "steam", "label": "Steam", "desc": "Plataforma principal + Proton (requiere [multilib])", "source": "repo"},
            {"pkg": "lutris", "label": "Lutris", "desc": "Gestor unificado para juegos Windows/emuladores", "source": "repo"},
            {"pkg": "heroic-games-launcher-bin", "label": "Heroic Games", "desc": "Epic, GOG y Amazon", "source": "aur"},
            {"pkg": "protonup-qt", "label": "ProtonUp-Qt", "desc": "Instalador gráfico de GE-Proton y Wine-GE", "source": "aur"},
            {"pkg": "mangohud", "label": "MangoHud", "desc": "Monitor FPS/temps en pantalla", "source": "repo"},
            {"pkg": "goverlay", "label": "GOverlay", "desc": "Interfaz gráfica para MangoHud y vkBasalt", "source": "repo"},
            {"pkg": "gamemode", "label": "GameMode", "desc": "Ajustes automáticos al jugar", "source": "repo"},
            {"pkg": "prismlauncher", "label": "Prism Launcher", "desc": "Launcher modular de Minecraft", "source": "repo"},
        ],
    },
    {
        "category": "Terminal y Utilidades",
        "items": [
            {"pkg": "kitty", "label": "Kitty", "desc": "Terminal acelerada por GPU", "source": "repo"},
            {"pkg": "ghostty", "label": "Ghostty", "desc": "Terminal nativa moderna", "source": "repo"},
            {"pkg": "fish", "label": "Fish", "desc": "Shell con autocompletado", "source": "repo"},
            {"pkg": "yazi", "label": "Yazi", "desc": "Gestor de archivos en terminal", "source": "repo"},
            {"pkg": "thunar", "label": "Thunar", "desc": "Gestor gráfico ligero", "source": "repo"},
            {"pkg": "btop", "label": "btop", "desc": "Monitor de recursos", "source": "repo"},
            {"pkg": "mpv", "label": "mpv", "desc": "Reproductor ligero", "source": "repo"},
            {"pkg": "yt-dlp", "label": "yt-dlp", "desc": "Descarga multimedia", "source": "repo"},
            {"pkg": "fzf", "label": "fzf", "desc": "Buscador difuso en CLI", "source": "repo"},
            {"pkg": "fastfetch", "label": "Fastfetch", "desc": "Info del sistema", "source": "repo"},
        ],
    },
]

APP_ALLOWLIST = {
    item["pkg"]: item["source"]
    for group in APPS_CATALOG
    for item in group["items"]
}

TERMINAL_WRAPPER = (
    '"$@"\n'
    'rc=$?\n'
    'printf "\\n--- Proceso terminado (código %s). Pulsa Enter para cerrar ---\\n" "$rc"\n'
    'read -r _\n'
)


def _desktop_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`")
    return f'"{escaped}"'


def _read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return ""


def find_local_preview(dot_id: str) -> str | None:
    """Devuelve /previews/<id>.<ext> si el usuario colocó una captura local."""
    if not dot_id or not PREVIEWS_DIR.is_dir():
        return None
    for ext in (".webp", ".png", ".jpg", ".jpeg", ".svg"):
        name = f"{dot_id}{ext}".lower()
        if not SAFE_PREVIEW_NAME_RE.match(name):
            continue
        candidate = (PREVIEWS_DIR / name).resolve()
        if candidate.parent == PREVIEWS_DIR.resolve() and candidate.is_file():
            return f"/previews/{name}"
    return None


def find_local_gallery(dot_id: str) -> list[dict]:
    """Detecta capturas locales adicionales con patrón <id>-2.png, <id>_3.webp, etc."""
    if not dot_id or not PREVIEWS_DIR.is_dir():
        return []
    found: list[dict] = []
    prefix_re = re.compile(rf"^{re.escape(dot_id.lower())}(?:[-_][0-9a-z]+)?\.(webp|png|jpg|jpeg|svg)$")
    for entry in sorted(PREVIEWS_DIR.iterdir()):
        if not entry.is_file():
            continue
        name = entry.name.lower()
        if not SAFE_PREVIEW_NAME_RE.match(name) or not prefix_re.match(name):
            continue
        if entry.resolve().parent != PREVIEWS_DIR.resolve():
            continue
        label = "Captura local" if entry.stem.lower() == dot_id.lower() else f"Local · {entry.stem[len(dot_id)+1:]}"
        found.append({"url": f"/previews/{name}", "label": label, "local": True})
    return found


def load_dotfiles() -> list[dict]:
    if not DOTFILES_PATH.is_file():
        return []
    with DOTFILES_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        return []
    enriched = []
    for item in data:
        if not isinstance(item, dict):
            continue
        dot = dict(item)
        dot_id = str(dot.get("id", ""))
        dot["local_preview"] = find_local_preview(dot_id)
        dot["local_gallery"] = find_local_gallery(dot_id)
        enriched.append(dot)
    return enriched


def detect_gpu() -> dict:
    lines: list[str] = []
    if shutil.which("lspci"):
        try:
            proc = subprocess.run(
                ["lspci"], capture_output=True, text=True, timeout=5, check=False
            )
            lines = [
                ln.split(": ", 1)[-1].strip()
                for ln in proc.stdout.splitlines()
                if any(tag in ln for tag in ("VGA compatible controller", "3D controller", "Display controller"))
            ]
        except OSError:
            pass
    joined = " | ".join(lines).lower()
    has_nvidia = "nvidia" in joined
    has_amd = "amd" in joined or "radeon" in joined
    has_intel = "intel" in joined
    is_hybrid = (int(has_nvidia) + int(has_amd) + int(has_intel) >= 2) or len(lines) >= 2

    if Path("/sys/module/nvidia").is_dir():
        nvidia_driver = "nvidia"
    elif Path("/sys/module/nouveau").is_dir():
        nvidia_driver = "nouveau"
    else:
        nvidia_driver = "none"

    if Path("/sys/module/amdgpu").is_dir():
        amd_driver = "amdgpu"
    elif Path("/sys/module/radeon").is_dir():
        amd_driver = "radeon"
    else:
        amd_driver = "none"

    nv_modeset = _read_text_safe(Path("/sys/module/nvidia_drm/parameters/modeset")) or None
    nvidia_legacy_hint = bool(has_nvidia and NVIDIA_LEGACY_RE.search(joined))

    return {
        "devices": lines,
        "has_nvidia": has_nvidia,
        "has_amd": has_amd,
        "has_intel": has_intel,
        "is_hybrid": is_hybrid,
        "nvidia_driver": nvidia_driver,
        "nvidia_drm_modeset": nv_modeset,
        "nvidia_legacy_hint": nvidia_legacy_hint,
        "amd_driver": amd_driver,
    }


def detect_cpu_level() -> str:
    ld_so = Path("/lib64/ld-linux-x86-64.so.2")
    if ld_so.exists():
        try:
            proc = subprocess.run(
                [str(ld_so), "--help"], capture_output=True, text=True, timeout=4, check=False
            )
            out = proc.stdout + proc.stderr
            for lvl in ("x86-64-v4", "x86-64-v3", "x86-64-v2"):
                if f"{lvl} (supported, searched)" in out:
                    return lvl
        except OSError:
            pass
    return "x86-64"


def detect_cpu() -> dict:
    info = _read_text_safe(Path("/proc/cpuinfo"))
    model = ""
    vendor_raw = ""
    for line in info.splitlines():
        if not model and line.startswith("model name"):
            model = line.split(":", 1)[-1].strip()
        elif not vendor_raw and line.startswith("vendor_id"):
            vendor_raw = line.split(":", 1)[-1].strip().lower()
        if model and vendor_raw:
            break
    vendor = "amd" if "amd" in vendor_raw or "amd" in model.lower() else ("intel" if "intel" in vendor_raw or "intel" in model.lower() else "other")
    scaling_driver = _read_text_safe(Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_driver")) or "N/D"
    return {
        "model": model or "CPU desconocida",
        "vendor": vendor,
        "threads": os.cpu_count() or 1,
        "level": detect_cpu_level(),
        "scaling_driver": scaling_driver,
    }


def detect_ram() -> dict:
    meminfo = _read_text_safe(Path("/proc/meminfo"))
    total_kb = 0
    for line in meminfo.splitlines():
        if line.startswith("MemTotal:"):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                total_kb = int(parts[1])
            break
    total_gb = round(total_kb / 1048576, 1) if total_kb else 0.0
    if total_gb < 7.0:
        tier = "low"
    elif total_gb < 14.5:
        tier = "mid"
    elif total_gb < 28.0:
        tier = "high"
    else:
        tier = "ultra"
    swaps = _read_text_safe(Path("/proc/swaps"))
    zram_active = "zram" in swaps.lower()
    return {
        "total_gb": total_gb,
        "tier": tier,
        "zram_active": zram_active,
    }


def detect_storage() -> dict:
    sys_block = Path("/sys/block")
    disks: list[dict] = []
    if sys_block.is_dir():
        for entry in sorted(sys_block.iterdir()):
            name = entry.name
            if re.match(r"^(loop|ram|zram|sr|dm-|md)", name):
                continue
            sched_raw = _read_text_safe(entry / "queue" / "scheduler")
            rot = _read_text_safe(entry / "queue" / "rotational")
            rem = _read_text_safe(entry / "removable")
            if not sched_raw and not rot:
                continue
            match = re.search(r"\[([^\]]+)\]", sched_raw)
            active_sched = match.group(1) if match else (sched_raw or "N/D")
            if name.startswith("nvme"):
                kind = "nvme"
            elif rot == "1":
                kind = "hdd"
            else:
                kind = "ssd"
            disks.append({
                "name": name,
                "kind": kind,
                "scheduler": active_sched,
                "removable": rem == "1",
            })
    internal = [d for d in disks if not d["removable"]] or disks
    return {
        "disks": internal,
        "has_nvme": any(d["kind"] == "nvme" for d in internal),
        "has_ssd": any(d["kind"] == "ssd" for d in internal),
        "has_hdd": any(d["kind"] == "hdd" for d in internal),
    }


def detect_chassis_and_vm(gpu: dict) -> dict:
    dmi_vendor = _read_text_safe(Path("/sys/class/dmi/id/sys_vendor")).lower()
    dmi_product = _read_text_safe(Path("/sys/class/dmi/id/product_name")).lower()
    chassis_type = _read_text_safe(Path("/sys/class/dmi/id/chassis_type"))
    vm_markers = ("vmware", "virtualbox", "qemu", "kvm", "bochs", "virtio", "qxl", "hyper-v", "xen", "parallels", "innotek")
    haystack = " ".join([dmi_vendor, dmi_product] + [d.lower() for d in gpu.get("devices", [])])
    is_vm = any(m in haystack for m in vm_markers)

    has_battery = False
    ps_dir = Path("/sys/class/power_supply")
    if ps_dir.is_dir():
        has_battery = any(p.name.startswith("BAT") for p in ps_dir.iterdir())
    laptop_types = {"8", "9", "10", "11", "14", "30", "31", "32"}
    is_laptop = (not is_vm) and (has_battery or chassis_type in laptop_types)

    if is_vm:
        form_factor = "vm"
    elif is_laptop:
        form_factor = "laptop"
    else:
        form_factor = "desktop"

    return {
        "is_vm": is_vm,
        "is_laptop": is_laptop,
        "form_factor": form_factor,
    }


def detect_displays() -> dict:
    drm_dir = Path("/sys/class/drm")
    connected: list[dict] = []
    if drm_dir.is_dir():
        for entry in sorted(drm_dir.iterdir()):
            if not re.match(r"^card\d+-", entry.name):
                continue
            status = _read_text_safe(entry / "status")
            if status != "connected":
                continue
            modes_txt = _read_text_safe(entry / "modes")
            first_mode = modes_txt.splitlines()[0].strip() if modes_txt else ""
            w = h = 0
            m = re.match(r"^(\d+)x(\d+)", first_mode)
            if m:
                w, h = int(m.group(1)), int(m.group(2))
            connected.append({
                "connector": entry.name,
                "width": w,
                "height": h,
                "mode": f"{w}x{h}" if w and h else "desconocida",
            })
    max_w = max((d["width"] for d in connected), default=0)
    max_h = max((d["height"] for d in connected), default=0)
    ratio = (max_w / max_h) if (max_w and max_h) else 0.0
    return {
        "count": len(connected),
        "connected": connected,
        "max_width": max_w,
        "max_height": max_h,
        "is_ultrawide": ratio >= 2.1,
        "is_hidpi": max_w >= 2560,
        "is_small_screen": bool(max_w and max_h and max_w <= 1600 and max_h <= 900),
    }


def detect_root_fs() -> str:
    mounts = _read_text_safe(Path("/proc/mounts"))
    for line in mounts.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1] == "/":
            return parts[2]
    return "desconocido"


def detect_kernel_flavor(release: str) -> str:
    rel = release.lower()
    for tag in ("cachyos", "zen", "lts", "hardened", "rt"):
        if tag in rel:
            return tag
    return "linux"


def detect_kernel_status(cpu_level: str) -> dict:
    def _sysctl(key: str) -> str:
        p = Path("/proc/sys") / key.replace(".", "/")
        val = _read_text_safe(p)
        return val if val else "N/D"

    release = os.uname().release
    return {
        "release": release,
        "flavor": detect_kernel_flavor(release),
        "cpu_level": cpu_level,
        "swappiness": _sysctl("vm.swappiness"),
        "dirty_bytes": _sysctl("vm.dirty_bytes"),
        "laptop_mode": _sysctl("vm.laptop_mode"),
        "max_map_count": _sysctl("vm.max_map_count"),
        "split_lock_mitigate": _sysctl("kernel.split_lock_mitigate"),
        "tcp_cc": _sysctl("net.ipv4.tcp_congestion_control"),
        "qdisc": _sysctl("net.core.default_qdisc"),
        "base_applied": Path("/etc/sysctl.d/99-rakxol-desktop.conf").is_file(),
        "kernel_script_exists": KERNEL_SCRIPT.is_file(),
    }


def detect_aur_helper() -> str | None:
    for helper in ("paru", "yay"):
        if shutil.which(helper):
            return helper
    return None


def detect_system() -> dict:
    gpu = detect_gpu()
    cpu = detect_cpu()
    ram = detect_ram()
    storage = detect_storage()
    chassis = detect_chassis_and_vm(gpu)
    displays = detect_displays()
    root_fs = detect_root_fs()
    kernel = detect_kernel_status(cpu["level"])
    return {
        "gpu": gpu,
        "cpu": cpu,
        "ram": ram,
        "storage": storage,
        "chassis": chassis,
        "displays": displays,
        "root_fs": root_fs,
        "kernel": kernel,
        "session_type": (os.environ.get("XDG_SESSION_TYPE") or "desconocida").lower(),
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP") or "desconocido",
        "in_hyprland": bool(os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")),
        "in_niri": bool(os.environ.get("NIRI_SOCKET")),
        "snapper_ready": shutil.which("snapper") is not None and Path("/etc/snapper/configs/root").is_file(),
        "aur_helper": detect_aur_helper(),
        "autostart_enabled": AUTOSTART_FILE.is_file(),
        "install_script_exists": INSTALL_SCRIPT.is_file(),
        "previews_dir_exists": PREVIEWS_DIR.is_dir(),
    }


def build_hardware_advice(sys_info: dict, dotfiles: list[dict]) -> dict:
    """Genera consejos y clasificación de compatibilidad según el hardware detectado."""
    gpu = sys_info["gpu"]
    cpu = sys_info["cpu"]
    ram = sys_info["ram"]
    storage = sys_info["storage"]
    chassis = sys_info["chassis"]
    displays = sys_info["displays"]
    root_fs = sys_info["root_fs"]
    kernel = sys_info["kernel"]
    session_type = sys_info["session_type"]

    is_vm = chassis["is_vm"]
    is_laptop = chassis["is_laptop"]
    cpu_modern = cpu["level"] in ("x86-64-v3", "x86-64-v4")
    low_ram = ram["tier"] == "low"
    tight_ram = ram["total_gb"] > 0 and ram["total_gb"] <= 9.0
    nv_legacy = gpu["nvidia_legacy_hint"] or (gpu["has_nvidia"] and gpu["nvidia_driver"] == "nouveau")
    nv_prop = gpu["has_nvidia"] and not nv_legacy
    old_radeon = gpu["has_amd"] and gpu["amd_driver"] == "radeon"

    # Perfil resumen del equipo
    if is_vm:
        profile_label = "Máquina virtual"
    elif nv_legacy or low_ram or (not cpu_modern and ram["total_gb"] <= 12.0):
        profile_label = "Equipo ligero / hardware antiguo"
    elif is_laptop and gpu["is_hybrid"]:
        profile_label = "Portátil con GPU híbrida"
    elif is_laptop:
        profile_label = "Portátil"
    elif cpu_modern and ram["tier"] in ("high", "ultra"):
        profile_label = "Escritorio moderno"
    else:
        profile_label = "Escritorio estándar"

    # === 1. Consejos globales para Dotfiles ===
    dotfile_advice: list[dict] = []
    if is_vm:
        dotfile_advice.append({
            "severity": "warn",
            "title": "Entorno virtualizado detectado",
            "detail": "Las animaciones Wayland, Quickshell y fondos en video suelen rendir mal sin aceleración 3D. Prioriza gh0stzk (X11) cambiando el backend de Picom de glx a xrender.",
        })
    elif nv_legacy:
        dotfile_advice.append({
            "severity": "warn",
            "title": "GPU NVIDIA antigua o driver nouveau",
            "detail": "En GPUs NVIDIA de generaciones anteriores (o con nouveau), X11 suele dar mucha mejor estabilidad que Wayland. Empieza con gh0stzk (BSPWM) antes de probar Hyprland o Niri.",
        })
    elif nv_prop:
        ms_note = (
            "nvidia_drm.modeset=Y ya está activo."
            if gpu["nvidia_drm_modeset"] == "Y"
            else "Activa nvidia_drm.modeset=1 en los parámetros de Limine antes de usar Wayland."
        )
        dotfile_advice.append({
            "severity": "warn",
            "title": "GPU NVIDIA detectada con Wayland",
            "detail": f"{ms_note} Evita elegir Sway en Serpantinum o Dux Shell; usa Hyprland o Niri (y revisa nvidia-utils/ENVariables según el dotfile).",
        })
    elif old_radeon:
        dotfile_advice.append({
            "severity": "warn",
            "title": "Driver AMD radeon clásico activo",
            "detail": "Tu gráfica usa el driver 'radeon' en vez de 'amdgpu'. Verifica soporte Vulkan antes de usar shells con blur/shaders; gh0stzk (X11) es el respaldo más fluido.",
        })
    elif gpu["has_amd"] or gpu["has_intel"]:
        dotfile_advice.append({
            "severity": "ok",
            "title": "Gráficos libres listos para Wayland",
            "detail": "Los drivers de AMD/Intel funcionan de fábrica en Hyprland, Niri y KDE Plasma 6 Wayland sin variables extra.",
        })

    if gpu["is_hybrid"]:
        dotfile_advice.append({
            "severity": "info",
            "title": "Gráficos híbridos (iGPU + dGPU)",
            "detail": "En Hyprland o Niri, revisa el orden de GPUs (AQ_DRM_DEVICES) para que el shell use la integrada en batería y no despierte la dedicada sin necesidad.",
        })

    if low_ram:
        dotfile_advice.append({
            "severity": "warn",
            "title": f"RAM limitada ({ram['total_gb']} GiB)",
            "detail": "Prioriza gh0stzk (<600 MB RAM) o shells modulares ligeros (dux-shell en Niri). Evita fondos en video (mpvpaper) y múltiples paneles simultáneos.",
        })
    elif tight_ram:
        dotfile_advice.append({
            "severity": "info",
            "title": f"RAM ajustada ({ram['total_gb']} GiB)",
            "detail": "Todos los dotfiles corren bien, pero activa ZRAM y modera blur/fondos en video si abres navegador + juegos al mismo tiempo.",
        })

    if is_laptop:
        dotfile_advice.append({
            "severity": "info",
            "title": "Consejo para batería en portátil",
            "detail": "Los fondos en video (ML4W LightCrimson / mpvpaper) y shaders pesados elevan el consumo. Desactívalos o usa modo ahorro cuando estés desconectado.",
        })

    if displays["max_width"] and displays["max_height"]:
        res_txt = f"{displays['max_width']}×{displays['max_height']}"
        if displays["is_ultrawide"]:
            dotfile_advice.append({
                "severity": "info",
                "title": f"Monitor ultrawide ({res_txt})",
                "detail": "Los tiling WMs (Niri, Hyprland, BSPWM) aprovechan muy bien el formato panorámico; en Niri ajusta el ancho de columna por defecto y en gh0stzk revisa DPI/barra.",
            })
        elif displays["is_small_screen"]:
            dotfile_advice.append({
                "severity": "info",
                "title": f"Pantalla compacta ({res_txt})",
                "detail": "gh0stzk viene pensado para 1600×900 @ 96 DPI. En cambio, KooL's Hyprland-Dots viene ajustado para 1440p sin escalado: reduce tamaños de fuente o márgenes.",
            })
        if displays["count"] >= 2:
            dotfile_advice.append({
                "severity": "info",
                "title": f"{displays['count']} monitores detectados",
                "detail": "En shells puros como Serpantinum tú defines los monitores; CyberArch-Shell incluye editor HUD multi-monitor y gh0stzk autodetecta hasta 4.",
            })

    # === 2. Clasificación por tarjeta (dotfile_fits) ===
    dotfile_fits: dict[str, dict] = {}
    for d in dotfiles:
        dot_id = str(d.get("id", ""))
        protocol = d.get("protocol", "Wayland")
        tips: list[str] = []
        level = "recommended"

        if is_vm:
            if dot_id == "gh0stzk":
                level = "recommended"
                tips.append("Mejor opción en VM: cambia el backend de Picom de glx a xrender.")
            else:
                level = "caution"
                tips.append("En VM sin aceleración 3D Wayland/shaders pueden fallar o ir lentos.")
        elif nv_legacy:
            if dot_id == "gh0stzk":
                level = "recommended"
                tips.append("La ruta más estable para NVIDIA antigua / nouveau bajo X11.")
            else:
                level = "caution"
                tips.append("Wayland con NVIDIA antigua/nouveau suele presentar parpadeos o falta de aceleración.")
        else:
            # Hardware moderno / estándar
            if protocol == "X11" and dot_id == "gh0stzk":
                if low_ram or old_radeon:
                    level = "recommended"
                    tips.append("Ideal por su consumo bajo (<600 MB RAM) y backend X11.")
                else:
                    level = "ok"
                    tips.append("Excelente respaldo ultraligero en X11 si un driver Wayland falla.")
            elif dot_id in ("dux-shell", "inir", "caelestia-kde", "end-4", "serpantinum", "ml4w-lightcrimson"):
                if low_ram:
                    level = "adjust" if dot_id in ("dux-shell", "serpantinum") else "caution"
                    tips.append("Con <7 GiB de RAM, desactiva blur y widgets/fondos pesados.")
                elif old_radeon:
                    level = "adjust"
                    tips.append("Usa 'radeon' clásico: verifica soporte OpenGL/Vulkan en tu GPU.")
                else:
                    level = "recommended" if dot_id in ("dux-shell", "inir", "caelestia-kde", "end-4") else "ok"
            elif dot_id in ("jakoolit", "cyberarch-shell"):
                level = "caution" if low_ram else "ok"

            # Tips específicos por hardware + dotfile
            if dot_id == "caelestia-kde":
                if session_type != "wayland":
                    level = "caution"
                    tips.append("Cambia a sesión Wayland en Plasma 6 antes de instalar.")
                elif not low_ram and not nv_prop:
                    tips.append("Conserva KWin y las apps de Plasma; ideal para empezar sin cambiar de escritorio.")
                if nv_prop:
                    level = "adjust" if level == "recommended" else level
                    tips.append("Verifica Qt 6.9+ y Plasma 6 Wayland con nvidia_drm.modeset=1.")
            elif dot_id == "dux-shell":
                if nv_prop:
                    tips.append("Usa Niri o Hyprland; evita Sway con driver propietario NVIDIA.")
                else:
                    tips.append("Paquete en repo extra + licencia MIT: la opción más limpia.")
            elif dot_id == "serpantinum":
                if nv_prop:
                    level = "adjust" if level == "recommended" else level
                    tips.append("Al instalar, elige Hyprland o Niri (evita Sway con NVIDIA propietario).")
                if displays["count"] >= 2:
                    tips.append("Es un shell: configura tus monitores y atajos manualmente.")
            elif dot_id == "ml4w-lightcrimson":
                if is_laptop or low_ram or tight_ram:
                    level = "adjust" if level != "caution" else level
                    tips.append("Desactiva fondos en video (mpvpaper) en batería o con poca RAM.")
                if nv_prop:
                    tips.append("Instala nvidia-utils si quieres ver estadísticas de GPU en Settings.")
            elif dot_id == "jakoolit":
                if nv_prop:
                    tips.append("Ajusta ~/.config/hypr/UserConfigs/ENVariables.conf para NVIDIA.")
                if displays["max_width"] and displays["max_width"] < 2200:
                    level = "adjust" if level == "recommended" else level
                    tips.append("Viene para 1440p sin escalado: ajusta fuente/monitor en tu pantalla.")
                elif displays["is_ultrawide"]:
                    tips.append("Buen ajuste base para 1440p de alto; revisa la línea monitor= para ultrawide.")
            elif dot_id == "gh0stzk":
                if displays["max_width"] > 1600:
                    tips.append("Pensado para 1600×900 @ 96 DPI: ajusta DPI/barra para tu resolución.")
                elif displays["is_small_screen"]:
                    tips.append("Encaja directo con pantallas ≤1600×900 @ 96 DPI.")
            elif dot_id == "cyberarch-shell":
                if displays["count"] >= 2:
                    tips.append("Incluye editor HUD multi-monitor; útil con tus pantallas.")
                if tight_ram or low_ram:
                    tips.append("Exige Hyprland ≥ 0.56 y shaders pesados; vigila el uso de RAM/VRAM.")
            elif dot_id == "inir":
                if displays["is_ultrawide"]:
                    tips.append("Niri + familias intercambiables se aprovechan muy bien en ultrawide.")
                if tight_ram:
                    tips.append("Prueba primero las familias más simples si abres varias apps pesadas.")
            elif dot_id == "ryoku":
                if is_vm:
                    level = "caution"
                    tips.append("En VM sin aceleración 3D los shells Wayland de Ryoku pueden ir lentos.")
                elif low_ram:
                    level = "adjust"
                    tips.append("Con poca RAM, usa solo un subshell activo y vigila daemons en segundo plano.")
                else:
                    level = "ok"
                    tips.append("Soporta Hyprland y Niri con rollback propio; usa --dry-run antes de instalar.")

        label_map = {
            "recommended": "Recomendado",
            "ok": "Buena opción",
            "adjust": "Con ajustes",
            "caution": "Precaución",
        }
        dotfile_fits[dot_id] = {
            "level": level,
            "label": label_map.get(level, "Evaluar"),
            "tips": tips,
        }

    # === 3. Consejos y recomendación para Kernels Optimizados ===
    kernel_advice: list[dict] = []
    boot_params: list[str] = ["nowatchdog"]

    if is_vm:
        recommended_kernel = "linux-lts"
        recommended_profile = "lowram" if low_ram else "modern"
        kernel_advice.append({
            "severity": "info",
            "title": "Máquina virtual: prioriza estabilidad",
            "detail": "linux-lts o linux oficial dan la mejor compatibilidad con guest tools/virtio. No vale la pena compilar o instalar repos CachyOS dentro de una VM.",
        })
    elif nv_legacy:
        recommended_kernel = "linux-lts"
        recommended_profile = "lowram" if low_ram else ("laptop" if is_laptop else "modern")
        kernel_advice.append({
            "severity": "warn",
            "title": "NVIDIA antigua detectada: quédate en linux-lts",
            "detail": "Los kernels muy recientes suelen romper drivers NVIDIA legacy sin parches. Mantén linux-lts (o linux estándar con nouveau) y evita kernels experimentales.",
        })
    elif cpu_modern:
        recommended_kernel = "linux-cachyos (opcional) o linux-zen"
        recommended_profile = "laptop" if is_laptop else ("lowram" if low_ram else "modern")
        kernel_advice.append({
            "severity": "ok",
            "title": f"CPU compatible con {cpu['level']}",
            "detail": "Tu equipo sí aprovecha los repositorios compilados de CachyOS (x86-64-v3/v4 + LTO) y linux-cachyos (BORE/EEVDF + sched-ext). Como alternativa 100 % oficial usa linux-zen + linux-lts de respaldo.",
        })
    else:
        recommended_kernel = "linux-zen o linux-lts"
        recommended_profile = "lowram" if low_ram else ("laptop" if is_laptop else "modern")
        kernel_advice.append({
            "severity": "warn",
            "title": f"CPU {cpu['level']}: NO instalar repos CachyOS v3/v4",
            "detail": "Los binarios x86-64-v3/v4 no arrancan en CPUs anteriores. Usa linux-zen (interactividad) o linux-lts (máxima estabilidad) desde los repos oficiales de Arch.",
        })

    # Vendor CPU / P-State
    if cpu["vendor"] == "amd":
        if "amd-pstate" in cpu["scaling_driver"]:
            kernel_advice.append({
                "severity": "ok",
                "title": f"AMD P-State activo ({cpu['scaling_driver']})",
                "detail": "Buen escalado de frecuencias y eficiencia en Ryzen recientes.",
            })
        elif not is_vm:
            boot_params.append("amd_pstate=active")
            kernel_advice.append({
                "severity": "info",
                "title": f"Driver de CPU actual: {cpu['scaling_driver']}",
                "detail": "Si es un Ryzen Zen 2 o más reciente, añadir amd_pstate=active en Limine mejora latencia y eficiencia. En CPUs AMD antiguas deja acpi-cpufreq.",
            })
    elif cpu["vendor"] == "intel" and not is_vm:
        kernel_advice.append({
            "severity": "info",
            "title": f"CPU Intel ({cpu['scaling_driver']})",
            "detail": "En procesadores híbridos (P-cores + E-cores), linux-zen o linux-cachyos manejan mejor la asignación de hilos en escritorio y gaming.",
        })

    # GPU + headers DKMS
    if nv_prop:
        boot_params.append("nvidia_drm.modeset=1")
        kernel_advice.append({
            "severity": "warn",
            "title": "NVIDIA: instala headers y DKMS antes de cambiar kernel",
            "detail": "Para linux-zen, linux-cachyos o linux-lts asegúrate de tener sus paquetes *-headers y nvidia-dkms (o nvidia-open-dkms en GPUs compatibles) para no perder video al actualizar.",
        })
    elif gpu["has_amd"] and gpu["amd_driver"] == "amdgpu":
        kernel_advice.append({
            "severity": "ok",
            "title": "AMD amdgpu en kernel principal",
            "detail": "No necesitas DKMS: solo Mesa/vulkan-radeon. El ajuste vm.max_map_count y split_lock_mitigate=0 ya deja listo Proton/Lutris/GOverlay.",
        })

    # RAM & ZRAM
    if low_ram:
        kernel_advice.append({
            "severity": "warn",
            "title": f"Perfil Ligero recomendado ({ram['total_gb']} GiB RAM)",
            "detail": "Usa el perfil 'lowram' (swappiness=150, ZRAM zstd hasta 100 % de RAM y dirty_bytes=64 MB) para evitar bloqueos cuando falte memoria física.",
        })
    elif not ram["zram_active"]:
        kernel_advice.append({
            "severity": "info",
            "title": "ZRAM aún no está activo",
            "detail": "Aplicar cualquiera de los perfiles activa ZRAM con compresión zstd para mejorar multitarea y evitar tirones.",
        })

    # Storage schedulers
    if storage["has_nvme"]:
        nvme_bad = [d for d in storage["disks"] if d["kind"] == "nvme" and d["scheduler"] != "none"]
        if nvme_bad:
            kernel_advice.append({
                "severity": "info",
                "title": "Ajuste pendiente en NVMe",
                "detail": f"Se detectó {', '.join(d['name'] for d in nvme_bad)} sin scheduler 'none'. Al aplicar un perfil se fija 'none' para mínima latencia.",
            })
        else:
            kernel_advice.append({
                "severity": "ok",
                "title": "NVMe configurado correctamente",
                "detail": "El planificador 'none' ya está activo en tu unidad NVMe.",
            })
    if storage["has_hdd"]:
        kernel_advice.append({
            "severity": "info",
            "title": "HDD mecánico detectado",
            "detail": "La regla udev asigna el planificador 'bfq' al disco mecánico para evitar que copias o actualizaciones congelen el escritorio.",
        })
    if storage["has_ssd"] and not storage["has_nvme"]:
        kernel_advice.append({
            "severity": "info",
            "title": "SSD SATA detectado",
            "detail": "La regla udev asigna 'mq-deadline', buen equilibrio entre fluidez y latencia en SATA.",
        })

    # Laptop battery
    if is_laptop:
        kernel_advice.append({
            "severity": "info",
            "title": "Optimización de batería en portátil",
            "detail": "Usa el perfil 'laptop' (dirty_writeback_centisecs=1500, laptop_mode=5, nmi_watchdog=0). Usa solo un gestor de energía (power-profiles-daemon o tuned-ppd o tlp, nunca juntos).",
        })

    # Root FS rollback
    if root_fs == "btrfs":
        kernel_advice.append({
            "severity": "ok",
            "title": "Sistema raíz en Btrfs",
            "detail": "Si Snapper + Limine están configurados, podrás volver atrás desde el menú de arranque si un kernel nuevo falla.",
        })
    else:
        kernel_advice.append({
            "severity": "warn",
            "title": f"Sistema raíz en {root_fs} (sin snapshots Btrfs)",
            "detail": "Antes de probar otro kernel, conserva linux-lts instalado y visible en el menú de arranque como respaldo manual.",
        })

    return {
        "profile_label": profile_label,
        "recommended_kernel": recommended_kernel,
        "recommended_profile": recommended_profile,
        "cachy_eligible": bool(cpu_modern and not is_vm and not nv_legacy),
        "boot_params": boot_params,
        "dotfile_advice": dotfile_advice,
        "dotfile_fits": dotfile_fits,
        "kernel_advice": kernel_advice,
    }


def list_backups() -> list[dict]:
    if not BACKUP_ROOT.is_dir():
        return []
    out = []
    for entry in sorted(BACKUP_ROOT.iterdir(), reverse=True):
        manifest = entry / "manifest.txt"
        if not entry.is_dir() or not manifest.is_file():
            continue
        items = [ln for ln in manifest.read_text(encoding="utf-8", errors="ignore").splitlines() if ln]
        out.append({
            "name": entry.name,
            "existed_count": sum(1 for ln in items if ln.startswith("EXISTED:")),
            "absent_count": sum(1 for ln in items if ln.startswith("ABSENT:")),
        })
    return out


def spawn_in_terminal(title: str, argv: list[str]) -> tuple[bool, str]:
    candidates = [
        ("konsole", ["konsole", "-e"]),
        ("kitty", ["kitty", "--title", title]),
        ("alacritty", ["alacritty", "--title", title, "-e"]),
        ("ghostty", ["ghostty", "-e"]),
        ("xfce4-terminal", ["xfce4-terminal", "--title", title, "-x"]),
        ("xterm", ["xterm", "-title", title, "-e"]),
    ]
    for bin_name, prefix in candidates:
        if shutil.which(bin_name):
            cmd = prefix + ["bash", "-c", TERMINAL_WRAPPER, "_"] + argv
            subprocess.Popen(cmd, start_new_session=True)
            return True, f"Abierto en {bin_name}."
    return False, "No se encontró un emulador de terminal compatible (konsole/kitty/alacritty/ghostty/xterm)."


def set_autostart(enabled: bool) -> bool:
    if enabled:
        AUTOSTART_FILE.parent.mkdir(parents=True, exist_ok=True)
        exec_cmd = f"{_desktop_quote(sys.executable)} {_desktop_quote(str(APP_DIR / 'welcome_app.py'))}"
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Bienvenida de Dotfiles\n"
            "Comment=Selector interactivo de aplicaciones, dotfiles y respaldos\n"
            f"Exec={exec_cmd}\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        AUTOSTART_FILE.write_text(content, encoding="utf-8")
    else:
        AUTOSTART_FILE.unlink(missing_ok=True)
    return AUTOSTART_FILE.is_file()


class WelcomeHandler(BaseHTTPRequestHandler):
    server_version = "WelcomeApp/1.3"

    def log_message(self, format: str, *args) -> None:
        return

    def _valid_host(self) -> bool:
        port = self.server.server_port
        host = (self.headers.get("Host") or "").lower()
        return host in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _serve_preview(self, filename: str) -> None:
        if not PREVIEWS_DIR.is_dir():
            self._send_json(404, {"error": "Sin carpeta web/previews."})
            return
        decoded = unquote(filename).lower()
        if not SAFE_PREVIEW_NAME_RE.match(decoded):
            self._send_json(400, {"error": "Nombre de miniatura inválido."})
            return
        target = (PREVIEWS_DIR / decoded).resolve()
        if target.parent != PREVIEWS_DIR.resolve() or not target.is_file():
            self._send_json(404, {"error": "Miniatura no encontrada."})
            return
        mime = PREVIEW_EXTS.get(target.suffix.lower())
        if not mime:
            self._send_json(403, {"error": "Extensión no permitida."})
            return
        raw = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if target.suffix.lower() == ".svg":
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length < 0 or length > MAX_BODY_BYTES:
            return None
        raw = self.rfile.read(length) if length else b"{}"
        try:
            obj = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return obj if isinstance(obj, dict) else None

    def _authorized(self) -> bool:
        sent = self.headers.get("X-Session-Token") or ""
        return secrets.compare_digest(sent, SESSION_TOKEN)

    def do_GET(self) -> None:
        if not self._valid_host():
            self._send_json(403, {"error": "Host no permitido."})
            return

        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            index_file = WEB_DIR / "index.html"
            if not index_file.is_file():
                self._send_json(500, {"error": "Falta web/index.html."})
                return
            html = index_file.read_text(encoding="utf-8").replace("__SESSION_TOKEN__", SESSION_TOKEN)
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return

        if path.startswith("/previews/"):
            self._serve_preview(path[len("/previews/"):])
            return

        if path == "/api/state":
            if not self._authorized():
                self._send_json(403, {"error": "Token inválido."})
                return
            sys_info = detect_system()
            dotfiles = load_dotfiles()
            advice = build_hardware_advice(sys_info, dotfiles)
            fits = advice.get("dotfile_fits", {})
            for d in dotfiles:
                if d.get("id") in fits:
                    d["hw_fit"] = fits[d["id"]]
            self._send_json(200, {
                "system": sys_info,
                "advice": advice,
                "dotfiles": dotfiles,
                "apps": APPS_CATALOG,
                "backups": list_backups(),
            })
            return

        self._send_json(404, {"error": "No encontrado."})

    def do_POST(self) -> None:
        if not self._valid_host() or not self._authorized():
            self._send_json(403, {"error": "No autorizado."})
            return

        path = urlparse(self.path).path
        body = self._read_json()
        if body is None:
            self._send_json(400, {"error": "JSON inválido."})
            return

        if path == "/api/install-dotfile":
            dot_id = str(body.get("id", ""))
            allowed_ids = {d.get("id") for d in load_dotfiles()}
            if dot_id not in allowed_ids:
                self._send_json(400, {"error": "ID de dotfile desconocido."})
                return
            if not INSTALL_SCRIPT.is_file():
                self._send_json(500, {"error": f"No existe {INSTALL_SCRIPT}."})
                return
            ok, msg = spawn_in_terminal(
                f"Instalar {dot_id}",
                ["bash", str(INSTALL_SCRIPT), "install", dot_id],
            )
            self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
            return

        if path == "/api/kernel-opt":
            mode = str(body.get("mode", ""))
            if mode not in {"apply-base", "apply-laptop", "apply-lowram", "install-cachy", "status"}:
                self._send_json(400, {"error": "Modo de optimización inválido."})
                return
            if not KERNEL_SCRIPT.is_file():
                self._send_json(500, {"error": f"No existe {KERNEL_SCRIPT}."})
                return
            ok, msg = spawn_in_terminal(
                f"Kernel ({mode})",
                ["bash", str(KERNEL_SCRIPT), mode],
            )
            self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
            return

        if path == "/api/restore-backup":
            name = str(body.get("name", ""))
            if not name or "/" in name or "\\" in name or name in (".", ".."):
                self._send_json(400, {"error": "Nombre de respaldo inválido."})
                return
            target = (BACKUP_ROOT / name).resolve()
            if target.parent != BACKUP_ROOT.resolve() or not (target / "manifest.txt").is_file():
                self._send_json(404, {"error": "Respaldo no encontrado."})
                return
            if not INSTALL_SCRIPT.is_file():
                self._send_json(500, {"error": f"No existe {INSTALL_SCRIPT}."})
                return
            ok, msg = spawn_in_terminal(
                f"Restaurar {name}",
                ["bash", str(INSTALL_SCRIPT), "restore", str(target)],
            )
            self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
            return

        if path == "/api/install-apps":
            pkgs = body.get("packages")
            if not isinstance(pkgs, list) or not pkgs:
                self._send_json(400, {"error": "Selecciona al menos un paquete."})
                return
            repo_pkgs = []
            aur_pkgs = []
            for p in pkgs:
                if not isinstance(p, str) or p not in APP_ALLOWLIST:
                    self._send_json(400, {"error": f"Paquete no permitido: {p}"})
                    return
                if APP_ALLOWLIST[p] == "repo":
                    repo_pkgs.append(p)
                else:
                    aur_pkgs.append(p)

            helper = detect_aur_helper()
            if aur_pkgs and not helper:
                self._send_json(
                    400,
                    {"error": f"Seleccionaste paquetes de AUR ({', '.join(aur_pkgs)}), pero no tienes paru ni yay instalado."},
                )
                return

            parts = []
            if repo_pkgs:
                parts.append(f"sudo pacman -S --needed {' '.join(repo_pkgs)}")
            if aur_pkgs:
                parts.append(f"{helper} -S --needed {' '.join(aur_pkgs)}")
            cmd_chain = " && ".join(parts)
            ok, msg = spawn_in_terminal("Instalar aplicaciones", ["bash", "-c", cmd_chain])
            self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
            return

        if path == "/api/toggle-autostart":
            enabled = bool(body.get("enabled", False))
            state = set_autostart(enabled)
            self._send_json(200, {"ok": True, "autostart_enabled": state})
            return

        if path == "/api/shutdown":
            self._send_json(200, {"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return

        self._send_json(404, {"error": "Ruta no encontrada."})


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), WelcomeHandler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Welcome App activa en: {url}")
    print("Pulsa Ctrl+C o usa el botón 'Cerrar app' en la ventana.")

    if "--no-browser" not in sys.argv:
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
