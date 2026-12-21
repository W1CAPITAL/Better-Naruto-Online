import json
from pathlib import Path
import socket
import struct
import tempfile
import unittest

from game_server import GameServer
from local_protocol import LocalProtocol, PT_LOGIN, MOVE, blob, fields
from test_local_protocol import request


def receive_frame(connection):
    def exact(count):
        result = bytearray()
        while len(result) < count:
            chunk = connection.recv(count - len(result))
            if not chunk:
                raise EOFError('Server closed before completing its response')
            result.extend(chunk)
        return bytes(result)
    header = exact(38)
    return header + exact(struct.unpack_from('>I', header, 2)[0])


class MovementSocketTests(unittest.TestCase):
    def test_fragmented_client_packet_is_committed_before_reply(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            server = GameServer(host='127.0.0.1', port=0, log_path=root / 'game.log.jsonl')
            server.start()
            try:
                address = server._sock.getsockname()
                with socket.create_connection(address, timeout=5) as connection:
                    connection.sendall(request(PT_LOGIN, blob(1, server.protocol.token)))
                    self.assertEqual(fields(fields(receive_frame(connection)[38:])[1])[1], 0)
                    server.protocol.register({1: 2, 2: b'SocketTest', 3: 1})
                    fixture = (Path(__file__).parent / 'analysis/fixtures/client-movement-2026-12-18.json')
                    if not fixture.is_file():
                        self.skipTest('Captura privada de movimento indisponível nesta instalação')
                    captures = json.loads(fixture.read_text())
                    capture = next(row for row in captures if row['index'] == 58)
                    packet = request(MOVE, bytes.fromhex(capture['payload_hex']))
                    connection.sendall(packet[:17])
                    connection.settimeout(0.05)
                    with self.assertRaises(socket.timeout):
                        connection.recv(1)
                    connection.settimeout(5)
                    connection.sendall(packet[17:])
                    self.assertEqual(fields(fields(receive_frame(connection)[38:])[1])[1], 0)
                    state = LocalProtocol(root / 'data/account.sqlite3').world()
                    self.assertEqual((state['x'], state['y']), tuple(capture['points'][-1]))
            finally:
                server.stop()


if __name__ == '__main__':
    unittest.main()
