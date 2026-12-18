"""Regression tests for automatic preparation in nested CEF caches."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

import launcher
from bno import automatic as auto, cache_export, cache_maintenance, cosmetics as fx
from bno.core import SettingsStore
from test_cache_export import example, HOST
from test_cosmetics import jpg

ARENA = HOST+'PT_NarutoAlpha6.00Build300/assets/battle/scene/30013.jpg'


class ProfileRepair(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.install=self.root/'client'
        self.art=self.root/'Arte'
        (self.art/'Natal').mkdir(parents=True)
        (self.art/'Arenas').mkdir()
        (self.art/'Arenas/Natal 30013 Sala.jpg').write_bytes(jpg('blue',80))
        self.raw=jpg('red',90)
        self.outer=self.profile(self.install)
        self.db=self.root/'arte.sqlite3'
        for patch in (mock.patch.object(cache_export,'appdata_locations',return_value=[]),
                      mock.patch.object(auto,'user_data_dir',return_value=self.root),
                      mock.patch.object(fx,'ensure_idle'),mock.patch.object(auto,'sleep')):
            patch.start()
            self.addCleanup(patch.stop)

    def profile(self,base):
        example(base,body=self.raw,url=ARENA)
        return base/'Browers/Cache/account@example.invalid/Cache'

    def prepare(self,preferred=None):
        return auto.prepare(self.install,self.art,preferred,strict=True)

    def test_nested_cache_has_two_independent_indexes_and_backups(self):
        inner=self.profile(self.outer)
        roots=cache_export.cache_locations(self.install,inner)
        self.assertEqual(set(roots),{inner,self.outer})
        self.assertEqual(len(fx.scan_locations([*roots,self.outer])[0]),2)
        self.assertIn('2 aplicados',self.prepare(inner))
        for folder in roots:
            self.assertNotEqual((folder/'f_000007').read_bytes(),self.raw)
        with mock.patch.object(fx,'checked_write',side_effect=AssertionError):
            self.assertIn('2 já ativos',self.prepare())
        self.assertIn('2 recursos restaurados',auto.restore_for_play(self.install,self.art))
        for folder in roots:
            self.assertEqual((folder/'f_000007').read_bytes(),self.raw)

    def test_changed_body_reloads_then_restores_latest_download(self):
        replacement=jpg('green',90)
        file=self.outer/'f_000007'
        original=fx.apply
        def change_once(*args,**kwargs):
            if patched.call_count==1:
                example(self.install,body=replacement,url=ARENA)
            return original(*args,**kwargs)
        with mock.patch.object(fx,'apply',side_effect=change_once) as patched:
            self.assertIn('1 aplicados',self.prepare())
            self.assertEqual(patched.call_count,2)
        self.assertNotEqual(file.read_bytes(),replacement)
        self.assertIn('estabilizado',(self.root/'visual-br.txt').read_text(encoding='utf-8'))
        auto.restore_for_play(self.install,self.art)
        self.assertEqual(file.read_bytes(),replacement)

    def test_stale_manual_preview_never_writes(self):
        rows=fx.scan(self.outer)[0][1]
        example(self.install,body=jpg('green',90),url=ARENA)
        with mock.patch.object(fx,'checked_write',side_effect=AssertionError), self.assertRaises(fx.ProfileChanged):
            fx.apply(self.outer,rows,self.db,fx.Pack(self.art),{})

    def test_permanently_busy_index_does_not_launch_or_spin(self):
        locked=PermissionError('busy')
        locked.winerror=32
        with mock.patch.object(fx,'apply',side_effect=locked) as attempt:
            with self.assertRaisesRegex(auto.PreparationBlocked,'Windows 32'):
                self.prepare()
            self.assertEqual(attempt.call_count,4)
        self.assertEqual((self.outer/'f_000007').read_bytes(),self.raw)

    def test_one_sharing_violation_recovers_on_startup(self):
        original=fx.scan_locations
        def blocked_once(roots,error):
            if patched.call_count==1:
                lock=PermissionError('private path')
                lock.winerror=33
                error(lock)
                return [],1
            return original(roots,error)
        with mock.patch.object(fx,'scan_locations',side_effect=blocked_once) as patched:
            self.assertIn('1 aplicados',self.prepare())
            self.assertEqual(patched.call_count,2)

    def test_automatic_cleanup_keeps_restore_data(self):
        self.prepare()
        with closing(sqlite3.connect(self.db)) as db,db:
            fx.replay_table(db)
            db.execute("insert into replay85 values(1,2,3,4)")
        self.assertIn('1 já ativos',self.prepare())
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('select count(*) from replay85').fetchone()[0],0)
        auto.restore_for_play(self.install,self.art)
        self.assertEqual((self.outer/'f_000007').read_bytes(),self.raw)

    def test_cleanup_includes_nested_and_custom_game_cache(self):
        inner=self.profile(self.outer)
        external=self.profile(self.root/'custom/game')
        unrelated=self.root/'custom/browser'
        example(unrelated,url='https://example.invalid/other')
        p=next(unrelated.rglob('index'))
        self.assertIn('3 perfil',cache_maintenance.clear(self.install,self.root/'custom'))
        for folder in (inner,self.outer,external):
            self.assertFalse((folder/'index').exists())
            self.assertEqual((folder.parent/'Cookies').read_bytes(),b'private content')
        self.assertTrue(p.exists())
        self.profile(self.install)
        self.assertIn('1 aplicados',self.prepare())

    def test_activation_on_update_and_respect_later_preference(self):
        store=SettingsStore(self.root/'settings.json')
        store.save(dict(visual_auto_v3=True,auto_festival=False,visual_last_result='old'))
        settings=store.load()
        launcher.enable_visual_defaults(settings)
        self.assertTrue(settings['auto_festival'])
        self.assertFalse(settings['visual_last_result'])
        settings['auto_festival']=False
        store.save(settings)
        settings=store.load()
        launcher.enable_visual_defaults(settings)
        self.assertFalse(settings['auto_festival'])
