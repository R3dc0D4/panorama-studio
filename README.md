# Panorama Studio

An open-source desktop tool for turning panorama views or your own photographs into clear, shareable directions and location illustrations.

**Status: early macOS preview (v0.1.0).** Yandex Panorama and Google Street View single-image downloads are supported, as is the local perspective editor. This is not a bulk downloader.

## Features

- Paste a Yandex Maps panorama URL or coordinates to retrieve a panorama.
- Recognize Google Maps / Street View links and allow a user-initiated single panorama download without API keys.
- Choose an available resolution and a destination folder.
- Open a locally available image in the editor.
- Look around a 360° panorama with mouse drag and wheel zoom; select a perspective crop.
- Add arrows, circles, rectangles and text; move, resize and delete annotations; undo/redo.
- Export PNG or JPEG, or copy an image to the macOS clipboard, without changing the original.
- Bundled macOS app build; no system-wide pip install is required at runtime.

## Build on macOS (Apple Silicon)

Requires Homebrew. From a terminal in this folder:

```sh
zsh build_macos.sh
```

The script prepares an isolated `.build-venv`, installs build requirements and creates `dist/Panorama Studio.app`. It may install Homebrew Python and Tkinter if missing.

To run from source instead:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python -m pip install --no-deps streetlevel==0.13.0
.venv/bin/python yandex_panorama_gui.py
```

## Google workflow (no API key)

Open the desired Google Street View panorama in Google Maps and copy the complete URL (with `@latitude,longitude`). Paste it and choose **PANORAMAYI İNDİR**. The app retrieves one panorama on explicit user request. Google panorama IDs and short links without coordinates are not yet resolved for downloading; such links may be opened in a browser. Open a downloaded image with **Görsel Düzenle…** to annotate it. There is no bulk scan, automated archiving or access-control bypass.

## Provider rights and attribution

The MIT license applies **only to this project's source code**, not to maps or imagery provided by Yandex, Google, or others. Follow each provider's applicable terms, copyright notices, and attribution requirements. The local editor should be used with images you have the rights to edit and share. A disclaimer does not itself grant rights to third-party imagery.

The `streetlevel` library is an independent third-party project and is not affiliated with Yandex or Google.

## Roadmap

- Better download progress and preview
- Source attribution and export presets
- Embedded viewer or smoother user-authorized capture workflow where permitted
- Windows and Linux packaging

Contributions and bug reports are welcome through GitHub Issues and Pull Requests.
# Görsel düzenleyici

İndirilen tek panorama **Görsel Düzenleyici** ile açılabilir. 2:1 panoramalarda
**360° perspektif** varsayılan olarak açıktır. **Bakış** aracı ile fareyi
sürükleyerek yöne bakılır; tekerlek ile görüş açısı yakınlaştırılır/uzaklaştırılır.
**Kadraj** aracıyla paylaşılacak alan işaretlenir. Ok, çember, dikdörtgen ve
yazı eklenebilir; **Seç/Taşı** aracıyla nesneler taşınabilir, uçları
çekilerek yeniden boyutlandırılabilir ve silinebilir. Renk, çizgi kalınlığı,
yazı boyutu, geri al/yinele, PNG/JPEG kaydetme ve macOS panosuna kopyalama
desteklenir.

Perspektif çıktısı, bellek kullanımını sınırlandırmak amacıyla en fazla
3840 piksel genişlikte oluşturulur; orijinal panorama dosyası değişmez.
