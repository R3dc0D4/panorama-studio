#!/bin/zsh
# Build a self-contained Apple Silicon Yandex Panorama Downloader.app.
set -euo pipefail
cd "${0:A:h}"

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew bulunamadı. Önce https://brew.sh adresinden kurun."
  exit 1
fi

BREW_PREFIX="$(brew --prefix)"
if [[ ! -x "$BREW_PREFIX/bin/python3" ]]; then
  echo "Python 3 eksik. Homebrew ile kurulacak."
  brew install python
fi

PY="${PANORAMA_PYTHON:-$BREW_PREFIX/bin/python3}"
if [[ ! -x "$PY" ]]; then
  echo "Python bulunamadı: $PY"
  exit 1
fi
if ! "$PY" -c 'import tkinter' >/dev/null 2>&1; then
  if [[ -n "${PANORAMA_PYTHON:-}" ]]; then
    echo "Seçilen Python sürümünde tkinter eksik: $PY"
    exit 1
  fi
  echo "Tkinter eksik. Homebrew python-tk kurulacak."
  brew install python-tk
fi
if [[ ! -d .build-venv ]]; then
  "$PY" -m venv .build-venv
fi
source .build-venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
python -m pip install --no-deps streetlevel==0.13.0

# pyexiv2's macOS wheel links against Homebrew libraries (inih, brotli,
# gettext). Repair the wheel so those libraries travel with the application.
brew install inih brotli gettext
python -m pip install 'delocate>=0.13,<1'
PYEXIV2_DIR="$(python -c 'import importlib.util, pathlib; print(pathlib.Path(importlib.util.find_spec("pyexiv2").origin).parent)')"
EXIV2_LIB="$PYEXIV2_DIR/lib/libexiv2.dylib"
# The wheel refers to a versioned @rpath library which it does not actually
# ship. Point both binaries to the adjacent, existing library before repair.
install_name_tool -change '@rpath/libexiv2.28.dylib' '@loader_path/libexiv2.dylib' \
  "$PYEXIV2_DIR/lib/exiv2api.so"
install_name_tool -change '@rpath/libexiv2.28.dylib' '@loader_path/libexiv2.dylib' \
  "$EXIV2_LIB"
python -c 'import sys; from delocate.delocating import delocate_path; delocate_path(sys.argv[1], sys.argv[1] + "/.dylibs")' "$PYEXIV2_DIR"

mkdir -p .build-exiv2
cp "$EXIV2_LIB" .build-exiv2/libexiv2.28.dylib
python -m PyInstaller --noconfirm --clean --windowed --name 'Panorama Studio' \
  --collect-all PIL --collect-binaries pyexiv2 --collect-data certifi \
  --add-binary '.build-exiv2/libexiv2.28.dylib:pyexiv2/lib' \
  yandex_panorama_gui.py

# PyInstaller's macOS bundle otherwise shows 0.0.0 in Finder > Get Info
# and the system About dialog. Use a release-supplied version when available.
APP_VERSION="${PANORAMA_VERSION:-0.1.5}"
if [[ ! "$APP_VERSION" =~ ^[0-9]+[.][0-9]+[.][0-9]+$ ]]; then
  echo "Geçersiz uygulama sürümü: $APP_VERSION"
  exit 1
fi
APP_PLIST='dist/Panorama Studio.app/Contents/Info.plist'
# PyInstaller versions differ in which keys they pre-populate.
for VERSION_KEY in CFBundleShortVersionString CFBundleVersion; do
  if /usr/libexec/PlistBuddy -c "Print :$VERSION_KEY" "$APP_PLIST" >/dev/null 2>&1; then
    /usr/libexec/PlistBuddy -c "Set :$VERSION_KEY $APP_VERSION" "$APP_PLIST"
  else
    /usr/libexec/PlistBuddy -c "Add :$VERSION_KEY string $APP_VERSION" "$APP_PLIST"
  fi
done
/usr/bin/plutil -lint "$APP_PLIST"

echo ""
echo "Hazır: $(pwd)/dist/Panorama Studio.app"
echo "Uygulamayı /Applications klasörüne taşıyabilirsiniz."
