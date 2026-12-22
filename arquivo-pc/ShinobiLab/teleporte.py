"""Teleporte no perfil de Treino local do BNO Play 0.4.3."""
from contextlib import closing
from dataclasses import dataclass
import json
import logging
import math
import os
from pathlib import Path
import sqlite3
import tkinter as tk
import uuid

from bno_play.world import APP_ID, SCHEMA_VERSION, MAPS, World, WorldError
from visual import BG, MENU, CARD, FG, DIM, GREEN, ACCENT, INPUT, EDGE

LOG = logging.getLogger("local-lab")
ASSETS = Path(__file__).resolve().parent / "bno_play"


def profile_path():
    # play/windows/bno/core.py:user_data_dir + training.py:Training.__init__
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "BetterNarutoOnline" / "treino.sqlite3"


@dataclass(frozen=True)
class Position:
    who: str
    zone: str
    x: float
    y: float

    @classmethod
    def read(cls, player):
        return cls(player["id"], player["map"], player["x"], player["y"])


def destination(zone, x, y):
    if zone not in MAPS:
        raise WorldError("Mapa de treino desconhecido.")
    result = []
    for name, raw, limit in zip(("X", "Y"), (x, y), MAPS[zone]):
        try:
            val = float(str(raw).strip().replace(",", "."))
            if not math.isfinite(val) or not 0 <= val <= limit:
                raise ValueError
        except ValueError:
            raise WorldError(f"{name} deve ficar entre 0 e {limit}.") from None
        result.append(val)
    return zone, *result


def from_pixel(zone, x, y, width, height):
    if width < 2 or height < 2 or not (0 <= x < width and 0 <= y < height):
        raise WorldError("Selecione um ponto dentro do mapa.")
    mx, my = MAPS[zone]
    return destination(zone, x / (width - 1) * mx, y / (height - 1) * my)


def inspect_profile(path):
    if not path.exists():
        return None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.3)) as db:
        if (db.execute("PRAGMA application_id").fetchone()[0] != APP_ID or
                db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION):
            raise WorldError("Perfil incompatível com o treino do BNO Play.")
        row = db.execute("SELECT id, state FROM characters ORDER BY id LIMIT 1").fetchone()
        if not row:
            return None
        player = json.loads(row[1])
        try:
            pos = Position.read(player)
            if pos.who != row[0] or not isinstance(player["name"], str):
                raise WorldError("Identidade do personagem inválida.")
            if destination(pos.zone, pos.x, pos.y) != (pos.zone, pos.x, pos.y):
                raise WorldError("Posição armazenada inválida.")
        except (KeyError, TypeError):
            raise WorldError("Perfil de treino incompleto.") from None
        return player


def snapshot(path):
    folder = path.parent / "backups-teleporte"
    folder.mkdir(exist_ok=True)
    temp = folder / (uuid.uuid4().hex + ".tmp")
    target = folder / "antes-do-ultimo-tp.sqlite3"

    def progress(status, remaining, total):
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise WorldError("Perfil ocupado. Nenhum teleporte foi aplicado.")

    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=0.3)) as src, \
                closing(sqlite3.connect(temp)) as dst:
            src.backup(dst, progress=progress)
            if dst.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise WorldError("Falha de integridade na cópia do perfil.")
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


class TravelWorld(World):
    """Use the original transaction and rules; guard against concurrent movement."""

    def _admin(self, player_id, action, subject, reason, change):
        def guarded(player):
            if Position.read(player) != self.expected:
                raise WorldError("A posição mudou no BNO. Clique em Recarregar.")
            # World._admin already holds BEGIN IMMEDIATE. Back up the last committed state.
            snapshot(self.path)
            return change(player)
        return super()._admin(player_id, action, subject, reason, guarded)

    def travel(self, expected, target, reason):
        self.expected = expected
        return self.teleport(expected.who, *target, reason)


class Travel:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.previous = None
        self.player = inspect_profile(self.path)

    def move(self, zone, x, y, undo=False):
        target = destination(zone, x, y)
        current = inspect_profile(self.path)
        if self.player is None and current is not None:
            raise WorldError("Um perfil foi criado. Clique em Recarregar.")
        if self.player is not None and (current is None or Position.read(current) != Position.read(self.player)):
            raise WorldError("A posição mudou no BNO. Clique em Recarregar.")
        world = TravelWorld(self.path)
        if current is None:
            if world.list():
                raise WorldError("Um perfil foi criado. Clique em Recarregar.")
            world.create("Treino")
            self.player = world.list()[0]
        before = Position.read(self.player)
        saved = world.travel(before, target, "Desfazer TP no painel" if undo else "Teleporte no painel Python")
        self.previous = None if undo else before
        self.player = saved
        return saved

    def undo(self):
        old = self.previous
        if old is None or self.player["id"] != old.who:
            raise WorldError("Não há teleporte para desfazer.")
        return self.move(old.zone, old.x, old.y, undo=True)


class TeleportPanel:
    def __init__(self, parent, path=None):
        self.win = w = tk.Toplevel(parent, bg=BG)
        w.title("Shinobi • Teleporte local do BNO Play")
        w.resizable(False, False)
        self.path = Path(path) if path else profile_path()
        self.travel = None
        self.zone = None
        self.coords = [tk.StringVar(w) for _ in range(2)]
        self.buttons = {}

        def label(box, caption, size=14, color=FG, weight="normal", **kw):
            return tk.Label(box, text=caption, font=("Segoe UI", -size, weight), fg=color,
                            bg=box["bg"], bd=0, padx=0, pady=0, **kw)

        def btn(box, caption, fn, primary=False):
            return tk.Button(box, text=caption, command=fn, relief="flat", bd=0,
                             bg=ACCENT if primary else "#303748", fg=BG if primary else FG,
                             font=("Segoe UI", -14, "bold"), cursor="hand2", pady=6, padx=12,
                             activebackground="#ffab85", activeforeground=BG, disabledforeground=DIM)

        header = tk.Frame(w, bg=MENU)
        header.pack(fill="x")
        label(header, "Teleporte", 23, FG, "bold").pack(side="left", padx=20, pady=14)
        label(header, "BNO PLAY   /   TREINO LOCAL", 12, GREEN, "bold").pack(side="right", padx=20)
        body = tk.Frame(w, bg=BG)
        body.pack(fill="both", padx=18, pady=16)
        side = tk.Frame(body, bg=CARD, width=210, height=428)
        side.pack(side="right", fill="y", padx=(14, 0))
        side.pack_propagate(False)
        label(side, "Destino", 18, FG, "bold").pack(anchor="w", padx=14, pady=(13, 9))
        for k in MAPS:
            b = btn(side, k.capitalize(), lambda key=k: self.preview(key))
            b.pack(fill="x", padx=14, pady=2)
            self.buttons[k] = b
        self.limits = label(side, "", 13, DIM)
        self.limits.pack(pady=(10, 5))
        for axis, var in zip(("X", "Y"), self.coords):
            row = tk.Frame(side, bg=CARD)
            row.pack(fill="x", padx=16, pady=3)
            label(row, axis, 14, DIM, "bold").pack(side="left")
            entry = tk.Entry(row, textvariable=var, width=15, relief="flat", bg=INPUT, fg=FG,
                             insertbackground=FG, font=("Consolas", -15), justify="center")
            entry.pack(side="right", ipady=5)
            entry.bind("<Return>", lambda e: self.go())
            var.trace_add("write", lambda *_: self.canvas.delete("target"))
        self.apply = btn(side, "Teleportar", self.go, True)
        self.apply.pack(fill="x", padx=14, pady=(9, 4))
        self.back = btn(side, "Desfazer último TP", self.undo)
        self.back.pack(fill="x", padx=14, pady=2)
        btn(side, "Recarregar", self.reload).pack(fill="x", padx=14, pady=2)
        self.canvas = tk.Canvas(body, width=768, height=432, bg=INPUT, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(side="left")
        self.canvas.bind("<Button-1>", self.choose)
        self.canvas.bind("<Button-3>", self.jump)
        self.location = label(w, "", 15, FG, "bold")
        self.location.pack(anchor="w", padx=18)
        self.note = label(w, "", 14, DIM, wraplength=930, justify="left")
        self.note.pack(anchor="w", padx=18, pady=(4, 13))
        self.reload()

    def error(self, exc):
        LOG.warning("Teleporte local — %s", exc)
        self.note.config(text=str(exc), fg=ACCENT)

    def reload(self):
        try:
            self.travel = Travel(self.path)
            self.refresh()
            self.note.config(text="Clique para marcar o destino. Clique com o botão direito para teleportar diretamente.", fg=DIM)
        except (OSError, sqlite3.Error, ValueError, tk.TclError) as exc:
            self.travel = None
            self.canvas.delete("all")
            self.location.config(text="Não foi possível abrir o treino do BNO Play.")
            self.apply.config(state="disabled")
            self.back.config(state="disabled")
            self.error(exc)

    def refresh(self):
        p = self.travel.player
        self.back.config(state="normal" if self.travel.previous else "disabled")
        self.apply.config(state="normal")
        if p:
            self.location.config(text=f"{p['name']}   /   {p['map'].capitalize()}   •   X {p['x']:.2f}   Y {p['y']:.2f}")
        else:
            self.location.config(text="O primeiro teleporte criará o perfil local de treino do BNO Play.")
        self.preview(p["map"] if p else "vila")

    def preview(self, zone):
        if self.travel is None:
            return
        if self.zone != zone:
            image = tk.PhotoImage(master=self.win, file=str(ASSETS / f"terrain-{zone}.png"))
            self.image = image.subsample(5, 5)
            self.zone = zone
        self.width, self.height = self.image.width(), self.image.height()
        self.canvas.config(width=self.width, height=self.height)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.image, anchor="nw")
        for key, btn in self.buttons.items():
            btn.config(fg=ACCENT if key == zone else FG, bg="#39292a" if key == zone else "#303748")
        mx, my = MAPS[zone]
        self.limits.config(text=f"X  0–{mx}    /    Y  0–{my}")
        p = self.travel.player
        if p and p["map"] == zone:
            x, y = p["x"], p["y"]
            a, b = x / mx * (self.width-1), y / my * (self.height-1)
            self.canvas.create_oval(a-10, b-10, a+10, b+10, fill=GREEN, outline=BG, width=3)
        else:
            x, y = mx/2, my/2
        self.set_fields(x, y)
        self.note.config(text="Clique para marcar o destino. Clique com o botão direito para teleportar diretamente.", fg=DIM)

    def set_fields(self, x, y):
        for var, val in zip(self.coords, (x, y)):
            var.set(f"{val:.6f}".rstrip("0").rstrip("."))

    def choose(self, event):
        if self.travel is None:
            return False
        try:
            _, x, y = from_pixel(self.zone, event.x, event.y, self.width, self.height)
        except ValueError as exc:
            self.error(exc)
            return False
        self.set_fields(x, y)
        a, b = event.x, event.y
        self.canvas.delete("target")
        self.canvas.create_oval(a-11, b-11, a+11, b+11, outline=ACCENT, width=3, tags="target")
        self.note.config(text="Destino marcado em laranja. Clique em Teleportar para confirmar.", fg=ACCENT)
        return True

    def jump(self, event):
        if self.choose(event):
            self.go()

    def go(self):
        self.commit(False)

    def undo(self):
        self.commit(True)

    def commit(self, undo):
        try:
            if undo:
                self.travel.undo()
            else:
                self.travel.move(self.zone, *(v.get() for v in self.coords))
        except (ValueError, OSError, sqlite3.Error) as exc:
            self.error(exc)
            return
        self.refresh()
        self.note.config(text="Posição anterior restaurada." if undo else "Posição salva no treino do BNO Play.", fg=GREEN)
