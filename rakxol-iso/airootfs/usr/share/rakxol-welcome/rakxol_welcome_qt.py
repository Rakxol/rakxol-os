#!/usr/bin/env python3
"""Rakxol te da la bienvenida — Aplicación nativa Qt6 (KDE Plasma y XFCE)."""

from __future__ import annotations

import hashlib
import importlib.util
import shlex
import shutil
import sys
import threading
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QByteArray, QObject, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QGuiApplication, QIcon, QPalette, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

APP_DIR = Path(__file__).resolve().parent
BACKEND_PATH = APP_DIR / "welcome_app.py"

spec = importlib.util.spec_from_file_location("rakxol_welcome_backend", BACKEND_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError(f"No se pudo cargar el backend: {BACKEND_PATH}")
backend = importlib.util.module_from_spec(spec)
sys.modules["rakxol_welcome_backend"] = backend
spec.loader.exec_module(backend)

APP_NAME = "Rakxol te da la bienvenida"
DESKTOP_ID = "rakxol-welcome"
PREVIEW_CANDIDATES = (".png", ".webp", ".jpg", ".jpeg", ".svg")
CACHE_DIR = Path.home() / ".cache" / "rakxol-welcome" / "previews"
MAX_IMG_BYTES = 12 * 1024 * 1024

QSS_STYLE = """
QMainWindow, QWidget#root, QWidget#page, QScrollArea, QWidget#scrollContent {
    background-color: #141720;
    color: #e6edf3;
    font-size: 13px;
}
QFrame#sidebar {
    background-color: #10131b;
    border-right: 1px solid #262d3d;
}
QLabel#brandTitle {
    font-size: 16px;
    font-weight: 700;
    color: #89dceb;
}
QLabel#brandSub {
    font-size: 11px;
    color: #93a1b5;
}
QLabel#pageTitle {
    font-size: 21px;
    font-weight: 700;
    color: #f0f4f8;
}
QLabel#sectionTitle {
    font-size: 14px;
    font-weight: 700;
    color: #89dceb;
}
QLabel#muted {
    color: #9aa5b4;
    font-size: 12px;
}
QLabel#previewBox {
    background-color: #0e1118;
    border: 1px solid #2a3245;
    border-radius: 10px;
    color: #9aa5b4;
    padding: 8px;
}
QPushButton#navBtn {
    text-align: left;
    padding: 10px 14px;
    border-radius: 8px;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    background-color: transparent;
    color: #cbd5e1;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#navBtn:hover {
    background-color: #1b2130;
    color: #f0f4f8;
}
QPushButton#navBtn:checked {
    background-color: #213047;
    color: #89dceb;
    border: 1px solid #355070;
    border-left: 3px solid #89dceb;
}
QListWidget#dotList {
    background-color: #181d29;
    border: 1px solid #2a3245;
    border-radius: 8px;
    padding: 4px;
    outline: 0;
}
QListWidget#dotList::item {
    padding: 8px 10px;
    border-radius: 6px;
    color: #dbe3ee;
}
QListWidget#dotList::item:selected {
    background-color: #22324a;
    color: #89dceb;
}
QListWidget#dotList::item:hover:!selected {
    background-color: #1e2536;
}
QFrame#card {
    background-color: #1b202d;
    border: 1px solid #2a3245;
    border-radius: 10px;
}
QFrame#advice_ok {
    background-color: #18231e;
    border: 1px solid #2f5741;
    border-left: 4px solid #a6e3a1;
    border-radius: 8px;
}
QFrame#advice_info {
    background-color: #172130;
    border: 1px solid #2d4666;
    border-left: 4px solid #74c7ec;
    border-radius: 8px;
}
QFrame#advice_warn {
    background-color: #262217;
    border: 1px solid #66552d;
    border-left: 4px solid #f9e2af;
    border-radius: 8px;
}
QFrame#advice_error, QFrame#advice_danger, QFrame#advice_bad {
    background-color: #29191f;
    border: 1px solid #6b3042;
    border-left: 4px solid #f38ba8;
    border-radius: 8px;
}
QPushButton {
    background-color: #252c3d;
    color: #e6edf3;
    border: 1px solid #354059;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #2f384e;
    border-color: #4f648a;
}
QPushButton:pressed {
    background-color: #1f2533;
}
QPushButton:disabled {
    color: #657085;
    background-color: #1a1f2b;
    border-color: #252c3b;
}
QPushButton#primary {
    background-color: #276e85;
    border: 1px solid #49a6bf;
    color: #f4fcff;
}
QPushButton#primary:hover {
    background-color: #2e84a0;
}
QPushButton#danger {
    background-color: #5c2633;
    border: 1px solid #a14459;
    color: #ffeaf0;
}
QPushButton#danger:hover {
    background-color: #743141;
}
QLineEdit, QComboBox, QTextEdit {
    background-color: #10141d;
    color: #e6edf3;
    border: 1px solid #2e374c;
    border-radius: 6px;
    padding: 6px 8px;
}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
    border-color: #89dceb;
}
QComboBox::drop-down {
    border: none;
    padding-right: 6px;
}
QComboBox QAbstractItemView {
    background-color: #1b202d;
    color: #e6edf3;
    selection-background-color: #276e85;
    border: 1px solid #354059;
}
QCheckBox {
    spacing: 8px;
    color: #e6edf3;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #4c5975;
    border-radius: 4px;
    background-color: #10141d;
}
QCheckBox::indicator:checked {
    background-color: #49a6bf;
    border-color: #89dceb;
}
QTableWidget {
    background-color: #181d29;
    alternate-background-color: #1d2332;
    border: 1px solid #2a3245;
    border-radius: 8px;
    gridline-color: #262e40;
}
QHeaderView::section {
    background-color: #202636;
    color: #89dceb;
    padding: 7px;
    border: none;
    border-bottom: 1px solid #313b52;
    font-weight: 700;
}
QScrollBar:vertical {
    background: #141720;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #30394f;
    min-height: 24px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #485678;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QSplitter::handle {
    background-color: #262d3d;
    width: 3px;
}

QWidget {
    color: #e6edf3;
}
QLabel {
    color: #e6edf3;
    background-color: transparent;
}
QFrame#card {
    color: #e6edf3;
}
QTableWidget {
    color: #e6edf3;
}
QTableWidget::item {
    color: #e6edf3;
    padding: 6px;
}
QTableWidget::item:selected {
    background-color: #276e85;
    color: #f4fcff;
}
QDialog, QMessageBox {
    background-color: #1b202d;
    color: #e6edf3;
}
QMessageBox QLabel {
    color: #e6edf3;
    background-color: transparent;
}
QToolTip {
    background-color: #1b202d;
    color: #e6edf3;
    border: 1px solid #354059;
}
"""

FORM_FACTOR_LABELS = {
    "desktop": "Escritorio",
    "laptop": "Portátil",
    "notebook": "Portátil",
    "vm": "Máquina virtual",
    "tablet": "Tablet",
    "handheld": "Consola / Handheld",
}

RAM_TIER_LABELS = {
    "ultra": "Sobrada (alta)",
    "high": "Alta",
    "good": "Adecuada",
    "mid": "Media",
    "low": "Limitada",
    "critical": "Muy limitada",
}

DISK_KIND_LABELS = {
    "nvme": "NVMe",
    "ssd": "SSD",
    "hdd": "HDD",
}


def yes_no(val) -> str:
    return "Sí" if val else "No"


def load_app_icon() -> QIcon:
    for candidate in (
        APP_DIR / "rakxol-welcome.svg",
        Path("/usr/share/icons/hicolor/scalable/apps/rakxol-welcome.svg"),
    ):
        if candidate.is_file():
            ico = QIcon(str(candidate))
            if not ico.isNull():
                return ico
    return QIcon.fromTheme(DESKTOP_ID, QIcon.fromTheme("preferences-system"))


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        child = item.layout()
        if w is not None:
            w.deleteLater()
        elif child is not None:
            clear_layout(child)


def format_value(value) -> str:
    if isinstance(value, bool):
        return yes_no(value)
    if value is None:
        return "—"
    if isinstance(value, (int, float, str)):
        return str(value)
    if isinstance(value, list):
        if not value:
            return "—"
        return "\n".join(format_value(x) for x in value[:8])
    if isinstance(value, dict):
        return "\n".join(
            f"{k}: {format_value(v)}"
            for k, v in value.items()
            if v not in (None, "", [], {})
        )
    return str(value)


def format_cpu(cpu: dict) -> str:
    lines = []
    if cpu.get("model"):
        lines.append(f"Modelo: {cpu['model']}")
    if cpu.get("vendor"):
        lines.append(f"Fabricante: {str(cpu['vendor']).upper()}")
    if cpu.get("threads"):
        extra = f"{cpu['cores']} núcleos / " if cpu.get("cores") else ""
        lines.append(f"Capacidad: {extra}{cpu['threads']} hilos")
    if cpu.get("level"):
        lines.append(f"Nivel x86-64: {cpu['level']}")
    if cpu.get("scaling_driver"):
        lines.append(f"Escalado: {cpu['scaling_driver']}")
    return "\n".join(lines) or format_value(cpu)


def format_gpu(gpu: dict) -> str:
    lines = []
    devices = gpu.get("devices") or []
    for dev in devices:
        lines.append(f"• {dev}")
    vendors = []
    if gpu.get("has_amd"):
        vendors.append(f"AMD ({gpu.get('amd_driver') or 'sin driver'})")
    if gpu.get("has_nvidia"):
        nv = f"NVIDIA ({gpu.get('nvidia_driver') or 'sin driver'})"
        if gpu.get("nvidia_legacy_hint"):
            nv += " [antigua]"
        vendors.append(nv)
    if gpu.get("has_intel"):
        vendors.append("Intel")
    if vendors:
        lines.append("Drivers: " + ", ".join(vendors))
    lines.append(f"Gráficos híbridos: {yes_no(gpu.get('is_hybrid'))}")
    return "\n".join(lines) or format_value(gpu)


def format_ram(ram: dict) -> str:
    lines = []
    if ram.get("total_gb") is not None:
        tier_raw = str(ram.get("tier") or "")
        tier_txt = RAM_TIER_LABELS.get(tier_raw.lower(), tier_raw)
        suffix = f" ({tier_txt})" if tier_txt else ""
        lines.append(f"Total: {ram['total_gb']} GiB{suffix}")
    if ram.get("avail_gb") is not None:
        lines.append(f"Disponible: {ram['avail_gb']} GiB")
    lines.append(f"ZRAM: {'Activa' if ram.get('zram_active') else 'Inactiva'}")
    return "\n".join(lines) or format_value(ram)


def format_storage(st: dict) -> str:
    lines = []
    disks = st.get("disks") or []
    for dk in disks:
        if isinstance(dk, dict):
            name = dk.get("name", "?")
            kind = DISK_KIND_LABELS.get(str(dk.get("kind", "")).lower(), str(dk.get("kind", "")))
            sched = dk.get("scheduler", "—")
            rem = " • extraíble" if dk.get("removable") else ""
            lines.append(f"• {name} — {kind} (planificador: {sched}{rem})")
        else:
            lines.append(f"• {dk}")
    flags = []
    if st.get("has_nvme"):
        flags.append("NVMe")
    if st.get("has_ssd"):
        flags.append("SSD")
    if st.get("has_hdd"):
        flags.append("HDD")
    if flags:
        lines.append("Tipos presentes: " + ", ".join(flags))
    return "\n".join(lines) or format_value(st)


def format_chassis(ch: dict) -> str:
    ff = str(ch.get("form_factor") or "").lower()
    ff_txt = FORM_FACTOR_LABELS.get(ff, ch.get("form_factor") or "Desconocido")
    lines = [
        f"Tipo: {ff_txt}",
        f"Portátil: {yes_no(ch.get('is_laptop'))}",
        f"Máquina virtual: {yes_no(ch.get('is_vm'))}",
    ]
    return "\n".join(lines)


KERNEL_ACTIONS = [
    {
        "mode": "status",
        "title": "Ver estado actual",
        "btn": "Ver estado",
        "desc": (
            "Muestra hardware detectado y valores vigentes del kernel y sysctl "
            "(swappiness, dirty_bytes, laptop_mode, max_map_count, "
            "split_lock_mitigate, nmi_watchdog, congestión TCP y qdisc), "
            "además de los planificadores de disco."
        ),
    },
    {
        "mode": "apply-base",
        "title": "Perfil Base (escritorio moderno)",
        "btn": "Aplicar perfil Base",
        "desc": (
            "Perfil moderno para NVMe, RAM >= 16 GiB y gaming. "
            "Activa tcp_bbr y sch_cake (/etc/modules-load.d/rakxol-net.conf) "
            "y respalda antes los archivos del sistema."
        ),
    },
    {
        "mode": "apply-laptop",
        "title": "Perfil Laptop (ahorro en batería)",
        "btn": "Aplicar perfil Laptop",
        "desc": (
            "Perfil portátil (ahorro en batería + fluidez): swappiness=100, "
            "page-cluster=0, vfs_cache_pressure=50, dirty_bytes=128 MiB, "
            "dirty_background_bytes=32 MiB, dirty_writeback_centisecs=1500, "
            "laptop_mode=5, max_map_count=2147483642, nmi_watchdog=0, "
            "split_lock_mitigate=0, cake y bbr."
        ),
    },
    {
        "mode": "apply-lowram",
        "title": "Perfil RAM limitada",
        "btn": "Aplicar RAM limitada",
        "desc": (
            "Perfil ligero para equipos con RAM < 8 GiB o antiguos. "
            "Ajusta sysctl y ZRAM para priorizar respuesta con poca memoria, "
            "con tcp_bbr y sch_cake."
        ),
    },
    {
        "mode": "install-cachy",
        "title": "Kernel CachyOS (opcional)",
        "btn": "Instalar CachyOS",
        "desc": (
            "Configura los repositorios de CachyOS (x86-64-v3/v4) e instala "
            "linux-cachyos. Solo para CPU modernas no virtualizadas y sin GPU "
            "NVIDIA antigua."
        ),
    },
]


def format_kernel(kinfo: dict, advice: dict) -> str:
    flavor = str(kinfo.get("flavor") or "desconocida")
    rel = str(kinfo.get("release") or "—")
    lvl = str(kinfo.get("cpu_level") or "—")
    rec_k = str(advice.get("recommended_kernel") or "—")
    rec_p = str(advice.get("recommended_profile") or "—")
    swap = kinfo.get("swappiness", "—")
    dirty = kinfo.get("dirty_bytes", "—")
    lmode = kinfo.get("laptop_mode", "—")
    mmap = kinfo.get("max_map_count", "—")
    slock = kinfo.get("split_lock_mitigate", "—")
    tcp = kinfo.get("tcp_cc", "—")
    qdisc = kinfo.get("qdisc", "—")
    base_ok = yes_no(kinfo.get("base_applied"))
    cachy_txt = (
        "Sí (CPU moderna y no virtualizada)"
        if advice.get("cachy_eligible")
        else "No recomendado para este equipo"
    )
    script_ok = "Disponible" if kinfo.get("kernel_script_exists") else "No encontrado en scripts/"
    lines = [
        f"Kernel activo: {rel} ({flavor})  •  Nivel x86-64: {lvl}",
        f"Kernel recomendado: {rec_k}  •  Perfil recomendado: {rec_p}",
        f"Memoria / disco: swappiness={swap}  •  dirty_bytes={dirty}  •  laptop_mode={lmode}",
        f"Juegos: vm.max_map_count={mmap}  •  split_lock_mitigate={slock}",
        f"Red: congestión TCP={tcp}  •  qdisc={qdisc}",
        f"Perfil base aplicado: {base_ok}  •  Script optimize-kernel.sh: {script_ok}",
        f"Elegible para repos CachyOS: {cachy_txt}",
    ]
    return "\n".join(lines)


def make_kernel_action_card(
    title: str,
    desc: str,
    btn_label: str,
    on_click,
    badge: str | None = None,
    badge_color: str = "#89dceb",
    primary: bool = False,
) -> QFrame:
    card = QFrame()
    card.setObjectName("card")
    if primary:
        card.setStyleSheet(f"QFrame#card {{ border-left: 4px solid {badge_color}; }}")
    outer = QHBoxLayout(card)
    outer.setContentsMargins(14, 11, 14, 11)
    outer.setSpacing(14)

    left = QVBoxLayout()
    left.setSpacing(4)
    head = QHBoxLayout()
    head.setSpacing(8)
    lbl_t = QLabel(title)
    lbl_t.setStyleSheet("font-size: 13px; font-weight: 700; color: #f0f4f8;")
    head.addWidget(lbl_t)
    if badge:
        pill = QLabel(badge)
        pill.setStyleSheet(
            f"background-color: #1f2d3d; color: {badge_color}; "
            f"border: 1px solid {badge_color}; border-radius: 9px; "
            "padding: 1px 8px; font-size: 11px; font-weight: 700;"
        )
        head.addWidget(pill)
    head.addStretch(1)
    left.addLayout(head)

    lbl_d = QLabel(desc)
    lbl_d.setWordWrap(True)
    lbl_d.setStyleSheet("color: #cbd5e1; font-size: 12px;")
    left.addWidget(lbl_d)

    btn = QPushButton(btn_label)
    btn.setFixedWidth(185)
    if primary:
        btn.setObjectName("primary")
    btn.clicked.connect(on_click)

    outer.addLayout(left, 1)
    outer.addWidget(btn, 0, Qt.AlignmentFlag.AlignVCenter)
    return card



def format_displays(disp: dict) -> str:
    lines = [f"Conectados: {disp.get('count', 0)}"]
    for mon in disp.get("connected") or []:
        if isinstance(mon, dict):
            conn = mon.get("connector", "?")
            mode = mon.get("mode") or f"{mon.get('width', '?')}x{mon.get('height', '?')}"
            lines.append(f"• {conn} — {mode}")
        else:
            lines.append(f"• {mon}")
    tags = []
    if disp.get("is_ultrawide"):
        tags.append("Ultrawide")
    if disp.get("is_hidpi"):
        tags.append("HiDPI")
    if disp.get("is_small_screen"):
        tags.append("Compacta")
    if tags:
        lines.append("Perfil: " + ", ".join(tags))
    return "\n".join(lines) or format_value(disp)


def make_card(title: str, body_text: str, accent: str | None = None) -> QFrame:
    card = QFrame()
    card.setObjectName("card")
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    if accent:
        card.setStyleSheet(f"QFrame#card {{ border-top: 3px solid {accent}; }}")
    lay = QVBoxLayout(card)
    lay.setContentsMargins(14, 12, 14, 12)
    lay.setSpacing(6)
    lbl_t = QLabel(title)
    lbl_t.setObjectName("sectionTitle")
    if accent:
        lbl_t.setStyleSheet(f"color: {accent}; font-weight: 700; font-size: 13px;")
    lbl_b = QLabel(body_text or "Sin datos")
    lbl_b.setWordWrap(True)
    lbl_b.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    lbl_b.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    lay.addWidget(lbl_t)
    lay.addWidget(lbl_b)
    lay.addStretch(1)
    return card


def make_advice_card(item: dict) -> QFrame:
    sev = str(item.get("severity") or "info").lower()
    if sev not in {"ok", "info", "warn", "error", "danger", "bad"}:
        sev = "info"
    frame = QFrame()
    frame.setObjectName(f"advice_{sev}")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(12, 9, 12, 9)
    lay.setSpacing(3)
    title = QLabel(str(item.get("title") or "Aviso"))
    title.setStyleSheet("font-weight: 700; color: #f0f4f8;")
    title.setWordWrap(True)
    detail = QLabel(str(item.get("detail") or ""))
    detail.setWordWrap(True)
    detail.setStyleSheet("color: #cbd5e1; font-size: 12px;")
    detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    lay.addWidget(title)
    if detail.text():
        lay.addWidget(detail)
    return frame


def set_autostart_native(enabled: bool) -> bool:
    autostart = backend.AUTOSTART_FILE
    if enabled:
        autostart.parent.mkdir(parents=True, exist_ok=True)
        exe = shutil.which("rakxol-welcome")
        if exe:
            exec_cmd = backend._desktop_quote(exe)
        else:
            exec_cmd = (
                f"{backend._desktop_quote(sys.executable)} "
                f"{backend._desktop_quote(str(APP_DIR / 'rakxol_welcome_qt.py'))}"
            )
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Version=1.0\n"
            f"Name={APP_NAME}\n"
            "GenericName=Bienvenida de Rakxol Arch Linux\n"
            "Comment=Selector de dotfiles, aplicaciones, kernel y respaldos\n"
            f"Exec={exec_cmd}\n"
            "Icon=rakxol-welcome\n"
            "Terminal=false\n"
            "Categories=System;Settings;\n"
            "StartupNotify=true\n"
            f"StartupWMClass={DESKTOP_ID}\n"
            "Hidden=false\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        autostart.write_text(content, encoding="utf-8")
    else:
        autostart.unlink(missing_ok=True)
    return is_autostart_enabled()


def is_autostart_enabled() -> bool:
    p = backend.AUTOSTART_FILE
    if not p.is_file():
        return False
    txt = p.read_text(encoding="utf-8", errors="ignore").lower()
    return "hidden=true" not in txt and "x-gnome-autostart-enabled=false" not in txt


def _cache_path_for_url(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    return CACHE_DIR / f"{digest}.img"


def resolve_local_preview_file(dot_id: str) -> Path | None:
    pdir = backend.PREVIEWS_DIR
    if not pdir.is_dir():
        return None
    for ext in PREVIEW_CANDIDATES:
        candidate = pdir / f"{dot_id}{ext}"
        if candidate.is_file():
            return candidate
    found = backend.find_local_preview(dot_id)
    if found:
        name = Path(found.split("?")[0]).name
        candidate = pdir / name
        if candidate.is_file():
            return candidate
    return None


def build_gallery(d: dict) -> list[dict]:
    items: list[dict] = []
    seen_keys: set[str] = set()
    dot_id = str(d.get("id", ""))

    # 1. Miniaturas locales (offline)
    local_list = []
    try:
        local_list = backend.find_local_gallery(dot_id) or []
    except Exception:
        local_list = []
    for entry in local_list:
        if not isinstance(entry, dict):
            continue
        raw_url = str(entry.get("url") or "")
        if raw_url.startswith("/previews/"):
            p = backend.PREVIEWS_DIR / Path(raw_url.split("?")[0]).name
            if p.is_file() and str(p) not in seen_keys:
                seen_keys.add(str(p))
                items.append({
                    "kind": "local",
                    "src": str(p),
                    "label": str(entry.get("label") or "Vista local"),
                })

    if not items:
        single = resolve_local_preview_file(dot_id)
        if single is not None:
            seen_keys.add(str(single))
            items.append({"kind": "local", "src": str(single), "label": "Vista local"})

    # 2. Galería remota (dotfiles.json)
    for entry in d.get("preview_gallery") or []:
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("url") or "").strip()
        if url.startswith(("http://", "https://")) and url not in seen_keys:
            seen_keys.add(url)
            items.append({
                "kind": "remote",
                "src": url,
                "label": str(entry.get("label") or "Vista previa"),
            })

    # 3. preview_url individual si no estaba en preview_gallery
    purl = str(d.get("preview_url") or "").strip()
    if purl.startswith(("http://", "https://")) and purl not in seen_keys:
        items.insert(0, {"kind": "remote", "src": purl, "label": "Vista principal"})

    return items


class AsyncBridge(QObject):
    state_ready = pyqtSignal(dict)
    scan_failed = pyqtSignal(str)
    image_ready = pyqtSignal(int, str, bytes, str)


class RakxolWelcomeWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.app_icon = load_app_icon()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(self.app_icon)
        self.resize(1200, 770)
        self.setMinimumSize(940, 620)

        self.bridge = AsyncBridge(self)
        self.bridge.state_ready.connect(self._on_state_ready)
        self.bridge.scan_failed.connect(self._on_scan_failed)
        self.bridge.image_ready.connect(self._on_image_ready)

        self.state: dict = {}
        self.filtered_dotfiles: list[dict] = []
        self.selected_dot: dict | None = None
        self.app_checks: dict[str, QCheckBox] = {}
        self.nav_buttons: list[QPushButton] = []
        self._scanning = False

        self._img_cache: dict[str, bytes] = {}
        self._preview_gen = 0
        self._current_gallery: list[dict] = []
        self._gallery_idx = 0
        self._preview_label: QLabel | None = None
        self._gallery_caption: QLabel | None = None
        self._btn_prev_img: QPushButton | None = None
        self._btn_next_img: QPushButton | None = None
        self._btn_open_img: QPushButton | None = None

        self._build_ui()
        self.refresh_state()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        root_lay = QHBoxLayout(root)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(258)
        side_lay = QVBoxLayout(sidebar)
        side_lay.setContentsMargins(14, 18, 14, 16)
        side_lay.setSpacing(12)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo_lbl = QLabel()
        logo_pix = self.app_icon.pixmap(40, 40)
        if not logo_pix.isNull():
            logo_lbl.setPixmap(logo_pix)
        logo_lbl.setFixedSize(40, 40)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        lbl_brand = QLabel("Rakxol Arch Linux")
        lbl_brand.setObjectName("brandTitle")
        lbl_sub = QLabel(APP_NAME)
        lbl_sub.setObjectName("brandSub")
        lbl_sub.setWordWrap(True)
        brand_text.addWidget(lbl_brand)
        brand_text.addWidget(lbl_sub)
        brand_row.addWidget(logo_lbl)
        brand_row.addLayout(brand_text, 1)
        side_lay.addLayout(brand_row)

        self.lbl_status = QLabel("Analizando equipo…")
        self.lbl_status.setObjectName("muted")
        self.lbl_status.setWordWrap(True)
        side_lay.addWidget(self.lbl_status)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #262d3d; background-color: #262d3d; max-height: 1px;")
        side_lay.addWidget(sep)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        nav_box = QVBoxLayout()
        nav_box.setSpacing(6)
        for idx, label in enumerate((
            "Inicio y equipo",
            "Dotfiles y shells",
            "Aplicaciones",
            "Kernel y ajustes",
            "Respaldos",
        )):
            btn = QPushButton(label)
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setMinimumHeight(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.nav_group.addButton(btn, idx)
            self.nav_buttons.append(btn)
            nav_box.addWidget(btn)
        self.nav_group.idClicked.connect(self._on_nav_changed)
        side_lay.addLayout(nav_box)
        side_lay.addStretch(1)

        self.chk_autostart = QCheckBox("Abrir al iniciar sesión")
        self.chk_autostart.toggled.connect(self._on_toggle_autostart)
        side_lay.addWidget(self.chk_autostart)

        btn_rescan = QPushButton("Re-escanear equipo")
        btn_rescan.clicked.connect(self.refresh_state)
        side_lay.addWidget(btn_rescan)

        btn_close = QPushButton("Cerrar app")
        btn_close.clicked.connect(self.close)
        side_lay.addWidget(btn_close)

        # Pages
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_overview_page())
        self.stack.addWidget(self._build_dotfiles_page())
        self.stack.addWidget(self._build_apps_page())
        self.stack.addWidget(self._build_kernel_page())
        self.stack.addWidget(self._build_backups_page())

        root_lay.addWidget(sidebar)
        root_lay.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self._select_nav(0)

    def _select_nav(self, idx: int) -> None:
        if 0 <= idx < len(self.nav_buttons):
            self.nav_buttons[idx].setChecked(True)
            self.stack.setCurrentIndex(idx)

    def _make_scroll_page(self, title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(10)

        t = QLabel(title)
        t.setObjectName("pageTitle")
        s = QLabel(subtitle)
        s.setObjectName("muted")
        s.setWordWrap(True)
        outer.addWidget(t)
        outer.addWidget(s)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("scrollContent")
        lay = QVBoxLayout(content)
        lay.setContentsMargins(2, 4, 8, 8)
        lay.setSpacing(12)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        return page, lay

    def _build_overview_page(self) -> QWidget:
        page, lay = self._make_scroll_page(
            APP_NAME,
            "Diagnóstico de tu hardware, escritorio y accesos rápidos para dejar listo el sistema.",
        )
        self.overview_banner = QFrame()
        self.overview_banner.setObjectName("card")
        self.overview_banner_lay = QVBoxLayout(self.overview_banner)
        self.overview_banner_lay.setContentsMargins(16, 14, 16, 14)
        lay.addWidget(self.overview_banner)

        quick = QHBoxLayout()
        quick.setSpacing(8)
        for label, idx in (
            ("Explorar dotfiles", 1),
            ("Instalar aplicaciones", 2),
            ("Ajustes de kernel", 3),
            ("Ver respaldos", 4),
        ):
            b = QPushButton(label)
            b.clicked.connect(lambda _checked=False, i=idx: self._select_nav(i))
            quick.addWidget(b)
        lay.addLayout(quick)

        self.overview_grid = QGridLayout()
        self.overview_grid.setSpacing(12)
        self.overview_grid.setColumnStretch(0, 1)
        self.overview_grid.setColumnStretch(1, 1)
        lay.addLayout(self.overview_grid)

        credits_card = QFrame()
        credits_card.setObjectName("card")
        credits_lay = QVBoxLayout(credits_card)
        credits_lay.setContentsMargins(16, 14, 16, 14)
        credits_lay.setSpacing(6)

        credits_title = QLabel("Créditos de escritorios y dotfiles por defecto")
        credits_title.setStyleSheet("color: #89dceb; font-weight: 700; font-size: 13px;")
        credits_lay.addWidget(credits_title)

        c_xfce = QLabel(
            '<b>XFCE:</b> dotfiles-xfce por <b>Rajkumar-justcoder</b> '
            '(Lavanda-Dark-Compact-Tokyonight, Vortex-Dark-Icons y Polybar, licencia MIT) — '
            '<a href="https://github.com/Rajkumar-justcoder/dotfiles-xfce" style="color:#89dceb;">'
            'github.com/Rajkumar-justcoder/dotfiles-xfce</a>'
        )
        c_xfce.setWordWrap(True)
        c_xfce.setOpenExternalLinks(True)
        credits_lay.addWidget(c_xfce)

        c_kde = QLabel(
            '<b>KDE Plasma:</b> My-KDE-Dotfiles por <b>youngcoder45</b> '
            '(KWin, Kitty, btop, cava, Starship, Neovim, fish y fastfetch adaptado con xolRiko2) — '
            '<a href="https://github.com/youngcoder45/My-KDE-Dotfiles" style="color:#89dceb;">'
            'github.com/youngcoder45/My-KDE-Dotfiles</a>'
        )
        c_kde.setWordWrap(True)
        c_kde.setOpenExternalLinks(True)
        credits_lay.addWidget(c_kde)

        lay.addWidget(credits_card)
        lay.addStretch(1)
        return page

    def _build_dotfiles_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(10)

        t = QLabel("Dotfiles y shells")
        t.setObjectName("pageTitle")
        outer.addWidget(t)

        self.dot_advice_scroll = QScrollArea()
        self.dot_advice_scroll.setWidgetResizable(True)
        self.dot_advice_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.dot_advice_scroll.setMaximumHeight(130)
        dot_adv_wrap = QWidget()
        dot_adv_wrap.setObjectName("scrollContent")
        self.dot_advice_lay = QVBoxLayout(dot_adv_wrap)
        self.dot_advice_lay.setContentsMargins(0, 0, 6, 0)
        self.dot_advice_lay.setSpacing(6)
        self.dot_advice_scroll.setWidget(dot_adv_wrap)
        outer.addWidget(self.dot_advice_scroll)

        filters = QHBoxLayout()
        self.dot_search = QLineEdit()
        self.dot_search.setPlaceholderText("Buscar por nombre, compositor o autor…")
        self.dot_search.textChanged.connect(self._apply_dotfile_filters)

        self.dot_proto = QComboBox()
        self.dot_proto.addItems(["Todos", "Wayland", "X11"])
        self.dot_proto.currentTextChanged.connect(self._apply_dotfile_filters)

        self.dot_diff = QComboBox()
        self.dot_diff.addItems(["Todas", "Baja", "Media", "Media-Alta", "Alta"])
        self.dot_diff.currentTextChanged.connect(self._apply_dotfile_filters)

        filters.addWidget(self.dot_search, 1)
        filters.addWidget(QLabel("Protocolo:"))
        filters.addWidget(self.dot_proto)
        filters.addWidget(QLabel("Dificultad:"))
        filters.addWidget(self.dot_diff)
        outer.addLayout(filters)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.dot_list = QListWidget()
        self.dot_list.setObjectName("dotList")
        self.dot_list.setSpacing(4)
        self.dot_list.setWordWrap(True)
        self.dot_list.currentRowChanged.connect(self._on_dot_selected)
        splitter.addWidget(self.dot_list)

        detail_scroll = QScrollArea()
        detail_scroll.setWidgetResizable(True)
        detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        detail_wrap = QWidget()
        detail_wrap.setObjectName("scrollContent")
        self.dot_detail_lay = QVBoxLayout(detail_wrap)
        self.dot_detail_lay.setContentsMargins(12, 2, 8, 8)
        self.dot_detail_lay.setSpacing(10)
        detail_scroll.setWidget(detail_wrap)
        splitter.addWidget(detail_scroll)
        splitter.setSizes([310, 650])

        outer.addWidget(splitter, 1)
        return page

    def _build_apps_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(10)

        t = QLabel("Aplicaciones recomendadas")
        t.setObjectName("pageTitle")
        outer.addWidget(t)

        self.lbl_aur_status = QLabel("Detectando helper de AUR…")
        self.lbl_aur_status.setObjectName("muted")
        self.lbl_aur_status.setWordWrap(True)
        outer.addWidget(self.lbl_aur_status)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        wrap = QWidget()
        wrap.setObjectName("scrollContent")
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(2, 4, 8, 8)
        lay.setSpacing(12)

        for group in backend.APPS_CATALOG:
            card = QFrame()
            card.setObjectName("card")
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(14, 12, 14, 12)
            c_lay.setSpacing(8)
            cat_lbl = QLabel(group["category"])
            cat_lbl.setObjectName("sectionTitle")
            c_lay.addWidget(cat_lbl)

            grid = QGridLayout()
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(8)
            for idx, item in enumerate(group["items"]):
                tag = "AUR" if item["source"] == "aur" else "REPO"
                chk = QCheckBox(f"{item['label']}  [{tag}]")
                chk.setToolTip(f"{item['pkg']} — {item['desc']}")
                chk.stateChanged.connect(self._update_apps_counter)
                desc = QLabel(f"{item['desc']} ({item['pkg']})")
                desc.setObjectName("muted")
                desc.setWordWrap(True)
                cell = QWidget()
                cell_lay = QVBoxLayout(cell)
                cell_lay.setContentsMargins(0, 0, 0, 0)
                cell_lay.setSpacing(2)
                cell_lay.addWidget(chk)
                cell_lay.addWidget(desc)
                grid.addWidget(cell, idx // 2, idx % 2)
                self.app_checks[item["pkg"]] = chk
            c_lay.addLayout(grid)
            lay.addWidget(card)

        lay.addStretch(1)
        scroll.setWidget(wrap)
        outer.addWidget(scroll, 1)

        bar = QHBoxLayout()
        self.lbl_apps_count = QLabel("0 paquetes seleccionados")
        self.lbl_apps_count.setObjectName("muted")
        btn_clear = QPushButton("Limpiar selección")
        btn_clear.clicked.connect(self._clear_app_checks)
        btn_install = QPushButton("Instalar seleccionadas")
        btn_install.setObjectName("primary")
        btn_install.clicked.connect(self._on_install_apps)
        bar.addWidget(self.lbl_apps_count, 1)
        bar.addWidget(btn_clear)
        bar.addWidget(btn_install)
        outer.addLayout(bar)
        return page

    def _build_kernel_page(self) -> QWidget:
        page, lay = self._make_scroll_page(
            "Kernel y optimización",
            "Perfiles sysctl, parámetros de arranque recomendados y consejos según tu equipo.",
        )
        self.kernel_summary_lay = QVBoxLayout()
        self.kernel_summary_lay.setSpacing(10)
        lay.addLayout(self.kernel_summary_lay)

        act_lbl = QLabel("Perfiles y acciones disponibles")
        act_lbl.setObjectName("sectionTitle")
        lay.addWidget(act_lbl)

        self.kernel_actions_lay = QVBoxLayout()
        self.kernel_actions_lay.setSpacing(8)
        lay.addLayout(self.kernel_actions_lay)

        adv_lbl = QLabel("Consejos para tu hardware")
        adv_lbl.setObjectName("sectionTitle")
        lay.addWidget(adv_lbl)

        self.kernel_advice_lay = QVBoxLayout()
        self.kernel_advice_lay.setSpacing(6)
        lay.addLayout(self.kernel_advice_lay)
        lay.addStretch(1)
        return page

    def _build_backups_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(10)

        t = QLabel("Respaldos y restauración")
        t.setObjectName("pageTitle")
        outer.addWidget(t)

        sub = QLabel(f"Carpeta de respaldos de dotfiles: {backend.BACKUP_ROOT}")
        sub.setObjectName("muted")
        sub.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        outer.addWidget(sub)

        self.lbl_snapper_info = QLabel("")
        self.lbl_snapper_info.setObjectName("muted")
        self.lbl_snapper_info.setWordWrap(True)
        outer.addWidget(self.lbl_snapper_info)

        self.backups_table = QTableWidget(0, 3)
        self.backups_table.setHorizontalHeaderLabels(
            ["Respaldo", "Archivos respaldados", "No existían previamente"]
        )
        self.backups_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.backups_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.backups_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.backups_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.backups_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.backups_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.backups_table.setAlternatingRowColors(True)
        outer.addWidget(self.backups_table, 1)

        bar = QHBoxLayout()
        btn_refresh = QPushButton("Actualizar lista")
        btn_refresh.clicked.connect(self.refresh_state)
        btn_restore = QPushButton("Restaurar respaldo seleccionado")
        btn_restore.setObjectName("danger")
        btn_restore.clicked.connect(self._on_restore_backup)
        bar.addWidget(btn_refresh)
        bar.addStretch(1)
        bar.addWidget(btn_restore)
        outer.addLayout(bar)
        return page

    def refresh_state(self) -> None:
        if self._scanning:
            return
        self._scanning = True
        self.lbl_status.setText("Analizando hardware…")

        def run_scan() -> None:
            try:
                sys_info = backend.detect_system()
                dotfiles = backend.load_dotfiles()
                advice = backend.build_hardware_advice(sys_info, dotfiles)
                fits = advice.get("dotfile_fits", {})
                for d in dotfiles:
                    if d.get("id") in fits:
                        d["hw_fit"] = fits[d["id"]]
                self.bridge.state_ready.emit({
                    "system": sys_info,
                    "advice": advice,
                    "dotfiles": dotfiles,
                    "apps": backend.APPS_CATALOG,
                    "backups": backend.list_backups(),
                    "autostart": is_autostart_enabled(),
                })
            except Exception as exc:
                self.bridge.scan_failed.emit(str(exc))

        threading.Thread(target=run_scan, daemon=True).start()

    def _on_scan_failed(self, err: str) -> None:
        self._scanning = False
        self.lbl_status.setText("Error al escanear el equipo.")
        QMessageBox.warning(self, "Error de diagnóstico", err)

    def _on_state_ready(self, data: dict) -> None:
        self._scanning = False
        self.state = data
        sys_info = data["system"]
        advice = data["advice"]
        self.chk_autostart.blockSignals(True)
        self.chk_autostart.setChecked(bool(data.get("autostart")))
        self.chk_autostart.blockSignals(False)

        self.lbl_status.setText(
            f"{sys_info.get('desktop', '—')} ({sys_info.get('session_type', '—')})\n"
            f"Raíz: {sys_info.get('root_fs', '—')}"
        )

        self._render_overview(sys_info, advice)
        self._render_dotfile_advice(advice.get("dotfile_advice", []))
        self._apply_dotfile_filters()
        self._render_aur_status(sys_info.get("aur_helper"))
        self._render_kernel_page(sys_info, advice)
        self._render_backups(sys_info, data.get("backups", []))

    def _render_overview(self, sys_info: dict, advice: dict) -> None:
        clear_layout(self.overview_banner_lay)
        profile = advice.get("profile_label", "Perfil general")
        rec_k = advice.get("recommended_kernel", "linux-zen")
        rec_p = advice.get("recommended_profile", "base")
        snap = "Listo (/etc/snapper/configs/root)" if sys_info.get("snapper_ready") else "Sin configurar"
        aur = sys_info.get("aur_helper") or "Ninguno (paru/yay no detectado)"

        lbl_h = QLabel(f"Perfil detectado: {profile}")
        lbl_h.setStyleSheet("font-size: 16px; font-weight: 700; color: #89dceb;")
        lbl_d = QLabel(
            f"Kernel recomendado: {rec_k}  •  Perfil sysctl recomendado: {rec_p}\n"
            f"Entorno: {sys_info.get('desktop', '—')} / {sys_info.get('session_type', '—')}  •  "
            f"Snapper: {snap}  •  AUR helper: {aur}"
        )
        lbl_d.setWordWrap(True)
        lbl_d.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.overview_banner_lay.addWidget(lbl_h)
        self.overview_banner_lay.addWidget(lbl_d)

        clear_layout(self.overview_grid)
        sections = [
            ("CPU", format_cpu(sys_info.get("cpu", {})), "#89dceb"),
            ("Gráficos (GPU)", format_gpu(sys_info.get("gpu", {})), "#cba6f7"),
            ("Memoria RAM", format_ram(sys_info.get("ram", {})), "#a6e3a1"),
            ("Almacenamiento", format_storage(sys_info.get("storage", {})), "#f9e2af"),
            ("Equipo / Chasis", format_chassis(sys_info.get("chassis", {})), "#74c7ec"),
            ("Monitores", format_displays(sys_info.get("displays", {})), "#f5c2e7"),
        ]
        for idx, (title, body_text, color) in enumerate(sections):
            card = make_card(title, body_text, color)
            self.overview_grid.addWidget(card, idx // 2, idx % 2)

    def _render_dotfile_advice(self, items: list[dict]) -> None:
        clear_layout(self.dot_advice_lay)
        if not items:
            lbl = QLabel("Sin avisos específicos para tu hardware.")
            lbl.setObjectName("muted")
            self.dot_advice_lay.addWidget(lbl)
        else:
            for item in items:
                self.dot_advice_lay.addWidget(make_advice_card(item))
        self.dot_advice_lay.addStretch(1)

    def _reset_preview_refs(self) -> None:
        self._preview_gen += 1
        self._preview_label = None
        self._gallery_caption = None
        self._btn_prev_img = None
        self._btn_next_img = None
        self._btn_open_img = None

    def _apply_dotfile_filters(self) -> None:
        dotfiles = self.state.get("dotfiles", [])
        query = self.dot_search.text().strip().lower()
        proto = self.dot_proto.currentText()
        diff = self.dot_diff.currentText()

        prev_id = self.selected_dot.get("id") if self.selected_dot else None
        self.filtered_dotfiles = []
        self.dot_list.clear()

        selected_row = 0
        for d in dotfiles:
            if proto != "Todos" and d.get("protocol") != proto:
                continue
            if diff != "Todas" and d.get("difficulty") != diff:
                continue
            haystack = " ".join([
                str(d.get("name", "")),
                str(d.get("id", "")),
                str(d.get("author", "")),
                str(d.get("recommendation", "")),
                " ".join(d.get("compositors", [])),
            ]).lower()
            if query and query not in haystack:
                continue
            idx = len(self.filtered_dotfiles)
            self.filtered_dotfiles.append(d)
            if d.get("id") == prev_id:
                selected_row = idx
            label = (
                f"{d.get('name', d.get('id', '?'))}\n"
                f"{d.get('protocol', '—')} • Dificultad: {d.get('difficulty', '—')}"
            )
            item = QListWidgetItem(label)
            item.setSizeHint(QSize(0, 56))
            self.dot_list.addItem(item)

        if self.filtered_dotfiles:
            self.dot_list.setCurrentRow(selected_row)
        else:
            self.selected_dot = None
            self._reset_preview_refs()
            clear_layout(self.dot_detail_lay)
            lbl = QLabel("Ningún perfil coincide con los filtros actuales.")
            lbl.setObjectName("muted")
            self.dot_detail_lay.addWidget(lbl)
            self.dot_detail_lay.addStretch(1)

    def _on_dot_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.filtered_dotfiles):
            return
        d = self.filtered_dotfiles[row]
        self.selected_dot = d
        self._reset_preview_refs()
        clear_layout(self.dot_detail_lay)

        accent = d.get("preview_accent") or "#89dceb"
        head = QFrame()
        head.setObjectName("card")
        head.setStyleSheet(f"QFrame#card {{ border-left: 5px solid {accent}; }}")
        h_lay = QVBoxLayout(head)
        h_lay.setContentsMargins(14, 12, 14, 12)
        h_lay.setSpacing(4)
        title = QLabel(str(d.get("name", d.get("id", ""))))
        title.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {accent};")
        meta = QLabel(
            f"Autor: {d.get('author', '—')}  •  Licencia: {d.get('license') or 'Sin especificar'}\n"
            f"Compositores: {', '.join(d.get('compositors', [])) or '—'}  •  "
            f"Protocolo: {d.get('protocol', '—')}\n"
            f"Nivel: {d.get('user_level', '—')}  •  Dificultad: {d.get('difficulty', '—')}"
        )
        meta.setWordWrap(True)
        meta.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        h_lay.addWidget(title)
        h_lay.addWidget(meta)
        if d.get("credits_extra"):
            cr = QLabel(str(d["credits_extra"]))
            cr.setObjectName("muted")
            cr.setWordWrap(True)
            h_lay.addWidget(cr)
        self.dot_detail_lay.addWidget(head)

        # Galería (local primero, luego remota con caché)
        self._current_gallery = build_gallery(d)
        self._gallery_idx = 0
        if self._current_gallery:
            gal_card = QFrame()
            gal_card.setObjectName("card")
            g_lay = QVBoxLayout(gal_card)
            g_lay.setContentsMargins(12, 12, 12, 12)
            g_lay.setSpacing(8)

            self._preview_label = QLabel("Cargando vista previa…")
            self._preview_label.setObjectName("previewBox")
            self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._preview_label.setMinimumHeight(290)
            self._preview_label.setMaximumHeight(340)
            g_lay.addWidget(self._preview_label)

            nav_row = QHBoxLayout()
            nav_row.setSpacing(8)
            self._btn_prev_img = QPushButton("◀ Anterior")
            self._btn_prev_img.clicked.connect(lambda: self._step_gallery(-1))
            self._gallery_caption = QLabel("")
            self._gallery_caption.setObjectName("muted")
            self._gallery_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._btn_next_img = QPushButton("Siguiente ▶")
            self._btn_next_img.clicked.connect(lambda: self._step_gallery(1))
            self._btn_open_img = QPushButton("Abrir imagen")
            self._btn_open_img.clicked.connect(self._open_current_image)
            nav_row.addWidget(self._btn_prev_img)
            nav_row.addWidget(self._gallery_caption, 1)
            nav_row.addWidget(self._btn_next_img)
            nav_row.addWidget(self._btn_open_img)
            g_lay.addLayout(nav_row)

            self.dot_detail_lay.addWidget(gal_card)
            self._show_gallery_index(0)
        elif d.get("preview_note"):
            pn = make_card("Vista previa", str(d["preview_note"]), accent)
            self.dot_detail_lay.addWidget(pn)

        if d.get("hw_fit"):
            fit = d["hw_fit"]
            if isinstance(fit, dict):
                self.dot_detail_lay.addWidget(
                    make_advice_card({
                        "severity": fit.get("severity") or "info",
                        "title": f"Compatibilidad con tu equipo: {fit.get('label') or fit.get('status') or 'Evaluado'}",
                        "detail": fit.get("reason") or fit.get("detail") or format_value(fit),
                    })
                )
            else:
                self.dot_detail_lay.addWidget(
                    make_card("Compatibilidad con tu equipo", str(fit), "#74c7ec")
                )

        if d.get("recommendation"):
            self.dot_detail_lay.addWidget(make_card("Resumen", str(d["recommendation"])))
        if d.get("setup_note"):
            self.dot_detail_lay.addWidget(
                make_card("Qué implica instalarlo", str(d["setup_note"]), "#74c7ec")
            )
        if d.get("nvidia_note"):
            self.dot_detail_lay.addWidget(
                make_card("Nota NVIDIA / GPU", str(d["nvidia_note"]), "#f9e2af")
            )

        warnings = d.get("warnings") or []
        if warnings:
            warn_text = "\n".join(f"• {w}" for w in warnings)
            self.dot_detail_lay.addWidget(
                make_advice_card({
                    "severity": "warn",
                    "title": "Advertencias",
                    "detail": warn_text,
                })
            )

        cmd = d.get("official_cmd") or (
            d.get("install", {}).get("command")
            if isinstance(d.get("install"), dict)
            else ""
        )
        if cmd:
            cmd_lbl = QLabel("Comando oficial de referencia")
            cmd_lbl.setObjectName("sectionTitle")
            self.dot_detail_lay.addWidget(cmd_lbl)
            cmd_box = QTextEdit()
            cmd_box.setReadOnly(True)
            cmd_box.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
            cmd_box.setMaximumHeight(82)
            cmd_box.setPlainText(cmd)
            self.dot_detail_lay.addWidget(cmd_box)

        btns = QHBoxLayout()
        btn_install = QPushButton("Instalar dotfile")
        btn_install.setObjectName("primary")
        btn_install.clicked.connect(lambda _checked=False, entry=d: self._on_install_dotfile(entry))
        btns.addWidget(btn_install)

        if cmd:
            btn_copy = QPushButton("Copiar comando")
            btn_copy.clicked.connect(lambda _checked=False, c=cmd: self._copy_text(c))
            btns.addWidget(btn_copy)

        repo_url = d.get("repo_url")
        if repo_url:
            btn_repo = QPushButton("Abrir repositorio")
            btn_repo.clicked.connect(lambda _checked=False, u=repo_url: self._open_url(u))
            btns.addWidget(btn_repo)

        site_url = d.get("official_site")
        if site_url:
            btn_site = QPushButton("Sitio oficial")
            btn_site.clicked.connect(lambda _checked=False, u=site_url: self._open_url(u))
            btns.addWidget(btn_site)

        btns.addStretch(1)
        self.dot_detail_lay.addLayout(btns)
        self.dot_detail_lay.addStretch(1)

    def _step_gallery(self, delta: int) -> None:
        if not self._current_gallery:
            return
        self._gallery_idx = (self._gallery_idx + delta) % len(self._current_gallery)
        self._show_gallery_index(self._gallery_idx)

    def _open_current_image(self) -> None:
        if not self._current_gallery:
            return
        entry = self._current_gallery[self._gallery_idx]
        if entry["kind"] == "remote":
            self._open_url(entry["src"])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(entry["src"]))

    def _show_gallery_index(self, idx: int) -> None:
        if not self._current_gallery or self._preview_label is None:
            return
        entry = self._current_gallery[idx]
        total = len(self._current_gallery)
        if self._gallery_caption is not None:
            self._gallery_caption.setText(f"{entry['label']} ({idx + 1} / {total})")
        multi = total > 1
        if self._btn_prev_img is not None:
            self._btn_prev_img.setEnabled(multi)
        if self._btn_next_img is not None:
            self._btn_next_img.setEnabled(multi)

        self._preview_gen += 1
        gen = self._preview_gen

        if entry["kind"] == "local":
            pix = QPixmap(entry["src"])
            self._apply_pixmap(pix, "No se pudo leer la imagen local.")
            return

        url = entry["src"]
        if url in self._img_cache:
            self._render_image_bytes(self._img_cache[url], "", url)
            return

        self._preview_label.setPixmap(QPixmap())
        self._preview_label.setText("Descargando vista previa…")

        def fetch() -> None:
            try:
                cfile = _cache_path_for_url(url)
                if cfile.is_file():
                    raw = cfile.read_bytes()
                    if raw:
                        self.bridge.image_ready.emit(gen, url, raw, "")
                        return
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) RakxolWelcome/2.0",
                        "Accept": "image/webp,image/png,image/jpeg,image/*,*/*;q=0.8",
                    },
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    raw = resp.read(MAX_IMG_BYTES + 1)
                if len(raw) > MAX_IMG_BYTES:
                    self.bridge.image_ready.emit(gen, url, b"", "Imagen demasiado grande (>12 MiB).")
                    return
                if not raw:
                    self.bridge.image_ready.emit(gen, url, b"", "El servidor devolvió una respuesta vacía.")
                    return
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                tmp = cfile.with_suffix(".tmp")
                tmp.write_bytes(raw)
                tmp.replace(cfile)
                self.bridge.image_ready.emit(gen, url, raw, "")
            except Exception as exc:
                self.bridge.image_ready.emit(gen, url, b"", str(exc))

        threading.Thread(target=fetch, daemon=True).start()

    def _on_image_ready(self, gen: int, url: str, raw: bytes, err: str) -> None:
        if raw:
            self._img_cache[url] = raw
        if gen != self._preview_gen or self._preview_label is None:
            return
        self._render_image_bytes(raw, err, url)

    def _render_image_bytes(self, raw: bytes, err: str, url: str) -> None:
        if self._preview_label is None:
            return
        if err or not raw:
            self._preview_label.setPixmap(QPixmap())
            self._preview_label.setText(
                f"No se pudo cargar la vista previa.\n({err or 'sin conexión'})"
            )
            return
        pix = QPixmap()
        if not pix.loadFromData(QByteArray(raw)):
            self._preview_label.setPixmap(QPixmap())
            self._preview_label.setText(
                "Formato de imagen no soportado.\nVerifica que qt6-imageformats esté instalado (WebP)."
            )
            return
        self._apply_pixmap(pix, f"No se pudo mostrar {url}")

    def _apply_pixmap(self, pix: QPixmap, fallback_msg: str) -> None:
        if self._preview_label is None:
            return
        if pix.isNull():
            self._preview_label.setPixmap(QPixmap())
            self._preview_label.setText(fallback_msg)
            return
        max_w = max(560, self._preview_label.width() - 20)
        max_h = 310
        scaled = pix.scaled(
            max_w,
            max_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._preview_label.setText("")
        self._preview_label.setPixmap(scaled)

    def _render_aur_status(self, helper: str | None) -> None:
        if helper:
            self.lbl_aur_status.setText(
                f"Helper de AUR detectado: {helper}. Los paquetes [REPO] usan pacman y los [AUR] usan {helper}."
            )
        else:
            self.lbl_aur_status.setText(
                "No se detectó paru ni yay. Los paquetes [REPO] se instalan con pacman; los [AUR] requieren instalar un helper primero."
            )

    def _render_kernel_page(self, sys_info: dict, advice: dict) -> None:
        clear_layout(self.kernel_summary_lay)
        kinfo = sys_info.get("kernel", {})
        self.kernel_summary_lay.addWidget(
            make_card("Estado del kernel actual", format_kernel(kinfo, advice), "#89dceb")
        )

        clear_layout(self.kernel_actions_lay)
        rec_prof = str(advice.get("recommended_profile") or "").lower()
        cachy_ok = bool(advice.get("cachy_eligible"))
        in_cachy = "cachy" in str(kinfo.get("flavor") or "").lower()

        for act in KERNEL_ACTIONS:
            mode = act["mode"]
            badge = None
            badge_color = "#89dceb"
            is_primary = False

            if mode == "apply-base" and rec_prof in ("base", "modern", "desktop", "gaming"):
                badge = "Recomendado"
                badge_color = "#a6e3a1"
                is_primary = True
            elif mode == "apply-laptop" and rec_prof == "laptop":
                badge = "Recomendado"
                badge_color = "#a6e3a1"
                is_primary = True
            elif mode == "apply-lowram" and rec_prof == "lowram":
                badge = "Recomendado"
                badge_color = "#a6e3a1"
                is_primary = True
            elif mode == "install-cachy":
                if in_cachy:
                    badge = "Ya en uso"
                    badge_color = "#74c7ec"
                elif cachy_ok:
                    badge = "Opcional · Compatible"
                    badge_color = "#74c7ec"
                else:
                    badge = "No recomendado"
                    badge_color = "#f9e2af"

            self.kernel_actions_lay.addWidget(
                make_kernel_action_card(
                    act["title"],
                    act["desc"],
                    act["btn"],
                    lambda _checked=False, m=mode, lb=act["title"]: self._on_kernel_action(m, lb),
                    badge=badge,
                    badge_color=badge_color,
                    primary=is_primary,
                )
            )

        bp = advice.get("boot_params")
        if bp:
            bp_txt = format_value(bp)
            card = QFrame()
            card.setObjectName("card")
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(14, 12, 14, 12)
            c_lay.setSpacing(6)
            lbl = QLabel("Parámetros de arranque sugeridos")
            lbl.setObjectName("sectionTitle")
            box = QTextEdit()
            box.setReadOnly(True)
            box.setMaximumHeight(74)
            box.setPlainText(bp_txt)
            btn_copy = QPushButton("Copiar parámetros")
            btn_copy.clicked.connect(lambda _checked=False, txt=bp_txt: self._copy_text(txt))
            btn_copy.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            c_lay.addWidget(lbl)
            c_lay.addWidget(box)
            c_lay.addWidget(btn_copy)
            self.kernel_summary_lay.addWidget(card)

        clear_layout(self.kernel_advice_lay)
        for item in advice.get("kernel_advice", []):
            self.kernel_advice_lay.addWidget(make_advice_card(item))

    def _render_backups(self, sys_info: dict, backups: list[dict]) -> None:
        if sys_info.get("snapper_ready"):
            self.lbl_snapper_info.setText(
                f"Sistema raíz en {sys_info.get('root_fs', 'btrfs')} con Snapper configurado (/etc/snapper/configs/root)."
            )
        else:
            self.lbl_snapper_info.setText(
                f"Sistema raíz en {sys_info.get('root_fs', 'desconocido')} — Snapper no tiene configuración root activa."
            )
        self.backups_table.setRowCount(len(backups))
        for r, b in enumerate(backups):
            self.backups_table.setItem(r, 0, QTableWidgetItem(str(b.get("name", ""))))
            self.backups_table.setItem(r, 1, QTableWidgetItem(str(b.get("existed_count", 0))))
            self.backups_table.setItem(r, 2, QTableWidgetItem(str(b.get("absent_count", 0))))

    def _update_apps_counter(self) -> None:
        count = sum(1 for chk in self.app_checks.values() if chk.isChecked())
        self.lbl_apps_count.setText(
            f"{count} paquete{'s' if count != 1 else ''} seleccionado{'s' if count != 1 else ''}"
        )

    def _clear_app_checks(self) -> None:
        for chk in self.app_checks.values():
            chk.setChecked(False)

    def _copy_text(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)
        self.lbl_status.setText("Copiado al portapapeles.")

    def _open_url(self, url: str) -> None:
        if url.startswith(("http://", "https://")):
            QDesktopServices.openUrl(QUrl(url))

    def _on_nav_changed(self, row: int) -> None:
        self.stack.setCurrentIndex(row)

    def _on_toggle_autostart(self, checked: bool) -> None:
        set_autostart_native(checked)
        self.lbl_status.setText(
            "Autoarranque activado." if checked else "Autoarranque desactivado."
        )

    def _on_install_dotfile(self, d: dict) -> None:
        dot_id = str(d.get("id", ""))
        name = str(d.get("name", dot_id))

        install_obj = d.get("install")
        if not d.get("install_script") and isinstance(install_obj, dict) and install_obj.get("mode") == "command":
            cmd = str(install_obj.get("command") or "").strip()
            if not cmd:
                QMessageBox.warning(self, "Sin comando", "Este perfil no define un comando de instalación.")
                return
            ans = QMessageBox.question(
                self,
                f"Instalar {name}",
                f"Este perfil ejecuta un instalador remoto directo en terminal:\n\n{cmd}\n\n"
                "¿Deseas abrirlo en una terminal?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            ok, msg = backend.spawn_in_terminal(f"Instalar {dot_id}", ["bash", "-c", cmd])
            self._report_launch(ok, msg)
            return

        if not backend.INSTALL_SCRIPT.is_file():
            QMessageBox.critical(self, "Script faltante", f"No existe {backend.INSTALL_SCRIPT}")
            return
        ans = QMessageBox.question(
            self,
            f"Instalar {name}",
            f"Se abrirá una terminal ejecutando install-dotfile.sh para '{name}' ({dot_id}).\n"
            "El script creará respaldo de tus configs antes de aplicar cambios.\n\n¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        ok, msg = backend.spawn_in_terminal(
            f"Instalar {dot_id}",
            ["bash", str(backend.INSTALL_SCRIPT), "install", dot_id],
        )
        self._report_launch(ok, msg)

    def _on_install_apps(self) -> None:
        selected = [pkg for pkg, chk in self.app_checks.items() if chk.isChecked()]
        if not selected:
            QMessageBox.information(self, "Aplicaciones", "Selecciona al menos un paquete.")
            return
        repo_pkgs = [p for p in selected if backend.APP_ALLOWLIST.get(p) == "repo"]
        aur_pkgs = [p for p in selected if backend.APP_ALLOWLIST.get(p) == "aur"]
        helper = backend.detect_aur_helper()
        if aur_pkgs and not helper:
            QMessageBox.warning(
                self,
                "Falta helper de AUR",
                f"Seleccionaste paquetes de AUR ({', '.join(aur_pkgs)}), pero no tienes paru ni yay instalado.",
            )
            return
        parts = []
        if repo_pkgs:
            parts.append("sudo pacman -S --needed " + " ".join(shlex.quote(p) for p in repo_pkgs))
        if aur_pkgs:
            parts.append(f"{shlex.quote(helper)} -S --needed " + " ".join(shlex.quote(p) for p in aur_pkgs))
        cmd_chain = " && ".join(parts)
        ok, msg = backend.spawn_in_terminal("Instalar aplicaciones", ["bash", "-c", cmd_chain])
        self._report_launch(ok, msg)

    def _on_kernel_action(self, mode: str, label: str) -> None:
        if not backend.KERNEL_SCRIPT.is_file():
            QMessageBox.critical(self, "Script faltante", f"No existe {backend.KERNEL_SCRIPT}")
            return
        extra = ""
        if mode == "install-cachy" and not self.state.get("advice", {}).get("cachy_eligible", False):
            extra = "\n\nAVISO: El diagnóstico indica que este equipo NO es elegible para repos CachyOS."
        if mode != "status":
            ans = QMessageBox.question(
                self,
                label,
                f"Se abrirá una terminal ejecutando optimize-kernel.sh ({mode}).{extra}\n\n¿Continuar?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        ok, msg = backend.spawn_in_terminal(
            f"Kernel ({mode})",
            ["bash", str(backend.KERNEL_SCRIPT), mode],
        )
        self._report_launch(ok, msg)

    def _on_restore_backup(self) -> None:
        row = self.backups_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Respaldos", "Selecciona un respaldo de la tabla.")
            return
        name = self.backups_table.item(row, 0).text()
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            QMessageBox.warning(self, "Respaldo inválido", "El nombre del respaldo no es válido.")
            return
        target = (backend.BACKUP_ROOT / name).resolve()
        if target.parent != backend.BACKUP_ROOT.resolve() or not (target / "manifest.txt").is_file():
            QMessageBox.warning(self, "No encontrado", "El respaldo seleccionado ya no existe.")
            return
        if not backend.INSTALL_SCRIPT.is_file():
            QMessageBox.critical(self, "Script faltante", f"No existe {backend.INSTALL_SCRIPT}")
            return
        ans = QMessageBox.question(
            self,
            f"Restaurar {name}",
            f"Se restaurará el respaldo '{name}' desde una terminal.\n¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        ok, msg = backend.spawn_in_terminal(
            f"Restaurar {name}",
            ["bash", str(backend.INSTALL_SCRIPT), "restore", str(target)],
        )
        self._report_launch(ok, msg)

    def _report_launch(self, ok: bool, msg: str) -> None:
        self.lbl_status.setText(msg)
        if not ok:
            QMessageBox.warning(self, "No se pudo lanzar la terminal", msg)


def build_dark_palette() -> QPalette:
    pal = QPalette()
    bg = QColor("#141720")
    card = QColor("#1b202d")
    alt = QColor("#1d2332")
    field = QColor("#10141d")
    btn = QColor("#252c3d")
    fg = QColor("#e6edf3")
    muted = QColor("#9aa5b4")
    disabled = QColor("#657085")
    accent = QColor("#276e85")
    link = QColor("#89dceb")
    pal.setColor(QPalette.ColorRole.Window, bg)
    pal.setColor(QPalette.ColorRole.WindowText, fg)
    pal.setColor(QPalette.ColorRole.Base, field)
    pal.setColor(QPalette.ColorRole.AlternateBase, alt)
    pal.setColor(QPalette.ColorRole.ToolTipBase, card)
    pal.setColor(QPalette.ColorRole.ToolTipText, fg)
    pal.setColor(QPalette.ColorRole.Text, fg)
    pal.setColor(QPalette.ColorRole.Button, btn)
    pal.setColor(QPalette.ColorRole.ButtonText, fg)
    pal.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Link, link)
    pal.setColor(QPalette.ColorRole.Highlight, accent)
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#f4fcff"))
    pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, disabled)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, disabled)
    return pal


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(build_dark_palette())
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName(DESKTOP_ID)
    app.setWindowIcon(load_app_icon())
    app.setStyleSheet(QSS_STYLE)

    win = RakxolWelcomeWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
