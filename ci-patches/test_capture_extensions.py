import json
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest.mock import patch

from inspector_core import CaptureSession, ProcessSocketMonitor, safe_static_asset, sanitize_url
from flash_cache import FlashCacheCollector, extract_swf_assets


class CaptureUpgradeTests(unittest.TestCase):
    def test_static_filter_accepts_js_css_and_flash_assets(self):
        for path in ("/static/app.js", "/static/game.css", "/assets/main.swf", "/assets/main.swc"):
            with self.subTest(path=path):
                self.assertTrue(safe_static_asset("https://gamebox3.narutowebgame.com" + path, True))

    def test_mime_type_can_identify_swf_without_extension(self):
        self.assertTrue(safe_static_asset(
            "https://gamebox3.narutowebgame.com/resource?id=9", True,
            "application/x-shockwave-flash", "Other"))

    def test_api_php_and_javascript_api_are_body_candidates_but_cloudflare_is_not(self):
        self.assertTrue(CaptureSession._is_api_body_candidate({
            "mime_type": "text/javascript", "path": "/api/game/gbox-news", "resource_type": "Script"}))
        self.assertTrue(CaptureSession._is_api_body_candidate({
            "mime_type": "text/html", "path": "/lunbo/weget/api.php", "resource_type": "Other"}))
        self.assertFalse(CaptureSession._is_api_body_candidate({
            "mime_type": "text/plain", "path": "/cdn-cgi/challenge-platform/h/b/jsd/oneshot/opaque", "resource_type": "XHR"}))

    def test_jsonp_response_is_saved_as_sanitized_json(self):
        session = CaptureSession()
        record = {"kind": "http", "host": "odp3.oasgames.com", "path": "/api/game/gbox-news"}
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session._save_api_response(record, b'callback({"news":[{"id":4}],"token":"secret"});')
            saved = json.loads((Path(folder) / record["response_body_file"]).read_text(encoding="utf-8"))
            self.assertEqual(saved["news"][0]["id"], 4)
            self.assertEqual(saved["token"], "[REDACTED]")
        session.stop()

    def test_request_body_is_recovered_when_cdp_only_reports_has_post_data(self):
        session = CaptureSession()

        class FakeClient:
            def command(self, method, params, timeout=5):
                if method == "Network.getRequestPostData":
                    return {"postData": '{"action":"finishQuest","questId":812,"token":"secret"}'}
                if method == "Network.disable":
                    return {}
                raise AssertionError(method)
            def close(self):
                return None

        session.client = FakeClient()
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session.handle_event("Network.requestWillBeSent", {
                "requestId": "request-1", "timestamp": 1.0, "type": "XHR",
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

    def test_javascript_asset_redacts_embedded_tokens(self):
        session = CaptureSession()
        record = {"path": "/static/config.js", "mime_type": "application/javascript"}
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session._save_static_asset(record, b'window.cfg={"token":"private-token","level":86};')
            saved = (Path(folder) / record["asset_file"]).read_text(encoding="utf-8")
            self.assertIn('"level":86', saved)
            self.assertIn("[REDACTED]", saved)
            self.assertNotIn("private-token", saved)
        session.stop()

    def test_export_zip_contains_asset_files_and_manifest(self):
        session = CaptureSession()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "work"
            (source / "assets").mkdir(parents=True)
            (source / "assets" / "image.png").write_bytes(b"PNG asset bytes")
            session.capture_dir = source
            session.records.append({"kind": "http", "asset_saved": True, "asset_file": "assets/image.png", "asset_size": 15})
            with patch.dict("os.environ", {"LOCALAPPDATA": str(Path(folder) / "local"), "HOME": folder}):
                archive_path = Path(folder) / "capture.zip"
                session.export_zip(archive_path)
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
                self.assertTrue(any(name.endswith("assets/image.png") for name in names))
                manifest_name = next(name for name in names if name.endswith("manifest.json"))
                manifest = json.loads(archive.read(manifest_name).decode("utf-8"))
                self.assertIn("assets/image.png", [item["path"] for item in manifest["files"]])
                self.assertEqual(manifest["missing_references"], [])
        session.stop()

    def test_cloudflare_challenge_path_is_redacted(self):
        safe = sanitize_url("https://gamebox3.narutowebgame.com/cdn-cgi/challenge-platform/h/b/jsd/oneshot/long-secret-proof")
        self.assertEqual(safe["path"], "/cdn-cgi/challenge-platform/:redacted")
        self.assertNotIn("long-secret-proof", str(safe))

    def test_tcp_export_omits_local_interface_ip(self):
        class FakeProcess:
            pid = 44
            info = {"name": "Naruto Online.exe"}
            def net_connections(self, kind="inet"):
                local = type("Address", (), {"ip": "2001:db8::1234", "port": 9222})()
                remote = type("Address", (), {"ip": "127.0.0.1", "port": 64076})()
                return [type("Connection", (), {"laddr": local, "raddr": remote, "status": "ESTABLISHED"})()]

        class FakePsutil:
            AccessDenied = PermissionError
            NoSuchProcess = ProcessLookupError
            ZombieProcess = ProcessLookupError
            @staticmethod
            def process_iter(fields):
                return [FakeProcess()]

        import inspector_core
        with patch.object(inspector_core, "psutil", FakePsutil):
            result = ProcessSocketMonitor(lambda _items: None)._snapshot()
        self.assertEqual(len(result), 1)
        self.assertNotIn("local_ip", result[0])
        self.assertEqual(result[0]["local_port"], 9222)
        self.assertNotIn("2001:db8::1234", str(result))

    def test_swf_extractor_finds_fws_and_cws_inside_cache_blob(self):
        fws = b"FWS\x09" + (11).to_bytes(4, "little") + b"abc"
        cws = b"CWS\x09" + (11).to_bytes(4, "little") + zlib.compress(b"abc")
        found = list(extract_swf_assets(b"cache-prefix" + fws + b"padding" + cws))
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0][1], fws)
        self.assertEqual(found[1][1], cws)

    def test_flash_cache_collector_saves_only_recognizable_swf(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "cache"
            root.mkdir()
            swf = b"FWS\x09" + (12).to_bytes(4, "little") + b"data"
            (root / "entry.bin").write_bytes(b"cache-prefix" + swf)
            (root / "cookies.bin").write_bytes(b"session=secret")
            collector = FlashCacheCollector(Path(folder) / "capture", roots=[root])
            self.assertEqual(collector.scan_once(), 1)
            files = list((Path(folder) / "capture" / "assets" / "flash_cache").glob("*.swf"))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_bytes(), swf)


if __name__ == "__main__":
    unittest.main()
