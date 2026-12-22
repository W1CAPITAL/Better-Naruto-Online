import unittest
from unittest.mock import MagicMock
from sessao import Session, crops, fit_box, source_point


class ViewTests(unittest.TestCase):
    def test_map_content_and_letterboxing(self):
        _, mini = crops(1360, 728)
        area = fit_box(mini, 320, 267)
        self.assertIsNone(source_point(mini, area, 0, 140))
        self.assertIsNone(source_point(mini, area, area[2], 150))
        self.assertEqual(source_point(mini, area, 160, 134), (1255, 232))
        self.assertEqual(source_point(mini, area, area[0], area[1]), (1150, 120))

    def test_resize_retains_distance_from_right_edge(self):
        one, right = crops(1360, 728)
        two, wider = crops(1500, 800)
        self.assertEqual(one, two)
        for width, rect in ((1360, right), (1500, wider)):
            dst = fit_box(rect, 420, 450)
            x, y = source_point(rect, dst, 200, 300)
            self.assertEqual((width-x, y), (110, 270))

    def test_changed_process_cannot_reuse_target(self):
        view = Session.__new__(Session)
        view.api = MagicMock()
        view.api.identify.return_value = (77, 5002)
        view.help = MagicMock()
        view.mapping = ((77, 5001), 1360, 728, crops(1360, 728)[1], (0, 0, 210, 225))
        view.point(MagicMock(x=90, y=80))
        view.api.foreground.assert_not_called()
        view.api.cursor.assert_not_called()

    def test_minimized_window_clears_views(self):
        view = Session.__new__(Session)
        view.api, view.status, view.win = MagicMock(), MagicMock(), MagicMock()
        view.views, view.source, view.mapping = [5, 7], (8, 42), (9,)
        view.api.identify.return_value = view.source
        view.api.minimized.return_value = True
        view.last_error = None
        view.poll()
        self.assertEqual(view.api.unregister.call_count, 2)
        self.assertIsNone(view.source)
        self.assertIsNone(view.mapping)
        self.assertEqual(view.views, [])
