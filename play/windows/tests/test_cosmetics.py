import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import zlib
from PIL import Image
from bno import cosmetics as fx
from bno import wardrobe as w
from test_cache_export import example, HOST


def jpg(color, quality):
    buf=io.BytesIO()
    Image.new('RGB',(320,200),color).save(buf,'JPEG',quality=quality)
    return buf.getvalue()


class StudioTest(TestCase):
    def test_only_art(self):
        prefix='PT_NarutoAlpha6.00Build300/assets/'
        for name in ('battle/role/left/11000201.swf','scene/map/10054/sceneMap.jpg',
                     'role/npc/scene/npcres/13100404_outdoor.swf','fashion/13100404.png',
                     'battle/role/head_45_45/13100404/1.png','sound/scene/SE/stage05.mp3'):
            self.assertIsNotNone(fx.classify(prefix+name))
        for name in ('../flash/UI.swf','battle/role/left/abc.swf','battle/SkillAction.xml',
                     'scene/map/123/MapInfo.map','sound/scene/SE/a/../b.mp3','login.cfg'):
            self.assertIsNone(fx.classify(prefix+name))

    def test_exact_compression(self):
        for n in range(90,200):
            b = w.fixed_stream(b'frame'*200,n)
            self.assertEqual(len(b),n)
            d = zlib.decompressobj()
            self.assertEqual(d.decompress(b),b'frame'*200)
            self.assertTrue(d.eof)
            self.assertFalse(d.unused_data)
        self.assertIsNone(w.fixed_stream(b'abc',1))

    def test_palette_has_identical_alpha(self):
        im=Image.new('P',(52,47),1)
        im.putpalette([0,0,0,80,80,130])
        im.info['transparency']=0
        im.putpixel((1,3),0)
        raw=w.encode(im)
        result=w.icon(raw,2)
        self.assertEqual(len(raw),len(result))
        a,b=(w.picture(v).convert('RGBA') for v in (raw,result))
        self.assertEqual(a.getchannel('A').tobytes(),b.getchannel('A').tobytes())
        self.assertNotEqual(a.tobytes(),b.tobytes())

    def test_pose_matching(self):
        self.assertEqual(w.correspondence({'idle':[5,6,7],'rare':[1]}, {'idle':[10,11]}),
                         {5:10,6:10,7:11})

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_original_restored_and_new_download_untouched(self,idle):
        with TemporaryDirectory() as t:
            root=Path(t)
            arenas=root/'Arenas'
            arenas.mkdir()
            (arenas/'Lua.jpg').write_bytes(jpg('blue',72))
            raw=jpg('red',90)
            url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/30013.jpg'
            example(root,body=raw,url=url)
            d,rows=fx.scan(root)[0]
            body=d/'f_000007'
            original_index=(d/'data_1').read_bytes()
            db=root/'backups'/'media.db'
            def go(restore=False):
                return fx.apply(d,fx.scan(d)[0][1],db,fx.Pack(root),{'arena':'Lua'},restore)[0]
            self.assertEqual(go()['Total'],1)
            blue=body.read_bytes()
            self.assertEqual(len(blue),len(raw))
            self.assertGreater(w.picture(blue).getpixel((4,4))[2],240)
            self.assertEqual(go()['Total'],0)
            self.assertEqual(go(True)['Total'],1)
            self.assertEqual(body.read_bytes(),raw)
            self.assertEqual(go()['Total'],1)
            changed=raw[:-4]+b'next'
            body.write_bytes(changed)
            self.assertEqual(go(True)['Total'],0)
            self.assertEqual(body.read_bytes(),changed)
            self.assertEqual((d/'data_1').read_bytes(),original_index)
            self.assertEqual((d.parent/'Cookies').read_bytes(),b'private content')
            self.assertNotIn(b'account@',db.read_bytes())
            with self.assertRaises(ValueError):
                fx.apply(d,rows,db,fx.Pack(root),{},True)

    def test_in_use_blocked(self):
        proc=mock.Mock(info={'name':'Naruto Online.exe'})
        with mock.patch.object(fx.psutil,'process_iter',return_value=[proc]):
            with self.assertRaises(ValueError):
                fx.ensure_idle()

    def test_fixed_mp3_slot(self):
        frame = b"\xff\xf3\x80\x70"+bytes(204)
        stream = frame*50
        for space in (7104,8209,12000):
            result = fx.music(stream,space)
            self.assertEqual(len(result),space)
            size = sum(x<<(7*(3-i)) for i,x in enumerate(result[6:10]))
            audio = result[size+10:]
            self.assertTrue(len(audio)>4096 and audio==frame*(len(audio)//len(frame)))

    def test_actor_override(self):
        source = fx.Slot('unused','Vila','12345678','f_000002',0,100,b'')
        with mock.patch.object(fx,'paint',return_value=(b'',1,0)) as paint:
            fx.change(source,b'item',None,{'theme':1,'tones':{'12345678':3}},None)
            paint.assert_called_once_with(b'item',3,None)
