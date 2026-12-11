import inspect
import unittest
import launcher


class LauncherCaptureOrderingTests(unittest.TestCase):
    def test_normal_game_launch_does_not_enable_devtools_unless_scraper_is_opted_in(self):
        source = inspect.getsource(launcher.BetterNarutoLauncher.on_play)
        self.assertIn("scraper_enabled = bool(self.scraper_mode.get())", source)
        self.assertLess(source.index("if scraper_enabled:"), source.index("find_available_debug_port()"))
        self.assertIn("debug_port=debug_port", source)
        self.assertIn("if debug_port is not None:", source)
        self.assertIn("self.inspector_app.start_auto_connect(debug_port)", source)

    def test_normal_mode_does_not_prepare_or_start_the_inspector(self):
        source = inspect.getsource(launcher.BetterNarutoLauncher.on_play)
        self.assertLess(source.index("if scraper_enabled:"), source.index("self._ensure_inspector_page()"))
        self.assertLess(source.index("if debug_port is not None:"), source.index("self.inspector_app.start_auto_connect(debug_port)"))


if __name__ == "__main__":
    unittest.main()
