import tempfile
import unittest
from pathlib import Path
from executable import runtime_db_path, main

class PackagingTests(unittest.TestCase):
    def test_frozen_database_is_next_to_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            executable = Path(folder) / 'LocalAdmin.exe'
            self.assertEqual(runtime_db_path(True, executable), executable.resolve().parent / 'data' / 'world.sqlite3')

    def test_source_database_stays_in_module(self):
        self.assertEqual(runtime_db_path(False), Path(__file__).resolve().parents[1] / 'data' / 'world.sqlite3')

    def test_help_does_not_start_server_or_create_database(self):
        with self.assertRaises(SystemExit) as err:
            main(['--help'])
        self.assertEqual(err.exception.code, 0)
