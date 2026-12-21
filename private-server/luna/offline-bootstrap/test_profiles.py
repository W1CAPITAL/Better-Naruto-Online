from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from urllib.request import urlopen
import json
import threading
import unittest
import struct
from xml.etree import ElementTree as ET
from local_protocol import LocalProtocol,fields,number,blob,CHAT
from test_local_protocol import request
import clan,avatars,guild,zero_four,live_chat
from accounts import Account,export_profile


class LunaProfile(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'test.db'
        self.game=LocalProtocol(self.path)
        self.game.register({1:2,2:b'Local',3:1})
        self.game.world()
        self.key=str(clan.MAIN_IDS[1])
        self.zero=dict(body=3,look=0,avatar=avatars.ZERO,build=None,style=None,reset=False,donors=0)

    def test_looks_are_separate(self):
        game=self.game
        self.assertEqual(avatars.profiles(game.world(),self.key,2)[0],'Original')
        build=dict(clan='Uchiha',skills=[21008507,21011703,21030256,21031706,21030254])
        custom=dict(self.zero,body=4,avatar='Atlas',style=[2,1,1,3,1,2,0],build=build)
        clan.configure(game,2,custom)
        clan.configure(game,2,self.zero)
        g=LocalProtocol(self.path)
        name,all_looks=avatars.profiles(g.world(),self.key,2)
        self.assertEqual(name,'Zero Four')
        self.assertEqual(all_looks['Atlas']['style'],custom['style'])
        self.assertEqual(all_looks['Atlas']['build'],build)
        self.assertEqual(fields(g.player_info())[24],int(self.key))
        self.assertEqual(json.loads(export_profile(self.path))['state']['avatar_slot'][self.key],name)
        for bad in [dict(self.zero,body=1),dict(self.zero,donors=4),dict(custom,avatar='Original')]:
            with self.assertRaises(ValueError):
                clan.configure(g,2,bad)
        clan.configure(g,2,custom)
        self.assertEqual(g.world()['main_builds'][self.key],build)
        clan.configure(g,2,dict(self.zero,avatar='Original',reset=True,body=2))
        self.assertNotIn('portrait_style',g.world())
        self.assertIn('Atlas',g.world()['avatars'][self.key])

    def test_native_assets_and_events(self):
        from run import load_resources,make_server
        resources=load_resources()
        self.game.world_data().resources=resources
        clan.configure(self.game,2,self.zero)
        server=make_server(resources,0,game=SimpleNamespace(protocol=self.game))
        self.addCleanup(server.server_close)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        origin='http://127.0.0.1:'+str(server.server_port)
        def fetch(path):
            with urlopen(origin+path,timeout=30) as r:
                self.assertEqual(r.headers.get('Cache-Control'),'no-store')
                return r.read()
        png=fetch('/assets/battle/role/head_110_100/'+self.key+'/1.png')
        self.assertEqual(struct.unpack_from('>II',png,16),(110,100))
        dialog=next(path for path in resources if path.startswith('/assets/newplot/dialog/'+self.key+'/'))
        original=resources[dialog].read_bytes()
        customized=fetch(dialog)
        self.assertNotEqual(customized,original)
        self.assertEqual(customized[16:24],original[16:24])
        self.assertEqual(resources[dialog].read_bytes(),original)
        world='/assets/role/npc/scene/npcres/10000301_outdoor.swf'
        for path in [world,'/assets/battle/role/left/'+self.key+'.swf','/assets/user/ninja/ninjaImg/'+self.key+'.swf']:
            old=resources[path].read_bytes()
            new=fetch(path)
            self.assertNotEqual(old,new)
            self.check_motion(old,new)
            self.assertEqual(old,resources[path].read_bytes())
        for role in clan.MAIN_IDS:
            old=resources[f'/assets/battle/role/left/{role}.swf'].read_bytes()
            self.check_motion(old,zero_four.bind(old,False))
        import benefits
        original=fetch(world)
        combat='/assets/battle/role/left/'+self.key+'.swf'
        default_fight=fetch(combat)
        combat_poses=set()
        poses=set()
        for look in (13100201,13101801):
            clan.configure(self.game,2,dict(self.zero,look=look))
            restored=LocalProtocol(self.path)
            self.assertEqual(avatars.profiles(restored.world(),self.key,2)[1][avatars.ZERO]['look'],look)
            model=fields(restored.player_info())[29]
            self.assertEqual(model,look+2)
            path=f'/assets/role/npc/scene/npcres/{model}_outdoor.swf'
            self.assertNotEqual(fetch(path),resources[path].read_bytes())
            poses.add(fetch(world))
            action=fetch(combat)
            self.check_motion(resources[combat].read_bytes(),action)
            combat_poses.add(action)
            benefits.handle(self.game,benefits.SHOW_LOOK,{1:0},{})
            self.assertEqual(fetch(world),original)
            self.assertEqual(fetch(combat),default_fight)
            benefits.handle(self.game,benefits.SHOW_LOOK,{1:1},{})
            self.assertEqual(fields(self.game.player_info())[29],model)
        self.assertEqual(len(poses),2)
        self.assertEqual(len(combat_poses),2)
        self.assertNotIn(default_fight,combat_poses)
        self.assertNotIn(original,poses)
        clan.configure(self.game,2,dict(self.zero,avatar='Original',reset=True,body=2))
        self.assertEqual(fetch(world),resources[world].read_bytes())

    def check_motion(self,old,new):
        def read(data):
            tags=zero_four.unpack(data)
            tree=ET.fromstring(next(v[6:] for t,v in tags if t==87 and v[6:14]==b'<actions'))
            return ([ET.tostring(t) for t in tree.findall('action')],[v for t,v in tags if t in (76,82)],
                    [v for t,v in tags if t==35])
        a,b,c=read(old)
        x,y,z=read(new)
        self.assertEqual(a,x)
        self.assertEqual(b,y)
        self.assertEqual(len(c),len(z))
        self.assertTrue(any(i!=j for i,j in zip(c,z)))

    def connect(self):
        self.account=Account('https://example.invalid',dict(id=4,rev=0,nickname='Local',token='a'*64),b'key')
        self.account.path=self.path
        self.game.account=self.account
        self.session={'authenticated':True,'in_world':True}

    @patch('accounts.remote')
    def test_power_published_once_for_legacy_profile(self,remote):
        from accounts import export_profile
        from types import SimpleNamespace
        self.connect()
        a=self.account
        a.last=export_profile(a.path)
        a.presence=SimpleNamespace(game=self.game)
        remote.return_value={'rev':1}
        a.flush()
        a.flush()
        remote.assert_called_once()
        data=remote.call_args.args[2]['save']
        self.assertEqual(data['power'],fields(self.game.player_info())[14])
        self.assertEqual(data['mac'],a.sign(data['payload']))

    @patch('accounts.remote')
    def test_power_published_before_presence_and_updates_with_guild(self,remote):
        self.connect()
        a=self.account
        remote.side_effect=[{'rev':1},{'rev':2}]
        a.flush()
        first=remote.call_args.args[2]['save']['power']
        self.assertGreater(first,0)
        a.guild={'me':{'skills':'{"1":3}'}}
        a.flush(self.game)
        self.assertEqual(remote.call_args.args[2]['save']['power'],first+15)
        a.flush(self.game)
        self.assertEqual(remote.call_count,2)

    @patch('accounts.remote')
    def test_duo_goes_to_s1_and_never_replays_in_chat(self,remote):
        self.connect()
        self.game.reply(request(CHAT,number(1,2)+number(2,1)+blob(3,'/dupla Lua')),self.session)
        self.assertEqual(remote.call_args.args[2]['body'],'/dupla Lua')
        a=self.account
        live_chat.receive(a,dict(channel=2,nickname='S1 • Dupla',sender=0,scene=1,body='T1',duo=True))
        self.assertFalse(a.history)
        notice=fields(a.inbox(1)[0])
        self.assertEqual((notice[1],notice[3]),(1,b'[Dupla] T1'))

    @patch('accounts.remote')
    def test_whisper_and_purge(self,remote):
        self.connect()
        a=self.account
        self.game.reply(request(CHAT,number(1,6)+number(2,1)+blob(3,'Olá')+blob(4,'Sol')),self.session)
        self.assertEqual(remote.call_args.args[2]['to'],'Sol')
        event=dict(channel=6,nickname='Sol',sender=8,listener='Local',to=5,scene=1,body='Somente aqui')
        live_chat.receive(a,event)
        live_chat.receive(a,dict(event,to=6))
        self.assertEqual(len(a.history),1)
        self.assertNotIn('Somente aqui',export_profile(self.path))
        incoming=fields(a.inbox(2)[0])
        self.assertEqual(fields(incoming[7])[1],1)
        live_chat.clear(a)
        live_chat.restore(a)
        self.assertEqual(a.inbox(2),[])
        self.assertFalse(live_chat.cache(a).exists())

    @patch('accounts.remote')
    def test_intercept_only_credits_a_win(self,remote):
        import native_fight as fight
        self.connect()
        remote.return_value=dict(group=dict(id=1,name='Alpha',level=1),me=dict(rank=4,raids=0),
            routes=[dict(id=77,nickname='Lua',player=9,guild=2,category=3)])
        self.assertIn(5,self.game.hud_types())
        self.assertIn(67,self.game.hud_types())
        for won in (False,True):
            guild.handle(self.game,199197,{1:154},self.session)
            self.assertEqual(self.session['native_events'][-1][0],196632)
            match=self.session['pve']
            self.assertEqual(match.kind,13)
            self.assertEqual(remote.call_args.args[2]['op'],'routes')
            if won:
                with self.assertRaises(ValueError):
                    fight.settle(self.game,self.session,match,won)
                for rival in match.living(1):
                    rival.hp=0
            fight.settle(self.game,self.session,match,won)
            self.assertEqual(remote.call_args.args[2]['op'],'raid' if won else 'routes')

    def test_storage_wire_and_equipment_batch(self):
        from local_protocol import TAKE_BACK_NINJA,CARRY_NINJA,GET_NINJA_STORAGE,GET_NINJA_TROOP,varint
        g=self.game
        for n in [11001941,11000101,11000301,11000251]:
            g.grant_ninja(n)
        g.grant_supplies()
        ss={'authenticated':True}
        def send(cmd,body=b'',success=True):
            reply=fields(g.reply(request(cmd,body),ss)[38:])
            self.assertEqual(fields(reply[1])[1]==0,success)
            return reply
        def gear(kind,seq,*ids):
            return number(1,kind)+number(2,seq)+blob(3,b''.join(varint(i) for i in ids))
        old=g.world()
        send(198658,gear(1,3,17,999),False)
        self.assertEqual(old,g.world())
        send(198658,gear(1,3,17,19))
        send(198658,gear(0,4,17,19))
        self.assertEqual(g.world()['gear_ids']['4'][1],17)
        send(TAKE_BACK_NINJA,number(1,3))
        home=send(GET_NINJA_TROOP)
        reserve=fields(home[3],repeated=(1,))[1]
        self.assertEqual([fields(r)[1] for r in reserve],[3])
        self.assertEqual(send(GET_NINJA_STORAGE,number(2,1)+number(3,10))[2],b'')
        self.assertNotIn(3,g.formation(g.world(),g.roster())['keys'])
        self.assertFalse(any(g.world()['gear']['3']))
        self.assertEqual(LocalProtocol(self.path).world()['reserve'],[3])
        send(CARRY_NINJA,number(1,3)+number(2,1))
        self.assertIn(3,g.formation(g.world(),g.roster())['keys'])
        self.assertEqual(g.world()['reserve'],[1])
        send(TAKE_BACK_NINJA,number(1,0),False)

    def test_rounds_chakra_and_timeout(self):
        import native_fight as nf
        g=self.game
        f=nf.Battle(g,5,g.world(),[(11000201,20)],'Treino')
        for u in f.units.values():
            u.hp=u.stats[0]=10**8
        unit=f.living(0)[0]
        unit.delay=0
        unit.cost=20
        f.sync()
        reply=fields(f.choose({1:unit.pos,2:104}))
        self.assertEqual((f.energy,fields(fields(reply[2])[4])[1]),(0,0))
        with self.assertRaises(ValueError):
            f.choose({1:unit.pos,2:104})
        rounds=[(1,0)]
        while f.wait:
            event=f.advance(dict(enumerate(f.wait,1)))
            if event and event[0][0]==nf.ROUND:
                rounds.append((f.turn,f.energy))
        self.assertEqual(rounds,[(i,min(100,20*(i-1))) for i in range(1,11)])
        self.assertTrue(f.living(1))
        with self.assertRaises(ValueError):
            nf.settle(g,{},f,True)

    def test_second_chase_and_group(self):
        import native_fight as nf,luna_menu
        g=self.game
        g.set_player_level(60)
        choices=clan.options(g)['Uchiha']
        other=next(k for k,v in choices.items()
                   if v['kind']=='chase' and nf.technique(k).trigger==2
                   and not clan.overlaps(v,choices[21008504]) and v['unlock']<=60)
        build=dict(clan='Uchiha',skills=[21008507,21008503,21008504,21003106,other])
        clan.configure(g,2,build)
        g=LocalProtocol(self.path)
        with g.update_world() as (s,_):
            s['group_exam']=5
        ss={}
        luna_menu.dispatch(g,ss,'/grupo','11001941 11000251 11000301')
        f=ss['pve']
        self.assertEqual((len(f.living(0)),len(f.living(1)),f.floor['id']),(4,4,5))
        self.assertTrue(f.boss)
        self.assertEqual(len(g.roster()),1)
        hero,guy=f.living(0)[:2]
        self.assertEqual(hero.extra_chase,other)
        f.sync()
        while f.opening:
            f.advance(dict(enumerate(f.wait,1)))
            self.assertIn('passives',f.last_action)
        target=f.living(1)[1]
        target.hp=target.stats[0]=10**7
        f.strike(hero,target,False)
        self.assertEqual(f.last_action['skill'],21008503)
        for skill in [21008504,other]:
            f.advance(dict(enumerate(f.wait,1)))
            self.assertEqual(f.last_action['skill'],skill)
        old=guy.hp
        f.strike(guy,target,False)
        self.assertLess(guy.hp,old)
        self.assertEqual(guy.stacks,1)
        self.assertFalse(guy.effect('sealed',2))
        self.assertTrue(target.effect('burn',3))
        for u in f.living(1):
            u.hp=0
        nf.settle(g,ss,f,True)
        self.assertEqual(g.world()['group_exam'],6)
        self.assertEqual(g.world().get('exam',{}).get('stage',1),1)

    def test_shop_rotation_mood_and_hud(self):
        import luna_menu as shop
        self.assertNotEqual(list(shop.stock(17)),list(shop.stock(18)))
        prices={}
        for hour in range(24):
            for _,currency,item,price in shop.stock(hour):
                self.assertEqual(prices.setdefault(item,(currency,price)),(currency,price))
        self.assertEqual(set(prices),set(shop.products()))
        g=self.game
        g.grant_supplies()
        with g.update_world() as (w,_):
            w['money']=50000
        ss={}
        _,_,item,price=next(shop.stock())
        before=g.world()
        shop.purchase(g,ss,item,2)
        self.assertEqual(g.world()['money'],before['money']-2*price)
        with self.assertRaises(ValueError):
            shop.purchase(g,ss,item,1000)
        self.assertTrue({35,211,136}<=set(g.hud_types()))
        life=g.attributes(g.roster()[0])[0][0]
        shop.mood(g,197122,{1:0,3:2},ss)
        shop.mood(g,197123,{1:0,2:1},ss)
        self.assertGreater(g.attributes(g.roster()[0])[0][0],life)

    def test_movement_busy_then_recovers(self):
        import sqlite3
        from contextlib import closing
        g=self.game
        before=g.world()
        point=number(1,before['x'])+number(2,before['y'])
        with closing(sqlite3.connect(self.path)) as blocker:
            blocker.execute('BEGIN IMMEDIATE')
            with self.assertRaisesRegex(ValueError,'Perfil em gravação'):
                g.move(blob(2,point))
            blocker.rollback()
        self.assertEqual(before,g.world())
        g.move(blob(2,point))
        self.assertEqual(before,g.world())

    def test_desktop_menu_and_chat(self):
        from run import make_server
        from urllib.request import Request
        from urllib.error import HTTPError
        from local_protocol import PING
        g=self.game
        server=make_server({},0,game=SimpleNamespace(protocol=g))
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        endpoint=f'http://127.0.0.1:{server.server_port}/desktop'
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(endpoint,data=b'/guildas'),timeout=4)
        self.assertEqual(error.exception.code,403)
        headers={'X-Luna-Desktop':server.menu_key}
        error.exception.close()
        with self.assertRaises(HTTPError) as bad:
            urlopen(Request(endpoint,data=b'/guildas',headers=headers),timeout=4)
        self.assertEqual(bad.exception.code,400)
        bad.exception.close()
        with urlopen(Request(endpoint,data=b'/limpar',headers=headers),timeout=4) as r:
            self.assertEqual(r.read(),b'OK')
        self.connect()
        ss={'authenticated':True,'in_world':True}
        with patch('live_chat.clear') as clear:
            g.notifications(request(PING),ss)
            clear.assert_called_once_with(self.account)
        self.assertTrue(g.menu_requests.empty())

    def test_zero_wins_over_wardrobe(self):
        import benefits
        g=self.game
        clan.configure(g,2,self.zero)
        with g.update_world() as (w,_):
            w.update(wardrobe_all=True,current_look=13105601,show_look=True)
        state=g.world()
        self.assertEqual(fields(g.player_info())[29],0)
        self.assertEqual(fields(g.player_info())[24],10000201)
        reply=fields(benefits.handle(g,benefits.LOOKS,{},{}))
        self.assertEqual(reply[2],0)
        self.assertEqual(g.world()['current_look'],13105601)
        self.assertTrue(g.world()['show_look'])

    @patch('accounts.remote')
    def test_guild_creation_from_native_protocol(self,remote):
        from local_protocol import CMD_ZONE_SECONDARY_PASSWORD,LOGIN
        self.connect()
        g=self.game
        ss={'authenticated':True,'in_world':True}
        def send(cmd,data=b''):
            return fields(g.reply(request(cmd,data),ss)[38:])
        self.assertEqual(fields(send(LOGIN)[7])[1],1)
        self.assertEqual(fields(send(CMD_ZONE_SECONDARY_PASSWORD,number(1,1))[2])[1],1)
        denied=send(CMD_ZONE_SECONDARY_PASSWORD,number(1,2))
        self.assertNotEqual(fields(denied[1])[1],0)
        self.assertFalse(remote.called)
        remote.return_value=dict(group={'id':45,'name':'Luz Nova','level':1},me={'rank':4})
        reply=send(199169,blob(1,'Luz Nova')+number(2,0))
        self.assertEqual(fields(reply[1])[1],0)
        self.assertEqual(fields(reply[2])[1],45)
        self.assertEqual(remote.call_args.args[2],dict(op='create',name='Luz Nova'))
        self.assertEqual(ss['native_events'][0][0],199168)

    def test_group_native_catalog(self):
        import native_fight as nf
        g=self.game
        ss={'authenticated':True}
        response=fields(g.reply(request(221456,number(1,1)),ss)[38:])
        info=fields(response[2])
        self.assertEqual((info[4],info[5],info[7]),(1,50001001,1))
        nf.begin(g,ss,{1:65})
        self.assertEqual(ss['pve'].floor['battle'],info[5])

    def test_native_npc_merchant_prices(self):
        from luna_menu import VENDOR,TRADER,CURRENCY,hourly_limit,merchant_links
        from supplies import STORE,BUY
        import zlib
        g=self.game
        with g.update_world() as (w,_):
            w['money']=12000
        ss={'authenticated':True}
        read=lambda cmd,data: fields(g.reply(request(cmd,data),ss)[38:])
        for kind in (VENDOR,TRADER):
            result=read(STORE,number(1,kind))
            info=fields(result[2],repeated=(9,))
            items=[fields(row) for row in info[9]]
            self.assertTrue(items)
            currencies={CURRENCY['money'][0],CURRENCY['dianquan' if kind==VENDOR else 'yuanbao'][0]}
            self.assertEqual({row[7] for row in items},currencies)
            item=next(row for row in items if row[7]==CURRENCY['money'][0])
            balance=g.world()['money']
            outcome=read(BUY,number(1,kind)+number(2,item[1])+number(4,2))
            self.assertEqual(fields(outcome[1])[1],0)
            self.assertEqual(g.world()['money'],balance-2*item[4])
            total=hourly_limit(item[1])
            denied=read(BUY,number(1,kind)+number(2,item[1])+number(4,total))
            self.assertNotEqual(fields(denied[1])[1],0)
            self.assertEqual(g.world()['money'],balance-2*item[4])
        original=g.world_data().asset('flash/task/openuiConfig.xml').read_bytes()
        xml=ET.fromstring(zlib.decompress(merchant_links(original)))
        command=lambda n: xml.find(f"./hrefCfg[@id='{n}']").get('cmd')
        self.assertEqual(command(55),command(99))
        self.assertEqual(command(33),'rankingStore.cmd.OpenBlackMarketCommand')

    def test_extreme_survival_previews_all_and_charges_once(self):
        import survival as run
        g=self.game
        g.set_player_level(60)
        with g.update_world() as (w,_):
            w.setdefault('items',{})[str(run.EXTREME_SCROLL)]=1
        ss={}
        for _ in range(2):
            reply=fields(run.handle(g,run.SELECT,{1:3},ss))
            stages=fields(reply[2],repeated=(4,))[4]
            self.assertEqual(len(stages),5)
            for i,stage in enumerate(stages,1):
                party=run.opponents(3,i,60)
                roster=fields(fields(stage)[5],repeated=(5,))[5]
                self.assertEqual([fields(n)[1]>>1 for n in roster],[r for r,_ in party])
        self.assertEqual(g.world()['items'][str(run.EXTREME_SCROLL)],0)
        self.assertIn((run.EXTREME_SCROLL,1),run.box_rewards(60,2,6))

    def test_perimeter_bosses_from_native_map_requests(self):
        import native_fight as nf
        from local_protocol import signed_number
        g=self.game
        g.set_player_level(60)
        w=g.world_data()
        for npc,role in ((116,11002161),(118,11002031)):
            _,(x,y),_,model=w.enemies(2015007)[npc]
            self.assertEqual(model,role)
            with g.update_world() as (state,_):
                state.update(scene=2015007,x=x,y=y)
            ss={'authenticated':True}
            response=fields(g.reply(request(nf.START,number(1,1)+signed_number(3,npc)),ss)[38:])
            self.assertEqual(fields(response[1])[1],0)
            self.assertEqual(ss['pve'].boss,role)
            self.assertEqual([u.role for u in ss['pve'].living(1)],[role,19007401,19016601,19007501])

    def test_field_battles_match_the_clicked_model_and_region(self):
        import native_fight as nf
        import wild
        from world_data import field_xml
        from local_protocol import signed_number
        import xml.etree.ElementTree as ET
        import zlib
        g=self.game
        g.set_player_level(60)
        w=g.world_data()
        scene=wild.BRASA_FOREST
        raw=w.asset(f'config/role/npc/scene/npccfg_scene{scene}.xml').read_bytes()
        patched=field_xml(scene,raw)
        tree=ET.fromstring(patched if patched.startswith(b'<') else zlib.decompress(patched))
        targets={int(row['id']):row for row in w.npcs(scene)}
        for npc,(_, (x,y), _, role) in w.enemies(scene).items():
            with self.subTest(npc=npc):
                wire_row=tree.find(f"NPC[@id='{npc}']")
                self.assertEqual(wire_row.attrib,targets[npc])
                self.assertNotIn('Areia',wire_row.get('name'))
                for wins in (0,1,2):
                    with g.update_world() as (state,_):
                        state.update(scene=scene,x=x,y=y,wild_wins=wins)
                    ss={'authenticated':True}
                    response=fields(g.reply(request(nf.START,number(1,1)+signed_number(3,npc)),ss)[38:])
                    self.assertEqual(fields(response[1])[1],0)
                    match=ss['pve']
                    self.assertEqual(match.living(1)[0].role,role)
                    self.assertEqual(match.background,30117)
                    self.assertTrue(all(u.role in wild.REGIONAL_TEAMS[scene] for u in match.living(1)))
                    self.assertEqual(bool(match.guard),role==wild.BRASA_CAPTAIN)
        boss=next(u for u in match.living(1))
        boss.hp=boss.stats[0]//2
        guard=wild.BossGuard(boss.pos,pattern='brasa')
        guard.start_round(3,boss,match.living(0))
        self.assertEqual((guard.phase,guard.due,guard.windup),(2,5,'Corte Retardado'))
        guard.start_round(5,boss,match.living(0))
        self.assertEqual(guard.due,5)

    def test_field_only_kabuto_opens_with_his_own_moves(self):
        import native_fight as nf
        from local_protocol import signed_number
        g=self.game
        g.set_player_level(60)
        scene=2014001
        npc,(x,y)=next((npc,target[1]) for npc,target in g.world_data().enemies(scene).items()
                       if target[-1]==11002002)
        with g.update_world() as (state,_):
            state.update(scene=scene,x=x,y=y)
        ss={'authenticated':True}
        response=fields(g.reply(request(nf.START,number(1,1)+signed_number(3,npc)),ss)[38:])
        self.assertEqual(fields(response[1])[1],0)
        opponent=ss['pve'].living(1)[0]
        self.assertEqual((opponent.role,opponent.skills[1]),(11002002,21002008))

    def test_monthly_loot_and_boss_floor_prize(self):
        import exam,village
        g=self.game
        g.grant_supplies()
        ss={}
        with g.update_world() as (w,_):
            for _ in range(4):
                village.monthly_win(w)
            self.assertEqual(w['monthly']['wins'],3)
        before=g.world()['items'].get('10800005',0)
        village.handle(g,1057050,{1:1},ss)
        village.handle(g,1057049,{1:1},ss)
        with self.assertRaises(ValueError):
            village.handle(g,1057049,{1:1},ss)
        self.assertEqual(g.world()['items']['10800005'],before+2)
        self.assertEqual(dict(exam.floor_rewards(10))[10800005],2)

    def test_negative_combat_effects_and_expiration(self):
        import native_fight as nf
        g=self.game
        f=nf.Battle(g,5,g.world(),[(11000201,20)],'Treino')
        for unit in f.units.values():
            unit.hp=unit.stats[0]=100000
        hero=f.living(0)[0]
        enemy=f.living(1)[0]
        hero.delay=0
        hero.cost=0
        f.sync()
        hero.effect('sealed',2)
        self.assertEqual(fields(fields(hero.wire(100))[9])[4],4)
        with self.assertRaises(ValueError):
            f.choose({1:hero.pos,2:enemy.pos})
        cmd,_=f.advance(dict(enumerate(f.wait,1)))[0]
        self.assertEqual(cmd,nf.TINY)
        self.assertEqual(f.last_action['pos'],hero.pos)
        self.assertEqual(hero.disabled,0)
        enemy.effect('disabled',2)
        enemy.effect('burn',3)
        hp=enemy.hp
        f.advance(dict(enumerate(f.wait,1)))
        self.assertEqual((f.turn,enemy.hp,enemy.effects.get('burn',0)),(2,hp-5000,2))
        self.assertEqual(enemy.disabled,1)
        while f.turn<5:
            f.advance(dict(enumerate(f.wait,1)))
        self.assertEqual((hero.sealed,hero.disabled,enemy.effects.get('burn',0),enemy.disabled),(0,0,0,0))
        self.assertEqual(fields(fields(hero.wire(100))[9])[3],1)

    @patch('luna_menu.time.time',return_value=86400*20001+3600)
    def test_warehouse_tabs_checkout_and_wallet(self,clock):
        from luna_menu import SUN,MOON,STONE,CHECK_IN,award_warehouse_currency
        from local_protocol import UPDATE_SELF,PING
        g=self.game
        ss={'authenticated':True}
        with g.update_world() as (w,_):
            w.update(money=125,yuanbao=30,dianquan=25,shadow_sun=100,shadow_moon=100)
            w['items']={str(STONE):20,str(CHECK_IN):20}
        def send(cmd,payload=b'',repeat=()):
            return fields(g.reply(request(cmd,payload),ss)[38:],repeated=repeat)
        tabs=[fields(b,repeated=(6,)) for b in send(262128,repeat=(2,))[2]]
        self.assertEqual([t[5] for t in tabs],[SUN,MOON,STONE,CHECK_IN])
        for tab in tabs:
            item=fields(tab[6][0])
            purchase=number(1,item[1])+number(2,2)
            result=send(262129,purchase)
            self.assertEqual(fields(result[1])[1],0)
            self.assertEqual(g.world()['items'][str(item[2])],2)
        w=g.world()
        self.assertEqual([w[k] for k in ('money','yuanbao','dianquan')],[125,30,25])
        self.assertLess(w['shadow_sun'],100)
        self.assertLess(w['shadow_moon'],100)
        self.assertLess(w['items'][str(STONE)],20)
        self.assertLess(w['items'][str(CHECK_IN)],20)
        events=g.notifications(request(PING),ss)
        update=next(fields(event[38:]) for event in events if int.from_bytes(event[6:10],'big')==UPDATE_SELF)
        self.assertEqual((update[24],update[25]),(w['shadow_sun'],w['shadow_moon']))
        self.assertEqual(LocalProtocol(self.path).world(),w)
        with patch('luna_menu.time.time',return_value=(ss['warehouse_hour']+1)*3600):
            self.assertNotEqual(fields(send(262129,purchase)[1])[1],0)
        self.assertEqual(g.world(),w)
        with g.update_world() as (state,_):
            award_warehouse_currency(state,ss,moon=True,boss=True,now=86400)
            award_warehouse_currency(state,ss,moon=True,boss=True,now=86400)
        self.assertEqual(g.world()['items'][str(CHECK_IN)],w['items'][str(CHECK_IN)]+1)
        self.assertEqual(g.world()['items'][str(STONE)],w['items'][str(STONE)]+2)

    def test_local_visual_manifest_pins_build_and_hash(self):
        from hashlib import sha256
        from visual_packs import apply_manifest
        tmp=self.path.parent
        stub=tmp/'icon.png'
        raw=b'\x89PNG\r\n\x1a\nvisual fixture'
        stub.write_bytes(raw)
        manifest=tmp/'manifest.json'
        # Use the actual build-path structure even though the fixture is tiny.
        short='/assets/battle/role/head_45_45/10000501/1.png'
        target='/PT_NarutoAlpha6.00Build300'+short
        base=tmp/'base.png'
        newer=tmp/'different-build.png'
        original={target:base,short:newer}
        good=dict(archive=stub.name,source='kaguya',path=target,
                  completeFile=True,bytes=len(raw),sha256=sha256(raw).hexdigest())
        manifest.write_text(json.dumps({'resources':[good]}),'utf8')
        self.assertEqual(apply_manifest(original,manifest),(1,0))
        self.assertEqual(original[target],stub)
        self.assertEqual(original[short],newer)
        for change in (dict(sha256='0'*64),dict(archive='../icon.png')):
            manifest.write_text(json.dumps({'resources':[dict(good,**change)]}),'utf8')
            resources={target:base,short:base}
            self.assertEqual(apply_manifest(resources,manifest),(0,1))
            self.assertEqual(resources[target],base)
