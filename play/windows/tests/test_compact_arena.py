from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from PIL import Image
from bno import automatic, cosmetics as fx, wardrobe
from test_cache_export import HOST, example
from test_cosmetics import jpg


class CompactArenaTests(TestCase):
    def test_packaged_arena_is_prepared_and_restored_without_natal_folder(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            original = jpg('red', 90)
            example(root, original, url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/10037.jpg')
            folder, rows = fx.scan(root)[0]
            cached = folder / rows[0].file
            art = root / 'Arte'
            backgrounds = art / 'Arenas'
            backgrounds.mkdir(parents=True)
            (backgrounds / 'Natal 10037 Luna - Onsen.jpg').write_bytes(jpg('blue', 80))
            self.assertFalse((art / 'Natal').exists())
            with (
                mock.patch.object(automatic, 'user_data_dir', return_value=root),
                mock.patch.object(automatic, 'cache_locations', return_value=(folder,)),
                mock.patch.object(fx, 'ensure_idle'),
            ):
                automatic.prepare(root, art, strict=True)
                rendered = cached.read_bytes()
                self.assertNotEqual(sha256(rendered).hexdigest(), sha256(original).hexdigest(), (root / 'visual-br.txt').read_text(encoding='utf-8'))
                self.assertEqual(len(rendered), len(original))
                self.assertEqual(wardrobe.picture(rendered).size, (320, 200))
                automatic.restore_for_play(root, art)
                self.assertEqual(cached.read_bytes(), original)

    def test_saved_choice_reapplies_after_the_client_downloads_the_arena_again(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            original = jpg('red', 90)
            example(root, original, url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/10037.jpg')
            folder, rows = fx.scan(root)[0]
            cached = folder / rows[0].file
            art = root / 'Arte'
            backgrounds = art / 'Arenas'
            backgrounds.mkdir(parents=True)
            (backgrounds / 'Onsen.jpg').write_bytes(jpg('blue', 80))
            store = automatic.SettingsStore(root / 'settings.json')
            preferences = {'arena': fx.SAME, 'arenas': {'10037': 'Onsen'}}
            store.save({'arena_preferences': preferences})
            with (
                mock.patch.object(automatic, 'user_data_dir', return_value=root),
                mock.patch.object(automatic, 'cache_locations', return_value=(folder,)),
                mock.patch.object(fx, 'ensure_idle'),
            ):
                automatic.prepare(root, art, strict=True)
                first = cached.read_bytes()
                self.assertGreater(wardrobe.picture(first).getpixel((10,10))[2], 230)
                cached.write_bytes(original)
                automatic.prepare(root, art, strict=True)
                self.assertEqual(sha256(cached.read_bytes()).digest(), sha256(first).digest())
                (backgrounds / 'Onsen.jpg').write_bytes(jpg('green', 80))
                automatic.prepare(root, art, strict=True)
                recolored = wardrobe.picture(cached.read_bytes()).getpixel((10,10))
                self.assertGreater(recolored[1], 100)
                self.assertLess(recolored[2], 30)
                automatic.restore_for_play(root, art)
                self.assertEqual(sha256(cached.read_bytes()).digest(), sha256(original).digest())
                self.assertEqual(store.load()['arena_preferences'], preferences)
