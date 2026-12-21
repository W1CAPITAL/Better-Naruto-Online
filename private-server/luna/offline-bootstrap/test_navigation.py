import json
from pathlib import Path
import struct
import tempfile
import unittest

from navigation import NavigationMap

BASE = Path(__file__).resolve().parent


class NavigationTests(unittest.TestCase):
    def test_captured_client_routes_are_walkable(self):
        config = json.loads((BASE / 'local_world.json').read_text(encoding='utf-8'))
        nav = NavigationMap(BASE / config['map_data'])
        fixture = (BASE / 'analysis/fixtures/client-movement-2026-12-18.json')
        if not fixture.is_file():
            self.skipTest('Captura privada de movimento indisponível nesta instalação')
        captures = json.loads(fixture.read_text())
        self.assertEqual(len(captures), 11)
        for capture in captures:
            with self.subTest(packet=capture['index']):
                nav.validate_route(capture['points'])

    def test_segment_cannot_jump_over_a_missing_cell(self):
        data = struct.pack('>4i4h', 128, 128, 64, 64, 4, 4, 64, 32)
        data += b''.join(struct.pack('>iiBii', x, y, 0, 0, 0) for x, y in [(0, 2), (2, 2)])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'MapInfo.map'
            path.write_bytes(data)
            nav = NavigationMap(path)
            with self.assertRaisesRegex(ValueError, 'atravessa'):
                nav.validate_route([(0, 16), (64, 48)])

    def test_truncated_map_record_is_rejected(self):
        data = struct.pack('>4i4h', 128, 128, 64, 64, 4, 4, 64, 32) + b'\0' * 8
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'MapInfo.map'
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'truncada'):
                NavigationMap(path)


if __name__ == '__main__':
    unittest.main()
