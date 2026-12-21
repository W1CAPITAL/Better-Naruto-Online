from pathlib import Path
import tempfile
import unittest

from local_protocol import (LocalProtocol, fields, blob, number, signed_number,
    GET_FORMATION, GET_NINJA_TROOP, NINJA_OPERATE_FORMATION, SWITCH_TEAM, SWAP_HOTKEY,
    MAP_OBSTACLE, GET_BLACK_LIST, USE_SCENE_TELEPORT)
from test_local_protocol import request
from test_roster_protocol import sint


class GameplayTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'test.sqlite3'
        self.g = LocalProtocol(self.path)
        self.g.register({1: 2, 2: b'Local', 3: 1})
        self.session = {'authenticated': True}

    def send(self, cmd, body=b'', ok=True):
        response = self.g.reply(request(cmd, body), self.session)
        r = fields(response[38:])
        ret = fields(r[1])
        self.assertEqual(ret[1] == 0, ok, ret)
        return r


    def test_editor_native_talents_and_aid_reopen(self):
        import clan
        from local_protocol import GET_AID,SET_TALENTS,MAIN_IDS
        self.g.set_player_level(60)
        role=MAIN_IDS[1]
        kit=[21008507,21011703,21030256,21031706,21030254]
        data=dict(body=3,look=0,reset=False,build=dict(clan='Uchiha',skills=kit),style=[3,2,1,4,2,1,5])
        clan.configure(self.g,2,data)
        for bad in ([2,1], [0,1,2,7,0,0,1], [0,1,True,1,0,0,1]):
            with self.assertRaises(ValueError):
                clan.configure(self.g,2,dict(data,style=bad))
        page=fields(self.g.talent_page(role),repeated=(5,))
        grid=[]
        for row in [page[3],page[4]]+page[5]:
            cells=[fields(cell) for cell in fields(row,repeated=(1,))[1]]
            self.assertEqual(len(cells),4)
            self.assertEqual(sum(x[2] for x in cells),1)
            self.assertTrue(all(x[1] in clan.options(self.g)['Uchiha'] for x in cells))
            grid.append([x[1] for x in cells])
        select=number(1,0)+number(3,1)+number(4,3)
        self.send(SET_TALENTS,blob(1,select))
        self.send(SET_TALENTS,blob(1,number(1,0)+number(3,5)),False)
        self.g=LocalProtocol(self.path)
        self.assertEqual(self.g.world()['portrait_style'],data['style'])
        self.assertEqual(self.g.current_skills(role,True),[grid[0][1],grid[1][3],*kit[2:]])
        self.assertEqual(grid,clan.talent_grid(self.g,self.g.world(),role))
        aidlist=fields(self.g.reply(request(GET_AID),self.session)[38:],repeated=(2,))[2]
        self.assertEqual(len(aidlist),55)
        for entry in aidlist:
            aid=sint(fields(entry)[1])
            self.assertEqual(fields(entry)[2],1)
            self.send(197169,signed_number(1,1)+signed_number(2,aid))
            self.assertTrue(self.g.aid_bonus(self.g.world()))
            self.assertEqual(sint(fields(self.g.talent_page(role))[8]),aid)
        self.send(197169,signed_number(1,1)+signed_number(2,999),False)
        self.send(197169,signed_number(1,1)+signed_number(2,0))
        self.assertEqual(self.g.aid_bonus(self.g.world()),{})
        clan.configure(self.g,2,dict(body=3,look=0,build=None,reset=True))
        self.assertNotIn('portrait_style',self.g.world())

    def test_market_currency_and_duplicate_receipt(self):
        import market
        from local_protocol import GET_SHOP,BUY_ITEM
        rows=fields(self.g.reply(request(GET_SHOP),self.session)[38:],repeated=(2,))[2]
        self.assertEqual(len(rows),len(market.PRICES))
        for raw in rows:
            row=fields(raw)
            self.assertEqual(row[2],market.PRICES[row[1]])
            self.assertEqual(row[2],row[3])
        with self.g.update_world() as (w,_):
            w.update(dianquan=100,yuanbao=90)
        item=10800038
        for cash in (1,0):
            self.send(BUY_ITEM,number(1,item)+number(2,2)+number(3,cash))
        w=self.g.world()
        self.assertEqual((w['dianquan'],w['yuanbao']),(90,80))
        self.send(BUY_ITEM,number(1,item)+number(2,999),False)
        self.send(BUY_ITEM,number(1,0)+number(2,1),False)
        self.assertEqual(self.g.world(),w)
        receipt=dict(seq=1,item=item,qty=2)
        before=w['items'][str(item)]
        for _ in range(2):
            market.apply(w,receipt)
        self.assertEqual(w['items'][str(item)],before+2)

    def test_boss_warning_parry_dodge_and_phase(self):
        import native_fight as fight, wild
        self.load_team()
        b=fight.Battle(self.g,5,self.g.world(),[(11000801,60),(11000701,60)],'Duelo')
        boss,flank=b.living(1)
        b.guard=g=wild.BossGuard(boss.pos)
        for unit in b.units.values():
            unit.skills=[21000104,21000101]
            unit.hp=100000
            unit.stats=[100000,500,100,500,100]
        b.sync()
        self.assertEqual(g.due,2)
        self.assertIn('Vigor 3/3'.encode(),b.advance({1:1,2:1})[0][1])
        self.assertEqual(b.turn,1)
        self.assertEqual(b.advance({1:1,2:1}),[])
        hero=b.units[g.target]
        b.strike(hero,boss,True)
        self.assertEqual((g.vigor,g.response),(1,'parry'))
        self.assertEqual(boss.hp,100000-(1000-50)*3//2)
        b.sync()
        before=hero.hp
        b.strike(boss,hero,False)
        self.assertEqual((hero.hp,g.due),(before,0))
        b.strike(boss,hero,False)
        self.assertLess(hero.hp,before)
        boss.hp=50000
        b.sync()
        self.assertEqual((g.phase,g.vigor,g.target),(2,2,hero.pos))
        b.strike(hero,flank,True)
        self.assertEqual((g.response,g.vigor),('dodge',1))
        b.strike(hero,boss,True)
        self.assertEqual(g.vigor,1)
        b.sync()
        before=hero.hp
        b.strike(boss,hero,False)
        self.assertEqual(hero.hp,before)
        b.sync()
        self.assertEqual((g.due,g.vigor),(6,2))
        b.sync()
        b.strike(boss,hero,False)
        self.assertEqual(before-hero.hp,450*225//100)
        self.assertEqual(g.due,0)

    def test_auto_boss_and_actual_round_acks(self):
        import native_fight as fight, wild
        self.load_team()
        for i,role in enumerate((*wild.BOSSES,wild.KABUTO_SAGE)):
            with self.subTest(role=role):
                boss,team=wild.squad(i,60,role)
                b=fight.Battle(self.g,5,self.g.world(),team,'Teste')
                b.boss=boss
                b.guard=wild.BossGuard(b.living(1)[0].pos)
                b.auto=True
                fight.balance(b)
                b.sync()
                turns=[]
                for _ in range(400):
                    turns.append(b.turn)
                    ack={i:x for i,x in enumerate(b.wait,1) if x is not None}
                    if b.advance(ack) is None:
                        break
                else:
                    self.fail('O automático não terminou o confronto')
                self.assertEqual(sorted(set(turns)),list(range(1,b.turn+1)))
                self.assertLessEqual(b.turn,10)
                self.assertTrue(not b.living(0) or not b.living(1) or b.turn==10)

    def test_hunt_recover_bank_and_preserve_wallet(self):
        import wild,village
        from local_protocol import GO_HOME
        self.g.set_player_level(5)
        with self.g.update_world() as (s,_):
            before=s['money']
            for i in range(6):
                wild.hunt_win(s,101,1000)
            self.assertEqual(s['hunt']['carried'],2000)
            wild.hunt_loss(s,101)
            wild.hunt_win(s,102,1000)
            self.assertEqual(s['hunt']['carried'],100)
            self.assertEqual(s['money'],before)
        fresh=LocalProtocol(self.path)
        with fresh.update_world() as (s,_):
            wild.hunt_win(s,101,1000)
            self.assertEqual(s['hunt']['carried'],2300)
        self.send(GO_HOME)
        self.send(GO_HOME)
        self.assertEqual(self.g.world()['money'],before+2300)
        with self.g.update_world() as (s,_):
            wild.hunt_win(s,102,1000)
            wild.hunt_loss(s,102)
            wild.hunt_loss(s,102)
            self.assertNotIn('hunt',s)
            wild.hunt_win(s,102,1000)
        village.activity(self.g,self.session,'/onsen','')
        self.assertEqual(self.g.world()['money'],before+2400)
        self.assertNotIn('hunt',self.g.world())

    def test_auto_preference_across_matches_and_relogin(self):
        import native_fight as nf,exam
        rows=exam.levels(self.g.world_data().asset('config/exam/conf/ExamConfCFG.xml'))
        for enabled in (True,False,True):
            self.g=LocalProtocol(self.path)
            self.session={'authenticated':True}
            msg=self.send(nf.START,number(1,5)+signed_number(5,rows[1]['battle']))
            teams=fields(msg[2],repeated=(1,))[1]
            self.assertEqual([16 in fields(t) for t in teams],[enabled,False])
            fight=self.session['pve']
            self.assertEqual(fight.auto,enabled)
            stage=fields(fields(fields(fight.sync()[1])[1])[4],repeated=(1,))
            self.assertEqual([16 in fields(t) for t in stage[1]],[enabled,False])
            self.assertEqual(sint(self.send(nf.AUTO)[2]),int(not enabled))
            self.send(nf.SURRENDER)

    def test_pve_enemy_casts_when_ready(self):
        import native_fight as nf
        self.load_team()
        for kind in (1,2,4,5,6,17,18,22,47,65,66):
            with self.subTest(kind=kind):
                b=nf.Battle(self.g,kind,self.g.world(),[(18190011,60)],'PvE')
                enemy=b.living(1)[0]
                self.assertEqual(enemy.cost,40)
                b.auto=True
                b.sync()
                while b.opening:
                    b.advance(dict(enumerate(b.wait,1)))
                for _ in range(24):
                    self.assertEqual(b.turn,1)
                    b.advance(dict(enumerate(b.wait,1)))
                    if b.last_action and b.last_action.get('pos')==enemy.pos:
                        break
                self.assertEqual((b.last_action['special'],b.last_action['pos'],b.last_action['skill']),
                                 (True,enemy.pos,enemy.skills[0]))
                self.assertEqual(b.enemy_energy,0)
                self.assertGreater(enemy.delay,0)
                self.assertIsNone(b.enemy_target(enemy))
                enemy.delay=0
                enemy.last_special=0
                b.enemy_energy=100
                enemy.effects['sealed']=1
                self.assertIsNone(b.enemy_target(enemy))
                enemy.effects.clear()
                self.assertIsNotNone(b.enemy_target(enemy))
                self.assertEqual(nf.enemy_moves(enemy.skills[::-1])[:2],enemy.skills[:2])

    def test_kabuto_revives_a_fallen_ally_and_obeys_death_seal(self):
        import native_fight as nf
        b=nf.Battle(self.g,47,self.g.world(),[(11002031,60),(11000801,60)],'Equipe')
        kabuto,ally=b.living(1)
        hero=b.living(0)[0]
        b.sync()
        b.damage(ally,ally.hp,None)
        b.strike(kabuto,hero,False)
        self.assertEqual((b.last_action['skill'],b.last_action['target']),(21002036,ally.pos))
        self.assertEqual(ally.hp,ally.stats[0]//10)
        b.damage(ally,ally.hp,None,final=True)
        b.strike(kabuto,hero,False)
        self.assertEqual(ally.hp,0)
        self.assertEqual(b.last_action['skill'],kabuto.skills[1])

    def test_reaper_defense_and_enemy_heal(self):
        import native_fight as nf
        b=nf.Battle(self.g,47,self.g.world(),[(18190021,60),(18190031,60)],'Equipe')
        medic,ally=b.living(1)
        hero=b.living(0)[0]
        b.sync()
        self.assertIsNone(b.enemy_target(medic))
        defense=ally.stat(2)
        b.damage(ally,ally.hp//2,None)
        self.assertGreater(ally.stat(2),defense)
        self.assertIs(b.enemy_target(medic),ally)
        hp=ally.hp
        b.cast_enemy(medic,ally)
        self.assertGreater(ally.hp,hp)
        hero.skills=[21000104,21000101,21002407]
        b.damage(hero,hero.hp,None)
        self.assertEqual(hero.skills,[21002409])
        self.assertTrue(hero.revived)
        ally.hp=1
        b.strike(hero,ally,True)
        self.assertEqual(hero.hp+ally.hp,0)
        self.assertTrue(hero.no_revive and ally.no_revive)

    def test_boss_break_execution_and_ritual(self):
        import native_fight as nf,wild
        b=nf.Battle(self.g,5,self.g.world(),[(11002161,60)],'Chefe')
        boss=b.living(1)[0]
        b.guard=g=wild.BossGuard(boss.pos)
        for _ in range(3):
            g.hit(15,True,False)
        self.assertEqual(g.posture,0)
        self.assertEqual(g.hit(15,True,False)[0],30)
        self.assertEqual(g.posture,60)
        boss.hp=boss.stats[0]*65//100
        b.sync()
        self.assertEqual(g.phase,2)
        boss.hp=boss.stats[0]//4
        b.sync()
        self.assertEqual((g.phase,g.due,g.ritual),(3,3,True))
        b.sync()
        self.assertTrue(g.ritual)
        g.counter(boss.pos,1)
        self.assertFalse(g.ritual)
        self.assertEqual(g.impact(g.target,100)[0],0)

    def test_night_guy_both_sides_line_and_revive_lock(self):
        import native_fight as nf
        for side in (0,1):
            with self.subTest(side=side):
                b=nf.Battle(self.g,5,self.g.world(),[(11001941,60)],'Linha')
                def ninja(pos,role):
                    return nf.Fighter(pos,role,60,self.g.current_skills(role),[900,200,200,200,200],1,900)
                front=100*(1-side)
                guy=ninja(100*side+4,11001941)
                victims=[ninja(front+i,11000801) for i in (3,4,5)]
                victims[0].skills=[*victims[0].skills,21001226]
                victims[1].skills=[*victims[1].skills,21002166]
                other=ninja(front,11000801)
                b.units={u.pos:u for u in (guy,other,*victims)}
                b.sync()
                b.opening=[]
                guy.hp=1
                b.damage(guy,1,other)
                b.damage(guy,1,None)
                self.assertEqual(len(b.night),1)
                _,pkt=b.advance({1:1,2:1})[0]
                self.assertEqual((b.last_action['skill'],b.last_action['motion']),(21001948,21001948))
                self.assertEqual(set(b.last_action['targets']),{u.pos for u in victims})
                hit=fields(fields(fields(pkt,repeated=(1,))[1][0])[2],repeated=(4,7))
                self.assertEqual({fields(v)[1] for v in hit[4]},{u.pos for u in victims})
                self.assertEqual(len(hit[7]),4)
                self.assertEqual(other.hp,900)
                b.sync()
                b.sync()
                self.assertTrue(all(u.hp==0 and u.no_revive for u in [guy,*victims]))

    def test_exam_floors_and_boss_loot(self):
        import exam,wild,native_fight,market
        from unittest.mock import patch
        self.load_team()
        self.g.grant_supplies()
        rows=exam.levels(self.g.world_data().asset('config/exam/conf/ExamConfCFG.xml'))
        self.assertEqual(len(rows),540)
        self.assertEqual(fields(self.send(exam.INFO)[2])[2],1)
        self.send(native_fight.START,number(1,5)+signed_number(5,rows[2]['battle']),False)
        self.send(native_fight.START,number(1,5)+signed_number(5,rows[1]['battle']))
        self.finish_match()
        self.assertEqual(self.g.world()['exam']['stage'],2)
        self.assertIn(str(exam.prize(1)),self.g.world()['items'])
        for i,boss in enumerate(wild.BOSSES,1):
            floor=i*5
            with self.g.update_world() as (state,_):
                exam.state_of(state)['stage']=floor
            self.send(native_fight.START,number(1,5)+signed_number(5,rows[floor]['battle']))
            fight=self.session['pve']
            self.assertEqual(fight.boss,boss)
            self.assertEqual(len(fight.living(1)),4)
            before=self.g.world()
            with patch('wild.secrets.randbelow',return_value=0):
                with self.assertRaises(ValueError):
                    native_fight.settle(self.g,self.session,fight,True)
                for rival in fight.living(1):
                    rival.hp=0
                native_fight.settle(self.g,self.session,fight,True)
            market.settle(self.g,reward=1+i)
            after=self.g.world()
            self.assertEqual(after['dianquan']-before['dianquan'],25)
            self.assertEqual(after['yuanbao']-before['yuanbao'],5)
            fragment=self.g.ninja_definition(boss)['risingStarTatter']
            self.assertGreaterEqual(after['fragments'][fragment],3)
            self.assertEqual(after['exam']['stage'],floor+1)
        self.send(exam.RESET)
        self.send(exam.RESET,ok=False)

    def test_patrol_earns_progress_on_private_profile(self):
        import pilots
        folder=self.path.parent/'other'
        before=self.g.world()
        r=pilots.create(folder,1,None)
        self.assertTrue(pilots.play(r,1))
        pilots.play(r,1)
        r=pilots.create(folder,1,None)
        self.assertEqual(r.world()['runs'],2)
        self.assertEqual(r.world()['exam']['best'],1)
        self.assertEqual(self.g.world(),before)

    def test_redistribute_drag_and_reserve(self):
        from equipment import equipped_items,apply_drag
        from local_protocol import GET_FORMATION
        self.load_team()
        self.g.grant_supplies()
        with self.g.update_world() as (w,db):
            w['gear_levels']={'6':30}
            w['forge']={'6':4}
            w['inlays']={'6':[40701101]}
        self.send(NINJA_OPERATE_FORMATION,number(1,1)+number(2,1)+number(3,0))
        w=self.g.world()
        self.assertFalse(list(equipped_items(w,1)))
        self.assertEqual(w['gear_ids']['0'][0],6)
        self.assertEqual(len(w['gear_bag']),5)
        self.send(NINJA_OPERATE_FORMATION,number(1,0)+number(2,1)+number(3,0)+signed_number(4,1))
        self.send(198658,number(1,0)+number(2,3)+number(3,6))
        self.assertEqual(self.g.world()['gear_ids']['3'][0],6)
        self.send(SWAP_HOTKEY,number(1,0)+number(2,0)+number(3,1))
        self.assertEqual(self.g.world()['gear_ids']['3'][0],6)
        with self.g.update_world() as (w,_):
            apply_drag(w,self.g.formation(w,self.g.roster()),[[2,6]])
        w=LocalProtocol(self.path).world()
        self.assertEqual(w['gear_ids']['2'][0],6)
        self.assertEqual(w['inlays']['6'],[40701101])
        self.assertEqual(w['forge']['6'],4)
        self.assertEqual(sorted(n for ids in w['gear_ids'].values() for n in ids),list(range(1,21)))

    def test_summon_and_reload(self):
        from local_protocol import SET_TALENTS,MAIN_IDS
        with self.g.update_world() as (state,_):
            state.update(summons={'20000013':1,'20000010':2})
        data=number(1,0)+number(3,0)+number(4,0)
        self.send(SET_TALENTS,blob(1,data+signed_number(6,20000013)+signed_number(7,20000010)))
        self.send(SET_TALENTS,blob(1,data))
        page=fields(LocalProtocol(self.path).talent_page(MAIN_IDS[1]))
        self.assertEqual(sint(page[6]),20002223)
        self.assertEqual(sint(page[7]),20000720)
        info=fields(self.g.summon_info(self.g.world(),20000013))
        self.assertEqual((info[8],sint(info[9])),(3,20002223))

    def test_local_rival_auto_and_contacts(self):
        import native_fight,presence,pilots
        from unittest.mock import patch
        from local_protocol import GET_RANK
        from types import SimpleNamespace
        from collections import deque
        self.load_team()
        self.g.patrol_enabled=True
        scene=self.g.world()['scene']
        rivals=presence.patrol(self.g,self.session,scene,0)
        uid=2147483647
        key=number(1,uid)+number(2,1)+number(3,1)
        self.session.update(local_actors=set(rivals),luna_scene=scene,luna_seen=rivals)
        self.g.presence=SimpleNamespace(game=self.g,next_party=0,parties={},sheets={},bulletins=deque())
        pilots.tick(self.g.presence)
        self.assertIn(0,self.g.presence.sheets)
        data=fields(self.g.reply(request(GET_RANK,number(1,1)),self.session)[38:],repeated=(2,))
        self.assertEqual(len(data[2]),2)
        self.assertIn(8,self.send(217090,blob(1,key)+number(2,2)))
        self.send(458755,blob(1,key))
        self.assertIn(2,self.send(458753))
        self.send(458759,blob(1,key))
        self.assertNotIn(2,self.send(458753))
        self.send(native_fight.START,number(1,3)+blob(2,key))
        battle=self.session['pve']
        self.assertEqual(len(battle.living(1)),4)
        self.assertTrue(battle.auto)
        self.assertEqual(sint(self.send(native_fight.AUTO)[2]),0)
        self.assertEqual(sint(self.send(native_fight.AUTO)[2]),1)
        battle.sync()
        battle.energy=100
        for unit in battle.living(0):
            unit.delay=0
        battle.advance({1:1,2:1})
        while 'skill' not in battle.last_action and battle.wait:
            battle.advance(dict(enumerate(battle.wait,1)))
        first=min(battle.living(0),key=lambda u:u.queue)
        self.assertEqual(battle.last_action['skill'],first.skills[0])
        self.assertEqual(sint(self.send(native_fight.AUTO)[2]),0)

    def test_clans_only_offer_cards_in_chests_and_persist_by_main(self):
        import clan,packs
        from local_protocol import GET_CLASSES,CHANGE_CLASS,MAIN_IDS
        from unittest.mock import patch
        from queue import SimpleQueue
        from creator_dialog import collect
        self.g.set_player_level(60)
        catalog=clan.options(self.g)
        self.assertTrue(set(('Aburame','Hyuga','Nara','Uchiha','Uzumaki','Senju'))<=catalog.keys())
        allowed={item for row,pool in packs.catalog(self.g)[0].values() if row['type']=='1' for _,item in pool}
        original=self.g.current_skills(MAIN_IDS[1],True)
        for name,options in catalog.items():
            skills=[]
            for slot in clan.SLOTS:
                skill=next((s for s in options.values() if s['kind']==slot and s['id'] not in skills
                            and (len(skills)!=4 or not clan.overlaps(s,options[skills[3]]))),None)
                if not skill:
                    self.assertEqual(len(skills),4)
                    skills.append(0)
                    continue
                self.assertIn(skill['card'],allowed)
                self.assertIn(self.g.ninja_definition(skill['role'])['name'],clan.MEMBERS[name])
                skills.append(skill['id'])
            clan.configure(self.g,2,dict(clan=name,skills=skills))
            self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),[k for k in skills if k])
        profile=self.g.world()
        bad=dict(clan='Nara',skills=skills)
        with self.assertRaises(ValueError):
            clan.configure(self.g,2,bad)
        with self.assertRaises(ValueError):
            clan.configure(self.g,2,dict(clan=name,skills=skills[:4]+[skills[3]]))
        with self.assertRaises(ValueError):
            clan.configure(self.g,2,dict(clan=name,skills=[skills[1],skills[0],*skills[2:]]))
        self.assertEqual(profile,self.g.world())
        self.g=LocalProtocol(self.path)
        self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),[k for k in skills if k])
        self.send(CHANGE_CLASS,number(1,0))
        self.assertNotEqual(self.g.current_skills(MAIN_IDS[0],True),skills)
        self.send(CHANGE_CLASS,number(1,1))
        self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),[k for k in skills if k])
        self.g.creator_enabled=True
        with patch('creator_dialog.setup') as editor:
            self.send(GET_CLASSES)
            editor.assert_called_once_with(self.g,self.session)
        self.session['creator_queue']=SimpleQueue()
        self.session['creator_queue'].put((2,None))
        collect(self.g,self.session)
        self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),original)
        self.assertEqual(self.session['changed_ninja'],0)

    def test_custom_battle_frames_and_recorded_loadout(self):
        import clan
        from native_fight import Battle, main_moves, TINY
        from local_protocol import MAIN_IDS
        from world_data import xml_file
        from pathlib import Path
        import json
        from test_roster_protocol import sint
        cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
        ids=set(MAIN_IDS)|{11008501}
        frames={rid:set() for rid in ids}
        for row in xml_file(self.g.world_data().asset('config/battleFrameData/skill_frame.xml')):
            rid=int(row.findtext('NinjaId') or 0)
            if rid in frames:
                frames[rid].update(int(x.text) for x in row.findall('FrameInfoList/SkillId') if x.text)
        art={int(r.findtext('id')):int(r.findtext('resId') or 0)
             for r in xml_file(Path(__file__).parent/cfg['skill_catalog'])}
        for role in MAIN_IDS:
            for move in main_moves()[role]:
                self.assertIn(art[move],frames[role])
        self.assertNotIn(art[21008503],frames[10000201])
        self.assertIn(art[21008503],frames[11008501])
        kit=[21008507,21008503,21008504,21003106,21000254]
        self.g.set_player_level(60)
        clan.configure(self.g,2,dict(clan='Uchiha',skills=kit))
        battle=Battle(self.g,47,self.g.world(),[(11000201,60)],'Teste')
        hero=battle.living(0)[0]
        self.assertEqual(hero.skills,kit)
        wire=fields(hero.wire(20),repeated=(5,))
        self.assertEqual(wire[5],kit)
        self.assertEqual(fields(wire[9])[2],wire[5][0])
        battle.sync()
        rival=battle.living(1)[0]
        rival.hp=1000000
        def check(ack,index):
            cmd,payload=battle.advance(ack)[0]
            self.assertEqual(cmd,TINY)
            # A negative effect can follow the skill in the same tiny round.
            action=next(fields(raw) for raw in fields(payload,repeated=(1,))[1] if fields(raw)[1]==1)
            skill=fields(fields(fields(action[2])[2])[2])
            self.assertEqual(sint(skill[1]),main_moves()[hero.role][index])
            self.assertEqual(2 in skill,index==0)
            self.assertEqual(battle.last_action['skill'],kit[index])
        check({1:1,2:1},1)
        battle.choose({1:hero.pos,2:rival.pos})
        # Susano'o: Lâmina Curva repels. It opens the pursuit before the queued esoteric.
        check({1:1,2:1,3:1},2)
        check({1:1,2:1,3:2},0)
        self.assertIsNone(battle.follow_up)
        self.assertEqual(battle.energy,0)
        self.assertEqual(self.g.current_skills(hero.role,True),kit)

    def test_stalled_turn_never_grants_survival_credit(self):
        from native_fight import ACK_TIMEOUT,START,LOADED,OVER
        from local_protocol import PING
        from survival import SELECT
        import struct
        self.g.set_player_level(60)
        self.send(SELECT,number(1,1))
        self.send(START,number(1,47)+signed_number(14,1))
        frame=request(LOADED)
        self.g.reply(frame,self.session)
        self.g.notifications(frame,self.session)
        match=self.session['pve']
        wallet=self.g.world()
        match.sent_at-=ACK_TIMEOUT+1
        frames=self.g.notifications(request(PING),self.session)
        self.assertIn(OVER,[struct.unpack_from('>I',p,6)[0] for p in frames])
        self.assertEqual(wallet,self.g.world())
        self.assertNotIn('pve',self.session)
        self.send(START,number(1,47)+signed_number(14,1))

    def test_creator_visual_persistence_and_passive_variants(self):
        import clan
        from local_protocol import MAIN_IDS
        self.g.set_player_level(60)
        ids=[21008507,21008503,21008504,21003106,21000254]
        build=dict(clan='Uchiha',skills=ids)
        look=next(iter(self.g.benefits.wardrobe(self.g)))
        selection=dict(build=build,look=look,body=3,reset=False)
        with self.assertRaises(ValueError):
            clan.configure(self.g,2,selection)
        with self.g.update_world() as (w,_):
            w.update(wardrobe_all=True,appearance_until=9999999999,appearance=11000201)
        clan.configure(self.g,2,selection)
        self.g=LocalProtocol(self.path)
        info=fields(self.g.player_info())
        self.assertEqual((info[4],info[16],info[24]),(MAIN_IDS[1],2,MAIN_IDS[2]))
        self.assertEqual(info[29],self.g.benefits.wardrobe(self.g)[look][2])
        before=self.g.world()
        for change in (dict(body=True),dict(body=6),dict(look=-1),dict(reset=True)):
            with self.assertRaises(ValueError):
                clan.configure(self.g,2,{**selection,**change})
        options=clan.options(self.g)['Uchiha']
        variant=next(s for s in options.values() if s['id']!=ids[3] and s['kind']=='passive'
                     and clan.overlaps(s,options[ids[3]]))
        dup=dict(clan='Uchiha',skills=ids[:4]+[variant['id']])
        with self.assertRaises(ValueError):
            clan.configure(self.g,2,dict(selection,build=dup))
        self.assertEqual(before,self.g.world())
        self.assertIsNone(clan.validate(self.g,dup,restore=True)[4])
        clan.configure(self.g,2,dict(build=None,body=3,look=0,reset=True))
        info=fields(self.g.player_info())
        self.assertEqual((info[24],info[29]),(MAIN_IDS[1],0))

    def test_main_skill_unlock_and_real_chakra(self):
        import clan
        from local_protocol import MAIN_IDS
        from native_fight import Battle
        opts=clan.options(self.g)['Uchiha']
        selected=[]
        for slot in clan.SLOTS:
            selected.append(next(k for k,v in opts.items() if v['kind']==slot and k not in selected))
        clan.configure(self.g,2,dict(clan='Uchiha',skills=selected))
        self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),selected[:2])
        self.g.set_player_level(60)
        battle=Battle(self.g,1,self.g.world(),[(11000201,60)],'Teste')
        hero=battle.living(0)[0]
        self.assertEqual(hero.skills,selected)
        self.assertEqual(hero.cost,opts[selected[0]]['cost'])
        self.assertEqual(hero.chase,selected[2])
        battle.sync()
        hero.delay=0
        battle.energy=100
        dst=battle.living(1)[0]
        dst.hp=1000000
        battle.choose({1:hero.pos,2:dst.pos})
        self.assertEqual(battle.energy,100-hero.cost)
        battle.advance({1:1,2:1})
        from native_fight import CHASE_CONDITIONS,technique
        opening,follow=map(technique,(selected[0],selected[2]))
        compatible=(follow.trigger in {CHASE_CONDITIONS.get(state) for state in opening.states}
                    or (follow.trigger==4 and 0<follow.threshold<=opening.hits))
        self.assertEqual(battle.follow_up,(hero.pos,dst.pos,2) if compatible else None)

    def test_senju_kit_applies_startup_effects_and_drains_chakra(self):
        import clan
        from native_fight import Battle,TINY
        self.g.set_player_level(60)
        self.g.grant_ninja(11001941,60)
        clan.configure(self.g,2,dict(clan='Senju',skills=[21023404,21023303,21033314,21013305,21043405]))
        match=Battle(self.g,47,self.g.world(),[(11002161,60),(11000801,60)],'Teste')
        hero,guy=match.living(0)
        src,dest=match.living(1)
        before=guy.stat(3)
        src.hp=dest.hp=10**7
        match.sync()
        cmd,payload=match.advance({1:1,2:1})[0]
        self.assertEqual(cmd,TINY)
        self.assertEqual(match.last_action['passives'],(21013305,))
        self.assertEqual(guy.stat(3),before*130//100)
        self.assertEqual(src.hp,10**7)
        cmd,packet=match.advance({1:1,2:1,3:1})[0]
        self.assertEqual(match.last_action['passives'],(21001946,))
        action=fields(fields(packet,repeated=(1,))[1][0])
        self.assertEqual(action[1],9)
        dialogue=fields(fields(action[9])[1])
        self.assertEqual((dialogue[2],dialogue[3],dialogue[4]),(1,1,guy.pos))
        self.assertEqual(src.hp,10**7)
        match.sync()
        match.energy=60
        match.enemy_energy=50
        match.choose({1:hero.pos,2:src.pos})
        self.assertEqual(match.energy,0)
        match.advance({1:2,2:2})
        self.assertEqual(match.last_action['skill'],21023404)
        self.assertLess(dest.hp,10**7)
        self.assertEqual(match.follow_up,(hero.pos,src.pos,2))
        match.advance({1:2,2:2,3:1})
        self.assertEqual(match.last_action['skill'],21033314)
        self.assertEqual((match.energy,match.enemy_energy),(50,0))
        self.assertIn('disabled',src.effects)

    def test_orochimaru_both_sides_have_chakra_and_status_effects(self):
        from native_fight import Battle
        self.g.grant_ninja(11002161,60)
        self.g.set_player_level(60)
        state=self.g.world()
        boss=Battle(self.g,47,state,[(11002161,60),(11000801,60)],'Teste')
        ally=next(u for u in boss.living(0) if u.role==11002161)
        enemy=boss.living(1)[0]
        self.assertIn(21002166,ally.skills)
        self.assertEqual(ally.skills[0],21002167)
        self.assertEqual(enemy.cost,40)
        boss.sync()
        boss.sync()
        boss.order=[enemy.pos]
        self.assertEqual(boss.enemy_energy,40)
        self.assertEqual(boss.energy,40)
        for member in boss.living(0):
            member.hp=10_000_000
        boss.advance({1:2,2:2})
        self.assertEqual(boss.last_action['skill'],21002167)
        self.assertEqual(boss.enemy_energy,0)
        self.assertEqual(boss.energy,40)
        self.assertTrue(boss.units[boss.last_action['target']].disabled)
        # The boss's knockdown can trigger a teammate before its normal attack.
        boss.advance({1:2,2:2,3:1})
        self.assertEqual(boss.last_action['pos'],101)
        self.assertEqual(boss.enemy_energy,0)
        boss.advance({1:2,2:2,3:2})
        self.assertEqual(boss.last_action['skill'],enemy.skills[1])
        target=boss.units[boss.last_action['target']]
        self.assertIn('poison',target.effects)
        boss.damage(enemy,enemy.hp,ally)
        boss.sync()
        self.assertEqual(enemy.hp,0)
        boss.sync()
        self.assertEqual(enemy.hp,enemy.stats[0]*40//100)

    def finish_match(self):
        from native_fight import LOADED,ROUND,OVER
        import struct
        frame=request(LOADED)
        self.g.reply(frame,self.session)
        for _ in range(150):
            events=self.g.notifications(frame,self.session)
            events=[e for e in events if struct.unpack_from('>I',e,6)[0]!=196630]
            kind=struct.unpack_from('>I',events[0],6)[0]
            if kind==OVER:
                return
            payload=fields(events[0][38:])
            ack=(number(1,payload[4])+number(2,payload[5]) if kind==ROUND else
                 number(1,payload[3])+number(2,payload[4])+number(3,payload[5]))
            frame=request(ROUND,ack)
            self.g.reply(frame,self.session)
        self.fail('Encontro sem fim')

    def test_survival_daily_claim_after_fight(self):
        from survival import OPEN,SELECT,TAKE,REFRESH,RECORD,box_rewards
        from native_fight import START
        self.load_team()
        self.g.set_player_level(60)
        self.g.grant_supplies()
        self.send(OPEN)
        self.send(SELECT,number(1,1))
        self.send(REFRESH)
        claim=number(1,1)
        self.send(TAKE,claim,False)
        fight=number(1,47)+signed_number(14,1)
        self.send(START,fight)
        self.finish_match()
        self.send(START,fight,False)
        self.send(RECORD)
        before=self.g.world()['items']['10600009']
        self.send(TAKE,claim)
        self.g=LocalProtocol(self.path)
        self.send(TAKE,claim,False)
        self.assertEqual(self.g.world()['items']['10600009'],before+dict(box_rewards(60,1,1))[10600009])
        self.assertNotIn('cleared',self.g.world())

    def test_wolf_route_movement_recovery_and_receipt(self):
        import native_fight as f
        from local_protocol import MOVE,GET_NPC_LOCATION
        self.load_team()
        self.g.grant_supplies()
        self.g.enable_intro()
        before=self.g.world()
        enter=self.send(f.ENTER,number(1,2026))
        start=fields(enter[4])
        self.assertGreater(start[1],1950)
        self.assertGreater(start[2],1207)
        with self.g.update_world() as (state,_):
            state.update(x=476,y=770)
            state['dungeon']['route_version']=2
        self.g=LocalProtocol(self.path)
        self.g.preload()
        self.assertEqual(self.g.world()['x'],start[1])
        self.assertEqual(self.g.world()['strength'],before['strength']-5)
        nav=self.g.world_data().navigation(2026001)
        x,y=f.nearest(nav,(start[1]-32,start[2]-16))
        self.send(MOVE,blob(2,f.point(x,y)))
        self.g.preload()
        self.assertEqual((self.g.world()['x'],self.g.world()['y']),(x,y))
        self.send(f.START,number(1,1)+signed_number(3,101),False)
        for wave,expected in enumerate(((106,118),(107,119),(101,))):
            rows=f.npcs(self.g,self.g.world())
            self.assertEqual([int(n['id']) for n in rows],list(expected))
            self.send(GET_NPC_LOCATION)
            self.g.notifications(request(GET_NPC_LOCATION),self.session)
            self.send(f.START,number(1,1)+signed_number(3,expected[0]))
            match=self.session['pve']
            self.assertEqual([u.role for u in match.living(1)],[int(r['roleId']) for r in rows])
            self.finish_match()
            if wave<2:
                self.assertNotIn('2026',self.g.world().get('cleared',{}))
                self.assertNotIn('income',self.session)
                self.g=LocalProtocol(self.path)
                self.g.preload()
        self.assertEqual(self.g.world()['cleared'],{'2026':1})
        self.assertEqual(self.session['income']['ryos'],self.g.world()['dungeon']['ryos'])
        self.send(f.FINISH)
        self.send(f.LEAVE)
        self.assertEqual(self.g.world()['scene'],before['scene'])
        self.assertNotIn('dungeon',self.g.world())

    def test_two_room_entry_and_portal(self):
        import native_fight as f
        from local_protocol import CHANGE_SCENE
        self.load_team()
        self.g.content={'freePlay':True}
        self.g.preload()
        before=self.g.world()
        self.assertEqual(self.send(f.ENTER,number(1,2416))[3],2416001)
        portal=number(1,1)+number(2,126)
        self.send(CHANGE_SCENE,portal,False)
        for npc,roles in ((123,[10000201,10000101,10000301]),(100,[11003101,11003201])):
            self.send(f.START,number(1,1)+signed_number(3,npc))
            battle=self.session['pve']
            self.assertEqual([u.role for u in battle.living(1)],roles)
            for u in battle.living(1):
                u.hp=0
            f.settle(self.g,self.session,battle,True)
            if npc==123:
                self.assertNotIn('income',self.session)
                self.assertEqual(self.send(CHANGE_SCENE,portal)[2],2416002)
                self.assertEqual(self.send(f.ENTER,number(1,2416))[3],2416002)
                self.assertEqual(self.g.world()['strength'],before['strength']-5)
        self.send(f.FINISH)
        self.send(f.LEAVE)
        self.assertEqual(self.g.world()['scene'],before['scene'])
        self.assertEqual(self.g.world()['cleared'],{'2416':1})

    def test_school_order_and_dialogues(self):
        from local_protocol import STORY_BEGIN,STORY_END
        from native_fight import START,ENTER,LEAVE,FINISH
        self.load_team()
        self.g.set_player_level(60)
        self.g.grant_supplies()
        self.g.enable_intro()
        with self.g.update_world() as (state,_):
            state.update(task_history=[10001,10006,10011,10016])
        self.send(ENTER,number(1,2031))
        self.send(STORY_BEGIN,number(1,117),False)
        for trigger,battle in ((108,30114001),(116,30114002)):
            from local_protocol import TASK_TRIGGER
            self.send(TASK_TRIGGER,number(1,trigger))
            self.assertNotIn(2,self.send(STORY_BEGIN,number(1,trigger)))
            self.g=LocalProtocol(self.path)
            self.assertEqual(self.send(STORY_BEGIN,number(1,trigger))[2],battle)
            self.send(STORY_END,number(1,trigger),False)
            self.send(START,number(1,6)+signed_number(4,battle))
            self.finish_match()
            self.send(STORY_END,number(1,trigger))
            self.g.notifications(request(STORY_END),self.session)
            if trigger==108:
                self.assertNotIn('cleared',self.g.world())
            else:
                self.assertEqual(self.g.world()['cleared'],{'2031':1})
                self.assertGreaterEqual(self.g.world()['fragments']['20400005'],80)
                self.send(FINISH)
        self.send(STORY_BEGIN,number(1,117))
        self.send(STORY_END,number(1,117))
        self.send(FINISH)
        self.send(LEAVE)
        self.assertEqual(self.g.world()['cleared'],{'2031':1})
        self.assertIn(10021,self.g.world()['task_history'])
        self.assertNotIn('dungeon',self.g.world())

    def test_gear_materials_balance_and_socket_survive_transfer(self):
        import equipment
        from world_data import xml_file
        from local_protocol import BUY_ITEM,GET_SHOP,GET_BAG,SHOP_PRICES
        self.load_team()
        self.g.grant_supplies()
        gems=xml_file(self.g.world_data().asset('config/bag/conf/GemItemCFG.xml'))
        for row in gems:
            key=int(row.findtext('id'))
            if key in equipment.GEMS:
                self.assertEqual(tuple(int(row.findtext('val'+str(i))) for i in range(1,6)),equipment.GEMS[key])
        with self.g.update_world() as (w,_): w.update(dianquan=24,yuanbao=40)
        old=self.g.attributes(self.g.roster()[0])[0]
        listed=fields(self.g.reply(request(GET_SHOP),self.session)[38:],repeated=(2,))
        prices={fields(v)[1]:fields(v)[3] for v in listed[2]}
        for item in [40701101,12300008,12300006,12300007]:
            self.assertEqual(prices[item],SHOP_PRICES[item])
            self.send(BUY_ITEM,number(1,item)+number(2,1))
        self.assertEqual(self.g.world()['dianquan'],6)
        self.send(BUY_ITEM,number(1,12300007)+number(2,1)+number(3,0))
        self.assertEqual(self.g.world()['yuanbao'],36)
        self.send(BUY_ITEM,number(1,40701101)+number(2,6),False)
        self.send(198663,number(4,1))
        self.assertEqual(self.send(198662,number(1,1))[5],1)
        self.send(198666,number(1,1)+number(2,1))
        gem=number(1,0)+number(2,1)+blob(3,number(2,40701101))
        self.send(198660,gem)
        after=self.g.world()
        self.send(198660,gem,False)
        self.send(198666,number(1,1),False)
        self.assertEqual(after,self.g.world())
        self.assertEqual(after['polish']['1'],[0,1,1,1,1])
        self.assertEqual(self.g.attributes(self.g.roster()[0])[0][0],old[0]+16)
        self.send(198658,number(1,1)+number(2,0)+number(3,1))
        self.g=LocalProtocol(self.path)
        info=fields(self.send(GET_BAG)[2])[4]
        slots=fields(info,repeated=(4,))[4]
        self.assertEqual(len(slots),5)
        self.assertEqual(fields(slots[0])[1],40701101)
        self.send(198658,number(1,0)+number(2,1)+number(3,1))
        self.send(198660,number(1,1)+number(2,1)+number(4,0))
        self.assertEqual(self.g.world()['items']['40701101'],1)
        self.assertFalse(self.g.world()['inlays']['1'])

    def test_remove_transfer_and_strengthen_keeps_identity(self):
        from local_protocol import GET_BAG
        from benefits import SASUKE,BUY
        self.load_team()
        self.g.set_player_level(60)
        self.g.grant_supplies()
        self.send(BUY,number(1,1))
        reserve=next(r[0] for r in self.g.roster() if r[1]==SASUKE)
        with self.g.update_world() as (w,_):
            w["money"]=1000
        first=self.g.attributes(self.g.roster()[0])[0]
        attrs=fields(self.send(198662,number(1,1))[2],repeated=(1,2))
        self.assertEqual(len(attrs[1]),5)
        self.assertEqual(len(attrs[2]),5)
        self.send(198665,number(1,1))
        self.send(198659,number(1,0)+number(2,1))
        def equip(action,seq,ok=True):
            self.send(198658,number(1,action)+number(2,seq)+number(3,1),ok)
        equip(1,0)
        self.assertNotEqual(self.g.attributes(self.g.roster()[0])[0],first)
        equip(1,0,False)
        self.assertEqual(fields(fields(self.send(GET_BAG)[2])[4])[3],2)
        equip(0,reserve)
        self.assertEqual(fields(fields(self.g.equipped(reserve,self.g.world()))[6])[5],1)
        self.g=LocalProtocol(self.path)
        equip(1,reserve)
        equip(0,0)
        self.assertEqual(self.g.world()['gear_bag'],{})
        self.assertEqual(self.g.world()['money'],900)
        self.assertEqual(self.g.world()['gear_levels'],{'1':2})
        self.assertEqual(self.send(250626,number(1,3)+number(2,reserve))[2][:2],number(1,1))
        self.assertEqual(fields(self.g.player_info())[24],SASUKE)
        self.send(250626,number(1,2))
        self.assertEqual(fields(self.g.player_info())[24],self.g.roster()[0][1])

    def test_recruit_from_draw_and_chapter_only_once(self):
        import packs,chapter,encounters
        from local_protocol import NINJA_CHANGED
        from unittest.mock import patch
        import struct
        self.g.set_player_level(60)
        pool=packs.recruits(self.g)
        eligible=packs.catalog(self.g)[0][10002][1]
        index,item=next(x for x in eligible if x[1] in pool)
        with patch('packs.secrets.choice',return_value=(index,item)),patch('packs.secrets.randbelow',return_value=0):
            self.send(packs.DRAW,number(1,10002)+number(2,1))
        self.assertEqual(self.g.world()['fragments'][str(item)],15 if item==chapter.NARUTO_FRAGMENT else 1)
        self.assertEqual(self.g.roster()[-1][1],pool[item])
        self.assertIsNone(self.g.roster()[-1][3])
        notes=self.g.notifications(request(packs.DRAW),self.session)
        self.assertIn(NINJA_CHANGED,[struct.unpack_from('>I',p,6)[0] for p in notes])
        for group,label in [(encounters.STORY,'story1'),(encounters.ELITE,'elite1')]:
            before=len(self.g.roster())
            for i in group:
                with self.g.update_world() as (w,db):
                    chapter.complete(self.g,w,i,db,self.session)
            self.assertIn(label,self.g.world()['chapter_rewards'])
            with self.g.update_world() as (w,db):
                chapter.complete(self.g,w,i,db,self.session)
            self.assertEqual(len(self.g.roster()),before+1)
        self.g=LocalProtocol(self.path)
        self.g.preload()
        self.g.ninja_package()

    def test_card_package_cost_and_native_indexes(self):
        from local_protocol import BUY_ITEM
        from packs import catalog,DRAW,FILTER,LIST
        self.g.set_player_level(60)
        self.g.grant_supplies()
        with self.g.update_world() as (w,_): w.update(dianquan=9000)
        self.assertIn(2,fields(self.g.reply(request(LIST),self.session)[38:],repeated=(2,)))
        for key,scroll,n in [(10004,10830001,10),(10002,10800005,1)]:
            if n==1:
                self.send(DRAW,number(1,key)+number(2,n))
                self.assertIn(str(key),self.g.world()['next_draw'])
            self.send(DRAW,number(1,key)+number(2,n),False)
            self.send(BUY_ITEM,number(1,scroll)+number(2,n))
            pack=catalog(self.g)[0][key]
            self.assertIn(2,self.send(FILTER,number(1,int(pack[0]['type']))))
            result=fields(self.g.reply(request(DRAW,number(1,key)+number(2,n)),self.session)[38:],repeated=(3,))
            self.assertEqual(len(result[3]),n)
            self.assertTrue(all(fields(q)[1] in dict(pack[1]) for q in result[3]))
            self.assertEqual(self.g.world()['items'][str(scroll)],0)
        self.assertEqual(sum(self.g.world()['summon_cards'].values()),10)
        self.assertTrue(self.g.world()['summons'])

    def test_migrate_real_victory_once_and_reroute(self):
        from chapter import resume
        self.g.grant_supplies()
        self.g.enable_intro()
        with self.g.update_world() as (w,_):
            w.update(task_history=[10001,10006,10016],task_ready=10011)
        task=self.g.active_task(self.g.world())
        self.assertEqual(fields(self.g.task_info(task,self.g.world()))[3],1)
        resume(self.g)
        self.assertNotIn(10011,self.g.world()['task_history'])
        with self.g.update_world() as (w,_):
            w.update(cleared={'2030':1},task_ready=10011)
        old=self.g.world()
        resume(self.g)
        after=self.g.world()
        self.assertEqual(after['money'],old['money']+2000)
        self.assertEqual(after['task_history'].count(10011),1)
        self.assertEqual(self.g.active_task(after)['id'],10021)
        resume(self.g)
        self.assertEqual(self.g.world(),after)

    def test_contract_bonus_rune_and_practice_survive_reopen(self):
        from supplies import CONTRACTS, CARRY, STORE, BUY, PRACTICE, UNLOCK, READY, RUNE, SHOW, LIMIT_BUTTON, PACKS
        with self.g.update_world() as (w,_):
            w.update(summons={'20000010':1},money=12000)
        before=self.g.attributes(self.g.roster()[0])[0]
        overview=self.send(PRACTICE,number(1,0))
        self.assertEqual(fields(fields(overview[2])[4])[1],0)
        self.send(LIMIT_BUTTON)
        self.send(PACKS,number(1,1))
        self.send(STORE,number(1,1))
        self.send(CARRY,signed_number(1,0)+signed_number(2,2),False)
        self.send(CARRY,signed_number(1,0)+signed_number(2,1))
        self.assertEqual(len(fields(self.send(CONTRACTS)[2],repeated=(1,))[1]),3)
        self.assertEqual(self.g.attributes(self.g.roster()[0])[0][0],before[0]+20)
        self.send(SHOW,number(1,20000010))
        self.assertEqual(self.send(PRACTICE,number(1,20000010))[4],20000010)
        unlock=number(1,20000010)+number(2,1620001)
        self.send(UNLOCK,unlock,False)
        self.send(BUY,number(1,1)+number(2,1)+number(4,2))
        self.assertEqual(self.send(READY)[2],20000010)
        self.send(UNLOCK,unlock)
        self.send(UNLOCK,unlock,False)
        self.send(UNLOCK,number(1,20000010)+number(2,1620003),False)
        self.send(BUY,number(1,1)+number(2,6))
        self.send(RUNE,number(1,1)+number(2,0)+blob(3,number(1,0)+number(2,72701011)))
        reopened=LocalProtocol(self.path)
        w=reopened.world()
        self.assertEqual(w['money'],7000)
        self.assertEqual(w['items']['10840001'],0)
        self.assertEqual(w['beast_training']['20000010'],[1620001])
        self.assertEqual(w['contracts'],{'0':20000010})
        self.assertEqual(w['socketed']['0'],{'0':72701011})
        self.assertEqual(reopened.attributes(reopened.roster()[0])[0][1],before[1]+10+2+5)
        self.send(RUNE,number(1,2)+number(2,0)+blob(4,number(1,0)+number(2,72701011)))
        self.assertEqual(self.g.world()['runes'],{'0':72701011})
        self.send(CARRY,signed_number(1,0)+signed_number(2,-1))
        self.assertEqual(self.g.attributes(self.g.roster()[0])[0],before)


    def test_native_battle_acks_and_reward_once(self):
        from native_fight import ENTER,LEAVE,START,LOADED,ROUND,TINY,FINISH,OVER,SURRENDER
        import struct
        self.load_team()
        self.g.set_player_level(60)
        self.g.grant_supplies()
        self.g.enable_intro()
        initial=self.g.world()
        start=number(1,1)+signed_number(3,352)
        self.assertEqual(self.send(ENTER,number(1,2030))[3],2030001)
        from local_protocol import STORY_BEGIN,STORY_END
        self.send(START,start,False)
        self.send(STORY_BEGIN,number(1,300))
        start=number(1,6)+signed_number(4,30113001)
        frame=request(LOADED)
        self.assertIn(2,self.send(START,start))
        self.assertFalse(self.g.reply(frame,self.session))
        self.assertFalse(self.g.reply(frame,self.session))
        events=self.g.notifications(frame,self.session)
        self.assertEqual([struct.unpack_from('>I',packet,6)[0] for packet in events].count(ROUND),1)
        self.assertEqual(self.g.world()['strength'],initial['strength']-5)
        self.send(SURRENDER)
        self.g.notifications(frame,self.session)
        self.assertEqual(initial['exp'],self.g.world()['exp'])
        self.send(FINISH,b'',False)
        def fight(start):
            frame=request(LOADED)
            self.send(START,start)
            self.g.reply(frame,self.session)
            for i in range(100):
                events=self.g.notifications(frame,self.session)
                self.assertTrue(events)
                events=[e for e in events if struct.unpack_from('>I',e,6)[0]!=196630]
                kind=struct.unpack_from('>I',events[0],6)[0]
                payload=fields(events[0][38:])
                if kind==OVER:
                    break
                self.assertIn(kind,(ROUND,TINY))
                ack=(number(1,payload[4])+number(2,payload[5]) if kind==ROUND else
                     number(1,payload[3])+number(2,payload[4])+number(3,payload[5]))
                frame=request(ROUND,ack)
                self.g.reply(frame,self.session)
                self.g.reply(frame,self.session)
            else:
                self.fail('missing battle result')
        fight(start)
        self.assertNotIn('cleared',self.g.world())
        self.send(FINISH,b'',False)
        self.send(STORY_END,number(1,300))
        self.g.notifications(request(STORY_END),self.session)
        self.send(STORY_BEGIN,number(1,301),False)
        fight(number(1,1)+signed_number(3,352))
        self.assertNotIn('cleared',self.g.world())
        self.send(STORY_BEGIN,number(1,301))
        self.send(STORY_END,number(1,301))
        events=self.g.notifications(request(STORY_END),self.session)
        self.assertIn(FINISH,[struct.unpack_from('>I',e,6)[0] for e in events])
        self.send(STORY_END,number(1,301),False)
        self.send(FINISH)
        self.send(FINISH)
        self.assertEqual(self.g.world()['cleared'],{'2030':1})
        self.assertEqual(self.g.world()['money']-initial['money'],5420)
        receipt=fields(self.send(FINISH)[3],repeated=(8,))
        self.assertEqual(receipt[1],5420)
        self.assertEqual(len(receipt[8]),3)
        self.send(LEAVE)
        self.assertEqual(self.g.world()['scene'],initial['scene'])

    def test_medals_reserve_and_outfits(self):
        from benefits import INFO, BUY, LOOKS, SET_LOOK, SASUKE
        self.load_team()
        self.g.grant_supplies()
        self.assertNotIn(4,self.send(LOOKS))
        with self.g.update_world() as (state,_):
            state.update(wardrobe_all=True,yuanbao=20000,dianquan=20000)
        outfits=fields(self.g.reply(request(LOOKS),self.session)[38:],repeated=(4,))[4]
        self.assertEqual(len(outfits),43)
        self.send(SET_LOOK,number(1,fields(outfits[0])[1]))
        self.assertEqual(fields(self.g.player_info())[29],13100102)
        for i in (1,2):
            self.assertEqual(fields(self.send(INFO)[i+4])[2],0)
            self.send(BUY,number(1,i))
        self.assertEqual(self.g.world()['dianquan'],20000)
        self.assertEqual(self.g.roster()[-1][1],SASUKE)
        self.assertEqual(len(self.g.roster()),5)
        self.assertEqual(len(self.g.formation(self.g.world(),self.g.roster())['slots']),4)
        self.send(BUY,number(1,2),False)
        with self.g.update_world() as (state,_):
            state['medals'].update(genin=0,chunin=0)
        self.send(BUY,number(1,2))
        self.send(BUY,number(1,1))
        self.send(BUY,number(1,3))
        self.assertEqual(self.g.world()['dianquan'],21600)
        self.send(BUY,number(1,3),False)
        self.assertEqual(self.g.world()['yuanbao'],18500)
        self.assertEqual(len(self.g.roster()),5)
        self.assertEqual(fields(self.g.player_info())[21],3)
        self.assertEqual(len(fields(self.g.ninja_package(),repeated=(1,))[1]),5)
        self.send(BUY,number(1,4),False)
        self.assertEqual(LocalProtocol(self.path).world()['yuanbao'],18500)

    def test_rank_queries_and_same_scene_level(self):
        from local_protocol import (GET_RANK, GET_NINJA_COUNT_RANK, GET_ARENA_RANK, GET_BOSS_RANK,
                                    GET_DUNGEON_RANK, GET_TEST_RANK, GET_FLOWER_RANK, GET_TOWER_RANK)
        from unittest.mock import Mock
        self.g.presence = Mock()
        self.g.presence.visible.return_value = {2:dict(id=2,level=70,category=3,name='Outro')}
        power = fields(self.send(GET_RANK,number(1,1))[3])
        self.assertEqual(power[2],1)
        self.assertEqual(power[6],fields(self.g.player_info())[14])
        local = fields(self.send(GET_RANK,number(1,2))[3])
        self.assertEqual(local[2],2)
        self.assertEqual(fields(self.send(GET_RANK,number(1,2)+number(2,2))[3])[2],1)
        self.assertEqual(fields(self.send(GET_NINJA_COUNT_RANK)[2])[6],1)
        for cmd in (GET_ARENA_RANK,GET_BOSS_RANK,GET_DUNGEON_RANK,GET_TEST_RANK,GET_TOWER_RANK):
            response = self.send(cmd)
            self.assertEqual(fields(response[2])[1],0)
            self.assertNotIn(3,response)
        self.assertNotIn(2,self.send(GET_FLOWER_RANK))

    def test_local_route_redirects_only_the_catalog_successor(self):
        from local_protocol import RECEIVE_TASK, CLAIM_TASK
        self.g.grant_supplies()
        self.g.enable_intro()
        with self.g.update_world() as (state,_):
            state.update(task_history=[10001,10006,10011], scene=1502001,x=960,y=368)
        self.send(CLAIM_TASK,number(1,10016))
        before = self.g.world()
        for _ in range(2):
            answer = self.send(RECEIVE_TASK,number(1,10021))
            self.assertEqual(fields(answer[2])[1],10021)
        self.send(RECEIVE_TASK,number(1,10011),False)
        self.send(CLAIM_TASK,number(1,10021),False)
        self.assertEqual(self.g.world(),before)

    def test_grazing_corners_need_open_alternate_cell(self):
        for scene, start, end, alternate in (
            (1003001,(1852,1570),(1596,1938),(80,70)),
            (2009001,(2744,463),(2748,690),(64,24))):
            nav = self.g.world_data().navigation(scene)
            nav.validate_route([start,end])
            nav.walkable.remove(alternate)
            with self.assertRaises(ValueError):
                nav.validate_route([start,end])

    def test_barrier_reveals_valid_portal_without_remote_teleport(self):
        data = number(1,104) + number(2,11)
        self.send(MAP_OBSTACLE,data,False)
        with self.g.update_world() as (state,_):
            state.update(scene=2009001,x=1468,y=370)
        for _ in range(2):
            target = fields(self.send(MAP_OBSTACLE,data)[2])
            self.assertEqual(target,{1:1468,2:370})
        restored = LocalProtocol(self.path).world()
        self.assertEqual(restored['revealed'],{'2009001':{'104':111}})
        self.assertEqual(self.g.relocate(111)['scene'],1009001)

    def test_perimeter_barrier_without_seek_point_replies_and_persists(self):
        self.g.set_player_level(60)
        data=number(1,108)+number(2,11)
        with self.g.update_world() as (state,_):
            state.update(scene=2015007,x=1044,y=806)
        self.send(MAP_OBSTACLE,data,False)
        self.assertFalse(self.g.world().get('revealed'))
        with self.g.update_world() as (state,_):
            state.update(x=692,y=662)
        self.assertEqual(fields(self.send(MAP_OBSTACLE,data)[2]),{1:692,2:662})
        restored=LocalProtocol(self.path)
        self.assertEqual(restored.world()['revealed']['2015007']['108'],105)
        self.assertEqual(restored.relocate(105)['scene'],2015011)

    def test_rope_captures_both_directions_and_invalid_landing(self):
        for scene, origin, payload, target, back in [
            (1003001, (539, 2082), '08dd0c10071a0608ef0310d00d', (495,1744), (550,2071)),
            (2009001, (2492,1362), '086c10071a0608b11210b107', (2353,945), (2491,1360)),
            (1004001, (232,1116), '08b30610071a05083110bb06', (49,827), (214,1118))]:
            with self.g.update_world() as (state, _):
                state.update(scene=scene, x=origin[0], y=origin[1])
            capture = bytes.fromhex(payload)
            response = self.send(MAP_OBSTACLE, capture)
            self.assertEqual(fields(response[2]), {1:target[0],2:target[1]})
            before = LocalProtocol(self.path).world()
            self.assertEqual((before['x'],before['y']),target)
            self.send(MAP_OBSTACLE,capture,False)
            prefix = number(1,fields(capture)[1]) + number(2,7)
            self.send(MAP_OBSTACLE,prefix + blob(3,number(1,10)+number(2,11)),False)
            self.assertEqual(self.g.world(),before)
            r = self.send(MAP_OBSTACLE,prefix + blob(3,number(1,back[0])+number(2,back[1])))
            self.assertEqual(fields(r[2]), {1:back[0],2:back[1]})

    def test_empty_blacklist_and_travel(self):
        self.assertEqual(set(self.send(GET_BLACK_LIST)),{1})
        dest = self.send(USE_SCENE_TELEPORT,number(1,2015002))
        loc = fields(dest[2])
        self.assertEqual(loc[1],2015002)
        self.assertEqual(self.g.world()['x'],loc[2])
        before = self.g.world()
        self.send(USE_SCENE_TELEPORT,number(1,999999999),False)
        self.assertEqual(self.g.world(),before)

    def load_team(self):
        for n in (11001941,11000101,11000301):
            self.g.grant_ninja(n)
        self.g.set_player_level(60)

    def positions(self):
        formation = fields(self.send(GET_FORMATION)[2],repeated=(4,))
        return {fields(n)[1]:sint(fields(n)[2]) for n in formation[4]}

    def test_actual_swap_remove_reinsert_and_presets(self):
        self.load_team()
        self.send(NINJA_OPERATE_FORMATION,bytes.fromhex('0800100118002004'))
        self.assertEqual(self.positions(), {0:0,1:2,2:1,3:3})
        self.send(NINJA_OPERATE_FORMATION,bytes.fromhex('0801100118002001'))
        self.assertNotIn(1,self.positions())
        self.send(NINJA_OPERATE_FORMATION,bytes.fromhex('0800100118002010'))
        self.send(SWAP_HOTKEY,number(1,0)+number(2,0)+number(3,3))
        self.g = LocalProtocol(self.path)
        self.assertEqual(self.positions(), {0:0,1:8,2:1,3:3})
        self.assertEqual(fields(fields(self.send(GET_FORMATION)[2])[5])[1],1)
        self.send(SWITCH_TEAM,number(1,1))
        self.assertEqual(self.positions(), {0:0,1:1,2:2,3:3})
        self.send(SWITCH_TEAM,number(1,0))
        self.assertEqual(self.positions()[1],8)
        self.assertEqual(self.send(GET_NINJA_TROOP)[4],self.send(GET_FORMATION)[2])
        before = self.g.world()
        for payload in ('080110001800','0800100118002012','0800100818002004','0800100118002001'):
            self.send(NINJA_OPERATE_FORMATION,bytes.fromhex(payload),False)
        self.assertEqual(self.g.world(),before)

    def test_stats_consistent_across_player_roster_formation(self):
        self.load_team()
        player = fields(self.g.player_info())
        ninjas = [fields(self.g.ninja_info(r)) for r in self.g.roster()]
        form = fields(self.send(GET_FORMATION)[2],repeated=(4,))
        self.assertGreater(player[11],164)
        self.assertEqual(player[11],fields(fields(ninjas[0][5])[5])[1])
        self.assertEqual(player[11],sint(fields(form[4][0])[4]))
        self.assertEqual(player[14],sum(n[11] for n in ninjas))
        self.assertEqual(player[14],sint(form[9]))

    def test_free_classes_and_per_class_talents(self):
        from local_protocol import GET_CLASSES, CHANGE_CLASS, SET_TALENTS, MAIN_IDS
        self.send(CHANGE_CLASS,number(1,0),False)
        self.g.set_player_level(60)
        self.assertIn(10,self.g.hud_types())
        self.assertEqual(self.send(GET_CLASSES)[3],1)
        original = self.g.current_skills(MAIN_IDS[1],True)
        page = number(1,0)+blob(2,'Fogo')+number(3,1)+number(4,1)
        page += blob(5,number(1,0)+number(2,1))
        self.send(SET_TALENTS,blob(1,page))
        changed = self.g.current_skills(MAIN_IDS[1],True)
        self.assertNotEqual(original,changed)
        self.send(SET_TALENTS,blob(1,number(1,0)+number(3,3)),False)
        for index in (0,2,3,4,1):
            self.send(CHANGE_CLASS,number(1,index)+number(2,0))
            self.assertEqual(fields(self.g.player_info())[4],MAIN_IDS[index])
            self.assertTrue(self.g.current_skills(MAIN_IDS[index],True))
        self.g = LocalProtocol(self.path)
        self.assertEqual(self.g.current_skills(MAIN_IDS[1],True),changed)
        self.assertEqual(self.g.character(),('Local',2,1))

    def test_equipment_feeding_shop_and_recovery(self):
        from local_protocol import (GET_EAT_EXP_INFO, GET_EAT_COST, EAT_EXP, GET_BAG, BUY_ITEM,
                                    GET_SHOP, FOODS, STARTER_GEAR, BAG_CHANGED, NINJA_CHANGED, UPDATE_SELF)
        import struct
        self.load_team()
        self.assertTrue(self.g.grant_supplies())
        self.assertFalse(self.g.grant_supplies())
        food = next(iter(FOODS))
        main = fields(self.g.ninja_info(),repeated=(6,))
        self.assertEqual(tuple(fields(e)[1] for e in main[6]),STARTER_GEAR)
        self.assertEqual(fields(self.g.player_info())[11],7527+44)
        items = fields(self.send(GET_BAG,number(1,1))[2],repeated=(2,))[2]
        self.assertEqual([fields(fields(i)[1])[2] for i in items],[99]*3)
        self.assertEqual(fields(self.send(GET_EAT_EXP_INFO,number(1,0))[6])[1],0)
        self.assertEqual(fields(self.send(GET_EAT_EXP_INFO,number(1,1))[6])[1],99)
        self.assertGreater(self.send(GET_EAT_COST,number(1,1)+number(2,food)+number(3,5))[2],0)
        before = self.g.world()
        feed = number(1,1)+number(2,food)
        self.send(EAT_EXP,feed+number(3,0)+number(4,1),False)
        self.send(EAT_EXP,feed+number(3,1)+number(4,200),False)
        self.assertEqual(self.g.world(),before)
        self.send(EAT_EXP,feed+number(3,1)+number(4,1))
        notes = self.g.notifications(request(EAT_EXP),self.session)
        self.assertEqual([struct.unpack_from('>I',p,6)[0] for p in notes],[BAG_CHANGED,NINJA_CHANGED,UPDATE_SELF])
        self.assertEqual(self.g.notifications(request(EAT_EXP),self.session),[])
        self.g = LocalProtocol(self.path)
        self.assertGreater(self.g.roster()[1][2],1)
        self.assertEqual(self.g.world()['items'][str(food)],98)
        self.assertFalse(self.g.grant_supplies())
        self.assertIn(2,self.send(GET_SHOP))
        with self.g.update_world() as (w,_): w.update(dianquan=5000)
        self.send(BUY_ITEM,number(1,food)+number(2,901))
        self.send(BUY_ITEM,number(1,food)+number(2,1),False)
        self.assertEqual(self.g.world()['items'][str(food)],999)
        self.assertEqual(self.g.world()['money'],before['money'])

    def test_missions_reopen_and_no_duplicate_claim(self):
        from local_protocol import (GET_TASKS, TASK_TRIGGER, STORY_BEGIN, STORY_END,
                                    CLAIM_TASK, TASK_HISTORY, TASK_UPDATE)
        self.g.set_player_level(60)
        self.g.grant_supplies()
        self.assertEqual(fields(self.send(GET_TASKS)[2])[1],12121)
        self.send(CLAIM_TASK,number(1,12121),False)
        self.send(STORY_BEGIN,number(1,1507),False)
        for scene, point, npc, task in [(1003001,(779,363),1507,12121),(2009001,(2774,1072),135,13501)]:
            with self.g.update_world() as (state, db):
                state.update(scene=scene,x=point[0],y=point[1])
            self.send(STORY_END,number(1,npc),False)
            self.send(TASK_TRIGGER,number(1,npc))
            self.send(STORY_BEGIN,number(1,npc))
            self.send(STORY_END,number(1,npc))
            import struct
            notes=self.g.notifications(request(STORY_END),self.session)
            self.assertEqual(struct.unpack_from('>I',notes[0],6)[0],TASK_UPDATE)
            self.g = LocalProtocol(self.path)
            self.assertEqual(fields(self.send(GET_TASKS)[2])[3],2)
            self.send(CLAIM_TASK,number(1,task))
            notes = self.g.notifications(request(CLAIM_TASK),self.session)
            self.assertEqual(struct.unpack_from('>I',notes[0],6)[0],198146)
            self.send(CLAIM_TASK,number(1,task),False)
        self.assertEqual(self.g.world()['money'],101500)
        self.assertEqual(self.g.world()['exp'],1014103)
        self.assertNotIn(2,self.send(GET_TASKS))
        history = self.g.reply(request(TASK_HISTORY), self.session)
        self.assertEqual(fields(history[38:],repeated=(2,))[2],[12121,13501])

    def test_accept_active_mission_again_after_login(self):
        from local_protocol import RECEIVE_TASK, CLAIM_TASK
        self.g.grant_supplies()
        self.g.enable_intro()
        with self.g.update_world() as (state,_):
            state.update(scene=2015003,x=998,y=733)
        self.send(CLAIM_TASK,number(1,10001))
        before = self.g.world()
        self.g = LocalProtocol(self.path)
        for _ in range(2):
            received = self.send(RECEIVE_TASK,number(1,10006)+number(2,0))
            self.assertEqual(fields(received[2])[1],10006)
        self.send(RECEIVE_TASK,number(1,10001),False)
        self.send(RECEIVE_TASK,number(1,10011),False)
        self.assertEqual(before,self.g.world())

    def test_intro_targets_and_xp_without_fabricated_dungeons(self):
        from local_protocol import CLAIM_TASK, GET_TASKS, GET_NPC_LOCATION
        self.g.grant_supplies()
        self.assertTrue(self.g.enable_intro())
        self.assertFalse(self.g.enable_intro())
        ids = [10001,10006,10016,10026,10036,10046]
        for q in self.g.world_data().introductions():
            if 'dungeon' in q:
                # This test isolates hand-ins. Battle validation has its own test.
                with self.g.update_world() as (state,_):
                    state.setdefault('task_history',[]).append(q['id'])
                continue
            mission = fields(self.send(GET_TASKS)[2])
            self.assertEqual(mission[1],q['id'])
            self.assertNotIn(5,mission)
            payload = number(1,q['id'])
            self.send(CLAIM_TASK,payload,False)
            with self.g.update_world() as (state, _):
                state.update(scene=q['scene'],x=q['point'][0],y=q['point'][1])
            packet = self.g.reply(request(GET_NPC_LOCATION),self.session)
            npcs = [fields(n) for n in fields(packet[38:],repeated=(2,))[2]]
            self.assertTrue(any(n[2]==6 and n.get(5)==q['list_id'] for n in npcs))
            self.send(CLAIM_TASK,payload)
            self.g = LocalProtocol(self.path)
            self.send(CLAIM_TASK,payload,False)
        state = self.g.world()
        self.assertEqual([i for i in state['task_history'] if i in ids],ids)
        self.assertEqual(state['money'],19000)
        self.assertEqual(fields(self.send(GET_TASKS)[2])[1],12121)
        key = 'upgradeExp' + self.g.ninja_definition()['levelType']
        used = sum(self.g.level_definition(i)[key] for i in range(1,state['level']))
        self.assertEqual(state['exp'] + used,37950)

    def test_ready_exploration_precedes_new_route(self):
        from local_protocol import GET_TASKS, CLAIM_TASK
        self.g.grant_supplies()
        with self.g.update_world() as (state, _):
            state['task_ready'] = 12121
        self.g.enable_intro()
        self.assertEqual(fields(self.send(GET_TASKS)[2])[1],12121)
        self.send(CLAIM_TASK,number(1,12121))
        self.assertEqual(fields(self.send(GET_TASKS)[2])[1],10001)
        self.assertEqual(self.g.world()['task_history'],[12121])

    def test_no_automatic_rewards_and_no_fabricated_dungeon_completion(self):
        from local_protocol import FIGHT_START,BEGIN_DUNGEON,GET_DUNGEON_LIST,OPEN_CAPTURE
        self.load_team()
        self.g.grant_supplies()
        self.g.enable_intro()
        with self.g.update_world() as (state,_):
            state.update(scene=2009001,x=1710,y=571)
        packet=self.g.reply(request(GET_DUNGEON_LIST),self.session)
        listing=fields(packet[38:],repeated=(2,3))
        self.assertEqual([fields(q)[1] for q in listing[2]],[2030,2031,2026,2027,2023,2051,2052,2053,2054,2060,2056,2055,2057,2061,2002])
        self.assertEqual(len(listing[3]),6)
        before=self.g.world()
        self.send(OPEN_CAPTURE,number(1,20000010))
        self.send(BEGIN_DUNGEON,number(1,99999),False)
        if self.g.world()['level']>=53:
            self.assertIn(2,self.send(FIGHT_START,number(1,22)))
            self.send(196694)
        else:
            self.send(FIGHT_START,number(1,22),False)
        self.assertEqual(self.g.world(),before)

    def test_naruto_forms_keep_sequence_and_choose_catalog_skills(self):
        from local_protocol import UPGRADE_NINJA_STAR
        self.load_team()
        self.g.stock_training()
        for i,(role,skill) in enumerate([(11000111,21000115),(11000101,21000104),(11000141,21000147),
                                         (11000141,21000147),(11000181,21000187)]):
            if i:
                self.send(UPGRADE_NINJA_STAR,number(1,2))
            rec=self.g.roster()[2]
            row=fields(self.g.ninja_info(rec))
            skills=fields(row[29],repeated=(11,))[11]
            self.assertEqual((row[1],row[2],fields(skills[0])[4]),(2,role,skill))
            formation=fields(self.send(GET_FORMATION)[2],repeated=(4,))
            self.assertEqual(sint(fields(formation[4][2])[3]),role)
        self.assertEqual(LocalProtocol(self.path).roster()[2][1],11000101)

    def test_captured_hidden_mask_and_character_panels(self):
        from local_protocol import SET_TALENTS, GET_PROMOTION, GET_AID, CMD_NINJA_PROPS_GET_PROPS_LIST
        self.g.set_player_level(60)
        self.send(SET_TALENTS,bytes.fromhex('0a21080012054c6f63616c180220012a04080010012a04080110012a0408021000400a'))
        self.assertEqual(sint(fields(self.g.talent_page())[9]),5)
        self.assertEqual(sint(self.send(GET_PROMOTION)[3]),100)
        r=self.g.reply(request(CMD_NINJA_PROPS_GET_PROPS_LIST,number(1,3)),self.session)
        self.assertEqual(len(fields(r[38:],repeated=(2,))[2]),10)
        self.assertIn(2,self.send(GET_AID,number(1,1)))

    def test_training_stars_and_awakening(self):
        from local_protocol import AWAKEN_NINJA, UPGRADE_NINJA_STAR, STRENGTHEN_NINJA
        self.load_team()
        self.send(AWAKEN_NINJA,number(1,2),False)
        self.send(UPGRADE_NINJA_STAR,number(1,2),False)
        self.assertTrue(self.g.stock_training())
        before = self.g.world()
        for n in [1,2]:
            reply = self.send(UPGRADE_NINJA_STAR,number(1,2))
            self.assertEqual(sint(fields(reply[2])[15]),n)
        self.assertEqual(self.g.world()['fragments']['20400002'],240)
        self.send(UPGRADE_NINJA_STAR,number(1,0))
        self.send(AWAKEN_NINJA,number(1,0),False)
        self.send(UPGRADE_NINJA_STAR,number(1,0))
        self.assertEqual(fields(self.send(AWAKEN_NINJA,number(1,0))[2])[7],1)
        self.send(STRENGTHEN_NINJA,bytes.fromhex('080010041802'))
        g=LocalProtocol(self.path)
        self.assertFalse(g.stock_training())
        self.assertEqual(g.world()['items']['10600009'],939)
        self.assertEqual(g.world()['practice']['0'],[0,0,0,60,0])
        self.assertEqual(g.world()['awaken']['0'],1)

    def test_observed_destination_completes_exploration(self):
        from local_protocol import MOVE, GET_TASKS, CLAIM_TASK
        self.g.set_player_level(60)
        self.g.grant_supplies()
        with self.g.update_world() as (state, db):
            state.update(scene=1003001,x=828,y=402)
        self.send(MOVE,blob(2,number(1,828)+number(2,402)))
        self.assertEqual(fields(self.send(GET_TASKS)[2])[3],2)
        self.send(CLAIM_TASK,number(1,12121))
        self.assertEqual(self.g.world()['exp'],141000)
