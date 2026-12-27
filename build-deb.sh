#!/usr/bin/env bash
# Build dist/bambu-cam_amd64.deb with a bundled Python + PySide6 in /opt/bambu-cam.
# The download links need this file name in every release, so it has no version.
set -euo pipefail
umask 022  # package files must not be group- or world-writable
cd "$(dirname "$0")"
VERSION="${VERSION:-1.0.0}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(\+nightly\.[0-9]{8})?$ ]] || { echo "bad VERSION: $VERSION" >&2; exit 1; }
PY="3.12"
# Exact interpreter build (python-build-standalone via uv, which checks its SHA-256).
# Bump deliberately; the build stops if the bundled versions differ.
PY_VERSION="3.12.11"
OPENSSL_VERSION="OpenSSL 3.0.16 11 Feb 2025"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
PKG="$STAGE/pkg"
OPT="$PKG/opt/bambu-cam"
mkdir -p "$OPT" "$PKG/usr/bin" "$PKG/usr/share/applications" \
         "$PKG/usr/share/icons/hicolor/scalable/apps" "$PKG/DEBIAN"

# Relocatable standalone Python (python-build-standalone) via uv
UV_PYTHON_INSTALL_DIR="$STAGE/py" uv python install "cpython-$PY_VERSION-linux-x86_64-gnu" --quiet
PYDIR="$(find "$STAGE/py" -maxdepth 1 -type d -name "cpython-$PY_VERSION-*" | head -1)"
cp -a "$PYDIR" "$OPT/python"
rm -f "$OPT/python/lib/python$PY/EXTERNALLY-MANAGED"
got="$("$OPT/python/bin/python3" -I -c 'import platform, ssl; print(platform.python_version()); print(ssl.OPENSSL_VERSION)')"
[ "$got" = "$PY_VERSION"$'\n'"$OPENSSL_VERSION" ] || { echo "unexpected bundled Python: $got" >&2; exit 1; }
uv pip install --quiet --python "$OPT/python/bin/python3" --break-system-packages \
    --require-hashes --no-deps -r packaging/requirements.txt
find "$OPT/python" -name __pycache__ -type d -prune -exec rm -rf {} +

# Prune Qt parts the widget never loads (QML/Quick, Designer, tools, dev files)
QT="$OPT/python/lib/python$PY/site-packages/PySide6"
rm -rf "$QT"/Qt/qml "$QT"/Qt/translations "$QT"/Qt/metatypes "$QT"/Qt/libexec \
       "$QT"/include "$QT"/typesystems "$QT"/glue "$QT"/scripts \
       "$QT"/assistant "$QT"/designer "$QT"/linguist "$QT"/lupdate "$QT"/lrelease \
       "$QT"/qmlformat "$QT"/qmllint "$QT"/qmlls "$QT"/balsam* "$QT"/Qt/plugins/qmltooling \
       "$QT"/Qt/plugins/designer "$QT"/Qt/plugins/qmllint
find "$QT" -maxdepth 1 -name '*.pyi' -delete
find "$QT" -maxdepth 1 \( -name 'QtQml*' -o -name 'QtQuick*' -o -name 'QtDesigner*' \
     -o -name 'QtUiTools*' -o -name 'QtTest*' -o -name 'QtSql*' -o -name 'QtHelp*' \
     -o -name 'QtConcurrent*' -o -name 'QtXml*' -o -name 'QtPrintSupport*' \) -delete
find "$QT/Qt/lib" \( -name 'libQt6Qml*' -o -name 'libQt6Quick*' -o -name 'libQt6Labs*' \
     -o -name 'libQt6Designer*' -o -name 'libQt6UiTools*' -o -name 'libQt6Test*' \
     -o -name 'libQt6Sql*' -o -name 'libQt6Help*' -o -name 'libQt6ShaderTools*' \
     -o -name 'libQt6Concurrent*' -o -name 'libQt6PrintSupport*' -o -name 'libQt6Xml*' -o -name 'libQt6Lottie*' -o -name 'libQt6Pdf*' -o -name 'libQt6WaylandCompositor*' -o -name 'libQt6WaylandEglCompositor*' \) -delete
find "$QT/Qt/plugins" -name '*sqldriver*' -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$QT"/Qt/plugins/sqldrivers "$QT"/Qt/plugins/printsupport "$QT"/Qt/plugins/vectorimageformats
rm -f "$QT"/libpyside6qml* "$QT"/Qt/plugins/imageformats/libqpdf.so
rm -rf "$QT"/Qt/plugins/wayland-graphics-integration-server "$QT"/Qt/plugins/wayland-hardware-layer-integration
find "$QT/Qt/plugins" \( -name '*compositor*' -o -name '*virtualkeyboard*' \) -delete
rm -f "$QT"/QtLabsStyleKit*
# Keep only the xcb and wayland platforms. Drop the GTK3 theme: it loads all of GTK into memory.
find "$QT/Qt/plugins/platforms" -name '*.so' ! -name 'libqxcb.so' ! -name 'libqwayland.so' -delete
rm -rf "$QT"/Qt/plugins/egldeviceintegrations "$QT"/Qt/plugins/generic \
       "$QT"/Qt/plugins/platformthemes/libqgtk3.so
rm -f "$QT"/Qt/lib/libQt6EglFs* "$QT"/Qt/lib/libQt6EglFSDeviceIntegration*
# Prune the bundled Python: tests, static lib, Tk, pip
PYLIB="$OPT/python/lib/python$PY"
rm -rf "$PYLIB"/test "$PYLIB"/idlelib "$PYLIB"/tkinter "$PYLIB"/turtledemo "$PYLIB"/ensurepip \
       "$PYLIB"/site-packages/pip* "$PYLIB"/config-* "$OPT/python/include" "$OPT/python/share" \
       "$PYLIB"/lib2to3 "$PYLIB"/pydoc_data "$PYLIB"/lib-dynload/_tkinter* "$PYLIB"/lib-dynload/_ctypes_test* \
       "$PYLIB"/lib-dynload/_test*
find "$OPT/python/lib" -maxdepth 1 \( -name 'libtcl*' -o -name 'libtk*' -o -name 'tcl*' -o -name 'tk*' -o -name '*.a' \) -exec rm -rf {} +
# Console scripts and pip launchers keep the build path in their shebang; the widget needs none.
find "$OPT/python/bin" -mindepth 1 ! -name 'python3' ! -name "python$PY" -delete
# The python binary has the interpreter built in; nothing links the shared libpython.
rm -f "$OPT"/python/lib/libpython3*.so*
find "$OPT/python" -type f \( -name '*.so' -o -name '*.so.*' \) -exec strip --strip-unneeded {} + 2>/dev/null

install -m 0644 bambu_cam.py bambu_ca.pem "$OPT/"
install -D -m 0644 -t "$OPT/fonts" fonts/*  # with their licence
install -D -m 0644 -t "$OPT/skills/design-to-print" skills/design-to-print/*  # the agent skill, for users to link
printf '%s\n' "$VERSION" > "$OPT/version"  # the app reads it to check for updates
cat > "$PKG/usr/bin/bambu-cam" <<'SH'
#!/bin/sh
# Fewer malloc arenas: the app has 5 threads, each would get its own.
export MALLOC_ARENA_MAX="${MALLOC_ARENA_MAX:-2}"
exec /opt/bambu-cam/python/bin/python3 -I /opt/bambu-cam/bambu_cam.py "$@"
SH
chmod 0755 "$PKG/usr/bin/bambu-cam"
install -m 0644 packaging/bambu-cam.desktop "$PKG/usr/share/applications/"
install -m 0644 packaging/bambu-cam.svg "$PKG/usr/share/icons/hicolor/scalable/apps/"
for size in 16x16 24x24 32x32 48x48; do  # fewer, thicker layers stay sharp at small sizes
    install -D -m 0644 packaging/bambu-cam-small.svg "$PKG/usr/share/icons/hicolor/$size/apps/bambu-cam.svg"
done

# The package adds its own apt repository, so a downloaded package also gets updates.
# Both are conffiles: apt keeps the changes of the user, and a purge removes them.
install -D -m 0644 packaging/linux/bambu-cam.list "$PKG/etc/apt/sources.list.d/bambu-cam.list"
install -D -m 0644 docs/bambu-cam.gpg "$PKG/etc/apt/keyrings/bambu-cam.gpg"
printf '%s\n' /etc/apt/sources.list.d/bambu-cam.list /etc/apt/keyrings/bambu-cam.gpg > "$PKG/DEBIAN/conffiles"

SIZE_KB="$(du -sk "$PKG" | cut -f1)"
cat > "$PKG/DEBIAN/control" <<CTL
Package: bambu-cam
Version: $VERSION
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: bambu-cam <noreply@localhost>
Installed-Size: $SIZE_KB
Depends: libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxkbcommon-x11-0, libegl1, libgl1, libfontconfig1, libglib2.0-0, libdbus-1-3, libgssapi-krb5-2, libwayland-cursor0, libwayland-egl1
Recommends: ffmpeg, libnotify-bin
Description: Live camera window for Bambu Lab printers
 It stays on top of your work, makes a timelapse of each print, and tells
 you when a print needs you.
 .
 For X1, P1 and A1 printers. Unofficial: not made or endorsed by Bambu Lab.
CTL
cat > "$PKG/DEBIAN/postinst" <<'SH'
#!/bin/sh
set -e
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -qtf /usr/share/icons/hicolor || true
command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
SH
cp "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
cat >> "$PKG/DEBIAN/postinst" <<'SH'
# dpkg keeps the mode of existing directories; 1.7.0 and earlier left them group-writable.
chmod -R go-w /opt/bambu-cam
SH
chmod 0755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"

mkdir -p dist
dpkg-deb --root-owner-group --build -Zxz "$PKG" "dist/bambu-cam_amd64.deb" >/dev/null
# Without its fonts the app starts and looks wrong, so nothing else would show that they are missing.
mkdir "$STAGE/built"
dpkg-deb --fsys-tarfile dist/bambu-cam_amd64.deb | tar x -C "$STAGE/built" ./opt/bambu-cam/fonts
diff -r fonts "$STAGE/built/opt/bambu-cam/fonts"
echo "dist/bambu-cam_amd64.deb"
