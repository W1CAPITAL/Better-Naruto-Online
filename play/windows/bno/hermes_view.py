"""Central BR tools on the launcher's existing worker."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic
import tkinter as tk
from tkinter import filedialog
import webbrowser
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import hermes, hermes_events, hermes_perf, hermes_planner, studio
from .core import user_data_dir


class HermesWindow:
    def __init__(self, app, colors, resource_path):
        self.app = app
        self.latest = None
        self.active = False
        self.path = studio.asset_root().parent / "Central-BR.html"
        if not self.path.is_file():
            self.path = resource_path("assets/central-br.html")
        self.fallback = resource_path("central_br/br.json")
        self.db = user_data_dir() / "hermes.sqlite3"
        self.window = tk.Toplevel(app.root)
        self.window.title("Hermes Ninja • Central BR")
        self.window.geometry("790x575")
        self.window.minsize(580, 400)
        self.window.configure(bg=colors["background"])
        row = tk.Frame(self.window, bg=colors["background"])
        row.pack(fill="x", padx=12, pady=(12,0))
        self.controls = []
        for text, action in (("Diagnóstico", self.diagnose), ("Buscar eventos BR", self.events),
                             ("Analisar farm e equipe", self.planner), ("Medir desempenho", self.performance)):
            button = app._button(row, text, action, "secondary")
            button.pack(side="left", padx=(0,5))
            self.controls.append(button)
        body = tk.Frame(self.window, bg=colors["panel"])
        body.pack(fill="both", expand=True, padx=12, pady=12)
        self.box = tk.Text(body, wrap="word", bg=colors["panel"], fg=colors["text"],
                           padx=15, pady=15, relief="flat", font=("Segoe UI", 11))
        scroll = tk.Scrollbar(body, command=self.box.yview)
        self.box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.box.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(self.window, bg=colors["background"])
        bottom.pack(fill="x", padx=12, pady=(0,12))
        app._button(bottom, "Fechar", self.window.destroy, "quiet").pack(side="right")
        self.source = app._button(bottom, "Abrir anúncio mais recente", self.open_latest, "quiet")
        self.source.pack(side="left")
        self.source.configure(state="disabled")
        self.diagnose()

    def dates(self):
        now = datetime.now(timezone.utc)
        try:
            today = now.astimezone(ZoneInfo("America/Sao_Paulo")).date()
        except ZoneInfoNotFoundError:
            today = now.astimezone(timezone(-timedelta(hours=3))).date()
        return now, today

    def show(self, text):
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("1.0", text)
        self.box.configure(state="disabled")

    def run(self, pending, operation, complete=None):
        if self.active:
            return
        self.active = True
        self.show(pending)
        for button in self.controls:
            button.configure(state="disabled")

        def finished(value, error):
            if not self.window.winfo_exists():
                return
            self.active = False
            for button in self.controls:
                button.configure(state="normal")
            if error:
                self.show(str(error) if isinstance(error, ValueError)
                          else "Consulta indisponível. Confira os arquivos locais e tente novamente.")
            elif complete:
                complete(value)
            else:
                self.show(value)
        self.app._background(operation, finished)

    def announcement(self):
        found = hermes.read_announcement(self.path)
        if found:
            return found
        try:
            import json
            return json.loads(self.fallback.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def diagnose(self):
        installation = self.app.current_report
        snapshot = None if installation is None else {
            "valid": installation.valid, "missing_required": len(installation.missing_required)}
        inventory = self.app.inventory
        reminders = self.app.events_store.load()
        def operation():
            now, today = self.dates()
            report = hermes.analyze(snapshot, hermes.summarize_inventory(inventory),
                                    reminders, self.announcement(), today)
            output = hermes.format_report(report)
            try:
                history = hermes.remember(self.db, report, now)
                return output + f"\n\nHistórico local · {history['count']} observações."
            except (OSError, hermes.sqlite3.Error):
                return output + "\n\nHistórico indisponível."
        self.run("Verificando os registros locais…", operation)

    def events(self):
        def operation():
            _, today = self.dates()
            announcement = self.announcement() or {}
            state, notices = hermes_events.refresh(self.db, today, announcement.get("from",""))
            return state, notices, hermes.calendar_snapshot(announcement or None, today)
        def complete(value):
            state, notices, calendar = value
            lines = [state, "", "Avisos de atualização encontrados"]
            for item in notices:
                flag = " • Novo" if item.get("new") else ""
                lines.extend((item["starts"] + flag, item["title"], item["url"], ""))
            self.latest = notices[0]["url"] if notices else None
            self.source.configure(state="normal" if self.latest else "disabled")
            if notices and notices[0].get("events"):
                latest = notices[0]
                lines.extend(("Eventos do anúncio oficial "+latest["starts"], latest["article"]))
                if latest.get("saved_details"):
                    lines.append("Datas da última leitura bem-sucedida da página oficial.")
                for item in latest["events"]:
                    level = f" · nível {item['level']}" if item["level"] is not None else ""
                    lines.append(f"• {item['name']} · {item['starts']} a {item['ends']}{level}")
                lines.append("")
            lines.extend(("", "Eventos da edição registrada na Central BR"))
            for item in calendar["events"]:
                when = "encerrado" if item["days_left"] < 0 else f"{item['days_left']} dia(s) até o fim"
                lines.append(f"• {item['name']} · até {item['ends']} · {when}")
            lines.append("\nOs avisos do fórum e as datas da edição registrada podem ser de ciclos diferentes.")
            self.show("\n".join(lines))
        self.run("Consultando o fórum BR…", operation, complete)

    def open_latest(self):
        if self.latest:
            webbrowser.open(self.latest, new=2)

    def planner(self):
        chosen = filedialog.askopenfilename(parent=self.window,
                   title="Abra o JSON exportado pela Central BR", filetypes=[("Perfil BR", "*.json")])
        if not chosen:
            return
        def operation():
            catalog = hermes.read_catalog(self.path)
            if not {"skills","roster","est","user"} <= catalog.keys():
                raise ValueError("Coloque a Central-BR.html do pacote junto ao launcher.")
            data = hermes_planner.load_profile(chosen)
            _, today = self.dates()
            plan = hermes_planner.farm(data, catalog, today)
            team = hermes_planner.formation(data, catalog)
            return "\n".join(["Cupons e reservas", *plan, "", "Formação", *team])
        self.run("Analisando o perfil BR…", operation)

    def performance(self):
        renderer = self.app.view.proc
        pid = renderer.pid if renderer and renderer.poll() is None else None
        game = self.app.game_process_id
        if pid is None and game is None:
            self.show("Abra o jogo antes de medir o desempenho.")
            return
        def operation():
            processes = hermes_perf.measure_processes(game, pid)
            samples = renderer.hermes_samples.copy() if pid else []
            frame = hermes_perf.window_summary(samples, monotonic())
            return "\n".join(hermes_perf.report(frame, processes))
        self.run("Medindo o uso do jogo e do vídeo por 3 segundos…", operation)
