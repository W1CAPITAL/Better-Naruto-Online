import json
from pathlib import Path
import tempfile
import unittest
import zlib
from xml.etree import ElementTree as ET

import avatars,benefits,clan,hall,luna_hud,native_fight,realm_content,run
from local_protocol import LocalProtocol,fields


class RealmTests(unittest.TestCase):
    def test_map_dock_hides_during_combat_and_discards_late_panel(self):
        import luna_panel,shutil,subprocess
        if not shutil.which('node'):
            self.skipTest('Teste do painel requer Node')
        js=luna_panel.render('test',{}).decode().split('<script>')[1].split('</script>')[0]
        env="""
        const assert=require('node:assert/strict'),window={},nodes={};
        let map=false,tick,requests=0,finish;
        const make=()=>({style:{},className:'',appendChild(){},focus(){}});
        const document={getElementById:id=>nodes[id]||(nodes[id]=make()),
                        addEventListener(){},createElement:make};
        const setInterval=fn=>{tick=fn};
        const fetch=async url=>{
          if(url==='/luna/notice')return {json:()=>({map})};
          requests++;
          return new Promise(resolve=>{finish=()=>resolve({json:()=>({weekly:[]})})});
        };
        """
        checks="""
        async function check(visible){
          map=visible;tick();await new Promise(setImmediate);
          assert.equal(nodes.lunaDock.style.display,visible?'flex':'none');
        }
        (async()=>{
          await check(false);window.lunaHall();assert.equal(requests,0);
          await check(true);window.lunaHall();assert.equal(nodes.luna.className,'open');
          await check(false);assert.equal(nodes.luna.className,'');
          finish();await new Promise(setImmediate);window.lunaMarket();
          assert.equal(requests,1);assert.equal(nodes.luna.className,'');
          await check(true);window.lunaMarket();assert.equal(requests,2);
        })().catch(e=>{console.error(e);process.exitCode=1});
        """
        subprocess.run(['node','-'],input=(env+js+checks).encode('utf8'),check=True,timeout=10)

    def test_weekly_panel_claim_and_battle_notice(self):
        import luna_panel,shutil,subprocess
        if not shutil.which('node'):
            self.skipTest('Teste do painel requer Node')
        js=luna_panel.render('test',{}).decode().split('<script>')[1].split('</script>')[0]
        env="""
        const assert=require('node:assert/strict'),window={},nodes={};
        let scene={map:true},tick,claimed=false;
        const calls=[];
        function make(){
          return {style:{},className:'',children:[],
                  set textContent(value){this.text=value;this.children=[]},
                  get textContent(){return this.text},
                  appendChild(child){this.children.push(child)},focus(){}};
        }
        function find(node,condition){
          return condition(node)?node:node.children.map(n=>find(n,condition)).find(Boolean);
        }
        const document={getElementById:id=>nodes[id]||(nodes[id]=make()),
                        addEventListener(){},createElement:make};
        const setInterval=fn=>{tick=fn};
        const fetch=async (url,opts)=>{
          if(url==='/luna/notice')return {json:()=>scene};
          calls.push(opts.body);
          claimed=claimed||opts.body==='hall login 20800';
          return {json:()=>({money:20,coupons:30,gold:0,day:20800,slot:1,
                   weekly:[10,15,20,25,30,40,75],rows:[{id:'login',taken:claimed}]})};
        };
        """
        checks="""
        const flush=()=>new Promise(setImmediate);
        (async()=>{
          tick();await flush();window.lunaWeek();await flush();
          assert.equal(nodes.headline.textContent,'Pacote de 7 dias');
          assert.equal(find(nodes.shelf,n=>n.className==='week').children.length,7);
          find(nodes.shelf,n=>n.textContent==='Resgatar').onclick();await flush();
          assert.deepEqual(calls,['hall','hall login 20800']);
          assert.equal(find(nodes.shelf,n=>n.textContent==='Resgatar'),undefined);
          scene={map:false,combat:{effects:[[0,'Lua',['Veneno ×2'],2]],turn:3,
                   guard:{phase:2,vigor:2,posture:30,due:5,marked:2,attack:'Corte Retardado'}}};
          tick();await flush();
          assert.equal(nodes.luna.className,'');
          assert.ok(find(nodes.fightInfo,n=>n.textContent?.includes('Veneno ×2')));
          assert.ok(find(nodes.fightInfo,n=>n.textContent?.includes('Corte Retardado · rodada 5')));
          scene={map:true};tick();await flush();assert.equal(nodes.fightInfo.children.length,0);
        })().catch(e=>{console.error(e);process.exitCode=1});
        """
        subprocess.run(['node','-'],input=(env+js+checks).encode('utf8'),check=True,timeout=10)

    def test_vigilia_panel_submits_the_server_turn(self):
        import luna_panel,shutil,subprocess
        if not shutil.which('node'):
            self.skipTest('Teste do painel requer Node')
        js=luna_panel.render('test',{}).decode().split('<script>')[1].split('</script>')[0]
        env="""
        const assert=require('node:assert/strict'),window={},nodes={},calls=[];
        let tick;
        function make(){
          return {style:{},className:'',children:[],
                  set textContent(value){this.text=value;this.children=[]},
                  get textContent(){return this.text},
                  appendChild(child){this.children.push(child)},focus(){}};
        }
        function find(node,label){
          return node.textContent===label?node:node.children.map(n=>find(n,label)).find(Boolean);
        }
        const document={getElementById:id=>nodes[id]||(nodes[id]=make()),
                        addEventListener(){},createElement:make};
        const setInterval=fn=>{tick=fn};
        const fetch=async (url,opts)=>{
          if(url==='/luna/notice')return {json:()=>({map:true})};
          calls.push(opts.body);
          if(opts.body==='hall')return {json:()=>({rows:[]})};
          const rev=opts.body==='vigilia'?5:6;
          return {json:()=>({status:'fighting',stage:0,turn:rev,rev,playerHP:100,vigor:3,
            hp:50,poise:4,places:['Passagem'],encounter:{area:'Passagem',story:'Siga os sinos.',enemy:'Sentinela',hp:88,poise:32},
            warning:{type:'cut',name:'Corte frontal'},actions:['attack','parry'],log:[]})};
        };
        """
        checks="""
        const flush=()=>new Promise(setImmediate);
        (async()=>{
          tick();await flush();window.lunaHall();await flush();
          find(nodes.sections,'Vigília da Brasa').onclick();await flush();
          assert.equal(nodes.balance.textContent,'Rodada 5');
          find(nodes.shelf,'Aparar −1 vigor').onclick();await flush();
          assert.deepEqual(calls,['hall','vigilia','vigilia 5 parry']);
          assert.equal(nodes.balance.textContent,'Rodada 6');
        })().catch(e=>{console.error(e);process.exitCode=1});
        """
        subprocess.run(['node','-'],input=(env+js+checks).encode('utf8'),check=True,timeout=10)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.g=LocalProtocol(Path(tmp.name)/'realm.db')
        self.g.register({1:2,2:b'Demo',3:1})
        self.session=dict(in_world=True)
        self.zero=dict(body=3,look=0,avatar=avatars.ZERO,build=None,style=None,reset=False,donors=0)

    def test_hud(self):
        r=run.load_resources()
        src=run.localize_swf(r.fetch('/flash/hud/HudPlugin.swf').read_bytes())
        patched=luna_hud.plugin(src)
        self.assertNotEqual(patched,src)
        from zero_four import unpack
        body_abc=next(v for t,v in unpack(patched) if t==82 and b'lunaHall' in v)
        self.assertNotIn(b'lunaGarden',body_abc)
        self.assertIn(b'lunaWeek',body_abc)
        self.assertEqual(luna_hud.plugin(patched),patched)
        body=luna_hud.menus(r.fetch('/flash/hud/menusCfg.xml').read_bytes())
        root=ET.fromstring(body if body.startswith(b'<') else zlib.decompress(body))
        menu={r.get('menuId'):r for r in root.iter('menuData')}
        self.assertEqual(menu['29'].get('sort'),'999')
        self.assertEqual(menu['33'].get('label'),'Pacote 7 dias')
        raw=r.fetch('/flash/archives/item1.pkg').read_bytes()
        def files(data):
            data=zlib.decompress(data)
            pos=0
            result={}
            while pos<len(data):
                n=int.from_bytes(data[pos:pos+2],'big')
                name=data[pos+2:pos+2+n]
                pos+=2+n
                size=int.from_bytes(data[pos:pos+4],'big')
                result[name]=data[pos+4:pos+4+size]
                pos+=4+size
            self.assertEqual(pos,len(data))
            return result
        old=files(raw)
        new=files(luna_hud.archive(raw))
        self.assertEqual(new.pop(b'flash/hud/menusCfg.xml'),ET.tostring(root,encoding='utf-8',xml_declaration=True))
        old.pop(b'flash/hud/menusCfg.xml')
        self.assertEqual(old,new)
        self.g.account=object()
        self.g.content={'hud':[40,26,34]}
        self.g.set_player_level(3)
        self.assertTrue({40,26,34}<=set(self.g.hud_types()))
        import threading
        from urllib.request import urlopen
        from types import SimpleNamespace
        server=run.make_server(r,0,game=SimpleNamespace(protocol=self.g))
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        for path,needle in [('/',b'lunaHall'),('/luna/moon.png',b'PNG'),('/luna/garden.jpg',b'\xff\xd8')]:
            with urlopen(f'http://127.0.0.1:{server.server_port}'+path,timeout=5) as response:
                self.assertIn(needle,response.read())

    def test_zero_loadout_and_action(self):
        g=self.g
        g.set_player_level(60)
        clan.configure(g,2,self.zero)
        ss=self.session
        for look in avatars.RESORT.keys()-{avatars.ONSEN}:
            self.assertEqual(fields(benefits.handle(g,benefits.SET_LOOK,{1:look},ss))[3],look)
        with self.assertRaises(ValueError):
            benefits.handle(g,benefits.SET_LOOK,{1:13105601},ss)
        self.assertTrue(hall.handle(g,ss,'garden spring')['spring'])
        self.assertFalse(hall.handle(g,ss,'garden back')['spring'])
        index=list(clan.options(g)).index('Uchiha')
        kit=[21008507,21008503,21008504,21003106,21000254]
        saved=hall.handle(g,ss,'skills '+str(index)+' '+' '.join(map(str,kit)))
        self.assertEqual(saved['equipped'],kit)
        self.assertEqual(g.world()['avatar_slot']['10000201'],avatars.ZERO)
        battle=native_fight.Battle(g,47,g.world(),[(11000201,60)],'Demo')
        battle.sync()
        hero=battle.living(0)[0]
        rival=battle.living(1)[0]
        rival.hp=999999
        battle.choose({1:hero.pos,2:rival.pos})
        battle.advance({1:1,2:1})
        self.assertEqual((battle.notice[0],battle.energy),(kit[0],0))
        self.assertEqual(rival.effects['confused'],2)
        self.assertLess(rival.hp,999999)
        battle.advance({1:1,2:1,3:1})
        # The esoteric causes confusion. Repulse comes from the common attack.
        self.assertEqual(battle.notice[0],kit[1])
        battle.advance(dict(enumerate(battle.wait,1)))
        self.assertEqual(battle.notice[0],kit[2])

    def test_game_catalog(self):
        g=self.g
        g.world_data().resources=run.load_resources()
        self.assertEqual(len(g.battles.catalog()),21)
        g.content=dict(freePlay=True)
        self.assertEqual(len(g.battles.catalog()),287)
        self.assertEqual(native_fight.district(g,2971)['role'],11001121)
        self.assertIn('role',native_fight.district(g,4191))
        self.assertTrue(native_fight.district(g,2001)['collect'])
        self.assertFalse(g.world().get('cleared'))

    def test_bad_rules(self):
        data=dict(schema=1,revision='a'*40,hud=[26,40,34],maps={},freePlay=True,
                  dialog=dict(garden=['test'],spring=['test']))
        self.assertEqual(realm_content.validate(json.dumps(data)),data)
        for field in [dict(effects={'1':'hp'}),dict(guildShop={'123':1}),dict(batch=-1),dict(tabs=['x'])]:
            with self.assertRaises(ValueError):
                realm_content.validate(json.dumps({**data,**field}))
