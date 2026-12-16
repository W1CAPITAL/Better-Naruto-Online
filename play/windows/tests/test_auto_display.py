"""Automatic playback and focus regression tests, without a client."""
from unittest import TestCase, mock

import launcher
from bno import presentation
from bno.windows import GameKeys


class AutomaticDisplay(TestCase):
    def setUp(self):
        self.settings = dict(visual_auto_v3=True, visual_auto_v4=True,
                             auto_festival=False, embed_game=False, video_smooth=False,
                             video_detail=False, video_hud=True, video_color=True,
                             video_remaster=True, video_4k=True, video_fps=30,
                             auto_fullscreen=False, cache_path="manual")
        launcher.configure_automatic(self.settings)
        app = mock.Mock(settings=self.settings, playing_original=False,
                        current_page="game", game_window_hwnd=42)
        app.auto_festival.get.return_value = True
        with mock.patch.object(presentation.tk, "IntVar"), mock.patch.object(presentation.tk, "StringVar"):
            self.view = presentation.Presentation(app, {}, mock.Mock())
        self.view.full = True

    def test_stale_options_are_overridden_each_time(self):
        self.settings.update(auto_festival=False, video_hud=True, video_smooth=False)
        launcher.configure_automatic(self.settings)
        self.assertEqual(self.settings["cache_path"], "manual")
        for key in ("auto_festival", "embed_game", "auto_fullscreen", "video_detail", "video_smooth"):
            self.assertTrue(self.settings[key])
        for key in ("video_hud", "video_remaster", "video_4k", "video_color"):
            self.assertFalse(self.settings[key])
        self.assertNotIn("studio", launcher.PAGE_TITLES)

    def test_native_startup(self):
        v = self.view
        v.keys = mock.Mock()
        v.keys.owner.return_value = 42
        with mock.patch.object(presentation.os, "name", "nt"), \
             mock.patch.object(presentation.subprocess, "CREATE_NO_WINDOW", 0, create=True), \
             mock.patch.object(presentation.subprocess, "Popen") as launch, \
             mock.patch.object(presentation.threading, "Thread"):
            v._launch_theme()
        args = launch.call_args.args[0]
        self.assertEqual(int(args[3]), 69 | presentation.EMBLEMS | 256)
        self.assertEqual((args[4],args[-1]), ("0","-1"))
        self.assertFalse(hasattr(v, "_bar"))

    def test_focus_change_does_not_stop_restart_or_pause(self):
        v = self.view
        child = v.proc = mock.Mock(view_state=(0,2,0.), only_reading=False, metrics=None, limit=60, title="Batalha")
        child.poll.return_value = None
        v.start, v.stop, v.command = mock.Mock(), mock.Mock(), mock.Mock()
        v.keys = mock.Mock()
        for active in (True, False, False, True):
            v.keys.poll.return_value = active, set(range(0x75, 0x7a))
            v.poll()
        self.assertIs(v.proc, child)
        self.assertEqual(child.poll.call_count, 4)
        v.start.assert_not_called()
        v.stop.assert_not_called()
        v.command.assert_not_called()
        v.app.game_launcher.launch.assert_not_called()

    def test_recovery_keeps_profile_without_foreground(self):
        v = self.view
        v.start = mock.Mock()
        v.keys = mock.Mock()
        v.keys.poll.return_value = False, set()
        self.assertTrue(v._recover_theme(9, 69, 1.))
        v.root.after.assert_called_with(800, v.resized, 69)
        v.launch_job = None
        v.recoveries = [1., 2.]
        self.assertFalse(v._recover_theme(5, 69, 3.))
        v.root.winfo_viewable.return_value = False
        with mock.patch.object(presentation.time, "monotonic", return_value=40.):
            v.poll()
            v.start.assert_not_called()
            v.root.winfo_viewable.return_value = True
            v.poll()
        v.start.assert_called_once_with(mode=69)

    def test_only_f11_and_only_on_our_window(self):
        keys = GameKeys.__new__(GameKeys)
        keys.previous, keys.api, keys.owner = set(), mock.Mock(), mock.Mock(return_value=42)
        keys.api.GetAncestor.side_effect = [22,42,42]
        keys.api.GetAsyncKeyState.return_value = 0x8000
        with mock.patch("bno.windows.os.name", "nt"):
            self.assertEqual(keys.poll(None), (False,set()))
            keys.api.GetAsyncKeyState.assert_not_called()
            self.assertEqual(keys.poll(None), (True,{0x7a}))
            self.assertEqual(keys.poll(None), (True,set()))
        self.assertEqual(keys.api.GetAsyncKeyState.call_args_list,[mock.call(0x7a)]*2)
