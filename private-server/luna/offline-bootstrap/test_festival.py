from pathlib import Path
import tempfile
import unittest
import zlib
from unittest.mock import patch

import clan
import equipment
import festival
import journey
import mme_data
import native_fight
import scope_rules
from local_protocol import LocalProtocol, LIMIT_EVENTS, fields,number
from prepare import create_profile
from test_local_protocol import request


class JourneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path=Path(cls.temp.name)/'new.sqlite'
        create_profile(cls.path,'Luna',2)
        cls.original=cls.path.read_bytes()

    def setUp(self):
        self.path.write_bytes(self.original)
        self.g=LocalProtocol(self.path)
        self.ss={'authenticated':True}

    def send(self,cmd,activity=0,q=0,valid=True,repeat=()):
        raw=number(1,activity)+number(2,q) if activity else b''
        result=fields(self.g.reply(request(cmd,raw),self.ss)[38:],repeated=repeat)
        code=fields(result[1])
        self.assertEqual(code[1]==0,valid,code)
        return result

    def test_gift_and_garden(self):
        entries=self.send(LIMIT_EVENTS,repeat=(2,))[2]
        self.assertEqual([fields(x)[1] for x in entries],[festival.GIFT,festival.TRAIL,800036])
        self.assertEqual(fields(entries[0])[14],820011)
        self.assertEqual(fields(self.send(festival.QUERY,festival.GIFT)[6])[5],1)
        self.send(festival.CLAIM,festival.GIFT,1)
        self.send(festival.CLAIM,festival.GIFT,1,False)
        self.assertEqual(len(self.g.world()['gear_bag']),20)
        self.assertEqual(self.g.world()['items']['10191137'],200)
        self.assertEqual(fields(self.send(festival.QUERY,festival.GIFT)[6])[5],2)
        self.send(festival.QUERY,festival.GARDEN,valid=False)
        self.g.set_player_level(3)
        self.assertIn(festival.GARDEN,[fields(x)[1] for x in self.send(LIMIT_EVENTS,repeat=(2,))[2]])
        clan.configure(self.g,2,dict(body=3,avatar='Zero Four',look=0,swim=True,build=None,reset=False,style=None,donors=0))
        with self.g.update_world() as (state,_):
            state['strength']=200
        self.send(festival.CLAIM,festival.GARDEN,1)
        self.send(festival.CLAIM,festival.GARDEN,1,False)
        self.send(festival.CLAIM,festival.GARDEN,2)
        self.send(festival.CLAIM,festival.GARDEN,3,False)
        after=LocalProtocol(self.path).world()
        self.assertTrue(after['zero_swim'])
        self.assertEqual(after['strength'],260)

    def test_default_gear_and_legacy_receipt_cannot_be_claimed_again(self):
        from local_protocol import STARTER_GEAR
        import village
        self.assertCountEqual(self.g.world()['gear_bag'].values(),STARTER_GEAR*4)
        with self.g.update_world() as (w,_):
            del w['luna_welcome_gear']
            w['gear_bag']={'12345':STARTER_GEAR[0]}
            w['gear']={'0':list(STARTER_GEAR)}
        self.g.preload()
        self.g.preload()
        self.assertCountEqual(self.g.world()['gear_bag'].values(),STARTER_GEAR*3)
        self.send(festival.CLAIM,festival.GIFT,1)
        with self.g.update_world() as (w,_):
            del w['luna_welcome_bonus']
            w['items']['10191137']=144
            w['items']['12300009']=999
        before=self.g.world()
        self.send(festival.CLAIM,festival.GIFT,1,False)
        self.assertEqual(before,self.g.world())
        with self.g.update_world() as (w,_):
            w['items']['12300009']=0
        after=self.g.world()
        self.assertTrue(village.launcher_ready(after))
        self.assertEqual(next(festival.rows(after,festival.GIFT,123456))[4],2)
        self.assertFalse(village.launcher_gift(LocalProtocol(self.path)))
        self.send(festival.CLAIM,festival.GIFT,1,False)
        self.assertEqual(after,self.g.world())
        with self.g.update_world() as (w,_):
            w.pop('luna_launcher_gift')
            w['luna_welcome_bonus']='upgrade'
        self.assertFalse(village.launcher_gift(self.g))

    def test_preview_matches_credit(self):
        import village
        self.g.set_player_level(3)
        self.assertEqual(int(self.g.ninja_definition(village.WELCOME_NINJA)['risingStarTatter']),village.WELCOME_PIECE)
        with patch('time.time',return_value=1798329600) as clock:
            for activity,task in ((festival.GIFT,1),(festival.GARDEN,1),(festival.GARDEN,2),(festival.GARDEN,3)):
                if task==3:
                    clock.return_value+=village.GARDEN_GROWTH
                rows=self.send(festival.QUERY,activity,repeat=(6,))[6]
                prizes=fields(rows[task-1],repeated=(6,))[6]
                self.assertEqual(len(prizes),4)
                before=self.g.world()
                self.send(festival.CLAIM,activity,task)
                after=self.g.world()
                for award in prizes:
                    item,n=fields(award)[1],fields(award)[2]
                    def balance(w):
                        if item==11000001:
                            return w['money']
                        return w.get('fragments' if item==village.WELCOME_PIECE else 'items',{}).get(str(item),0)
                    self.assertEqual(balance(after)-balance(before),n)
                self.send(festival.CLAIM,activity,task,False)

    def test_native_garden(self):
        import garden
        self.assertNotIn(26,self.g.hud_types())
        self.send(garden.TRAVEL,1,valid=False)
        self.g.set_player_level(3)
        self.assertIn(26,self.g.hud_types())
        position=lambda:[self.g.world()[k] for k in ('scene','x','y','direction')]
        origin=position()
        with patch('time.time',return_value=1798329600) as clock:
            entered=fields(self.send(garden.TRAVEL,1)[2])
            self.assertEqual(entered[1],2015099)
            self.g.world_data().navigation(entered[1]).validate_route([(entered[2],entered[3])])
            self.send(garden.TRAVEL,1)
            self.assertEqual(self.send(garden.INFO)[6],0)
            self.assertEqual(len(fields(self.send(garden.VISITORS)[3],repeated=(1,))[1]),3)
            self.assertEqual(self.send(garden.TALK,1,1)[4],3)
            self.assertEqual(self.send(garden.TALK,1,1)[4],0)
            self.send(garden.WISH,1,valid=False)
            self.send(garden.WATER)
            self.send(garden.WATER,valid=False)
            self.assertEqual(self.send(garden.TREE)[2],1)
            count=self.g.world()['items']['10800005']
            self.send(garden.WISH,1)
            self.assertEqual(self.g.world()['items']['10800005'],count+3)
            self.send(garden.WISH,1,valid=False)
            self.send(garden.BATH)
            self.send(festival.CLAIM,festival.GARDEN,1,False)
            self.assertEqual(self.send(garden.BATH_INFO)[2],0)
            clock.return_value+=86400
            self.send(garden.WATER)
            self.send(garden.WISH)
            self.send(garden.TRAVEL,2)
            self.assertEqual(position(),origin)
            self.send(garden.TRAVEL,1)
            self.g.preload()
            self.assertEqual(position(),origin)

    def test_daily_reset_and_rollback(self):
        timestamp=1798329600
        g=self.g
        with patch('time.time',return_value=timestamp):
            self.send(festival.QUERY,festival.TRAIL,repeat=(6,))
            self.send(festival.CLAIM,festival.TRAIL,1,False)
            with g.update_world() as (state,_):
                for _ in range(15):
                    festival.point(state)
                state['items']['10600009']=999
            before=g.world()
            self.send(festival.CLAIM,festival.TRAIL,1,False)
            self.assertEqual(g.world(),before)
            with g.update_world() as (state,_):
                state['items']['10600009']=0
            for i in range(1,5):
                self.send(festival.CLAIM,festival.TRAIL,i)
                self.send(festival.CLAIM,festival.TRAIL,i,False)
            state=g.world()
            key='upgradeExp'+g.ninja_definition()['levelType']
            spent=sum(g.level_definition(i)[key] for i in range(1,state['level']))
            self.assertEqual(spent+state['exp'],900000)
            self.assertEqual(state['money']-before['money'],161000)
        with patch('time.time',return_value=timestamp+86400):
            self.send(festival.CLAIM,festival.TRAIL,1,False)
            self.assertEqual(fields(self.send(festival.QUERY,festival.TRAIL,repeat=(6,))[6][0])[3],0)

    def test_migration_legacy_and_reconnect(self):
        from chapter import resume
        with self.g.update_world() as (w,_):
            w.update(task_history=[10006,10021],task_loot_logged=[10021],fragments={'20400005':5})
        resume(self.g)
        state=self.g.world()
        self.assertEqual(state['fragments']['20400005'],80)
        self.assertEqual(state['fragments']['20400002'],60)
        fresh=LocalProtocol(self.path)
        resume(fresh)
        self.assertEqual(state,fresh.world())

    def test_recover_last_school_dialog_without_replaying_fights(self):
        from chapter import resume
        with self.g.update_world() as (w,_):
            back={k:w[k] for k in ('x','y','scene')}
            w.update(scene=2031001,task_history=[10001,10006,10011,10016],
                     dungeon=dict(id=2031,route_version=2,back=back,opening_won=True,
                                  introduced=True,team_won=False,second_dialog=True,
                                  runes=4,xp=225,ryos=800,deaths=3))
        resume(self.g)
        self.assertNotIn(10021,self.g.world()['task_history'])
        with self.g.update_world() as (w,_):
            w['dungeon']['team_won']=True
        resume(self.g)
        after=self.g.world()
        self.assertEqual(after['scene'],back['scene'])
        self.assertNotIn('dungeon',after)
        self.assertEqual(after['cleared']['2031'],1)
        self.assertEqual(after['fragments']['20400005'],80)
        self.assertEqual(after['task_history'].count(10021),1)
        resume(LocalProtocol(self.path))
        self.assertEqual(after,self.g.world())

    def test_shortcuts_wait_for_map_after_pve(self):
        from local_protocol import GET_PLAYER_VIEW,GET_NPC_LOCATION,PING,MOVE
        self.ss['hud_sent']=True
        def tick(cmd,visible):
            self.g.notifications(request(cmd,b''),self.ss)
            self.assertEqual(self.g.map_controls,visible,cmd)
        tick(GET_PLAYER_VIEW,True)
        self.ss['pve']=object()
        tick(native_fight.START,False)
        tick(GET_PLAYER_VIEW,False)
        self.ss.pop('pve')
        tick(native_fight.SURRENDER,False)
        tick(PING,False)
        tick(MOVE,True)
        self.ss['income']=(2031,60,0)
        for cmd in (native_fight.OVER,native_fight.CONFIRM,PING,GET_NPC_LOCATION,MOVE):
            tick(cmd,False)
        self.ss.pop('income')
        tick(native_fight.LEAVE,False)
        tick(GET_PLAYER_VIEW,True)

    def test_native_previews(self):
        for filename in ('config/task/TaskTransferCFG.cfg','config/reward/RewardItemTransferCFG.cfg'):
            path=self.g.world_data().asset(filename)
            original=path.read_bytes()
            parsed=mme_data.read(zlib.decompress(original),catalog=True)
            self.assertEqual(mme_data.write(parsed),zlib.decompress(original))
            changed=mme_data.read(zlib.decompress(journey.served(path.name,original)),catalog=True)
            if filename.startswith('config/task'):
                self.assertEqual(changed['10021']['reward'],91010021)
                self.assertEqual(changed['10021']['rewardExp'],4500)
            else:
                for task,items in journey.PRIZES.items():
                    self.assertEqual([(r['itemId'],r['num']) for r in changed.values()
                                      if r['rewardId']==journey.GROUP_BASE+task],list(items))
                self.assertEqual(changed['5271'],parsed['5271'])

    def test_scope_and_immunity(self):
        g=self.g
        g.set_player_level(60)
        battle=native_fight.Battle(g,47,g.world(),[(11000801,60)]*4,'Teste')
        attacker=battle.living(0)[0]
        enemies=battle.living(1)
        for u in enemies:
            u.hp=u.stats[0]=10**7
            u.skills=(21000101,21000101)
        enemies[1].skills+=(21003106,)
        battle.sync()
        attacker.skills=(21002167,21000101)
        battle.strike(attacker,enemies[0],True)
        self.assertTrue(all(u.hp<10**7 for u in enemies))
        self.assertEqual([u.disabled for u in enemies],[True,False,False,False])
        self.assertFalse(enemies[1].effect('poison',2))
        self.assertTrue(enemies[1].effect('suppress_status',1))
        self.assertTrue(enemies[1].effect('poison',2))
        self.assertEqual(scope_rules.scope(21000101),1)
        self.assertEqual(scope_rules.scope(21012157),7)
        self.assertEqual(scope_rules.scope(21023404),12)
        self.assertEqual(scope_rules.effects(21006517,True),[])
        self.assertTrue(scope_rules.effects(21006517,False))

    def test_evolved_gear_identity(self):
        g=self.g
        g.set_player_level(60)
        g.gear_catalog()
        self.send(festival.CLAIM,festival.GIFT,1)
        team=g.formation(g.world(),g.roster())
        with g.update_world() as (w,_):
            equipment.distribute(g,w,team)
            _,item,uid=next(iter(equipment.equipped_items(w,0)))
            evolved,mats,price,_=g.gear_recipes[item]
            w['money']=price
            w['items'].update({str(m):n for m,n in mats.items()})
        equipment.evolve(g,uid,g.roster(),self.ss)
        with g.update_world() as (w,_):
            equipment.distribute(g,w,team)
        self.assertIn((0,evolved,uid),list(equipment.equipped_items(g.world(),0)))
        self.assertEqual(g.world()['money'],0)


    def test_bridge_entry_rewards_and_exit(self):
        from encounters import WAVES
        from local_protocol import GET_NPC_LOCATION
        g=self.g
        g.set_player_level(30)
        with g.update_world() as (w,_):
            w['task_history']=list(journey.PRIZES)[:11]
        for task,(stage,level,team) in WAVES.items():
            self.assertEqual(g.active_task(g.world())['id'],task)
            self.send(native_fight.ENTER,stage)
            self.send(GET_NPC_LOCATION)
            if stage not in (2053,2002):
                self.assertTrue(native_fight.npcs(g,g.world()))
                self.send(native_fight.START,1)
            match=self.ss['pve']
            self.assertEqual([u.role for u in match.living(1)],list(team))
            self.assertTrue(all(u.level>=30 for u in match.living(1)))
            self.assertNotIn(task,g.world()['task_history'])
            # Exercise settlement independently from attack randomness.
            for enemy in match.living(1):
                enemy.hp=0
            native_fight.settle(g,self.ss,match,True)
            self.assertIn(task,g.world()['task_history'])
            self.send(native_fight.LEAVE)
        self.assertEqual(g.active_task(g.world())['id'],12121)
        self.assertEqual(festival.trail(g.world(),int(__import__('time').time()))['points'],10)
