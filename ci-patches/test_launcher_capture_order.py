import inspect
import unittest
import launcher


class LauncherCaptureOrderingTests(unittest.TestCase):
    def test_inspector_is_prepared_before_game_launch_and_auto_connects_immediately(self):
        source = inspect.getsource(launcher.BetterNarutoLauncher.on_play)
        self.assertLess(source.index("self._ensure_inspector_page()"), source.index("self.game_launcher.launch"))
        self.assertIn("self.inspector_app.start_auto_connect(debug_port)", source)


if __name__ == "__main__":
    unittest.main()
