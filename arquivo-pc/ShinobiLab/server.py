"""HTTP API for the independent local training simulation."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import sys

from lab import COINS, FLAGS, ITEMS, Store, change


def make_server(store, token, port):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'ShinobiLab/1.0'
        sys_version = ''

        def respond(self, status, data):
            body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def authorized(self):
            if self.headers.get('X-Local-Token') != token:
                self.respond(401, {'error': 'Token local inválido.'})
                return False
            return True

        def do_GET(self):
            if not self.authorized():
                return
            if self.path != '/state':
                self.respond(404, {'error': 'Rota desconhecida.'})
                return
            try:
                self.respond(200, store.read())
            except (OSError, ValueError, sqlite3.Error) as error:
                self.respond(500, {'error': str(error)})

        def do_POST(self):
            if not self.authorized():
                return
            if self.path != '/command':
                self.respond(404, {'error': 'Rota desconhecida.'})
                return
            if self.headers.get('Content-Type') != 'application/json':
                self.respond(415, {'error': 'Use application/json.'})
                return
            try:
                length = int(self.headers.get('Content-Length', '-1'))
                if not 0 <= length <= 4096:
                    raise ValueError('Corpo inválido ou maior que 4096 bytes.')
                request = json.loads(self.rfile.read(length))
                if not isinstance(request, dict) or set(request) - {'command', 'key', 'value'}:
                    raise ValueError('Comando inválido.')
                command = request.get('command')
                allowed = {'set', 'flag', 'item', 'unlock', 'recruit', 'buy', 'battle',
                           'step', 'shinobi', 'reward', 'fill', 'complete', 'mission'}
                if command not in allowed:
                    raise ValueError('Comando desconhecido.')
                key, value = request.get('key'), request.get('value')
                if command == 'flag' and (key not in FLAGS or type(value) is not bool):
                    raise ValueError('Flag inválida.')
                if command == 'set' and key not in COINS + ('level', 'xp', 'strength', 'damage', 'max_hp', 'health', 'max_health'):
                    raise ValueError('Campo desconhecido.')
                if command == 'item' and key not in ITEMS:
                    raise ValueError('Item desconhecido.')
                result = store.mutate(command, lambda state: change(state, command, key, value))
                self.respond(200, result)
            except (ValueError, TypeError) as error:
                self.respond(400, {'error': str(error)})
            except (OSError, sqlite3.Error) as error:
                self.respond(500, {'error': str(error)})

        def log_message(self, format, *args):
            print('%s %s' % (self.address_string(), format % args), file=sys.stderr)

    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Servidor do treino local, sem conexão com S889.')
    parser.add_argument('--db', type=Path, default=Path(__file__).resolve().parent / 'data' / 'lab.sqlite3')
    parser.add_argument('--port', type=int, default=8766)
    parser.add_argument('--token', required=True, help='Token local enviado no cabeçalho X-Local-Token')
    args = parser.parse_args(argv)
    if not args.token or not 1 <= args.port <= 65535:
        parser.error('Informe token não vazio e porta entre 1 e 65535.')
    store = Store(args.db)
    store.init()
    with make_server(store, args.token, args.port) as server:
        print(f'Treino local em http://127.0.0.1:{args.port}', file=sys.stderr)
        server.serve_forever()


if __name__ == '__main__':
    main()
