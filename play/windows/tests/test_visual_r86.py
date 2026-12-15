from hashlib import sha256
from unittest import TestCase
from struct import pack
from PIL import Image
from bno import jutsu, wardrobe, cosmetics, panorama


class IllustratedAtlas(TestCase):
    def setUp(self):
        self.png = wardrobe.encode(Image.new('RGBA',(12,16),'red'))
        row = pack('<HI', 7,len(self.png))+self.png
        body = bytes(5)+pack('<HI',35*64+63,len(row))+row+pack('<HH',64,0)
        self.raw = b'CWS\x09'+pack('<I',8+len(body))+wardrobe.fixed_stream(body,2048)
        self.index = {sha256(self.raw).hexdigest():[7]}

    def test_keeps_events_size_and_identity(self):
        blue = wardrobe.encode(Image.new('RGBA',(12,16),'blue'))
        result,n,_ = jutsu.illustrated(self.raw,({7:blue},self.index))
        self.assertEqual(n,1)
        self.assertEqual(len(result),len(self.raw))
        self.assertTrue(cosmetics.unchanged_logic(self.raw,result))
        self.assertEqual(next(wardrobe.tags(wardrobe.inflate(result)))[-1][6:],blue)

    def test_cannot_erase_visible_frame(self):
        blank = wardrobe.encode(Image.new('RGBA',(12,16)))
        with self.assertRaises(ValueError):
            jutsu.illustrated(self.raw,({7:blank},self.index))

    def test_wrong_version_and_size_rejected(self):
        for src in [({7:self.png},{'0'*64:[7]}),({7:wardrobe.encode(Image.new('RGBA',(12,17),'red'))},self.index),({},self.index)]:
            with self.assertRaises(ValueError):
                jutsu.illustrated(self.raw,src)

    def test_wrong_grid_rejected(self):
        for key in ('10012','10015','30073','300169','10057','30034','30035'):
            self.assertIn(key,panorama.REVIEWED)
            self.assertFalse(panorama.local_grid('',key,{'x':[0,0,1,1,1,1]},set()))
