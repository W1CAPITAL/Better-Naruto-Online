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
            state.update(task_history=[10001,10006], scene=1502001,x=960,y=368)
        self.send(CLAIM_TASK,number(1,10016))
        before = self.g.world()
        for _ in range(2):
            answer = self.send(RECEIVE_TASK,number(1,10021))
            self.assertEqual(fields(answer[2])[1],10026)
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
        self.assertEqual(self.g.world()['exp'],676069)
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
        self.assertEqual(state['task_history'],ids)
        self.assertEqual(state['money'],19000)
        self.assertEqual(fields(self.send(GET_TASKS)[2])[1],12121)
        key = 'upgradeExp' + self.g.ninja_definition()['levelType']
        used = sum(self.g.level_definition(i)[key] for i in range(1,state['level']))
        self.assertEqual(state['exp'] + used,25300)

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

    def test_white_snake_capture_requires_a_fresh_nearby_target(self):
        from local_protocol import OPEN_CAPTURE, GET_SUMMONS, GET_SUMMON, FIGHT_START
        self.load_team()
        self.g.grant_supplies()
        payload = number(1,20000010)
        fight = number(1,22)
        self.send(OPEN_CAPTURE,payload,False)
        with self.g.update_world() as (state,_):
            state.update(scene=2009001,x=1710,y=571)
        self.assertEqual(self.send(OPEN_CAPTURE,payload)[2],53)
        self.send(FIGHT_START,fight,False)
        self.assertIn('Captura local',self.session['training_result'])
        after = self.g.world()
        self.assertEqual(after['capture']['total'],1)
        self.send(FIGHT_START,fight,False)
        self.assertEqual(self.g.world(), after)
        self.assertIn('20000010',after['summons'])
        self.g = LocalProtocol(self.path)
        self.assertEqual(self.send(OPEN_CAPTURE,payload)[6],2)
        self.assertEqual(fields(self.send(GET_SUMMON,payload)[2])[2],2)
        self.assertIn(1,fields(self.send(GET_SUMMONS)[2]))
        for left in (1,0):
            self.send(FIGHT_START,fight,False)
            self.assertEqual(self.send(OPEN_CAPTURE,payload)[6],left)
        before = self.g.world()
        self.send(FIGHT_START,fight,False)
        self.assertEqual(self.g.world(),before)

    def test_quick_training_and_spawn(self):
        from local_protocol import FIGHT_START, GET_NPC_LOCATION
        self.load_team()
        self.g.grant_supplies()
        with self.g.update_world() as (state, db):
            state.update(scene=1004001,x=91,y=711)
        response = self.g.reply(request(GET_NPC_LOCATION),self.session)
        npcs = [fields(n) for n in fields(response[38:],repeated=(2,))[2]]
        self.assertTrue(any(n[2]==2 and n[1]==1034 for n in npcs))
        # The interactive battle start is declined, training resolves separately.
        body = number(1,2)+signed_number(3,1034)
        r=self.send(FIGHT_START,body,False)
        self.assertIn('Treino rápido',fields(r[1])[2].decode())
        state = LocalProtocol(self.path).world()
        self.assertTrue(state['training']['won'])
        self.assertGreater(state['money'],0)
        self.send(FIGHT_START,body,False)
        self.assertEqual(self.g.world(),state)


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
        self.assertEqual(self.g.world()['exp'],94000)
