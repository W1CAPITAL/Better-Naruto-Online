import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import zipfile
from PIL import Image
import actor_atlas as atlas


def fixture(opaque=False):
    im = Image.new("RGBA", (40, 20), (12, 12, 12, 255 if opaque else 0))
    im.paste((100, 150, 200, 128), (5, 4, 9, 10))
    im.paste((10, 50, 200, 255), (25, 4, 29, 10))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    raw = buf.getvalue()
    spec = dict(source_sha256=atlas.digest(raw), label="local", canvas=[24, 24], anchor=[12, 18],
                frames=[dict(box=[0,0,20,20], anchor=[7,10], action="idle", layer="body"),
                        dict(box=[20,0,40,20], anchor=[27,10], action="water", layer="vfx")])
    return raw, spec


class ActorAtlasTest(TestCase):
    def test_pixels_anchors_and_layers(self):
        raw, spec = fixture()
        manifest, files = atlas.prepare(raw, spec)
        self.assertEqual(manifest["status"], "staged_unmapped")
        self.assertEqual(manifest["distinct_poses"], 2)
        self.assertEqual(list(files), ["body/idle/0000.png", "vfx/water/0001.png"])
        im = Image.open(io.BytesIO(files["body/idle/0000.png"]))
        self.assertEqual(im.size, (24,24))
        self.assertEqual(im.getbbox(), (10,12,14,18))
        self.assertEqual(im.getpixel((10,12)), (100,150,200,128))
        self.assertEqual(im.getpixel((0,0)), (0,0,0,0))
        self.assertEqual(manifest["frames"][0]["sha256"], atlas.digest(files["body/idle/0000.png"]))

    def test_bad_hash_and_opaque_sheet(self):
        raw, spec = fixture()
        spec["source_sha256"] = "wrong"
        with self.assertRaises(ValueError):
            atlas.prepare(raw, spec)
        raw, spec = fixture(opaque=True)
        with self.assertRaisesRegex(ValueError, "transparente"):
            atlas.prepare(raw, spec)

    def test_overlap_and_clipping_rejected(self):
        raw, spec = fixture()
        spec["frames"][1]["box"] = [19,0,40,20]
        with self.assertRaisesRegex(ValueError, "sobrepostos"):
            atlas.prepare(raw, spec)
        raw, spec = fixture()
        spec["anchor"] = [0,0]
        with self.assertRaisesRegex(ValueError, "cortaria"):
            atlas.prepare(raw, spec)

    def test_bundle_not_active_and_no_overwrite(self):
        raw, spec = fixture()
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"stage.zip"
            atlas.write_bundle(raw, spec, path)
            with zipfile.ZipFile(path) as z:
                self.assertEqual(set(z.namelist()), {"staging.json", "body/idle/0000.png", "vfx/water/0001.png"})
                self.assertIsNone(z.testzip())
            with self.assertRaises(FileExistsError):
                atlas.write_bundle(raw, spec, path)
