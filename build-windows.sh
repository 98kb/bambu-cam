#!/usr/bin/env bash
# Build dist/bambu-cam-setup.exe: the app (PyInstaller folder with Python + PySide6),
# ffmpeg, and an Inno Setup installer. Runs on Windows in Git Bash; needs uv, curl and
# Inno Setup 6 (ISCC, or set ISCC to its path).
# The download links need this file name in every release, so it has no version.
set -euo pipefail
cd "$(dirname "$0")"
VERSION="${VERSION:-1.0.0}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(\+nightly\.[0-9]{8})?$ ]] || { echo "bad VERSION: $VERSION" >&2; exit 1; }
ISCC="${ISCC:-iscc}"
# Exact interpreter build. Bump deliberately; the build stops if the bundled versions differ.
PY_VERSION="3.12.11"
OPENSSL_VERSION="OpenSSL 3.5.4 30 Sep 2025"
# FFmpeg 8.1 LGPL shared build by BtbN/FFmpeg-Builds. Month-end builds stay published.
# Bump deliberately: new tag, file and SHA-256 from the release page.
FFMPEG_URL="https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n8.1.3-1018-g945159fc5b-win64-lgpl-shared-8.1.zip"
FFMPEG_SHA256="ee25bbe9f737686b2184ff119cada3f3db3371e73d9a5839c63feaee84537d4e"
STAGE="build/windows"  # relative: native Windows tools get no MSYS paths
rm -rf "$STAGE"
mkdir -p "$STAGE/ffmpeg" dist

# Python (python-build-standalone via uv, which checks its SHA-256) and pinned packages
uv venv --quiet --python "cpython-$PY_VERSION-windows-x86_64-none" --managed-python "$STAGE/venv"
PY="$STAGE/venv/Scripts/python.exe"
got="$("$PY" -I -c 'import platform, ssl; print(platform.python_version(), ssl.OPENSSL_VERSION)' | tr -d '\r')"
[ "$got" = "$PY_VERSION $OPENSSL_VERSION" ] || { echo "unexpected bundled Python: $got" >&2; exit 1; }
uv pip install --quiet --python "$PY" --require-hashes \
    -r packaging/requirements.txt -r packaging/windows/requirements.txt

# ffmpeg for the X1 camera and the timelapse: ffmpeg.exe and its DLLs go next to bambu-cam.exe
curl -fsSL -o "$STAGE/ffmpeg/ffmpeg.zip" "$FFMPEG_URL"
echo "$FFMPEG_SHA256  $STAGE/ffmpeg/ffmpeg.zip" | sha256sum -c --quiet
"$PY" -I -m zipfile -e "$STAGE/ffmpeg/ffmpeg.zip" "$STAGE/ffmpeg"
FFMPEG="$(echo "$STAGE"/ffmpeg/ffmpeg-*/)"

# App folder. The app reads its version from a file, to check for updates.
printf '%s\n' "$VERSION" > "$STAGE/version"
"$PY" -I packaging/windows/svg2ico.py packaging/bambu-cam.svg packaging/bambu-cam-small.svg "$STAGE/bambu-cam.ico"
"$PY" -I packaging/windows/wizard_pictures.py packaging/bambu-cam.svg packaging/windows/wizard-layers.svg "$STAGE/wizard"
# Only System32 on the PATH: PyInstaller also collects DLLs, such as OpenSSL, that it finds there.
PATH="$(cygpath "$SYSTEMROOT")/System32" ICON="$STAGE/bambu-cam.ico" VERSION_FILE="$STAGE/version" "$PY" -I -m PyInstaller --noconfirm --log-level WARN \
    --distpath "$STAGE/dist" --workpath "$STAGE/work" packaging/windows/bambu-cam.spec
APP="$STAGE/dist/bambu-cam"
"$PY" -I packaging/windows/check_dlls.py "$APP/_internal"
mkdir -p "$APP/licenses"
cp "$FFMPEG/LICENSE.txt" "$APP/licenses/LGPL-3.0.txt"
cp "$FFMPEG"/bin/{ffmpeg.exe,*.dll} "$APP/"
cp LICENSE "$APP/licenses/bambu-cam-LICENSE.txt"
cp packaging/windows/{THIRD-PARTY,GPL-3.0}.txt "$APP/licenses/"
mkdir -p "$APP/skills" && cp -r skills/design-to-print "$APP/skills/"  # the agent skill, for users to link
"$APP/ffmpeg.exe" -hide_banner -loglevel error -version >/dev/null  # all its DLLs load

# Installer. ISCC reads paths relative to the .iss file, so pass absolute Windows paths.
win() { cygpath -w "$PWD/$1"; }
"$ISCC" -Q "-DAppVersion=$VERSION" "-DAppDir=$(win "$APP")" "-DAppIcon=$(win "$STAGE/bambu-cam.ico")" \
    "-DPictures=$(win "$STAGE/wizard")" \
    "-O$(win dist)" packaging/windows/bambu-cam.iss
echo "dist/bambu-cam-setup.exe"
