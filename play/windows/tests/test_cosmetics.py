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

class WinterTest(TestCase):
    def test_winter_tiles_by_id_and_dimensions(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            loc=root/'Natal/Mapas/10054'
            loc.mkdir(parents=True)
            key='b'*32+'.jpg'
            name='PT_NarutoAlpha6.00Build300/assets/scene/map/10054/ImgItem/'+key
            slot=fx.Slot(name,'Mapa','10054','data_2',0,0,b'')
            pack=fx.Pack(root)
            raw=jpg('red',95)
            def run():
                return fx.change(slot,raw,pack,{'map':w.WINTER},None)[0]
            with self.assertRaises(ValueError):
                run()
            (loc/key).write_bytes(jpg('blue',95))
            self.assertGreater(w.picture(run()).getpixel((80,100))[2],230)
            self.assertEqual(len(run()),len(raw))
            Image.new('RGB',(80,80),'blue').save(loc/key)
            with self.assertRaises(ValueError):
                run()

    def test_no_unrelated_scene_or_status(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'Arenas').mkdir()
            (root/'Arenas'/'Natal 30013 Neve.jpg').write_bytes(jpg('white',80))
            pack=fx.Pack(root)
            self.assertEqual(pack.scene('30013',fx.NATAL),'Natal 30013 Neve')
            self.assertEqual(pack.scene('3001',fx.NATAL),fx.SAME)
            prefix='PT_NarutoAlpha6.00Build300/assets/battle/'
            self.assertEqual(fx.classify(prefix+'effect/hphuifu.swf'),('Efeito','hphuifu'))
            self.assertEqual(fx.classify(prefix+'enchantment/50000055.jpg'),('Barreira','50000055'))
            for tail in ['effect/../main.swf','effect/BuffInfos.xml','enchantment/51.jpg','effect/../secret']:
                self.assertIsNone(fx.classify(prefix+tail))

    def test_preserves_motion_when_donor_is_a_hold(self):
        frames={1:b'a',2:b'b',3:b'c'}
        actions={'idle':[1,2,1],'other':[3]}
        mapping={1:4,2:5,3:8}
        self.assertEqual(w.moving_poses(frames,actions,{4:b'same',5:b'same',8:b'z'},mapping),{3:8})
        self.assertEqual(w.moving_poses(frames,actions,{4:b'd',5:b'e',8:b'z'},mapping),mapping)


class MapCompositionTest(TestCase):
    def test_complete_map_changes_together_and_partial_map_restores_previous_art(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            prefix = 'PT_NarutoAlpha6.00Build300/assets/scene/map/10054/'
            keys = ['ImgItem/'+'a'*32+'.jpg','ImgItem/'+'b'*32+'.jpg','sceneMap.jpg']
            layout = {prefix+keys[0]:(0,0,320,200,640,200),
                      prefix+keys[1]:(320,0,640,200,640,200)}
            base = jpg('red',92)
            # Build one edition from a single panorama, even when a supplied
            # pre-cut image exists for one tile and belongs to another edit.
            art = folder/'Natal'/'Panoramas'
            art.mkdir(parents=True)
            Image.new('RGB',(640,200),'blue').save(art/'10054.jpg')
            tiles = folder/'Natal'/'Mapas'/'10054'
            tiles.mkdir(parents=True)
            Image.new('RGB',(320,200),'green').save(tiles/('a'*32+'.jpg'))
            pack = fx.Pack(folder)
            slots = [fx.Slot(prefix+key,'Mapa','10054','f_%06x'%i,0,len(base),b'')
                     for i,key in enumerate(keys)]
            with mock.patch.object(fx.panorama,'layouts',return_value=layout), \
                 mock.patch.object(fx,'original',return_value=(base,base)) as original:
                from collections import Counter
                def plan(rows):
                    return fx.plan_maps(folder,rows,None,pack,{'map':w.WINTER},None,Counter(),[])[0]

                self.assertEqual(plan(slots[:1]),[])
                edited = plan(slots)
                self.assertEqual(len(edited),3)
                self.assertTrue(all(w.picture(raw).getpixel((40,40))[2]>240 for _,_,_,raw in edited))
                previous = edited[0][-1]
                original.return_value = (previous,base)
                restored = plan(slots[:1])
                self.assertEqual(restored,[(slots[0],previous,base,base)])

                # A geometrically incompatible tile makes the whole group revert.
                original.side_effect = lambda db,path,slot: (previous,base) if slot!=slots[1] else (
                    jpg('white',80),jpg('white',80)+b'\0'*10)
                did = plan(slots)
                self.assertTrue(did)
                self.assertTrue(all(new==source for _,_,source,new in did))
