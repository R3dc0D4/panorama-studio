"""Perspective framing and non-destructive annotation editor."""
import copy
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk
from panorama_projection import is_panorama_size, perspective


class PanoramaEditor(tk.Toplevel):
    def __init__(self, parent, image_path):
        super().__init__(parent)
        self.path = Path(image_path)
        with Image.open(self.path) as img:
            self.original_size = img.size
            self.source = img.convert("RGB")
        self.source.thumbnail((3072, 1536), Image.Resampling.LANCZOS)
        self.panorama = is_panorama_size(self.original_size)
        # Yandex's partial-height panoramas often have the horizon below the
        # image midpoint. Full 2:1 panoramas remain centered like Google.
        self.partial_panorama = self.panorama and self.original_size[0] / self.original_size[1] > 2.2
        self.horizon = tk.DoubleVar(value=.73 if self.partial_panorama else .5)
        self.perspective = tk.BooleanVar(value=self.panorama)
        self.title("Panorama Studio — Görsel Düzenleyici")
        self.geometry("1150x780")
        self.minsize(750, 490)
        self.mode = tk.StringVar(value="look" if self.panorama else "crop")
        self.color = "#ff493d"
        self.stroke = tk.IntVar(value=4)
        self.fontsize = tk.IntVar(value=24)
        self.yaw = 0.0; self.pitch = 0.0; self.fov = 70.0 if self.partial_panorama else 85.0
        self.shapes = []; self.crop = None; self.selected = None
        self.history = []; self.future = []
        self.drag = None; self.preview = None; self.cached = None
        self.offset = (0, 0); self.size = (1, 1)
        self._build_ui()
        self.after(120, self.redraw)

    def _build_ui(self):
        bar = ttk.Frame(self, padding=7); bar.pack(fill="x")
        for label, mode in (("Bakış", "look"), ("Seç/Taşı", "select"), ("Kadraj", "crop"),
                            ("Ok", "arrow"), ("Çember", "circle"), ("Dikdörtgen", "rect")):
            ttk.Radiobutton(bar, text=label, value=mode, variable=self.mode).pack(side="left", padx=3)
        ttk.Button(bar, text="Yazı Ekle", command=self.add_text).pack(side="left", padx=5)
        ttk.Button(bar, text="Renk", command=self.pick_color).pack(side="left")
        ttk.Label(bar, text="Çizgi").pack(side="left", padx=3)
        ttk.Spinbox(bar, from_=1, to=16, width=3, textvariable=self.stroke).pack(side="left")
        ttk.Label(bar, text="Yazı").pack(side="left", padx=3)
        ttk.Spinbox(bar, from_=12, to=90, width=3, textvariable=self.fontsize).pack(side="left")
        tools = ttk.Frame(self, padding=(8, 2)); tools.pack(fill="x")
        toggle = ttk.Checkbutton(tools, text="360° perspektif", variable=self.perspective, command=self.toggle)
        toggle.pack(side="left")
        if not self.panorama:
            toggle.configure(state="disabled")
        ttk.Button(tools, text="Geri Al", command=self.undo).pack(side="left", padx=5)
        ttk.Button(tools, text="Yinele", command=self.redo).pack(side="left")
        ttk.Button(tools, text="Seçileni Sil", command=self.delete).pack(side="left", padx=5)
        ttk.Button(tools, text="Sıfırla", command=self.reset).pack(side="left")
        if self.partial_panorama:
            ttk.Label(tools, text="Ufuk hizası").pack(side="left", padx=(12, 3))
            ttk.Scale(tools, from_=.4, to=.85, variable=self.horizon,
                      command=lambda _: self.redraw(), length=125).pack(side="left")
        ttk.Button(tools, text="Panoya Kopyala", command=self.copy_image).pack(side="right", padx=3)
        ttk.Button(tools, text="PNG/JPEG Kaydet…", command=self.export).pack(side="right", padx=5)
        self.canvas = tk.Canvas(self, bg="#23272d", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.canvas.bind("<Configure>", lambda _: self.after(80, self.redraw))
        self.canvas.bind("<ButtonPress-1>", self.down)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.up)
        self.canvas.bind("<MouseWheel>", lambda e: self.zoom(-1 if e.delta > 0 else 1))
        self.canvas.bind("<Button-4>", lambda _: self.zoom(-1))
        self.canvas.bind("<Button-5>", lambda _: self.zoom(1))
        for key in ("<Command-z>", "<Control-z>"):
            self.bind(key, lambda _: self.undo())
        for key in ("<Command-Shift-z>", "<Control-Shift-z>"):
            self.bind(key, lambda _: self.redo())
        for key in ("<Delete>", "<BackSpace>"):
            self.bind(key, lambda _: self.delete())
        self.note = tk.StringVar(value="Bakış: sürükleyerek yön değiştir, tekerlekle yakınlaş • Kadraj: sürükleyerek seç")
        ttk.Label(self, textvariable=self.note, padding=7).pack(fill="x")

    def state(self):
        return copy.deepcopy((self.shapes, self.crop, self.yaw, self.pitch, self.fov, self.perspective.get()))

    def checkpoint(self):
        self.history.append(self.state()); self.history = self.history[-60:]
        self.future.clear()

    def restore(self, state):
        self.shapes, self.crop, self.yaw, self.pitch, self.fov, enabled = copy.deepcopy(state)
        self.perspective.set(enabled); self.selected = None; self.cached = None
        self.redraw()

    def undo(self):
        if self.history:
            self.future.append(self.state())
            self.restore(self.history.pop())

    def redo(self):
        if self.future:
            self.history.append(self.state())
            self.restore(self.future.pop())

    def reset(self):
        self.checkpoint()
        self.shapes = []; self.crop = None; self.selected = None
        self.yaw = self.pitch = 0.0
        self.fov = 70.0 if self.partial_panorama else 85.0
        self.horizon.set(.73 if self.partial_panorama else .5)
        self.cached = None; self.redraw()

    def toggle(self):
        previous = list(self.state())
        previous[-1] = not self.perspective.get()
        self.history.append(tuple(previous)); self.history = self.history[-60:]
        self.future.clear()
        self.shapes = []; self.crop = None; self.selected = None
        self.cached = None; self.redraw()

    def pick_color(self):
        result = colorchooser.askcolor(color=self.color, parent=self)[1]
        if result:
            self.color = result
            if self.selected is not None:
                self.checkpoint()
                self.shapes[self.selected]["color"] = result
                self.redraw()

    def redraw(self):
        cw, ch = self.canvas.winfo_width()-12, self.canvas.winfo_height()-12
        if cw < 30 or ch < 30:
            return
        ratio = 16/9 if self.perspective.get() else self.original_size[0]/self.original_size[1]
        w = max(1, min(cw, round(ch*ratio)))
        h = max(1, round(w/ratio))
        self.size = (w, h)
        self.offset = ((self.canvas.winfo_width()-w)//2, (self.canvas.winfo_height()-h)//2)
        key = (w, h, self.perspective.get(), round(self.yaw, 2), round(self.pitch, 2),
               round(self.fov, 2), round(self.horizon.get(), 3))
        if self.cached != key:
            view = (perspective(self.source, w, h, self.yaw, self.pitch, self.fov,
                                horizon=self.horizon.get()) if self.perspective.get()
                    else self.source.resize((w, h), Image.Resampling.LANCZOS))
            self.preview = ImageTk.PhotoImage(view)
            self.cached = key
        self.canvas.delete("all")
        self.canvas.create_image(*self.offset, anchor="nw", image=self.preview)
        if self.crop:
            self.rect(self.crop, "#f2d354", 2, dash=(6, 4))
        for i, shape in enumerate(self.shapes):
            self.paint(shape, i == self.selected)
        if self.drag and self.drag["kind"] in ("crop", "arrow", "circle", "rect"):
            points = [self.drag["start"], self.drag["end"]]
            if self.drag["kind"] == "crop":
                self.rect(points, "#f2d354", 2)
            else:
                self.paint(dict(kind=self.drag["kind"], points=points, color=self.color, width=self.stroke.get()))

    def screen(self, point):
        return (self.offset[0]+point[0]*self.size[0], self.offset[1]+point[1]*self.size[1])

    def point(self, event):
        return (max(0, min(1, (event.x-self.offset[0])/self.size[0])),
                max(0, min(1, (event.y-self.offset[1])/self.size[1])))

    def rect(self, points, color, width, **kwargs):
        a, b = [self.screen(p) for p in points]
        self.canvas.create_rectangle(*a, *b, outline=color, width=width, **kwargs)

    def paint(self, shape, selected=False):
        kind = shape["kind"]; color = shape["color"]; width = shape.get("width", 4)
        a = self.screen(shape["points"][0])
        if kind == "text":
            self.canvas.create_text(*a, text=shape["text"], anchor="nw", fill=color,
                                    font=("Helvetica", shape.get("size", 24), "bold"))
        else:
            b = self.screen(shape["points"][1])
            if kind == "arrow":
                self.canvas.create_line(*a, *b, fill=color, width=width, arrow="last",
                                        arrowshape=(width*4, width*5, width*2))
            elif kind == "circle":
                self.canvas.create_oval(*a, *b, outline=color, width=width)
            else:
                self.rect(shape["points"], color, width)
        if selected:
            for p in shape["points"]:
                x, y = self.screen(p)
                self.canvas.create_rectangle(x-5, y-5, x+5, y+5, fill="white", outline="#24282d")

    def hit(self, point):
        px, py = self.screen(point)
        for i in range(len(self.shapes)-1, -1, -1):
            shape = self.shapes[i]; a = self.screen(shape["points"][0])
            if shape["kind"] == "text":
                if a[0]-8 <= px <= a[0]+max(60, len(shape["text"])*shape.get("size", 24)*.6) and a[1]-8 <= py <= a[1]+shape.get("size", 24)*1.7:
                    return i, "move"
                continue
            b = self.screen(shape["points"][1])
            if math.dist((px, py), b) < 16:
                return i, "resize"
            if min(a[0],b[0])-10 <= px <= max(a[0],b[0])+10 and min(a[1],b[1])-10 <= py <= max(a[1],b[1])+10:
                return i, "move"
        return None, None

    def down(self, event):
        pos = self.point(event); mode = self.mode.get()
        if mode == "select":
            self.selected, mode = self.hit(pos)
            self.drag = dict(kind=mode, start=pos, before=self.state()) if mode else None
            self.redraw()
            return
        self.drag = dict(kind=mode, start=pos, end=pos, before=self.state(), xy=(event.x, event.y))

    def move(self, event):
        if not self.drag:
            return
        pos = self.point(event); kind = self.drag["kind"]
        if kind == "look":
            if not self.perspective.get():
                return
            dx = event.x-self.drag["xy"][0]; dy = event.y-self.drag["xy"][1]
            self.yaw = (self.drag["before"][2]-dx*self.fov/self.size[0]) % 360
            self.pitch = max(-85, min(85, self.drag["before"][3]+dy*self.fov/self.size[0]))
        elif kind in ("move", "resize") and self.selected is not None:
            shape = copy.deepcopy(self.drag["before"][0][self.selected])
            dx = pos[0]-self.drag["start"][0]; dy = pos[1]-self.drag["start"][1]
            if kind == "resize":
                x,y = shape["points"][-1]
                shape["points"][-1] = (max(0,min(1,x+dx)), max(0,min(1,y+dy)))
            else:
                shape["points"] = [(max(0,min(1,x+dx)), max(0,min(1,y+dy))) for x,y in shape["points"]]
            self.shapes[self.selected] = shape
        else:
            self.drag["end"] = pos
        self.redraw()

    def up(self, event):
        if not self.drag:
            return
        before = self.drag["before"]; kind = self.drag["kind"]; end = self.point(event)
        if kind in ("crop", "arrow", "circle", "rect"):
            start = self.drag["start"]
            if math.dist(self.screen(start), self.screen(end)) >= 12:
                if kind == "crop":
                    self.crop = (start, end)
                else:
                    self.shapes.append(dict(kind=kind, points=[start,end], color=self.color, width=self.stroke.get()))
        self.drag = None
        if before != self.state():
            self.history.append(before); self.history = self.history[-60:]; self.future.clear()
        self.redraw()

    def zoom(self, direction):
        if self.perspective.get():
            self.checkpoint()
            self.fov = max(25, min(120, self.fov*(1.1 if direction > 0 else .9)))
            self.redraw()

    def add_text(self):
        value = simpledialog.askstring("Yazı Ekle", "Açıklama:", parent=self)
        if value:
            self.checkpoint()
            self.shapes.append(dict(kind="text", points=[(.25,.3)], text=value[:120],
                                    color=self.color, size=self.fontsize.get()))
            self.selected = len(self.shapes)-1; self.mode.set("select"); self.redraw()

    def delete(self):
        if self.selected is not None:
            self.checkpoint()
            del self.shapes[self.selected]
            self.selected = None; self.redraw()

    @staticmethod
    def font(size):
        for path in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
        return ImageFont.load_default()

    def compose(self):
        if self.perspective.get():
            w = 3840; h = round(w*self.size[1]/self.size[0])
            with Image.open(self.path) as src:
                output = perspective(src, w, h, self.yaw, self.pitch, self.fov,
                                     horizon=self.horizon.get())
        else:
            with Image.open(self.path) as src:
                output = src.convert("RGB")
            w, h = output.size
        if self.crop:
            a,b = self.crop
            bounds = (round(min(a[0],b[0])*w),round(min(a[1],b[1])*h),
                      round(max(a[0],b[0])*w),round(max(a[1],b[1])*h))
        else:
            bounds = (0,0,w,h)
        if bounds[2]-bounds[0] < 20 or bounds[3]-bounds[1] < 20:
            raise ValueError("Kadraj çok küçük")
        output = output.crop(bounds)
        draw = ImageDraw.Draw(output)
        factor = w/max(1,self.size[0])
        for shape in self.shapes:
            pts = [(round(x*w)-bounds[0],round(y*h)-bounds[1]) for x,y in shape["points"]]
            color = shape["color"]; line = max(1,round(shape.get("width",4)*factor))
            kind = shape["kind"]
            if kind == "text":
                draw.text(pts[0], shape["text"], fill=color,
                          font=self.font(max(12,round(shape.get("size",24)*factor))),
                          stroke_width=max(1,round(factor)), stroke_fill="white")
            elif kind in ("circle", "rect"):
                a,b = pts
                box = (min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
                if kind == "circle": draw.ellipse(box, outline=color, width=line)
                else: draw.rectangle(box, outline=color, width=line)
            else:
                a,b = pts
                draw.line((a,b),fill=color,width=line)
                theta = math.atan2(b[1]-a[1],b[0]-a[0])
                for sign in (-1,1):
                    t = theta+sign*.55
                    draw.line((b,(round(b[0]-math.cos(t)*line*5),round(b[1]-math.sin(t)*line*5))),
                              fill=color,width=line)
        return output

    def export(self):
        filename = filedialog.asksaveasfilename(parent=self, defaultextension=".png",
                     initialfile=self.path.stem+"_paylasim.png",
                     filetypes=[("PNG","*.png"),("JPEG","*.jpg *.jpeg")])
        if not filename:
            return
        try:
            output = self.compose()
            if Path(filename).suffix.lower() in (".jpg",".jpeg"):
                output.save(filename,"JPEG",quality=94,optimize=True)
            else:
                output.save(filename,"PNG",optimize=True)
            self.note.set(f"Kaydedildi: {filename} ({output.width}×{output.height})")
        except Exception as exc:
            messagebox.showerror("Kaydetme hatası",str(exc),parent=self)

    def copy_image(self):
        if sys.platform != "darwin":
            messagebox.showinfo("Pano","Görsel panosu macOS üzerinde destekleniyor.",parent=self)
            return
        try:
            with tempfile.TemporaryDirectory(prefix="panorama-clipboard-") as folder:
                path = str(Path(folder)/"image.png")
                self.compose().save(path,"PNG")
                script = ("ObjC.import('AppKit'); var image=$.NSImage.alloc.initWithContentsOfFile($("
                          + repr(path) + ")); var board=$.NSPasteboard.generalPasteboard;"
                          + " board.clearContents; board.writeObjects($([image]));")
                proc = subprocess.run(["osascript","-l","JavaScript","-e",script],
                                      capture_output=True,text=True,timeout=30)
                if proc.returncode:
                    raise RuntimeError(proc.stderr.strip())
            self.note.set("Görsel panoya kopyalandı")
        except Exception as exc:
            messagebox.showerror("Pano hatası",str(exc),parent=self)
