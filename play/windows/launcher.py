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
)
from bno.windows import NativeWindowEmbedder, native_dpi
from bno.presentation import Presentation
from bno.session import Session
from bno import sprite_bank, inventory_view, studio, automatic, cache_maintenance, live_art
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
    "studio": "Visual e música",
    "offline": "Campanha offline",
    "resources": "Recursos",
    "events": "Central BR",
    "installation": "Instalação do jogo",
    "settings": "Configurações",
}
PERSISTENT_PAGES = {"game", "offline"}


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


class BetterNarutoLauncher:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} | Play {__version__} • Automático BR R8.7")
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
        self.inventory = None
        self.visual_studio = None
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
        self.embed_game = tk.BooleanVar(value=self.settings["embed_game"])
        self.embedding = False
        if not self.settings["visual_auto_v1"]:
            self.settings["auto_festival"] = True
            self.settings["visual_auto_v1"] = True
        self.auto_festival = tk.BooleanVar(value=self.settings["auto_festival"])
        self.visual_busy = False
        self.play_after_visual = None
        self.prepared_visual = None
        self.playing_original = False
        self.media_session = None
        self.visual_status = tk.StringVar()
        self.visual_result = tk.StringVar(value=self.settings["visual_last_result"])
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

        direct = "--offline" in sys.argv
        start_page = "offline" if direct else self.settings.get("last_page","dashboard")
        if not direct and (start_page in ("training","offline") or "--online" in sys.argv):
            start_page = "dashboard"
        self.online_pending = start_page in ("offline","training")
        if not self.online_pending:
            self._locate_client()

        self._load_visual_assets()
        self._build_shell()
        self._visual_idle_text()
        self.full_requested = False
        self.hermes_window = None
        self.view = Presentation(self, COLORS, resource_path("assets/video/BnoDisplay.exe"))
        self.view.auto_battle = not direct and "--online" in sys.argv and "--batalha" in sys.argv
        self.view.auto_arena = not direct and "--online" in sys.argv and "--luar" in sys.argv
        if self.view.auto_battle or self.view.auto_arena:
            self.full_requested = True
            self.embed_game.set(True)
        self.offline = None
        self.show_page("studio" if "--visual" in sys.argv else start_page)
        if not self.online_pending:
            self._refresh_install_status()
        if "--online" in sys.argv and not direct:
            self.root.after(250,self.on_play)
        elif not self.online_pending:
            self.root.after(300,self._prepare_closed_cache)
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
            ("studio", "Visual e música", "combo"),
            ("offline", "Campanha solo", "quest"),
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
        self.visual_panel.pack(fill="x",padx=6,pady=(0,5))
        visual_labels = tk.Frame(self.visual_panel,bg=COLORS["panel"])
        visual_labels.pack(side="left",fill="x",expand=True)
        tk.Label(visual_labels,textvariable=self.visual_status,bg=COLORS["panel"],fg=COLORS["cyan"],
                 anchor="w",font=("Segoe UI",10,"bold")).pack(fill="x")
        visual_result_label = tk.Label(visual_labels,textvariable=self.visual_result,bg=COLORS["panel"],fg=COLORS["text"],
                 anchor="w",justify="left",font=("Segoe UI",9),wraplength=710)
        visual_result_label.pack(fill="x")
        visual_labels.bind("<Configure>",lambda event:visual_result_label.configure(wraplength=max(440,event.width-6)))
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
        for frame in self.page_frames.values():
            frame.pack_forget()

    def show_page(self, page: str):
        if self.editing_media:
            self.status_text.set("Aguarde a edição do cache…")
            return
        if page == "training":
            page = "offline"
        if page not in PAGE_TITLES:
            page = "dashboard"
        if page != "game":
            self.view.set_full(False)
        if self.current_page == "offline" and page!="offline":
            if self.offline:
                self.offline.leave()
            self.sidebar.pack(side="left",fill="y",before=self.main)
            self.visual_panel.pack(fill="x",padx=6,pady=(0,5),before=self.content_area)
            self.topbar.pack(fill="x",before=self.visual_panel)
            self.footer.pack(fill="x")
            self.content_area.configure(padx=30,pady=5)
            if self.online_pending:
                self.online_pending = False
                self._locate_client()
                self._refresh_install_status()
                self.root.after(300,self._prepare_closed_cache)
        if page=="offline":
            for panel in (self.sidebar,self.topbar,self.visual_panel,self.footer):
                panel.pack_forget()
            self.content_area.configure(padx=0,pady=0)
        if page=="game" and not self.view.full:
            self._game_layout()
        elif self.current_page=="game" and page not in ("game", "offline"):
            self.topbar.pack(fill="x",before=self.visual_panel)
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
                "studio": self._render_studio,
                "offline": self._render_offline,
                "resources": lambda: inventory_view.render(self, COLORS, resource_path("assets/catalog.tsv.gz")),
                "events": self._render_events,
                "installation": self._render_installation,
                "settings": self._render_settings,
            }[page]
            render()
        self.content = self.page_frames[page]
        self.content.pack(fill="both", expand=True)
        if page=="offline" and self.offline:
            self.offline.enter()

    def _game_layout(self):
        self.topbar.pack_forget()
        self.footer.pack_forget()
        self.visual_panel.pack(fill="x",padx=6,pady=(0,5),before=self.content_area)
        self.content_area.configure(padx=6, pady=6)

    def _compare_actions(self):
        self._open_companion("BNO-Jutsus-0.6.5.html", "Jutsus dos protagonistas")

    def _render_studio(self):
        self.visual_studio = studio.Studio(self,COLORS)

    def _render_dashboard(self):
        from PIL import ImageOps
        actions = tk.Frame(self.content, bg=COLORS["background"])
        actions.pack(side="bottom", fill="x", pady=(16,4))
        self._button(actions, "JOGAR ONLINE   ›", self.on_play, "primary", 18).pack(side="left")
        self._button(actions, "JOGAR SEM MODS", self.on_play_original, "quiet").pack(side="left", padx=(8,0))
        self._button(actions, "FPS E VÍDEO", self.view.settings, "quiet").pack(side="left", padx=9)
        tk.Checkbutton(actions, text="Jogar no launcher", variable=self.embed_game,
            command=self._save_settings, bg=COLORS["background"], fg=COLORS["text"],
            activebackground=COLORS["background"], activeforeground=COLORS["text"],
            selectcolor=COLORS["panel_alt"], bd=0, highlightthickness=0).pack(side="right")
        hero = tk.Canvas(self.content, bg=COLORS["panel"], highlightthickness=0)
        hero.pack(fill="both", expand=True)
        hero.create_image(0,0,image=self.hero_image,anchor="nw",tags="art")
        caption="Festival de Inverno" if self.auto_festival.get() else "Naruto Online"
        hero.create_text(34,44,text="BETTER NARUTO ONLINE     •     BRASIL    /    R8.7",anchor="w",
                         fill=COLORS["gold"],font=("Segoe UI",-13,"bold"))
        hero.create_text(32,91,text=caption,anchor="w",fill="white",font=("Segoe UI",-36,"bold"))
        self._button(hero, "Campanha solo   ›", lambda: self.show_page("offline"), "primary").place(x=34,y=136)
        self._button(hero, "Comparar jutsus", self._compare_actions, "quiet").place(x=212,y=136)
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

    def _render_offline(self):
        import sqlite3
        from bno.training import OfflineGame
        try:
            self.offline = OfflineGame(self, resource_path("assets"))
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
            tk.Label(self.content, text=f"Não foi possível abrir a campanha. {error}",
                     bg=COLORS["background"], fg=COLORS["gold"]).pack(pady=25)
            self._button(self.content,"VOLTAR AO PAINEL",lambda:self.show_page("dashboard")).pack()
            self.offline = None

    def _render_game(self):
        header = tk.Frame(self.content, bg=COLORS["background"])
        self.game_header = header
        header.pack(fill="x", pady=(0, 10))
        self.game_button = self._button(header, "INICIAR JOGO", self.on_play, "primary")
        self.game_button.pack(side="left")
        self._button(header, "SEM MODS", self.on_play_original, "quiet").pack(side="left",padx=(7,0))
        self._button(header, "TELA CHEIA  F11", self.view.toggle, "quiet").pack(side="left", padx=7)
        self._button(header, "FPS E VÍDEO", self.view.settings, "quiet").pack(side="left")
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
        self._stop_media()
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

    def _stop_media(self):
        if self.media_session:
            self.media_session.close()
            self._log(f"Mídias locais atualizadas na sessão • {self.media_session.written}")
            self._log(f"Reaplicações • {self.media_session.replays}    Tentativas com erro • {self.media_session.errors}")
            self.media_session=None

    def _sync_media(self):
        if not self.auto_festival.get() or self.playing_original or not self.game_process_id:
            self._stop_media()
        elif not self.media_session:
            self.media_session=live_art.begin(self.game_path,self.settings.get("cache_path"),studio.asset_root())

    def _watch_game(self):
        if self.media_session:
            if self.media_session.failed:
                self._stop_media()
                self._sync_media()
            self._visual_idle_text()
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
            self.view.set_full(False)
            self.embedder.detach()
            self.game_window_hwnd = None
            self._log("Janela integrada fechada")
            if self.embedding and self.game_launcher.running():
                self.game_embed_attempts = 0
                self.embed_job = self.root.after(300, self._try_embed_game_window)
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
        self.game_status.set("Verificando se o cliente reiniciou…")
        # A self-update can replace the original launcher. Follow only this same installation.
        def check():
            self._background(lambda: find_running_game_process(self.game_path), finish)
        def finish(pid, error):
            if not closing and pid and self.game_launcher.follow(pid):
                self.game_process_id = pid
                self._check_client_version()
                self.game_status.set("Cliente reiniciado.")
                self._log("Novo processo da mesma instalação detectado")
                if self.embedding:
                    self.game_embed_attempts = 0
                    self.embed_job = self.root.after(300, self._try_embed_game_window)
                self.poll_job = self.root.after(1600, self._watch_game)
                return
            self._stop_media()
            self.game_process_id = self.game_window_hwnd = self.last_window = None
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
        self.poll_job = self.root.after(1500, check)

    def _visual_idle_text(self):
        if self.visual_busy:
            return
        if not self.auto_festival.get():
            state = "Tema visual automático desligado"
        elif self.media_session and self.media_session.failed:
            state = "Falha na sincronização local · nova conferência ao fechar"
        elif self.media_session:
            state = f"Sincronização local · {self.media_session.written} arquivos atualizados · {self.media_session.replays} reaplicações rápidas"
            if self.media_session.errors:
                state += " · houve pendências, nova conferência ao fechar"
        elif self.game_process_id:
            state = ("Jogo aberto sem mods" if self.playing_original else
                     "Jogo aberto · novos recursos serão preparados ao fechar")
        else:
            state = "Tema visual automático ativo"
        self.visual_status.set(state)

    def _visual_auto_changed(self):
        self._save_settings()
        self._sync_media()
        self._visual_idle_text()
        if self.auto_festival.get():
            self._prepare_closed_cache()

    def _visual_start(self):
        self.visual_busy = True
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
        self.visual_result.set("Último preparo · "+message)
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
                                   "Remover os blocos de cache do Naruto Online? "
                                   "O jogo vai baixar os recursos novamente. Seus logins, configurações e artes são preservados.",
                                   parent=self.root):
            return
        path = self.install_path.get().strip()
        self.editing_media = True
        self.prepared_visual = None
        self._visual_start()(0,0,"Limpando o cache do jogo")

        def finished(message,error):
            self.editing_media = False
            self._visual_finish(message if not error else "Falha na limpeza · "+automatic.cache_error(error))
            if self.current_page=="studio" and self.visual_studio:
                self.visual_studio.refresh()

        self._background(lambda:cache_maintenance.clear(path),finished)

    def _prepare_closed_cache(self,path=None):
        path = path or self.install_path.get().strip()
        if (not path or self.current_page=="offline" or not self.auto_festival.get() or
                self.game_process_id or self.launching or self.visual_busy or self.editing_media):
            return
        preferred = self.settings.get("cache_path")
        progress = self._visual_start()

        def prepare():
            result = automatic.prepare(path,studio.asset_root(),preferred,progress,strict=True)
            stamp = automatic.cache_stamp(path,preferred)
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
            elif self.current_page=="studio" and self.visual_studio:
                self.visual_studio.refresh()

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

    def _render_settings(self):
        card = self._card(self.content, 22, 20)
        card.pack(fill="x", pady=(0, 14))
        tk.Label(card, text="Preferencias do launcher", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(card, text="As preferencias ficam no perfil local do Windows. Nenhuma senha ou sessao do jogo e salva pelo Better Naruto Online.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=870, justify="left").pack(anchor="w", pady=(6, 15))
        tk.Checkbutton(card, text="Preparar o tema visual automaticamente", variable=self.auto_festival,
                       command=self._visual_auto_changed, bg=COLORS["panel"], fg=COLORS["text"],
                       selectcolor=COLORS["panel_alt"], activebackground=COLORS["panel"],
                       activeforeground=COLORS["text"], font=("Segoe UI",10)).pack(anchor="w")
        tk.Label(card, text="Para voltar ao original, use Visual e música → Restaurar tudo.",
                 bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI",9)).pack(anchor="w",pady=(2,11))
        tk.Label(card, text="Pasta do jogo", bg=COLORS["panel"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        row = tk.Frame(card, bg=COLORS["panel"])
        row.pack(fill="x", pady=(7, 0))
        tk.Entry(row, textvariable=self.install_path, bg=COLORS["panel_alt"], fg=COLORS["text"], insertbackground=COLORS["text"], relief="flat").pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 9))
        self._button(row, "PROCURAR", self.on_browse, "quiet").pack(side="left")
        actions = tk.Frame(card, bg=COLORS["panel"])
        actions.pack(anchor="w", pady=(13, 0))
        self._button(actions, "SALVAR PREFERÊNCIAS", self.on_save_settings, "primary").pack(side="left")
        self._button(actions, "VÍDEO E TELA CHEIA", self.view.settings, "quiet").pack(side="left", padx=8)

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
            self.status_text.set("Offline disponível")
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
        last_result = self.settings["visual_last_result"].removeprefix("Último preparo · ")
        self.prepared_visual = None
        preferred = self.settings.get("cache_path")

        def start():
            if not reopen:
                if find_running_game_process(path):
                    raise automatic.PreparationBlocked("Feche o cliente aberto antes de mudar o modo visual")
                if original:
                    report.append(automatic.restore_for_play(path,studio.asset_root(),preferred,progress))
                else:
                    stamp = automatic.cache_stamp(path,preferred) if prepared_visual else None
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
            self._sync_media()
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
        if self.offline:
            self.offline.leave()
        self._save_settings()
        if self.embedder:
            self.embedder.detach()
        self._stop_media()
        self.root.destroy()


def confirm_terms(root, store):
    settings = store.load()
    if settings["terms_revision"] == "R8.7":
        return True
    text = resource_path("assets/TERMO-DE-USO.txt").read_text(encoding="utf-8")
    if not messagebox.askokcancel("Termo de uso • Better Naruto Online",text,parent=root):
        return False
    settings["terms_revision"] = "R8.7"
    try:
        store.save(settings)
    except OSError:
        messagebox.showwarning("Preferências", "O aviso será exibido novamente na próxima abertura.",parent=root)
    return True


def main():
    if not getattr(sys, "frozen", False) and not all(resource_path("assets/"+f).is_file()
            for f in ("actors.webp","TERMO-DE-USO.txt","sprites/eventos.webp")):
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
