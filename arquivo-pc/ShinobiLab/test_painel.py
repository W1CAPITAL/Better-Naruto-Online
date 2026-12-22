import sqlite3
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from lab import Store, change, NINJAS
from painel import Panel


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.store = Store(Path(cls.tmp.name) / "teste.sqlite3")
        cls.ui = Panel(cls.root, cls.store)

    @classmethod
    def tearDownClass(cls):
        cls.root.update_idletasks()
        cls.root.destroy()
        cls.tmp.cleanup()

    def setUp(self):
        self.store = Store(Path(self.tmp.name) / f"{self._testMethodName}.sqlite3")
        self.ui.store = self.store
        self.ui.page = 0
        self.ui.sync(self.store.init())

    def enter(self, key, text):
        field = self.ui.controls[key]
        field.delete(0, tk.END)
        field.insert(0, text)

    def click(self, name):
        self.ui.controls[name].invoke()
        self.root.update_idletasks()

    def test_apply_across_pages_and_play(self):
        self.click("unlock")
        self.enter("enemy", "500")
        self.enter("attack", "200")
        self.click("battle")
        self.click("god")
        self.enter("damage", "29")
        self.ui.nav[1][-1].invoke()
        self.enter("strength", "11")
        self.enter("cupons", "50")
        self.enter("level", "99")
        self.assertEqual(self.store.read()["level"], 1)
        self.ui.apply_btn.invoke()
        self.assertEqual(len(list(self.store.folder.glob("[0-9]*.sqlite3"))), 3)
        self.assertEqual(Store(self.store.folder / "atual.sqlite3").read(), self.store.read())
        with sqlite3.connect(self.store.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM audit").fetchone()[0], 3)
        db.close()
        self.ui.open(0)
        self.click("step")
        s = self.store.read()
        self.assertEqual((s["level"], s["coins"]["cupons"], s["hp"], s["battle"]["enemy_hp"]), (99, 50, 100, 460))
        self.click("instakill")
        self.ui.apply_btn.invoke()
        self.click("step")
        self.assertEqual(self.store.read()["wins"], 1)

    def test_complete_and_reload(self):
        with patch("painel.messagebox.askyesno", return_value=False):
            self.click("complete")
        self.assertFalse(self.store.read()["content"])
        with patch("painel.messagebox.askyesno", return_value=True):
            self.click("complete")
        self.ui.reload()
        state = self.store.read()
        self.assertEqual(self.ui.saved, state)
        self.assertEqual(len(state["ninjas"]), 800)
        self.assertEqual(state["battle"]["status"], "won")
        self.assertEqual(state["shinobi"], 10)
        self.assertEqual(state["rewards"], ["shinobi"])
        self.assertTrue(all(state["flags"].values()))
        self.assertEqual(set(state["inventory"].values()), {999})
        self.assertEqual(len(list(self.store.folder.glob("[0-9]*.sqlite3"))), 1)

    def test_search_catalog_and_recruit_by_id(self):
        self.ui.open(2)
        self.click("infinite_scrolls")
        self.ui.apply_btn.invoke()
        self.ui.open(3)
        self.enter("search", "11000101")
        self.assertEqual(self.ui.controls["roster"].size(), 1)
        self.click("single")
        self.assertEqual(self.store.read()["ninjas"], ["11000101"])
        self.enter("search", "11000101")
        self.assertEqual(str(self.ui.controls["single"]["state"]), "disabled")
        self.enter("search", "inexistente")
        self.assertEqual(self.ui.controls["roster"].size(), 0)

    def test_invalid_batch_is_atomic_and_remains_editable(self):
        self.click("auto_win")
        self.ui.open(2)
        self.enter("pocao", "1000")
        self.ui.apply_btn.invoke()
        self.assertIn("999", self.ui.status["text"])
        self.assertFalse(self.store.read()["flags"]["auto_win"])
        self.assertTrue(self.ui.vars["auto_win"].get())
        self.enter("pocao", "999")
        self.ui.apply_btn.invoke()
        self.assertTrue(self.store.read()["flags"]["auto_win"])
        self.assertEqual(self.store.read()["inventory"]["pocao"], 999)

    def test_stale_profile_and_discard(self):
        self.click("infinite_health")
        self.store.mutate("set", lambda s: change(s, "set", "xp", 42))
        self.ui.apply_btn.invoke()
        self.assertIn("outra janela", self.ui.status["text"])
        self.assertEqual(self.store.read()["xp"], 42)
        with patch("painel.messagebox.askyesno", return_value=True):
            self.ui.reload()
        self.assertFalse(self.ui.vars["infinite_health"].get())
        self.assertEqual(self.ui.vars["xp"].get(), "42")

    def test_buy_recruit_reward_and_restore(self):
        self.ui.open(2)
        self.click("unlock")
        self.click("free_shop")
        self.click("infinite_scrolls")
        self.enter("amount", "12")
        self.ui.temp["sku"].set("pocao")
        self.click("buy")
        self.assertEqual(self.store.read()["inventory"]["pocao"], 0)
        self.ui.apply_btn.invoke()
        self.click("buy")
        self.assertEqual(self.store.read()["inventory"]["pocao"], 12)
        self.ui.open(4)
        with patch("painel.messagebox.showinfo") as info:
            self.ui.backup()
        original = info.call_args.args[1]
        self.ui.open(3)
        self.click("single")
        self.assertEqual(self.store.read()["ninjas"], [NINJAS[0]])
        self.click("recruit")
        self.click("shinobi")
        self.click("reward")
        s = self.store.read()
        self.assertEqual(s["inventory"]["medalha_treino"], 1)
        self.assertEqual(s["ninjas"], list(NINJAS))
        self.ui.open(4)
        with patch("painel.filedialog.askopenfilename", return_value=original), \
                patch("painel.messagebox.askyesno", return_value=True):
            self.ui.restore()
        self.assertEqual(self.store.read(), Store(original).read())
        self.assertEqual(self.ui.saved["shinobi"], 0)


if __name__ == "__main__":
    unittest.main()
