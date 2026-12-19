import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.request import urlopen
from threading import Thread
import socket

from diagnostics import Diagnostics
from game_server import GameServer
from run import make_server
from local_protocol import blob, PT_LOGIN, PING
from test_local_protocol import request
import struct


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


class DiagnosticsTests(unittest.TestCase):
    def test_snapshot_retries_while_reader_has_file_open(self):
        with TemporaryDirectory() as tmp:
            d = Diagnostics(tmp)
            d.save()
            d.issue('test')
            replace = Path.replace
            retries = [PermissionError()] * 4
            def locked(source, dest):
                if retries:
                    raise retries.pop()
                return replace(source, dest)
            with patch.object(Path, 'replace', locked), patch('diagnostics.time.sleep'):
                d.save()
            self.assertEqual(json.loads((Path(tmp)/'diagnostico.json').read_text())['counts'], {'test':1})
            self.assertFalse(list(Path(tmp).glob('*.tmp')))

    def test_report_is_per_request_and_redacts_payloads(self):
        with TemporaryDirectory() as tmp:
            d = Diagnostics(tmp)
            for i in (1,2):
                d.event(dict(t='frame',cid=1,cmd=201729,index=i,payload_hex='SECRET'))
            d.event(dict(t='reply',cid=1,cmd=201729,index=1))
            self.assertEqual(d.report()['pending'][0]['index'],2)
            d.event(dict(t='unhandled',cid=1,cmd=201729,index=2))
            (Path(tmp)/'cef.log').write_bytes(b'BNO_RPC_ERROR cmd=458754 idx=33 phase=decode-message Ref\n')
            d.save()
            d.save()
            data=(Path(tmp)/'diagnostico.json').read_text(encoding='utf8')
            self.assertNotIn('SECRET',data)
            self.assertEqual(json.loads(data)['counts'],{'client_error':1,'unhandled':1})
            self.assertEqual(d.report()['pending'],[])

    def test_unknown_and_malformed_do_not_swallow_next_frame(self):
        with TemporaryDirectory() as tmp:
            game=GameServer(port=0,log_path=Path(tmp)/'game.log.jsonl')
            game.start()
            try:
                with socket.create_connection(game._sock.getsockname(),timeout=6) as conn:
                    conn.sendall(request(PT_LOGIN,blob(1,game.protocol.token)))
                    receive_frame(conn)
                    conn.sendall(request(12345678)+request(PING,b'\x08')+request(PING))
                    response=receive_frame(conn)
                    self.assertEqual(response[38:],bytes.fromhex('0a020800'))
                web=make_server({},0,diagnostics=game.diagnostics)
                thread=Thread(target=web.serve_forever,daemon=True)
                thread.start()
                try:
                    with urlopen(f'http://127.0.0.1:{web.server_port}/status') as f:
                        r=json.load(f)
                    self.assertEqual(r['counts']['unhandled'],1)
                    self.assertEqual(r['counts']['handler_error'],1)
                    self.assertNotIn(game.protocol.token,json.dumps(r))
                finally:
                    web.shutdown()
                    thread.join(3)
                    web.server_close()
            finally:
                game.stop()

