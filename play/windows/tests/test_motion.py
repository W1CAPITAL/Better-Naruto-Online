from pathlib import Path
import io
import struct
import unittest
import zipfile
from PIL import Image
from bno import cosmetics as fx, motion
from bno.wardrobe import encode, fixed_stream, sprites


def sample(extra=b""):
    def tag(t, payload):
        return struct.pack('<HI',t*64+63,len(payload))+payload
    buf = bytes(5)
    for tag_id,color in [(8,'red'),(2,'blue')]:
        png = encode(Image.new('RGBA',(45,65),color))
        buf += tag(35,struct.pack('<HI',tag_id,len(png))+png)
    buf += tag(76,b'\x02\x00\x08\x00Asset_52\x00\x02\x00Asset_53\x00')
    buf += tag(87,bytes(6)+b'<actions frameRate="24"><action name="C_idle"><layer>'
               b'<frame index="0" length="2"><element assetId="52" x="9"/></frame>'
               b'<frame index="2" length="5"><element assetId="53"/></frame>'
               b'</layer>'+extra+b'</action><asset id="52" x="-7" y="-32"/></actions>')
    buf += bytes(2)
    return b'CWS\x0a'+struct.pack('<I',8+len(buf))+fixed_stream(buf,1517)


class MotionTest(unittest.TestCase):
    def test_timing_and_public_asset_ids(self):
        fps,ids,clips = motion.timeline(sample())
        self.assertEqual(ids,{52:8,53:2})
        self.assertEqual(fps,24)
        length,positions = clips['C_idle']
        self.assertEqual(length,7)
        self.assertEqual(positions[0][:7],[0,2,52,9,0,-7,-32])
        self.assertEqual(positions[1][:3],[2,7,53])

    def test_external_shadow_does_not_duplicate_the_actor(self):
        raw = sample(b'<layer><frame index="0" length="8">'
                     b'<element assetId="52" extname="shadow.png"/></frame></layer>')
        _, _, clips = motion.timeline(raw)
        length, positions = clips['C_idle']
        self.assertEqual(length, 8)
        self.assertEqual([frame[2] for frame in positions], [52, 53])
        sequence = [encode(Image.new('RGBA',(45,65),'cyan'))]
        self.assertEqual(set(motion.transplant(raw, 'C_idle', sequence)), {8, 2})

    def project(self,name='52.png',size=(45,65)):
        buf, edited = io.BytesIO(),io.BytesIO()
        motion.export_project(buf,sample())
        with zipfile.ZipFile(buf) as z,zipfile.ZipFile(edited,'w') as dest:
            self.assertEqual(set(z.namelist()),{'52.png','53.png','poses.json'})
            dest.writestr('poses.json',z.read('poses.json'))
            dest.writestr(name,encode(Image.new('RGBA',size,'cyan')))
        return edited

    def test_round_trip_preserves_tags_and_unedited_image(self):
        raw = sample()
        updates = motion.read_project(self.project(),raw)
        self.assertEqual(set(updates),{8})
        new,changed,_ = motion.compose(raw,None,updates)
        self.assertEqual(changed,1)
        self.assertTrue(fx.unchanged_logic(raw,new))
        self.assertEqual(len(raw),len(new))
        self.assertEqual(sprites(raw)[0][2],sprites(new)[0][2])

    def test_rejects_other_files_sizes_and_versions(self):
        for name in ['../52.png','config.xml','999.png','00052.png']:
            with self.assertRaises(ValueError):
                motion.read_project(self.project(name),sample())
        with self.assertRaises(ValueError):
            motion.read_project(self.project(size=(46,65)),sample())
        with self.assertRaises(ValueError):
            motion.read_project(self.project(),b'CWS\x09'+sample()[4:])

    def test_rejects_motion_collapse(self):
        raw = sample()
        with self.assertRaisesRegex(ValueError,'congelaria'):
            motion.compose(raw,None,{8:sprites(raw)[0][2]})

    def test_retarget_changes_only_visual_tags(self):
        raw = sample()
        seq = [encode(Image.new('RGBA',(32,40),color)) for color in ('white','green','purple')]
        edits = motion.transplant(raw,'C_idle',seq)
        self.assertEqual(set(edits),{8,2})
        slot = fx.Slot('name','Luta','11000201','f_000001',0,len(raw),b'')
        job = {'edits':{'name':(fx.sha256(raw).digest(),edits)}}
        new,n,_ = fx.change(slot,raw,fx.Pack(Path('absent')),job,None)
        self.assertEqual(n,2)
        self.assertTrue(fx.unchanged_logic(raw,new))
        job['swaps'] = {slot.key:'11000202'}
        with self.assertRaises(ValueError):
            fx.change(slot,raw,fx.Pack(Path('absent')),job,None)

    def test_effect_edit_preserves_timeline_and_checks_base(self):
        raw = sample()
        slot = fx.Slot('effect/sample.swf','Efeito','sample','f_000001',0,len(raw),b'')
        updates = {8:encode(Image.new('RGBA',(45,65),'cyan'))}
        job = {'edits':{slot.name:(fx.sha256(raw).digest(),updates)}}
        new,n,_ = fx.change(slot,raw,fx.Pack(Path('absent')),job,None)
        self.assertEqual(n,1)
        self.assertEqual(len(raw),len(new))
        self.assertTrue(fx.unchanged_logic(raw,new))
        self.assertEqual(motion.timeline(raw),motion.timeline(new))
        self.assertEqual(sprites(raw)[0][2],sprites(new)[0][2])
        job['edits'][slot.name] = (b'wrong',updates)
        with self.assertRaisesRegex(ValueError,'efeito mudou'):
            fx.change(slot,raw,fx.Pack(Path('absent')),job,None)

    def test_effect_sequence_cannot_edit_shared_or_unrelated_frames(self):
        actions = {'hit':[1,2], 'aura':[2,3]}
        motion.validate_effect_edits(actions,'hit',{1:b'new'})
        for changes in ({2:b'new'},{3:b'new'},{}, {1:b'new',3:b'new'}):
            with self.assertRaises(ValueError):
                motion.validate_effect_edits(actions,'hit',changes)
        raw = sample()
        seq = [encode(Image.new('RGBA',(32,40),color)) for color in ('white','green','purple')]
        self.assertEqual(set(motion.effect_transplant(raw,'C_idle',seq)),{8,2})

    def test_future_model_with_fabric(self):
        raw = sample()
        src = motion.embroidery(raw,encode(Image.new('RGB',(40,40),'navy')))
        self.assertEqual(src[1],sprites(raw)[1])
        self.assertNotEqual(src[0][2],sprites(raw)[0][2])
