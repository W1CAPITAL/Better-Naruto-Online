from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from hashlib import sha256
import struct
from PIL import Image
from bno import atelier, cosmetics as fx, live_art, wardrobe as w, outfit
from test_motion import sample


def indexed():
    old=sample(charge=True)
    body=w.inflate(old)
    rows=[]
    cursor=0
    for tag,start,pos,row in w.tags(body):
        if tag!=35:
            continue
        img=w.picture(row[6:]).convert('RGBA')
        if row[0]==4:
            continue
        rgb=Image.new('P',img.size,1)
        rgb.putpalette([0,0,0,50+row[0]*4,42,66,251,206,175])
        rgb.info['transparency']=0
        rgb.paste(0,(0,0,6,10))
        rgb.paste(2,(20,10,30,18))
        png=w.encode(rgb)
        data=row[:2]+struct.pack('<I',len(png))+png
        rows.extend([body[cursor:start],struct.pack('<HI',35*64+63,len(data)),data])
        cursor=pos+len(row)
    body=b''.join(rows+[body[cursor:]])
    return old[:4]+struct.pack('<I',len(body)+8)+w.fixed_stream(body,3000)


class LocalWardrobeTest(TestCase):
    def test_unknown_digest_and_skill_charge(self):
        raw=indexed()
        new,n,_=atelier.render(raw,'13104401','Luta')
        self.assertEqual(len(raw),len(new))
        self.assertTrue(fx.unchanged_logic(raw,new))
        self.assertEqual(n,3)
        a,seq=w.sprites(raw)
        b,order=w.sprites(new)
        self.assertEqual(seq,order)
        self.assertEqual(a[4],b[4])
        for k in (8,2,3):
            one,two=[w.picture(x[k]).convert('RGBA') for x in (a,b)]
            self.assertNotEqual(one.tobytes(),two.tobytes())
            self.assertEqual(one.getchannel('A').tobytes(),two.getchannel('A').tobytes())
            self.assertEqual(one.getpixel((23,11)),two.getpixel((23,11)))
        outfit.check_body_bounds(raw,new,battle=True)

    def test_new_enemy_and_preview_in_live_catalogue(self):
        with TemporaryDirectory() as root:
            cat=live_art.Catalogue(fx.Pack(Path(root)))
            raw=indexed()
            for path in ('battle/role/right/19000301.swf','role/role_idle/13100701.swf'):
                name='PT_NarutoAlpha6.00Build300/assets/'+path
                self.assertIn(name,cat)
                s=fx.Slot(name,*fx.classify(name),'f_000007',0,len(raw),sha256(raw).digest())
                self.assertTrue(fx.unchanged_logic(raw,cat.render(s,raw)))
            self.assertNotIn('PT_NarutoAlpha6.00Build300/flash/hud/mainUI.swf',cat)

    def test_wrong_costume_timeline(self):
        raw=indexed()
        with self.assertRaises(ValueError):
            atelier.render(raw,'13104401','Luta',(w.sprites(raw)[0],{}))
