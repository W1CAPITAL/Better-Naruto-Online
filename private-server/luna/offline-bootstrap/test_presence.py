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

    @patch('accounts.remote')
    def test_players_rank_inspect_contacts_and_locate_without_ghosts(self,remote):
        from types import SimpleNamespace
        from local_protocol import GET_RANK,GET_NINJA_COUNT_RANK,number
        from presence import inspect_actor,contacts
        from guild import slash
        g=GameServer(log_path=self.log,endpoint='https://luna.invalid').protocol
        g.register({1:2,2:b'Local',3:1})
        g.account=SimpleNamespace(origin='https://luna.invalid',token='token',row={'id':4})
        p=g.presence
        other=dict(self.peer,scene=None,exp=37,ninjas=7,power=200000)
        remote.side_effect=[dict(players=[other],next=1),
                            dict(players=[dict(other,id=3,name='Lua',scene=7,power=None),dict(other,id=5)],next=0)]
        p.refresh_directory()
        self.assertEqual(set(p.directory),{2,3})
        self.assertEqual(p.visible(self.peer['scene']),{})
        for cmd,mode in [(GET_RANK,1),(GET_RANK,2),(GET_NINJA_COUNT_RANK,1)]:
            body=fields(g.ranking(cmd,{1:mode}),repeated=(2,))
            self.assertEqual([fields(r)[3] for r in body[2]].count(b'Player'),1)
            self.assertEqual(fields(body[2][0])[3],b'Player')
            self.assertEqual(fields(body[3])[3],b'Local')
        uid=number(1,2)+number(2,1)+number(3,1)
        self.assertEqual(fields(inspect_actor(g,self.session,{1:uid}))[13],200000)
        contacts(g,458755,{1:uid},self.session)
        info=fields(fields(contacts(g,458753,{},self.session))[2])
        self.assertEqual((info[2],info[5]),(b'Player',2))
        contacts(g,458759,{1:uid},self.session)
        self.assertNotIn(2,fields(contacts(g,458753,{},self.session)))
        self.assertTrue(slash(g,{3:b'/jogadores'},self.session))
        self.assertIn(b'200000',self.session['native_events'][-1][1])
        remote.side_effect=None
        remote.return_value={'players':[self.peer],'total':1}
        self.assertTrue(slash(g,{3:b'/online'},self.session))
        self.assertIn(b'Player',self.session['native_events'][-1][1])
        self.assertIn(b'Folha',self.session['native_events'][-1][1])
        p.receive_actor({'actor':self.peer},5)
        self.assertEqual(len(fields(g.ranking(GET_RANK,{1:1}),repeated=(2,))[2]),3)
        p.receive_actor({'gone':2},5)
        self.assertFalse(p.visible(self.peer['scene']))
        self.assertIn(2,p.directory)

    def test_presence_recovers_without_restart(self):
        from unittest.mock import Mock
        p=GameServer(log_path=self.log,endpoint='https://luna.invalid').protocol.presence
        p.last_play=0
        p.closed=Mock()
        p.closed.wait.side_effect=[False]*4+[True]
        p.exchange=Mock(side_effect=[OSError(),OSError(),OSError(),None])
        p.diag=Mock()
        def tick():
            p.last_play=p.exchange.call_count*60
            return p.last_play
        with patch('presence.time.monotonic',side_effect=tick):
            p.run()
        self.assertEqual(p.exchange.call_count,4)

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
