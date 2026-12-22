"""R8.8.3 startup, recovery and visual resource coverage."""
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

    def test_battle_fps_from_first_launch(self):
        v = self.view
        v._launch_theme()
        v.start.assert_called_once_with(mode=68)
        v.app.settings['video_smooth'] = False
        v._launch_theme()
        v.start.assert_called_with(mode=64)

    def test_repair_only_battle_poses_and_reviewed_costumes(self):
        bank = cosmetics.sprite_bank
        for key in ('11000101','11000111','11001601'):
            slot = mock.Mock(kind='Luta',key=key)
            slot.name = 'model.swf'
            with mock.patch.object(atelier, 'render',return_value=(b'new',1,1)) as render:
                result = cosmetics.change(slot,b'old',None,
                        dict(theme=cosmetics.EXTENDED, automatic='auto', adaptive=True),None)
                render.assert_called_once_with(b'old',key,'Luta')
                self.assertEqual(result[0],b'new')
            self.assertNotEqual(cosmetics.revision("old",slot,None),"old")
            slot.kind = 'Vila'
            self.assertFalse(bank.native_battle(slot))
        for kind in ('Luta','Vila','Ficha'):
            slot = mock.Mock(kind=kind,key='10000101')
            self.assertTrue(bank.plan(slot))
            self.assertTrue(bank.revision(kind+slot.key))
            self.assertIsNone(bank.render(slot,b'unreviewed'))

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

    def test_rubi_encoding_retains_alpha_when_the_base_palette_loses_area(self):
        bank = cosmetics.sprite_bank
        pose = bank.frame("rubi-repouso", 7, True).resize((27,119),Image.Resampling.LANCZOS)
        low = bank.mass(wardrobe.picture(wardrobe.encode(pose,24)).convert("RGBA"))
        minimum = (low + bank.mass(pose)) / 2
        self.assertGreater(minimum,low)
        saved = wardrobe.picture(bank.encode_pose(pose,24,minimum)).convert("RGBA")
        self.assertEqual(saved.size,pose.size)
        self.assertGreaterEqual(bank.mass(saved),minimum)

    def test_rubi_village_mirrors_lateral_running_and_fits_native_bounds(self):
        bank = cosmetics.sprite_bank
        original = Image.new("RGBA",(48,96))
        original.paste("white",(4,6,44,93))
        art = Image.new("RGBA",(22,82),"red")
        with mock.patch.object(bank,"frame",return_value=art) as frame:
            for sheet,index,mirror,expected in (
                ("rubi-vila",7,True,False),
                ("rubi-vila",12,False,True),
                ("rubi-vila",9,False,False),
                ("rubi-repouso",7,True,True),
            ):
                result = bank.rubi_village_pose((sheet,index,mirror),original)
                frame.assert_called_with(sheet,index,expected)
                self.assertEqual(result.getbbox(),original.getbbox())

    def test_overload_reduces_video_without_relaunching_client(self):
        v = self.view
        self.assertTrue(v._recover_theme(9,1604,1.))
        v.root.after.assert_called_once_with(800,v.resized,1600)
        self.assertTrue(v._recover_theme(9,1600,5.))
        self.assertFalse(v._recover_theme(9,0,9.))
        v.app.game_launcher.launch.assert_not_called()
        v.app.playing_original = True
        self.assertFalse(v._recover_theme(5,1604,45.))

    def test_recovery_waits_for_foreground_and_preserves_theme(self):
        v = self.view
        v.launch_job = None
        v.recoveries = [1., 5.]
        self.assertFalse(v._recover_theme(5, 0, 10.))
        v._retry_when_visible(True, 39.)
        v._retry_when_visible(False, 42.)
        v.start.assert_not_called()
        v._retry_when_visible(True, 43.)
        v._retry_when_visible(True, 44.)
        v.start.assert_called_once_with(mode=0)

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
