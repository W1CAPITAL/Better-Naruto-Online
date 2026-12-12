"""Local development player API. No remote admin endpoint or external game connection."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from world import World, WorldError

PORT = 8765
ROUTES = {'/v1/move': ('direction','move'), '/v1/enter': ('system','enter_system'), '/v1/buy': ('item','buy')}


def make_server(world, port=PORT):
    class Handler(BaseHTTPRequestHandler):
        server_version='LocalWorld/1.0'
        sys_version=''

        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def log_message(self, fmt, *args):
            pass

        def send_json(self,status,payload):
            raw=json.dumps(payload,ensure_ascii=False,allow_nan=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Connection','close')
            self.end_headers()
            self.wfile.write(raw)
            self.close_connection=True

        def fail(self,status,message):
            self.send_json(status,{'error':message})

        def guard(self):
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}' or self.headers.get('Origin') is not None:
                self.fail(403,'Origem nao permitida. Use o cliente local.'); return None
            player_id=self.headers.get('X-Character-Id','')
            auth=self.headers.get('Authorization','')
            if not auth.startswith('Bearer ') or not world.authenticate(player_id,auth[7:]):
                self.fail(401,'Credenciais invalidas.'); return None
            return player_id

        def do_GET(self):
            player_id=self.guard()
            if player_id is None: return
            if self.path != '/v1/state': self.fail(404,'Rota inexistente.'); return
            self.send_json(200,world.get(player_id))

        def do_POST(self):
            player_id=self.guard()
            if player_id is None: return
            if self.path not in ROUTES: self.fail(404,'Rota inexistente.'); return
            if self.headers.get_content_type() != 'application/json': self.fail(415,'Use JSON.'); return
            if self.headers.get('Transfer-Encoding') is not None: self.fail(400,'Transferencia nao aceita.'); return
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 1<=n<=4096: raise ValueError
                data=json.loads(self.rfile.read(n).decode('utf-8'))
                field,method=ROUTES[self.path]
                if not isinstance(data,dict) or set(data)!={field} or not isinstance(data[field],str) or not 1<=len(data[field])<=64: raise ValueError
            except (ValueError,UnicodeError,TimeoutError):
                self.fail(400,'Corpo da requisicao invalido.'); return
            try:
                result=getattr(world,method)(player_id,data[field])
            except WorldError as e:
                self.fail(409,str(e)); return
            self.send_json(200,result)

        def do_OPTIONS(self): self.fail(405,'Metodo nao permitido.')
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.daemon_threads=True
    return server


def main():
    try:
        with make_server(World()) as server:
            print(f'Servidor de desenvolvimento local: http://127.0.0.1:{PORT}',flush=True)
            print('Banco proprio. Nenhuma conexao com outros servidores. Ctrl+C para sair.',flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        print('\nServidor encerrado.')
    except OSError as e:
        print(f'Falha ao iniciar: {e}. Verifique se ja existe uma instancia aberta.')
        return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
