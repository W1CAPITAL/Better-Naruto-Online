from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from PIL import Image
from bno import cosmetics, interface_icons, wardrobe
from test_cache_export import example, HOST


PREFIX = 'PT_NarutoAlpha6.00Build300/'
ICON = PREFIX+'assets/skill/40/11000101.png'


class InterfaceIconTest(TestCase):
    def test_theme_preserves_alpha_and_changes_pixels(self):
        image = Image.new('RGBA',(40,40),(119,126,131,98))
        image.putpixel((1,1),(0,0,0,0))
        image.putpixel((38,38),(223,175,125,255))
        raw = wardrobe.encode(image,size=800)
        result = interface_icons.makeover(raw)
        output = wardrobe.picture(result).convert('RGBA')
        self.assertEqual(len(result),len(raw))
        self.assertEqual(output.size,image.size)
        self.assertEqual(output.getchannel('A').tobytes(),image.getchannel('A').tobytes())
        self.assertNotEqual(output.tobytes(),image.tobytes())

    def test_paths_keep_buttons_and_configs_out_of_png_handler(self):
        self.assertEqual(cosmetics.classify(ICON),('Ícone','skill/40/11000101.png'))
        self.assertIsNone(cosmetics.classify(ICON.replace('PT_','EN_',1)))
        self.assertIsNone(cosmetics.classify(PREFIX+'flash/hud/mainUI.swf'))
        self.assertIsNone(cosmetics.classify(PREFIX+'assets/user/ninja/propertyIcon/defConfig.xml'))
        guild_icon = PREFIX+'assets/guild/guild_tech/30/10000004.png'
        self.assertEqual(cosmetics.classify(guild_icon),('Ícone','guild/guild_tech/30/10000004.png'))

    @mock.patch('bno.cosmetics.ensure_idle')
    def test_automatic_cache_update_then_restore(self,idle):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            icon = Image.new('P',(40,40),1)
            icon.putpalette([0,0,0,80,80,130])
            icon.info['transparency'] = 0
            raw = wardrobe.encode(icon)
            example(root,body=raw,url=HOST+ICON)
            cache,slots = cosmetics.scan(root)[0]
            original_index = (cache/'index').read_bytes()
            pack = cosmetics.Pack(root)
            db = root/'backup'/'art.sqlite'
            settings = dict(theme=wardrobe.WINTER,automatic='test',mains_only=True)
            def apply(restore=False):
                return cosmetics.apply(cache,cosmetics.scan(cache)[0][1],db,pack,settings,restore)[0]
            self.assertEqual(apply()['Ícone'],1)
            self.assertNotEqual((cache/'f_000007').read_bytes(),raw)
            self.assertEqual(apply()['Em dia'],1)
            self.assertEqual(apply(restore=True)['Ícone'],1)
            self.assertEqual((cache/'f_000007').read_bytes(),raw)
            self.assertEqual((cache/'index').read_bytes(),original_index)


    def test_no_generated_gold_outline_or_event_badge(self):
        source = wardrobe.encode(Image.new('RGBA',(60,60),(72,120,190,255)),size=10000)
        result = interface_icons.makeover(source,'activityHub/background/1.png')
        before = wardrobe.picture(source).convert('RGBA')
        after = wardrobe.picture(result).convert('RGBA')
        self.assertEqual(before.getchannel('A').tobytes(),after.getchannel('A').tobytes())
        pixels = set(after.getdata())
        self.assertNotIn((251,199,102,255),pixels)
        self.assertNotIn((255,213,128,255),pixels)
        self.assertNotIn((255,247,213,255),pixels)
