import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from lab import Store
from server import make_server


class LocalServerTest(unittest.TestCase):
    def test_health_and_god_persist_independently(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / 'lab.sqlite3')
            store.init()
            server = make_server(store, 'test-token', 0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f'http://127.0.0.1:{server.server_port}'

            def send(command, key=None, value=None):
                body = json.dumps({'command': command, 'key': key, 'value': value}).encode()
                request = Request(base + '/command', data=body,
                                  headers={'Content-Type': 'application/json',
                                           'X-Local-Token': 'test-token'})
                with urlopen(request) as response:
                    return json.load(response)

            try:
                with self.assertRaises(HTTPError) as response:
                    urlopen(base + '/state')
                self.assertEqual(response.exception.code, 401)
                response.exception.close()
                self.assertEqual(send('mission', value=10)['health'], 290)
                self.assertEqual(send('flag', 'infinite_health', True)['health'], 300)
                self.assertEqual(send('mission', value=1000)['health'], 300)
                send('unlock')
                send('battle', 1000, 200)
                self.assertEqual(send('step')['hp'], 0)
                self.assertEqual(Store(store.path).read()['health'], 300)
                self.assertEqual(Store(store.path).read()['battle']['status'], 'lost')
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


if __name__ == '__main__':
    unittest.main()
