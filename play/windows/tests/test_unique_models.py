"""Exercise offline costume selection, using a single art directory."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from zipfile import ZipFile

from PIL import Image
from bno import automatic, cosmetics as fx, outfit, wardrobe
from test_cache_export import HOST, example
from test_motion import sample


class UniqueModels(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.art = self.root/'Arte'
        self.winter = self.art/'Natal'
        self.raw = sample()
        self.base,self.actions = wardrobe.sprites(self.raw)
        self.name = 'PT_NarutoAlpha6.00Build300/assets/battle/role/left/19000301.swf'
        self.slot = fx.Slot(self.name,'Luta','19000301','f_000007',0,len(self.raw),sha256(self.raw).digest())
        self.label = 'Luta-19000301'
        self.filename = self.label+'-'+self.slot.digest.hex()+'.zip'
        self.coat = {k:wardrobe.encode(Image.new('RGBA',(45,65),c))
                     for k,c in ((8,'cyan'),(2,'purple'))}

    def archive(self,path,frames,signature=None):
        path.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(path,'w') as z:
            z.writestr('acoes.json',json.dumps(self.actions))
            z.writestr('timeline.sha256',signature or outfit.signature(self.raw))
            for key,png in frames.items():
                z.writestr(str(key)+'.png',png)
        return path

    def select(self):
        options = dict(theme=fx.EXTENDED,adaptive=True,resident_art=True,automatic='test')
        with mock.patch.object(fx.atelier,'render',side_effect=AssertionError('second coat')):
            result = fx.change(self.slot,self.raw,fx.Pack(self.art),options,None)
        return wardrobe.sprites(result[0])[0],options['costume_source'][self.name]

    def test_partial_cycle_and_different_timeline_are_skipped_as_a_whole(self):
        self.archive(self.winter/'Elenco'/self.filename,{**self.coat,2:self.base[2]})
        self.archive(self.winter/'Movimento'/self.filename,self.coat,'0'*64)
        self.archive(self.winter/'Variantes'/self.filename,self.coat)
        self.assertEqual(self.select(),(self.coat,'Variantes'))

    def test_same_basename_and_revision_changes_with_the_secondary_folder(self):
        self.archive(self.winter/'Elenco'/self.filename,{**self.coat,8:self.base[8]})
        before = fx.revision('v',self.slot,fx.Pack(self.art))
        self.archive(self.winter/'Acabamento'/self.filename,self.coat)
        self.assertNotEqual(before,fx.revision('v',self.slot,fx.Pack(self.art)))
        self.assertEqual(self.select(),(self.coat,'Acabamento'))

    def test_matching_styled_archive_does_not_get_repainted(self):
        self.archive(self.winter/'Variantes'/self.filename,self.base)
        self.archive(self.winter/'Acabamento'/self.filename,self.coat)
        self.assertEqual(self.select(),(self.base,'Variantes'))

    def test_aliases_for_a_pose_are_invalid(self):
        path = self.archive(self.winter/'Elenco'/self.filename,{**self.coat,'02':self.base[2]})
        with self.assertRaises(ValueError):
            fx.model(path,self.raw)

    def test_canonical_edition_wins_without_mixing_groups(self):
        self.archive(self.root/'outra'/'Natal'/'Elenco'/self.filename,self.coat)
        self.archive(self.art/'Natal'/'Acabamento'/self.filename,self.coat)
        self.assertEqual(self.select(),(self.coat,'Acabamento'))

    def test_complete_costume_beats_palette_only_archive(self):
        self.archive(self.winter/'Modelos'/(self.label+'.zip'),self.coat)
        self.archive(self.winter/'Acabamento'/self.filename,self.base)
        self.assertEqual(self.select(),(self.coat,'Modelos'))

    def test_removing_a_second_coat_counts_as_a_verified_zip_on_first_open(self):
        example(self.root,self.raw,url=HOST+self.name)
        folder,slots = fx.scan(self.root)[0]
        path = folder/slots[0].file
        archive = self.winter/'Variantes'/self.filename
        self.archive(archive,self.coat)
        with mock.patch.object(automatic,'user_data_dir',return_value=self.root), mock.patch.object(fx,'ensure_idle'):
            automatic.prepare(self.root,self.art,strict=True)
            self.assertNotEqual(path.read_bytes(),self.raw)
            self.archive(archive,self.base)
            report = automatic.prepare(self.root,self.art,strict=True)
            self.assertNotIn('restaurados',report)
            self.assertIn('1 já ativos',report)
            self.assertIn('Luta   1/1',(self.root/'visual-br.txt').read_text(encoding='utf-8'))
            self.assertEqual(wardrobe.sprites(path.read_bytes()),(self.base,self.actions))
            with mock.patch.object(fx,'change',side_effect=AssertionError('redundant processing')):
                self.assertEqual(report,automatic.prepare(self.root,self.art,strict=True))

    def test_reopen_preserves_one_result_and_restore_recovers_exact_bytes(self):
        example(self.root,self.raw,url=HOST+self.name)
        folder,slots = fx.scan(self.root)[0]
        self.assertEqual(len(slots),1)
        path = folder/slots[0].file
        with mock.patch.object(automatic,'user_data_dir',return_value=self.root), mock.patch.object(fx,'ensure_idle'):
            before = automatic.cache_stamp(self.root,art_root=self.art)
            self.archive(self.art/'Modelos'/(self.label+'.zip'),self.coat)
            self.assertNotEqual(before,automatic.cache_stamp(self.root,art_root=self.art))
            automatic.prepare(self.root,self.art,strict=True)
            self.assertEqual(wardrobe.sprites(path.read_bytes()),(self.coat,self.actions))
            with mock.patch.object(fx,'checked_write',side_effect=AssertionError('repeated write')):
                self.assertIn('1 já ativos',automatic.prepare(self.root,self.art,strict=True))
            # Simulate a clean copy being downloaded between game sessions.
            path.write_bytes(self.raw)
            automatic.prepare(self.root,self.art,strict=True)
            self.assertEqual(wardrobe.sprites(path.read_bytes()),(self.coat,self.actions))
            automatic.restore_for_play(self.root,self.art)
            self.assertEqual(path.read_bytes(),self.raw)
