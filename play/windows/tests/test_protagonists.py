import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PIL import Image

from bno import automatic, cosmetics, elemental, motion, protagonists as pt, wardrobe
from test_cache_export import HOST, example
from test_motion import sample


def actor(hero, repeated=False):
    a,b=pt.SIGNS[hero]
    data=sample()
    body=wardrobe.inflate(data)
    pieces=[]
    for kind,start,pos,d in wardrobe.tags(body):
        if kind==87:
            xml=d[6:].decode()
            xml=xml.replace('C_idle',a).replace('index="0"', 'index="0" event="playSkillEffect"')
            ref='52' if repeated else '53'
            part=(f'<action name="{b}"><layer><frame index="0">'
                  f'<element assetId="{ref}"/></frame></layer></action>')
            d=d[:6]+xml.replace('</actions>',part+'</actions>').encode()
        if kind==35:
            dye={pt.WIND:'#e37983',pt.BLADE:'#322a3a',pt.STONE:'#e5cfdd'}[hero]
            im=Image.new('RGBA',(48,78),dye)
            im.putpixel((2,int.from_bytes(d[:2],'little')),(0,0,0,0))
            blob=wardrobe.encode(im)
            d=d[:2]+struct.pack('<I',len(blob))+blob
        pieces.extend([body[:start]] if not pieces else [])
        pieces.append(struct.pack('<HI',kind*64+63,len(d))+d)
    body=b''.join(pieces)
    return data[:4]+struct.pack('<I',len(body)+8)+wardrobe.fixed_stream(body,4600)


class ProtagonistsTest(unittest.TestCase):
    def test_each_battle_keeps_all_actions(self):
        for hero in pt.SIGNS:
            with self.subTest(hero=hero):
                raw=actor(hero)
                changed,_,n=pt.render(raw,'Luta',hero)
                self.assertEqual(n,2)
                self.assertEqual(motion.timeline(raw),motion.timeline(changed))
                self.assertTrue(cosmetics.unchanged_logic(raw,changed))
                self.assertEqual(len(raw),len(changed))
                self.assertEqual(pt.render(raw,'Luta',hero)[0],changed)

    def test_mismatched_character(self):
        with self.assertRaises(ValueError):
            pt.render(actor(pt.STONE),'Luta',pt.WIND)

    def test_exclusive_frames_only(self):
        for hero in pt.SIGNS:
            for repeated in (True,False):
                raw=actor(hero,repeated)
                _,ids,clips=motion.timeline(raw)
                marks=pt.cues(raw,hero,ids,clips)
                self.assertEqual(set(marks),{ids[53 if repeated else 52]})
        self.assertNotIn('SP_skill6',pt.CASTS[pt.STONE])
        self.assertNotIn('SP_skill_8',pt.CASTS[pt.WIND])
        self.assertNotIn('SP_skill9',pt.CASTS[pt.BLADE])

    def test_no_skin_or_background_tint(self):
        for hero in pt.SIGNS:
            for colour in ((245,197,156,255),(0,0,0,0),(54,45,61,0)):
                im=Image.new('RGBA',(64,90),colour)
                self.assertEqual(pt.tailor(im,hero).tobytes(),im.tobytes())

    def test_wrong_release_and_forged_gradient_fail(self):
        for key in elemental.SOURCES:
            with self.assertRaises(ValueError):
                elemental.render(sample(),key)
        self.assertFalse(elemental.same_stone(elemental.OLD,elemental.NEW))
        self.assertFalse(cosmetics.unchanged_logic(sample(),sample(b'<layer/>')))

    def test_palette_indices_and_alpha(self):
        prefix=struct.pack('<HBHHB',14,3,4,1,1)
        table=bytes([0,0,0,0,125,140,171,177])
        indices=bytes([1,0,1,0])
        for name in (elemental.WIND,elemental.WHIRL):
            out=elemental.palette(prefix+zlib.compress(table+indices),name)
            data=zlib.decompress(out[8:])
            self.assertEqual(out[:8],prefix)
            self.assertEqual(data[8:],indices)
            self.assertEqual(data[3::4],(table+indices)[3::4])
            self.assertNotEqual(data[:8],table)
        with self.assertRaises(ValueError):
            elemental.palette(prefix+zlib.compress(table),elemental.WIND)

    def test_region_and_scope(self):
        key='PT_NarutoAlpha8.57Build303/assets/battle/role/left/10000301.swf'
        self.assertEqual(cosmetics.classify(key),('Luta',pt.WIND))
        self.assertIsNone(cosmetics.classify(key.replace('PT_','EN_')))
        self.assertFalse(cosmetics.main_resource(cosmetics.Slot(key,'Luta','11000301','',0,0,b'')))

    @patch('bno.cosmetics.ensure_idle')
    def test_standalone_first_seen_restore_and_manual_choice(self,idle):
        with TemporaryDirectory() as work:
            root=Path(work)
            pack=cosmetics.Pack(root/'Arte')
            backup=root/'arte.sqlite3'
            raw=actor(pt.STONE)
            with patch.object(automatic,'cache_locations',return_value=(root,)),patch.object(
                    automatic,'user_data_dir',return_value=root):
                def launch():
                    return automatic.prepare(None,root/'Arte')
                self.assertIn('Sem recursos',launch())
                example(root,body=raw,url=HOST+'PT_NarutoAlpha8.62Build301/assets/battle/role/left/10000501.swf')
                self.assertIn('1 aplicados',launch())
                self.assertIn('1 já ativos',launch())
                folder,slots=cosmetics.scan(root)[0]
                self.assertNotEqual(cosmetics.read_slot(folder,slots[0]),raw)
                cosmetics.apply(folder,slots,backup,pack,{},True)
                self.assertEqual((folder/'f_000007').read_bytes(),raw)
                with patch.object(cosmetics,'change',return_value=wardrobe.paint(raw,1)):
                    cosmetics.apply(folder,cosmetics.scan(root)[0][1],backup,pack,{'theme':1})
                manual=(folder/'f_000007').read_bytes()
                self.assertIn('0 aplicados',launch())
                self.assertEqual((folder/'f_000007').read_bytes(),manual)
