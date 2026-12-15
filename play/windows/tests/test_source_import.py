import hashlib
import json
import struct
import tempfile
import zipfile
from pathlib import Path
from unittest import TestCase, mock
from io import BytesIO

from PIL import Image

from bno import automatic, cosmetics, wardrobe, source_import
from central_br import recover_maps
from test_motion import sample
from test_cache_export import HOST, example


def mp3_fixture():
    header = bytes((0xff, 0xfb, 0x90, 0x64))
    frame = header + bytes(413)
    return frame * 12


class SourceImportTests(TestCase):
    def test_imports_only_recognized_media_and_builds_timeline_bound_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'sources.zip'
            raw = sample()
            portrait = wardrobe.encode(Image.new('RGBA', (176, 68), 'navy'))
            portrait45 = wardrobe.encode(Image.new('RGBA', (45, 45), 'purple'))
            map_buffer = BytesIO()
            Image.new('RGB', (64, 64), (40, 90, 130)).save(map_buffer, 'JPEG')
            map_id = 'a' * 32
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('assets/battle/role/left/10000101.swf', raw)
                z.writestr('assets/role/npc/scene/npcres/10000101_outdoor.swf', raw)
                z.writestr('assets/battle/role/head_176_68/10000101.png', portrait)
                z.writestr('assets/battle/role/head_45_45/10000102.png', portrait45)
                z.writestr('assets/sound/scene/SE/stage01.mp3', mp3_fixture())
                z.writestr('assets/sound/bgm/Combate 07.mp3', mp3_fixture())
                z.writestr(f'assets/scene/map/10055/ImgItem/{map_id}.jpg', map_buffer.getvalue())
                z.writestr('../outside.mp3', mp3_fixture())
                z.writestr('assets/battle/video/unknown.flv', b'not-a-validated-cutscene')

            result = source_import.import_archives([archive], root / 'Arte')

            pack = cosmetics.Pack(root / 'Arte')
            self.assertIn(('Luta', '10000101'), pack.models)
            self.assertIn(('Vila', '10000101'), pack.models)
            self.assertIn('stage01', pack.tracks)
            self.assertIn('Combate 07', pack.tracks)
            self.assertIn('10000101', pack.ossia)
            self.assertIn('10000102', pack.ossia)
            portrait_slot = cosmetics.Slot(
                'PT_NarutoAlpha6.00Build300/assets/battle/role/head_45_45/10000102.png',
                'Retrato', '10000102', 'f_000002', 0, len(portrait45), b''
            )
            self.assertIsNotNone(cosmetics.portrait_source(portrait_slot, pack))
            self.assertEqual(result['models']['imported'], 2)
            self.assertEqual(result['tracks']['imported'], 2)
            self.assertEqual(result['maps']['imported'], 1)
            self.assertTrue((root / 'Arte' / 'Natal' / 'Mapas' / '10055' / f'{map_id}.jpg').is_file())
            self.assertEqual(result['portraits']['imported'], 2)
            self.assertFalse((root / 'outside.mp3').exists())

            imported = cosmetics.model(pack.models['Luta', '10000101'], raw)
            target_frames, target_actions = wardrobe.sprites(raw)
            self.assertEqual(imported[1], target_actions)
            self.assertEqual(imported[0].keys(), target_frames.keys())

    def test_model_source_timeline_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'sources.zip'
            target = sample()
            donor = sample(b'<layer><frame index="3" length="8"><element assetId="52"/></frame></layer>')
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('assets/battle/role/left/10000101.swf', donor)

            source_import.import_archives([archive], root / 'Arte')
            pack = cosmetics.Pack(root / 'Arte')

            with self.assertRaisesRegex(ValueError, 'Duração incompatível|Intervalo incompatível'):
                cosmetics.model(pack.models['Luta', '10000101'], target)

    def test_import_does_not_overwrite_conflicting_existing_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arte = root / 'Arte'
            destination = arte / 'Modelos' / 'Luta-10000101.zip'
            destination.parent.mkdir(parents=True)
            destination.write_bytes(b'preserve-existing')
            archive = root / 'sources.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('assets/battle/role/left/10000101.swf', sample())

            result = source_import.import_archives([archive], arte)

            self.assertEqual(destination.read_bytes(), b'preserve-existing')
            self.assertEqual(result['models']['conflict'], 1)


class InstallableMapReviewTests(TestCase):
    def test_review_archive_exports_only_verified_recovered_tiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            review = root / 'review.zip'
            output = root / 'installable.zip'
            tile_id = 'a' * 32
            tile_path = f'PT_NarutoAlpha6.00Build300/assets/scene/map/10055/ImgItem/{tile_id}.jpg'
            image = Image.new('RGB', (64, 64), (30, 120, 90))
            capture = BytesIO()
            image.save(capture, 'PNG')
            metadata = {
                'MapInfo.map': struct.pack('>4I', 64, 64, 64, 64),
                '_scene_bg.cfg': b'validated-map-grid',
                'alphaMap.png': b'validated-alpha',
                'sceneMap.jpg': b'validated-overview',
                'captura.png': capture.getvalue(),
            }
            manifest = {
                'id': '10055',
                'tiles': [{
                    'path': tile_path, 'box': [0, 0, 64, 64],
                    'present': True, 'recovered': True,
                    'sha256': 'a' * 64, 'source': 'BNO-Scraper-Completo.zip'
                }],
                'files': {name: hashlib.sha256(data).hexdigest() for name, data in metadata.items()}
            }
            with zipfile.ZipFile(review, 'w') as z:
                z.writestr('10055/manifest.json', json.dumps(manifest))
                for name, data in metadata.items():
                    z.writestr('10055/' + name, data)
                z.writestr('verification.json', json.dumps([{'id': '10055'}]))

            with mock.patch.object(recover_maps, 'coordinates',
                                   return_value=((64, 64), {'assets/scene/map/10055/ImgItem/' + tile_id + '.jpg': (0, 0, 64, 64)})):
                result = recover_maps.export_installable_tiles(review, output)

            self.assertEqual(result['tiles'], 1)
            with zipfile.ZipFile(output) as z:
                name = f'Natal/Mapas/10055/{tile_id}.jpg'
                self.assertIn(name, z.namelist())
                with Image.open(BytesIO(z.read(name))) as restored:
                    self.assertEqual(restored.size, (64, 64))
                    self.assertEqual(restored.format, 'JPEG')
            arte = root / 'Arte'
            with mock.patch.object(recover_maps, 'coordinates',
                                   return_value=((64, 64), {'assets/scene/map/10055/ImgItem/' + tile_id + '.jpg': (0, 0, 64, 64)})):
                installed = recover_maps.install_review_tiles(review, arte)
                repeated = recover_maps.install_review_tiles(review, arte)
            self.assertEqual(installed['imported'], 1)
            self.assertEqual(repeated['unchanged'], 1)
            self.assertEqual(repeated['conflicts'], 0)

    def test_review_export_rejects_changed_capture_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            review = root / 'review.zip'
            output = root / 'installable.zip'
            metadata = {
                'MapInfo.map': struct.pack('>4I', 64, 64, 64, 64),
                '_scene_bg.cfg': b'grid',
                'alphaMap.png': b'alpha',
                'sceneMap.jpg': b'overview',
                'captura.png': b'changed',
            }
            hashes = {name: hashlib.sha256(data).hexdigest() for name, data in metadata.items()}
            hashes['captura.png'] = '0' * 64
            with zipfile.ZipFile(review, 'w') as z:
                z.writestr('10055/manifest.json', json.dumps({
                    'id': '10055', 'tiles': [], 'files': hashes
                }))
                for name, data in metadata.items():
                    z.writestr('10055/' + name, data)

            with self.assertRaisesRegex(ValueError, 'hash|integridade|alterado'):
                recover_maps.export_installable_tiles(review, output)

class MusicCoverageTests(TestCase):
    def test_auto_mapping_uses_manifest_and_exact_names_only(self):
        from types import SimpleNamespace
        pack = SimpleNamespace(
            tracks={'Combate 07': Path('combat.mp3'), 'stage05': Path('stage05.mp3'), 'random': Path('random.mp3')},
            track_manifest={'stage01': 'Combate 07', 'stage05': 'random'}
        )
        rows = [
            SimpleNamespace(kind='Música', key='stage01'),
            SimpleNamespace(kind='Música', key='stage05'),
            SimpleNamespace(kind='Música', key='ev26'),
        ]

        choices = automatic.track_choices(pack, rows)

        self.assertEqual(choices, {'stage01': 'Combate 07', 'stage05': 'random'})

    def test_track_revision_changes_when_source_audio_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'stage01.mp3'
            source.write_bytes(mp3_fixture())
            pack = cosmetics.Pack(root)
            pack.tracks['stage01'] = source
            slot = cosmetics.Slot('PT_NarutoAlpha6.00Build300/assets/sound/scene/SE/stage01.mp3',
                                  'Música', 'stage01', 'f_000001', 0, 5004, b'')
            first = cosmetics.revision('r8', slot, pack)
            source.write_bytes(mp3_fixture()[:-417])
            pack = cosmetics.Pack(root)
            pack.tracks['stage01'] = source
            second = cosmetics.revision('r8', slot, pack)

            self.assertNotEqual(first, second)

    def test_manual_village_and_ficha_swaps_replace_the_complete_actor_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'sources.zip'
            target = sample()
            frames, actions = wardrobe.sprites(target)
            donor_frames = {
                key: wardrobe.encode(Image.new('RGBA', (45, 65), 'green' if key == 8 else 'orange'))
                for key in frames
            }
            donor_raw, _, _ = wardrobe.paint(target, 0, (donor_frames, actions))
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('assets/role/npc/scene/npcres/10000102_outdoor.swf', donor_raw)
                z.writestr('assets/user/ninja/ninjaImg/10000102.swf', donor_raw)

            source_import.import_archives([archive], root / 'Arte')
            pack = cosmetics.Pack(root / 'Arte')
            donor = lambda kind, code, raw=None: cosmetics.model(pack.models[kind, code], raw)
            for kind in ('Vila', 'Ficha'):
                slot = cosmetics.Slot(
                    f'PT_NarutoAlpha6.00Build300/assets/{kind}/10000101.swf',
                    kind, '10000101', 'f_000001', 0, len(target), b''
                )
                result, changed, swapped = cosmetics.change(
                    slot, target, pack,
                    {'theme': 0, 'swaps': {'10000101': '10000102'}}, donor
                )
                self.assertGreater(changed, 0)
                self.assertGreater(swapped, 0)
                self.assertTrue(cosmetics.unchanged_logic(target, result))

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_manual_mode_rejects_narrow_body_replacement(self, idle):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = sample()
            example(root, body=target,
                    url=HOST + 'PT_NarutoAlpha6.00Build300/assets/battle/role/left/10000101.swf')
            folder, rows = cosmetics.scan(root)[0]
            frames, actions = wardrobe.sprites(target)
            narrow = frames.copy()
            narrow[8] = wardrobe.encode(Image.new('RGBA', (10, 65), 'red'))
            narrow[2] = wardrobe.encode(Image.new('RGBA', (10, 65), 'blue'))
            replacement, _, _ = wardrobe.paint(target, 0, (narrow, actions))
            with mock.patch.object(cosmetics, 'change', return_value=(replacement, 2, 2)):
                stats, _ = cosmetics.apply(
                    folder, rows, root / 'arte.sqlite3', cosmetics.Pack(root / 'Arte'),
                    {'theme': 1}
                )
            self.assertEqual(stats['Ignorados'], 1)
            self.assertEqual(cosmetics.read_slot(folder, rows[0]), target)

    def test_map_and_outfit_revisions_change_with_imported_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            map_path = root / 'Natal' / 'Mapas' / '10055' / ('a' * 32 + '.jpg')
            outfit_path = root / 'Natal' / 'Veste' / '13104402.png'
            map_path.parent.mkdir(parents=True)
            outfit_path.parent.mkdir(parents=True)
            map_path.write_bytes(b'map-source-one')
            outfit_path.write_bytes(b'outfit-source-one')
            pack = cosmetics.Pack(root)
            map_slot = cosmetics.Slot(
                'PT_NarutoAlpha6.00Build300/assets/scene/map/10055/ImgItem/' + ('a' * 32) + '.jpg',
                'Mapa', '10055', 'f_000003', 0, 14, b''
            )
            outfit_slot = cosmetics.Slot(
                'PT_NarutoAlpha6.00Build300/assets/fashion/13104402.png',
                'Veste', '13104402', 'f_000004', 0, 17, b''
            )
            map_before = cosmetics.revision('r8', map_slot, pack)
            outfit_before = cosmetics.revision('r8', outfit_slot, pack)
            map_path.write_bytes(b'map-source-two')
            outfit_path.write_bytes(b'outfit-source-two')
            map_after = cosmetics.revision('r8', map_slot, pack)
            outfit_after = cosmetics.revision('r8', outfit_slot, pack)

            self.assertNotEqual(map_before, map_after)
            self.assertNotEqual(outfit_before, outfit_after)
