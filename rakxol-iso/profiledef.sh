#!/usr/bin/env bash
# shellcheck disable=SC2034

iso_name="rakxol-os"
iso_label="RAKXOL_$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m)"
iso_publisher="Rakxol"
iso_application="Rakxol Arch Linux Live/Install ISO"
iso_version="$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)"
install_dir="arch"
bootmodes=('bios.syslinux'
           'uefi.grub')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '15' '-b' '1M')
bootstrap_tarball_compression=('zstd' '-c' '-T0' '--auto-threads=logical' '--long' '-19')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/etc/sudoers.d/liveuser"]="0:0:440"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/root/.gnupg"]="0:0:700"
  ["/usr/local/bin/choose-mirror"]="0:0:755"
  ["/usr/local/bin/Installation_guide"]="0:0:755"
  ["/usr/local/bin/livecd-sound"]="0:0:755"
  ["/usr/local/bin/rakxol-install"]="0:0:755"
  ["/usr/local/bin/rakxol-postinstall"]="0:0:755"
  ["/usr/local/bin/rakxol-live-skel"]="0:0:755"
  ["/usr/local/bin/rakxol-xfce-wallpaper"]="0:0:755"
  ["/usr/local/bin/rakxol-xfce-polybar-start"]="0:0:755"
  ["/usr/share/rakxol-branding/presets/xfce/.config/polybar/launcher.sh"]="0:0:755"
  ["/usr/local/bin/rakxol-fix-unpackfs"]="0:0:755"
  ["/home/liveuser/Desktop/calamares.desktop"]="1000:1000:755"
  ["/etc/skel/.config/autostart/rakxol-welcome.desktop"]="0:0:644"
  ["/usr/bin/rakxol-welcome"]="0:0:755"
  ["/usr/share/rakxol-welcome/rakxol_welcome_qt.py"]="0:0:755"
  ["/usr/share/rakxol-welcome/welcome_app.py"]="0:0:755"
  ["/usr/share/rakxol-welcome/scripts/install-dotfile.sh"]="0:0:755"
  ["/usr/share/rakxol-welcome/scripts/optimize-kernel.sh"]="0:0:755"
  ["/usr/share/applications/rakxol-welcome.desktop"]="0:0:644"
  ["/usr/share/icons/hicolor/scalable/apps/rakxol-welcome.svg"]="0:0:644"
)
