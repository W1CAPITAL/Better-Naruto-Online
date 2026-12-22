import copy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from lab import Store, initial, change, validate, FLAGS, NINJAS, COINS


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.s = initial()
        change(self.s, 'unlock')

    def test_health_modes(self):
        for flag in ('god', 'infinite_health'):
            s = copy.deepcopy(self.s)
            change(s, 'flag', flag, True)
            change(s, 'battle', 1000, 999)
            change(s, 'step')
            self.assertEqual(s['hp'], 100)
            change(s, 'flag', flag, False)
            change(s, 'step')
            self.assertEqual(s['battle']['status'], 'lost')

    def test_damage_and_strength_used(self):
        change(self.s, 'set', 'damage', 20)
        change(self.s, 'set', 'strength', 30)
        change(self.s, 'battle', 120, 1)
        change(self.s, 'step')
        self.assertEqual(self.s['battle']['enemy_hp'], 70)
        self.assertEqual(self.s['hp'], 99)

    def test_instant_and_auto_win_once(self):
        for flag in ('instakill', 'auto_win'):
            s = copy.deepcopy(self.s)
            change(s, 'flag', flag, True)
            change(s, 'battle', 1000, 1000)
            if flag == 'instakill': change(s, 'step')
            self.assertEqual((s['wins'], s['xp'], s['hp']), (1, 10, 100))
            with self.assertRaises(ValueError): change(s, 'step')

    def test_progression_and_coins(self):
        for key in COINS + ('level', 'xp', 'strength'):
            change(self.s, 'set', key, 999)
        self.assertTrue(all(v == 999 for v in self.s['coins'].values()))
        self.assertEqual(self.s['level'], 999)
        validate(self.s)

    def test_free_purchase_and_capacity(self):
        with self.assertRaises(ValueError): change(self.s, 'buy', 'pocao', 1)
        change(self.s, 'flag', 'free_shop', True)
        change(self.s, 'buy', 'pocao', 999)
        self.assertEqual(self.s['coins']['ryos'], 0)
        with self.assertRaises(ValueError): change(self.s, 'buy', 'pocao', 1)
        self.assertEqual(self.s['inventory']['pocao'], 999)

    def test_paid_purchase(self):
        change(self.s, 'set', 'ryos', 50)
        change(self.s, 'buy', 'pocao', 2)
        self.assertEqual(self.s['coins']['ryos'], 0)

    def test_scrolls_and_roster(self):
        with self.assertRaises(ValueError): change(self.s, 'recruit', NINJAS[0])
        change(self.s, 'item', 'pergaminho_selamento', 1)
        change(self.s, 'recruit', NINJAS[0])
        self.assertEqual(self.s['inventory']['pergaminho_selamento'], 0)
        change(self.s, 'flag', 'infinite_scrolls', True)
        change(self.s, 'recruit', NINJAS[1])
        change(self.s, 'recruit', 'all')
        self.assertEqual(self.s['ninjas'], list(NINJAS))

    def test_shinobi_reward_idempotence(self):
        with self.assertRaises(ValueError): change(self.s, 'reward')
        change(self.s, 'shinobi')
        change(self.s, 'reward')
        change(self.s, 'shinobi')
        with self.assertRaises(ValueError): change(self.s, 'reward')
        self.assertEqual(self.s['inventory']['medalha_treino'], 1)

    def test_limits_and_nonfinite(self):
        for value in (-1, 1000, True, 1.5, float('nan'), float('inf')):
            with self.assertRaises(ValueError): change(self.s, 'item', 'pocao', value)
        with self.assertRaises(ValueError): change(self.s, 'set', 'level', 0)
        with self.assertRaises(ValueError): change(self.s, 'set', 'xp', 1_000_000_001)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'lab.sqlite3'
        self.store = Store(self.path)
        self.store.init()

    def edit(self, command, key=None, value=None):
        return self.store.mutate(command, lambda s: change(s, command, key, value))

    def test_reopen_backup_restore_and_audit(self):
        original = self.store.read()
        self.edit('set', 'xp', 234)
        self.assertEqual(Store(self.path).read()['xp'], 234)
        backup = next(self.path.parent.glob('*.backups/*.sqlite3'))
        self.assertEqual(Store(backup).read(), original)
        self.store.mutate('restore', lambda s: s.update(Store(backup).read()))
        self.assertEqual(self.store.read(), original)
        db = self.store.connect()
        try: self.assertEqual(db.execute('SELECT COUNT(*) FROM audit').fetchone()[0], 2)
        finally: db.close()

    def test_failure_during_save_rolls_back(self):
        db = self.store.connect()
        db.execute("CREATE TRIGGER fail_audit BEFORE INSERT ON audit BEGIN SELECT RAISE(ABORT, 'injected'); END")
        db.close()
        original = self.store.read()
        with self.assertRaises(sqlite3.IntegrityError): self.edit('set', 'xp', 999)
        self.assertEqual(self.store.read(), original)

    def test_backup_failure_prevents_change(self):
        with patch.object(self.store, 'backup', side_effect=OSError('disk full')):
            with self.assertRaises(OSError): self.edit('set', 'xp', 999)
        self.assertEqual(self.store.read()['xp'], 0)

    def test_retry_budget_and_recovery(self):
        db = self.store.connect()
        db.execute('BEGIN IMMEDIATE')
        try:
            with self.assertLogs('local-lab', 'WARNING') as logs:
                with self.assertRaises(sqlite3.OperationalError): self.edit('set', 'xp', 1)
            self.assertEqual(sum('tentativa' in x for x in logs.output), 3)
        finally:
            db.rollback(); db.close()
        self.assertEqual(self.store.read()['xp'], 0)
        self.edit('set', 'xp', 1)
        self.assertEqual(self.store.read()['xp'], 1)

    def test_invalid_state_is_not_committed(self):
        with self.assertRaises(ValueError): self.store.mutate('bad', lambda s: s.update(xp=True))
        self.assertEqual(self.store.read()['xp'], 0)

    def test_foreign_and_corrupt_files_preserved(self):
        for data in (b'not a database', b''):
            p = self.path.parent / ('foreign' + str(len(data)))
            p.write_bytes(data)
            with self.assertRaises((ValueError, sqlite3.Error)): Store(p).init()
            self.assertEqual(p.read_bytes(), data)

    def test_cli_end_to_end(self):
        def run(*args, success=True):
            r = subprocess.run([sys.executable, str(Path(__file__).with_name('lab.py')), '--db', str(self.path), *args], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0 if success else 1, r.stderr)
            return json.loads(r.stdout) if success else r
        run('unlock')
        run('flag', 'auto_win', 'on')
        self.assertEqual(run('battle', '100', '20')['battle']['status'], 'won')
        run('shinobi'); run('reward')
        backup = run('backup')['backup']
        run('set', 'cupons', '999')
        self.assertEqual(run('restore', backup)['coins']['cupons'], 0)
        self.assertEqual(run('show')['shinobi'], 10)
        self.assertEqual(run('item', 'pocao', '1000', success=False).stdout, '')


if __name__ == '__main__': unittest.main()
