import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
from accounts import Account, export_profile
from local_protocol import LocalProtocol, CHAT, number, fields, blob, PING
from test_local_protocol import request


class LunaTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / 'local.sqlite3'
        self.game = LocalProtocol(self.path)
        self.game.register({1:2,2:b'Lua',3:1})
        self.game.world()
        self.row = dict(id=7,nickname='Lua',category=2,token='b'*64,rev=0,save=None)
        self.account = Account('https://example.invalid',self.row,b'k'*32)
        self.account.path = self.path
        self.account.chat_lock = threading.Lock()
        self.game.account = self.account

    @patch('accounts.remote')
    def test_chat_native_packets(self,remote):
        session = dict(authenticated=True,in_world=True)
        scene = self.game.world()['scene']
        outbound = request(CHAT,number(1,2)+number(2,1)+blob(3,'Olá'))
        self.assertEqual(fields(fields(self.game.reply(outbound,session)[38:])[1])[1],0)
        self.assertEqual(remote.call_args.args[2],dict(channel=2,scene=scene,body='Olá'))
        remote.return_value = {'messages':[
            dict(id=1,channel=2,scene=scene+1,body='Olá',sender=8,nickname='Lua'),
            dict(id=2,channel=9,scene=scene,body='Oi',sender=9,nickname='Sol'),
            dict(id=3,channel=9,scene=scene+1,body='Outra cena',sender=10,nickname='Terra')]}
        import live_chat
        for event in remote.return_value['messages']:
            live_chat.receive(self.account,event)
        events=self.game.notifications(request(PING),session)
        self.assertEqual(len(events),2)
        for packet in events:
            self.assertEqual(struct.unpack_from('>I',packet,6)[0],198402)
        first,second=[fields(p[38:]) for p in events]
        self.assertEqual((first[1],first[3],fields(first[5])[1]),(2,'Olá'.encode(),1))
        self.assertEqual((second[1],second[4],fields(second[5])[1]),(9,b'Sol',9))
        self.assertFalse(self.game.notifications(request(PING),session))

    @patch('accounts.remote')
    def test_chat_refuses_invalid_text(self,remote):
        for channel,body in [(6,b'private'),(2,b'<b>'),(9,b''),(9,b'a'*181)]:
            with self.assertRaises(ValueError):
                self.account.send_text({1:channel,2:1,3:body},1)
        remote.assert_not_called()

    @patch('accounts.remote')
    def test_sync_roundtrip_and_rejected_mutation(self,remote):
        remote.return_value={'rev':1}
        self.account.flush()
        self.account.flush()
        self.assertEqual(remote.call_count,1)
        data = remote.call_args.args[2]['save']
        state=json.loads(data['payload'])['state']
        self.assertEqual((state['level'],state['yuanbao'],state['dianquan']),(1,0,0))
        new = Account(self.account.origin,dict(self.row,rev=1,save=data),self.account.key)
        self.assertEqual(export_profile(new.install(self.root,None)),export_profile(self.path))
        data['payload']+=' '
        with self.assertRaises(ValueError):
            new.install(self.root,None)
        self.assertEqual(self.game.character()[0],'Lua')
