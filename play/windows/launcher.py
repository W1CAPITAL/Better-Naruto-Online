from __future__ import annotations

import os
import threading
import queue
import subprocess
from datetime import date, datetime
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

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
    discover_installation,
    events_due,
    open_official_server_list,
    open_path,
)
from bno.windows import NativeWindowEmbedder
COLORS = {
    "background": "#091321",
    "sidebar": "#0D1A2B",
    "panel": "#13243A",
    "panel_alt": "#172B43",
    "panel_soft": "#1B334D",
    "border": "#263E57",
    "text": "#F0F4F8",
    "muted": "#9AAEC1",
    "muted_2": "#70879E",
    "gold": "#F2AE53",
    "gold_hover": "#FFC16E",
    "cyan": "#70CFDA",
    "green": "#77D6A0",
    "red": "#F28A84",
}

PAGE_TITLES = {
    "dashboard": "Painel principal",
    "game": "Naruto Online",
    "events": "Agenda de eventos",
    "installation": "Instalação do jogo",
    "settings": "Configurações",
}
PERSISTENT_PAGES = {"game"}


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


class BetterNarutoLauncher:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} | Play {__version__}")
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
        self.install_path = tk.StringVar(value=self.settings.get("install_path", ""))
        self.status_text = tk.StringVar(value="Procurando instalacao do jogo...")
        self.status_color = tk.StringVar(value=COLORS["muted"])
        self.current_page = "dashboard"
        self.current_report = None
        self.page_frames: dict[str, tk.Frame] = {}
        self.game_process_id: int | None = None
        self.game_window_hwnd: int | None = None
        self.game_embed_attempts = 0
        self.embedder = None
        self.embed_game = tk.BooleanVar(value=self.settings["embed_game"])
        self.embedding = False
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

        if not self.install_path.get().strip():
            found = discover_installation()
            if found:
                self.install_path.set(str(found))
                self._save_settings()

        self._load_visual_assets()
        self._build_shell()
        self.show_page(self.settings.get("last_page", "dashboard"))
        self._refresh_install_status()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(15000, self._check_event_reminders)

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
        hero = Image.open(resource_path("assets/hero_background.png")).convert("RGB")
        self.hero_image = ImageTk.PhotoImage(hero.resize((980, 335), Image.Resampling.LANCZOS))

    def _build_shell(self):
        self.shell = tk.Frame(self.root, bg=COLORS["background"])
        self.shell.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.shell, bg=COLORS["sidebar"], width=236)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"], padx=20, pady=22)
        brand_row.pack(fill="x")
        tk.Label(brand_row, image=self.brand_image, bg=COLORS["sidebar"]).pack(side="left")
        brand_text = tk.Frame(brand_row, bg=COLORS["sidebar"])
        brand_text.pack(side="left", padx=(10, 0))
        tk.Label(brand_text, text="BETTER", bg=COLORS["sidebar"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(brand_text, text="NARUTO ONLINE", bg=COLORS["sidebar"], fg=COLORS["gold"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(1, 0))

        tk.Frame(self.sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=18, pady=(4, 16))
        tk.Label(self.sidebar, text="CENTRAL DE COMANDO", bg=COLORS["sidebar"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 9))

        self.nav_buttons: dict[str, tk.Button] = {}
        nav_items = [
            ("dashboard", "Painel", "dashboard"),
            ("game", "Jogo", "play"),
            ("events", "Eventos", "calendar"),
            ("installation", "Instalação", "folder"),
            ("settings", "Configurações", "settings"),
        ]
        for page, label, icon in nav_items:
            button = self._nav_button(self.sidebar, page, label, icon)
            button.pack(fill="x", padx=13, pady=3)
            self.nav_buttons[page] = button

        spacer = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        spacer.pack(fill="both", expand=True)
        tk.Frame(self.sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=18, pady=(0, 14))
        tk.Label(self.sidebar, text="BRASIL  /  PORTAL OFICIAL", bg=COLORS["sidebar"], fg=COLORS["cyan"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20)
        tk.Label(self.sidebar, text="Faça login e escolha o servidor na janela do jogo.", bg=COLORS["sidebar"], fg=COLORS["muted_2"], font=("Segoe UI", 8), wraplength=190, justify="left").pack(anchor="w", padx=20, pady=(5, 12))
        tk.Label(self.sidebar, text=f"BUILD {__version__}", bg=COLORS["sidebar"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(0, 20))

        self.main = tk.Frame(self.shell, bg=COLORS["background"])
        self.main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=19)
        self.topbar.pack(fill="x")
        self.page_title = tk.Label(self.topbar, text="Painel principal", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 19, "bold"))
        self.page_title.pack(side="left")
        status = tk.Frame(self.topbar, bg=COLORS["panel"], padx=12, pady=8)
        status.pack(side="right")
        self.status_dot = tk.Label(status, text="●", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 10))
        self.status_dot.pack(side="left")
        self.status_label = tk.Label(status, textvariable=self.status_text, bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        self.status_label.pack(side="left", padx=(7, 0))

        self.content_area = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=5)
        self.content_area.pack(fill="both", expand=True)
        self.content = self.content_area
        self.footer = tk.Frame(self.main, bg=COLORS["background"], padx=30, pady=13)
        self.footer.pack(fill="x")
        tk.Label(self.footer, text="W1 CAPITAL  /  BETTER NARUTO ONLINE", bg=COLORS["background"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Label(self.footer, text="Nao armazena login, senha ou dados de conta", bg=COLORS["background"], fg=COLORS["muted_2"], font=("Segoe UI", 8)).pack(side="right")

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
            pady=12,
            cursor="hand2",
            font=("Segoe UI", 10, "bold"),
            highlightthickness=0,
        )

    def _button(self, parent, text: str, command, kind: str = "secondary", width: int | None = None) -> tk.Button:
        if kind == "primary":
            bg, fg, active = COLORS["gold"], COLORS["background"], COLORS["gold_hover"]
        elif kind == "quiet":
            bg, fg, active = COLORS["panel_alt"], COLORS["text"], COLORS["panel_soft"]
        else:
            bg, fg, active = COLORS["panel_soft"], COLORS["text"], COLORS["border"]
        return tk.Button(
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
            highlightthickness=0,
        )

    def _card(self, parent, padx: int = 18, pady: int = 17) -> tk.Frame:
        return tk.Frame(parent, bg=COLORS["panel"], highlightbackground=COLORS["border"], highlightthickness=1, padx=padx, pady=pady)

    def _clear_content(self):
        for frame in self.page_frames.values():
            frame.pack_forget()

    def show_page(self, page: str):
        if page not in PAGE_TITLES:
            page = "dashboard"
        self.current_page = page
        self.settings["last_page"] = "dashboard" if page == "game" else page
        self._save_settings()
        self.page_title.configure(text=PAGE_TITLES[page])
        for key, button in self.nav_buttons.items():
            selected = key == page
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
                "events": self._render_events,
                "installation": self._render_installation,
                "settings": self._render_settings,
            }[page]
            render()
        self.content = self.page_frames[page]
        self.content.pack(fill="both", expand=True)

    def _render_dashboard(self):
        hero = tk.Canvas(self.content, width=980, height=335, bg=COLORS["panel"], highlightthickness=0)
        hero.pack(fill="x", pady=(0, 19))
        hero.create_image(0, 0, image=self.hero_image, anchor="nw")
        hero.create_text(44, 66, text="BETTER NARUTO ONLINE", anchor="w", fill=COLORS["gold"], font=("Segoe UI", 10, "bold"))
        hero.create_text(44, 112, text="Naruto Online\nServidor brasileiro", anchor="w", fill=COLORS["text"], font=("Segoe UI", 25, "bold"))
        hero.create_text(46, 211, text="Use a instalação original do jogo para entrar na sua conta.", anchor="w", fill="#C2D0DD", font=("Segoe UI", 10))
        toggle = tk.Checkbutton(hero, text="Jogar dentro do launcher", variable=self.embed_game,
            command=self._save_settings, bg=COLORS["panel"], fg=COLORS["text"],
            activebackground=COLORS["panel"], activeforeground=COLORS["text"],
            selectcolor=COLORS["panel_alt"], bd=0, highlightthickness=0)
        hero.create_window(44, 248, window=toggle, anchor="w")
        play = self._button(hero, "INICIAR JOGO  ›", self.on_play, "primary")
        hero.create_window(125, 294, window=play, width=180, height=42)
        locate = self._button(hero, "LOCALIZAR INSTALAÇÃO", self.on_browse, "quiet")
        hero.create_window(347, 294, window=locate, width=230, height=42)

        section = tk.Frame(self.content, bg=COLORS["background"])
        section.pack(fill="x")
        cards = [
            ("server", "Servidores BR", "Consulte a lista oficial de servidores no navegador.", self.on_open_server_list, "VER SERVIDORES"),
            ("calendar", "Agenda de eventos", "Crie seus proprios lembretes de horarios.", lambda: self.show_page("events"), "ABRIR AGENDA"),
            ("search", "Diagnostico", "Verifique arquivos, CEF e configuracao do launcher.", self.on_scan, "VERIFICAR JOGO"),
        ]
        for index, (icon, title, description, action, action_label) in enumerate(cards):
            card = self._card(section, 17, 16)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 9, 0 if index == 2 else 9))
            section.grid_columnconfigure(index, weight=1)
            icon_label = tk.Label(card, image=self.icon_images.get(icon), bg=COLORS["panel"])
            icon_label.pack(anchor="w")
            tk.Label(card, text=title, bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(11, 5))
            tk.Label(card, text=description, bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=250, justify="left", height=2).pack(anchor="w")
            self._button(card, action_label, action, "quiet").pack(anchor="w", pady=(14, 0))

        info = tk.Frame(self.content, bg=COLORS["background"])
        info.pack(fill="x", pady=(17, 0))
        tk.Label(info, text="JANELA DO JOGO", bg=COLORS["background"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(info, text="A janela separada é o modo padrão. Se precisar localizar o jogo, selecione a pasta que contém Naruto Online.exe.", bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=930, justify="left").pack(anchor="w", pady=(5, 0))

    def _render_game(self):
        header = tk.Frame(self.content, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 10))
        tk.Label(header, text="CLIENTE OFICIAL", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 14, "bold")).pack(side="left")
        tk.Label(header, textvariable=self.game_status, bg=COLORS["background"], fg=COLORS["muted"],
                 font=("Segoe UI", 9), wraplength=395, justify="left").pack(side="left", padx=16)
        self._button(header, "INICIAR CLIENTE", self.on_play, "primary").pack(side="right")
        self.game_host = tk.Frame(self.content, bg="#050A11", highlightbackground=COLORS["border"], highlightthickness=1)
        self.game_host.pack(fill="both", expand=True)
        self.game_host.bind("<Configure>", self._resize_embedded_game)
        self.game_placeholder = tk.Label(self.game_host, text="O cliente abre em uma janela separada por padrão.\nVocê pode escolher o modo integrado no painel.",
            bg="#050A11", fg=COLORS["muted"], font=("Segoe UI", 12), justify="center")
        self.game_placeholder.place(relx=0.5, rely=0.5, anchor="center")

    def _watch_game(self):
        self.poll_job = None
        # A separate process can take over after a launcher update.
        attached = self.game_window_hwnd and self.embedder and self.embedder.is_attached()
        if self.game_launcher.running() or attached:
            self.poll_job = self.root.after(1600, self._watch_game)
            return
        if self.embed_job is not None:
            self.root.after_cancel(self.embed_job)
            self.embed_job = None
        if self.embedder:
            self.embedder.detach()
        self.game_process_id = self.game_window_hwnd = None
        self.embedding = False
        self.game_status.set("Cliente encerrado. Você pode iniciar outra sessão.")
        self.game_placeholder.configure(text="Clique em INICIAR CLIENTE para voltar ao jogo.")
        self.game_placeholder.place(relx=0.5, rely=0.5, anchor="center")
        self.status_text.set("Pronto para iniciar")

    def _try_embed_game_window(self):
        self.embed_job = None
        if not self.embedding or self.game_window_hwnd or not self.game_process_id or not self.embedder or not hasattr(self, "game_host") or not self.game_host.winfo_exists():
            return
        try:
            hwnd = self.embedder.find_window(self.game_process_id)
            if hwnd:
                self.game_host.update_idletasks()
                self.embedder.attach(hwnd, self.game_host.winfo_id(), self.game_host.winfo_width(), self.game_host.winfo_height())
                self.game_window_hwnd = hwnd
                if hasattr(self, "game_placeholder") and self.game_placeholder.winfo_exists():
                    self.game_placeholder.place_forget()
                self.game_status.set("Cliente oficial incorporado nesta janela.")
                return
        except Exception as exc:
            self.game_status.set("Não foi possível incorporar. Use a janela do cliente.")
            return
        self.game_embed_attempts += 1
        if self.game_embed_attempts < 60:
            self.game_status.set(f"Aguardando a janela oficial ({self.game_embed_attempts}/60)...")
            self.embed_job = self.root.after(500, self._try_embed_game_window)
        else:
            self.game_status.set("A janela do cliente nao foi localizada neste processo. Verifique se o launcher oficial abriu uma janela filha.")

    def _resize_embedded_game(self, _event=None):
        if self.embedder and self.game_window_hwnd and hasattr(self, "game_host") and self.game_host.winfo_exists():
            try:
                self.embedder.resize(self.game_host.winfo_width(), self.game_host.winfo_height())
            except Exception:
                pass

    def _render_events(self):
        header = tk.Frame(self.content, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 13))
        left = tk.Frame(header, bg=COLORS["background"])
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Lembretes configurados por voce", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(left, text="Os horarios nao sao obtidos do servidor. Cadastre os horarios que os administradores confirmarem.", bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
        self._button(header, "+ ADICIONAR LEMBRETE", self.on_add_event, "primary").pack(side="right")

        events = self.events_store.load()
        if not events:
            empty = self._card(self.content, 24, 26)
            empty.pack(fill="x", pady=(6, 0))
            tk.Label(empty, text="Sua agenda esta vazia", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
            tk.Label(empty, text="Adicione Raposa, eventos semanais ou qualquer atividade com o horario que voce deseja acompanhar.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 14))
            self._button(empty, "CRIAR PRIMEIRO LEMBRETE", self.on_add_event, "quiet").pack(anchor="w")
            return

        for index, event in enumerate(events):
            card = self._card(self.content, 17, 13)
            card.pack(fill="x", pady=(0, 9))
            tk.Label(card, text=event["time"], bg=COLORS["panel"], fg=COLORS["gold"], font=("Segoe UI", 17, "bold"), width=8, anchor="w").pack(side="left")
            details = tk.Frame(card, bg=COLORS["panel"])
            details.pack(side="left", fill="x", expand=True)
            tk.Label(details, text=event["name"], bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 10, "bold")).pack(anchor="w")
            if event.get("note"):
                tk.Label(details, text=event["note"], bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 8)).pack(anchor="w", pady=(3, 0))
            self._button(card, "REMOVER", lambda i=index: self.on_remove_event(i), "quiet").pack(side="right")

    def _render_installation(self):
        tk.Label(self.content, text="Localize a pasta original do Naruto Online", bg=COLORS["background"], fg=COLORS["text"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(self.content, text="O Better Naruto Online nao substitui nem modifica os arquivos do cliente. Ele usa a instalacao existente.", bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        path_card = self._card(self.content, 18, 18)
        path_card.pack(fill="x")
        tk.Label(path_card, text="CAMINHO DA INSTALACAO", bg=COLORS["panel"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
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
            tk.Label(card, text="Aguardando verificacao", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(card, text="Clique em VERIFICAR para conferir o executavel, os componentes CEF e o plugin Flash instalado.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
            return
        card = self._card(self.scan_result, 20, 18)
        card.pack(fill="x")
        status = "INSTALACAO COMPLETA" if report.valid else "ARQUIVOS OBRIGATORIOS AUSENTES"
        color = COLORS["green"] if report.valid else COLORS["red"]
        tk.Label(card, text=status, bg=COLORS["panel"], fg=color, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(card, text=f"CEF {report.cef_version}   |   {report.dotnet_target}   |   {report.file_count} arquivos essenciais encontrados", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 8))
        if report.missing_required:
            tk.Label(card, text="Ausentes: " + ", ".join(report.missing_required), bg=COLORS["panel"], fg=COLORS["red"], font=("Segoe UI", 8), wraplength=900, justify="left").pack(anchor="w")
        else:
            tk.Label(card, text="Todos os arquivos essenciais foram encontrados.", bg=COLORS["panel"], fg=COLORS["green"], font=("Segoe UI", 9)).pack(anchor="w")
        actions = tk.Frame(card, bg=COLORS["panel"])
        actions.pack(anchor="w", pady=(14, 0))
        self._button(actions, "INICIAR JOGO", self.on_play, "primary").pack(side="left", padx=(0, 8))
        self._button(actions, "COPIAR DIAGNOSTICO", self.on_copy_diagnostic, "quiet").pack(side="left", padx=(0, 8))
        self._button(actions, "SALVAR TXT", self.on_save_diagnostic, "quiet").pack(side="left", padx=(0, 8))
        self._button(actions, "ABRIR PASTA", self.on_open_game_folder, "quiet").pack(side="left")

    def _render_settings(self):
        card = self._card(self.content, 22, 20)
        card.pack(fill="x", pady=(0, 14))
        tk.Label(card, text="Preferencias do launcher", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(card, text="As preferencias ficam no perfil local do Windows. Nenhuma senha ou sessao do jogo e salva pelo Better Naruto Online.", bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=870, justify="left").pack(anchor="w", pady=(6, 15))
        tk.Label(card, text="Pasta do jogo", bg=COLORS["panel"], fg=COLORS["muted_2"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        row = tk.Frame(card, bg=COLORS["panel"])
        row.pack(fill="x", pady=(7, 0))
        tk.Entry(row, textvariable=self.install_path, bg=COLORS["panel_alt"], fg=COLORS["text"], insertbackground=COLORS["text"], relief="flat").pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 9))
        self._button(row, "PROCURAR", self.on_browse, "quiet").pack(side="left")
        self._button(card, "SALVAR PREFERENCIAS", self.on_save_settings, "primary").pack(anchor="w", pady=(13, 0))

        links = self._card(self.content, 22, 18)
        links.pack(fill="x")
        tk.Label(links, text="Links e suporte", bg=COLORS["panel"], fg=COLORS["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self._button(links, "REPOSITORIO NO GITHUB", self.on_open_repository, "quiet").pack(anchor="w", pady=(12, 7))
        self._button(links, "LISTA OFICIAL DE SERVIDORES", self.on_open_server_list, "quiet").pack(anchor="w")

    def _save_settings(self):
        self.settings["install_path"] = self.install_path.get().strip()
        self.settings["embed_game"] = bool(self.embed_game.get())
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
            self.status_text.set("Localize a instalação")
            return
        self.status_text.set("Verificando instalação…")
        def finished(report, error):
            if generation != self.scan_generation:
                return
            self.current_report = report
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

    def on_play(self):
        if self.launching:
            return
        if self.game_process_id:
            self.show_page("game")
            return
        path = self.install_path.get().strip()
        if not path:
            self.show_page("installation")
            self.on_browse()
            path = self.install_path.get().strip()
            if not path:
                return
        self.launching = True
        self.embedding = bool(self.embed_game.get()) and os.name == "nt"
        self.status_text.set("Iniciando o cliente…")
        self._save_settings()

        def launched(result, error):
            self.launching = False
            if error or not result.started:
                self.status_text.set("Confira o cliente")
                messagebox.showinfo("Cliente oficial", "Confira a pasta do jogo." if error else result.message, parent=self.root)
                if error or not result.process_id:
                    self.show_page("installation")
                return
            self.game_process_id = result.process_id
            self.show_page("game")
            self.status_text.set("Cliente iniciado")
            self.status_label.configure(fg=COLORS["green"])
            self.status_dot.configure(fg=COLORS["green"])
            self.game_status.set("Faça login e escolha o servidor no cliente.")
            self.game_placeholder.configure(text="O cliente está em uma janela separada.\nUse Alt+Tab para voltar ao jogo.")
            if self.embedding:
                try:
                    self.embedder = NativeWindowEmbedder()
                    self.game_embed_attempts = 0
                    self.embed_job = self.root.after(500, self._try_embed_game_window)
                except OSError:
                    self.embedding = False
            self.poll_job = self.root.after(1600, self._watch_game)

        self._background(lambda: self.game_launcher.launch(path), launched)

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

    def on_copy_diagnostic(self):
        report = self.current_report
        if report is None:
            messagebox.showinfo("Diagnostico", "Localize a instalacao e execute a verificacao primeiro.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(build_diagnostic_report(report))
        self.status_text.set("Diagnostico copiado")

    def on_save_diagnostic(self):
        report = self.current_report
        if report is None:
            messagebox.showinfo("Diagnostico", "Localize a instalacao e execute a verificacao primeiro.")
            return
        destination = filedialog.asksaveasfilename(title="Salvar diagnostico", defaultextension=".txt", filetypes=[("Texto", "*.txt")])
        if destination:
            try:
                Path(destination).write_text(build_diagnostic_report(report), encoding="utf-8-sig")
            except OSError:
                messagebox.showerror("Diagnóstico", "Não foi possível gravar o TXT. Escolha outra pasta.")
                return
            messagebox.showinfo("Diagnostico", "Relatorio salvo.")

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
        if self.launching:
            self.status_text.set("Aguardando a abertura do cliente…")
            return
        self._save_settings()
        if self.embedder:
            self.embedder.detach()
        self.root.destroy()


def main():
    if not getattr(sys, "frozen", False) and not (Path(__file__).resolve().parent / "assets" / "hero_background.png").is_file():
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "scripts" / "generate_assets.py")], check=True)
    root = tk.Tk()
    BetterNarutoLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
