from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from zipfile import ZipFile

from PIL import Image

from bno import automatic, cosmetics as fx, wardrobe as w, winter_media as media
from test_cache_export import HOST, example
from test_motion import sample

PREFIX = 'PT_NarutoAlpha6.00Build300/assets/'


class WinterMediaTest(TestCase):
    def test_automatic_accepts_complete_local_effect_zip(self):
        with TemporaryDirectory() as t:
            root = Path(t)
            directory = root/'Natal/Efeitos'
            directory.mkdir(parents=True)
            raw = sample()
            frames,actions = w.sprites(raw)
            expected = dict(frames)
            expected[8] = w.encode(Image.new('RGBA',(45,65),'green'))
            archive = directory/'local_test.zip'
            for image in (expected[8], w.encode(Image.new('RGBA',(46,65),'green'))):
                with ZipFile(archive,'w') as z:
                    z.writestr('acoes.json',json.dumps(actions))
                    z.writestr('8.png',image)
                    z.writestr('2.png',frames[2])
                pack = fx.Pack(root)
                slot = fx.Slot(PREFIX+'battle/effect/local_test.swf','Efeito','local_test',
                               'f_000001',0,len(raw),sha256(raw).digest())
                settings = dict(automatic='teste',effects=True,safe_visuals=True,theme=w.EXTENDED)
                if image==expected[8]:
                    result,_,_ = fx.change(slot,raw,pack,settings,None)
                    self.assertEqual(w.sprites(result),(expected,actions))
                    self.assertTrue(fx.unchanged_logic(raw,result))
                    self.assertEqual(len(result),len(raw))
                else:
                    with self.assertRaisesRegex(ValueError,'Dimensões incompatíveis'):
                        fx.change(slot,raw,pack,settings,None)

    def test_br_paths_are_separate(self):
        for path,kind in [('role/role_idle/13104202.swf','Provador'),
                          ('role/npc/scene/npcres/11000211_rpg.swf','Missão'),
                          ('newplot/dialog/10000101/03.png','Diálogo'),
                          ('dungeon/dungeonImg/20549999.png','Fase'),
                          ('cardPackage/bg/10009.png','Recrutamento'),
                          ('cardPackage/toolbar/time_up.png','Ícone'),
                          ('plot/plotimg/1071.jpg','Ilustração')]:
            self.assertEqual(fx.classify(PREFIX+path)[0],kind)
            self.assertIsNone(fx.classify(PREFIX.replace('PT_', 'EN_')+path))
        for path in ('role/role_idle/11000101.swf','cardPackage/bg/plugin.swf',
                     'newplot/dialog/10000101/../01.png','plot/plotimg/1071.flv'):
            self.assertIsNone(fx.classify(PREFIX+path))

    def test_compression_keeps_alpha_and_opaque_shape(self):
        art = Image.new('RGBA',(80,64),(80,40,105,255))
        for x in range(31):
            art.putpixel((x,1),(2,34,89,6*x))
        patched = media.fit_indexed(media.border(art),3500)
        after = w.picture(patched).convert('RGBA')
        self.assertEqual(len(patched),3500)
        self.assertEqual(after.getchannel('A').tobytes(),art.getchannel('A').tobytes())
        self.assertNotEqual(after.tobytes(),art.tobytes())

    def test_woven_palette_leaves_translucent_edges_intact(self):
        im=Image.new('P',(40,84),1)
        im.putpalette([255,0,0,30,35,76,70,80,90])
        im.info['transparency']=bytes([0,255,120])
        im.paste(2,(0,0,2,84))
        tile=w.encode(Image.new('RGB',(16,16),'turquoise'))
        out = media.compact(*media.palette_cloth(im,tile)).convert('RGBA')
        before = im.convert('RGBA')
        self.assertEqual(out.getpixel((0,40)),before.getpixel((0,40)))
        self.assertNotEqual(out.getpixel((15,40)),before.getpixel((15,40)))
        self.assertEqual(out.getchannel('A').tobytes(),before.getchannel('A').tobytes())

    def test_fitting_room_rejects_partial_costume(self):
        tile = w.encode(Image.new('RGB',(20,20),'cyan'))
        with self.assertRaisesRegex(ValueError,'poses incompletas'):
            media.actor(sample(),tile,'Provador')

    def test_animal_is_not_clothing(self):
        with TemporaryDirectory() as t:
            name=PREFIX+'battle/role/left/19000301.swf'
            slot=fx.Slot(name,*fx.classify(name),'f_000007',0,0,b'')
            self.assertIsNone(fx.change(slot,sample(),fx.Pack(Path(t)),
                                         dict(safe_visuals=True,theme=w.EXTENDED),None))

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_report_and_clean_restore(self,idle):
        with TemporaryDirectory() as t:
            root=Path(t)
            (root/'Arte/Natal').mkdir(parents=True)
            raw=w.encode(Image.new('RGBA',(128,96),'navy'),size=7000)
            example(root,body=raw,url=HOST+PREFIX+'cardPackage/bg/10009.png')
            with mock.patch.object(automatic,'user_data_dir',return_value=root),mock.patch.object(
                    automatic,'cache_locations',return_value=(root,)):
                self.assertIn('1 aplicados',automatic.prepare(root,root/'Arte'))
                report=(root/'visual-br.txt').read_text(encoding='utf-8')
                self.assertIn('Recrutamento   1/1',report)
                self.assertNotIn('account@',report)
                self.assertIn('1 já ativos',automatic.prepare(root,root/'Arte'))
                automatic.restore_for_play(root,root/'Arte')
                folder,rows=fx.scan(root)[0]
                self.assertEqual(fx.read_slot(folder,rows[0]),raw)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_automatic_restores_standalone_portrait_and_costume_thumbnail(self, idle):
        pairs = (
            ('battle/role/head_96_96/11000101.png','Retrato','11000101'),
            ('fashion/13104202.png','Veste','13104202'),
        )
        for name, kind, code in pairs:
            with self.subTest(kind=kind), TemporaryDirectory() as t:
                root = Path(t)
                art = root/'Arte/Natal'/kind
                art.mkdir(parents=True)
                (art/(code+'.png')).write_bytes(w.encode(Image.new('RGBA',(96,96),'purple')))
                if kind=='Retrato':
                    cast = art.parent/'Atores'
                    cast.mkdir()
                    (cast/(code+'.zip')).touch()
                raw = w.encode(Image.new('RGBA',(96,96),'navy'),size=7000)
                example(root,body=raw,url=HOST+PREFIX+name)
                folder,rows = fx.scan(root)[0]
                backup = root/'arte.sqlite3'
                pack = fx.Pack(root/'Arte')
                fx.apply(folder,rows,backup,pack,dict(automatic='old',theme=w.EXTENDED))
                folder,rows = fx.scan(root)[0]
                self.assertNotEqual(fx.read_slot(folder,rows[0]),raw)
                stats,_ = fx.apply(
                    folder,rows,backup,pack,dict(automatic='new',theme=w.EXTENDED,safe_visuals=True))
                self.assertEqual(stats['Restaurados pela preparação'],1)
                folder,rows = fx.scan(root)[0]
                self.assertEqual(fx.read_slot(folder,rows[0]),raw)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_native_icon_art_replaces_pixels_in_cache_and_updates_with_manifest(self, idle):
        with TemporaryDirectory() as t:
            root = Path(t)
            edition = root/'Arte/Natal/Edicao85'
            edition.mkdir(parents=True)
            name = PREFIX+'cardPackage/toolbar/time_up.png'
            raw = w.encode(Image.new('RGBA',(44,44),'navy'),size=7000)
            example(root,body=raw,url=HOST+name)
            settings = dict(automatic='visual',theme=w.EXTENDED,adaptive=True,safe_visuals=True)
            backup = root/'arte.sqlite3'
            for color in ('red','yellow'):
                art = Image.new('RGBA',(44,44))
                art.paste(color,(5,5,39,39))
                replacement = w.encode(art,size=len(raw))
                target = sha256(replacement).hexdigest()
                (edition/(target+'.png')).write_bytes(replacement)
                (edition/'imagens.json').write_text(
                    json.dumps({name:{sha256(raw).hexdigest():target}}),encoding='utf-8')
                folder,rows = fx.scan(root)[0]
                stats,_ = fx.apply(folder,rows,backup,fx.Pack(root/'Arte'),settings)
                self.assertEqual(stats['Verificado · Ícone'],1)
                folder,rows = fx.scan(root)[0]
                self.assertEqual(fx.read_slot(folder,rows[0]),replacement)
