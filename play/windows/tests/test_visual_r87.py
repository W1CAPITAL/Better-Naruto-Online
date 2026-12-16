"""Public fixtures plus optional tests with an existing, local BR media export."""
from hashlib import sha256
import os
from collections import Counter
from contextlib import closing
from dataclasses import replace
import sqlite3
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipUnless
from zipfile import ZipFile

from bno import automatic, cosmetics as fx, live_art, panorama, sprite_bank as bank, wardrobe
from bno.training import OfflineGame
from bno.scene import Stage
from bno.campaign import Slots
from test_cache_export import example, HOST
import test_visual_r82 as fixture


class Atlas(TestCase):
    def test_complete_rectangles_and_bindings(self):
        self.assertEqual(sum(map(len, bank.BOXES.values())), 354)
        for name, boxes in bank.BOXES.items():
            atlas = bank.sheet(name)
            for i, (x, y, r, b) in enumerate(boxes):
                self.assertTrue(0 <= x < r <= atlas.width and 0 <= y < b <= atlas.height)
                self.assertIsNotNone(bank.frame(name, i).getbbox())
        self.assertEqual(len(bank.PLANS), 6)
        self.assertEqual(sum(len(p["poses"]) for p in bank.PLANS.values()), 752)
        for label, spec in bank.PLANS.items():
            for name, i, flip in spec["poses"].values():
                self.assertIn(i, range(len(bank.BOXES[name])))
                self.assertIsInstance(flip, bool)
            if label.startswith("Luta"):
                self.assertEqual(len(spec["poses"]), 202)
                self.assertTrue(any(row[0].endswith("-aerea") for row in spec["poses"].values()))

    def test_all_toolbar_slots_resolve_to_distinct_images(self):
        shader = (bank.ROOT.parents[1] / "video/buttons.hlsl").read_text(encoding="utf8")
        table = shader.split("badge[32]={", 1)[1].split("}", 1)[0]
        entries = list(map(int, re.findall(r"[0-9]+", table)))
        self.assertEqual(len(entries), 32)
        self.assertEqual(len(set(entries)), 32)
        for index in entries:
            self.assertTrue(bank.frame(("hud", "sistemas", "eventos")[index//16], index%16).getbbox())

    def test_map_geometry_and_fallback(self):
        for prefix, grid in bank.GRIDS.items():
            key = panorama.LAYOUT.fullmatch(prefix + "MapInfo.map")[2]
            boxes = panorama.local_grid(prefix, key, grid, {prefix + n for n in grid})
            self.assertEqual(len(boxes), 144)
            self.assertTrue(panorama.reviewed(key, next(iter(boxes.values())), bank.MAPS[key]))
            self.assertFalse(panorama.local_grid(prefix, key, grid, {prefix + "wrong.jpg"}))

    def test_fresh_install_can_open_before_first_download(self):
        with TemporaryDirectory() as root, mock.patch.object(fx, "ensure_idle"), \
                mock.patch.object(automatic, "cache_locations", return_value=[]):
            self.assertIn("primeiro download", automatic.prepare("", Path(root), strict=True))

    def test_both_costumes_all_directions(self):
        game = OfflineGame.__new__(OfflineGame)
        for game.outfit in ("rosa", "rubi"):
            for dx, dy in ((0,1), (1,1), (1,0), (1,-1), (0,-1), (-1,-1), (-1,0), (-1,1)):
                frames = [game.travel_frame(dx,dy,i) for i in (None,0,1,2,3)]
                self.assertGreaterEqual(len(set(frames)), 4)
                for row in frames:
                    self.assertTrue(bank.frame(*row).getbbox())

    @mock.patch("bno.scene.ImageTk.PhotoImage", side_effect=lambda im, **kw: im)
    def test_campaign_draws_and_animates(self, photo):
        with TemporaryDirectory() as root:
            game = OfflineGame.__new__(OfflineGame)
            canvas = mock.Mock()
            canvas.winfo_width.return_value = 1280
            canvas.winfo_height.return_value = 720
            Stage.__init__(game, canvas, Path(__file__).resolve().parents[1] / "assets")
            game.app = mock.Mock(settings={})
            game.slots = Slots(Path(root))
            game.zoom = game.right = False
            game.facing = 0
            game.job = game.resize_job = game.idle_job = None
            game.outfit = "rubi"
            game.resume()
            game.draw()
            game.change_outfit()
            self.assertEqual(game.app.settings["campaign_outfit"], "rosa")
            game.options()
            game.open_collection()
            for _ in bank.BOXES:
                game.turn_page(1)
            self.assertEqual(game.album,0)
            game.options()
            game.pill()
            self.assertEqual(game.game.level,2)
            game.go_map(0)
            game.show("shop")
            game.begin()
            for costume in ("rosa", "rubi"):
                game.outfit = costume
                game.draw()
                with mock.patch("bno.training.time") as clock:
                    clock.monotonic.side_effect = [0, .15, .35, .65, 1.]
                    game.action(0)
                    for _ in range(3):
                        canvas.after.call_args.args[1]()
                    self.assertIsNone(game.job)
            self.assertTrue(photo.called)


class LateFiles(TestCase):
    setUp = fixture.ContinuousTest.setUp
    install = fixture.ContinuousTest.install
    tick = fixture.ContinuousTest.tick

    def test_first_session_write_survives_restart(self):
        before = self.file.read_bytes()
        self.tick()
        self.tick()
        expected = self.file.read_bytes()
        self.assertNotEqual(expected, before)
        self.file.write_bytes(before)
        self.session = live_art.Session(self.db)
        with mock.patch.object(self.cat, "render", side_effect=AssertionError):
            self.tick()
        self.assertEqual(self.session.replays, 1)
        self.assertEqual(self.file.read_bytes(), expected)

    def test_one_unreadable_tile_does_not_prevent_its_neighbour(self):
        slot = fx.scan(self.folder)[0][1][0]
        neighbour = replace(slot, name=slot.name.replace("a"*32,"b"*32))
        raw = self.file.read_bytes()
        layout = {slot.name:(0,0,80,80,3000,3000), neighbour.name:(80,0,160,80,3000,3000)}
        stats, details = Counter(), []
        options = dict(map=fx.WINTER, consistent_maps=True, progressive_maps=True, continuous_maps=True)
        good = self.cat.render(slot,raw)
        with closing(sqlite3.connect(self.db)) as db, mock.patch.object(panorama,"layouts",return_value=layout), \
                mock.patch.object(panorama,"reviewed",return_value=True), \
                mock.patch.object(fx,"original",return_value=(raw,raw)), \
                mock.patch.object(fx,"change",side_effect=[ValueError("indisponível"),(good,0,0)]):
            changes,_=fx.plan_maps(self.folder,[slot,neighbour],db,self.pack,options,"87",stats,details)
        self.assertEqual([row[0] for row in changes],[neighbour])
        self.assertEqual(stats["Ignorados"],1)
        self.assertEqual(stats["Mapas completos"],0)

    def test_new_edition_never_replays_old_memo(self):
        before = self.file.read_bytes()
        self.tick()
        self.tick()
        self.file.write_bytes(before)
        with mock.patch.object(self.cat, "edition", return_value="-new-art"):
            self.tick()
            self.assertEqual(self.file.read_bytes(), before)
            self.tick()
        self.assertEqual(self.session.replays, 0)
        self.assertEqual(self.session.written, 2)


@skipUnless(os.getenv("BNO_CAPTURE"), "Optional local media export")
class Capture(TestCase):
    @mock.patch.object(fx, "ensure_idle")
    def test_originals_reapply_restore_and_map_sizes(self, idle):
        seen = set()
        count = 0
        with ZipFile(os.environ["BNO_CAPTURE"]) as archive, TemporaryDirectory() as root:
            cat = live_art.Catalogue(fx.Pack(Path(root)))
            for path in sorted(archive.namelist()):
                name = path.removeprefix("resources/")
                kind, key = fx.classify(name) or ("", "")
                if kind == "Mapa" and key in bank.MAPS:
                    raw = archive.read(path)
                    slot = fx.Slot(name, kind, key, "f_000007", 0, len(raw), sha256(raw).digest())
                    self.assertTrue(cat.render(slot, raw))
                    count += 1
                if kind+key not in bank.PLANS and not (kind == "Luta" and "/role/right/" in name):
                    continue
                raw = archive.read(path)
                with TemporaryDirectory() as tmp:
                    work = Path(tmp)
                    example(work, raw, url=HOST+name)
                    folder = work / "Browers/Cache/account@example.invalid/Cache"
                    file = folder / "f_000007"
                    backup = work / "arte.sqlite3"
                    def run(restore=False):
                        rows = fx.scan(folder)[0][1]
                        return fx.apply(folder, rows, backup, fx.Pack(work),
                                        dict(automatic="test-compat85", theme=fx.EXTENDED,
                                             safe_visuals=True, mains_only=True), restore=restore)[0]
                    self.assertEqual(run()["Total"], 1, name)
                    new = file.read_bytes()
                    self.assertEqual(len(new), len(raw))
                    self.assertNotEqual(raw, new)
                    self.assertEqual(wardrobe.sprites(raw)[1], wardrobe.sprites(new)[1])
                    self.assertTrue(fx.unchanged_logic(raw, new))
                    self.assertEqual(run()["Em dia"], 1)
                    run(True)
                    self.assertEqual(file.read_bytes(), raw)
                    live_art.Session(backup).tick(folder, cat)
                    self.assertEqual(file.read_bytes(), new)
                    seen.add(kind+key)
        self.assertTrue(bank.PLANS.keys() <= seen)
        self.assertGreater(count, 0)
