"""Distribution checks using tiny generated fixtures, with no client or network."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools import package_windows as pack


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.app = self.root / "app.zip"
        self.media = self.root / "media.zip"
        self.out = self.root / "final.zip"
        with zipfile.ZipFile(self.app, "w") as z:
            for name in sorted(pack.LAUNCHER):
                z.writestr(name, b"MZ R8.8")
        self.art = {"Arte/Natal/Edicao85/a.png": b"image",
                    "Arte/Natal/Edicao85/pacote.json": json.dumps(
                        {"Edicao85/a.png": sha256(b"image").hexdigest()}).encode()}
        self.art.update(dict.fromkeys(pack.PANELS, b"panel"))

    def assemble(self, **overrides):
        with zipfile.ZipFile(self.media, "w") as z:
            for name, value in self.art.items():
                z.writestr(name, value)
        spec = dict(assets=len(self.art) - len(pack.PANELS),
                    sha256=pack.digest(self.media), launcher_sha256=pack.digest(self.app))
        spec.update(overrides)
        pack.assemble(spec, self.media, self.app, self.out)

    def test_roundtrip(self):
        self.assemble()
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()), set(self.art) | pack.LAUNCHER)
            self.assertEqual(z.read("Arte/Natal/Edicao85/a.png"), b"image")
        self.assertEqual(self.out.with_suffix(".sha256").read_text().split(),
                         [pack.digest(self.out), self.out.name])

    def test_hashes(self):
        for name in ("sha256", "launcher_sha256"):
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                self.assemble(**{name: "0"*64})
            self.assertFalse(self.out.exists())

    def test_missing_panel(self):
        del self.art["Revisao/Acervo-PT/BNO-Previa-Acervo-PT.html"]
        with self.assertRaisesRegex(ValueError, "Missing desktop panel"):
            self.assemble()

    def test_media_collision_or_unsafe_name(self):
        for name in ("Arte/../outside.png", "Arte/X.exe", "Arte/file.jpg:stream.png",
                     "Arte/Natal/Edicao85/A.png", "settings.json", "Browers/Cache/data.bin"):
            self.art[name] = b"unexpected"
            with self.assertRaises(ValueError):
                self.assemble()
            del self.art[name]

    def test_partial_or_changed_media(self):
        with self.assertRaisesRegex(ValueError, "missing file"):
            self.assemble(assets=4)
        self.art["Arte/Natal/Edicao85/a.png"] = b"changed"
        with self.assertRaisesRegex(ValueError, "Artwork mismatch"):
            self.assemble()


if __name__ == "__main__":
    unittest.main()
