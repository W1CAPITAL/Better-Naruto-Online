import json
import os
import tempfile
from datetime import datetime
import unittest
from pathlib import Path
from unittest.mock import patch

from bno.core import EventStore, GameLauncher, InstallationScanner, SettingsStore, build_diagnostic_report, events_due


class SettingsStoreTests(unittest.TestCase):
    def test_round_trip_persists_install_path_and_preferences(self):
        with tempfile.TemporaryDirectory() as temp:
            store = SettingsStore(Path(temp) / "settings.json")
            store.save({"install_path": "C:/Games/Naruto Online", "theme": "dark", "password": "must-not-persist"})
            loaded = store.load()
            self.assertNotIn("password", store.path.read_text(encoding="utf-8"))
            self.assertNotIn("must-not-persist", store.path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["install_path"], "C:/Games/Naruto Online")
            self.assertEqual(loaded["theme"], "dark")
            self.assertNotIn("password", loaded)

    def test_invalid_settings_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            path.write_text("{broken", encoding="utf-8")
            loaded = SettingsStore(path).load()
            self.assertEqual(loaded["theme"], "dark")
            self.assertEqual(loaded["install_path"], "")


class InstallationScannerTests(unittest.TestCase):
    def make_install(self, root: Path):
        required = [
            "Naruto Online.exe", "libcef.dll", "CefSharp.dll", "CefSharp.Core.dll",
            "CefSharp.WinForms.dll", "chrome_elf.dll", "icudtl.dat", "cef.pak", "cef_100_percent.pak",
            "cef_200_percent.pak", "natives_blob.bin", "snapshot_blob.bin",
            "v8_context_snapshot.bin", "Plugins/pepflashplayer32.dll",
        ]
        for relative in required:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"test")
        (root / "README.txt").write_text(
            "CEF Version: 75.1.14+gc81164e+chromium-75.0.3770.100\n", encoding="utf-8"
        )
        (root / "Naruto Online.exe.config").write_text(
            '<configuration><startup><supportedRuntime version="v4.0" sku=".NETFramework,Version=v4.5.2"/></startup></configuration>',
            encoding="utf-8",
        )

    def test_validates_original_cef_installation_and_detects_version(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_install(root)
            report = InstallationScanner().inspect(root)
            self.assertTrue(report.valid)
            self.assertEqual(report.cef_version, "75.1.14")
            self.assertEqual(report.dotnet_target, ".NETFramework,Version=v4.5.2")
            self.assertEqual(report.missing_required, ())

    def test_reports_missing_required_files_without_crashing(self):
        with tempfile.TemporaryDirectory() as temp:
            report = InstallationScanner().inspect(Path(temp))
            self.assertFalse(report.valid)
            self.assertIn("Naruto Online.exe", report.missing_required)


class EventStoreTests(unittest.TestCase):
    def test_adds_and_persists_user_defined_event_reminder(self):
        with tempfile.TemporaryDirectory() as temp:
            store = EventStore(Path(temp) / "events.json")
            event = store.add("Raposa", "20:30", "Conferir abertura do evento")
            self.assertEqual(event["name"], "Raposa")
            self.assertEqual(store.load()[0]["time"], "20:30")

    def test_returns_only_events_matching_the_current_minute(self):
        events = [
            {"name": "Raposa", "time": "20:30", "note": ""},
            {"name": "Guerra", "time": "21:00", "note": ""},
        ]
        self.assertEqual(events_due(events, datetime(2026, 12, 11, 20, 30)), [events[0]])

    def test_rejects_invalid_time_and_empty_name(self):
        with tempfile.TemporaryDirectory() as temp:
            store = EventStore(Path(temp) / "events.json")
            with self.assertRaises(ValueError):
                store.add("Raposa", "25:90")
            with self.assertRaises(ValueError):
                store.add("   ", "20:30")


class GameLauncherTests(unittest.TestCase):
    def test_launches_original_executable_from_its_install_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exe = root / "Naruto Online.exe"
            exe.write_bytes(b"MZ")
            with patch("bno.core.subprocess.Popen") as popen:
                result = GameLauncher().launch(root)
            self.assertTrue(result.started)
            popen.assert_called_once()
            command, = popen.call_args.args
            self.assertEqual(len(command), 1)
            self.assertTrue(os.path.isabs(command[0]))
            self.assertTrue(os.path.samefile(command[0], exe))
            self.assertTrue(os.path.samefile(popen.call_args.kwargs["cwd"], root))
            self.assertIs(popen.call_args.kwargs["shell"], False)

    def test_refuses_to_launch_when_original_executable_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            result = GameLauncher().launch(Path(temp))
            self.assertFalse(result.started)
            self.assertIn("Naruto Online.exe", result.message)


class DiagnosticReportTests(unittest.TestCase):
    def test_report_contains_technical_metadata_but_never_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            InstallationScannerTests().make_install(root)
            report = InstallationScanner().inspect(root)
            text = build_diagnostic_report(report)
            self.assertIn("CEF 75.1.14", text)
            self.assertNotIn("password", text.lower())
            self.assertNotIn("cookie", text.lower())
            self.assertNotIn("token", text.lower())
            self.assertNotIn("sign=", text.lower())


if __name__ == "__main__":
    unittest.main()
