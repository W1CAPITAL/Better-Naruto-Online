"""Live, read-only views of the installed client. No game data or network access."""
import ctypes as C
from ctypes import wintypes as W
import logging
from pathlib import Path
import tkinter as tk
from visual import MENU, CARD, ACCENT, GREEN, FG, DIM

CLIENT = Path(r"C:\Program Files (x86)\Naruto Online\Naruto Online.exe")
LOG = logging.getLogger("local-lab")
# Window pixels measured on the 1360 x 728 map screen, launcher 3.4.7.
# Address the left edge for status, right edge for the minimap.
def crops(width, height):
    if width < 650 or height < 355:
        raise ValueError("Amplie a janela do jogo.")
    return (0, 74, 300, 188), (width-210, 120, width, 345)


def fit_box(src, width, height):
    w, h = src[2]-src[0], src[3]-src[1]
    scale = min(width/w, height/h)
    dw, dh = max(1, round(w*scale)), max(1, round(h*scale))
    x, y = (width-dw)//2, (height-dh)//2
    return x, y, x+dw, y+dh


def source_point(source, dest, x, y):
    left, top, right, bottom = dest
    if not (left <= x < right and top <= y < bottom):
        return None
    sx, sy, ex, ey = source
    return sx + (x-left)*(ex-sx)//(right-left), sy + (y-top)*(ey-sy)//(bottom-top)


class Properties(C.Structure):
    # DWM_THUMBNAIL_PROPERTIES from dwmapi.h
    _fields_ = [("flags", W.DWORD), ("dst", W.RECT), ("src", W.RECT),
                ("opacity", W.BYTE), ("visible", W.BOOL), ("client", W.BOOL)]


def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, args
    return fn


def checked(hr):
    if hr:
        raise OSError(f"Falha na visualização do Windows (0x{hr & 0xffffffff:08X}).")


class Windows:
    def __init__(self):
        u, k, d = (C.WinDLL(lib) for lib in ("user32", "kernel32", "dwmapi"))
        h, p = W.HWND, C.POINTER
        self.enum_type = C.WINFUNCTYPE(W.BOOL, h, W.LPARAM)
        self.enum = bind(u, "EnumWindows", W.BOOL, self.enum_type, W.LPARAM)
        self.title = bind(u, "GetWindowTextW", C.c_int, h, W.LPWSTR, C.c_int)
        self.visible = bind(u, "IsWindowVisible", W.BOOL, h)
        self.minimized = bind(u, "IsIconic", W.BOOL, h)
        self.pid = bind(u, "GetWindowThreadProcessId", W.DWORD, h, p(W.DWORD))
        self.rect = bind(u, "GetWindowRect", W.BOOL, h, p(W.RECT))
        self.foreground = bind(u, "SetForegroundWindow", W.BOOL, h)
        self.front = bind(u, "GetForegroundWindow", h)
        self.restore = bind(u, "ShowWindowAsync", W.BOOL, h, C.c_int)
        self.root = bind(u, "GetAncestor", h, h, W.UINT)
        self.under = bind(u, "WindowFromPoint", h, W.POINT)
        self.cursor = bind(u, "SetCursorPos", W.BOOL, C.c_int, C.c_int)
        self.open = bind(k, "OpenProcess", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
        self.image = bind(k, "QueryFullProcessImageNameW", W.BOOL, W.HANDLE,
                          W.DWORD, W.LPWSTR, p(W.DWORD))
        self.close = bind(k, "CloseHandle", W.BOOL, W.HANDLE)
        self.register = bind(d, "DwmRegisterThumbnail", C.c_long, h, h, p(W.HANDLE))
        self.unregister = bind(d, "DwmUnregisterThumbnail", C.c_long, W.HANDLE)
        self.size = bind(d, "DwmQueryThumbnailSourceSize", C.c_long, W.HANDLE, p(W.SIZE))
        self.configure = bind(d, "DwmUpdateThumbnailProperties", C.c_long, W.HANDLE, p(Properties))

    def identify(self, hwnd):
        title = C.create_unicode_buffer(128)
        if not self.visible(hwnd) or not self.title(hwnd, title, len(title)) or title.value != "Naruto Online":
            return None
        pid = W.DWORD()
        if not self.pid(hwnd, C.byref(pid)):
            return None
        handle = self.open(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return None
        try:
            path = C.create_unicode_buffer(32768)
            count = W.DWORD(len(path))
            if self.image(handle, 0, path, C.byref(count)) and Path(path.value) == CLIENT:
                return hwnd, pid.value
        finally:
            self.close(handle)

    def find(self):
        matches = []
        @self.enum_type
        def visit(hwnd, _):
            item = self.identify(hwnd)
            if item:
                matches.append(item)
            return True
        self.enum(visit, 0)
        if len(matches) != 1:
            raise ValueError("Abra o Naruto Online." if not matches else "Há várias janelas. Deixe apenas uma.")
        return matches[0]


class Session:
    def __init__(self, owner, show_lab, on_close):
        self.api = Windows()
        self.win = w = tk.Toplevel(owner, bg=MENU)
        self.show_lab, self.on_close = show_lab, on_close
        self.views, self.source, self.mapping = [], None, None
        self.timer = None
        self.last_error = None
        w.title("Shinobi • Jogo ao vivo")
        w.geometry("354x630+36+32")
        w.minsize(330, 555)
        w.protocol("WM_DELETE_WINDOW", self.stop)
        w.bind("<Destroy>", self.destroyed)
        w.bind("<Escape>", lambda e: self.stop())
        def text(value, size=14, color=FG, bold=False, **kw):
            return tk.Label(w, text=value, font=("Segoe UI", -size, "bold" if bold else "normal"),
                            bg=MENU, fg=color, bd=0, padx=0, pady=0, **kw)
        def btn(parent, name, fn):
            return tk.Button(parent, text=name, command=fn, font=("Segoe UI", -14, "bold"),
                             cursor="hand2", bg=CARD, fg=FG, activebackground=ACCENT,
                             activeforeground=MENU, bd=0, pady=8, relief="flat")
        text("Jogo ao vivo", 21, FG, True).pack(anchor="w", padx=16, pady=(13, 2))
        self.status = text("Procurando a janela…", 13, DIM)
        self.status.pack(anchor="w", padx=16, pady=(0, 10))
        bar = tk.Frame(w, bg=MENU)
        bar.pack(side="bottom", fill="x", padx=14, pady=(0, 13))
        btn(bar, "Voltar ao jogo", self.focus).pack(side="left", fill="x", expand=True, padx=(0, 4))
        btn(bar, "Treino offline", self.show_training).pack(side="left", fill="x", expand=True, padx=(4, 0))
        self.help = text("Clique na prévia para apontar o cursor. Confirme o destino no jogo.", 13,
                         DIM, wraplength=300, justify="left")
        self.help.pack(side="bottom", anchor="w", padx=16, pady=(9, 12))
        text("NÍVEL E ATRIBUTOS", 11, ACCENT, True).pack(anchor="w", padx=16)
        hud = tk.Frame(w, height=132, bg="#0e1016")
        hud.pack(fill="x", padx=14, pady=(5, 12))
        text("MINIMAPA", 11, ACCENT, True).pack(anchor="w", padx=16)
        mini = tk.Frame(w, bg="#0e1016", cursor="crosshair")
        mini.pack(fill="both", expand=True, padx=14, pady=(5, 0))
        self.boxes = [hud, mini]
        mini.bind("<Button-1>", self.point)
        self.timer = w.after(120, self.poll)

    def show_training(self):
        self.show_lab()
        self.stop()

    def detach(self):
        for thumb in self.views:
            self.api.unregister(thumb)
        self.views.clear()
        self.mapping = self.source = None

    def destroyed(self, event):
        if event.widget == self.win:
            if self.timer is not None:
                self.win.after_cancel(self.timer)
                self.timer = None
            self.detach()

    def stop(self):
        self.win.destroy()
        self.on_close()

    def poll(self):
        self.timer = None
        try:
            self.refresh()
            self.last_error = None
        except (OSError, ValueError) as exc:
            self.detach()
            if self.last_error != str(exc):
                LOG.info("Prévia indisponível — %s", exc)
                self.last_error = str(exc)
            self.status.config(text=str(exc), fg=ACCENT)
        self.timer = self.win.after(750 if self.source else 1500, self.poll)

    def refresh(self):
        w, api = self.win, self.api
        if not w.winfo_viewable():
            self.detach()
            return
        if self.source and api.identify(self.source[0]) != self.source:
            self.detach()
        if not self.source:
            self.source = api.find()
        hwnd, pid = self.source
        if api.minimized(hwnd):
            raise ValueError("Jogo minimizado. Use Voltar ao jogo.")
        if not self.views:
            host = api.root(w.winfo_id(), 2)  # GA_ROOT
            for _ in self.boxes:
                thumb = W.HANDLE()
                checked(api.register(host, hwnd, C.byref(thumb)))
                self.views.append(thumb)
        size = W.SIZE()
        checked(api.size(self.views[0], C.byref(size)))
        for thumb, box, src in zip(self.views, self.boxes, crops(size.cx, size.cy)):
            dx = box.winfo_rootx() - w.winfo_rootx()
            dy = box.winfo_rooty() - w.winfo_rooty()
            dst = fit_box(src, box.winfo_width(), box.winfo_height())
            x, y, r, b = dst
            props = Properties(0x1f, W.RECT(dx+x, dy+y, dx+r, dy+b), W.RECT(*src), 255, True, False)
            checked(api.configure(thumb, C.byref(props)))
            if box is self.boxes[1]:
                self.mapping = (self.source, size.cx, size.cy, src, dst)
        self.status.config(text=f"●  Naruto Online   /   PID {pid}   /   Somente leitura", fg=GREEN)

    def focus(self):
        try:
            hwnd, _ = self.api.find()
            if self.api.minimized(hwnd):
                self.api.restore(hwnd, 9)
            self.api.foreground(hwnd)
            if self.api.front() != hwnd:
                raise ValueError("Ative o jogo pela barra de tarefas.")
            return hwnd
        except ValueError as exc:
            self.help.config(text=str(exc), fg=ACCENT)

    def point(self, event):
        # Move only the mouse pointer. No clicks, keystrokes or messages are sent to the game.
        if not self.mapping:
            return
        identity, width, height, src, dst = self.mapping
        xy = source_point(src, dst, event.x, event.y)
        if xy is None:
            return
        api, hwnd = self.api, identity[0]
        rect = W.RECT()
        if (api.identify(hwnd) != identity or api.minimized(hwnd) or not api.rect(hwnd, C.byref(rect))
                or (rect.right-rect.left, rect.bottom-rect.top) != (width, height)):
            self.help.config(text="Janela mudou de tamanho ou escala. Confira o mapa no cliente.", fg=ACCENT)
            return
        if self.focus() != hwnd:
            return
        x, y = rect.left + xy[0], rect.top + xy[1]
        if api.front() == hwnd and api.root(api.under(W.POINT(x, y)), 2) == hwnd:
            api.cursor(x, y)
