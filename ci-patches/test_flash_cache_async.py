import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from flash_cache import FlashCacheCollector
from inspector_core import CaptureSession


class FlashCacheAsyncTests(unittest.TestCase):
    def test_start_runs_initial_cache_scan_off_the_calling_thread(self):
        collector = FlashCacheCollector(Path("capture"), roots=[])
        scan_started = threading.Event()
        release_scan = threading.Event()
        scan_threads = []

        def slow_scan():
            scan_threads.append(threading.current_thread().name)
            scan_started.set()
            release_scan.wait(2)
            return 0

        with patch.object(collector, "scan_once", side_effect=slow_scan):
            caller = threading.current_thread().name
            collector.start()
            self.assertTrue(scan_started.wait(1))
            self.assertNotEqual(scan_threads[0], caller)
            release_scan.set()
            collector.stop()

    def test_socket_monitor_is_disabled_by_default(self):
        session = CaptureSession()
        self.assertFalse(session.monitor_sockets)
        session.stop()


if __name__ == "__main__":
    unittest.main()
