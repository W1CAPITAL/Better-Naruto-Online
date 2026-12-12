"""Independent local player client. Never connects to an external address."""
import json
from getpass import getpass
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from server import PORT

class ClientError(ValueError): pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class LocalClient:
    def __init__(self,player_id,token,port=PORT):
        self.base=f'http://127.0.0.1:{int(port)}';self.headers={'X-Character-Id':player_id,'Authorization':'Bearer '+token,'Content-Type':'application/json'}
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def _call(self,path,body=None):
        data=None if body is None else json.dumps(body).encode('utf-8')
        try:
            with self.opener.open(Request(self.base+path,data=data,headers=self.headers),timeout=5) as r: return json.load(r)
        except HTTPError as e:
            with e:
                try: message=json.load(e).get('error',str(e))
                except (ValueError,AttributeError): message=str(e)
            raise ClientError(message) from None
        except (URLError,TimeoutError) as e: raise ClientError('Servidor local indisponivel: '+str(e)) from None
    def state(self):return self._call('/v1/state')
    def move(self,direction):return self._call('/v1/move',{'direction':direction})
    def enter(self,system):return self._call('/v1/enter',{'system':system})
    def buy(self,item):return self._call('/v1/buy',{'item':item})


def main():
    c=LocalClient(input('ID do personagem: ').strip(),getpass('Token: ').strip())
    print('Cliente do mundo de desenvolvimento. Nao e o cliente Naruto Online.')
    while True:
        try:
            op=input('\n1 Estado | 2 Mover | 3 Entrar em sistema | 4 Comprar item de teste | 0 Sair\nOpcao: ').strip()
            if op=='0':return
            if op=='1': result=c.state()
            elif op=='2':result=c.move(input('norte/sul/leste/oeste: ').strip().lower())
            elif op=='3':result=c.enter(input('Sistema: ').strip().lower())
            elif op=='4':result=c.buy(input('pocao (25 ryos) ou traje_teste (10 cupons): ').strip().lower())
            else:continue
            print(json.dumps(result,indent=2,ensure_ascii=False))
        except ClientError as e: print('Erro: '+str(e))
        except (EOFError,KeyboardInterrupt):return
if __name__=='__main__': main()
