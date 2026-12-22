"""Verify local JPEG replacement with a partial BR grid and no screen overlay."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import os
from zipfile import ZipFile

from PIL import Image
from bno import automatic, cosmetics as fx, panorama, presentation, sprite_bank, wardrobe
from test_cache_export import example, HOST

PREFIX='PT_NarutoAlpha6.00Build300/assets/scene/map/10054/'


class ResidentArt(TestCase):
    def test_br_grids(self):
        for prefix,record in sprite_bank.BR_GRIDS.items():
            grid=panorama.expand_grid(prefix,record)
            self.assertEqual(len(grid),len(record[2]))
        self.assertEqual(len(sprite_bank.BR_GRIDS[PREFIX][2]),144)

    def test_automatic_preparation_restores_old_partial_map(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=wardrobe.jpeg(Image.new('RGB',(256,256),'green'),20000)
            name='ImgItem/'+sprite_bank.BR_GRIDS[PREFIX][2][25]+'.jpg'
            example(root,raw,url=HOST+PREFIX+name)
            folder,rows=fx.scan(root)[0]
            file=folder/rows[0].file
            path=root/'Arte/Natal/Panoramas'
            path.mkdir(parents=True)
            if os.environ.get('BNO_ART_RELEASE'):
                with ZipFile(os.environ['BNO_ART_RELEASE']) as pack:
                    for n in pack.namelist():
                        if n.startswith('Arte/Natal/Panoramas/10054.'):
                            (path/Path(n).name).write_bytes(pack.read(n))
                self.assertTrue(any(path.iterdir()))
            else:
                Image.new('RGB',(1000,1000),'purple').save(path/'10054.png')
            with (
                mock.patch.object(automatic,'user_data_dir',return_value=root),
                mock.patch.object(automatic,'cache_locations',return_value=(folder,)),
                mock.patch.object(fx,'ensure_idle'),
                mock.patch.object(panorama,'relight',side_effect=AssertionError),
            ):
                art=root/'Arte'
                legacy=dict(map=fx.WINTER,consistent_maps=True,resident_art=True,
                            progressive_maps=True,continuous_maps=True,automatic='legacy')
                fx.apply(folder,rows,root/'arte.sqlite3',fx.Pack(art),legacy)
                self.assertNotEqual(file.read_bytes(),raw)
                automatic.prepare(root,art,strict=True)
                self.assertEqual(file.read_bytes(),raw)
                with mock.patch.object(fx,'checked_write',side_effect=AssertionError):
                    automatic.prepare(root,art,strict=True)
                self.assertEqual(file.read_bytes(),raw)

    def test_unmapped_tile_gets_no_colour_substitute(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=wardrobe.jpeg(Image.new('RGB',(256,256),'green'),20000)
            example(root,raw,url=HOST+PREFIX+'ImgItem/'+'f'*32+'.jpg')
            folder,rows=fx.scan(root)[0]
            with mock.patch.object(automatic,'user_data_dir',return_value=root),mock.patch.object(fx,'ensure_idle'):
                self.assertIn('0 aplicados',automatic.prepare(root,root/'Arte',strict=True))
            self.assertEqual((folder/rows[0].file).read_bytes(),raw)

    def test_native_video_keeps_only_requested_filters(self):
        v=presentation.Presentation.__new__(presentation.Presentation)
        v.full=v.show_hud=True
        v.app=mock.Mock(playing_original=False)
        v.app.auto_festival.get.return_value=True
        v.root=v.keys=v.bar=v.fps=v.metrics=v.binary=v._bar=mock.Mock()
        v.rate=3
        v.proc=None
        with mock.patch.object(presentation.os,'name','nt'), \
                mock.patch.object(presentation.subprocess,'CREATE_NO_WINDOW',0,create=True), \
                mock.patch.object(presentation.subprocess,'Popen') as launch, \
                mock.patch.object(presentation.threading,'Thread'):
            v.start(0)
            launch.assert_not_called()
            for mode in (68,1604,32):
                v.proc=None
                v.start(mode)
                self.assertEqual(int(launch.call_args.args[0][3]),mode)
