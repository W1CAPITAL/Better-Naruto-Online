from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
import tempfile
import time
import unittest
from unittest.mock import patch

from game_server import GameServer
from local_protocol import GET_PLAYER_VIEW, PING, fields
from test_local_protocol import request


class PresenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log = Path(folder.name) / 'game.log.jsonl'
        self.session = {'authenticated': True}
        self.peer = dict(id=2, category=2, name='Player', level=10,
                         scene=2015001, x=500, y=400)

    def test_offline_default(self):
        game = GameServer(log_path=self.log)
        self.assertIsNone(game.protocol.presence)
        self.assertFalse((game.protocol.path.parent / 'luna.key').exists())
        for invalid in ['http://host.invalid', 'https://host.invalid/user', 'https://user@host.invalid']:
            with self.assertRaises(ValueError):
                GameServer(log_path=self.log, endpoint=invalid)

    def test_live_positions_win_over_stale_snapshots_and_exit(self):
        from types import SimpleNamespace
        from live_chat import receive
        game=GameServer(log_path=self.log,endpoint='https://luna.invalid').protocol
        game.register({1:2,2:b'Local',3:1})
        p=game.presence
        p.peers={2:self.peer}
        p.received=time.monotonic()
        account=SimpleNamespace(presence=p,row={'id':4})
        scene=self.peer['scene']
        p.update(self.session,scene,True)
        receive(account,{'actor':dict(self.peer,x=510)})
        self.assertTrue(p.changed.is_set())
        self.assertEqual(fields(p.update(self.session,scene)[0])[3],3)
        receive(account,{'actor':dict(self.peer,x=-1)})
        receive(account,{'actor':dict(self.peer,id=5)})
        self.assertEqual(p.visible(scene),{2:dict(self.peer,x=510)})
        receive(account,{'gone':2})
        self.assertEqual(fields(p.update(self.session,scene)[0])[3],2)
        self.assertFalse(p.visible(scene))

    def test_patrol_stays_local_walkable_and_out_of_dungeons(self):
        from presence import patrol,valid_peer
        g=GameServer(log_path=self.log,endpoint='https://luna.invalid').protocol
        g.register({1:2,2:b'Local',3:1})
        before=g.world()
        scene=before['scene']
        first=patrol(g,self.session,scene,0)
        self.assertTrue(first)
        second=patrol(g,self.session,scene,6)
        self.assertNotEqual(first,second)
        for uid,bot in first.items():
            self.assertTrue(valid_peer(bot,scene))
            self.assertNotIn('Bot',bot['name'])
            g.world_data().navigation(scene).validate_route([(r['x'],r['y']) for r in (bot,second[uid])])
        self.assertEqual(g.world(),before)
        self.assertEqual(g.presence.peers,{})
        with g.update_world() as (w,_):
            w.update(scene=2031001,dungeon=dict(id=2031))
        self.assertEqual(patrol(g,self.session,2031001,12),{})

    @patch('presence.build_opener')
    def test_exchange_view_and_departure(self, opener):
        game = GameServer(log_path=self.log, endpoint='https://luna.invalid')
        g = game.protocol
        g.register({1:2, 2:b'Ana', 3:1})
        p = g.presence
        bad = [dict(self.peer,id=3,scene=22),dict(self.peer,id=4,x=65535),
               dict(self.peer,id=5,name='<html>'),dict(self.peer,id=1)]
        response = json.dumps({'server':1,'players':[self.peer,*bad]}).encode()
        opener.return_value.open.return_value = BytesIO(response)
        p.exchange()
        outbound = opener.return_value.open.call_args.args[0]
        self.assertEqual(outbound.full_url,'https://luna.invalid/v1/presence')
        self.assertEqual(set(json.loads(outbound.data)),{'name','level','category','x','y','scene'})
        self.assertNotIn(g.token,outbound.data.decode())
        self.assertEqual(list(p.peers),[2])
        body = fields(g.reply(request(GET_PLAYER_VIEW), self.session)[38:])
        self.assertEqual(fields(body[2])[5],b'Player')
        self.assertEqual(g.notifications(request(PING),self.session),[])
        p.peers = {2:dict(self.peer,x=510)}
        movement, = g.notifications(request(PING),self.session)
        self.assertEqual(unpack_from('>I',movement,6)[0],196612)
        self.assertEqual(fields(fields(movement[38:])[1])[3],4)
        p.received = time.monotonic()-42
        departure, = g.notifications(request(PING),self.session)
        self.assertEqual(fields(fields(departure[38:])[1])[3],2)
        self.assertEqual(g.notifications(request(PING),self.session),[])
