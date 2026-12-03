#!/usr/bin/env bash
# Build the Linux app: dist/Alnitak-<version>-x86_64.AppImage and its .sha256 file.
#
#   bash packaging/build_linux.sh
#
# Needs: Python with the project installed with the voice extras and PyInstaller
# (python -m pip install -e ".[voice]" pyinstaller) and the PortAudio library
# (sudo apt install libportaudio2), which is bundled into the AppImage.
# Downloads appimagetool 1.9.1 once and refuses it unless its SHA-256 matches.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage"
TOOL_SHA256="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"

VERSION="$("$PYTHON" -c 'import alnitak; print(alnitak.__version__)')"
echo "Building Alnitak $VERSION for Linux"
"$PYTHON" -m PyInstaller --clean --noconfirm --distpath dist --workpath build/pyinstaller \
    packaging/alnitak.spec

APPDIR=build/Alnitak.AppDir
rm -rf "$APPDIR"
mkdir -p "$APPDIR"
cp -a dist/Alnitak/. "$APPDIR/"
cp src/alnitak/assets/alnitak.png "$APPDIR/alnitak.png"
cp packaging/linux/alnitak.desktop "$APPDIR/alnitak.desktop"
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
exec "$(dirname "$(readlink -f "$0")")/Alnitak" "$@"
EOF
chmod +x "$APPDIR/AppRun"

TOOL=build/appimagetool-1.9.1
if [ ! -f "$TOOL" ]; then
    curl -fsSL -o "$TOOL" "$TOOL_URL"
fi
echo "$TOOL_SHA256  $TOOL" | sha256sum -c -
chmod +x "$TOOL"

OUT="dist/Alnitak-$VERSION-x86_64.AppImage"
# Extract-and-run: CI machines have no FUSE.
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$TOOL" --no-appstream "$APPDIR" "$OUT"
(cd dist && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256")
echo "Done: $OUT"
cat "$OUT.sha256"
