from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from bno import cache_maintenance
from test_cache_export import example


class CacheMaintenanceTests(TestCase):
    def test_removes_only_cache_blocks(self):
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            game=root/'Roaming'/'Naruto Online'
            example(game)
            leaf=next(game.rglob('index')).parent
            (leaf/'Preferences').write_bytes(b'pref')
            (leaf.parent.parent/'Login Data').write_bytes(b'login')
            (game/'App').mkdir()
            (game/'App/settings.ini').write_bytes(b'config')
            with mock.patch('bno.cache_export.appdata_locations',return_value=[game.parent]):
                self.assertIn('Cache limpo',cache_maintenance.clear(''))
            self.assertEqual(sorted(p.name for p in leaf.iterdir()),['Preferences'])
            self.assertEqual((leaf.parent/'Cookies').read_bytes(),b'private content')
            self.assertEqual((leaf.parent.parent/'Login Data').read_bytes(),b'login')
            self.assertEqual((game/'App/settings.ini').read_bytes(),b'config')

    def test_rolls_back_when_cache_file_cannot_be_moved(self):
        with TemporaryDirectory() as temporary:
            root=Path(temporary)
            example(root)
            leaf=next(root.rglob('index')).parent
            original={p.name:p.read_bytes() for p in leaf.iterdir()}
            rename=Path.rename

            def blocked(path,target):
                if path.name=='data_1' and path.parent==leaf:
                    raise PermissionError('locked')
                return rename(path,target)

            with mock.patch.object(Path,'rename',blocked),self.assertRaises(PermissionError):
                cache_maintenance.clear_profile(leaf)
            self.assertEqual(original,{p.name:p.read_bytes() for p in leaf.iterdir()})
            self.assertEqual(list(leaf.parent.glob('bno-cache-*')),[])
