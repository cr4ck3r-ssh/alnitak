#!/usr/bin/env bash
# Build the macOS app: dist/Alnitak-<version>-macOS-arm64.dmg and its .sha256 file.
#
#   bash packaging/build_macos.sh
#
# Needs: Python with the project installed with the voice extras, PyInstaller and Pillow
# (python -m pip install -e ".[voice]" pyinstaller pillow). Pillow is only used at build time,
# to turn the icon into .icns. The app is ad-hoc signed, not notarized: see the README.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
VERSION="$("$PYTHON" -c 'import alnitak; print(alnitak.__version__)')"
ARCH="$(uname -m)"
echo "Building Alnitak $VERSION for macOS ($ARCH)"
"$PYTHON" -m PyInstaller --clean --noconfirm --distpath dist --workpath build/pyinstaller \
    packaging/alnitak.spec

STAGE=build/dmg
rm -rf "$STAGE"
mkdir -p "$STAGE"
cp -R dist/Alnitak.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"  # drag Alnitak onto it to install

OUT="dist/Alnitak-$VERSION-macOS-$ARCH.dmg"
rm -f "$OUT"
hdiutil create -volname "Alnitak $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$OUT"
(cd dist && shasum -a 256 "$(basename "$OUT")" > "$(basename "$OUT").sha256")
echo "Done: $OUT"
cat "$OUT.sha256"
