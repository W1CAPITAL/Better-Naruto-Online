from pathlib import Path
import struct
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen
import xml.etree.ElementTree as ET
import zlib

from run import ROOT, load_resources, local_login_config, localize_swf, make_server, normalize_swf


class BootstrapTests(unittest.TestCase):
    def test_world_reuses_validated_resources_without_directory_scan(self):
        import tempfile
        from unittest.mock import patch
        from local_protocol import LocalProtocol
        with tempfile.TemporaryDirectory() as tmp:
            game = LocalProtocol(Path(tmp) / 'test.sqlite3')
            world = game.world_data()
            world.resources = load_resources()
            with patch.object(Path,'glob',side_effect=AssertionError('unexpected directory scan')):
                self.assertEqual([q['id'] for q in world.introductions()][:2],[10001,10006])
                self.assertEqual(len(world.patrol()),2)
                self.assertEqual(world.destination(111,2009001,60),(1009001,(265,1020)))
                self.assertIn(132,world.enemies(2009001))

    def test_external_imports_with_symbols_or_other_urls_are_preserved(self):
        for url, count, symbols in [
                (b'http://res.huoying.qq.com/empty.swf', 1, b'\x01\0RequiredClass\0'),
                (b'https://res.huoying.qq.com/empty.swf', 1, b'\x01\0RequiredClass\0'),
                (b'http://example.invalid/required.swf', 0, b'')]:
            with self.subTest(url=url, count=count):
                payload = url + b'\0\x01\0' + struct.pack('<H', count) + symbols
                tag = struct.pack('<H', 71 << 6 | len(payload)) + payload
                body = b'\x08\0\0\x18\x01\0' + tag + b'\x40\0\0\0'
                source = b'FWS\x0d' + struct.pack('<I', len(body) + 8) + body
                self.assertEqual(localize_swf(source), source)

    def test_upgrade_awake_https_empty_external_import_is_removed(self):
        path = load_resources()['/flash/ninja/ui.ninjaSystem.UpgradeAwake.swf']
        source = path.read_bytes()
        original = normalize_swf(source)
        result = localize_swf(source)
        self.assertIn(b'https://res.huoying.qq.com/empty.swf', original)
        self.assertNotIn(b'https://res.huoying.qq.com/empty.swf', result)
        # This asset has one empty import for each scheme; keep every other byte.
        expected = original[8:]
        for scheme in (b'http', b'https'):
            payload = scheme + b'://res.huoying.qq.com/empty.swf\0\x01\0\0\0'
            tag = struct.pack('<HI', 71 << 6 | 63, len(payload)) + payload
            self.assertEqual(original.count(tag), 1)
            expected = expected.replace(tag, b'', 1)
        self.assertEqual(result[8:], expected)
        self.assertEqual(len(result), int.from_bytes(result[4:8], 'little'))
        self.assertEqual(localize_swf(result), result)

    def test_register_ui_empty_external_import_is_removed(self):
        source = (ROOT / 'cdn_full/PT_NarutoAlpha7.11Build301/flash/register/RegisterUI.swf').read_bytes()
        original = normalize_swf(source)
        result = localize_swf(source)
        self.assertIn(b'http://res.huoying.qq.com/empty.swf', original)
        self.assertNotIn(b'http://res.huoying.qq.com/empty.swf', result)
        self.assertIn(b'CreatPlayerUI', result)
        self.assertEqual(len(result), int.from_bytes(result[4:8], 'little'))
        self.assertEqual(localize_swf(result), result)

    def test_original_standard_swf_is_preserved(self):
        source = (ROOT / 'cdn_full/PT_NarutoAlpha9.44Build300/entry.swf').read_bytes()
        self.assertEqual(normalize_swf(source), source)

    def test_four_downloaded_modules_expand_to_declared_length(self):
        for tag, module in [('PT_NarutoAlpha9.17Build302', 'naruto.core.swf'),
                            ('PT_NarutoAlpha9.44Build300', 'naruto.include.swf'),
                            ('PT_NarutoAlpha9.24Build301', 'naruto.ui.swf'),
                            ('PT_NarutoAlpha9.07Build301', 'naruto.exui.swf')]:
            with self.subTest(module=module):
                source = (ROOT / 'cdn_full' / tag / 'flash/core' / module).read_bytes()
                output = normalize_swf(source)
                self.assertEqual(output[:3], b'FWS')
                self.assertEqual(len(output), int.from_bytes(output[4:8], 'little'))

    def test_truncated_legacy_header_rejected(self):
        with self.assertRaises(ValueError):
            normalize_swf(b'ZWS\x00\xff\xff\xff\xff')

    def test_login_overlay_removes_development_hosts(self):
        source = (ROOT / 'cdn_full/PT_NarutoAlpha9.19Build301/flash/core/LoginConfig.xml').read_bytes()
        document = ET.fromstring(zlib.decompress(local_login_config(source, 'http://127.0.0.1:8767')))
        links = document.findall('LinkInfo')
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].get('ip'), '127.0.0.1')
        self.assertEqual(document.find('localResPath').get('resPathAssets'), 'http://127.0.0.1:8767')

    def test_resource_server_serves_entry_and_rejects_unknown_path(self):
        entry = ROOT / 'cdn_full/PT_NarutoAlpha9.44Build300/entry.swf'
        server = make_server({'/entry.swf': entry}, 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f'http://127.0.0.1:{server.server_port}'
            with urlopen(origin + '/entry.swf') as response:
                self.assertEqual(response.read(), entry.read_bytes())
            with self.assertRaises(HTTPError) as error:
                urlopen(origin + '/not-in-catalog')
            self.assertEqual(error.exception.code, 404)
            error.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == '__main__':
    unittest.main()
