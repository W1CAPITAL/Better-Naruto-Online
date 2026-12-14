"""Campaign tests with no game client, network, timers or graphical device."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PIL import Image
from bno.campaign import COUNT, Journey, Slots


def tactical(g):
    b=g.battle
    target=min(b.alive,key=lambda i:b.foes[i])
    incoming=sum(g.intent(i)[1] for i in b.alive if g.intent(i)[0]!="cura")
    if g.available(3):
        return 3,target
    if g.available(1) and incoming>g.hp*.25:
        return 1,target
    if g.available(2) and b.hp<g.hp*.43:
        return 2,target
    return 0,target


class CampaignTest(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.s=Slots(self.folder)

    def test_finish_all_and_tower_offline(self):
        turns = 0
        with patch("socket.socket",side_effect=AssertionError("network access")):
            for stage in range(COUNT+1):
                self.s.commit(Journey.begin,stage)
                for _ in range(50):
                    turns += 1
                    result=self.s.commit(Journey.act,*tactical(self.s.game))
                    # Simulate a cold boot on every turn.
                    self.s=Slots(self.folder)
                    if result.outcome:
                        break
                self.assertEqual(result.outcome,"win",stage)
                self.assertIsNone(self.s.game.battle)
                self.assertEqual(self.s.game.cleared,min(stage+1,COUNT))
        self.assertEqual(self.s.game.challenge,1)
        self.assertEqual(self.s.game.level,1+COUNT+1)
        self.assertGreater(turns,COUNT)
        print(f"PASS • {turns} turns and reloads, campaign + first tower floor")

    def test_one_reward_per_win(self):
        self.s.commit(Journey.begin,0)
        for attack in [0,0,3]:
            res=self.s.commit(Journey.act,attack)
        self.assertEqual((res.stars,res.xp,res.coins),(3,100,55))
        with self.assertRaises(ValueError):
            self.s.commit(Journey.act,0)
        self.s.commit(Journey.begin,0)
        for _ in range(3):
            res=self.s.commit(Journey.act,0)
        self.assertEqual((res.xp,res.coins),(25,20))
        self.assertEqual(self.s.game.stars[0],3)
        self.assertEqual(self.s.game.coins,75)

    def test_defeat_has_no_loot_and_allows_retry(self):
        g=Journey(stars=[1,1,1]+[0]*9)
        g.begin(3)
        while g.battle:
            res=g.act(0)
        self.assertEqual((res.outcome,g.xp,g.coins,g.cleared),("loss",0,0,3))
        g.begin(3)
        self.assertEqual(g.battle.hp,g.hp)

    def test_profile_independence_and_collection(self):
        self.s.commit(Journey.collect,0)
        self.s.select(2)
        self.assertEqual(self.s.game,Journey())
        self.s.commit(Journey.set_level,117)
        self.assertEqual(Slots(self.folder).game.level,117)
        self.s.select(1)
        self.assertEqual((self.s.game.level,self.s.game.coins),(1,20))
        for index in (0,3,-1,9):
            with self.assertRaises(ValueError):
                self.s.commit(Journey.collect,index)
        self.assertEqual(self.s.game.coins,20)

    def test_shop_and_restrictions(self):
        self.s.commit(Journey.set_level,999)
        self.s.commit(Journey.set_level,0)
        for i in range(3):
            self.s.commit(Journey.collect,i)
        self.s.commit(Journey.buy,0)
        self.assertEqual(Slots(self.folder).game.power,29)
        self.assertEqual(self.s.game.coins,0)
        with self.assertRaises(ValueError):
            self.s.commit(Journey.buy,2)
        self.s.commit(Journey.begin,0)
        with self.assertRaises(ValueError):
            self.s.commit(Journey.set_level,9)

    def test_locking_and_cooldowns(self):
        for n in (-1,1,COUNT):
            with self.assertRaises(ValueError):
                self.s.commit(Journey.begin,n)
        self.s.commit(Journey.begin,0)
        self.s.commit(Journey.act,1)
        self.assertFalse(self.s.game.available(1))
        self.assertTrue(self.s.game.available(2))
        self.s.commit(Journey.act,2)
        self.assertFalse(self.s.game.available(2))
        self.assertTrue(self.s.game.available(1))
        for move in (-1,2,3,4):
            with self.assertRaises(ValueError):
                self.s.commit(Journey.act,move)
        with self.assertRaises(ValueError):
            self.s.commit(Journey.act,0,2)

    def test_no_clobber_with_two_launchers(self):
        other=Slots(self.folder)
        self.s.commit(Journey.begin,0)
        with self.assertRaises(ValueError):
            other.commit(Journey.set_level,24)
        self.assertEqual(other.game.level,1)
        self.assertIsNotNone(Slots(self.folder).game.battle)

    def test_all_offline_assets(self):
        folder = Path(__file__).resolve().parents[1]/"assets"
        for name in ("actors.webp","valley.webp","arenas.webp","terrain-vila.png","terrain-floresta.png","terrain-campo.png"):
            with Image.open(folder/name) as im:
                self.assertGreaterEqual(im.width,1000)
                if name=="actors.webp":
                    self.assertEqual((im.mode,im.size),("RGBA",(1536,1024)))
                im.load()
