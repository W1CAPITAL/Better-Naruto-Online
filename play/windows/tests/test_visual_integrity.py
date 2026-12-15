from unittest import TestCase
from PIL import Image, ImageDraw

from bno import motion, outfit, protagonists, wardrobe
from test_motion import sample


class VisualIntegrityTest(TestCase):
    def test_body_guard_rejects_a_narrow_replacement(self):
        raw = sample()
        frames, actions = wardrobe.sprites(raw)
        narrow = frames.copy()
        for key in (8, 2):
            narrow[key] = wardrobe.encode(Image.new('RGBA', (10, 65), 'red' if key == 8 else 'blue'))
        rendered, _, _ = wardrobe.paint(raw, 0, (narrow, actions))

        with self.assertRaisesRegex(ValueError, 'largura|proporção|silhueta'):
            outfit.check_body_bounds(raw, rendered, battle=True)

    def test_skill_cue_does_not_paint_a_coloured_outline(self):
        original = Image.new('RGBA', (64, 80), (0, 0, 0, 0))
        ImageDraw.Draw(original).rectangle((10, 5, 53, 74), fill=(30, 40, 50, 255))

        rendered = protagonists.charge(original, 'spark')

        self.assertEqual(rendered.getpixel((10, 20)), original.getpixel((10, 20)))
        self.assertNotEqual(rendered.tobytes(), original.tobytes())
