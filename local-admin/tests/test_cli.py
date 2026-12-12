import tempfile
import unittest
import threading
from pathlib import Path
from world import World
from server import make_server
from admin import menu
from player import LocalClient, ClientError

class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.world=World(Path(self.temp.name)/'local.sqlite3')
        self.p=self.world.create('Teste')

    def test_admin_menu_changes_all_four_controls(self):
        answers=iter(['2',self.p['id'],'3','lingotes','500','teste', '4','2','teste','5','floresta','15','20','teste','6','loja','s','teste','0'])
        output=[]
        menu(self.world,lambda prompt:next(answers),output.append)
        p=self.world.get(self.p['id'])
        self.assertEqual((p['balances']['lingotes'],p['speed'],p['map'],p['x'],p['y'],p['systems']['loja']),(500,2,'floresta',15,20,True))

    def test_player_client_observes_admin_changes(self):
        server=make_server(self.world,0)
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.02},daemon=True);thread.start()
        try:
            c=LocalClient(self.p['id'],self.p['token'],server.server_port)
            self.assertEqual(c.state()['x'],50)
            self.world.set_speed(self.p['id'],4,'teste')
            self.assertEqual(c.move('leste')['x'],54)
            with self.assertRaises(ClientError): c.enter('loja')
            self.world.set_system(self.p['id'],'loja',True,'teste')
            self.assertEqual(c.enter('loja')['visits'],1)
            other=self.world.create('Outro')
            with self.assertRaises(ClientError): LocalClient(other['id'],self.p['token'],server.server_port).state()
        finally:
            server.shutdown();server.server_close();thread.join(2)
