import io
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import effect_atlas as fx


class EffectAtlasTest(unittest.TestCase):
    def sheet(self):
        im = Image.new('RGBA', (81, 79), (255, 0, 255, 2))
        for row in range(4):
            for col in range(4):
                x = round((col + .5) * im.width / 4)
                y = round((row + .5) * im.height / 4)
                im.paste((40 + 45 * col, 50 + 40 * row, 200, 245), (x-3,y-3,x+3,y+3))
        return im

    def test_split_preserves_order_and_transparency(self):
        rows = fx.split_atlas(self.sheet())
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(len(row) == 4 for row in rows))
        self.assertEqual({im.size for row in rows for im in row}, {(21, 20)})
        self.assertEqual(rows[2][1].getpixel((10,10)), (85,130,200,245))
        self.assertEqual(rows[0][0].getpixel((0,0)), (0,0,0,0))
        self.assertEqual(len({im.tobytes() for im in rows[0]}), 4)

    def test_blank_cells_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'vazio'):
            fx.split_atlas(Image.new('RGBA', (80,80)))

    def test_zip_is_compatible_with_sequence_format(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            paths=fx.write_sequences(self.sheet(),root)
            self.assertEqual(len(paths),4)
            for p in paths:
                with zipfile.ZipFile(p) as z:
                    self.assertEqual(set(z.namelist()), {'acoes.json','0.png','1.png','2.png','3.png'})
                    self.assertEqual(json.loads(z.read('acoes.json')), {'effect':[0,1,2,3]})
                    self.assertEqual(Image.open(io.BytesIO(z.read('0.png'))).mode,'RGBA')
