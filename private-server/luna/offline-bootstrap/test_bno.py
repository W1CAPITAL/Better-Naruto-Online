from concurrent.futures import ThreadPoolExecutor
import struct
import threading
import unittest
from urllib.request import urlopen
from pathlib import Path
from tempfile import TemporaryDirectory

from bno_media import Media, unpack
from run import load_resources, localize_swf, make_server


class ArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources = load_resources()
        cls.media = Media()
        cls.addClassCleanup(cls.media.close)

    def test_library_and_namespace(self):
        files = self.media.archive.namelist()
        self.assertEqual(len(set(files)),len(files))
        self.assertFalse(any(s.endswith(('.exe','.dll','.swf','.cmd','.py')) for s in files))
        self.assertIsNone(self.media.asset('/resource.cfg'))
        self.assertIsNone(self.media.asset('/assets/role/player/10000201.swf'))
        self.assertIsNone(self.media.asset('/assets/unknown.png'))
        self.assertIsNone(self.media.asset('/assets/../notices/LICENSE'))
        self.assertGreaterEqual(sum(s.endswith('.mp3') for s in files),58)
        self.assertFalse(any('/assets/scene/map/' in s for s in files))
        clips=[name for name in files if name.endswith('.flv')]
        self.assertGreaterEqual(len(clips),29)
        for clip in clips:
            self.assertTrue(self.media.asset(clip).startswith(b'FLV'))
        self.assertGreaterEqual(sum(s.startswith('/assets/fashion/') for s in files),19)

    def test_full_resolution_terrain_including_legacy_packs(self):
        for path in self.resources:
            if path.startswith('/assets/scene/map/'):
                self.assertIsNone(self.media.asset(path))
                self.assertIsNone(self.media.asset('/PT_NarutoAlpha6.00Build300'+path))

    def test_slow_region_download_does_not_block_local_terrain(self):
        import realm_content
        from unittest.mock import patch
        key='/assets/scene/map/10054/ImgItem/'+'0'*32+'.jpg'
        regions=realm_content.Regions({key:Path(__file__)},{'maps':{'10054':['test',1,1]}})
        started,release,finished=threading.Event(),threading.Event(),threading.Event()
        def download(region,file):
            started.set()
            release.wait(5)
            finished.set()
            return {'ImgItem/'+'0'*32+'.jpg':b'unused'}
        with patch.object(regions,'fetch_tiles',side_effect=download) as fetch:
            try:
                self.assertIsNone(regions.asset(key))
                self.assertTrue(started.wait(2))
                self.assertFalse(finished.is_set())
                self.assertIsNone(regions.asset(key))
            finally:
                release.set()
            self.assertTrue(finished.wait(2))
            self.assertIsNone(regions.asset(key))
            fetch.assert_called_once()

    def test_creator_images_and_arenas(self):
        import creator_dialog, native_fight
        from local_protocol import LocalProtocol
        with TemporaryDirectory() as temp:
            game=LocalProtocol(Path(temp)/'test.db')
            game.register({1:2,2:b'Teste',3:1})
            world=game.world_data()
            world.resources=self.resources
            with game.update_world() as (state,_):
                state.update(wardrobe_all=True,level=60)
            model=creator_dialog.model(game)
            entries=[s for group in model['options'].values() for s in group]
            self.assertEqual(len(entries),934)
            self.assertEqual(len(set(s['icon'] for s in entries)),183)
            files={s[k] for s in entries for k in ('icon','face')}
            files.update(i for row in model['clothes'] for i in row['icons'])
            for icon in files:
                self.assertTrue(Path(icon).read_bytes().startswith(b'\x89PNG'),icon)
            scenes=[native_fight.arena(world,s['scene'],1,k) for k,s in game.battles.catalog().items()]
            self.assertEqual(len(set(scenes)),12)
            self.assertEqual(native_fight.arena(world,2031001,1,2031),30104)
            self.assertNotIn(0,scenes)

    def test_arena_viewport_and_actor_palette(self):
        key='/assets/battle/scene/10035.jpg'
        data=self.media.asset(key)
        self.assertTrue(data.startswith(b'\xff\xd8'))
        # WPF emits a baseline JPEG. Read the SOF0 height and width.
        pos=data.index(b'\xff\xc0')
        self.assertEqual(struct.unpack_from('>HH',data,pos+5),(845,1330))
        self.assertIs(self.media.asset(key),data)
        checked=set()
        for actor in (11000251,19000301,11008561):
            for side in ('left','right'):
                key=f'/assets/battle/role/{side}/{actor}.swf'
                if key in self.resources and self.resources[key].is_file():
                    raw=localize_swf(self.resources[key].read_bytes())
                    self.assertEqual(self.media.sprites(key,raw),raw,key)
                    checked.add(actor)
        self.assertIn(19000301,checked)

    def test_sprites_and_timing(self):
        paths = [f'/assets/role/npc/scene/npcres/10000{i}01_outdoor.swf' for i in range(1,6)]
        paths.append('/assets/battle/role/left/10000201.swf')
        for path in paths:
            with self.subTest(path=path):
                if not self.resources[path].is_file():
                    self.skipTest('Instale as animações iniciais antes do teste')
                raw = localize_swf(self.resources[path].read_bytes())
                new = self.media.sprites(path,raw)
                before, after = unpack(raw),unpack(new)
                self.assertNotEqual(new,raw)
                self.assertEqual(len(before),len(after))
                self.assertEqual(before[0][1][8:],after[0][1][8:])
                for (t,a),(u,b) in zip(before[1:],after[1:]):
                    self.assertEqual(t,u)
                    if t==35:
                        self.assertEqual(a[:2],b[:2])
                        self.assertEqual(a[22:30],b[22:30])
                    else:
                        self.assertTrue(a==b)
                self.assertIs(self.media.sprites('/assets/battle/role/left/99999999.swf',raw),raw)

    def test_wrong_timeline_preserves_original(self):
        key='/assets/role/npc/scene/npcres/10000201_outdoor.swf'
        source=self.resources['/assets/role/npc/scene/npcres/10000301_outdoor.swf']
        if not source.is_file():
            self.skipTest('Falta a classe 3')
        raw = localize_swf(source.read_bytes())
        self.assertIs(self.media.sprites(key,raw),raw)

    def test_http_delivers_art_without_cdn(self):
        with make_server(self.resources,0,media=self.media) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def read(path):
                with urlopen(f'http://127.0.0.1:{server.server_port}'+path,timeout=10) as response:
                    data = response.read()
                    return response.getheader('Content-Type'),data
            try:
                import festival
                for old in (False,True):
                    state=dict(money=500,strength=300,luna_launcher_gift=old)
                    for activity in festival.TITLES:
                        for row in festival.rows(state,activity,123456):
                            self.assertEqual(len(row[-1]),4)
                            for item,count in row[-1]:
                                self.assertGreater(count,0)
                                mime,data=read(f'/assets/bag/item/{item}.png')
                                self.assertEqual(mime,'image/png',item)
                                self.assertTrue(data.startswith(b'\x89PNG'),item)
                paths = [s for s in self.resources if s.startswith(('/assets/scene/map/10057/ImgItem/','/assets/scene/map/10054/ImgItem/')) and s.endswith('.jpg')]
                self.assertEqual(len(paths),288)
                with ThreadPoolExecutor(max_workers=5) as pool:
                    tiles = list(pool.map(read,paths))
                self.assertTrue(all(mime=='image/jpeg' and data[:2]==b'\xff\xd8' for mime,data in tiles))
                for k,(_,data) in zip(paths,tiles):
                    self.assertTrue(data==self.resources[k].read_bytes(),k)
                mime,audio = read('/PT_NarutoAlpha6.00Build300/assets/sound/scene/SE/rpg00.mp3')
                self.assertEqual(mime,'audio/mpeg')
                self.assertGreater(len(audio),10000)
                mime,icon = read('/assets/fashion/13100101.png')
                self.assertEqual(mime,'image/png')
                self.assertEqual(struct.unpack('>II',icon[16:24]),(71,84))
                self.assertEqual(read('/assets/dungeon/dungeonImg/2001.png')[0],'image/png')
                self.assertIn(read('/assets/battle/scene/300313.jpg')[0],('image/jpeg','image/png'))
            finally:
                server.shutdown()
                thread.join(timeout=5)
