"""R8.8.1 regression tests for the Windows launcher, using temporary caches."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from PIL import Image

import launcher
from bno import automatic, cosmetics as fx, panorama, wardrobe
from test_cache_export import example, HOST

PREFIX = 'PT_NarutoAlpha6.00Build300/assets/scene/map/10054/'


class StableMap(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.original = wardrobe.jpeg(Image.new('RGB', (80,80), 'green'), 5000)
        self.theme = wardrobe.jpeg(Image.new('RGB', (80,80), 'blue'), 5000)
        self.art = self.root/'Arte'
        folder = self.art/'Natal/Panoramas'
        folder.mkdir(parents=True)
        Image.new('RGB', (160,80), 'blue').save(folder/'10054.png')
        self.a, self.b, self.overview = [
            fx.Slot(PREFIX+n, 'Mapa', '10054', f'f_{i:06}', 0, 5000, sha256(self.original).digest())
            for i,n in enumerate(('ImgItem/'+'a'*32+'.jpg','ImgItem/'+'b'*32+'.jpg','sceneMap.jpg'))]
        self.grid = {self.a.name:(0,0,80,80,160,80), self.b.name:(80,0,160,80,160,80)}
        self.options = dict(consistent_maps=True, complete_maps_only=True, map=fx.WINTER)
        for slot in (self.a,self.b,self.overview):
            (self.root/slot.file).write_bytes(self.original)

    def plan(self, rows):
        stats = Counter()
        with closing(sqlite3.connect(':memory:')) as db, mock.patch.object(panorama,'layouts',return_value=self.grid):
            db.execute('create table originals(k blob,applied blob,old blob,checksum blob)')
            db.execute('create table prepared(k blob,digest blob,version text)')
            changes,_ = fx.plan_maps(self.root, rows, db, fx.Pack(self.art), self.options, 'stable', stats, [])
        return changes,stats

    def test_requires_unique_grid_and_overview(self):
        for rows in ([self.a], [self.a,self.overview], [self.a,self.b],
                     [self.a,self.a,self.b,self.overview]):
            changes,stats = self.plan(rows)
            self.assertEqual(changes, [])
            self.assertEqual(stats['Mapas sem conjunto completo'], 1)
        changes,stats = self.plan([self.a,self.b,self.overview])
        self.assertEqual(len(changes),3)
        self.assertEqual(stats['Mapas completos'],1)

    def test_unreadable_neighbour_discards_staged_tile(self):
        with mock.patch.object(fx,'change',side_effect=[(self.theme,0,0),ValueError('bad tile')]):
            changes,stats = self.plan([self.a,self.b,self.overview])
        self.assertEqual(changes,[])
        self.assertEqual(stats['Mapas completos'],0)

    def test_missing_panorama_keeps_original(self):
        with mock.patch.object(fx,'limited',side_effect=FileNotFoundError):
            changes,_ = self.plan([self.a,self.b,self.overview])
        self.assertEqual(changes,[])

    def install_previous(self,automatic_edit):
        example(self.root,body=self.theme,url=HOST+self.a.name)
        folder,rows = fx.scan(self.root)[0]
        with closing(sqlite3.connect(self.root/'arte.sqlite3')) as db, db:
            db.execute('create table originals(k blob,applied blob,old blob,checksum blob,primary key(k,applied))')
            db.execute('create table prepared(k blob,digest blob,version text,primary key(k,digest))')
            key = fx.backup_id(folder,rows[0])
            db.execute('insert into originals values(?,?,?,?)',
                       (key,rows[0].digest,self.original,sha256(self.original).digest()))
            if automatic_edit:
                db.execute("insert into prepared values(?,?,'session85')",(key,rows[0].digest))
        return folder/'f_000007'

    def prepare(self):
        with mock.patch.object(automatic,'user_data_dir',return_value=self.root), \
                mock.patch.object(automatic,'cache_locations',return_value=[self.root]), \
                mock.patch.object(fx,'ensure_idle'), mock.patch.object(panorama,'layouts',return_value=self.grid):
            return automatic.prepare('',self.art,strict=True)

    def test_repair_previous_partial_then_do_not_rewrite(self):
        file = self.install_previous(True)
        self.assertIn('1 restaurados',self.prepare())
        self.assertEqual(file.read_bytes(),self.original)
        with mock.patch.object(fx,'checked_write',side_effect=AssertionError):
            self.prepare()

    def test_manual_or_new_download_is_preserved(self):
        file = self.install_previous(False)
        self.prepare()
        self.assertEqual(file.read_bytes(),self.theme)
        file.write_bytes(self.original)
        self.prepare()
        self.assertEqual(file.read_bytes(),self.original)


class ClientSession(TestCase):
    def setUp(self):
        self.app = app = mock.Mock(game_process_id=11, game_path='client', game_window_hwnd=None,
                                  embed_job=None, embedding=True, game_close_deadline=None,
                                  playing_original=False, detachment_pending=False)
        app.game_launcher.running.return_value = False
        app._watch_game = launcher.BetterNarutoLauncher._watch_game.__get__(app)
        app._background.side_effect = lambda job, done: done(job(),None)
        self.jobs = []
        app.root.after.side_effect = lambda delay,call: self.jobs.append(call)

    @mock.patch('launcher.find_running_game_process',side_effect=[None,None,22])
    def test_late_restart_does_not_prepare_or_relaunch(self,find):
        self.app._watch_game()
        for _ in range(3):
            self.jobs.pop(0)()
        self.assertEqual(self.app.game_process_id,22)
        self.app.game_launcher.follow.assert_called_once_with(22)
        self.app._prepare_closed_cache.assert_not_called()
        self.app.game_launcher.launch.assert_not_called()

    @mock.patch('launcher.find_running_game_process',return_value=None)
    def test_bounded_recovery_prepares_once_after_real_exit(self,find):
        self.app._watch_game()
        for _ in range(6):
            self.jobs.pop(0)()
        self.assertFalse(self.jobs)
        self.app._prepare_closed_cache.assert_called_once_with('client')
        self.assertIsNone(self.app.game_process_id)

    def test_transient_window_change_keeps_fullscreen(self):
        self.app.game_window_hwnd = 42
        self.app.game_launcher.running.return_value = True
        self.app.embedder.is_attached.side_effect = [False,True]
        self.app._watch_game()
        self.jobs.pop(0)()
        self.app.view.set_full.assert_not_called()
        self.app.embedder.detach.assert_not_called()
        self.assertEqual(self.app.game_window_hwnd,42)

    def test_no_live_cache_worker_when_enabling_theme_in_game(self):
        app = self.app
        app.auto_festival.get.return_value = True
        app._prepare_closed_cache = launcher.BetterNarutoLauncher._prepare_closed_cache.__get__(app)
        with mock.patch('bno.live_art.begin') as begin:
            launcher.BetterNarutoLauncher._visual_auto_changed(app)
            begin.assert_not_called()
            app._background.assert_not_called()
