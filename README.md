# Rakxol OS (Alpha)

Distribucion personalizada basada en **Arch Linux** construida con `archiso`, pensada para quienes quieren entrar al mundo de Linux sin friccion y personalizar su escritorio de forma sencilla con **dotfiles**.

> Estado actual: **en desarrollo activo (Alpha)**. La imagen `.iso` y los binarios compilados se publicaran en GitHub Releases; las capturas reales se agregaran en `docs/screenshots/`.

## Premisa y filosofia

Entrar a Arch Linux o dejar un escritorio bien personalizado con dotfiles suele implicar horas de configuracion manual, ajustes rotos y terminal desde el primer minuto. **Rakxol OS** nace para acortar esa curva:

- **Amigable desde el primer arranque:** instalacion grafica guiada con Calamares, sesion en espanol de Mexico y app de bienvenida nativa (`rakxol-welcome`).
- **Personalizacion sencilla con dotfiles:** presets listos para usar en **KDE Plasma** y **XFCE** con barra, terminal, monitor de sistema y fuentes preconfiguradas, para que puedas aprender y modificar sobre una base que ya funciona.
- **Base segura y recuperable:** arranque con **Limine** y snapshots con **Snapper** (`limine-snapper-sync`) para poder volver atras si un cambio o personalizacion no sale como esperabas.

## Que incluye

### Base del sistema

| Componente | Detalle |
| --- | --- |
| Base | Arch Linux (`archiso`) |
| Kernels | `linux-zen` y `linux-lts` |
| Instalador | Calamares (`3.4.2-2`) |
| Arranque y snapshots | Limine + Snapper (`limine-snapper-sync` `1.33.3-1`) |
| Helper de AUR | `yay` (`13.1.1-1`) |
| Inicio de sesion | SDDM (Qt6) — tema `maldives` (`0411.jpg`) en XFCE y `breeze` en KDE Plasma |
| App de bienvenida | `rakxol-welcome` (`2.0.0-1`, Python + PyQt6) |

### Perfiles de escritorio y dotfiles

- **KDE Plasma:** basado en [My-KDE-Dotfiles](https://github.com/youngcoder45/My-KDE-Dotfiles) de `youngcoder45`, integrando KWin, Kitty, `btop`, `cava`, Starship, Neovim, `fish` y `fastfetch` adaptado con `xolRiko2`.
- **XFCE:** basado en [dotfiles-xfce](https://github.com/Rajkumar-justcoder/dotfiles-xfce) de `Rajkumar-justcoder` (licencia MIT), con tema `Lavanda-Dark-Compact-Tokyonight`, Polybar, iconos **Adwaita** y ajuste dinamico de fondo (`rakxol-xfce-wallpaper`).

### Herramientas, utilidades y fuentes preinstaladas

- **Sistema y escritorio:** `firefox-i18n-es-mx`, `pavucontrol`, `gvfs`, `polkit-gnome`, `xorg-xrandr`.
- **Interfaz de bienvenida (Qt6):** `python-pyqt6`, `qt6-svg`, `qt6-imageformats`.
- **Personalizacion y terminal:** `kitty`, `starship`, `neovim`, `fastfetch`, `btop`, `cava`, `polybar`, `dunst`.
- **Musica en terminal:** `mpd`, `mpc`, `ncmpcpp`.
- **Temas e iconos:** `papirus-icon-theme`, `breeze-gtk`.
- **Tipografias:** `otf-font-awesome`, `ttf-jetbrains-mono`, `ttf-iosevka-nerd`, `ttf-material-icons`, `ttf-material-symbols-variable`.

### Scripts propios

- `rakxol-iso/airootfs/usr/local/bin/rakxol-postinstall`: aplica el preset elegido (KDE o XFCE), ajusta permisos de usuario y configura SDDM (incluyendo `QtVersion=6` y fondo en `maldives`).
- `rakxol-iso/airootfs/usr/local/bin/rakxol-xfce-wallpaper`: detecta dinamicamente el monitor conectado mediante `xrandr` (con respaldo en `/sys/class/drm/`) y aplica el fondo en `xfdesktop`.
- `pkg-rakxol-welcome/`: codigo fuente (`rakxol_welcome_qt.py`) y `PKGBUILD` de la aplicacion de bienvenida.

## Capturas de pantalla

Proximamente en `docs/screenshots/`:

| Vista | Archivo esperado |
| --- | --- |
| Inicio de sesion (SDDM) | `docs/screenshots/sddm.png` |
| Escritorio XFCE | `docs/screenshots/xfce.png` |
| Escritorio KDE Plasma | `docs/screenshots/kde.png` |
| App `rakxol-welcome` | `docs/screenshots/welcome.png` |

## Estructura del repositorio

```text
.
├── rakxol-iso/          # Perfil archiso (airootfs, packages.x86_64, pacman.conf)
├── pkg-rakxol-welcome/  # Codigo fuente y PKGBUILD de rakxol-welcome
└── docs/                # Pagina web estatica (GitHub Pages) y screenshots/
```

## Repositorio local `[rakxol-local]` y compilacion

Los paquetes binarios (`calamares`, `yay`, `limine-snapper-sync`) y las imagenes `.iso` no se almacenan en el historial de Git. Para compilar la ISO localmente, colocalos en `~/iso-build/local-repo/`, genera la base de datos con `repo-add` y ejecuta en `fish`:

```fish
sudo rm -rf ~/iso-build/work
and sudo mkarchiso -v -w ~/iso-build/work -o ~/iso-build/out ~/iso-build/rakxol-iso
```

## Hoja de ruta

- [ ] Agregar capturas reales de SDDM, XFCE, KDE Plasma y `rakxol-welcome`.
- [ ] Publicar la primera ISO instalable y los paquetes de `[rakxol-local]` en GitHub Releases.
- [ ] Seguir puliendo los presets de dotfiles y facilitar el cambio entre estilos desde `rakxol-welcome`.

## Creditos y comunidad

- **XFCE:** [dotfiles-xfce](https://github.com/Rajkumar-justcoder/dotfiles-xfce) por Rajkumar-justcoder (licencia MIT).
- **KDE Plasma:** [My-KDE-Dotfiles](https://github.com/youngcoder45/My-KDE-Dotfiles) por youngcoder45.
- **Proyecto y canal:** [Rakxol en YouTube](https://www.youtube.com/@rakxol).
