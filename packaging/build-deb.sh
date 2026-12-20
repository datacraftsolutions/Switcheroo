#!/usr/bin/env bash
# Builds dist/switcheroo_<version>_all.deb. Needs only dpkg-deb and Python; no admin rights.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
version=$(python3 -c 'import switcheroo; print(switcheroo.__version__)')
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || date +%s)}
date=$(date -u -d "@$SOURCE_DATE_EPOCH" +%F)
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
root=$work/root; app=$root/usr/lib/switcheroo
umask 022

mkdir -p "$app" "$root"/{DEBIAN,usr/bin,usr/share/{applications,mime/packages,metainfo,icons/hicolor/scalable/apps,doc/switcheroo}}
cp -r switcheroo "$app/"
find "$app" -name __pycache__ -prune -exec rm -rf {} +
install -m 755 switcheroo.sh "$app/switcheroo.sh"
ln -s ../lib/switcheroo/switcheroo.sh "$root/usr/bin/switcheroo"
install -m 644 switcheroo/icon.svg "$root/usr/share/icons/hicolor/scalable/apps/switcheroo.svg"
python3 -c 'from switcheroo import desktop_entry; print(desktop_entry("switcheroo", "switcheroo"), end="")' \
    > "$root/usr/share/applications/switcheroo.desktop"
sed "s/@VERSION@/$version/; s/@DATE@/$date/" packaging/switcheroo.metainfo.xml.in \
    > "$root/usr/share/metainfo/switcheroo.metainfo.xml"
install -m 644 packaging/switcheroo-mime.xml "$root/usr/share/mime/packages/switcheroo.xml"
install -m 644 README.md "$root/usr/share/doc/switcheroo/README.md"
install -m 644 LICENSE "$root/usr/share/doc/switcheroo/copyright"

cat > "$root/DEBIAN/control" <<CONTROL
Package: switcheroo
Version: $version
Architecture: all
Section: kde
Priority: optional
Maintainer: Switcheroo <switcheroo@localhost>
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Depends: python3 (>= 3.11), python3-pyqt6, plasma-desktop (>= 4:6.0), plasma-workspace (>= 4:6.0), kwin-style-aurorae | kwin-common (<< 4:6.4~), libkf6config-bin, libglib2.0-bin, fontconfig, systemd
Recommends: qt6-image-formats-plugins, qt6-svg-plugins, fonts-inter, fonts-noto-core, fonts-roboto, fonts-ubuntu, fonts-open-sans, papirus-icon-theme, yaru-theme-icon
Description: make your desktop look like another system
 Switcheroo makes KDE Plasma 6 look like Windows 11, Windows 10, Windows XP,
 macOS, iPad, Pixel Tablet, Ubuntu or Pop!_OS, in light or dark, with your own
 colors. It saves your desktop before every change, so you can undo it.
CONTROL
# Python starts faster with compiled files, and they have to be cleared again on removal.
cat > "$root/DEBIAN/postinst" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v py3compile >/dev/null; then
    py3compile -p switcheroo /usr/lib/switcheroo
fi
SCRIPT
cat > "$root/DEBIAN/prerm" <<'SCRIPT'
#!/bin/sh
set -e
if command -v py3clean >/dev/null; then
    py3clean -p switcheroo
else
    find /usr/lib/switcheroo -name __pycache__ -prune -exec rm -rf {} +
fi
SCRIPT
chmod 755 "$root"/DEBIAN/{postinst,prerm}
find "$root" -type d -exec chmod 755 {} +
find "$root/usr" -type f ! -name switcheroo.sh -exec chmod 644 {} +
(cd "$root" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum) > "$root/DEBIAN/md5sums"

mkdir -p dist
deb=dist/switcheroo_${version}_all.deb
dpkg-deb -Zxz --root-owner-group --build "$root" "$deb" >/dev/null
echo "Built $deb"
