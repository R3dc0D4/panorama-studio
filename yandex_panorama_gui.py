#!/usr/bin/env python3
"""Yandex panorama downloader with a small macOS-friendly Tk interface.

Install: python3 -m pip install streetlevel pillow requests
Run:     python3 yandex_panorama_gui.py
"""
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import importlib.util
import ssl
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import parse_qs, unquote, urlparse
from panorama_editor import PanoramaEditor
from google_viewer import google_coordinates, provider_for_url


EXAMPLE = "https://yandex.com.tr/maps/?panorama%5Bpoint%5D=27.256962%2C36.983768"


def configure_tls_certificates():
    """Use a bundled CA store for HTTPS in a frozen macOS application.

    Homebrew's Python can find certificates on the build machine while the
    frozen executable cannot rely on the same paths on another Mac.
    """
    if getattr(sys, "frozen", False):
        import certifi
        ca_file = certifi.where()
        os.environ["SSL_CERT_FILE"] = ca_file
        os.environ["REQUESTS_CA_BUNDLE"] = ca_file
        ssl.create_default_context(cafile=ca_file)


def identify(value):
    """Return ('id', string) or ('coords', (latitude, longitude))."""
    value = value.strip()
    if not value:
        raise ValueError("Boş bağlantı")
    if re.fullmatch(r"[\w-]+(?:_[\w-]+)+", value) and "://" not in value:
        return "id", value
    if "://" not in value and "," in value:
        lon, lat = map(float, value.split(",", 1))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return "coords", (lat, lon)
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not (parsed.hostname or "").endswith(("yandex.ru", "yandex.com", "yandex.com.tr", "yandex.kz")):
        raise ValueError("Yandex Maps bağlantısı, panorama ID veya 'boylam,enlem' girin")
    params = parse_qs(parsed.query)
    point = (params.get("panorama[point]") or params.get("ll") or [None])[0]
    if point:
        lon, lat = map(float, unquote(point).split(",", 1))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return "coords", (lat, lon)
    pano_id = (params.get("panorama[id]") or params.get("panoid") or [None])[0]
    if pano_id:
        return "id", pano_id
    raise ValueError("Bağlantıda panorama[point], ll veya panorama[id] bulunamadı")


class App:
    def __init__(self, root):
        self.root = root
        root.title("Panorama Studio")
        root.geometry("820x640")
        root.minsize(700, 540)
        self.events = queue.Queue()
        self.running = False
        self.stop_requested = False
        self.folder = tk.StringVar(value=str(Path.home() / "Downloads" / "Yandex Panoramalar"))
        self.zoom = tk.StringVar(value="0")
        self.status = tk.StringVar(value="Hazır — bağlantıları satır satır yapıştırın")
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Panorama Studio", font=("Helvetica", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Yandex veya Google Maps bağlantısını aşağıya yapıştırın. Servis otomatik tanınır.").pack(anchor="w", pady=(6, 9))
        url_box = ttk.LabelFrame(frame, text="1. HARİTA / PANORAMA BAĞLANTISI", padding=10)
        url_box.pack(fill="x", pady=(0, 10))
        self.input = tk.Text(url_box, height=4, wrap="word", undo=True, font=("Helvetica", 12))
        self.input.pack(fill="x", pady=(3, 8))
        url_buttons = ttk.Frame(url_box)
        url_buttons.pack(fill="x")
        ttk.Button(url_buttons, text="📋 Panodan Yapıştır", command=self.paste_url).pack(side="left")
        ttk.Button(url_buttons, text="Temizle", command=lambda: self.input.delete("1.0", "end")).pack(side="left", padx=8)
        ttk.Button(url_buttons, text="Google / Yandex'te Aç", command=self.open_map).pack(side="left", padx=8)
        ttk.Label(url_buttons, text="Bir bağlantı seçin — işlem kullanıcı tarafından başlatılır.").pack(side="right")
        ttk.Label(frame, text="Örnek: " + EXAMPLE, foreground="gray").pack(anchor="w", pady=(0, 5))
        r = ttk.Frame(frame)
        r.pack(fill="x", pady=(13, 5))
        ttk.Label(r, text="2. Kalite:").pack(side="left")
        ttk.Combobox(r, textvariable=self.zoom, values=["0", "1", "2", "3", "4"], state="readonly", width=5).pack(side="left", padx=8)
        ttk.Label(r, text="0 = en yüksek kalite; 4 = en düşük").pack(side="left")
        r2 = ttk.Frame(frame)
        r2.pack(fill="x", pady=7)
        ttk.Label(r2, text="3. Kayıt klasörü:").pack(side="left")
        ttk.Entry(r2, textvariable=self.folder).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(r2, text="Seç…", command=self.choose_folder).pack(side="left")
        actions = ttk.Frame(frame)
        actions.pack(fill="x", pady=9)
        self.start_button = ttk.Button(actions, text="4. PANORAMAYI İNDİR", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="İptal İste", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=8)
        ttk.Button(actions, text="Klasörü Aç", command=self.open_folder).pack(side="right")
        ttk.Button(actions, text="Görsel Düzenle…", command=self.open_editor).pack(side="right", padx=8)
        ttk.Button(actions, text="Google Kullanımı", command=self.google_help).pack(side="right", padx=8)
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.pack(fill="x", pady=6)
        ttk.Label(frame, textvariable=self.status).pack(anchor="w")
        self.log = tk.Text(frame, height=9, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=(8, 0))
        root.after(100, self.poll)
        root.after(350, self.first_run_check)

    def paste_url(self):
        try:
            value = self.root.clipboard_get().strip()
        except tk.TclError:
            messagebox.showwarning("Pano boş", "Panoda metin bulunamadı")
            return
        if not value:
            return
        existing = self.input.get("1.0", "end").strip()
        self.input.insert("end", ("\n" if existing else "") + value)
        self.input.see("end")
        self.input.focus_set()

    def open_map(self):
        lines = [line.strip() for line in self.input.get("1.0", "end").splitlines() if line.strip()]
        if not lines:
            messagebox.showwarning("Bağlantı gerekli", "Önce bir Google veya Yandex Maps bağlantısı yapıştırın")
            return
        link = lines[0]
        source = provider_for_url(link)
        if source is None:
            messagebox.showwarning("Bağlantı tanınmadı", "Google Maps veya Yandex Maps URL'si girin")
            return
        webbrowser.open(link)
        self.status.set(f"{source.title()} Maps varsayılan tarayıcıda açıldı")

    def google_help(self):
        messagebox.showinfo(
            "Google Street View — Tek panorama",
            "Google Street View bağlantısını yapıştırın ve 'PANORAMAYI İNDİR' düğmesine tıklayın.\n\n"
            "Bu özellik, kullanıcı isteğiyle tek panorama indirir; API anahtarı kullanmaz. "
            "Toplu tarama, otomatik arşivleme veya erişim engeli aşma içermez.\n\n"
            "Google içeriğinin kullanım koşullarına ve telif/atıf yükümlülüklerine uymak kullanıcı sorumluluğundadır."
        )

    def first_run_check(self):
        """Inform the user of bundled dependencies and check output permissions."""
        missing = [name for name in ("streetlevel", "PIL", "requests") if importlib.util.find_spec(name) is None]
        target = Path(self.folder.get()).expanduser()
        try:
            target.mkdir(parents=True, exist_ok=True)
            writable = os.access(target, os.W_OK)
        except OSError:
            writable = False
        if missing:
            messagebox.showerror("İlk açılış denetimi", "Eksik bileşenler: " + ", ".join(missing) + "\n\nUygulama paketini yeniden kurun. Ana macOS Python ortamına otomatik müdahale edilmeyecek.")
            self.status.set("Eksik bağımlılık — yeniden kurulum gerekli")
            self.start_button.configure(state="disabled")
        elif not writable:
            messagebox.showwarning("İlk açılış denetimi", "İndirme klasörüne yazılamıyor. Lütfen başka klasör seçin.")
        else:
            self.log.configure(state="normal")
            self.log.insert("end", "İlk açılış kontrolü: Python motoru, panorama kütüphanesi ve kayıt klasörü hazır.\n")
            self.log.configure(state="disabled")

    def choose_folder(self):
        result = filedialog.askdirectory(initialdir=str(Path.home()))
        if result:
            self.folder.set(result)

    def open_editor(self):
        selected = filedialog.askopenfilename(title="Düzenlenecek panorama veya fotoğraf", initialdir=self.folder.get(), filetypes=[("Görseller", "*.jpg *.jpeg *.png"), ("Tüm dosyalar", "*.*")])
        if selected:
            try:
                PanoramaEditor(self.root, selected)
            except Exception as exc:
                messagebox.showerror("Görsel açılamadı", str(exc))

    def open_folder(self):
        p = Path(self.folder.get()).expanduser()
        p.mkdir(parents=True, exist_ok=True)
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(p)])
        elif os.name == "nt":
            os.startfile(str(p))
        else:
            subprocess.Popen(["xdg-open", str(p)])

    def stop(self):
        self.stop_requested = True
        self.status.set("Mevcut indirme bitince duracak…")

    def start(self):
        if self.running:
            return
        lines = [x.strip() for x in self.input.get("1.0", "end").splitlines() if x.strip()]
        if not lines:
            messagebox.showwarning("Eksik bilgi", "En az bir bağlantı girin")
            return
        if len(lines) != 1:
            messagebox.showwarning("Tek panorama", "Bu sürümde her işlem için yalnızca bir bağlantı kabul ediliyor. Lütfen diğer satırları kaldırın.")
            return
        output = Path(self.folder.get()).expanduser()
        try:
            output.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Klasör hatası", str(exc))
            return
        self.running = True
        self.stop_requested = False
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.progress.configure(maximum=1, value=0)
        threading.Thread(target=self.worker, args=(lines[0], output, int(self.zoom.get())), daemon=True).start()

    def worker(self, link, output, zoom):
        try:
            from streetlevel import streetview, yandex
        except Exception as exc:
            self.events.put(("log", f"İNDİRME MOTORU HATASI: {type(exc).__name__}: {exc}"))
            self.events.put(("status", "İndirme motoru yüklenemedi — hata kaydına bakın"))
            self.events.put(("done", None))
            return
        source = provider_for_url(link) or "yandex"
        self.events.put(("log", f"{source.title()} indirme başladı — kalite {zoom}"))
        self.events.put(("status", "Panorama bilgileri alınıyor…"))
        try:
            if source == "google":
                lat, lon = google_coordinates(link)
                pano = streetview.find_panorama(lat, lon)
                engine = streetview
                engine_zoom = max(0, 5 - zoom)
            else:
                kind, data = identify(link)
                pano = yandex.find_panorama_by_id(data) if kind == "id" else yandex.find_panorama(*data)
                engine = yandex
                engine_zoom = zoom
            if pano is None:
                raise ValueError("Bu konumda panorama bulunamadı")
            dimensions = pano.image_sizes or []
            # Yandex indices are highest-first; Google indices are lowest-first.
            index = min(engine_zoom, len(dimensions) - 1) if dimensions else 0
            selected = dimensions[index] if dimensions else None
            size = f" ({selected.x}×{selected.y})" if selected else ""
            safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", pano.id)
            target = output / f"{source}_{safe_id}_q{zoom}.jpg"
            if target.exists():
                self.events.put(("log", f"Zaten var: {target.name}"))
            elif self.stop_requested:
                self.events.put(("log", "İşlem iptal edildi"))
            else:
                self.events.put(("status", f"İndiriliyor{size}…"))
                self.events.put(("log", f"Panorama: {pano.id}{size} — konum: {pano.lat}, {pano.lon}"))
                partial = output / f".{target.stem}.partial.jpg"
                try:
                    engine.download_panorama(pano, str(partial), zoom=engine_zoom, pil_args={"quality": 95})
                    partial.replace(target)
                finally:
                    if partial.exists():
                        partial.unlink()
                self.events.put(("log", f"Kaydedildi: {target.name} ({target.stat().st_size / 1048576:.1f} MB)"))
            self.events.put(("progress", 1))
            self.events.put(("status", "İşlem tamamlandı"))
        except Exception as exc:
            self.events.put(("log", f"HATA: {type(exc).__name__}: {exc}"))
            self.events.put(("status", "İndirme başarısız — hata kaydına bakın"))
        self.events.put(("done", None))

    def poll(self):
        try:
            while True:
                action, value = self.events.get_nowait()
                if action == "log":
                    self.log.configure(state="normal")
                    self.log.insert("end", value + "\n")
                    self.log.see("end")
                    self.log.configure(state="disabled")
                elif action == "status":
                    self.status.set(value)
                elif action == "progress":
                    self.progress.configure(value=value)
                elif action == "done":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(100, self.poll)


if __name__ == "__main__":
    configure_tls_certificates()
    if "--bundle-check" in sys.argv:
        # Executed inside the frozen .app by CI, before creating any GUI window.
        from streetlevel import streetview, yandex
        import pyexiv2
        print("Panorama Studio bundle dependencies OK", pyexiv2.__version__)
        sys.exit(0)
    window = tk.Tk()
    App(window)
    window.mainloop()
