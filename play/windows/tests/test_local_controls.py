from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, mock

from bno.campaign import Journey, Slots
from bno.core import SettingsStore
from bno.presentation import measure, Presentation
import launcher


class LocalControls(TestCase):
    def test_pill_adds_exactly_one_level_and_keeps_progress(self):
        with TemporaryDirectory() as tmp:
            slots = Slots(Path(tmp))
            slots.commit(Journey.collect, 0)
            slots.commit(Journey.xp_pill)
            self.assertEqual((slots.game.level,slots.game.xp), (2,110))
            slots.select(2)
            self.assertEqual(slots.game.xp,0)
            slots.select(1)
            self.assertEqual(slots.game.xp,110)
            for rate in range(1,11):
                slots.commit(Journey.set_speed,rate)
                self.assertEqual(Slots(Path(tmp)).game.speed,rate)
            slots.commit(Journey.begin,0)
            with self.assertRaises(ValueError):
                slots.commit(Journey.xp_pill)
            self.assertEqual(Slots(Path(tmp)).game.xp,110)

    def test_only_client_is_available(self):
        self.assertFalse({"training","offline"} & set(launcher.PAGE_TITLES))
        self.assertEqual(launcher.PERSISTENT_PAGES, {"game"})
        self.assertFalse(hasattr(launcher.BetterNarutoLauncher, "_render_offline"))

    def test_limits(self):
        for value in (0,11,True,3.0):
            with self.assertRaises(ValueError):
                Journey().set_speed(value)
        for game in (Journey(custom_level=5),Journey(xp=99800)):
            with self.assertRaises(ValueError):
                game.xp_pill()

    def test_rate_reaches_ten_in_one_byte_and_wraps(self):
        view = Presentation.__new__(Presentation)
        view.rate = 2
        view.app = mock.Mock(settings={})
        view.speed_label = mock.Mock()
        view.proc = SimpleNamespace(stdin=BytesIO())
        for _ in range(9):
            view.change_rate()
        self.assertEqual(view.proc.stdin.getvalue(), b"345678902")
        self.assertEqual(view.app.settings["replay_rate"],2)
        measure(BytesIO(b"VIEW 2 10 4.0\nVIEW 2 11 3.0\n"),view.proc)
        self.assertEqual(view.proc.view_state,(2,10,4.0))

    @mock.patch("launcher.messagebox.askokcancel", side_effect=[False,True])
    def test_terms_are_local_and_versioned(self, ask):
        with TemporaryDirectory() as tmp:
            store = SettingsStore(Path(tmp)/"settings.json")
            self.assertFalse(launcher.confirm_terms(None,store))
            self.assertFalse(store.path.exists())
            self.assertTrue(launcher.confirm_terms(None,store))
            self.assertTrue(launcher.confirm_terms(None,store))
            self.assertEqual(ask.call_count,2)
            self.assertEqual(store.load()["terms_revision"],"R8.8")

    @mock.patch("launcher.native_dpi")
    @mock.patch("launcher.BetterNarutoLauncher")
    @mock.patch("launcher.confirm_terms",return_value=False)
    @mock.patch("launcher.tk.Tk")
    def test_cancel_before_cache_preparation(self, window, confirm, app, dpi):
        launcher.main()
        app.assert_not_called()
        window.return_value.destroy.assert_called_once()
