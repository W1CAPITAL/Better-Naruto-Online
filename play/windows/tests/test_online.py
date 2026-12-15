import io
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from bno.core import DEFAULT_SETTINGS, SettingsStore, client_file_version
from bno.presentation import Presentation, flags, measure, fps_value


class AutomaticVisualLaunchTests(unittest.TestCase):
    def test_startup_preparation_releases_queued_play(self):
        from launcher import BetterNarutoLauncher

        app=BetterNarutoLauncher.__new__(BetterNarutoLauncher)
        app.install_path=Mock()
        app.install_path.get.return_value='cliente'
        app.current_page='dashboard'
        app.auto_festival=Mock()
        app.auto_festival.get.return_value=True
        app.game_process_id=None
        app.launching=app.visual_busy=app.editing_media=False
        app.play_after_visual=None
        app.settings={}
        app.status_text=Mock()
        app._background=Mock()
        app._visual_finish=Mock()

        def start():
            app.visual_busy=True
            return Mock()

        app._visual_start=start
        app._prepare_closed_cache()
        app.on_play()
        self.assertIs(app.play_after_visual,False)
        app.on_play=Mock()
        app._background.call_args.args[1](('2 aplicados',('cliente',None,('stamp',))),None)
        app._visual_finish.assert_called_once_with('2 aplicados')
        app.on_play.assert_called_once_with(without_mods=False)
        self.assertIsNone(app.play_after_visual)

    def test_launch_waits_and_does_not_open_after_a_preparation_error(self):
        from unittest.mock import patch
        from launcher import BetterNarutoLauncher, automatic

        app=BetterNarutoLauncher.__new__(BetterNarutoLauncher)
        app.install_path=Mock()
        app.install_path.get.return_value='cliente'
        app.settings={'visual_last_result':''}
        app.current_report=app.game_close_deadline=app.game_process_id=app.prepared_visual=None
        app.launching=app.visual_busy=app.editing_media=False
        app.auto_festival=Mock()
        app.auto_festival.get.return_value=True
        app.game_launcher=Mock()
        app._log,app._save_settings,app._visual_finish,app.status_text=(Mock() for _ in range(4))
        app._visual_start=Mock(return_value=Mock())
        app.embed_game=Mock()
        app._background=Mock()

        app.on_play()
        action,finished=app._background.call_args.args
        app.game_launcher.launch.assert_not_called()
        with patch('launcher.find_running_game_process',return_value=None), patch.object(
                automatic,'prepare',side_effect=automatic.PreparationBlocked('cache bloqueado')):
            try:
                action()
            except automatic.PreparationBlocked as error:
                finished(None,error)
        app.game_launcher.launch.assert_not_called()
        app._visual_finish.assert_called_once_with('cache bloqueado')

        calls=[]
        app.on_play_original()
        action,_=app._background.call_args.args
        with patch('launcher.find_running_game_process',return_value=None), patch.object(
                automatic,'restore_for_play',side_effect=lambda *_:calls.append('restore') or 'original'):
            app.game_launcher.launch.side_effect=lambda *a,**k:calls.append('launch')
            action()
        self.assertEqual(calls,['restore','launch'])


class OnlineVideoTests(unittest.TestCase):
    def test_versions_are_file_metadata(self):
        fixed = (struct.pack("<3H", 92, 52, 0) + "VS_VERSION_INFO\0".encode("utf-16-le") +
                 bytes(2) + struct.pack("<4I", 0xFEEF04BD, 65536, (3 << 16) | 4, 7 << 16) + bytes(36))
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "client.exe"
            self.assertEqual(client_file_version(p), "Não informada")
            for invalid in (fixed[:54], fixed.replace(b"\xbd\x04", b"\0\0")):
                p.write_bytes(invalid)
                self.assertEqual(client_file_version(p), "Não informada")
            p.write_bytes(bytes(131072 - 20) + fixed)
            self.assertEqual(client_file_version(p), "3.4.7.0")

    def test_profile_and_preferences(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SettingsStore(Path(folder) / "settings.json")
            custom = dict(DEFAULT_SETTINGS, video_remaster=True, catchup_3x=True)
            store.save(custom)
            self.assertTrue(store.load()["catchup_3x"])
            self.assertEqual(flags(store.load()), 31)
            custom.update(video_smooth=False)
            self.assertEqual(flags(custom), 27)
            custom.update(video_remaster=False, video_detail=False)
            self.assertEqual(flags(custom), 0)
            self.assertEqual(flags(dict(custom, video_4k=True)), 9)

    def test_receive_measurements(self):
        helper = SimpleNamespace(was_delayed=False)
        measure(io.BytesIO(b"VIEW 1 2 5.0\nnoise\nVIEW 2 3 4.0\nVIEW 1 1 13.0\n"
                           b"30 28 58 3840 2160\n"), helper)
        self.assertTrue(helper.was_delayed)
        self.assertEqual(helper.view_state, (2, 3, 4.0))
        self.assertIn("58 FPS", helper.metrics)
        self.assertIn("3840 × 2160", helper.metrics)
        measure(io.BytesIO(b"VIEW 0 3 0.0\n"), helper)
        self.assertEqual(helper.view_state, (0, 3, 0.0))

    def test_controls_only_write_to_display(self):
        view = Presentation.__new__(Presentation)
        view.proc = SimpleNamespace(only_reading=False, stdin=io.BytesIO())
        view.rate, view.speed_label = 2, Mock()
        view.app = SimpleNamespace(settings={}, _save_settings=Mock())
        view.pause_video()
        view.change_rate()
        view.pause_video()
        view.live()
        self.assertEqual(view.proc.stdin.getvalue(), b"p3pl")
        view.app._save_settings.assert_called_once()
        view.proc, view.start = None, Mock()
        view.pause_video()
        view.start.assert_called_once_with(mode=0, reading=True)

    def test_fps_preference(self):
        with tempfile.TemporaryDirectory() as folder:
            store=SettingsStore(Path(folder) / "settings.json")
            self.assertEqual(fps_value(store.load()["video_fps"]),60)
            for value in (0,30,45,60,90,120):
                store.save(dict(DEFAULT_SETTINGS,video_fps=value))
                self.assertEqual(fps_value(store.load()["video_fps"]),value)
        for invalid in (-1, False, True, 240, "0", None, []):
            self.assertEqual(fps_value(invalid),60)

    def test_fps_only_and_live_switch(self):
        view = Presentation.__new__(Presentation)
        view.fps,view.start,view.metrics = Mock(),Mock(),Mock()
        view.app = Mock(settings={})
        view.proc=None
        view.fps.get.return_value=90
        view.change_fps()
        view.start.assert_called_once_with(mode=4)
        view.proc=SimpleNamespace(only_reading=False,stdin=io.BytesIO())
        for target in (60,90,120,0):
            view.fps.get.return_value=target
            view.change_fps()
            self.assertEqual(view.app.settings["video_fps"],target)
        self.assertEqual(view.proc.stdin.getvalue(),b"abcu")
        view.start.assert_called_once()
        measure(io.BytesIO(b"LIMIT 0\nLIMIT -1\n30 90 120 1366 768\n"),view.proc)
        self.assertEqual(view.proc.limit,0)
        self.assertIn("120 FPS",view.proc.metrics)

    def test_low_latency_and_display_metrics(self):
        proc=SimpleNamespace()
        measure(io.BytesIO(b"24 0 24 3840 2160 1366 768 1\n"),proc)
        self.assertIn("3840 × 2160",proc.metrics)
        self.assertIn("tela 1366 × 768",proc.metrics)
        self.assertIn("Fluxo direto",proc.metrics)
        view = Presentation.__new__(Presentation)
        view.app=Mock(settings={})
        view.fps,view.stop,view.start=Mock(),Mock(),Mock()
        view.fps.get.return_value=120
        view.proc=None
        view.light()
        view.fps.set.assert_not_called()
        view.start.assert_called_with(mode=32)
        view.remaster()
        view.start.assert_called_with(mode=95)

    def test_live_fps_keeps_unsmoothed_profiles(self):
        for profile in (1,27,32,64):
            for target in (60,90,120,0):
                view=Presentation.__new__(Presentation)
                view.app=Mock(settings={})
                view.proc=SimpleNamespace(mode=profile,only_reading=False)
                view.fps=Mock()
                view.fps.get.return_value=target
                view.activate=Mock()
                view.command,view.metrics=Mock(),Mock()
                view.change_fps()
                view.activate.assert_not_called()
                view.command.assert_called_once_with({60:b"a",90:b"b",120:b"c",0:b"u"}[target])

    def test_battle_split_and_uhd(self):
        view=Presentation.__new__(Presentation)
        view.activate=Mock()
        view.proc=None
        view.battle()
        view.activate.assert_called_once_with(68)
        for before,after in [(68,196),(196,68),(95,223),(223,95),(32,196)]:
            view.proc=SimpleNamespace(mode=before)
            view.compare()
            view.activate.assert_called_with(after)

    def test_scheduled_battle_start(self):
        view=Presentation.__new__(Presentation)
        view.battle=Mock()
        view.full=False
        view.proc=None
        view._launch_battle()
        view.battle.assert_not_called()
        view.full=True
        view.proc=Mock()
        view._launch_battle()
        view.battle.assert_not_called()
        view.proc=None
        view._launch_battle()
        view.battle.assert_called_once()

    def test_repeat_metrics_and_hud(self):
        proc=SimpleNamespace(only_reading=False,stdin=io.BytesIO())
        measure(io.BytesIO(b"30 30 60 1366 768 1366 768 0 29 2\n"),proc)
        self.assertIn("60 FPS",proc.metrics)
        self.assertIn("29.0/s",proc.counters)
        self.assertIn("2.0/s",proc.counters)
        view=Presentation.__new__(Presentation)
        view.app=Mock(settings={})
        view.hud_label=Mock()
        view.show_hud=True
        view.proc=proc
        view.toggle_hud()
        self.assertFalse(view.app.settings["video_hud"])
        self.assertEqual(proc.stdin.getvalue(),b"h")

    def test_arena_low_cost_and_toggles(self):
        view=Presentation.__new__(Presentation)
        view.proc=None
        view.fps=Mock()
        view.fps.get.return_value=0
        view.activate=Mock()
        view.arena()
        view.fps.set.assert_called_once_with(60)
        view.activate.assert_called_with(576)
        view.proc=SimpleNamespace(mode=576)
        view.contrast()
        view.activate.assert_called_with(1600)
        view.proc.mode=1600
        view.battle()
        view.activate.assert_called_with(1604)
        view.stop,view.start=Mock(),Mock()
        view.remaster()
        view.start.assert_called_with(mode=1631)

    def test_load_reports(self):
        proc=SimpleNamespace()
        measure(io.BytesIO(b"LOAD 59.2 18.3\n"),proc)
        self.assertIn("59.2/s",proc.load)
        self.assertIn("18%",proc.load)


class CloseClientTests(unittest.TestCase):
    def test_close_integrated_window_without_terminating_process(self):
        from unittest.mock import patch
        from launcher import BetterNarutoLauncher

        app=BetterNarutoLauncher.__new__(BetterNarutoLauncher)
        app.game_process_id=211
        app.game_close_deadline=None
        app.launching=False
        app.embedding=True
        app.game_window_hwnd=25
        app.embed_job='pending'
        app.root,app.view,app.game_launcher,app.embedder=Mock(),Mock(),Mock(),Mock()
        app.game_launcher.running.return_value=True
        app.embedder.request_close.return_value=True
        app.game_status,app.status_text,app.close_game_button,app._log=Mock(),Mock(),Mock(),Mock()
        with patch('launcher.monotonic',return_value=10):
            app.on_close_game()
        app.embedder.detach.assert_called_once()
        app.embedder.request_close.assert_called_once_with(25,211)
        app.game_launcher.terminate_current.assert_not_called()
        app.root.destroy.assert_not_called()
        self.assertEqual(app.game_close_deadline,16)
        self.assertIsNone(app.game_window_hwnd)
        self.assertFalse(app.embedding)

    def test_force_close_targets_only_the_tracked_process(self):
        from bno.core import GameLauncher

        client=GameLauncher()
        client.process=Mock(pid=41)
        client.process.poll.return_value=None
        self.assertFalse(client.terminate_current(42))
        client.process.terminate.assert_not_called()
        self.assertTrue(client.terminate_current(41))
        client.process.terminate.assert_called_once()
