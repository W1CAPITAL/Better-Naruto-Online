from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import unittest
from unittest.mock import patch,Mock

from local_protocol import LocalProtocol,fields,number
from test_local_protocol import request
from test_roster_protocol import sint
import native_fight as fight
import routines


class Routines(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.g=LocalProtocol(Path(tmp.name)/'test.sqlite3')
        self.g.register({1:2,2:b'Lua',3:1})
        self.g.set_player_level(20)
        self.s={'authenticated':True,'in_world':True}

    def test_training_one_click_preview_debit_and_no_replay(self):
        self.g.grant_ninja(11000101,10)
        with self.g.update_world() as (w,_):
            w.setdefault('items',{})['10600009']=75
        def send(cmd,data=b''):
            return fields(self.g.reply(request(cmd,data),self.s)[38:],repeated=(2,))
        plans=[fields(v) for v in send(202500)[2]]
        self.assertEqual(next(p for p in plans if p[1]==10),{1:10,2:50,3:1})
        self.assertEqual(fields(send(202501,number(1,10))[1])[1],0)
        self.assertEqual(self.g.world()['practice'],{'0':[10]*5})
        self.assertEqual(self.g.world()['items']['10600009'],25)
        self.assertNotEqual(fields(send(202501,number(1,10))[1])[1],0)
        self.assertEqual(self.g.world()['items']['10600009'],25)

    def test_formation_order_ignores_shortcuts_and_debuff_lifecycle(self):
        g=self.g
        g.grant_ninja(11000101,20)
        m=fight.Battle(g,5,g.world(),[(11000201,20)],'Teste')
        back,front=m.living(0)
        self.assertLess(back.key,front.key)
        m.sync()
        self.assertLess(front.queue,back.queue)
        self.assertEqual(m.order[0],front.pos)
        self.assertEqual(sint(fields(front.wire(20))[12]),0)
        self.assertEqual(fields(front.wire(20))[11],front.key)
        self.assertTrue(back.effect('poison',3))
        self.assertEqual(fields(fields(back.wire(20))[7])[1],40000009)
        self.assertIn('Veneno ×3',m.hud()['effects'][0][2])
        self.assertEqual(fields(fields(m.effects_delta()[0])[5])[3],1)
        self.assertFalse(m.effects_delta())
        back.effects.clear()
        self.assertEqual(fields(fields(m.effects_delta()[0])[5])[3],2)
        self.assertIsNone(m.hud())
        back.cleansed=True
        self.assertFalse(back.effect('burn',2))
        self.assertFalse(m.effects_delta())

    def online(self):
        self.g.online_battles=True
        self.g.account=SimpleNamespace(origin='https://invalid.example',token='test',
            checkpoint=threading.Event(),flush=Mock())
        def cloud(origin,route,data,token):
            self.assertEqual(route,'battle')
            if data['op']=='open':
                return dict(ticket='demo',stats=[[1,1,1,1,1] for _ in data['rivals']])
            self.assertFalse(any(data['enemies']))
            self.assertTrue(any(data['allies']))
            return dict(xp=100,money=1000,runes=2)
        fake=patch('accounts.remote',side_effect=cloud)
        self.addCleanup(fake.stop)
        return fake.start()

    @patch('native_fight.secrets',SimpleNamespace(randbelow=lambda upper:upper-1))
    def test_real_engine_routines_resource_rewards_and_limits(self):
        cloud=self.online()
        for mode in ('farm','xp','rich','rich','rich','exam','events'):
            self.s.pop('next_expedition',None)
            row=routines.handle(self.g,self.s,['runs',mode])
            self.assertTrue(row['won'],row)
            self.assertNotIn('pve',self.s)
        self.assertEqual(cloud.call_count,12)
        w=self.g.world()
        self.assertEqual(w['exam']['stage'],2)
        self.assertEqual(w['frog_trail']['claimed'],[1])
        self.assertEqual(w['expedition_day']['rich'],3)
        self.assertTrue(self.g.map_controls)
        self.s.pop('next_expedition',None)
        with self.assertRaises(ValueError):
            routines.handle(self.g,self.s,['runs','rich'])
        self.assertEqual(cloud.call_count,12)

    def test_school_wolves_and_dispatch_only_finish_after_all_waves(self):
        g=self.g
        self.online()
        with g.update_world() as (w,_):
            w.update(intro_route=True,patrol_started=True,strength=50)
        tasks=[{'id':150000+i,'dungeon':d,'money':80,'xp':10} for i,d in enumerate([2031,2026])]
        with patch.object(g,'active_task',side_effect=lambda w:next((t for t in tasks if t['id'] not in w.get('task_history',[])),None)):
            initial=g.world()
            for t,count in zip(tasks,[2,3]):
                for i in range(count):
                    msg,won=routines.run_one(g,self.s,'mission')
                    self.assertTrue(won,msg)
                    self.assertEqual(t['id'] in g.world().get('task_history',[]),i==count-1)
            self.assertEqual(g.world()['strength'],initial['strength']-10)
            self.assertEqual(g.world()['scene'],initial['scene'])

    def test_no_payment_after_loss_or_missing_confirmation(self):
        self.online()
        before=self.g.world()
        with patch('routines.drive',return_value=False):
            self.assertFalse(routines.handle(self.g,self.s,['runs','rich'])['won'])
        self.s.pop('next_expedition')
        with patch('native_fight.online_result',side_effect=ValueError('offline')):
            with self.assertRaises(ValueError):
                routines.handle(self.g,self.s,['runs','rich'])
        self.assertEqual(before,self.g.world())
