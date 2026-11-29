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
mkdir -p .build-wheels .build-repaired
python -m pip download --no-deps --dest .build-wheels 'pyexiv2==2.16.1'
delocate-wheel -v -w .build-repaired .build-wheels/pyexiv2-*.whl
python -m pip install --force-reinstall --no-deps .build-repaired/pyexiv2-*.whl

# Some pyexiv2 binaries still request this versioned @rpath filename.
EXIV2_LIB="$(python -c 'import importlib.util, pathlib; print(pathlib.Path(importlib.util.find_spec("pyexiv2").origin).parent / "lib/libexiv2.dylib")')"
mkdir -p .build-exiv2
cp "$EXIV2_LIB" .build-exiv2/libexiv2.28.dylib
python -m PyInstaller --noconfirm --clean --windowed --name 'Panorama Studio' \
  --collect-all PIL --collect-binaries pyexiv2 \
  --add-binary '.build-exiv2/libexiv2.28.dylib:pyexiv2/lib' \
  yandex_panorama_gui.py

echo ""
echo "Hazır: $(pwd)/dist/Panorama Studio.app"
echo "Uygulamayı /Applications klasörüne taşıyabilirsiniz."
