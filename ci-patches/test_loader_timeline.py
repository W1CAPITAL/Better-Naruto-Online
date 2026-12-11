import json
import tempfile
import unittest
from pathlib import Path

from inspector_core import CaptureSession
from flash_cache import FlashCacheCollector, extract_swf_assets, find_obfuscated_swf_candidates


class FlashLoaderTimelineTests(unittest.TestCase):
    def make_session(self, updates=None):
        return CaptureSession(
            save_assets=False,
            save_api_bodies=False,
            monitor_sockets=False,
            on_update=(updates.append if updates is not None else None),
        )

    def test_completed_swf_is_recorded_with_path_status_and_duration(self):
        session = self.make_session()
        session.handle_event("Network.requestWillBeSent", {
            "requestId": "swf-1", "timestamp": 10.0, "type": "Other",
            "request": {"url": "https://gamebox3.narutowebgame.com/flash/server/NarutoServer.swf", "method": "GET", "headers": {}}
        })
        session.handle_event("Network.responseReceived", {
            "requestId": "swf-1", "timestamp": 10.25,
            "response": {"status": 200, "mimeType": "application/x-shockwave-flash", "headers": {}}
        })
        session.handle_event("Network.loadingFinished", {"requestId": "swf-1", "timestamp": 10.8, "encodedDataLength": 8192})
        timeline = session.loader_timeline()
        self.assertEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["path"], "/flash/server/NarutoServer.swf")
        self.assertEqual(timeline[0]["state"], "completed")
        self.assertEqual(timeline[0]["status"], 200)
        self.assertEqual(timeline[0]["duration_ms"], 800)
        self.assertEqual(timeline[0]["bytes"], 8192)
        session.stop()

    def test_failed_swf_is_recorded_with_error(self):
        session = self.make_session()
        session.handle_event("Network.requestWillBeSent", {
            "requestId": "swf-2", "timestamp": 20.0, "type": "Other",
            "request": {"url": "https://gamebox3.narutowebgame.com/flash/hud/ScreenWaterGame.swf", "method": "GET", "headers": {}}
        })
        session.handle_event("Network.loadingFailed", {
            "requestId": "swf-2", "timestamp": 21.0, "errorText": "net::ERR_TIMED_OUT"
        })
        timeline = session.loader_timeline()
        self.assertEqual(timeline[0]["state"], "failed")
        self.assertEqual(timeline[0]["error"], "net::ERR_TIMED_OUT")
        self.assertEqual(timeline[0]["duration_ms"], 1000)
        session.stop()

    def test_loader_timeline_includes_config_audio_and_images_but_not_login_urls(self):
        session = self.make_session()
        resources = [
            ("cfg", "/config/props/NinjaPropsPropertyFiveConfigCFG.cfg", "Other"),
            ("music", "/audio/battle/theme.mp3", "Media"),
            ("image", "/images/ninja.png", "Image"),
            ("login", "/passport/login", "XHR"),
        ]
        for request_id, path, kind in resources:
            session.handle_event("Network.requestWillBeSent", {
                "requestId": request_id, "timestamp": 30.0, "type": kind,
                "request": {"url": "https://gamebox3.narutowebgame.com" + path, "method": "GET", "headers": {}}
            })
            session.handle_event("Network.loadingFinished", {"requestId": request_id, "timestamp": 30.1, "encodedDataLength": 100})
        paths = [item["path"] for item in session.loader_timeline()]
        self.assertIn("/config/props/NinjaPropsPropertyFiveConfigCFG.cfg", paths)
        self.assertIn("/audio/battle/theme.mp3", paths)
        self.assertIn("/images/ninja.png", paths)
        self.assertNotIn("/passport/login", paths)
        session.stop()

    def test_report_and_export_include_loader_timeline(self):
        session = self.make_session()
        session.handle_event("Network.requestWillBeSent", {
            "requestId": "swf-3", "timestamp": 1.0, "type": "Other",
            "request": {"url": "https://gamebox3.narutowebgame.com/flash/server/NarutoServer.swf", "method": "GET", "headers": {}}
        })
        session.handle_event("Network.loadingFinished", {"requestId": "swf-3", "timestamp": 1.5, "encodedDataLength": 400})
        self.assertIn("TIMELINE DO CARREGADOR FLASH", session.summary_text())
        with tempfile.TemporaryDirectory() as folder:
            saved = session.save(folder)
            loader_file = saved / "loader_events.json"
            self.assertTrue(loader_file.is_file())
            data = json.loads(loader_file.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["path"], "/flash/server/NarutoServer.swf")
        session.stop()

    def test_obfuscated_swf_signature_is_detected_without_decoding(self):
        marker = b"ZWS\x00\xff\xff\xff\xff"
        blob = b"cache-header" + marker + b"opaque-payload"
        self.assertEqual(find_obfuscated_swf_candidates(blob), [len(b"cache-header")])

    def test_obfuscated_swf_response_is_saved_as_raw_candidate(self):
        session = self.make_session()
        record = {
            "path": "/flash/server/NarutoServer.swf",
            "asset_ext": ".swf",
            "mime_type": "application/x-shockwave-flash",
        }
        payload = b"ZWS\x00\xff\xff\xff\xff" + bytes(range(20))
        with tempfile.TemporaryDirectory() as folder:
            session.capture_dir = Path(folder)
            session._save_static_asset(record, payload)
            self.assertTrue(record["asset_saved"])
            self.assertTrue(record["asset_obfuscated"])
            saved = Path(folder) / record["asset_file"]
            self.assertTrue(saved.name.endswith(".swf.obfuscated"))
            self.assertEqual(saved.read_bytes(), payload)
        session.stop()

    def test_standard_zws_resource_is_preserved_from_cache_blob(self):
        compressed = b"12345"
        zws = b"ZWS\x0d" + (4096).to_bytes(4, "little") + len(compressed).to_bytes(4, "little") + compressed
        found = list(extract_swf_assets(b"cache-prefix" + zws))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1], zws)

    def test_cache_scanner_counts_fake_naruto_swf_without_guessing_blob_length(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "cache"
            root.mkdir()
            marker = b"ZWS\x00\xff\xff\xff\xff"
            (root / "entry.bin").write_bytes(b"cache-prefix" + marker + bytes(range(30)))
            collector = FlashCacheCollector(Path(folder) / "capture", roots=[root])
            self.assertEqual(collector.scan_once(), 0)
            summary = collector.summary()
            self.assertEqual(summary["obfuscated_candidates"], 1)
            self.assertEqual(summary["assets_count"], 0)
            self.assertIn("tamanho do SWF nao inferido", summary["obfuscated_records"][0]["note"])

    def test_completed_swf_emits_a_live_loader_update(self):
        updates = []
        session = self.make_session(updates)
        session.handle_event("Network.requestWillBeSent", {
            "requestId": "swf-live", "timestamp": 2.0, "type": "Other",
            "request": {"url": "https://gamebox3.narutowebgame.com/flash/server/NarutoServer.swf", "method": "GET", "headers": {}}
        })
        session.handle_event("Network.loadingFinished", {"requestId": "swf-live", "timestamp": 2.2, "encodedDataLength": 500})
        self.assertTrue(any("SWF concluido: /flash/server/NarutoServer.swf" in item for item in updates))
        session.stop()


if __name__ == "__main__":
    unittest.main()
