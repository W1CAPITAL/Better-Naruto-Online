import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from bno_play.world import World, WorldError
from teleporte import Travel, TeleportPanel, inspect_profile, Position


class TeleportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "treino.sqlite3"

    def test_gui_and_reopen(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        tp = TeleportPanel(root, self.path)
        root.update()
        self.assertFalse(self.path.exists())
        tp.buttons["floresta"].invoke()
        tp.canvas.event_generate("<Button-1>", x=tp.width-1, y=0)
        self.assertFalse(self.path.exists())
        tp.apply.invoke()
        first = inspect_profile(self.path)
        who = first["id"]
        self.assertEqual(Position.read(first), Position(who, "floresta", 200, 0))
        tp.buttons["campo"].invoke()
        tp.canvas.event_generate("<Button-3>", x=0, y=tp.height-1)
        self.assertEqual(Position.read(World(self.path).get(who)), Position(who, "campo", 0, 300))
        backup = self.path.parent/"backups-teleporte"/"antes-do-ultimo-tp.sqlite3"
        self.assertEqual(inspect_profile(backup), first)
        tp.back.invoke()
        self.assertEqual(World(self.path).get(who), first)
        self.assertEqual(len(World(self.path).audit(who)), 3)
        self.assertIn("restaurada", tp.note["text"])
        tp.canvas.event_generate("<Button-1>", x=167, y=96)
        self.assertTrue(all(len(v.get()) <= 10 for v in tp.coords))

    def test_conflict_and_bounds(self):
        t = Travel(self.path)
        for x in ("nan", "inf", -1, 101, ""):
            with self.assertRaises(WorldError):
                t.move("vila", x, 14)
        self.assertFalse(self.path.exists())
        who = t.move("vila", "31,5", 20)["id"]
        newer = World(self.path).move(who, "leste")
        self.assertEqual(newer["x"], 32.5)
        with self.assertRaisesRegex(WorldError, "Recarregar"):
            t.undo()
        self.assertEqual(inspect_profile(self.path), newer)

    def test_preexisting_profile_and_failed_snapshot(self):
        bno = World(self.path)
        who = bno.create("Perfil")["id"]
        prior = bno.set_level(who, 24, "Preparar teste")
        t = Travel(self.path)
        with patch("teleporte.snapshot", side_effect=OSError("Sem espaço")):
            with self.assertRaises(OSError):
                t.move("campo", 45, 60)
        self.assertEqual(bno.get(who), prior)
        t.move("campo", 45, 60)
        self.assertEqual(bno.get(who), dict(prior, map="campo", x=45, y=60))

    def test_other_profile_rejected(self):
        from lab import Store
        Store(self.path).init()
        content = self.path.read_bytes()
        with self.assertRaises(WorldError):
            Travel(self.path)
        self.assertEqual(self.path.read_bytes(), content)
