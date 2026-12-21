from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from luna_resources import IndexedResources, MARKER, ensure_runtime


class ResourceTests(TestCase):
    def test_preload_resumes_by_index_and_preserves_free_space(self):
        from luna_resources import PREFETCH
        from threading import Event
        marker=self.root/PREFETCH
        marker.touch()
        with mock.patch('luna_resources.ReferenceReader') as reader, \
                mock.patch('luna_resources.shutil.disk_usage') as usage, \
                mock.patch.object(self.index.cache,'download',return_value=b'<cfg/>') as download:
            reader.return_value.entries.return_value=[('example',self.key[1:]),('example','skip.bat')]
            usage.return_value.free=1
            self.index.warm_library(Event())
            download.assert_not_called()
            self.assertTrue(marker.exists())
            usage.return_value.free=12*1024**3
            self.index.warm_library(Event())
            marker.touch()
            self.index.warm_library(Event())
            download.assert_called_once_with('example'+self.key)
            self.assertFalse(marker.exists())

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / MARKER).touch()
        self.index = IndexedResources(self.root)
        self.key = '/config/world/SceneCFG.xml'
        self.path = self.root/'cdn_full'/'example'/self.key[1:]
        self.index[self.key] = self.path

    def test_parallel_cache_and_unknown_request(self):
        with mock.patch.object(self.index.cache, 'download', return_value=b'<cfg/>') as request:
            self.assertIsNone(self.index.fetch('/arbitrary.xml'))
            request.assert_not_called()
            with ThreadPoolExecutor(6) as pool:
                paths = list(pool.map(self.index.fetch, [self.key]*12))
            self.assertEqual(set(paths), {self.path})
            request.assert_called_once_with('example'+self.key)
            self.assertEqual(self.path.read_bytes(), b'<cfg/>')

    def test_bad_response_never_installed(self):
        with mock.patch.object(self.index.cache, 'download', return_value=b'<html>erro</html>'), mock.patch('time.sleep'):
            with self.assertRaises(ValueError):
                self.index.fetch(self.key)
            self.assertFalse(self.path.exists())
            self.assertFalse(list(self.root.rglob('*.part')))

    def test_no_exec_or_path_escape(self):
        with mock.patch.object(self.index.cache, 'download') as request:
            for name in ('script.bat','../outside.xml'):
                with self.assertRaises(ValueError):
                    self.index.cache.ensure(self.root/'cdn_full'/name)
            request.assert_not_called()

    def test_existing_install_is_untouched(self):
        (self.root/MARKER).unlink()
        offline = IndexedResources(self.root)
        offline[self.key] = self.path
        self.assertIsNone(offline.cache)
        self.assertEqual(offline.fetch(self.key), self.path)
        client = self.root/'NarutoOnline_Game'
        client.mkdir()
        (client/'libcef.dll').write_bytes(b'original')
        ensure_runtime(self.root)
        self.assertEqual((client/'libcef.dll').read_bytes(), b'original')

    def test_reject_incomplete_or_wrong_vendor_installer(self):
        from io import BytesIO
        from hashlib import sha256
        from luna_resources import verified_copy
        expected=sha256(b'client').hexdigest()
        for n,raw in enumerate((b'wrong!',b'clien',b'clients')):
            with self.assertRaises(ValueError):
                verified_copy(BytesIO(raw),self.root/str(n),6,expected)
        verified_copy(BytesIO(b'client'),self.root/'OK',6,expected)
        self.assertEqual((self.root/'OK').read_bytes(),b'client')
