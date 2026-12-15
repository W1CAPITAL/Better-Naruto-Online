from hashlib import sha256
from unittest import TestCase, mock
from PIL import Image
from bno import cosmetics as fx, interface_icons, wardrobe as w
import test_visual_r82 as base
from test_visual_r83 import indexed


class Persistence(TestCase):
    setUp=base.ContinuousTest.setUp
    install=base.ContinuousTest.install
    tick=base.ContinuousTest.tick

    def test_repeated_identical_download_before_first_render(self):
        body=self.file.read_bytes()
        self.tick()
        self.file.write_bytes(body)
        self.tick()
        self.assertEqual(self.session.written,1)

    def test_late_index_with_unchanged_file(self):
        index=self.folder/'index'
        table=index.read_bytes()
        index.write_bytes(table[:368]+bytes(len(table)-368))
        for _ in range(4):
            self.tick()
        self.assertEqual(self.session.written,0)
        index.write_bytes(table)
        self.tick()
        self.tick()
        self.assertEqual(self.session.written,1)

    def test_replay_uses_exact_media_and_never_skips_a_changed_revision(self):
        self.file.write_bytes(self.raw)  # A genuine JPEG can begin with a comment.
        self.tick()
        self.tick()
        expected=self.file.read_bytes()
        self.assertNotEqual(expected,self.raw)
        with mock.patch.object(self.cat,'render',side_effect=AssertionError):
            for _ in range(20):
                self.file.write_bytes(self.raw)
                self.tick()
                self.assertEqual(expected,self.file.read_bytes())
                self.tick()
        self.assertEqual(self.session.replays,20)
        self.assertLessEqual(self.session.bytes,16<<20)
        fresh=self.install(w.jpeg(Image.new('RGB',(80,80),'magenta'),5100))
        self.tick()
        self.assertEqual(self.file.read_bytes(),fresh)
        self.tick()
        self.assertNotEqual(self.file.read_bytes(),fresh)

    def test_source_identity_and_rgb_order(self):
        for rgb in ((181,35,30),(227,198,12),(43,80,165)):
            native=w.encode(Image.new('RGBA',(44,44),rgb+(255,)),size=4000)
            out=w.picture(interface_icons.makeover(native)).convert('RGBA')
            pixel=out.getpixel((23,23))
            self.assertEqual(sorted(range(3),key=rgb.__getitem__),sorted(range(3),key=pixel.__getitem__))

    def test_new_illustration_preserves_transparent_background(self):
        native=w.encode(Image.new('RGBA',(71,84),'red'),size=4096)
        cloth=Image.new('RGBA',(120,150))
        cloth.paste((75,30,20,255),(20,30,90,140))
        rendered=interface_icons.garment(native,w.encode(cloth))
        self.assertEqual(len(rendered),len(native))
        self.assertEqual(w.picture(rendered).convert('RGBA').getpixel((35,40)),(75,30,20,255))
        self.assertEqual(w.picture(rendered).convert('RGBA').getpixel((0,0))[3],0)

    def test_sheet_lookup_uses_timeline_and_exact_model(self):
        import json, zipfile
        from bno import atelier
        raw=indexed()
        new=atelier.render(raw,'13104401','Luta')[0]
        images,actions=w.sprites(new)
        directory=self.root/'Natal/Pranchas'
        directory.mkdir(parents=True)
        with zipfile.ZipFile(directory/('Luta-13104401-'+fx.outfit.signature(raw)+'.zip'),'w') as z:
            z.writestr('acoes.json',json.dumps(actions))
            z.writestr('timeline.sha256',fx.outfit.signature(raw))
            for k,data in images.items():
                z.writestr(str(k)+'.png',data)
        s=fx.Slot('hero','Luta','13104401','f_000007',0,len(raw),sha256(raw).digest())
        settings=dict(theme=w.EXTENDED,adaptive=True)
        result=fx.change(s,raw,fx.Pack(self.root),settings,None)
        self.assertEqual(result[0],new)
        self.assertIn('hero',settings['sheets'])

    def test_dialogue_preserves_neutral_tones_and_supports_real_portrait(self):
        from bno import winter_media
        image=Image.new('RGBA',(100,150))
        image.paste((92,92,92,255),(12,0,88,150))
        raw=w.encode(image,size=20000)
        out=w.picture(winter_media.tailored_panel(raw)).convert('RGBA')
        for y in range(95,150):
            red,green,blue,_=out.getpixel((48,y))
            self.assertEqual((red,red),(green,blue))
        folder=self.root/'Natal/Personagens'
        folder.mkdir(parents=True)
        image.paste((139,40,12,255),(12,0,88,150))
        image.save(folder/'10000101.png')
        slot=fx.Slot('speech','Diálogo','10000101','f_000007',0,len(raw),sha256(raw).digest())
        result=fx.change(slot,raw,fx.Pack(self.root),dict(theme=w.EXTENDED),None)
        self.assertEqual(w.picture(result[0]).convert('RGBA').getpixel((48,70)),(139,40,12,255))
