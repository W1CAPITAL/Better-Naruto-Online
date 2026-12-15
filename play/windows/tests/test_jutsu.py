import struct
import zlib
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from PIL import Image
from bno import cosmetics, wardrobe, jutsu


def sample(key=1,command=b'v1'):
    data=struct.pack('<HBHHB',key,3,3,2,1)+zlib.compress(bytes(16))
    body=(bytes(5)+struct.pack('<HI',36*64+63,len(data))+data+
          struct.pack('<H',82*64+len(command))+command+bytes(2))
    return b'CWS\x0a'+struct.pack('<I',len(body)+8)+wardrobe.fixed_stream(body,500)


def indexed_png():
    im=Image.new('P',(3,2),1)
    im.putpalette([0,0,0,100,50,200])
    im.info['transparency']=bytes([0,128])
    im.putpixel((0,0),0)
    return wardrobe.encode(im)


class BitmapTest(TestCase):
    def test_roundtrip(self):
        raw=sample()
        out,used,swaps=jutsu.rebuild(raw,({1:indexed_png()},{sha256(raw).hexdigest():[1]}))
        self.assertEqual((used,swaps,len(out)),(1,1,len(raw)))
        self.assertTrue(cosmetics.unchanged_logic(raw,out))
        self.assertFalse(cosmetics.unchanged_logic(sample(key=2),out))
        self.assertFalse(cosmetics.unchanged_logic(sample(command=b'v2'),out))
        data=next(wardrobe.tags(wardrobe.inflate(out)))[3]
        self.assertEqual(zlib.decompress(data[8:]),bytes([0,0,0,0,50,25,100,128,0,1,1,0,1,1,1,0]))

    def test_mismatch_is_rejected(self):
        raw=sample()
        for digest,idx,png in [('old',1,indexed_png()),(sha256(raw).hexdigest(),2,indexed_png()),
                (sha256(raw).hexdigest(),1,wardrobe.encode(Image.new('P',(4,2),1)))]:
            with self.assertRaises(ValueError):
                jutsu.rebuild(raw,({idx:png},{digest:[idx]}))

    def test_revision_changes_only_with_the_selected_art(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            path=root/'Natal/Jutsus/splash.zip'
            path.parent.mkdir(parents=True)
            path.write_bytes(b'phase-1')
            slot=cosmetics.Slot('file','Efeito','splash','data',0,400,b'')
            rev=lambda:cosmetics.revision('1',slot,cosmetics.Pack(root))
            old=rev()
            (path.parent/'other.zip').write_bytes(b'other')
            self.assertEqual(rev(),old)
            path.write_bytes(b'phase-2')
            self.assertNotEqual(rev(),old)

    def test_video_bound_to_one_br_asset(self):
        prefix='PT_NarutoAlpha8.96Build300/assets/battle/video/'
        key='PeienTD_dibaotianxing'
        self.assertEqual(cosmetics.classify(prefix+key+'.flv'),('Cena',key))
        for path in (prefix+'intro.flv', prefix+key+'.mp4', (prefix+key+'.flv').replace('PT_', 'EN_')):
            self.assertIsNone(cosmetics.classify(path))
        with TemporaryDirectory() as temp:
            root=Path(temp)
            p=root/'Natal/Cenas'/(key+'.flv')
            p.parent.mkdir(parents=True)
            p.write_bytes(b'FLV')
            slot=cosmetics.Slot(prefix+p.name,'Cena',key,'data',0,3,b'')
            pack=cosmetics.Pack(root)
            self.assertIsNone(cosmetics.change(slot,b'FLV',pack,{},None))
            with self.assertRaises(ValueError):
                cosmetics.change(slot,b'FLV',pack,{'effects':True},None)
