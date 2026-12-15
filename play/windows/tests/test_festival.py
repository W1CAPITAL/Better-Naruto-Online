import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from PIL import Image
from bno import automatic, cosmetics, festival, panorama, wardrobe
from bno.core import SettingsStore
from test_cache_export import example, HOST
from test_cosmetics import jpg


class FestivalTests(TestCase):
    def test_defaults_and_opt_out(self):
        with TemporaryDirectory() as tmp:
            store = SettingsStore(Path(tmp)/'settings.json')
            self.assertTrue(store.load()['auto_festival'])
            store.save({'auto_festival':False})
            self.assertFalse(store.load()['auto_festival'])

    def test_different_pose_banks(self):
        self.assertEqual(festival.sequence('Vila','idle_4',8),[4])
        self.assertEqual(festival.sequence('Vila','idle_2',8),[0])
        self.assertIn(3,festival.sequence('Luta','A_1hit',8))
        self.assertIn(10,festival.sequence('Luta','A_2hit',12))
        self.assertIn(6,festival.sequence('Luta','SP_skill22_1',12))
        self.assertEqual(festival.sequence('Luta','D_HPSite',8),[])
        self.assertEqual(festival.sequence('Luta','C_dead',2),[])

    def test_grid_reject_incomplete_or_conflicting_info(self):
        header=struct.pack('>IIII',384,256,256,256)
        def tile(x,char):
            return b'\x04\x00\x04'+bytes([x])+b'\x06\x81\x01assets/scene/map/123/ImgItem/'+char*32+b'.jpg'
        a,b=tile(0,b'a'),tile(1,b'b')
        for data in (a,b,a+a,a+tile(1,b'a'),a+tile(0,b'b'),a+tile(2,b'b')):
            self.assertFalse(panorama.rectangles('123',header,data))
        self.assertFalse(panorama.rectangles('124',header,a+b))
        boxes=panorama.rectangles('123',header,b+a)
        self.assertEqual(boxes['ImgItem/'+'b'*32+'.jpg'],(256,0,384,256,384,256))

    def test_grid_fit_and_size(self):
        im=Image.new('RGB',(640,200),'blue')
        im.paste('red',(0,0,320,200))
        raw=jpg('white',91)
        data=panorama.render(raw,im,(320,0,640,200,640,200))
        self.assertEqual(len(data),len(raw))
        self.assertGreater(wardrobe.picture(data).getpixel((15,25))[2],235)
        with self.assertRaises(ValueError):
            panorama.render(raw,im,(0,0,20,20,640,200))

    def test_advisory_skip_for_open_game(self):
        with mock.patch.object(automatic,'prepare',side_effect=ValueError('Feche o cliente')):
            self.assertIn('quando ele fechar',automatic.before_play('',''))

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_launch_restore_and_repeat(self,idle):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'Arte/Natal').mkdir(parents=True)
            (root/'Arte/Arenas').mkdir()
            (root/'Arte/Arenas/Natal 30013 Sala.jpg').write_bytes(jpg('blue',80))
            raw=jpg('red',90)
            example(root,body=raw,url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/30013.jpg')
            with mock.patch.object(automatic,'cache_locations',return_value=(root,)),mock.patch.object(automatic,'user_data_dir',return_value=root):
                progress=[]
                go=lambda:automatic.prepare('',root/'Arte',progress=lambda *state:progress.append(state))
                self.assertIn('1 aplicados',go())
                self.assertIn((1,1,'Gravando e conferindo · perfil 1/1'),progress)
                with mock.patch.object(cosmetics,'change',side_effect=AssertionError('duplicate edit')):
                    self.assertIn('1 já ativos',go())
                d,rows=cosmetics.scan(root)[0]
                self.assertNotEqual((d/'f_000007').read_bytes(),raw)
                cosmetics.apply(d,rows,root/'arte.sqlite3',cosmetics.Pack(root/'Arte'),{},True)
                self.assertEqual((d/'f_000007').read_bytes(),raw)
                self.assertIn('1 aplicados',go())

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_autofestival_uses_discovered_profile_after_first_visit(self,idle):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            roaming=root/'Roaming'
            client=root/'Cliente'
            (roaming/'Naruto Online/Browers/Cache').mkdir(parents=True)
            art=root/'Arte'
            (art/'Natal').mkdir(parents=True)
            (art/'Arenas').mkdir()
            (art/'Arenas/Natal 30013 Sala.jpg').write_bytes(jpg('blue',80))
            raw=jpg('red',90)
            url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/30013.jpg'
            with mock.patch('bno.cache_export.appdata_locations',return_value=[roaming]),mock.patch.object(
                    automatic,'user_data_dir',return_value=root):
                self.assertIn('Cache ainda não encontrado',automatic.before_play(client,art))
                example(client,body=raw,url=url)
                folder,slots=cosmetics.scan(client)[0]
                self.assertIn('1 aplicados',automatic.before_play(client,art))
                self.assertGreater(wardrobe.picture((folder/'f_000007').read_bytes()).getpixel((4,4))[2],230)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_map_read_uses_locked_index_handle(self,idle):
        # Windows refuses a second open while CreateFileW holds a share=0 handle.
        # Emulate the same rule on POSIX and also take the real lock on Windows.
        from contextlib import contextmanager
        import io
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            url=HOST+'PT_NarutoAlpha6.00Build300/assets/scene/map/10054/sceneMap.jpg'
            example(root,body=jpg('red',90),url=url)
            (root/'Arte/Natal').mkdir(parents=True)
            folder,rows=cosmetics.scan(root)[0]
            index=folder/'index'
            base_open=io.open
            base_exclusive=cosmetics.exclusive
            lock_active=False

            @contextmanager
            def exclusive(path,write=False):
                nonlocal lock_active
                with base_exclusive(path,write) as stream:
                    lock_active=path==index
                    try:
                        yield stream
                    finally:
                        lock_active=False

            def deny_second_open(path,*args,**kwargs):
                if lock_active and path==index:
                    raise PermissionError('test emulates Windows share=0')
                return base_open(path,*args,**kwargs)

            with mock.patch.object(cosmetics,'exclusive',exclusive),mock.patch('io.open',deny_second_open):
                stats,_=cosmetics.apply(folder,rows,root/'arte.db',cosmetics.Pack(root/'Arte'),
                                        {'map':wardrobe.WINTER,'automatic':'test'})
            self.assertEqual(stats['Mapas sem conjunto completo'],1)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_failure_keeps_winerror_and_omits_local_paths(self,idle):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            error=PermissionError(13,'private folder','account@example.invalid')
            error.winerror=32
            slots=[(root,[])]
            with mock.patch.object(automatic,'cache_locations',return_value=(root,)),mock.patch.object(
                    cosmetics,'scan_locations',return_value=(slots,0)),mock.patch.object(
                    cosmetics,'apply',side_effect=error):
                result=automatic.prepare(root,root/'Arte')
            self.assertIn('Windows 32',result)
            self.assertNotIn('example.invalid',result)

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_open_original_restores_themes_without_clear(self,idle):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'Arte/Natal').mkdir(parents=True)
            (root/'Arte/Arenas').mkdir()
            (root/'Arte/Arenas/Natal 30013 Sala.jpg').write_bytes(jpg('blue',80))
            raw=jpg('red',90)
            example(root,body=raw,url=HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/30013.jpg')
            folder=cosmetics.scan(root)[0][0]
            with mock.patch.object(automatic,'user_data_dir',return_value=root),mock.patch.object(
                    automatic,'cache_locations',return_value=(folder,)):
                self.assertIn('1 aplicados',automatic.prepare(root,root/'Arte',strict=True))
                self.assertIn('1 recursos restaurados',automatic.restore_for_play(root,root/'Arte'))
            self.assertEqual((folder/'f_000007').read_bytes(),raw)
            self.assertEqual((folder.parent/'Cookies').read_bytes(),b'private content')
