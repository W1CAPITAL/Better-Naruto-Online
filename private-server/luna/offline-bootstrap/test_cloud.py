"""Checks that can run on a clean checkout, without the Windows game files."""
import unittest

import chapter
import festival
import journey
from local_protocol import fields, number, blob


class PortableTests(unittest.TestCase):
    def test_online_battle_uses_server_stats_and_health(self):
        import native_fight as nf
        from types import SimpleNamespace as Obj
        from unittest.mock import patch
        hero=Obj(stats=[500,100,40,70,30],hp=500)
        rival=Obj(role=11000101,level=5,hp=100,stats=[100]*5)
        match=Obj(living=lambda side:[rival if side else hero],turn=10,target=None,
                  kind=1,boss=None,field=True)
        game=Obj(account=Obj(origin='https://example.invalid',token='fixture'))
        with patch('accounts.remote',side_effect=[dict(ticket='abc',stats=[[252,61,75,70,52]]),
                                                 dict(xp=50,money=200,runes=2)]) as calls:
            nf.online_balance(game,match,dict(level=5),0,False)
            self.assertEqual(rival.hp,252)
            self.assertEqual(calls.call_args.args[2]['rivals'],[[11000101,5]])
            rival.hp=0
            self.assertEqual(nf.online_result(game,match)['money'],200)
            self.assertEqual(calls.call_args.args[2],dict(op='finish',ticket='abc',turn=10,
                                                       allies=[500],enemies=[0]))

    def test_gems_by_equipment_type_and_batch(self):
        import equipment as e
        state=dict(gear={'1':[30501101,30502101]},inlays={'6':[40702101,40701101]},
                   items={'40701101':3,'40701201':1,'40702101':2})
        def slots():
            data=fields(e.packet(state,0,30501101,6),repeated=(4,))[4]
            return [fields(raw).get(1) for raw in data]
        e.normalize_gems(state)
        e.normalize_gems(state)
        self.assertEqual(slots(),[40701101,None,None,None,None])
        self.assertEqual(state['items']['40702101'],3)
        e.insert(state,{1:2},6,0)
        self.assertEqual(slots(),[40701101,40701201,40701101,40701101,40701101])
        self.assertEqual(e.bonus(state,6),[105,0,0,0,0])
        e.insert(state,{1:2},7,1)
        self.assertEqual(e.bonus(state,7),[0,30,0,0,0])
        e.insert(state,{1:1,4:1},6,0)
        self.assertEqual(slots(),[40701101]*4+[None])
        e.insert(state,{1:3},6,0)
        e.insert(state,{1:3},7,1)
        self.assertEqual(state['items'],{'40701101':4,'40701201':1,'40702101':3})

    def test_school_objectives_are_ordered(self):
        room=dict(id=chapter.SCHOOL)
        self.assertEqual(chapter.visible(room),(108,))
        room.update(opening_won=True,introduced=True)
        self.assertEqual(chapter.visible(room),(116,))
        room.update(team_won=True,second_dialog=True)
        self.assertEqual(chapter.visible(room),(117,))
        room['won']=True
        self.assertFalse(chapter.visible(room))

    def test_compensation_once(self):
        state=dict(task_history=[10021],task_loot_logged=[10021],fragments={'20400005':5})
        self.assertTrue(journey.catch_up(state))
        self.assertFalse(journey.catch_up(state))
        self.assertEqual(state['fragments']['20400005'],80)
        self.assertEqual(state['items']['10800005'],15)

    def test_trail_turnover(self):
        day=festival.start_day(1798329600)
        state={}
        for _ in range(15):
            festival.point(state,day+86399)
        self.assertEqual(festival.trail(state,day+86399)['points'],10)
        self.assertEqual(festival.trail(state,day+86400)['points'],0)
        self.assertEqual(sum(journey.xp(r[1]) for r in festival.MILESTONES),900000)

    def test_repeated_item_fields(self):
        payload=b''.join(blob(6,number(1,i)+number(2,n)) for i,n in journey.PRIZES[10021])
        items=fields(payload,repeated=(6,))[6]
        self.assertEqual([(fields(i)[1],fields(i)[2]) for i in items],list(journey.PRIZES[10021]))
