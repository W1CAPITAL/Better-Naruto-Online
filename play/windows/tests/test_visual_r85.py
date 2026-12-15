from hashlib import sha256
import json
import os
import sqlite3
from types import SimpleNamespace
from unittest import TestCase, mock

from bno import automatic, cosmetics as fx, live_art, presentation, media_watch
import test_visual_r82 as fixture


class Edition(TestCase):
    setUp=fixture.ContinuousTest.setUp
    install=fixture.ContinuousTest.install
    tick=fixture.ContinuousTest.tick

    def test_unrelated_index_activity_does_not_cancel_a_write(self):
        self.tick()
        def render(slot,raw):
            path=self.folder/'data_1'
            stat=path.stat()
            os.utime(path,ns=(stat.st_atime_ns,stat.st_mtime_ns+1000000000))
            return original(slot,raw)
        original=self.cat.render
        with mock.patch.object(self.cat,'render',render):
            self.tick()
        self.assertEqual(self.session.written,1)

    def test_lost_mapping_during_render_leaves_body_untouched(self):
        self.tick()
        before=self.file.read_bytes()
        original=self.cat.render
        def render(slot,raw):
            table=self.folder/'index'
            table.write_bytes(table.read_bytes()[:368]+bytes(4096*4))
            return original(slot,raw)
        with mock.patch.object(self.cat,'render',render):
            self.tick()
        self.assertEqual(self.file.read_bytes(),before)
        self.assertEqual(self.session.written,0)

    def test_first_event_after_restart_can_restore_verified_media(self):
        raw=self.file.read_bytes()
        slot=fx.scan(self.folder)[0][1][0]
        key=fx.backup_id(self.folder,slot)
        data=self.cat.render(slot,raw)
        digest=sha256(data).digest()
        db=sqlite3.connect(self.db)
        with db:
            fx.replay_table(db)
            db.execute("insert into originals values(?,?,?,?)",(key,digest,raw,slot.digest))
            db.execute("insert into prepared values(?,?,'test-compat85')",(key,digest))
            db.execute("insert into replay85 values(?,?,?,?)",(key,slot.digest,digest,data))
        db.close()
        with mock.patch.object(self.cat,'render',side_effect=AssertionError):
            self.tick()
        self.assertEqual(self.file.read_bytes(),data)
        self.assertEqual(self.session.replays,1)
        self.session=live_art.Session(self.db)
        self.file.write_bytes(raw)
        self.tick()
        self.assertEqual(self.file.read_bytes(),data)

    def test_unmapped_tiles_replay_only_verified_outputs(self):
        raw=self.file.read_bytes()
        slot=fx.scan(self.folder)[0][1][0]
        self.pack.layout.clear()
        self.pack.panorama_groups.clear()
        self.assertIn(slot.name,self.cat)
        self.assertIsNone(self.cat.render(slot,raw))
        options=dict(map=fx.WINTER,automatic='test-compat85',consistent_maps=True,continuous_maps=True)
        fx.apply(self.folder,[slot],self.db,self.pack,options)
        expected=self.file.read_bytes()
        self.assertNotEqual(raw,expected)
        self.file.write_bytes(raw)
        self.tick()
        self.assertEqual(self.session.replays,1)
        self.assertEqual(self.file.read_bytes(),expected)

    def test_hash_mismatch_blocks_mixed_installation(self):
        d=self.root/'Natal'/'Edicao85'
        d.mkdir(parents=True)
        (d/'pacote.json').write_text(json.dumps({'Edicao85/a.png':sha256(b'current').hexdigest()}))
        for body in [None,b'earlier',b'current']:
            if body:
                (d/'a.png').write_bytes(body)
            if body==b'current':
                automatic.verify_edition(self.root)
            else:
                with self.assertRaises(automatic.PreparationBlocked):
                    automatic.verify_edition(self.root)

    def test_watch_creation_and_shutdown(self):
        import threading
        watcher=media_watch.Changes()
        try:
            watcher.refresh([self.folder])
            if os.name=='nt':
                self.assertIn(self.folder,watcher.handles)
            self.file.write_bytes(self.raw)
            watcher.wait(threading.Event(),True)
        finally:
            watcher.close()
        self.assertFalse(watcher.handles)


class Presentation(TestCase):
    def setUp(self):
        v=self.view=presentation.Presentation.__new__(presentation.Presentation)
        v.full=True
        v.app=mock.Mock(playing_original=False,settings={})
        v.app.auto_festival.get.return_value=True
        v.proc=SimpleNamespace(mode=1604)
        v.stop=lambda:setattr(v,'proc',None)
        v.start=lambda mode:setattr(v,'proc',SimpleNamespace(mode=mode))

    def test_direct_and_f10_keep_automatic_toolbar(self):
        v=self.view
        for _ in range(10):
            v.toggle_effects()
            self.assertEqual(v.proc.mode,0)
            v.toggle_effects()
            self.assertEqual(v.proc.mode,1604)
        v.remaster()
        v.remaster()
        self.assertEqual(v.proc.mode,0)
        v.app.playing_original=True
        v.direct()
        self.assertIsNone(v.proc)

    def test_pending_resize_respects_new_selection_and_exit(self):
        v=self.view
        v.stop()
        v.resized(576)
        self.assertEqual(v.proc.mode,576)
        v.resized(68)
        self.assertEqual(v.proc.mode,576)
        v.stop()
        v.full=False
        v.resized(68)
        self.assertIsNone(v.proc)
