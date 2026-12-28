# Rakxol OS (Alpha)

Distribucion personalizada basada en **Arch Linux** construida con `archiso`, pensada para quienes quieren entrar al mundo de Linux sin friccion y personalizar su escritorio de forma sencilla con **dotfiles**.

> Estado actual: **en desarrollo activo (Alpha)**. Pagina del proyecto: [rakxol.github.io/rakxol-os](https://rakxol.github.io/rakxol-os/). La imagen `.iso` y los binarios compilados se publicaran en GitHub Releases; las capturas reales iran en `docs/screenshots/`.

## Premisa y filosofia

Entrar a Arch Linux o dejar un escritorio personalizado con dotfiles suele implicar horas de configuracion manual y ajustes rotos desde el primer dia. **Rakxol OS** busca acortar esa curva:

- **Amigable desde el primer arranque:** instalacion grafica con Calamares, sesion en espanol de Mexico y la app nativa `rakxol-welcome`.
- **Personalizacion sencilla con dotfiles:** presets funcionales en **KDE Plasma** y **XFCE**, mas un catalogo guiado para probar dotfiles de la comunidad.
- **Base segura y recuperable:** arranque con **Limine** y snapshots con **Snapper** (`limine-snapper-sync`) para volver atras si una personalizacion no sale como esperabas.

## Aplicacion principal: `rakxol-welcome` (2.0.0-1)

`rakxol-welcome` es el centro de control de Rakxol OS (Python + PyQt6, usando Qt6 para verse consistente tanto en KDE Plasma como en XFCE). Centraliza las tareas clave despues de instalar el sistema:

- **Explorador y selector de dotfiles:** carga el catalogo `dotfiles.json` con buscador por nombre, compositor o autor, filtros por protocolo y dificultad, y ficha detallada con licencia, enlaces y avisos.
- **Consejos y compatibilidad por hardware:** analiza el equipo (`build_hardware_advice` y `dotfile_fits`) para recomendar opciones y advertir incompatibilidades (por ejemplo Wayland/NVIDIA, Sway o consejos de ZRAM).
- **Instalacion asistida:** ejecuta `scripts/install-dotfile.sh` en una terminal para instalar el dotfile elegido sin buscar comandos manualmente.
- **Catalogo de aplicaciones y paquetes:** facilita instalar programas comunes desde la misma interfaz.
- **Ajustes y optimizacion de kernel:** integra utilidades respaldadas por `optimize-kernel.sh`.
- **Respaldos de dotfiles:** gestiona respaldos locales en la carpeta configurada para recuperar tu entorno previo antes de experimentar.
- **Creditos integrados:** reconoce directamente a los creadores y repositorios base de los escritorios por defecto.

## Dotfiles incluidos por defecto en la ISO

- **Preset XFCE (por defecto) — [dotfiles-xfce](https://github.com/Rajkumar-justcoder/dotfiles-xfce)** por `Rajkumar-justcoder` (*MIT*): Lavanda-Dark-Compact-Tokyonight, Polybar y configuraciones base. El repo original usa Vortex-Dark-Icons; el preset actual de Rakxol OS aplica iconos Adwaita.
- **Preset KDE Plasma (por defecto) — [My-KDE-Dotfiles](https://github.com/youngcoder45/My-KDE-Dotfiles)** por `youngcoder45` (*Verificar en el repositorio*): KWin, Kitty, btop, cava, Starship, Neovim, fish y fastfetch adaptado con xolRiko2.

## Catalogo de dotfiles instalables desde `rakxol-welcome`

Generado a partir de `rakxol-iso/airootfs/usr/share/rakxol-welcome/dotfiles.json` (10 entradas):

| Dotfile | Compositor / Entorno | Protocolo | Dificultad | Notas destacadas |
| --- | --- | --- | --- | --- |
| **[Caelestia KDE](https://github.com/caelestia-kde/caelestia)** (`caelestia-kde`) | KDE Plasma 6 | Wayland | Baja | Port de Caelestia sobre KDE Plasma 6 Wayland manteniendo KWin y las apps de Plasma. — Mantiene KDE Plasma 6 y sus apps; ideal si vienes de Windows o quieres algo visual sin aprender un tiling WM. — Solo soporta Wayland (X11 no soportado). — Requiere KDE Plasma 6, systemd y Qt 6.9 o superior. |
| **[end-4 (illogical-impulse)](https://github.com/end-4/dots-hyprland)** (`end-4`) | Hyprland | Wayland | Media | Uno de los rices de Hyprland más completos; incluye ./setup uninstall y pasos separados (install-deps, install-setups, install-files). — Instalador ordenado con ./setup uninstall, pero Hyprland y sus atajos tienen curva de aprendizaje. — No ejecutar con sudo ni como root (prevent_sudo_or_root). — El antiguo ./install.sh fue reemplazado por ./setup install. |
| **[Serpantinum](https://github.com/ilyamiro/serpantinum)** (`serpantinum`) | Hyprland, Niri, Sway, Mango, Umbriel | Wayland | Media-Alta | Shell Wayland multi-compositor con motor PipeWire propio, filtro gamma y rollback en actualizaciones. — Es solo el shell: tú configuras monitores, atajos y autostart en el archivo del compositor. — Licencia AGPL-3.0-or-later. — Es un shell (no dotfiles completos): monitores, atajos y autostart quedan a cargo del usuario. |
| **[KooL's Hyprland-Dots (LinuxBeginnings)](https://github.com/LinuxBeginnings/Hyprland-Dots)** (`jakoolit`) | Hyprland | Wayland | Alta | Colección madura de configs para Hyprland mantenida ahora por LinuxBeginnings; requiere instalar paquetes base aparte. — Solo copia configuraciones sin instalar paquetes; exige resolver dependencias, monitores y variables NVIDIA a mano. — Confirmados copy.sh, Distro-Hyprland.sh y LICENSE.md en LinuxBeginnings/Hyprland-Dots (~117 MiB al clonar); falta revisar internamente a qué repo apunta Distro-Hyprland.sh. — No instala paquetes; solo copia configuraciones. |
| **[Dux Modular Shell (DMS)](https://github.com/duxlabs-dev/dux-shell)** (`dux-shell`) | niri, Hyprland, Sway, MangoWC, labwc, Scroll, Miracle WM | Wayland | Baja | La integración más limpia: licencia MIT, paquete directo en repo extra de Arch y soporte multi-compositor. — Instalación limpia desde repo extra de Arch; si eliges Hyprland o Niri solo necesitas aprender atajos básicos. — Alternativa oficial: curl -fsSL https://install.duxlabs.dev \| sh (o AUR: dux-shell-git). |
| **[ML4W LightCrimson](https://github.com/yurihikari/ml4w-lightcrimson-dotfiles)** (`ml4w-lightcrimson`) | Hyprland | Wayland | Media | Shell Quickshell sobre ML4W con fondos en video por escritorio y 3 temas via dotswitch (LightCrimson, BA Inspired, HyperBA). — Combina ML4W + Quickshell + mpvpaper desde AUR; requiere resolver dependencias de AUR si usas Arch puro. — Ejecuta antes el instalador oficial de ML4W y enmascara el servicio de SwayNC. — mpvpaper requiere AUR en Arch puro (paru o yay). |
| **[iNiR](https://github.com/snowarch/iNiR)** (`inir`) | Niri, Umbriel, Hyprland (experimental), Jay (experimental) | Wayland | Media | 5 familias intercambiables en vivo (Material, Waffle, iRiS, NiHiL, ANSi) sobre Niri/Umbriel con rollback automático en inir update. — Instalador guiado con rollback; pensado para quien ya se siente cómodo usando Niri o Umbriel. — El instalador es interactivo y muestra el plan antes de aplicar cambios. — Incluir atribución de NOTICE además de GPL-3.0. |
| **[gh0stzk dotfiles](https://github.com/gh0stzk/dotfiles)** (`gh0stzk`) | BSPWM | X11 | Media | Respaldo X11 ultraligero (<600 MB RAM) con 18 temas intercambiables y ZSH nativo optimizado. — Listo para usar tras instalar, pero BSPWM se maneja principalmente con teclado y el script requiere revisar una URL sin TLS. — Diseñado para 1600x900 @ 96 DPI en 1 monitor (autodetecta hasta 4). — Requiere systemd, NetworkManager y un display manager (lightdm recomendado). |
| **[CyberArch-Shell](https://github.com/ARCANGEL0/CyberArch-Shell)** (`cyberarch-shell`) | Hyprland (>= 0.56) | Wayland | Alta | Rice temático Cyberpunk 2077 con UI en español, editor de HUD multi-monitor y script uninstall.sh incluido. — Exige Hyprland >= 0.56 activo, yay/paru y atención a los prompts de Display Manager y hooks de pacman. — Sin LICENSE en la raíz: no redistribuir archivos dentro de la ISO. — Exige Hyprland >= 0.56, yay/paru y ejecutarse dentro de una sesión Hyprland activa. |
| **[Ryoku (Amaterasu)](https://github.com/ryoku-dev/ryoku)** (`ryoku`) | Hyprland, Niri | Wayland | Media-Alta | Entorno completo (Ryoku 1.0) sobre Hyprland/Niri con launcher unificado, panel lateral, Ryoku Settings, subshells intercambiables, ryoku rollback (10 builds) y ryoku recovery. — No es solo un dotfile: añade el repositorio firmado de Ryoku, reemplaza shells/daemons en conflicto y reescribe tu escritorio en sitio. Conviene probar primero --dry-run. — El instalador (ryoku-shell-installer/install.sh) reescribe la configuración en sitio y sigue en pruebas en distinto hardware; haz respaldo antes. — Agrega el repositorio firmado oficial de Ryoku a pacman y te mueve de shells/daemons en conflicto. |

## Creditos y licencias de dotfiles

| Proyecto | Autor / Creditos | Repositorio | Licencia |
| --- | --- | --- | --- |
| dotfiles-xfce *(ISO)* | Rajkumar-justcoder | [github.com/Rajkumar-justcoder/dotfiles-xfce](https://github.com/Rajkumar-justcoder/dotfiles-xfce) | MIT |
| My-KDE-Dotfiles *(ISO)* | youngcoder45 | [github.com/youngcoder45/My-KDE-Dotfiles](https://github.com/youngcoder45/My-KDE-Dotfiles) | Verificar en el repositorio |
| Caelestia KDE | caelestia-kde (ladybug-me, 0xSolanaceae) — Port de caelestia-dots/shell (@soramanew) | [github.com/caelestia-kde/caelestia](https://github.com/caelestia-kde/caelestia) | GPL-3.0-or-later |
| end-4 (illogical-impulse) | end-4 | [github.com/end-4/dots-hyprland](https://github.com/end-4/dots-hyprland) · [Sitio oficial](https://ii.clsty.link) | GPL-3.0 |
| Serpantinum | ilyamiro (Illia Miroshnichenko) — Usa serpantinum-audio y serpantinum-gamma | [github.com/ilyamiro/serpantinum](https://github.com/ilyamiro/serpantinum) · [Sitio oficial](https://serpantinum.dev) | AGPL-3.0-or-later |
| KooL's Hyprland-Dots (LinuxBeginnings) | LinuxBeginnings (Dwilliams) — Creado originalmente por JaKooLit (repo archivado en marzo de 2026) | [github.com/LinuxBeginnings/Hyprland-Dots](https://github.com/LinuxBeginnings/Hyprland-Dots) · [Repo anterior](https://github.com/JaKooLit/Hyprland-Dots) · [Sitio oficial](https://github.com/LinuxBeginnings) | GPL-3.0 |
| Dux Modular Shell (DMS) | duxlabs-dev (Avenge Media LLC) — Quickshell + Go (dux-qt-runtime, dgop, dsearch) | [github.com/duxlabs-dev/dux-shell](https://github.com/duxlabs-dev/dux-shell) · [Sitio oficial](https://duxlabs.dev) | MIT |
| ML4W LightCrimson | yurihikari — Construido sobre ML4W (mylinuxforwork/dotfiles) y Quickshell | [github.com/yurihikari/ml4w-lightcrimson-dotfiles](https://github.com/yurihikari/ml4w-lightcrimson-dotfiles) | GPL-3.0 |
| iNiR | snowarch — Inspirado en end-4/dots-hyprland; usa qs-rs, inir-hub, inir-accel, inir-cli, inir-files | [github.com/snowarch/iNiR](https://github.com/snowarch/iNiR) · [Sitio oficial](https://inir.space) | GPL-3.0 (+ NOTICE) |
| gh0stzk dotfiles | gh0stzk | [github.com/gh0stzk/dotfiles](https://github.com/gh0stzk/dotfiles) · [Sitio oficial](https://github.com/gh0stzk/dotfiles/wiki) | GPL-3.0 |
| CyberArch-Shell | ARCANGEL0 — Construido con AGS v3/Astal, Quickshell, cool-retro-term, Rio, hyprbars | [github.com/ARCANGEL0/CyberArch-Shell](https://github.com/ARCANGEL0/CyberArch-Shell) | Sin especificar |
| Ryoku (Amaterasu) | Ryoku-dev (@neur0map) — Basado parcialmente en iNiR (Shape / Shima) | [github.com/ryoku-dev/ryoku](https://github.com/ryoku-dev/ryoku) · [Sitio oficial](https://ryoku.dev) | GPL-3.0 |

> Nota de licencias: cada dotfile se instala desde su repositorio original bajo su propia licencia. Verifica en especial los proyectos sin licencia declarada (`null`) o con avisos adicionales (como `NOTICE` en GPL-3.0).

## Que incluye la base del sistema

| Componente | Detalle |
| --- | --- |
| Base | Arch Linux (`archiso`) |
| Kernels | `linux-zen` y `linux-lts` |
| Instalador | Calamares (`3.4.2-2`) |
| Arranque y snapshots | Limine + Snapper (`limine-snapper-sync` `1.33.3-1`) |
| Helper de AUR | `yay` (`13.1.1-1`) |
| Inicio de sesion | SDDM (Qt6) — tema `maldives` (`0411.jpg`) en XFCE y `breeze` en KDE Plasma |
| App de bienvenida | `rakxol-welcome` (`2.0.0-1`, Python + PyQt6) |

### Herramientas, utilidades y fuentes preinstaladas

- **Sistema y escritorio:** `firefox-i18n-es-mx`, `pavucontrol`, `gvfs`, `polkit-gnome`, `xorg-xrandr`.
- **Interfaz de bienvenida (Qt6):** `python-pyqt6`, `qt6-svg`, `qt6-imageformats`.
- **Personalizacion y terminal:** `kitty`, `starship`, `neovim`, `fastfetch`, `btop`, `cava`, `polybar`, `dunst`.
- **Musica en terminal:** `mpd`, `mpc`, `ncmpcpp`.
- **Temas e iconos:** `papirus-icon-theme`, `breeze-gtk`, iconos `Adwaita` en XFCE.
- **Tipografias:** `otf-font-awesome`, `ttf-jetbrains-mono`, `ttf-iosevka-nerd`, `ttf-material-icons`, `ttf-material-symbols-variable`.

### Scripts propios

- `rakxol-iso/airootfs/usr/local/bin/rakxol-postinstall`: aplica el preset elegido (KDE o XFCE), ajusta permisos de usuario y configura SDDM (`QtVersion=6` y fondo en `maldives`).
- `rakxol-iso/airootfs/usr/local/bin/rakxol-xfce-wallpaper`: detecta dinamicamente el monitor conectado via `xrandr` (respaldo en `/sys/class/drm/`) y aplica el fondo en `xfdesktop`.
- `pkg-rakxol-welcome/`: codigo fuente (`rakxol_welcome_qt.py`, `welcome_app.py`, `dotfiles.json`, scripts) y `PKGBUILD` de `rakxol-welcome`.

## Capturas de pantalla

Proximamente en `docs/screenshots/`: `sddm.png`, `xfce.png`, `kde.png` y `welcome.png`.

## Estructura del repositorio

```text
.
├── rakxol-iso/          # Perfil archiso (airootfs, packages.x86_64, pacman.conf)
├── pkg-rakxol-welcome/  # Codigo fuente, dotfiles.json, scripts y PKGBUILD
├── dotfiles-src/        # Fuentes de presets por defecto (XFCE y KDE)
├── pkgbuilds/           # PKGBUILDs de paquetes locales
├── rakxol-branding/     # Recursos de identidad visual
├── docs/                # Pagina web estatica (GitHub Pages) y screenshots/
├── chroot-pacman.conf   # Configuracion pacman para chroot de compilacion
└── makepkg-x86_64.conf  # Configuracion de makepkg
```

## Compilar la ISO

Con `calamares`, `yay` y `limine-snapper-sync` preparados en `~/iso-build/local-repo/`:

```fish
sudo rm -rf ~/iso-build/work
and sudo mkarchiso -v -w ~/iso-build/work -o ~/iso-build/out ~/iso-build/rakxol-iso
```

## Proyecto y canal

- [Rakxol en YouTube (@rakxol)](https://www.youtube.com/@rakxol)
