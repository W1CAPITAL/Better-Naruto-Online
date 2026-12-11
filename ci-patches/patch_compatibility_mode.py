from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(relative, old, new, label):
    target = root / relative
    source = target.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor in {relative}, found {count}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

replace_once("launcher.py",
"        self.debug_port: int | None = None\n        self.game_process_id: int | None = None\n",
"        self.debug_port: int | None = None\n        self.scraper_mode = tk.BooleanVar(value=False)\n        self.game_process_id: int | None = None\n",
"scraper mode state")

replace_once("launcher.py",
'''        hero.create_text(46, 211, text="Inicie o cliente original com o Inspector pronto para capturar\\nAPIs, recursos e comunicacoes observaveis no Windows.", anchor="w", fill="#C2D0DD", font=("Segoe UI", 10))
        play = self._button(hero, "INICIAR JOGO + SCRAPER  ›", self.on_play, "primary")
        hero.create_window(125, 286, window=play, width=180, height=42)
''',
'''        hero.create_text(46, 211, text="Inicie o cliente oficial. A captura de rede e opcional.", anchor="w", fill="#C2D0DD", font=("Segoe UI", 10))
        scraper_toggle = tk.Checkbutton(
            hero,
            text="Ativar Scraper experimental (pode afetar a estabilidade)",
            variable=self.scraper_mode,
            bg=COLORS["panel"], fg="#C2D0DD",
            activebackground=COLORS["panel"], activeforeground=COLORS["text"],
            selectcolor=COLORS["panel_alt"], bd=0, highlightthickness=0,
        )
        hero.create_window(44, 253, window=scraper_toggle, anchor="w")
        play = self._button(hero, "INICIAR JOGO  ›", self.on_play, "primary")
        hero.create_window(125, 294, window=play, width=180, height=42)
''',
"dashboard compatibility toggle")

replace_once("launcher.py",
'''        self._button(header, "INICIAR CLIENTE + SCRAPER", self.on_play, "primary").pack(side="right")
''',
'''        scraper_toggle = tk.Checkbutton(
            header,
            text="Scraper experimental (proximo inicio)",
            variable=self.scraper_mode,
            bg=COLORS["background"], fg=COLORS["muted"],
            activebackground=COLORS["background"], activeforeground=COLORS["text"],
            selectcolor=COLORS["panel"], bd=0, highlightthickness=0,
            state="disabled" if self.game_process_id else "normal",
        )
        scraper_toggle.pack(side="right", padx=(8, 12))
        self._button(header, "INICIAR CLIENTE", self.on_play, "primary").pack(side="right")
''',
"game page compatibility toggle")

replace_once("launcher.py",
'''        try:
            debug_port = find_available_debug_port()
        except OSError as exc:
            messagebox.showerror("Porta de captura", str(exc), parent=self.root)
            return
        self._ensure_inspector_page()
        result = self.game_launcher.launch(path, debug_port=debug_port)
''',
'''        scraper_enabled = bool(self.scraper_mode.get())
        debug_port = None
        if scraper_enabled:
            try:
                debug_port = find_available_debug_port()
            except OSError as exc:
                messagebox.showerror("Porta de captura", str(exc), parent=self.root)
                return
            self._ensure_inspector_page()
        result = self.game_launcher.launch(path, debug_port=debug_port)
''',
"conditional debug launch")

replace_once("launcher.py",
'''        self.game_status.set(f"Cliente PID {result.process_id}; Scraper procurando a porta {debug_port}. Aguarde a captura conectar antes de selecionar o servidor.")
        if self.inspector_app:
            self.inspector_app.start_auto_connect(debug_port)
''',
'''        if debug_port is not None:
            self.game_status.set(f"Cliente PID {result.process_id}; Scraper experimental procurando a porta {debug_port}.")
            if self.inspector_app:
                self.inspector_app.start_auto_connect(debug_port)
        else:
            self.game_status.set("Modo compatibilidade: cliente original iniciado sem DevTools ou captura de rede.")
''',
"conditional auto connect")

replace_once("inspector/inspector.py",
"        self.monitor_sockets = tk.BooleanVar(value=True)\n",
"        self.monitor_sockets = tk.BooleanVar(value=False)\n",
"socket monitoring opt in")

replace_once("inspector/inspector_core.py",
"    def __init__(self, on_connections: Callable[[list[dict[str, Any]]], None], interval: float = 1.5):\n",
"    def __init__(self, on_connections: Callable[[list[dict[str, Any]]], None], interval: float = 5.0):\n",
"socket monitor interval")
replace_once("inspector/inspector_core.py",
"        monitor_sockets: bool = True,\n",
"        monitor_sockets: bool = False,\n",
"socket monitor default")
replace_once("inspector/inspector_core.py",
'''            {"maxTotalBufferSize": 134217728, "maxResourceBufferSize": 67108864, "maxPostDataSize": 1048576},
''',
'''            {"maxTotalBufferSize": 67108864, "maxResourceBufferSize": 16777216, "maxPostDataSize": 262144},
''',
"CDP buffer limits")

replace_once("inspector/flash_cache.py",
"MAX_CACHE_FILE_BYTES = 128 * 1024 * 1024\nMAX_CACHE_FILES_PER_SCAN = 20000\nMAX_CACHE_SCAN_BYTES = 512 * 1024 * 1024\nMAX_CACHE_SWF_TOTAL = 512 * 1024 * 1024\n",
"MAX_CACHE_FILE_BYTES = 64 * 1024 * 1024\nMAX_CACHE_FILES_PER_SCAN = 5000\nMAX_CACHE_SCAN_BYTES = 128 * 1024 * 1024\nMAX_CACHE_SWF_TOTAL = 256 * 1024 * 1024\n",
"cache scan limits")
replace_once("inspector/flash_cache.py",
"        self.interval = max(1.0, float(interval))\n",
"        self.interval = max(5.0, float(interval))\n",
"cache scan interval")
replace_once("inspector/flash_cache.py",
"        self.runtime = inspect_runtime()\n",
"        self.runtime: list[dict[str, object]] = []\n        self._runtime_scanned = False\n",
"defer runtime scan")
replace_once("inspector/flash_cache.py",
'''        self._stop.clear()
        self.scan_once()
        self._thread = threading.Thread(target=self._run, name="FlashCacheCollector", daemon=True)
        self._thread.start()
''',
'''        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="FlashCacheCollector", daemon=True)
        self._thread.start()
''',
"async cache collector start")
replace_once("inspector/flash_cache.py",
'''    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self.scan_once()
            except Exception:
                self.errors += 1
''',
'''    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                if not self._runtime_scanned:
                    self.runtime = inspect_runtime()
                    self._runtime_scanned = True
                self.scan_once()
            except Exception:
                self.errors += 1
            if self._stop.wait(self.interval):
                break
''',
"background cache scan")

replace_once("bno/__init__.py", '__version__ = "0.3.4"', '__version__ = "0.3.5"', "package version")
replace_once("installer/BetterNarutoOnline.iss", '#define AppVersion "0.3.4"', '#define AppVersion "0.3.5"', "installer version")

print("Compatibility mode 0.3.5 patch applied.")
