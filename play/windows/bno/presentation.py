"""Presentation of an embedded client. No account or network interfaces."""
import os
from collections import deque
from math import isfinite
from pathlib import Path
import subprocess
import threading
import time
import tkinter as tk

from .windows import GameKeys
from .hermes_perf import capture_numbers

FPS_COMMANDS = {30:b"d", 45:b"e", 60:b"a", 90:b"b", 120:b"c", 0:b"u"}


def fps_value(value):
    return value if type(value) is int and value in FPS_COMMANDS else 60


def fps_name(value):
    return f"{value} FPS" if value else "Sem limite"


CINEMA = 512
CONTRAST = 1024
BATTLE = 64
ARENA = BATTLE | CINEMA
WINTER_GRADE = 4096
EMBLEMS = 2048
SPLIT = 128
SMOOTH = 4
LITE = 32
BATTLE_FPS = BATTLE | SMOOTH
UHD_FPS = BATTLE_FPS | 27

def profile_name(mode):
    if not mode:
        return "Direto"
    if mode & SPLIT:
        return "Esquerda original • Direita FX"
    if mode & CINEMA:
        return "Cinema +" if mode & CONTRAST else "Cinema"
    if mode & BATTLE:
        return "Batalha + UHD" if mode & 8 else "Batalha"
    if mode & LITE:
        return "Leve"
    if mode & 16:
        return "Remaster"
    return "Só FPS" if mode == SMOOTH else "Vídeo"

OPTIONS = (
    ("video_remaster", "Remaster até 4K   ·   nitidez, contornos e cor"),
    ("video_detail", "Nitidez adaptativa   ·   AMD RCAS"),
    ("video_4k", "Ampliar internamente até 4K   ·   FSR 1"),
    ("video_smooth", "Gerar quadros intermediários"),
    ("video_color", "Cor mais intensa   ·   contraste e saturação"),
)


def flags(options):
    if options.get("video_remaster", False):
        return 27 | (int(options["video_smooth"]) << 2)
    return (int(options["video_detail"] or options["video_4k"]) |
            (int(options["video_color"]) << 1) | (int(options["video_smooth"]) << 2) |
            (int(options["video_4k"]) << 3))


def measure(stream, proc):
    # Drain the pipe even when the UI is busy. Leave at most one value pending.
    busy = None
    with stream:
        for line in stream:
            try:
                if line.startswith(b"LOAD "):
                    _,received,usage=line.split()
                    busy = float(usage)
                    if not isfinite(busy) or busy < 0:
                        busy = None
                        continue
                    proc.load=f"Captura {float(received):.1f}/s • tempo ocupado no vídeo {float(busy):.0f}%"
                    continue
                if line.startswith(b"LIMIT "):
                    value = int(line.split(maxsplit=1)[1])
                    if value in FPS_COMMANDS:
                        proc.limit = value
                        proc.metrics = None
                    continue
                if line.startswith(b"VIEW "):
                    _, mode, rate, delay = line.split()
                    state = int(mode), int(rate), float(delay)
                    if state[0] in (0,1,2) and 2 <= state[1] <= 10 and 0 <= state[2] <= 10:
                        proc.view_state = state
                        if state[0]:
                            proc.was_delayed = True
                    continue
                numbers = list(map(float, line.split()))
                samples = getattr(proc, "hermes_samples", None)
                if isinstance(samples, deque):
                    sample = capture_numbers(numbers, busy, proc.limit,
                                             getattr(proc, "view_state", (0,))[0], time.monotonic())
                    if sample is None:
                        continue
                    samples.append(sample)
                frames, extra, total, w, h, *display = numbers
                info=f"Saída {total:.0f} FPS   •   {frames:.0f} capt. + {extra:.0f} ger./s   •   filtro {w:.0f} × {h:.0f}"
                if len(display)>=3:
                    width,height,limited,*samples=display
                    if len(samples)==2:
                        repeated,uncertain=samples
                        proc.counters=(f"Entrada {frames:.1f}/s • repetições descartadas {repeated:.1f}/s"
                                       f" • sem comparação {uncertain:.1f}/s")
                    info+=f"   •   tela {width:.0f} × {height:.0f}"
                    if limited:
                        info+="   •   Fluxo direto"
                proc.metrics=info
            except ValueError:
                continue


class Presentation:
    def __init__(self, app, colors, binary: Path):
        self.app, self.root, self.c, self.binary = app, app.root, colors, binary
        self.keys = GameKeys()
        self.full = False
        self.bar = self.proc = self.dialog = None
        self.hint_until = 0.
        self.auto_battle = False
        self.auto_arena = False
        self.launch_job = None
        self.recoveries = []
        self.retry_at = None
        self.show_hud = app.settings.get("video_hud", True)
        self.hud_label = tk.StringVar(value="Ocultar FPS" if self.show_hud else "Mostrar FPS")
        rate = app.settings.get("replay_rate",0)
        self.rate = rate if type(rate) is int and 2 <= rate <= 10 else (3 if app.settings.get("catchup_3x",False) else 2)
        self.fps = tk.IntVar(value=fps_value(app.settings.get("video_fps")))
        self.metrics = tk.StringVar(value="Ao vivo   •   Imagem original")
        self.pause_label = tk.StringVar(value="F7  Pausar imagem")
        self.speed_label = tk.StringVar(value=f"F8  Vídeo {self.rate}×")
        self.root.after(65, self.poll)
        if os.name != "nt":
            self.root.bind("<F11>", lambda e: self.toggle())

    def _fps_row(self,parent,option,live=False):
        c=self.c
        row=tk.Frame(parent,bg=c["panel"])
        row.pack(pady=(1,7), anchor="center" if live else "w")
        tk.Label(row,text="FPS de saída",fg=c["cyan"],bg=c["panel"],
                 font=("Segoe UI",-14,"bold")).pack(side="left",padx=(2,10))
        if live:
            for text,action in (("Direto",self.direct),("Leve",self.light)):
                btn=self.app._button(row,text,action,"quiet")
                btn.configure(font=("Segoe UI",-14,"bold"),padx=12,pady=6)
                btn.pack(side="left",padx=2)
        for value in FPS_COMMANDS:
            tk.Radiobutton(row, text=str(value) if value else "Sem limite",
                           variable=option, value=value, indicatoron=False,
                           command=self.change_fps if live else None,
                           font=("Segoe UI",-14,"bold"), fg=c["text"], bg=c["panel_alt"],
                           activebackground=c["border"], activeforeground=c["text"],
                           selectcolor="#156471", relief="flat", offrelief="flat",
                           highlightthickness=0, bd=0, cursor="hand2", padx=11, pady=6
                           ).pack(side="left",padx=2)

    def activate(self, mode):
        self.stop()
        self.start(mode=mode)

    def direct(self):
        self.stop()
        self._launch_visual()

    def resized(self, mode):
        self.launch_job=None
        if self.full and not self.proc:
            self.start(mode=mode)

    def battle(self):
        style = getattr(self.proc,"mode",0) & (CINEMA|CONTRAST)
        self.activate(BATTLE_FPS | style)

    def arena(self):
        # Use a finite target when switching from uncapped output.
        if self.fps.get()==0:
            self.fps.set(60)
        self.activate(ARENA)

    def contrast(self):
        current=getattr(self.proc,"mode",0)
        self.activate((current if current & BATTLE else ARENA) ^ CONTRAST)

    def compare(self):
        mode = getattr(self.proc, "mode", 0)
        self.activate(((mode if mode & BATTLE else BATTLE_FPS) ^ SPLIT))

    def toggle_hud(self):
        self.show_hud = not self.show_hud
        self.hud_label.set("Ocultar FPS" if self.show_hud else "Mostrar FPS")
        self.app.settings["video_hud"] = self.show_hud
        self.app._save_settings()
        if self.proc and not self.proc.only_reading:
            self.command(b"h")
        elif not self.proc and self.show_hud:
            self.metrics.set("O contador aparece ao ligar o vídeo.")

    def light(self):
        self.stop()
        # One native-size pass. No optical flow, no FSR or additional delay
        # from interpolation. Respect a saved low frame budget.
        if self.fps.get()==0:
            self.fps.set(60)
        self.start(mode=32)

    def change_fps(self):
        value=fps_value(self.fps.get())
        self.app.settings["video_fps"]=value
        self.app._save_settings()
        self.app._log("FPS de saída • " + fps_name(value))
        if not self.proc:
            self.start(mode=SMOOTH if value not in (30,45) and self.app.settings.get("video_smooth",True) else LITE)
        elif not self.proc.only_reading:
            self.command(FPS_COMMANDS[value])
            self.metrics.set("Ajustando saída • "+fps_name(value))
        self.hint_until=time.monotonic()+4

    def settings(self):
        if self.dialog is not None and self.dialog.winfo_exists():
            self.dialog.lift()
            return
        c = self.c
        d = self.dialog = tk.Toplevel(self.root)
        d.withdraw()
        d.transient(self.root)
        d.title("Jogo online • FPS e imagem")
        d.configure(bg=c["panel"], padx=23, pady=16)
        d.resizable(False, False)
        def label(s, size=10, color="muted", pad=6):
            tk.Label(d, text=s, font=("Segoe UI",size,"bold" if size > 10 else "normal"),
                     fg=c[color], bg=c["panel"], wraplength=490, justify="left").pack(anchor="w", pady=(0,pad))
        label("FPS e imagem do jogo online", 15, "text")
        label("Com o tema ativo, a tela cheia abre em Cinema + com inverno. Direto mantém só os emblemas e as artes instaladas.", 9, pad=8)
        opts = {"video_fps":tk.IntVar(value=self.fps.get())}
        self._fps_row(d,opts["video_fps"])
        label("Para baixar a carga, escolha Cinema ou Leve. Mudar a meta mantém o perfil de vídeo selecionado. Se houver sobrecarga, o vídeo pode desligar.", 9, pad=10)
        for key, name in (("auto_fullscreen", "Abrir em tela cheia ao integrar o cliente"),) + OPTIONS:
            opts[key] = tk.BooleanVar(value=self.app.settings[key])
            tk.Checkbutton(d, text=name, variable=opts[key], anchor="w", fg=c["text"], bg=c["panel"],
                           activebackground=c["panel"], activeforeground=c["gold"], selectcolor=c["background"],
                           font=("Segoe UI",10,"bold"), highlightthickness=0, bd=0).pack(fill="x", pady=(0,6))
        label("F6 combina Batalha com ampliação até 4K. O vídeo usa a imagem atual. O inverno em vídeo também cobre mapas em download. F10 alterna o perfil salvo.", 9, pad=10)
        label("Leitura de diálogos", 12, "gold")
        label("F7 pausa ou retoma a imagem com até 10 s de histórico. F8 escolhe de 2× a 10× para rever o vídeo. F9 volta ao vivo. O jogo e o som continuam.", 9, pad=12)
        row = tk.Frame(d, bg=c["panel"])
        row.pack(fill="x")

        def save(start=False):
            self.app.settings.update({k:v.get() for k,v in opts.items()})
            self.fps.set(opts["video_fps"].get())
            self.app._save_settings()
            d.destroy()
            self.stop()
            if start:
                self.set_full(True)
                self.root.after(300, self.start)
            elif self.full:
                self._launch_theme()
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
            for panel in (a.sidebar, a.topbar, a.visual_panel, a.footer, a.game_header):
                panel.pack_forget()
            a.content_area.configure(padx=0,pady=0)
            a.game_host.configure(highlightthickness=0)
            root.attributes("-fullscreen",True)
            self.hint_until = time.monotonic() + 6.0
            if self.auto_battle or self.auto_arena:
                self.launch_job = root.after(750,self._launch_battle)
            elif a.auto_festival.get() and not a.playing_original:
                self.launch_job = root.after(350,self._launch_theme)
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
            a._game_layout()
            a.game_host.configure(highlightthickness=1)
            a.game_header.pack(fill="x",pady=(0,10),before=a.game_host)
        root.update_idletasks()
        a._resize_embedded_game()
        root.after(180, a._resize_embedded_game)
        a._log(("Tela cheia" if enable else "Janela") +
               f" • painel {a.game_host.winfo_width()} × {a.game_host.winfo_height()}")

    def _launch_theme(self):
        self.launch_job = None
        if self.full and not self.proc and self.app.auto_festival.get() and not self.app.playing_original:
            mode = BATTLE
            if self.app.settings.get("video_smooth", True):
                mode |= SMOOTH
            self.start(mode=mode)

    def _retry_when_visible(self, active, now):
        if (not active or self.proc or self.launch_job is not None or
                self.retry_at is None or now < self.retry_at):
            return
        self.retry_at = None
        if self.full and self.app.auto_festival.get() and not self.app.playing_original:
            self.start(mode=0)

    def _recover_theme(self, result, previous, now):
        # Restore the visual layer, never restart the client. Avoid busy loops
        # when capture is unavailable or the machine cannot keep up.
        if not self.full or not self.app.auto_festival.get() or self.app.playing_original:
            return False
        self.recoveries = [t for t in self.recoveries if now-t < 30.]
        if result in (1,2,4):
            return False
        if len(self.recoveries) >= 2:
            self.retry_at = now + 30.
            return False
        self.recoveries.append(now)
        mode = previous
        if result == 9 or len(self.recoveries) == 2:
            mode = (ARENA | CONTRAST) if previous & SMOOTH else 0
        self.app._log(f"Recuperando vídeo • código {result} • perfil {mode}")
        self.metrics.set("Retomando o tema visual…")
        self.launch_job = self.root.after(800*len(self.recoveries), self.resized, mode)
        return True

    def _launch_visual(self):
        self.launch_job=None
        if self.full and not self.proc and self.app.auto_festival.get() and not self.app.playing_original:
            self.start(mode=0)

    def _launch_battle(self):
        self.launch_job = None
        if self.full and not self.proc:
            if getattr(self,"auto_arena",False):
                self.arena()
            else:
                self.battle()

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
                     font=("Segoe UI",-14,"bold")).pack(padx=9,pady=(2,5))
            self._fps_row(b, self.fps, live=True)
            row=tk.Frame(b,bg=self.c["panel"])
            row.pack()
            for title,command,kind in (("Cinema",self.arena,"primary"),
                                       ("Contraste ±",self.contrast,"quiet"),
                                       ("Batalha + FPS",self.battle,"quiet"),
                                       ("Comparar",self.compare,"quiet"),
                                       ("F6  FX até 4K",self.remaster,"quiet"),

                                       ("F10  Filtros",self.toggle_effects,"quiet"),
                                       ("F11  Sair",self.toggle,"quiet"),
                                      (self.pause_label,self.pause_video,"quiet"),
                                      (self.speed_label,self.change_rate,"quiet"),
                                      ("F9  Ao vivo",self.live,"quiet"),
                                      (self.hud_label,self.toggle_hud,"quiet"),
                                      ("Fechar jogo",lambda:self.root.after_idle(self.app.on_close_game),"quiet"),
                                      ):
                if title is self.pause_label:
                    row = tk.Frame(b,bg=self.c["panel"])
                    row.pack(pady=(5,0))
                button=self.app._button(row,"" if isinstance(title,tk.Variable) else title,command,kind)
                if isinstance(title,tk.Variable):
                    button.configure(textvariable=title)
                button.configure(font=("Segoe UI",-14,"bold"),padx=10,pady=7)
                button.pack(side="left",padx=2)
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
            if not self.full:
                return
            if active:
                for vk,command in ((0x78,self.live),(0x79,self.toggle_effects),(0x76,self.pause_video),
                                   (0x77,self.change_rate),(0x75,self.remaster)):
                    if vk in keys:
                        command()
                        break
            self._retry_when_visible(active, time.monotonic())
            delayed = False
            if self.proc:
                result = self.proc.poll()
                if result is not None:
                    previous=self.proc.mode
                    reading=self.proc.only_reading
                    self.stop()
                    now=time.monotonic()
                    if result==3:
                        # A capture surface has a fixed size. Bind a fresh surface
                        # to the settled window without losing the current profile.
                        attempts=[t for t in getattr(self,'resizes',[]) if now-t<6.]
                        self.resizes=attempts+[now]
                        if len(attempts)<4:
                            self.metrics.set("Ajustando à nova resolução…")
                            self.launch_job=self.root.after(280,self.resized,previous)
                        else:
                            self.retry_at = now + 6.
                            self.fail(result)
                    elif not reading and self._recover_theme(result, previous, now):
                        pass
                    elif result:
                        self.fail(result)
                else:
                    mode,rate,lag = self.proc.view_state
                    delayed = mode!=0
                    if delayed:
                        state="Imagem pausada" if mode==1 else f"Retomando {rate}×"
                        self.metrics.set(f"{state}   •   {lag:.1f} s de vídeo   •   Jogo e som continuam ao vivo")
                    elif self.proc.only_reading and self.proc.was_delayed:
                        self.direct()
                    elif self.proc.metrics:
                        now=time.monotonic()
                        if now >= self.proc.next_log:
                            self.app._log(self.proc.title+" • meta "+fps_name(self.fps.get())+" • "+self.proc.metrics)
                            if self.proc.counters and self.proc.mode & SMOOTH:
                                self.app._log(self.proc.counters)
                            if self.proc.load:
                                self.app._log(self.proc.load)
                            self.proc.next_log=now+10.
                        label=self.proc.title
                        text=label+"   •   "+self.proc.metrics
                        if self.metrics.get()!=text:
                            self.metrics.set(text)
                    elif self.proc.limit is not None and not self.proc.only_reading:
                        self.metrics.set(self.proc.title+"   •   "+fps_name(self.proc.limit)+"   •   Medindo saída…")
            label="F7  Retomar" if self.proc and self.proc.view_state[0]==1 else "F7  Pausar imagem"
            if label!=self.pause_label.get():
                self.pause_label.set(label)
            x, y = self.root.winfo_pointerxy()
            on_edge = (0 <= y-self.root.winfo_rooty() < 6 and
                       abs(x-self.root.winfo_rootx()-self.root.winfo_width()/2) < 160)
            over_bar = (self.bar and self.bar.winfo_ismapped() and
                        0 <= y-self.bar.winfo_rooty() < self.bar.winfo_height() and
                        0 <= x-self.bar.winfo_rootx() < self.bar.winfo_width())
            self._bar(active and (delayed or time.monotonic() < self.hint_until or on_edge or over_bar))
        finally:
            delay = 36 if self.app.game_window_hwnd and self.app.current_page == "game" else 180
            self.root.after(delay, self.poll)

    def fail(self, result):
        msg = ("Vídeo desligado por sobrecarga • imagem original" if result==9 else
               f"Filtros indisponíveis ({result})  •  imagem original")
        self.metrics.set(msg)
        self.app._log(msg)
        self.hint_until = time.monotonic() + 4

    def start(self, mode=None, reading=False):
        if not self.full or self.proc or not self.app.game_window_hwnd:
            return
        self.hint_until = time.monotonic() + 3.5
        if mode is None:
            mode = flags(self.app.settings)
        if not mode and not reading and not (self.app.auto_festival.get() and not self.app.playing_original):
            self.metrics.set("Selecione filtros em Vídeo ou pressione F6")
            return
        if os.name != "nt" or not self.binary.is_file():
            self.fail("EXE")
            return
        self.metrics.set("Abrindo imagem do jogo online…")
        self._bar(True)
        self.root.update_idletasks()
        launch_flags = mode | (0 if self.show_hud or reading else 256)
        if self.app.auto_festival.get() and not self.app.playing_original:
            launch_flags |= EMBLEMS | WINTER_GRADE
        args=[str(self.binary),str(self.keys.owner(self.root)),str(os.getpid()),str(launch_flags),
              str(self.keys.owner(self.bar)),str(self.rate),str(int(reading)),str(self.fps.get())]
        try:
            proc = subprocess.Popen(args, cwd=self.binary.parent, creationflags=subprocess.CREATE_NO_WINDOW,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.fail("Windows")
            return
        proc.metrics = None
        proc.counters = None
        proc.load = ""
        proc.next_log = 0.
        proc.hermes_samples = deque(maxlen=20)
        proc.limit = None
        proc.view_state = (0,self.rate,0.)
        proc.was_delayed = False
        proc.mode = mode
        proc.only_reading = reading
        proc.title = "Leitura" if reading else profile_name(mode)
        if launch_flags & WINTER_GRADE:
            proc.title += " • Inverno"
        self.proc = proc
        threading.Thread(target=measure,args=(proc.stdout,proc),daemon=True).start()
        self.app._log(f"Imagem online • {proc.title} • perfil {mode} • {fps_name(self.fps.get())}")

    def command(self,key):
        if self.proc:
            try:
                self.proc.stdin.write(key)
                self.proc.stdin.flush()
            except (OSError,ValueError):
                self.stop()
                self.fail("vídeo")
        self.hint_until = time.monotonic()+2.5

    def pause_video(self):
        if not self.proc:
            self.start(mode=0,reading=True)
        else:
            self.command(b"p")

    def live(self):
        if self.proc and self.proc.only_reading:
            self.direct()
        else:
            self.command(b"l")

    def change_rate(self):
        self.rate = self.rate + 1 if self.rate < 10 else 2
        self.app.settings["replay_rate"] = self.rate
        self.app.settings["catchup_3x"] = self.rate==3
        self.app._save_settings()
        self.speed_label.set(f"F8  Vídeo {self.rate}×")
        # One byte per video command. 0 encodes 10×.
        self.command(str(self.rate%10).encode("ascii"))
        if not self.proc:
            self.metrics.set(f"F7 pausa a imagem  •  Retomada em {self.rate}× até alcançar o jogo")

    def remaster(self):
        style = getattr(self.proc,"mode",0) & (CINEMA|CONTRAST)
        active = self.proc and bool(self.proc.mode & 8)
        if active:
            self.direct()
        else:
            self.stop()
            self.start(mode=UHD_FPS | style)

    def stop(self):
        self.retry_at = None
        if self.launch_job is not None:
            self.root.after_cancel(self.launch_job)
            self.launch_job = None
        if self.proc:
            proc, self.proc = self.proc, None
            if proc.metrics:
                self.app._log(proc.title+" • "+proc.metrics)
                if proc.counters and proc.mode & SMOOTH:
                    self.app._log(proc.counters)
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=.5)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            try:
                proc.stdin.close()
            except OSError:
                pass
        self.metrics.set("Ao vivo   •   Imagem original")
        self.pause_label.set("F7  Pausar imagem")
        self.hint_until = time.monotonic() + 2

    def toggle_effects(self):
        if self.proc and self.proc.mode:
            self.last_effects=self.proc.mode
            self.direct()
        else:
            self.activate(getattr(self,'last_effects',None) or flags(self.app.settings) or LITE)
