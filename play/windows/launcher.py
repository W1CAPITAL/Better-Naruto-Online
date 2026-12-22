from __future__ import annotations

import os
from collections import deque
import threading
from time import monotonic
import queue
import subprocess
from datetime import date, datetime
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageTk

from bno import __version__
from bno.core import (
    APP_NAME,
    GITHUB_REPOSITORY,
    EventStore,
    GameLauncher,
    InstallationScanner,
    SettingsStore,
    build_diagnostic_report,
    client_file_version,
    GAME_EXE,
    discover_installation,
    events_due,
    find_running_game_process,
    open_official_server_list,
    open_path,
    user_data_dir,
)
from bno.windows import NativeWindowEmbedder, native_dpi
from bno.presentation import Presentation
from bno.session import Session
from bno import sprite_bank, inventory_view, studio, automatic, cache_maintenance
from bno.hermes_view import HermesWindow
COLORS = {
    "background": "#0c1220",
    "sidebar": "#101929",
    "panel": "#13243A",
    "panel_alt": "#172B43",
    "panel_soft": "#1B334D",
    "border": "#263E57",
    "text": "#F0F4F8",
    "muted": "#b5c5da",
    "muted_2": "#70879E",
    "gold": "#ffc574",
    "gold_hover": "#FFC16E",
    "cyan": "#70CFDA",
    "green": "#77D6A0",
    "red": "#F28A84",
}

PAGE_TITLES = {
    "dashboard": "Início",
    "game": "Naruto Online",
    "resources": "Recursos",
    "events": "Central BR",
    "installation": "Instalação do jogo",
    "settings": "Configurações",
}
PERSISTENT_PAGES = {"game"}


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def enable_visual_defaults(settings):
    """Migrate existing profiles once. Keep subsequent explicit changes."""
    if not settings.get("visual_auto_v3"):
        settings.update(visual_auto_v1=True, visual_auto_v2=True, visual_auto_v3=True, auto_festival=True,
                        embed_game=True, auto_fullscreen=True, video_smooth=True)
    if not settings.get("visual_auto_v4"):
        # Re-enable the automatic theme for the repair release just once.
        settings.update(visual_auto_v4=True,auto_festival=True,visual_last_result="")


def configure_automatic(settings):
    """Apply the integrated display profile on every normal startup."""
    enable_visual_defaults(settings)
    settings.update(auto_festival=True, embed_game=True, auto_fullscreen=True,
                    video_hud=False, video_smooth=True, video_detail=True,
                    video_color=False, video_remaster=False, video_4k=False)


class BetterNarutoLauncher:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} | Play {__version__} • R8.8.7 · Revisão visual 3")
        width = min(1260, max(900, self.root.winfo_screenwidth() - 40))
        height = min(820, max(600, self.root.winfo_screenheight() - 96))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(min(width, 1020), min(height, 660))
        self.root.configure(bg=COLORS["background"])

        try:
            self.root.iconbitmap(str(resource_path("assets/app.ico")))
        except tk.TclError:
            pass

        self.settings_store = SettingsStore()
        self.settings = self.settings_store.load()
        self.events_store = EventStore()
        self.scanner = InstallationScanner()
        self.game_launcher = GameLauncher()
        self.session = Session()
        self.session.note("Windows R8.8.7 • Batalha + FPS e arte no cache")
        self.inventory = None
        self.game_path = ""
        self.last_window = None
        self.missing_checks = 0
        self.client_version = None
        self.install_path = tk.StringVar(value=self.settings.get("install_path", ""))
        self.status_text = tk.StringVar(value="Procurando instalacao do jogo...")
        self.status_color = tk.StringVar(value=COLORS["muted"])
        self.current_page = "dashboard"
        self.current_report = None
        self.page_frames: dict[str, tk.Frame] = {}
        self.game_process_id: int | None = None
        self.game_close_deadline: float | None = None
        self.game_window_hwnd: int | None = None
        self.game_embed_attempts = 0
        self.embedder = None
        configure_automatic(self.settings)
        self.embed_game = tk.BooleanVar(value=self.settings["embed_game"])
        self.embedding = False
        self.auto_festival = tk.BooleanVar(value=self.settings["auto_festival"])
        self.visual_busy = False
        self.play_after_visual = None
        self.prepared_visual = None
        self.playing_original = False
        self.detachment_pending = False
        self.visual_status = tk.StringVar()
        self.visual_result = tk.StringVar(value=self.settings["visual_last_result"] if self.settings["visual_last_result"].startswith("R8.8.7") else "")
        self.visual_updates = deque(maxlen=1)
        self.visual_tick_job = None
        self.editing_media = False
        self.launching = False
        self.poll_job = self.embed_job = None
        self.scan_generation = 0
        self.game_status = tk.StringVar(value="Entre pelo cliente oficial e escolha seu servidor.")
        self.install_path.trace_add("write", self._path_changed)
        self.reminded_date = date.today()
        self.reminded_events: set[str] = set()
        self.icon_images: dict[str, ImageTk.PhotoImage] = {}
        self.brand_image = None
        self.hero_image = None

        # Older installations may have saved a view that no longer ships.
        start_page = self.settings.get("last_page", "dashboard")
        if start_page not in PAGE_TITLES or "--online" in sys.argv:
            start_page = "dashboard"
        self._locate_client()

        self._load_visual_assets()
        self._build_shell()
        self._visual_idle_text()
        self.full_requested = False
        self.hermes_window = None
        self.view = Presentation(self, COLORS, resource_path("assets/video/BnoDisplay.exe"))
        self.show_page("settings" if "--visual" in sys.argv else start_page)
        self._refresh_install_status()
        if "--limpar-cache" in sys.argv:
            self.root.after(300, self.on_clear_cache)
        elif "--online" in sys.argv:
            self.root.after(250, self.on_play)
        else:
            self.root.after(300, self._prepare_closed_cache)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(15000, self._check_event_reminders)

    def _locate_client(self):
        saved_path = self.install_path.get().strip()
        if not saved_path or not (Path(saved_path) / "Naruto Online.exe").is_file():
            found = discover_installation()
            if found:
                self.install_path.set(str(found))
                self._save_settings()

    def _load_visual_assets(self):
        brand = Image.open(resource_path("assets/brand_mark.png")).convert("RGBA")
        brand.thumbnail((54, 54), Image.Resampling.LANCZOS)
        self.brand_image = ImageTk.PhotoImage(brand)
        for name in ("dashboard", "tools", "calendar", "folder", "settings", "play", "search", "quest", "combo", "map", "farm", "server"):
            path = resource_path(f"assets/icons/{name}.png")
            if path.exists():
                image = Image.open(path).convert("RGBA")
                image.thumbnail((25, 25), Image.Resampling.LANCZOS)
                self.icon_images[name] = ImageTk.PhotoImage(image)
        for name, index in {"dashboard":4,"play":7,"quest":5,"calendar":9,
                            "combo":8,"tools":6,"settings":15,"folder":10,
                            "map":12,"farm":14,"server":11,"trophy":13}.items():
            image = sprite_bank.frame("hud", index)
            image.thumbnail((26,26), Image.Resampling.LANCZOS)
            self.icon_images[name] = ImageTk.PhotoImage(image)
        hero = Image.open(resource_path("assets/hero_background.png")).convert("RGB")
        self.hero_image = ImageTk.PhotoImage(hero.resize((980, 335), Image.Resampling.LANCZOS))

    def _build_shell(self):
        self.shell = tk.Frame(self.root, bg=COLORS["background"])
        self.shell.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.shell, bg=COLORS["sidebar"], width=194)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"], padx=12, pady=20)
        brand_row.pack(fill="x")
        tk.Label(brand_row, image=self.brand_image, bg=COLORS["sidebar"]).pack(side="left")
        brand_text = tk.Frame(brand_row, bg=COLORS["sidebar"])
        brand_text.pack(side="left", padx=(10, 0))
        tk.Label(brand_text, text="BETTER", bg=COLORS["sidebar"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(brand_text, text="NARUTO ONLINE", bg=COLORS["sidebar"], fg=COLORS["gold"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(1, 0))

        tk.Frame(self.sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=18, pady=(4, 16))
        tk.Label(self.sidebar, text="MENU", bg=COLORS["sidebar"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 9))

        self.nav_buttons: dict[str, tk.Button] = {}
        nav_items = [
            ("dashboard", "Início", "dashboard"),
            ("game", "Jogo online", "play"),
            ("events", "Central BR", "calendar"),
        ]
        for page, label, icon in nav_items:
            button = self._nav_button(self.sidebar, page, label, icon)
            button.pack(fill="x", padx=7, pady=3)
            self.nav_buttons[page] = button

        more = self._nav_button(self.sidebar, "more", "Mais   ▾", "tools")
        menu = tk.Menu(more, tearoff=False, bg=COLORS["panel"], fg=COLORS["text"],
                       activebackground=COLORS["panel_alt"], activeforeground=COLORS["gold"])
        for key in ("resources", "installation", "settings"):
            menu.add_command(label=PAGE_TITLES[key], command=lambda k=key: self.show_page(k))
        menu.add_separator()
        menu.add_command(label="Comparar jutsus", command=self._compare_actions)
        menu.add_command(label="Conferir arquivos BR", command=lambda: self._open_companion(
            "BNO-Conferir-Recursos-BR.html", "Arquivos BR"))
        menu.add_command(label="Termo de uso", command=lambda: messagebox.showinfo(
            "Termo de uso", resource_path("assets/TERMO-DE-USO.txt").read_text(encoding="utf-8"), parent=self.root))
        menu.add_command(label="Lista de servidores", command=self.on_open_server_list)
        menu.add_command(label="Fechar só o jogo", command=self.on_close_game)
        menu.add_separator()
        menu.add_command(label="Copiar logs", command=self.on_copy_diagnostic)
        menu.add_command(label="Salvar logs em TXT", command=self.on_save_diagnostic)
        more.configure(command=lambda: menu.tk_popup(more.winfo_rootx()+10,
                                                      more.winfo_rooty()+more.winfo_height()))
        more.pack(fill="x", padx=7, pady=3)
        self.nav_buttons["more"] = more
        tk.Frame(self.sidebar, bg=COLORS["sidebar"]).pack(fill="both", expand=True)
        tk.Label(self.sidebar, text=f"BR   /   PLAY {__version__}", bg=COLORS["sidebar"],
                 fg=COLORS["cyan"], font=("Segoe UI", -12, "bold")).pack(anchor="w", padx=20, pady=20)

        self.main = tk.Frame(self.shell, bg=COLORS["background"])
        self.main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=19)
        self.topbar.pack(fill="x")
        self.page_title = tk.Label(self.topbar, text="Início", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 19, "bold"))
        self.page_title.pack(side="left")
        status = tk.Frame(self.topbar, bg=COLORS["panel"], padx=12, pady=8)
        status.pack(side="right")
        self.status_dot = tk.Label(status, text="●", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 10))
        self.status_dot.pack(side="left")
        self.status_label = tk.Label(status, textvariable=self.status_text, bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        self.status_label.pack(side="left", padx=(7, 0))

        self.visual_panel = tk.Frame(self.main,bg=COLORS["panel"],padx=12,pady=5)
        visual_labels = tk.Frame(self.visual_panel,bg=COLORS["panel"])
        visual_labels.pack(side="left",fill="x",expand=True)
        tk.Label(visual_labels,textvariable=self.visual_status,bg=COLORS["panel"],fg=COLORS["cyan"],
                 anchor="w",font=("Segoe UI",10,"bold")).pack(fill="x")
        self.visual_progress = ttk.Progressbar(self.visual_panel,length=155)

        self.content_area = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=5)
        self.content_area.pack(fill="both", expand=True)
        self.content = self.content_area
        self.footer = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=13)
        self.footer.pack(fill="x")
        tk.Label(self.footer, text="W1 CAPITAL  /  BETTER NARUTO ONLINE", bg=COLORS["background"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Label(self.footer, text="Sem coleta de senhas ou cookies", bg=COLORS["background"], fg=COLORS["muted_2"], font=("Segoe UI", 8)).pack(side="right")

    def _nav_button(self, parent, page: str, label: str, icon_name: str) -> tk.Button:
        return tk.Button(
            parent,
            text=f"  {label}",
            image=self.icon_images.get(icon_name),
            compound="left",
            anchor="w",
            command=lambda: self.show_page(page),
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            activebackground=COLORS["panel_alt"],
            activeforeground=COLORS["text"],
            relief="flat",
            borderwidth=0,
            padx=13,
            pady=8,
            cursor="hand2",
            font=("Segoe UI", -14, "bold"),
            highlightthickness=0,
        )

    def _button(self, parent, text: str, command, kind: str = "secondary", width: int | None = None) -> tk.Button:
        if kind == "primary":
            bg, fg, active = COLORS["gold"], COLORS["background"], COLORS["gold_hover"]
        elif kind == "quiet":
            bg, fg, active = COLORS["panel_alt"], COLORS["text"], COLORS["panel_soft"]
        else:
            bg, fg, active = COLORS["panel_soft"], COLORS["text"], COLORS["border"]
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            relief="flat",
            borderwidth=0,
            padx=18,
            pady=11,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            width=width,
            highlightthickness=1,
            highlightbackground=bg,
            highlightcolor=COLORS["gold"],
        )
        button.bind("<Enter>", lambda e: button.configure(bg=active))
        button.bind("<Leave>", lambda e: button.configure(bg=bg))
        return button

    def _card(self, parent, padx: int = 18, pady: int = 17) -> tk.Frame:
        return tk.Frame(parent, bg=COLORS["panel"], highlightbackground=COLORS["border"], highlightthickness=1, padx=padx, pady=pady)

    def _clear_content(self):
        for name, frame in self.page_frames.items():
            if name == "game" and self.game_window_hwnd:
                # Keep the embedded child mapped under the other launcher pages.
                if self.current_page != "game" and frame.winfo_manager() != "place":
                    frame.place(x=0, y=0, relwidth=1, relheight=1)
                    frame.lower()
                continue
            frame.pack_forget()
            frame.place_forget()

    def show_page(self, page: str):
        if self.editing_media:
            self.status_text.set("Aguarde a edição do cache…")
            return
        if page not in PAGE_TITLES:
            page = "dashboard"
        if page != "game":
            if self.current_page == "game":
                self.resume_full = self.view.full
            self.view.set_full(False)
        if page=="game" and not self.view.full:
            self._game_layout()
        elif self.current_page=="game" and page != "game":
            self.topbar.pack(fill="x",before=self.visual_panel if self.visual_busy else self.content_area)
            self.footer.pack(fill="x")
            self.content_area.configure(padx=30,pady=5)
        self.current_page = page
        self.settings["last_page"] = "dashboard" if page == "game" else page
        self._save_settings()
        self.page_title.configure(text=PAGE_TITLES[page])
        for key, button in self.nav_buttons.items():
            selected = key == (page if page in self.nav_buttons else "more")
            button.configure(
                bg=COLORS["panel_alt"] if selected else COLORS["sidebar"],
                fg=COLORS["gold"] if selected else COLORS["muted"],
            )
        self._clear_content()
        if page in self.page_frames and page not in PERSISTENT_PAGES:
            self.page_frames[page].destroy()
            del self.page_frames[page]
        if page not in self.page_frames:
            host = tk.Frame(self.content_area, bg=COLORS["background"])
            self.page_frames[page] = host
            self.content = host
            render = {
                "dashboard": self._render_dashboard,
                "game": self._render_game,
                "resources": lambda: inventory_view.render(self, COLORS, resource_path("assets/catalog.tsv.gz")),
                "events": self._render_events,
                "installation": self._render_installation,
                "settings": self._render_settings,
            }[page]
            render()
        self.content = self.page_frames[page]
        if self.content.winfo_manager() == "place":
            self.content.place_forget()
        self.content.pack(fill="both", expand=True)
        self.content.lift()
        if page == "game" and getattr(self, "resume_full", False):
            self.resume_full = False
            if self.game_window_hwnd:
                self.view.set_full(True)

    def _game_layout(self):
        self.topbar.pack_forget()
        self.footer.pack_forget()
        if self.visual_busy:
            self.visual_panel.pack(fill="x",padx=6,pady=(0,5),before=self.content_area)
        self.content_area.configure(padx=6, pady=6)

    def _compare_actions(self):
        self._open_companion("BNO-Jutsus-0.6.5.html", "Jutsus dos protagonistas")

    def _render_dashboard(self):
        from PIL import ImageOps
        actions = tk.Frame(self.content, bg=COLORS["background"])
        actions.pack(side="bottom", fill="x", pady=(16,4))
        self._button(actions, "JOGAR ONLINE   ›", self.on_play, "primary", 18).pack(side="left")
        hero = tk.Canvas(self.content, bg=COLORS["panel"], highlightthickness=0)
        hero.pack(fill="both", expand=True)
        hero.create_image(0,0,image=self.hero_image,anchor="nw",tags="art")
        caption="Festival de Inverno" if self.auto_festival.get() else "Naruto Online"
        hero.create_text(34,44,text="BETTER NARUTO ONLINE     •     BRASIL    /    R8.8.7",anchor="w",
                         fill=COLORS["gold"],font=("Segoe UI",-13,"bold"))
        hero.create_text(32,91,text=caption,anchor="w",fill="white",font=("Segoe UI",-36,"bold"))
        self._button(hero, "Comparar jutsus", self._compare_actions, "quiet").place(x=34,y=136)
        path = sprite_bank.ROOT / "vila.webp"
        if not self.auto_festival.get():
            return
        # Decode only on the home page, never while playing.
        pending = None
        def render():
            nonlocal pending
            pending = None
            if self.current_page != "dashboard" or not hero.winfo_ismapped():
                return
            try:
                with Image.open(path) as art:
                    if max(art.size)>4096:
                        return
                    size=(min(2560,hero.winfo_width()),min(1440,hero.winfo_height()))
                    if min(size) < 12:
                        return
                    image=ImageOps.fit(art.convert("RGB"),size,Image.Resampling.BILINEAR,
                                       centering=(.5,.15))
                fade=Image.new("L",(256,1))
                fade.putdata([round(232*max(0,1-x/190)**1.35) for x in range(256)])
                image.paste(COLORS["background"], (0,0,*size), fade.resize(size))
                portrait = sprite_bank.frame("retratos", 2)
                portrait.thumbnail((int(size[0]*.54), size[1]-4), Image.Resampling.LANCZOS)
                image.paste(portrait, (size[0]-portrait.width-8, size[1]-portrait.height), portrait)
                hero.art=ImageTk.PhotoImage(image)
                hero.itemconfigure("art",image=hero.art)
            except (ValueError,OSError,Image.DecompressionBombError):
                return
        def resized(_):
            nonlocal pending
            if pending is not None:
                hero.after_cancel(pending)
            pending = hero.after(150,render)
        hero.bind("<Configure>", resized)
        hero.bind("<Destroy>", lambda _: hero.after_cancel(pending) if pending else None)

    def _render_game(self):
        header = tk.Frame(self.content, bg=COLORS["background"])
        self.game_header = header
        header.pack(fill="x", pady=(0, 10))
        self.game_button = self._button(header, "INICIAR JOGO", self.on_play, "primary")
        self.game_button.pack(side="left")
        self._button(header, "TELA CHEIA  F11", self.view.toggle, "quiet").pack(side="left", padx=7)
        self.close_game_button = self._button(header, "FECHAR JOGO", self.on_close_game, "quiet")
        self.close_game_button.pack(side="left",padx=(7,0))
        self.close_game_button.configure(state="normal" if self.game_process_id else "disabled")
        tk.Label(header, textvariable=self.game_status, bg=COLORS["background"], fg=COLORS["muted"],
                 font=("Segoe UI", 9), wraplength=235, justify="left").pack(side="left", padx=12)
        self.game_host = tk.Frame(self.content, bg="#050A11", highlightbackground=COLORS["border"], highlightthickness=1)
        self.game_host.pack(fill="both", expand=True)
        self.game_host.bind("<Configure>", self._resize_embedded_game)
        self.game_placeholder = tk.Frame(self.game_host,bg=COLORS["panel"],padx=18,pady=16)
        tk.Label(self.game_placeholder, text="REGISTROS DA SESSÃO", bg=COLORS["panel"],
                 fg=COLORS["gold"], font=("Segoe UI",10,"bold")).pack(anchor="w")
        self.recovery = tk.Frame(self.game_placeholder,bg=COLORS["panel"])
        self._button(self.recovery, "TENTAR NOVA ABERTURA", self._reopen_client, "primary").pack(side="left")
        tk.Label(self.recovery,text="O jogo está ativo sem uma janela visível. Use Fechar jogo para encerrar a sessão.",
                 bg=COLORS["panel"], fg=COLORS["muted"], wraplength=385, justify="left").pack(side="left", padx=12)
        self.timeline = tk.Text(self.game_placeholder, bg=COLORS["panel"], fg=COLORS["text"],
                                font=("Consolas",10),wrap="word",relief="flat", padx=0, pady=12)
        self.timeline.pack(fill="both",expand=True)
        self._display_session()

    def _display_session(self):
        if hasattr(self, "timeline"):
            if not self.game_window_hwnd:
                self.game_placeholder.place(relx=.5,rely=.5,anchor="center",relwidth=.91,relheight=.85)
            self.timeline.configure(state="normal")
            self.timeline.delete("1.0","end")
            self.timeline.insert("end",self.session.text())
            self.timeline.see("end")
            self.timeline.configure(state="disabled")

    def _log(self, event):
        self.session.note(event)
        if not self.game_window_hwnd:
            self._display_session()

    def _need_window(self):
        self.status_text.set("Sem janela visível")
        self.game_status.set("Buscando a janela do jogo…")
        self.game_button.configure(text="BUSCAR JANELA")
        if not self.recovery.winfo_manager():
            self._log("Processo ativo sem janela visível • nova abertura disponível")
            self.recovery.pack(fill="x", before=self.timeline, pady=(10,0))

    def _reopen_client(self):
        if self.launching or self.game_window_hwnd or not self.game_process_id:
            return
        if self.embedder and self.embedder.find_window(self.game_process_id):
            self.on_play()
            return
        for job in (self.embed_job, self.poll_job):
            if job is not None:
                self.root.after_cancel(job)
        self.embed_job = self.poll_job = None
        self.game_process_id = None
        self.recovery.pack_forget()
        self._log("Nova abertura solicitada pelo usuário")
        self.on_play(reopen=True)

    def on_close_game(self):
        pid = self.game_process_id
        if not pid or self.launching or not self.game_launcher.running():
            return
        now = monotonic()
        if self.game_close_deadline is not None:
            if now < self.game_close_deadline:
                self.status_text.set("Aguardando o encerramento do cliente…")
                return
            if not self.game_launcher.running():
                return
            if messagebox.askyesno("Forçar fechamento do jogo",
                                   "O cliente não encerrou. Forçar o fechamento do Naruto Online? "
                                   "A sessão do jogo será encerrada imediatamente.",parent=self.root):
                if self.game_launcher.terminate_current(pid):
                    self.game_close_deadline = monotonic()+6
                    self.status_text.set("Encerrando o jogo…")
                    self._log("Fechamento forçado do cliente solicitado pelo usuário")
                else:
                    self.status_text.set("Não foi possível encerrar o cliente")
            return

        self.view.set_full(False)
        self.view.stop()
        self.embedding=False
        if self.embed_job is not None:
            self.root.after_cancel(self.embed_job)
            self.embed_job=None
        sent=False
        if self.embedder:
            try:
                hwnd=self.game_window_hwnd or self.embedder.find_window(pid,include_hidden=True)
                if self.game_window_hwnd:
                    self.embedder.detach()
                    if hwnd:
                        self.embedder.restore_minimized(hwnd)
                sent=bool(hwnd and self.embedder.request_close(hwnd,pid))
            except OSError:
                pass
        self.game_window_hwnd = None
        self.game_close_deadline = now+6 if sent else now
        self.status_text.set("Encerrando o jogo…" if sent else "Cliente sem janela para fechar")
        self.game_status.set("O BNO continua aberto. Aguarde o cliente fechar.")
        self.close_game_button.configure(text="FECHANDO…" if sent else "FORÇAR FECHAMENTO")
        self._log("Solicitado fechamento do jogo" if sent else "Janela indisponível para fechamento normal")

    def _watch_game(self):
        self.poll_job = None
        closing = self.game_close_deadline is not None
        if closing and self.game_launcher.running():
            if monotonic()>=self.game_close_deadline:
                self.close_game_button.configure(text="FORÇAR FECHAMENTO")
                self.game_status.set("O jogo ainda está ativo. Confira a janela ou use Forçar fechamento.")
            self.poll_job=self.root.after(500,self._watch_game)
            return
        attached = self.game_window_hwnd and self.embedder and self.embedder.is_attached()
        if self.game_window_hwnd and not attached:
            # Confirm a transient reparent before dropping fullscreen and video.
            if not self.detachment_pending and self.game_launcher.running():
                self.detachment_pending = True
                self.poll_job = self.root.after(300, self._watch_game)
                return
            self.full_requested = self.full_requested or self.view.full
            self.view.set_full(False)
            self.embedder.detach()
            self.game_window_hwnd = None
            self._log("Janela integrada fechada")
            if self.embedding and self.game_launcher.running():
                self.game_embed_attempts = 0
                self.embed_job = self.root.after(300, self._try_embed_game_window)
        self.detachment_pending = False
        if attached or self.game_launcher.running():
            if not self.embedding and self.embedder:
                try:
                    hwnd = self.embedder.find_window(self.game_process_id)
                    if not hwnd:
                        self.missing_checks += 1
                        if self.missing_checks >= 2:
                            self._need_window()
                    else:
                        self.missing_checks = 0
                        self.recovery.pack_forget()
                        if self.last_window != hwnd:
                            self.game_button.configure(text="VOLTAR AO JOGO")
                            self.status_text.set("Cliente aberto")
                            self.game_status.set("Cliente em janela separada.")
                            if self.embed_game.get() and self.game_embed_attempts >= 60:
                                self.embedding = True
                                self.game_embed_attempts = 0
                                self.embed_job = self.root.after(100, self._try_embed_game_window)
                    if hwnd != self.last_window:
                        self.last_window = hwnd
                        self._log("Janela do cliente visível" if hwnd else "Aguardando janela do cliente")
                except OSError:
                    pass
            self.poll_job = self.root.after(1800, self._watch_game)
            return
        if self.embed_job is not None:
            self.root.after_cancel(self.embed_job)
            self.embed_job = None
        code = self.game_launcher.result_code()
        self.session.exit(code)
        self._display_session()
        # Keep the session reserved while the updater replaces the process.
        # Never relaunch it or prepare the cache during this interval.
        previous, path = self.game_process_id, self.game_path
        attempts = 0
        def check():
            nonlocal attempts
            self.poll_job = None
            if previous != self.game_process_id or path != self.game_path:
                return
            attempts += 1
            self._background(lambda: find_running_game_process(path), finish)
        def finish(pid, error):
            if previous != self.game_process_id or path != self.game_path:
                return
            if not closing and not error and pid and self.game_launcher.follow(pid):
                self.game_process_id = pid
                self._check_client_version()
                self.game_status.set("Cliente reiniciado.")
                self._log("Novo processo da mesma instalação detectado")
                if self.embedding:
                    self.game_embed_attempts = 0
                    self.embed_job = self.root.after(300, self._try_embed_game_window)
                self.poll_job = self.root.after(1600, self._watch_game)
                return
            if not closing and attempts < 6:
                self.poll_job = self.root.after(1000, check)
                return
            self.game_process_id = self.game_window_hwnd = self.last_window = None
            self.full_requested = False
            self.game_close_deadline = None
            self.close_game_button.configure(text="FECHAR JOGO",state="disabled")
            self.embedding = False
            self.recovery.pack_forget()
            self.game_button.configure(text="INICIAR JOGO")
            self.game_status.set("Cliente encerrado. Os logs estão disponíveis.")
            self.status_text.set("Pronto para iniciar")
            self.prepared_visual = None
            self._visual_idle_text()
            if not self.playing_original:
                self._prepare_closed_cache(self.game_path)
        if closing:
            finish(None, None)
        else:
            self.game_status.set("Verificando se o cliente reiniciou…")
            self.poll_job = self.root.after(1000, check)

    def _visual_idle_text(self):
        if self.visual_busy:
            return
        self.visual_panel.pack_forget()
        self.visual_status.set("")

    def _visual_auto_changed(self):
        self._save_settings()
        self._visual_idle_text()
        if self.auto_festival.get():
            self._prepare_closed_cache()

    def _visual_start(self):
        self.visual_busy = True
        self.visual_panel.pack(fill="x",padx=6,pady=(0,5),before=self.content_area)
        self.visual_updates.clear()
        self.visual_status.set("Buscando o cache do jogo…")
        self.visual_result.set("O resultado aparece quando esta operação terminar.")
        self.visual_progress.configure(mode="indeterminate")
        self.visual_progress.pack(side="right",padx=(9,0))
        self.visual_progress.start(25)
        self.visual_tick_job = self.root.after(80,self._visual_tick)
        return lambda done,total,stage:self.visual_updates.append((done,total,stage))

    def _visual_tick(self):
        self.visual_tick_job = None
        if not self.visual_busy:
            return
        try:
            done,total,stage = self.visual_updates.pop()
        except IndexError:
            pass
        else:
            if total:
                if self.visual_progress["mode"] != "determinate":
                    self.visual_progress.stop()
                self.visual_progress.configure(mode="determinate",maximum=total,value=done)
                self.visual_status.set(f"{stage} · {done}/{total}")
            else:
                if self.visual_progress["mode"] != "indeterminate":
                    self.visual_progress.configure(mode="indeterminate")
                    self.visual_progress.start(25)
                self.visual_status.set(stage+"…")
        self.visual_tick_job = self.root.after(80,self._visual_tick)

    def _visual_finish(self,message):
        self.visual_busy = False
        if self.visual_tick_job is not None:
            self.root.after_cancel(self.visual_tick_job)
            self.visual_tick_job = None
        self.visual_progress.stop()
        self.visual_progress.pack_forget()
        self.visual_result.set("R8.8.7 · "+message)
        self.settings["visual_last_result"] = self.visual_result.get()
        self._visual_idle_text()
        self._log(message)
        self._save_settings()

    def on_clear_cache(self):
        if self.game_process_id or self.launching:
            self.status_text.set("Feche o jogo para limpar o cache")
            messagebox.showinfo("Limpar cache", "Use Fechar jogo e aguarde o encerramento do cliente.",parent=self.root)
            return
        if self.visual_busy or self.editing_media:
            self.status_text.set("Aguarde a operação do cache terminar…")
            return
        if not messagebox.askyesno("Limpar cache do jogo",
                                   "Limpar os blocos de mídia dos perfis do Naruto Online e ligar o tema automático?\n\n"
                                   "O cliente vai baixar os recursos novamente. Após visitar a área, feche o jogo pelo BNO "
                                   "e aguarde o preparo antes de entrar de novo. Logins, ajustes e artes serão preservados.",
                                   parent=self.root):
            return
        path = self.install_path.get().strip()
        self.editing_media = True
        self.prepared_visual = None
        preferred = self.settings.get("cache_path")
        self.auto_festival.set(True)
        self._save_settings()
        self._visual_start()(0,0,"Limpando o cache do jogo")

        def finished(message,error):
            self.editing_media = False
            self._visual_finish(message if not error else "Falha na limpeza · "+automatic.cache_error(error))

        self._background(lambda:cache_maintenance.clear(path,preferred),finished)

    def _prepare_closed_cache(self,path=None):
        path = path or self.install_path.get().strip()
        if (not path or not self.auto_festival.get() or
                self.game_process_id or self.launching or self.visual_busy or self.editing_media):
            return
        preferred = self.settings.get("cache_path")
        progress = self._visual_start()

        def prepare():
            result = automatic.prepare(path,studio.asset_root(),preferred,progress,strict=True)
            stamp = automatic.cache_stamp(path,preferred,studio.asset_root())
            return result, (path,preferred,stamp) if stamp else None

        def prepared(value,error):
            self.prepared_visual = value[1] if not error else None
            self._visual_finish(value[0] if not error else self._preparation_error(error))
            queued = self.play_after_visual
            self.play_after_visual = None
            if queued is not None:
                if queued or not error:
                    self.on_play(without_mods=queued)
                else:
                    self.status_text.set("Preparo incompleto · tente novamente ou jogue sem mods")

        self._background(prepare,prepared)

    def _preparation_error(self,error):
        if isinstance(error,automatic.PreparationBlocked):
            return str(error)
        return "Preparo interrompido · "+automatic.cache_error(error)

    def _try_embed_game_window(self):
        self.embed_job = None
        if not self.embedding or self.game_window_hwnd or not self.game_process_id or not self.embedder or not hasattr(self, "game_host") or not self.game_host.winfo_exists():
            return
        try:
            hwnd = self.embedder.find_window(self.game_process_id)
            if hwnd and self.game_embed_attempts < 5 and self.embedder.restore_minimized(hwnd):
                if self.game_embed_attempts == 0:
                    self._log("Restaurando a janela minimizada")
                self.game_embed_attempts += 1
                self.embed_job = self.root.after(300, self._try_embed_game_window)
                return
            if hwnd:
                self.game_host.update_idletasks()
                self.embedder.attach(hwnd, self.game_host.winfo_id(), self.game_host.winfo_width(), self.game_host.winfo_height())
                self.game_window_hwnd = hwnd
                if hasattr(self, "game_placeholder") and self.game_placeholder.winfo_exists():
                    self.game_placeholder.place_forget()
                self.recovery.pack_forget()
                self.status_text.set("Cliente aberto")
                self.game_status.set("F11 para tela cheia.")
                self._log("Janela integrada")
                self.game_button.configure(text="JOGO ABERTO")
                if self.full_requested or self.settings["auto_fullscreen"]:
                    self.root.after(120, lambda: self.view.set_full(True))
                self.full_requested = False
                return
        except Exception as exc:
            self.embedding = False
            self._log(f"Integração indisponível • {type(exc).__name__} • Windows {getattr(exc,'winerror',0)}")
            self.game_button.configure(text="BUSCAR JANELA")
            self.game_status.set("Use a janela do cliente.")
            try:
                self.embedder.focus(self.game_process_id)
            except OSError:
                pass
            return
        self.game_embed_attempts += 1
        if self.game_embed_attempts == 8:
            self._need_window()
        if self.game_embed_attempts < 60:
            self.game_status.set(f"Aguardando a janela oficial ({self.game_embed_attempts}/60)...")
            self.embed_job = self.root.after(500, self._try_embed_game_window)
        else:
            self.embedding = False
            self._log("Janela não localizada em 30 segundos")
            self._need_window()

    def _resize_embedded_game(self, _event=None):
        if self.embedder and self.game_window_hwnd and hasattr(self, "game_host") and self.game_host.winfo_exists():
            try:
                self.embedder.resize(self.game_host.winfo_width(), self.game_host.winfo_height())
            except Exception:
                pass

    def _open_br(self):
        self._open_companion('Central-BR.html', 'Central BR')

    def _open_companion(self, filename, title):
        import webbrowser
        path = studio.asset_root().parent / filename
        if not path.is_file():
            path = resource_path("assets/" + filename.lower())
        if not path.is_file() or not webbrowser.open(path.resolve().as_uri(),new=2):
            messagebox.showinfo(title, f"Abra {filename} na pasta do pacote.", parent=self.root)

    def _open_hermes(self):
        if self.hermes_window and self.hermes_window.window.winfo_exists():
            self.hermes_window.window.lift()
            return
        self.hermes_window = HermesWindow(self, COLORS, resource_path)

    def _render_events(self):
        hub=self._card(self.content,15,10)
        hub.pack(fill="x",pady=(0,12))
        self._button(hub, "ABRIR CENTRAL BR", self._open_br, "primary").pack(side="right")
        self._button(hub, "VER JUTSUS", self._compare_actions).pack(side="right", padx=8)
        tk.Label(hub,text="Brasil   /   Central e jutsus",bg=COLORS["panel"],
                 fg=COLORS["text"],font=("Segoe UI",12,"bold")).pack(anchor="w")
        tk.Label(hub,text="Planejamento no navegador. Sem acesso à conta.",bg=COLORS["panel"],
                 fg=COLORS["muted"],font=("Segoe UI",9)).pack(anchor="w")
        self._button(self.content, "HERMES NINJA", self._open_hermes, "secondary").pack(anchor="w", pady=(0, 10))
        header = tk.Frame(self.content, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 13))
        left = tk.Frame(header, bg=COLORS["background"])
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Seus lembretes", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(left, text="Use o horário confirmado pelos administradores do servidor.", bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
        self._button(header, "+ ADICIONAR LEMBRETE", self.on_add_event, "primary").pack(side="right")

        events = self.events_store.load()
        if not events:
            empty = self._card(self.content, 24, 26)
            empty.pack(fill="x", pady=(6, 0))
            tk.Label(empty, text="Sua agenda está vazia", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
            tk.Label(empty, text="Adicione Raposa, eventos semanais ou qualquer atividade com o horário que voce deseja acompanhar.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 14))
            self._button(empty, "CRIAR PRIMEIRO LEMBRETE", self.on_add_event, "quiet").pack(anchor="w")
            return

        for index, event in enumerate(events):
            card = self._card(self.content, 17, 13)
            card.pack(fill="x", pady=(0, 9))
            label = event["name"].casefold()
            symbol = next((icon for word,icon in (("arena","play"),("torneio","trophy"),
                           ("guild","server"),("festival","map"),("jardim","farm"),
                           ("raposa","combo"),("missão","quest")) if word in label),"calendar")
            tk.Label(card,image=self.icon_images[symbol],bg=COLORS["panel"]).pack(side="left",padx=(0,10))
            tk.Label(card, text=event["time"], bg=COLORS["panel"], fg=COLORS["gold"], font=("Segoe UI", 17, "bold"), width=8, anchor="w").pack(side="left")
            details = tk.Frame(card, bg=COLORS["panel"])
            details.pack(side="left", fill="x", expand=True)
            tk.Label(details, text=event["name"], bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 10, "bold")).pack(anchor="w")
            if event.get("note"):
                tk.Label(details, text=event["note"], bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 8)).pack(anchor="w", pady=(3, 0))
            self._button(card, "REMOVER", lambda i=index: self.on_remove_event(i), "quiet").pack(side="right")

    def _render_installation(self):
        tk.Label(self.content, text="Localize a pasta original do Naruto Online", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(self.content, text="Selecione a pasta que contém Naruto Online.exe. A verificação é somente de leitura.", bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        path_card = self._card(self.content, 18, 18)
        path_card.pack(fill="x")
        tk.Label(path_card, text="CAMINHO DA INSTALAÇÃO", bg=COLORS["panel"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        path_row = tk.Frame(path_card, bg=COLORS["panel"])
        path_row.pack(fill="x", pady=(9, 0))
        entry = tk.Entry(path_row, textvariable=self.install_path, bg=COLORS["panel_alt"], fg=COLORS["text"], insertbackground=COLORS["text"], relief="flat", font=("Segoe UI", 9))
        entry.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 9))
        self._button(path_row, "PROCURAR", self.on_browse, "quiet").pack(side="left", padx=(0, 8))
        self._button(path_row, "VERIFICAR", self.on_scan, "primary").pack(side="left")

        self.scan_result = tk.Frame(self.content, bg=COLORS["background"])
        self.scan_result.pack(fill="both", expand=True, pady=(16, 0))
        self._show_scan_result(self.current_report)

    def _show_scan_result(self, report):
        if not hasattr(self, "scan_result") or not self.scan_result.winfo_exists():
            return
        for child in self.scan_result.winfo_children():
            child.destroy()
        if report is None:
            card = self._card(self.scan_result, 20, 20)
            card.pack(fill="x")
            tk.Label(card, text="Aguardando verificação", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(card, text="Clique em VERIFICAR para conferir o executável, os componentes CEF e o plugin Flash instalado.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
            return
        card = self._card(self.scan_result, 20, 18)
        card.pack(fill="x")
        status = "COMPONENTES ENCONTRADOS" if report.valid else "ARQUIVOS OBRIGATORIOS AUSENTES"
        color = COLORS["green"] if report.valid else COLORS["red"]
        tk.Label(card, text=status, bg=COLORS["panel"], fg=color, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(card, text=f"BNO Play {__version__}    |    Cliente {report.client_version}    |    CEF {report.cef_version}    |    {report.file_count} arquivos", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 8))
        if report.missing_required:
            tk.Label(card, text="Ausentes: " + ", ".join(report.missing_required), bg=COLORS["panel"], fg=COLORS["red"], font=("Segoe UI", 8), wraplength=900, justify="left").pack(anchor="w")
        else:
            tk.Label(card, text="Todos os arquivos essenciais foram encontrados.", bg=COLORS["panel"], fg=COLORS["green"], font=("Segoe UI", 9)).pack(anchor="w")
        actions = tk.Frame(card, bg=COLORS["panel"])
        actions.pack(anchor="w", pady=(14, 0))
        self._button(actions, "INICIAR JOGO", self.on_play, "primary").pack(side="left", padx=(0, 8))
        self._button(actions, "COPIAR LOGS", self.on_copy_diagnostic, "quiet").pack(side="left", padx=(0, 8))
        self._button(actions, "SALVAR TXT", self.on_save_diagnostic, "quiet").pack(side="left", padx=(0, 8))
        self._button(actions, "ABRIR PASTA", self.on_open_game_folder, "quiet").pack(side="left")

    def _show_art_report(self):
        summary = self.visual_result.get() or "Aguardando o primeiro preparo."
        report = user_data_dir() / "visual-br.txt"
        try:
            details = report.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            details = ""
        dialog = tk.Toplevel(self.root)
        dialog.title("Relatório de aplicação")
        dialog.transient(self.root)
        dialog.geometry("740x460")
        scroll = ttk.Scrollbar(dialog)
        scroll.pack(side="right", fill="y")
        text = tk.Text(dialog, wrap="word", bg=COLORS["background"], fg=COLORS["text"],
                       font=("Segoe UI",10), padx=16, pady=12, yscrollcommand=scroll.set)
        scroll.config(command=text.yview)
        text.pack(fill="both", expand=True)
        text.insert("end", summary)
        if details:
            text.insert("end", "\n\nÚltimo relatório gravado\n\n" + details)
        text.configure(state="disabled")

    def _locate_cache(self):
        if self.visual_busy or self.editing_media or self.game_process_id or self.launching:
            messagebox.showinfo("Cache", "Aguarde o fim do preparo e feche o jogo.", parent=self.root)
            return
        folder = filedialog.askdirectory(parent=self.root, title="Localizar cache do jogo")
        if folder:
            self.settings["cache_path"] = folder
            self.prepared_visual = None
            self._visual_auto_changed()

    def _render_settings(self):
        card = self._card(self.content, 22, 20)
        card.pack(fill="x", pady=(0, 14))
        tk.Label(card, text="Preferencias do launcher", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(card, text="As preferencias ficam no perfil local do Windows. Nenhuma senha ou sessao do jogo e salva pelo Better Naruto Online.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=870, justify="left").pack(anchor="w", pady=(6, 15))
        tk.Label(card, text="Arte e música são preparadas automaticamente. F11 alterna entre janela e tela cheia.",
                 bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI",9)).pack(anchor="w",pady=(2,11))
        tk.Label(card, text="Pasta do jogo", bg=COLORS["panel"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        row = tk.Frame(card, bg=COLORS["panel"])
        row.pack(fill="x", pady=(7, 0))
        tk.Entry(row, textvariable=self.install_path, bg=COLORS["panel_alt"], fg=COLORS["text"], insertbackground=COLORS["text"], relief="flat").pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 9))
        self._button(row, "PROCURAR", self.on_browse, "quiet").pack(side="left")
        actions = tk.Frame(card, bg=COLORS["panel"])
        actions.pack(anchor="w", pady=(13, 0))
        self._button(actions, "SALVAR PREFERÊNCIAS", self.on_save_settings, "primary").pack(side="left")
        tools = tk.Frame(card, bg=COLORS["panel"])
        tools.pack(anchor="w", pady=(10,0))
        for label, command in (("RELATÓRIO", self._show_art_report), ("LOCALIZAR CACHE", self._locate_cache),
                               ("LIMPAR CACHE", self.on_clear_cache), ("JOGAR SEM MODS", self.on_play_original)):
            self._button(tools, label, command, "quiet").pack(side="left", padx=(0,6))

        links = self._card(self.content, 22, 18)
        links.pack(fill="x")
        tk.Label(links, text="Links e suporte", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self._button(links, "REPOSITORIO NO GITHUB", self.on_open_repository, "quiet").pack(anchor="w", pady=(12, 7))
        self._button(links, "LISTA OFICIAL DE SERVIDORES", self.on_open_server_list, "quiet").pack(anchor="w")

    def _save_settings(self):
        self.settings["install_path"] = self.install_path.get().strip()
        self.settings["embed_game"] = bool(self.embed_game.get())
        self.settings["auto_festival"] = bool(self.auto_festival.get())
        try:
            self.settings_store.save(self.settings)
            return True
        except OSError:
            self.status_text.set("Não foi possível salvar as preferências")

    def _path_changed(self, *_):
        self.current_report = None
        self.scan_generation += 1
        if self.current_page == "installation":
            self._show_scan_result(None)

    def _background(self, operation, complete):
        # Only the Tk thread reads/writes widgets, including after() callbacks.
        results = queue.SimpleQueue()
        def run():
            try:
                results.put((operation(), None))
            except Exception as error:
                results.put((None, error))

        def receive():
            try:
                value, error = results.get_nowait()
            except queue.Empty:
                self.root.after(75, receive)
                return
            complete(value, error)

        threading.Thread(target=run, daemon=True).start()
        self.root.after(75, receive)

    def _refresh_install_status(self):
        path = self.install_path.get().strip()
        self.scan_generation += 1
        generation = self.scan_generation
        if not path:
            self.status_text.set("Selecione a pasta do cliente em Mais → Instalação")
            return
        self.status_text.set("Verificando instalação…")
        def finished(report, error):
            if generation != self.scan_generation:
                return
            self.current_report = report
            self._log(("Verificação concluída • " + str(report.file_count) + " componentes presentes") if report else "Falha ao ler instalação")
            if not self.game_process_id and not self.launching:
                valid = report is not None and report.valid
                color = COLORS["green"] if valid else COLORS["gold"]
                self.status_text.set("Cliente encontrado" if valid else "Verifique a instalação")
                self.status_label.configure(fg=color)
                self.status_dot.configure(fg=color)
            self._show_scan_result(report)
            if error:
                self.status_text.set("Pasta inacessível")
        self._background(lambda: self.scanner.inspect(path), finished)

    def on_browse(self):
        folder = filedialog.askdirectory(title="Selecione a pasta do Naruto Online")
        if folder:
            self.install_path.set(folder)
            self._save_settings()
            self._refresh_install_status()

    def _check_client_version(self):
        path, pid = self.game_path, self.game_process_id
        if not path or not pid:
            return
        def finish(version, error):
            if error or (path,pid)!=(self.game_path,self.game_process_id):
                return
            if version != self.client_version:
                old, self.client_version = self.client_version,version
                self._log(f"Arquivo {GAME_EXE} • " + (f"{old} → " if old else "") + version)
                if self.install_path.get().strip()==path:
                    self._refresh_install_status()
        self._background(lambda:client_file_version(Path(path)/GAME_EXE),finish)

    def on_play_original(self):
        self.on_play(without_mods=True)

    def on_play(self, *, reopen=False, without_mods=False):
        if self.editing_media:
            self.status_text.set("Aguarde a operação do cache terminar…")
            return
        original = without_mods or not self.auto_festival.get() or (reopen and self.playing_original)
        if self.visual_busy:
            if not self.launching:
                self.play_after_visual = original
                self.status_text.set("A abertura aguarda o fim da operação do cache…")
            return
        if self.launching or self.game_close_deadline is not None:
            return
        if self.game_process_id:
            if without_mods and not self.playing_original:
                self.status_text.set("Feche o jogo antes de abrir sem mods")
                self.game_status.set("Use Fechar jogo antes de mudar o modo.")
                self.show_page("game")
                return
            self.show_page("game")
            if not self.game_window_hwnd and self.embedder and self.game_launcher.running():
                if self.embed_game.get() or self.full_requested:
                    if self.embed_job is not None:
                        self.root.after_cancel(self.embed_job)
                    self.embedding = True
                    self.game_embed_attempts = 0
                    self._try_embed_game_window()
                    return
                try:
                    if not self.embedder.find_window(self.game_process_id):
                        self._need_window()
                    elif not self.embedder.focus(self.game_process_id):
                        self.game_status.set("Use Alt+Tab para voltar ao jogo.")
                except OSError:
                    self.game_status.set("Use Alt+Tab para voltar ao jogo.")
            return
        path = self.game_path if reopen else self.install_path.get().strip()
        if not path:
            self.show_page("installation")
            self.on_browse()
            path = self.install_path.get().strip()
            if not path:
                return
        self.launching = True
        self.last_window = None
        self.missing_checks = 0
        self.game_embed_attempts = 0
        self.game_path = path
        self.client_version = None
        if self.current_report and self.current_report.root==Path(path):
            self.client_version = self.current_report.client_version
            self._log(f"Antes da abertura • BNO {__version__} • Cliente {self.client_version}")
        self._log("Início solicitado")
        self.embedding = bool(self.embed_game.get()) and os.name == "nt"
        progress = self._visual_start() if not reopen else None
        self.status_text.set("Preparando a abertura sem mods…" if original else "Conferindo o preparo do visual…")
        self._save_settings()
        report = []
        prepared_visual = self.prepared_visual
        last_result = self.settings["visual_last_result"].removeprefix("Último preparo · ").removeprefix("R8.8.7 · ")
        self.prepared_visual = None
        preferred = self.settings.get("cache_path")

        def start():
            if not reopen:
                if find_running_game_process(path):
                    raise automatic.PreparationBlocked("Feche o cliente aberto antes de mudar o modo visual")
                if original:
                    report.append(automatic.restore_for_play(path,studio.asset_root(),preferred,progress))
                else:
                    stamp = automatic.cache_stamp(path,preferred,studio.asset_root()) if prepared_visual else None
                    if stamp and prepared_visual==(path,preferred,stamp):
                        report.append(last_result)
                    else:
                        report.append(automatic.prepare(path,studio.asset_root(),preferred,progress,strict=True))
                progress(0,0,"Abrindo o cliente")
            return self.game_launcher.launch(path,reopen=reopen)

        def launched(result, error):
            self.launching = False
            if progress:
                self._visual_finish(report[0] if report else self._preparation_error(error))
            if error and not report and not reopen:
                self.status_text.set("Preparo incompleto · tente novamente ou jogue sem mods" if not original else
                                     "A abertura sem mods foi interrompida")
                return
            if error or not result.process_id:
                self.status_text.set("Confira o cliente")
                self._log("Falha ao iniciar o cliente")
                self.show_page("installation")
                messagebox.showinfo("Cliente oficial", "Confira a pasta do jogo." if error else result.message, parent=self.root)
                return
            self.playing_original = original
            self.game_process_id = result.process_id
            self._log("Cache preservado durante a partida • preparo somente com o cliente fechado")
            self._visual_idle_text()
            self._check_client_version()
            self.root.after(30000,self._check_client_version)
            self.show_page("game")
            self.game_button.configure(text="VOLTAR AO JOGO")
            self.close_game_button.configure(text="FECHAR JOGO",state="normal")
            self._log("Processo do cliente iniciado" if result.started else "Processo existente • buscando janela")
            self.status_text.set("Buscando janela…")
            for label in (self.status_label, self.status_dot):
                label.configure(fg=COLORS["green"])
            self.game_status.set("Faça login e escolha o servidor no cliente.")
            # Reusing a running client still requires finding and attaching
            # its window. A PID alone is not a successful integration.
            try:
                self.embedder = NativeWindowEmbedder()
                if self.embedding:
                    self.game_embed_attempts = 0
                    self._log("Procurando a janela para integração")
                    self.embed_job = self.root.after(500 if result.started else 100, self._try_embed_game_window)
                elif not result.started:
                    self.on_play()
            except OSError:
                self.embedder = None
                self.embedding = False
            self.poll_job = self.root.after(1400, self._watch_game)

        self._background(start, launched)

    def on_scan(self):
        if self.current_page != "installation":
            self.show_page("installation")
        if not self.install_path.get().strip():
            self.on_browse()
            return
        self._save_settings()
        self._refresh_install_status()

    def on_open_game_folder(self):
        path = self.install_path.get().strip()
        if not path or not Path(path).is_dir() or not open_path(path):
            messagebox.showinfo("Pasta do jogo", "A pasta do jogo ainda nao foi localizada.")

    def on_open_server_list(self):
        if not open_official_server_list():
            messagebox.showinfo("Servidores BR", "Abra https://naruto.narutowebgame.com/pt/serverlist/ no navegador.")

    def on_open_repository(self):
        import webbrowser
        webbrowser.open(GITHUB_REPOSITORY, new=2)

    def on_add_event(self):
        name = simpledialog.askstring("Novo lembrete", "Nome do evento ou atividade:", parent=self.root)
        if name is None:
            return
        event_time = simpledialog.askstring("Horario", "Horario local (HH:MM):", parent=self.root)
        if event_time is None:
            return
        note = simpledialog.askstring("Observacao", "Observacao opcional:", parent=self.root) or ""
        try:
            self.events_store.add(name, event_time, note)
        except ValueError as exc:
            messagebox.showwarning("Lembrete invalido", str(exc))
            return
        self.show_page("events")

    def on_remove_event(self, index: int):
        if messagebox.askyesno("Remover lembrete", "Deseja remover este lembrete da agenda local?"):
            self.events_store.remove(index)
            self.show_page("events")

    def on_save_settings(self):
        if not self._save_settings():
            messagebox.showerror("Configurações", "Não foi possível salvar as preferências neste perfil.")
            return
        self._refresh_install_status()
        messagebox.showinfo("Configurações", "Preferências salvas.")

    def _diagnostic(self):
        data = self.session.text()
        if self.current_report:
            data += "\n\n" + build_diagnostic_report(self.current_report)
        return data

    def on_copy_diagnostic(self):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self._diagnostic())
            self.status_text.set("Logs copiados")
        except tk.TclError:
            self.status_text.set("Use Salvar TXT")

    def on_save_diagnostic(self):
        destination = filedialog.asksaveasfilename(title="Salvar logs", defaultextension=".txt",
                         initialfile="BNO-PC-logs.txt",filetypes=[("Texto", "*.txt")])
        if destination:
            try:
                Path(destination).write_text(self._diagnostic(), encoding="utf-8-sig")
                self.status_text.set("Logs salvos")
            except OSError:
                messagebox.showerror("Diagnóstico", "Escolha outra pasta para gravar o TXT.")

    def _check_event_reminders(self):
        today = date.today()
        if today != self.reminded_date:
            self.reminded_date = today
            self.reminded_events.clear()
        due = events_due(self.events_store.load(), datetime.now())
        pending = []
        for event in due:
            key = f"{event['name']}|{event['time']}|{event.get('note', '')}"
            if key not in self.reminded_events:
                self.reminded_events.add(key)
                pending.append(event)
        if pending:
            message = "\n".join(f"{event['time']} - {event['name']}" for event in pending)
            self.root.after_idle(lambda value=message: messagebox.showinfo("Lembrete de evento", value))
        self.root.after(15000, self._check_event_reminders)

    def close(self):
        if self.visual_busy:
            self.status_text.set("Aguarde a preparação do visual…")
            return
        if self.editing_media:
            self.status_text.set("Aguarde a edição do cache…")
            return
        if self.launching:
            self.status_text.set("Aguardando a abertura do cliente…")
            return
        self.view.set_full(False)
        self.view.stop()
        self._save_settings()
        if self.embedder:
            self.embedder.detach()
        self.root.destroy()


def confirm_terms(root, store):
    settings = store.load()
    if settings["terms_revision"] == "R8.8":
        return True
    text = resource_path("assets/TERMO-DE-USO.txt").read_text(encoding="utf-8")
    if not messagebox.askokcancel("Termo de uso • Better Naruto Online",text,parent=root):
        return False
    settings["terms_revision"] = "R8.8"
    try:
        store.save(settings)
    except OSError:
        messagebox.showwarning("Preferências", "O aviso será exibido novamente na próxima abertura.",parent=root)
    return True


def main():
    if not getattr(sys, "frozen", False) and not all(resource_path("assets/"+f).is_file()
            for f in ("app.ico","TERMO-DE-USO.txt","sprites/eventos.webp")):
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "scripts" / "generate_assets.py")], check=True)
    if not getattr(sys, "frozen", False) and not resource_path("assets/catalog.tsv.gz").is_file():
        subprocess.run([sys.executable, str(resource_path("scripts/build_index.py"))], check=True)
    native_dpi()
    root = tk.Tk()
    root.withdraw()
    if not confirm_terms(root, SettingsStore()):
        root.destroy()
        return
    root.deiconify()
    BetterNarutoLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
