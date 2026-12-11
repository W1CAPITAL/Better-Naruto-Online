import inspect
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import launcher
from bno.core import GameLauncher


class CompatibilityModeTests(unittest.TestCase):
    def test_game_launcher_without_debug_port_preserves_original_command(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "Naruto Online.exe"
            exe.write_bytes(b"MZ")
            process = type("Process", (), {"pid": 1234})()
            with patch("bno.core.find_running_game_process", return_value=None):
                with patch("bno.core.subprocess.Popen", return_value=process) as popen:
                    result = GameLauncher().launch(folder)
            self.assertTrue(result.started)
            self.assertIsNone(result.debug_port)
            self.assertEqual(popen.call_args.args[0], [str(exe.resolve())])

    def test_scraper_is_opt_in_in_the_main_launch_handler(self):
        source = inspect.getsource(launcher.BetterNarutoLauncher.on_play)
        self.assertIn("scraper_enabled = bool(self.scraper_mode.get())", source)
        self.assertLess(source.index("if scraper_enabled:"), source.index("find_available_debug_port()"))
        self.assertIn("debug_port=debug_port", source)
        self.assertIn("if debug_port is not None:", source)

    def test_default_scraper_mode_is_disabled(self):
        source = inspect.getsource(launcher.BetterNarutoLauncher.__init__)
        self.assertIn("self.scraper_mode = tk.BooleanVar(value=False)", source)


if __name__ == "__main__":
    unittest.main()
