"""Regression tests for the launcher's own art inventory, without a running game."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from bno import automatic


class ArtStampRegression(TestCase):
    def test_each_media_category_invalidates_previous_preparation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            art = root / 'Arte'
            state = root / 'state'
            state.mkdir()
            art.mkdir()
            paths = (
                'Natal/Panoramas/10054.png',
                'Natal/Mapas/10054/block.jpg',
                'Arenas/arena.png',
                'Natal/Retrato/12345678.png',
                'Natal/AudioBR/faixas.json',
                'Natal/AudioBR/title.mp3',
                'Natal/Edicao85/pacote.json',
                'Natal/Efeitos/effect.zip',
                'Natal/Jutsus/jutsu.zip',
                'Retratos/12345678.png',
                'Trilhas/track.mp3',
            )
            with mock.patch.object(automatic, 'cache_locations', return_value=[]), mock.patch.object(automatic, 'user_data_dir', return_value=state):
                for relative in paths:
                    with self.subTest(relative=relative):
                        before = automatic.cache_stamp(root, art_root=art)
                        path = art / relative
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(b'first')
                        after = automatic.cache_stamp(root, art_root=art)
                        self.assertNotEqual(before, after)
                        path.write_bytes(b'new-version')
                        updated = automatic.cache_stamp(root, art_root=art)
                        self.assertNotEqual(after, updated)
                        self.assertEqual(updated, automatic.cache_stamp(root, art_root=art))
                        path.unlink()
                        self.assertEqual(before, automatic.cache_stamp(root, art_root=art))

    def test_unreadable_art_does_not_reuse_old_stamp(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            art = root / 'Arte'
            art.mkdir()
            with mock.patch.object(automatic, 'cache_locations', return_value=[]), mock.patch.object(automatic, 'user_data_dir', return_value=root), mock.patch.object(Path, 'iterdir', side_effect=PermissionError):
                self.assertIsNone(automatic.cache_stamp(root, art_root=art))

    def test_preparation_without_cache_invalidates_previous_report(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            report = root / 'visual-br.txt'
            report.write_text('Preparo anterior', encoding='utf-8')
            with (
                mock.patch.object(automatic, 'cache_locations', return_value=[]),
                mock.patch.object(automatic, 'user_data_dir', return_value=root),
                mock.patch.object(automatic.fx, 'ensure_idle'),
            ):
                result = automatic.prepare(root, root / 'Arte', strict=True)
            self.assertIn('Cache ainda não encontrado', result)
            self.assertFalse(report.exists())
