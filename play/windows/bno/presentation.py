"""Presentation of an embedded client. No account or network interfaces."""
import os
from pathlib import Path
import subprocess
import threading
import time
import tkinter as tk

from .windows import GameKeys

OPTIONS = (
    ("video_detail", "Nitidez adaptativa   ·   AMD RCAS"),
    ("video_4k", "Ampliar internamente até 4K   ·   FSR 1"),
    ("video_smooth", "Gerar quadros intermediários   ·   meta de 60 FPS"),
    ("video_color", "Cor mais intensa   ·   contraste e saturação"),
)


def flags(options):
    return (int(options["video_detail"] or options["video_4k"]) |
            (int(options["video_color"]) << 1) | (int(options["video_smooth"]) << 2) |
            (int(options["video_4k"]) << 3))


def measure(stream, proc):
    # Drain the pipe even when the UI is busy. Leave at most one value pending.
    with stream:
        for line in stream:
            try:
                frames, extra, total, w, h = map(float, line.split())
                proc.metrics = (f"Saída {total:.0f} FPS   •   {frames:.0f} capturados + {extra:.0f} gerados/s"
                                f"   •   filtro {w:.0f} × {h:.0f}")
            except ValueError:
                continue


class Presentation:
    def __init__(self, app, colors, binary: Path):
        self.app, self.root, self.c, self.binary = app, app.root, colors, binary
        self.keys = GameKeys()
        self.full = False
        self.bar = self.proc = self.dialog = None
        self.hint_until = 0.
        self.metrics = tk.StringVar(value="Imagem original")
        self.root.after(65, self.poll)
        if os.name != "nt":
            self.root.bind("<F11>", lambda e: self.toggle())

    def settings(self):
        if self.dialog is not None and self.dialog.winfo_exists():
            self.dialog.lift()
            return
        c = self.c
        d = self.dialog = tk.Toplevel(self.root)
        d.withdraw()
        d.transient(self.root)
        d.title("Vídeo do jogo")
        d.configure(bg=c["panel"], padx=23, pady=20)
        d.resizable(False, False)
        def label(s, size=10, color="muted", pad=6):
            tk.Label(d, text=s, font=("Segoe UI",size,"bold" if size > 10 else "normal"),
                     fg=c[color], bg=c["panel"], wraplength=490, justify="left").pack(anchor="w", pady=(0,pad))
        label("Tela cheia e vídeo", 16, "text")
        label("Use F11 no cliente integrado. Depois do login, F10 liga ou desliga os filtros sem reiniciar o jogo.", pad=12)
        opts = {}
        for key, name in (("auto_fullscreen", "Abrir em tela cheia ao integrar o cliente"),) + OPTIONS:
            opts[key] = tk.BooleanVar(value=self.app.settings[key])
            tk.Checkbutton(d, text=name, variable=opts[key], anchor="w", fg=c["text"], bg=c["panel"],
                           activebackground=c["panel"], activeforeground=c["gold"], selectcolor=c["background"],
                           font=("Segoe UI",10,"bold"), highlightthickness=0, bd=0).pack(fill="x", pady=(0,9))
        label("O filtro usa somente a janela do BNO em memória. O modo 4K aumenta o uso da GPU e mantém a resolução do monitor. A interpolação usa até 30 amostras/s e pode gerar rastros ou atraso.", 9, pad=14)
        row = tk.Frame(d, bg=c["panel"])
        row.pack(fill="x")

        def save(start=False):
            self.app.settings.update({k:v.get() for k,v in opts.items()})
            self.app._save_settings()
            d.destroy()
            self.stop()
            if start:
                self.set_full(True)
                self.root.after(300, self.start)
        self.app._button(row, "SALVAR", save, "quiet").pack(side="left")
        if self.app.game_window_hwnd and self.app.current_page == "game":
            self.app._button(row, "APLICAR EM TELA CHEIA", lambda: save(True), "primary").pack(side="right")
        d.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - d.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + max(0,(self.root.winfo_height() - d.winfo_reqheight()) // 2)
        d.geometry(f"+{x}+{y}")
        d.deiconify()
        d.grab_set()

    def toggle(self):
        a = self.app
        if a.current_page != "game":
            return
        if a.game_window_hwnd:
            self.set_full(not self.full)
        elif a.game_process_id:
            if not a.embedding and a.embedder:
                a.embedding = True
                a.game_embed_attempts = 0
                a.full_requested = True
                a._try_embed_game_window()
            else:
                a.full_requested = True
                a.game_status.set("Aguardando integração…")
        elif not a.launching:
            a.embed_game.set(True)
            a.full_requested = True
            a.on_play()

    def set_full(self, enable):
        if self.full == enable:
            return
        a, root = self.app, self.root
        if enable:
            if a.current_page != "game" or not a.game_window_hwnd:
                return
            self.saved = root.state(), root.geometry()
            self.full = True
            for panel in (a.sidebar, a.topbar, a.footer, a.game_header):
                panel.pack_forget()
            a.content_area.configure(padx=0,pady=0)
            a.game_host.configure(highlightthickness=0)
            root.attributes("-fullscreen",True)
            self.hint_until = time.monotonic() + 3.2
        else:
            self.full = False
            self.stop()
            if self.bar:
                self.bar.destroy()
                self.bar = None
            root.attributes("-fullscreen",False)
            state, geometry = self.saved
            if state == "normal":
                root.geometry(geometry)
            elif state == "zoomed":
                root.state("zoomed")
            a.sidebar.pack(side="left",fill="y",before=a.main)
            a.topbar.pack(fill="x",before=a.content_area)
            a.footer.pack(fill="x")
            a.content_area.configure(padx=30,pady=5)
            a.game_host.configure(highlightthickness=1)
            a.game_header.pack(fill="x",pady=(0,10),before=a.game_host)
        root.update_idletasks()
        a._resize_embedded_game()
        root.after(180, a._resize_embedded_game)
        a._log(("Tela cheia" if enable else "Janela") +
               f" • painel {a.game_host.winfo_width()} × {a.game_host.winfo_height()}")

    def _bar(self, visible):
        if not visible:
            if self.bar and self.bar.winfo_ismapped():
                self.bar.withdraw()
            return
        if not self.bar:
            b = self.bar = tk.Toplevel(self.root)
            b.withdraw()
            b.overrideredirect(True)
            b.transient(self.root)
            b.attributes("-topmost",True)
            b.configure(bg=self.c["panel"],padx=5,pady=5)
            tk.Label(b,textvariable=self.metrics,fg=self.c["cyan"],bg=self.c["panel"],
                     font=("Segoe UI",9,"bold")).pack(side="left",padx=10)
            self.app._button(b,"F10  •  FILTROS",self.toggle_effects,"quiet").pack(side="left",padx=(0,5))
            self.app._button(b,"F11  •  SAIR",self.toggle,"primary").pack(side="left")
        self.bar.update_idletasks()
        left = self.root.winfo_rootx() + (self.root.winfo_width()-self.bar.winfo_reqwidth())//2
        position = f"+{left}+{self.root.winfo_rooty()}"
        if getattr(self.bar, "_placement", None) != position:
            self.bar.geometry(position)
            self.bar._placement = position
        if not self.bar.winfo_ismapped():
            self.bar.deiconify()
        self.bar.lift()

    def poll(self):
        try:
            a = self.app
            if a.current_page != "game" or not a.game_window_hwnd:
                return
            active, keys = self.keys.poll(self.root, self.bar)
            if active and 0x7A in keys:
                self.toggle()
            if self.full and active and 0x79 in keys:
                self.toggle_effects()
            if not self.full:
                return
            if self.proc:
                result = self.proc.poll()
                if result is not None:
                    self.proc = None
                    self.fail(result)
                elif self.proc.metrics:
                    self.metrics.set(self.proc.metrics)
            x, y = self.root.winfo_pointerxy()
            on_edge = (0 <= y-self.root.winfo_rooty() < 6 and
                       abs(x-self.root.winfo_rootx()-self.root.winfo_width()/2) < 160)
            over_bar = (self.bar and self.bar.winfo_ismapped() and
                        0 <= y-self.bar.winfo_rooty() < self.bar.winfo_height() and
                        0 <= x-self.bar.winfo_rootx() < self.bar.winfo_width())
            self._bar(active and (time.monotonic() < self.hint_until or on_edge or over_bar))
        finally:
            delay = 36 if self.app.game_window_hwnd and self.app.current_page == "game" else 180
            self.root.after(delay, self.poll)

    def fail(self, result):
        msg = f"Filtros indisponíveis ({result})  •  imagem original"
        self.metrics.set(msg)
        self.app._log(msg)
        self.hint_until = time.monotonic() + 4

    def start(self):
        if not self.full or self.proc or not self.app.game_window_hwnd:
            return
        self.hint_until = time.monotonic() + 3.5
        mode = flags(self.app.settings)
        if not mode:
            self.metrics.set("Selecione filtros em Vídeo")
            return
        if os.name != "nt" or not self.binary.is_file():
            self.fail("EXE")
            return
        self.metrics.set("Iniciando filtros…")
        try:
            proc = subprocess.Popen([str(self.binary),str(self.keys.owner(self.root)),str(os.getpid()),str(mode)],
                                    cwd=self.binary.parent, creationflags=subprocess.CREATE_NO_WINDOW,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.fail("Windows")
            return
        self.proc = proc
        proc.metrics = None
        threading.Thread(target=measure,args=(proc.stdout,proc),daemon=True).start()
        self.app._log("Filtros solicitados • " + ", ".join(v for k,v in OPTIONS if self.app.settings[k]))

    def stop(self):
        if self.proc:
            proc, self.proc = self.proc, None
            if proc.metrics:
                self.app._log(proc.metrics)
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=.5)
                except (OSError, subprocess.TimeoutExpired):
                    pass
        self.metrics.set("Imagem original")
        self.hint_until = time.monotonic() + 2

    def toggle_effects(self):
        if self.proc:
            self.stop()
        else:
            self.start()
