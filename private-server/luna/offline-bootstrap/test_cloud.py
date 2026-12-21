"""Checks that can run on a clean checkout, without the Windows game files."""
import unittest

import chapter
import festival
import journey
from local_protocol import fields, number, blob


class PortableTests(unittest.TestCase):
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

