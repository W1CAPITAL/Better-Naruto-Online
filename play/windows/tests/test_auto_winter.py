"""R8.8.2 startup, recovery and visual resource coverage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from PIL import Image

from launcher import enable_visual_defaults
from bno import atelier, core, cosmetics, presentation, wardrobe


class AutomaticWinter(TestCase):
    def test_once_per_profile(self):
        with TemporaryDirectory() as tmp:
            store = core.SettingsStore(Path(tmp)/'settings.json')
            settings = dict(store.load(), auto_festival=False, embed_game=False,
                            auto_fullscreen=False, video_smooth=False, video_fps=45)
            enable_visual_defaults(settings)
            self.assertTrue(all(settings[k] for k in ('auto_festival','embed_game','auto_fullscreen','video_smooth')))
            self.assertEqual(settings['video_fps'],45)
            store.save(dict(settings,auto_festival=False))
            settings = store.load()
            enable_visual_defaults(settings)
            self.assertFalse(settings['auto_festival'])

    def setUp(self):
        self.view = v = presentation.Presentation.__new__(presentation.Presentation)
        v.full = True
        v.proc = None
        v.app = mock.Mock(settings={},playing_original=False)
        v.app.auto_festival.get.return_value = True
        v.root = v.app.root
        v.start = mock.Mock()
        v.metrics = mock.Mock()
        v.recoveries = []

    def test_cinema_contrast_and_battle_fps_from_first_launch(self):
        v = self.view
        v._launch_theme()
        v.start.assert_called_once_with(mode=1604)
        v.app.settings['video_smooth'] = False
        v._launch_theme()
        v.start.assert_called_with(mode=1600)

    def test_startup_guard(self):
        v = self.view
        v.app.playing_original = True
        v._launch_theme()
        v.app.playing_original = False
        v.app.auto_festival.get.return_value = False
        v._launch_theme()
        v.app.auto_festival.get.return_value = True
        v.proc = mock.Mock()
        v._launch_theme()
        v.proc = None
        v.full = False
        v._launch_theme()
        v.start.assert_not_called()

    def test_overload_reduces_video_without_relaunching_client(self):
        v = self.view
        self.assertTrue(v._recover_theme(9,1604,1.))
        v.root.after.assert_called_once_with(800,v.resized,1600)
        self.assertTrue(v._recover_theme(9,1600,5.))
        self.assertFalse(v._recover_theme(9,0,9.))
        v.app.game_launcher.launch.assert_not_called()
        v.app.playing_original = True
        self.assertFalse(v._recover_theme(5,1604,45.))

    def test_new_media_scope(self):
        prefix = 'PT_NarutoAlpha6.00Build300/assets/'
        for path,kind in [('loading/230.jpg','Evento'),('ninjaManual/backgrounds/9.png','Evento'),
                          ('dungeon/befall/8912/head.png','Evento'),('growUpStronger/6.png','Ícone'),
                          ('operatingActivity/core/bg_small_1.png','Ícone'),
                          ('role/npc/scene/npcres/70002_outdoor.swf','Vila')]:
            self.assertEqual(cosmetics.classify(prefix+path)[0],kind)
        for path in ['loading/page.swf','scene/map/10002/alphaMap.png','role/npc/scene/npcres/70099_outdoor.swf']:
            self.assertIsNone(cosmetics.classify(prefix+path))

    def test_props_keep_exact_alpha_and_size(self):
        for mode in ('RGBA','P'):
            src = Image.new(mode,(46,52),1 if mode=='P' else (135,105,90,182))
            if mode=='P':
                src.putpalette([0,0,0,170,190,180])
                src.info['transparency']=0
            src.putpixel((0,0),0)
            data = wardrobe.encode(src,size=1100)
            changed = atelier.dye(data,'60001',True)
            self.assertEqual(len(changed),len(data))
            out = wardrobe.picture(changed).convert('RGBA')
            self.assertNotEqual(out.tobytes(),src.convert('RGBA').tobytes())
            self.assertEqual(out.getchannel('A').tobytes(),src.convert('RGBA').getchannel('A').tobytes())

    def test_non_cloth_lighting_keeps_sprite_and_timeline(self):
        from test_motion import sample
        raw = sample()
        out,_,_ = atelier.render(raw,'91000113','Missão')
        self.assertEqual(len(out),len(raw))
        self.assertNotEqual(out,raw)
        self.assertTrue(cosmetics.unchanged_logic(raw,out))
        before,seq = wardrobe.sprites(raw)
        after,events = wardrobe.sprites(out)
        self.assertEqual(seq,events)
        for key in before:
            a,b = (wardrobe.picture(frames[key]).convert('RGBA') for frames in (before,after))
            self.assertEqual(a.size,b.size)
            self.assertEqual(a.getchannel('A').tobytes(),b.getchannel('A').tobytes())
