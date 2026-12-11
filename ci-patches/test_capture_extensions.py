import base64
import json
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace

from flash_cache import FlashCacheCollector, extract_swf_assets, inspect_runtime
from inspector_core import CaptureSession, asset_extension, safe_static_asset


class CaptureExtensionTests(unittest.TestCase):
    def test_static_asset_filter_accepts_flash_swc_css_and_rejects_api_assets(self):
        self.assertTrue(safe_static_asset("https://gamebox3.narutowebgame.com/a.swf", True,
                                          "application/x-shockwave-flash", "Other"))
        self.assertTrue(safe_static_asset("https://gamebox3.narutowebgame.com/a.swc", True,
                                          "application/octet-stream", "Other"))
        self.assertTrue(safe_static_asset("https://gamebox3.narutowebgame.com/a.css", True,
                                          "text/css", "Stylesheet"))
        self.assertFalse(safe_static_asset("https://gamebox3.narutowebgame.com/api/player/info", True,
                                           "application/json", "XHR"))

    def test_mime_identifies_swf_without_url_extension(self):
        self.assertEqual(asset_extension("/resource", "application/x-shockwave-flash"), ".swf")
        self.assertTrue(safe_static_asset("https://gamebox3.narutowebgame.com/resource?id=12", True,
                                          "application/x-shockwave-flash", "Other"))

    def test_api_php_and_game_api_paths_are_body_candidates(self):
        self.assertTrue(CaptureSession._is_api_body_candidate({
            "mime_type": "text/javascript", "path": "/api/game/gbox-news", "resource_type": "Script"}))
        self.assertTrue(CaptureSession._is_api_body_candidate({
            "mime_type": "text/html", "path": "/lunbo/weget/api.php", "resource_type": "Other"}))

    def test_extracts_embedded_fws_and_cws(self):
        fws = b"FWS\x09" + (11).to_bytes(4, "little") + b"abc"
        cws = b"CWS\x09" + (11).to_bytes(4, "little") + zlib.compress(b"abc")
        found = list(extract_swf_assets(b"cache-header" + fws + b"padding" + cws))
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0][1], fws)
        self.assertEqual(found[1][1], cws)

    def test_flash_cache_collector_saves_only_swf_payloads(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "cef-cache"
            root.mkdir()
            swf = b"FWS\x09" + (12).to_bytes(4, "little") + b"data"
            (root / "entry.bin").write_bytes(b"cache-header" + swf)
            (root / "cookies.bin").write_bytes(b"account=session-secret; token=secret")
            collector = FlashCacheCollector(Path(folder) / "capture", roots=[root])
            self.assertEqual(collector.scan_once(), 1)
            saved = list((Path(folder) / "capture" / "assets" / "flash_cache").glob("*.swf"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_bytes(), swf)
            self.assertNotIn(b"session-secret", saved[0].read_bytes())

    def test_runtime_diagnostics_do_not_export_full_paths(self):
        class FakeProcess:
            pid = 4242
            info = {"name": "CefSharp.BrowserSubprocess.exe",
                    "cmdline": ["Naruto.exe", "--user-data-dir=C:/Users/Test/CEF",
                                "--remote-debugging-port=9222"],
                    "exe": "C:/Games/Naruto/CefSharp.BrowserSubprocess.exe"}
            def memory_maps(self, grouped=False):
                return [SimpleNamespace(path="C:/Games/Naruto/libcef.dll"),
                        SimpleNamespace(path="C:/Games/Naruto/Plugins/pepflashplayer32.dll")]
        result = inspect_runtime([FakeProcess()])
        self.assertEqual(len(result), 1)
        self.assertIn("pepflashplayer32.dll", result[0]["modules"])
        self.assertIn("user-data-dir", result[0]["cache_flags"])
        self.assertNotIn("C:/Users/Test", str(result))

    def test_request_body_is_retrieved_when_cdp_omits_post_data(self):
        session = CaptureSession()
        class FakeClient:
            def command(self, method, params, timeout=5):
                if method == "Network.getRequestPostData":
                    return {"postData": '{"action":"finishQuest","questId":812,"token":"private"}'}
                raise AssertionError(method)
            def close(self):
                return None
        session.client = FakeClient()
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session.handle_event("Network.requestWillBeSent", {
                "requestId": "request-post-data", "timestamp": 1.0, "type": "XHR",
                "request": {"url": "https://gamebox3.narutowebgame.com/api/quest/finish",
                            "method": "POST", "headers": {"Content-Type": "application/json"},
                            "hasPostData": True}})
            with session.body_futures_lock:
                futures = list(session.body_futures)
            for future in futures:
                future.result(timeout=3)
            record = session.records[0]
            saved = json.loads((Path(folder) / record["request_body_file"]).read_text(encoding="utf-8"))
            self.assertEqual(saved["action"], "finishQuest")
            self.assertEqual(saved["questId"], 812)
            self.assertEqual(saved["token"], "[REDACTED]")
        session.stop()

    def test_jsonp_api_response_is_saved_as_redacted_json(self):
        session = CaptureSession()
        record = {"kind": "http", "host": "odp3.oasgames.com", "path": "/api/game/gbox-news"}
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session._save_api_response(record, b'callback({"news":[{"id":4}],"token":"secret"});')
            saved = json.loads((Path(folder) / record["response_body_file"]).read_text(encoding="utf-8"))
            self.assertEqual(saved["news"][0]["id"], 4)
            self.assertEqual(saved["token"], "[REDACTED]")
        session.stop()

    def test_cdp_saves_flash_swf_response_body(self):
        session = CaptureSession()
        class FakeClient:
            def command(self, method, params, timeout=5):
                if method == "Network.getResponseBody":
                    payload = b"FWS\x09" + (11).to_bytes(4, "little") + b"abc"
                    return {"body": base64.b64encode(payload).decode("ascii"), "base64Encoded": True}
                raise AssertionError(method)
            def close(self):
                return None
        session.client = FakeClient()
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session.handle_event("Network.requestWillBeSent", {
                "requestId": "flash-asset", "timestamp": 1.0, "type": "Other",
                "request": {"url": "https://gamebox3.narutowebgame.com/assets/core.swf",
                            "method": "GET", "headers": {}}})
            session.handle_event("Network.responseReceived", {
                "requestId": "flash-asset",
                "response": {"status": 200, "mimeType": "application/x-shockwave-flash", "headers": {}}})
            session.handle_event("Network.loadingFinished", {"requestId": "flash-asset", "encodedDataLength": 11})
            with session.body_futures_lock:
                futures = list(session.body_futures)
            for future in futures:
                future.result(timeout=3)
            record = session.records[0]
            self.assertTrue(record["asset_saved"])
            self.assertTrue((Path(folder) / record["asset_file"]).read_bytes().startswith(b"FWS"))
        session.stop()

    def test_saved_javascript_redacts_embedded_credentials(self):
        session = CaptureSession()
        record = {"path": "/static/config.js", "asset_ext": ".js", "mime_type": "text/javascript"}
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session._save_static_asset(record, b'window.cfg={"token":"private-token","level":86};')
            saved = (Path(folder) / record["asset_file"]).read_text(encoding="utf-8")
            self.assertIn('"level":86', saved)
            self.assertIn("[REDACTED]", saved)
            self.assertNotIn("private-token", saved)
        session.stop()


if __name__ == "__main__":
    unittest.main()
