#!/usr/bin/env bash
# Baut Kortan für Linux (x86_64): Tests -> PyInstaller-Ordner -> AppImage.
# Ergebnis: dist/Kortan-x86_64.AppImage (+ .sha256)
#
# Voraussetzungen (Debian/Ubuntu):
#   sudo apt install python3.12 python3.12-venv tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng \
#                    libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxcb-xinput0 file
# Aufruf im Projektordner:  bash packaging/linux/bauen-linux.sh [--ohne-tests]
set -euo pipefail
cd "$(dirname "$0")/../.."

PY="${PYTHON:-python3.12}"
if [ ! -x .venv-linux/bin/python ]; then
  "$PY" -m venv .venv-linux
  .venv-linux/bin/python -m pip install --upgrade pip -q
  .venv-linux/bin/python -m pip install -r requirements-dev.txt -q
fi
PYV=.venv-linux/bin/python

VERSION="$(tr -d '[:space:]' < VERSION)"
CODE_VERSION="$(PYTHONPATH=src "$PYV" -c 'import kortan; print(kortan.__version__)')"
[ "$VERSION" = "$CODE_VERSION" ] || { echo "VERSION ($VERSION) passt nicht zu kortan.__version__ ($CODE_VERSION)"; exit 1; }

echo "== Modell pruefen"
"$PYV" tools/modell_laden.py

if [ "${1:-}" != "--ohne-tests" ]; then
  echo "== Tests"
  "$PYV" -m pytest -q -p no:cacheprovider
fi

echo "== PyInstaller"
"$PYV" -m PyInstaller kortan.spec --noconfirm --clean --log-level WARN

echo "== AppImage"
APPDIR=build/Kortan.AppDir
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/lib/kortan" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a dist/Kortan/. "$APPDIR/usr/lib/kortan/"
cp LICENSE THIRD-PARTY-NOTICES.md "$APPDIR/usr/lib/kortan/"
cp packaging/linux/AppRun "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"
cp packaging/linux/kortan.desktop "$APPDIR/kortan.desktop"
cp packaging/linux/kortan.desktop "$APPDIR/usr/share/applications/kortan.desktop"
cp assets/kortan.png "$APPDIR/kortan.png"
cp assets/kortan.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/kortan.png"
ln -sf kortan.png "$APPDIR/.DirIcon"

TOOL=build/appimagetool-x86_64.AppImage
if [ ! -x "$TOOL" ]; then
  curl -fsSL -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
fi
OUT=dist/Kortan-x86_64.AppImage
rm -f "$OUT"
# --appimage-extract-and-run: funktioniert auch ohne FUSE (z. B. in CI-Containern)
ARCH=x86_64 VERSION="$VERSION" "$TOOL" --appimage-extract-and-run --no-appstream "$APPDIR" "$OUT"
chmod +x "$OUT"
(cd dist && sha256sum Kortan-x86_64.AppImage > Kortan-x86_64.AppImage.sha256)
echo "Fertig: $OUT ($(du -h "$OUT" | cut -f1))"
cat dist/Kortan-x86_64.AppImage.sha256
