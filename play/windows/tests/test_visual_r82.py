from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import sqlite3
import struct
from PIL import Image
from bno import cosmetics as fx, live_art, wardrobe as w, panorama, outfit, motion
from test_cache_export import example, HOST
from test_motion import sample

PREFIX='PT_NarutoAlpha6.00Build300/assets/scene/map/10054/'
NAME=PREFIX+'ImgItem/'+'a'*32+'.jpg'


class ContinuousTest(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.db=self.root/'arte.sqlite3'
        self.raw=w.jpeg(Image.new('RGB',(80,80),'green'),5000)
        self.install(self.raw)
        self.session=live_art.Session(self.db)
        self.pack=fx.Pack(self.root)
        self.pack.layout[NAME]=(0,0,80,80,160,80)
        self.pack.panorama_groups.add(PREFIX)
        self.pack.panoramas['10054']=self.root/'map.png'
        Image.new('RGB',(160,80),'blue').save(self.pack.panoramas['10054'])
        self.cat=live_art.Catalogue(self.pack)
        db=sqlite3.connect(self.db)
        with db:
            db.execute('create table originals(k blob,applied blob,old blob,checksum blob,primary key(k,applied))')
            db.execute('create table prepared(k blob,digest blob,version text,primary key(k,digest))')
        db.close()

    def install(self,data):
        # Plain JPEG with a valid end marker, modelling a fresh download.
        data=data[:2]+data[2:].replace(b'\xff\xfe',b'\xff\xef',1)
        example(self.root,data,url=HOST+NAME)
        self.folder=self.root/'Browers/Cache/account@example.invalid/Cache'
        self.file=self.folder/'f_000007'
        return data

    def tick(self):
        self.session.tick(self.folder,self.cat)

    def test_two_stable_reads_refresh_and_restore(self):
        before=self.file.read_bytes()
        original={n:(self.folder/n).read_bytes() for n in ('index','data_1')}
        self.tick()
        self.assertEqual(self.file.read_bytes(),before)
        self.tick()
        self.assertEqual(self.session.written,1)
        self.assertGreater(w.picture(self.file.read_bytes()).getpixel((79,42))[2],240)
        self.tick()
        self.assertEqual(self.session.written,1)
        self.install(self.raw)
        self.tick()
        self.tick()
        self.assertEqual(self.session.written,2)
        self.assertEqual(original,{n:(self.folder/n).read_bytes() for n in original})
        fx.apply(self.folder,fx.scan(self.folder)[0][1],self.db,self.pack,{},restore=True)
        self.assertEqual(self.file.read_bytes(),before)

    def test_lock_retries_and_cancel(self):
        self.tick()
        with mock.patch.object(fx,'checked_write',side_effect=PermissionError):
            self.tick()
        self.assertEqual(self.session.written,0)
        self.tick()
        self.assertEqual(self.session.written,1)
        before=self.install(self.raw)
        self.session.close()
        self.tick()
        self.tick()
        self.assertEqual(self.file.read_bytes(),before)

    def test_replaced_before_second_read(self):
        self.tick()
        fresh=self.install(w.jpeg(Image.new('RGB',(80,80),'orange'),5000))
        self.tick()
        self.assertEqual(self.file.read_bytes(),fresh)
        self.assertEqual(self.session.written,0)
        self.tick()
        self.assertEqual(self.session.written,1)

    def test_never_write_shared_stream_or_stale_bytes(self):
        data=self.file.read_bytes()
        for file,off in [('data_1',0),('index',0),('f_000007',1)]:
            slot=fx.Slot(NAME,'Mapa','10054',file,off,len(data),sha256(data).digest())
            with self.assertRaises(ValueError):
                fx.checked_write(self.folder,slot,data,self.raw,whole=True)
        slot=fx.Slot(NAME,'Mapa','10054','f_000007',0,len(data),sha256(data).digest())
        with self.assertRaises(ValueError):
            fx.checked_write(self.folder,slot,bytes(len(data)),self.raw,whole=True)
        self.assertEqual(self.file.read_bytes(),data)

    def test_partial_without_overview_matches_complete_edge(self):
        self.pack.panoramas['10054']=self.root/'full.png'
        Image.new('RGB',(800,800),'blue').save(self.pack.panoramas['10054'])
        layout={NAME:(0,0,80,80,3000,3000),NAME.replace('a'*32,'b'*32):(80,0,160,80,3000,3000)}
        slots=fx.scan(self.folder)[0][1]
        from collections import Counter
        details=[]
        with mock.patch.object(panorama,'layouts',return_value=layout):
            db=sqlite3.connect(self.db)
            try:
                changes,_=fx.plan_maps(self.folder,slots,db,self.pack,dict(map=w.WINTER,
                    consistent_maps=True,progressive_maps=True,continuous_maps=True),'82',Counter(),details)
            finally:
                db.close()
        self.assertIn('faltam 1',details[0])
        self.assertIn('sem visão geral',details[0])
        self.assertGreater(w.picture(changes[0][3]).getpixel((79,40))[2],245)

    def test_native_angles_silhouette_only(self):
        def extra(attr):
            return sample(b'<layer><frame><element assetId="52" '+attr+b'="NaN"/></frame></layer>')
        with self.assertRaises(ValueError):
            motion.timeline(extra(b'rotation'))
        motion.timeline(extra(b'rotation'),bounds_only=True)
        with self.assertRaises(ValueError):
            motion.timeline(extra(b'scaleX'),bounds_only=True)

    def test_missing_direction_is_detected(self):
        frames,_=w.sprites(sample())
        movements={'idle_0':[8],'run_4':[2]}
        with self.assertRaisesRegex(ValueError,'figurino'):
            outfit.check_walk(frames,movements,{8:frames[2],2:frames[2]})
        outfit.check_walk(frames,movements,{8:frames[2],2:frames[8]})
