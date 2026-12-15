from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import struct
import zlib

from PIL import Image, ImageDraw
from bno import cosmetics as fx, panorama, elemental, wardrobe as w, festival, outfit, winter_media
from bno.campaign import Journey, Slots
from test_motion import sample


class BR81(TestCase):
    def test_chest_and_first_clear_are_durable_and_local(self):
        with TemporaryDirectory() as folder:
            store=Slots(Path(folder))
            with self.assertRaises(ValueError):
                store.commit(Journey.chest,0)
            for expected in (100000,0):
                store.commit(Journey.begin,0)
                for action in (0,0,3):
                    result=store.commit(Journey.act,action)
                self.assertEqual(result.coupons,expected)
            store.commit(Journey.chest,0)
            store=Slots(Path(folder))
            self.assertEqual(store.game.coupons,101000)
            with self.assertRaises(ValueError):
                store.commit(Journey.chest,0)
            store.commit(Journey.buy_with_coupons,0)
            self.assertEqual(store.game.coupons,41000)
            store.select(2)
            self.assertEqual(store.game.coupons,0)

    def test_map_sides_follow_resident_neighbours(self):
        grid={'a':(0,0,80,80,220,80),'b':(80,0,160,80,220,80),'c':(160,0,220,80,220,80)}
        edges=panorama.transitions(set(grid),{'a','b'},grid)
        self.assertEqual(edges['a'],(False,False,False,False))
        self.assertEqual(edges['b'],(False,True,False,False))
        raw=w.jpeg(Image.new('RGB',(80,80),'red'),5000)
        new=panorama.render(raw,Image.new('RGB',(220,80),'blue'),grid['b'],edges['b'])
        self.assertEqual(len(new),5000)
        self.assertGreater(w.picture(new).getpixel((79,40))[0],200)
        self.assertGreater(w.picture(new).getpixel((0,40))[2],200)
        self.assertFalse(any(panorama.transitions(set(grid),set(grid),grid)['b']))

    def test_audio_needs_match_of_source_and_replacement(self):
        title='PT_NarutoAlpha6.00Build300/assets/sound/scene/SE/title_mode2(2).mp3'
        self.assertEqual(fx.classify(title),('Música','title_mode2(2)'))
        data=(b'\xff\xfb\x90\x00'+bytes(413))*14
        raw=bytes(6500)
        slot=fx.Slot(title,*fx.classify(title),'f_000001',0,len(raw),sha256(raw).digest())
        with TemporaryDirectory() as folder:
            target=Path(folder)/'Natal/AudioBR'
            target.mkdir(parents=True)
            (target/(slot.key+'.mp3')).write_bytes(data)
            (target/'faixas.json').write_text(json.dumps({slot.key:dict(bytes=len(raw),sha256=slot.digest.hex(),audio=sha256(data).hexdigest())}))
            pack=fx.Pack(Path(folder))
            new=fx.change(slot,raw,pack,dict(automatic='v'),None)[0]
            self.assertEqual(len(new),len(raw))
            self.assertTrue(new.endswith(data))
            for broken in (b'a'+raw[1:],raw[:-1]):
                with self.assertRaises(ValueError):
                    fx.change(slot,broken,pack,dict(automatic='v'),None)
            (target/(slot.key+'.mp3')).write_bytes(data[:-1])
            with self.assertRaises(ValueError):
                fx.change(slot,raw,pack,dict(automatic='v'),None)

    def test_mixed_swf_preserves_records_and_opacity(self):
        pixels=bytes([0,0,0,0,120,70,32,11,255,45,25,20])*4
        row=struct.pack('<HBHH',19,5,3,4)+zlib.compress(pixels)
        encoded=elemental.texture(row)
        self.assertEqual(row[:7],encoded[:7])
        self.assertEqual(pixels[::4],zlib.decompress(encoded[7:])[::4])
        self.assertNotEqual(pixels,zlib.decompress(encoded[7:]))
        raw=sample()
        output,_,_=elemental.mixed(raw)
        self.assertTrue(fx.unchanged_logic(raw,output))
        self.assertEqual(len(raw),len(output))

    def test_face_and_transparency(self):
        src=Image.new('RGBA',(100,150))
        ImageDraw.Draw(src).rectangle((22,8,75,149),fill='#314655')
        raw=w.encode(src,size=10000)
        new=w.picture(winter_media.tailored_panel(raw)).convert('RGBA')
        self.assertEqual(src.getchannel('A').tobytes(),new.getchannel('A').tobytes())
        self.assertEqual(src.getpixel((52,22)),new.getpixel((52,22)))
        self.assertNotEqual(src.getpixel((52,122)),new.getpixel((52,122)))
        panel=festival.panel_actor(raw,w.encode(Image.new('RGBA',(48,130),'green')))
        self.assertEqual(len(panel),len(raw))
        self.assertEqual(w.picture(panel).convert('RGBA').getpixel((0,0))[3],0)

    def test_reject_hollow_body_even_when_bounds_are_unchanged(self):
        raw=sample()
        frames,actions=w.sprites(raw)
        im=Image.new('RGBA',(45,65))
        ImageDraw.Draw(im).rectangle((0,0,44,64),outline='white')
        frames[8]=w.encode(im)
        out=w.paint(raw,0,(frames,actions))[0]
        with self.assertRaisesRegex(ValueError,'silhueta'):
            outfit.check_body_bounds(raw,out,battle=True)

    def test_recovered_grid_cannot_leak_into_another_map(self):
        name='ImgItem/'+'a'*32+'.jpg'
        grid={name:[0,0,3000,3000,3000,3000]}
        self.assertIn('P/'+name,panorama.local_grid('P/','10054',grid,{'P/'+name}))
        self.assertFalse(panorama.local_grid('P/','10055',grid,{'P/'+name}))
        self.assertFalse(panorama.local_grid('P/','10054',grid,{'X/'+name}))
        grid[name][2]=2900
        self.assertFalse(panorama.local_grid('P/','10054',grid,{'P/'+name}))
