from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from local_protocol import LocalProtocol
from prepare import create_profile


class FirstStartTests(unittest.TestCase):
    def test_create_and_reopen_protected_profile(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data' / 'account.sqlite3'
            with self.assertRaises(ValueError):
                create_profile(path, '', 2)
            self.assertFalse(path.exists())
            self.assertEqual(create_profile(path, 'Luna', 2),
                             dict(name='Luna',level=1,roster=1,mission=10001))
            old = path.read_bytes()
            with self.assertRaises(FileExistsError):
                create_profile(path, 'Outro', 1)
            self.assertEqual(path.read_bytes(),old)
            local = LocalProtocol(path)
            self.assertEqual(local.character()[0],'Luna')
            self.assertEqual(local.world()['items']['10600009'],12)
            self.assertEqual(local.world()['items']['10800005'],3)
            from village import launcher_gift
            self.assertNotIn('10191137',local.world()['items'])
            self.assertNotIn(11008561,{row[1] for row in local.roster()})
            self.assertTrue(launcher_gift(local))
            self.assertEqual(local.world()['items']['10191137'],200)
            self.assertIn(11008561,{row[1] for row in local.roster()})
            self.assertFalse(launcher_gift(local))
            from local_protocol import STARTER_GEAR
            self.assertCountEqual(list(local.world()['gear_bag'].values()),list(STARTER_GEAR)*4)
            self.assertEqual(local.world()['exp'],0)
            self.assertEqual(local.world().get('task_history',[]),[])
