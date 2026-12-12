import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from world import World
from server import make_server


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.world=World(Path(self.temp.name)/'world.db')
        self.player=self.world.create('Jogador')
        self.id=self.player['id']; self.token=self.player['token']
        self.server=make_server(self.world,0)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.02},daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
        self.base=f'http://127.0.0.1:{self.server.server_port}'

    def close_server(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(2)

    def req(self,path='/v1/state',body=None,token=None,extra_headers=None):
        headers={'Authorization':f'Bearer {self.token if token is None else token}', 'X-Character-Id':self.id}
        headers.update(extra_headers or {})
        data=None if body is None else json.dumps(body).encode()
        if data is not None: headers['Content-Type']='application/json'
        req=Request(self.base+path,data=data,headers=headers)
        try:
            with urlopen(req,timeout=3) as r: return r.status,json.load(r)
        except HTTPError as e:
            with e: return e.code,json.load(e)

    def test_server_listens_only_on_loopback(self):
        self.assertEqual(self.server.server_address[0],'127.0.0.1')

    def test_valid_token_reads_state_and_no_secret(self):
        status,p=self.req()
        self.assertEqual(status,200)
        self.assertEqual(p['id'],self.id)
        self.assertNotIn('token',p)

    def test_wrong_token_denied(self):
        self.assertEqual(self.req(token='invalid')[0],401)

    def test_admin_routes_absent(self):
        self.assertEqual(self.req('/v1/admin',{'ryos':500})[0],404)

    def test_player_cannot_supply_admin_fields(self):
        self.assertEqual(self.req('/v1/move',{'direction':'leste','speed':4})[0],400)
        self.assertEqual(self.world.get(self.id)['x'],50)

    def test_live_client_observes_balance_speed_and_teleport(self):
        self.world.set_balance(self.id,'lingotes',12,'teste')
        self.world.set_speed(self.id,3,'teste')
        self.world.teleport(self.id,'floresta',10,10,'teste')
        status,p=self.req('/v1/move',{'direction':'leste'})
        self.assertEqual(status,200)
        self.assertEqual((p['map'],p['x'],p['balances']['lingotes']),('floresta',13,12))

    def test_unlock_and_relock_observed_through_api(self):
        self.assertEqual(self.req('/v1/enter',{'system':'loja'})[0],409)
        self.world.set_system(self.id,'loja',True,'teste')
        self.assertEqual(self.req('/v1/enter',{'system':'loja'}),(200,{'system':'loja','visits':1}))
        self.world.set_system(self.id,'loja',False,'teste')
        self.assertEqual(self.req('/v1/enter',{'system':'loja'})[0],409)

    def test_rotated_token_invalidates_old_token(self):
        new=self.world.rotate_token(self.id,'teste')
        self.assertEqual(self.req()[0],401)
        self.assertEqual(self.req(token=new)[0],200)

    def test_external_origin_is_rejected(self):
        self.assertEqual(self.req(extra_headers={'Origin':'https://example.com'})[0],403)

    def test_purchase_deducts_actual_persistent_balance(self):
        self.world.set_balance(self.id,'ryos',50,'teste')
        self.world.set_system(self.id,'loja',True,'teste')
        status,p=self.req('/v1/buy',{'item':'pocao'})
        self.assertEqual(status,200)
        self.assertEqual(p['balances']['ryos'],25)
        self.assertEqual(self.world.get(self.id)['inventory']['pocao'],1)
