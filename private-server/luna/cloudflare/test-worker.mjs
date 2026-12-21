import {LiveChat} from './live.mjs';
import test from 'node:test';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import worker from './worker.mjs';
import {EcosSimulation,playerInput} from './ecos-world.mjs';
import {paths} from './play3d/ecos/disciplines.js';
import {waymarks,blocks} from './play3d/ecos/vale.js';

test('catálogo de conteúdo independente do instalador',async()=>{
  const r=await worker.fetch(new Request('https://s1.test/v1/content'),{});
  const data=await r.json();
  assert.deepEqual(data.hud,[40,26,34]);
  assert.equal(data.freePlay,true);
  assert.equal(Object.values(data.maps).reduce((sum,v)=>sum+v[2],0),1359);
  assert.match(data.revision,/^[0-9a-f]{40}$/);
  assert.equal((await worker.fetch(new Request('https://s1.test/v1/content',{method:'POST'}),{})).status,405);
});
import {catalog} from './updates.mjs';

test('catálogo ignora rascunhos, versões incompletas e arquivos externos',()=>{
  function release(v){
    const tag_name='luna-s1-v'+v;
    return {tag_name,assets:['Luna-S1.zip','Instalar-Luna-S1-BNO.exe'].map(name=>({
      name,state:'uploaded',size:123,digest:'sha256:'+'c'.repeat(64),
      browser_download_url:'https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/'+tag_name+'/'+name
    }))};
  }
  const bad=release('1.13.0');
  bad.assets[0].browser_download_url='https://example.org/Luna-S1.zip';
  const list=[bad,{...release('1.14.0'),draft:true},{...release('1.15.0'),assets:[]}];
  assert.equal(catalog(list).latest,null);
  assert.equal(catalog([...list,release('1.9.0'),release('1.10.0')]).latest.version,'1.10.0');
});

function database(t) {
  const sqlite = new DatabaseSync(':memory:');
  t.after(() => sqlite.close());
  sqlite.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
  sqlite.exec(readFileSync(new URL('./hall.sql',import.meta.url),'utf8'));
  sqlite.exec(readFileSync(new URL('./battles.sql',import.meta.url),'utf8'));
  sqlite.exec(readFileSync(new URL('./vigilia.sql',import.meta.url),'utf8'));
  sqlite.exec(readFileSync(new URL('./ecos.sql',import.meta.url),'utf8'));
  sqlite.exec(readFileSync(new URL('./ecos-campaign.sql',import.meta.url),'utf8'));
  for(const [key,name] of [['a','Lúcia'],['b','B'],['c','C']]) {
    const hash=createHash('sha256').update(key.repeat(64)).digest('hex');
    sqlite.prepare('INSERT INTO profiles(login,nickname,category,salt,verifier,session,expires) VALUES(?,?,1,?,?,?,?)')
      .run(key,name,'salt','fixture',hash,Math.floor(Date.now()/1000)+300);
  }
  return {
    sqlite,
    prepare: sql => ({bind: (...args) => ({
      run: () => sqlite.prepare(sql).run(...args),
      all: () => ({results:sqlite.prepare(sql).all(...args)})
    })}),
    batch(statements) {
      sqlite.exec('BEGIN');
      try {
        const result = statements.map(s => s.all());
        sqlite.exec('COMMIT');
        return result;
      } catch (e) {
        sqlite.exec('ROLLBACK');
        throw e;
      }
    }
  };
}

test('Ecos usa a conta do S1 com sessão separada e origem persistida',async t=>{
  const DB=database(t),origin='https://s1.test';
  const secret='b'.repeat(64);
  const verifier=createHash('sha256').update('Luna:v1:old_player:'+secret).digest('hex');
  DB.sqlite.prepare('UPDATE profiles SET login=?,verifier=? WHERE id=1').run('old_player',verifier);
  async function send(route,data,session,source=origin){
    return worker.fetch(new Request(origin+'/ecos/api/'+route,{
      method:data?'POST':'GET',
      headers:{'Origin':source,'Content-Type':'application/json',...(session?{Cookie:session}:{})},
      body:data?JSON.stringify(data):undefined
    }),{DB});
  }
  assert.equal((await send('me')).status,401);
  assert.equal((await send('auth',{login:'old_player',secret},null,'https://outro.test')).status,403);
  const result=await send('auth',{login:'old_player',secret});
  assert.equal(result.status,200);
  const cookie=result.headers.get('set-cookie');
  assert.match(cookie,/Secure; HttpOnly; SameSite=Strict/);
  const session=cookie.split(';')[0];
  assert.equal((await send('hero',{path:'warden'},session)).status,200);
  assert.deepEqual(await (await send('me',null,session)).json(),{name:'Lúcia',path:'warden'});
  assert.equal((await send('hero',{path:'toString'},session)).status,400);
  assert.equal((await send('hero',{path:'ember'},session)).status,200);
  assert.equal((await (await send('me',null,session)).json()).path,'warden');
  assert.equal(DB.sqlite.prepare('SELECT session FROM profiles WHERE id=1').get().session,createHash('sha256').update('a'.repeat(64)).digest('hex'));
  assert.equal((await send('auth',{login:'new_player',secret,salt:'a'.repeat(32),register:true,name:'Aurora das Torres'})).status,200);
  await send('logout',{},session);
  assert.equal((await send('me',null,session)).status,401);
});

test('Ecos calcula movimento, patrulha, esquiva, invocação e vitória no servidor',()=>{
  const s=new EcosSimulation();
  const hero={path:'warden',quest:0,marks:0,checkpoint:0};
  const p=s.join(1,'Íon',hero),other=s.join(2,'Lia',hero);
  assert.equal(playerInput(JSON.stringify({x:2,z:0,move:''})),null);
  assert.equal(playerInput(JSON.stringify({x:1,z:1,move:'kill'})),null);
  assert.equal(playerInput(JSON.stringify({x:0,z:0,move:'attack',target:-1})),null);
  s.act(1,{x:0,z:-1,move:''},1000);s.step(1000);s.step(1200);
  assert.ok(p.z<43);assert.equal(other.z,43);
  p.x=6;p.z=32;s.act(1,{x:0,z:0,move:'use'},1300);
  assert.equal(p.quest,0);
  const trainee=s.training(1);
  assert.equal(trainee.type,'cadet');
  other.x=6;other.z=32;
  s.act(2,{x:0,z:0,move:'use'},1350);
  const otherTrainee=s.training(2);
  assert.notEqual(otherTrainee.id,trainee.id);
  trainee.hp=1;p.x=trainee.x;p.z=trainee.z+1.3;p.angle=0;
  s.act(1,{x:0,z:0,move:'',target:otherTrainee.id},1400);
  assert.equal(p.angle,0);
  s.act(1,playerInput(JSON.stringify({x:0,z:0,move:'attack',target:trainee.id})),1450);
  assert.equal(p.angle,Math.PI);
  s.step(1600);
  assert.equal(p.quest,1);
  assert.equal(other.quest,0);
  assert.equal(otherTrainee.hp,otherTrainee.max);
  const atWall={x:10,z:17.4};
  s.move(atWall,10,14.7);
  assert.ok(atWall.z>16.8);
  const atFormerPad={x:-5,z:-40};
  s.move(atFormerPad,-5,-44);
  assert.ok(Math.abs(atFormerPad.z+44)<1e-6);
  s.depart(2);
  assert.equal(s.training(2),undefined);
  for(const id of [1,2,3]){
    const hound=s.enemies.get(id);hound.hp=1;
    p.x=hound.x;p.z=hound.z+1.5;p.angle=Math.PI;
    s.act(1,{x:0,z:0,move:'attack'},1400+id*900);s.step(1550+id*900);
    assert.equal(hound.hp,0);
  }
  assert.equal(p.quest,2);
  p.x=-12;p.z=28;s.act(1,{x:0,z:0,move:'use'},4300);
  assert.equal(p.checkpoint,1);
  p.x=0;p.z=-45;s.act(1,{x:0,z:0,move:'use'},4500);
  assert.equal(p.quest,3);
  const boss=s.enemies.get(19);
  assert.equal([...s.enemies.values()].filter(e=>e.type==='echo'&&e.hp===62).length,2);
  p.x=boss.x;p.z=boss.z+1.0;p.hp=p.max;p.angle=Math.PI;
  s.act(1,{x:0,z:0,move:''},4600);s.step(4600);
  assert.ok(boss.wind>4600);
  const impact=boss.wind;
  s.act(1,{x:0,z:0,move:'parry'},impact-50);s.step(impact);
  assert.ok(boss.stunned>impact);
  assert.equal(p.hp,p.max);
  boss.hp=1;
  s.act(1,{x:0,z:0,move:'attack'},impact+450);s.step(impact+600);
  assert.equal(p.quest,4);
  assert.ok([...s.enemies.values()].filter(e=>e.type==='echo').every(e=>e.hp===0));
  p.x=6;p.z=32;
  const health=p.max;
  s.act(1,{x:0,z:0,move:'use'},impact+900);
  s.act(1,{x:0,z:0,move:'use'},impact+1100);
  assert.equal(p.completed,1);
  assert.equal(p.max,health+12);
});

test('Vale mantém a aceleração e o pouso a 30 e 144 Hz e freia o avanço contra o muro',()=>{
  function probe(rate){
    const room=new EcosSimulation();
    const p=room.join(1,'Luz',{path:'scout',quest:0,marks:0});
    room.step(1000);
    room.act(1,{x:0,z:-1,move:'jump'},1000);
    let peak=0;
    for(let i=1;i<=rate;i++){
      room.step(1000+1000*i/rate);peak=Math.max(peak,p.air);
    }
    assert.ok(peak>.82&&peak<.9);
    assert.equal(p.air,0);
    const result=p.z;
    p.x=10;p.z=17.5;
    room.act(1,{x:0,z:-1,move:'dodge'},2000);
    room.step(2250);room.step(2400);
    assert.ok(p.z>16.8&&!blocks(p.x,p.z,.34));
    room.act(1,{x:0,z:-1,move:'art'},2400);
    room.step(2650);room.step(2730);
    assert.ok(p.z>16.8&&!blocks(p.x,p.z,.34));
    return result;
  }
  assert.ok(Math.abs(probe(30)-probe(144))<.0001);
});

test('Cinco artes consomem vigor, respeitam recarga, alvos, guarda e alcance',()=>{
  assert.equal(Object.keys(paths).length,5);
  for(const [path,art] of Object.entries(paths)){
    const s=new EcosSimulation(),p=s.join(1,'Rio',{path,quest:0,marks:0});
    const front=s.enemies.get(1),back=s.enemies.get(2);
    Object.assign(front,{x:0,z:path==='storm'?34:38,wind:3000});
    Object.assign(back,{x:0,z:42});
    p.x=0;p.z=40;
    s.step(1000);
    s.act(1,{x:0,z:0,target:1,move:'art'},1000);
    assert.equal(p.vigor,art.vigor-32);
    s.step(1120);assert.equal(front.hp,front.max);
    s.step(1260);
    if(path==='warden'){
      assert.equal(p.guard,1260+art.guard);
      assert.equal(front.hp,front.max);
    }else assert.equal(front.hp,front.max-art.power,path);
    if(art.stagger)assert.ok(front.stunned>1260);
    assert.equal(back.hp,back.max-(art.area?art.power:0));
    if(path==='mystic'){
      const effects=s.snapshot(1260).effects.filter(e=>e.kind==='hit');
      assert.equal(effects.length,2);
      assert.ok(effects[0].seq<effects[1].seq);
    }
    s.act(1,{x:0,z:0,move:'art'},1700);
    assert.equal(p.cast,0);
    assert.equal(p.artReady,1000+art.cooldown);
  }
});

test('Trilha dos Marcos dá vigor uma vez e o santuário preserva disciplina e insígnia',()=>{
  const s=new EcosSimulation(),p=s.join(1,'Rio',{path:'ember',quest:1,marks:0,completed:1});
  const style={x:0,z:0,style:'storm',move:'style'};
  s.act(1,style,1000);assert.equal(p.path,'ember');
  for(const mark of waymarks){
    p.x=mark.x;p.z=mark.z+1;
    for(const time of [2000,2100])s.act(1,{x:0,z:0,move:'use'},time);
  }
  assert.equal(p.survey,7);assert.equal(p.vigor,paths.ember.vigor+8);
  p.x=-11;p.z=28;s.act(1,{x:0,z:0,move:'use'},3000);s.act(1,style,3200);
  assert.equal(p.path,'storm');
  const restored=s.join(1,'Rio',p);
  assert.equal(restored.vigor,paths.storm.vigor+8);
  assert.equal(restored.max,paths.storm.hp+12);
  assert.equal(restored.x,-12);
});

test('Zelador contorna a coluna da ruína e não causa dano através dela',()=>{
  const s=new EcosSimulation(),p=s.join(1,'Sol',{path:'warden',quest:2,marks:3});
  p.x=0;p.z=-43;s.act(1,{x:0,z:0,move:'use'},1000);
  for(const [id,e] of s.enemies)if(e.type==='echo')s.enemies.delete(id);
  const boss=s.enemies.get(19);p.z=-54;
  for(let t=1000;t<=8500;t+=100){
    s.act(1,{x:0,z:0,move:''},t);s.step(t);
    assert.equal(blocks(boss.x,boss.z,.34),false);
    if(t<=1800)assert.equal(p.hp,p.max);
  }
  assert.ok(p.hp<p.max);
});

test('Vigília resolve as três lutas no servidor, retoma o posto e credita uma vez',async t=>{
  const DB=database(t);
  DB.sqlite.prepare('UPDATE profiles SET save=?').run(JSON.stringify({payload:'{}'}));
  async function send(data,key='a') {
    const body=JSON.stringify(data);
    const r=await worker.fetch(new Request('https://s1.test/v1/vigilia',{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+key.repeat(64)
    }}),{DB});
    return [r.status,await r.json()];
  }
  assert.equal((await send({op:'view'},'d'))[0],401);
  const [code,first]=await send({op:'view'});
  assert.equal(code,200);
  assert.equal(first.stage,0);
  assert.equal((await send({op:'act',rev:0,move:'execute'}))[0],400);
  const [,opened]=await send({op:'act',rev:0,move:'parry',hp:0});
  assert.equal(opened.hp,74);
  assert.equal(opened.playerHP,100);
  assert.equal((await send({op:'act',rev:0,move:'parry'}))[0],409);
  assert.equal((await send({op:'view'},'b'))[1].rev,0);
  async function finish(run){
    for(let i=0;i<40 && run.status!=='finished';i++){
      assert.notEqual(run.status,'fallen');
      const move=run.status==='rest'?'continue':run.actions.includes('execute')?'execute':
        run.warning.type==='cut' && run.actions.includes('parry')?'parry':
        run.actions.includes('technique')?'technique':'attack';
      const [ok,next]=await send({op:'act',rev:run.rev,move});
      assert.equal(ok,200);
      run=next;
    }
    assert.equal(run.status,'finished');
    return run;
  }
  const won=await finish(opened);
  assert.equal(won.balance.dianquan,75);
  assert.equal((await send({op:'view'}))[1].rev,won.rev);
  const [,again]=await send({op:'act',rev:won.rev,move:'retry'});
  assert.equal((await finish(again)).balance.dianquan,75);
});

test('combate vinculado à conta e à formação, com resgate único',async t=>{
  const DB=database(t);
  async function send(input,key='a') {
    const body=JSON.stringify(input);
    const r=await worker.fetch(new Request('https://s1.test/v1/battle',{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+key.repeat(64)
    }}),{DB});
    return [r.status,await r.json()];
  }
  const open={op:'open',kind:1,party:[[500,100,40,70]],rivals:[[11000101,5],[11000201,5]],
    boss:false,field:false,step:0,elite:false,stage:5,level:5};
  assert.equal((await send(open,'d'))[0],401);
  assert.equal((await send({...open,rivals:[]}))[0],400);
  const [code,match]=await send(open);
  assert.equal(code,200);
  assert.deepEqual(match.stats,[[126,40,75,70,52],[136,40,75,70,52]]);
  const close={op:'finish',ticket:match.ticket,allies:[5],enemies:[0,0],turn:10,xp:999999};
  assert.equal((await send(close,'b'))[0],409);
  assert.equal((await send({...close,turn:11}))[0],400);
  for(const enemies of [[0,1],[0],[]])assert.equal((await send({...close,enemies}))[0],409);
  assert.equal((await send({...close,allies:[0]}))[0],409);
  assert.deepEqual(await send(close),[200,{xp:100,money:450,runes:2}]);
  assert.equal((await send(close))[0],409);
  const [,old]=await send(open);
  await send({...open,boss:true});
  assert.equal((await send({...close,ticket:old.ticket}))[0],409);
});
const defaults = {category:2,level:60,x:500,y:400,name:'Lúcia',scene:2015001};
test('expedições têm três vitórias por modalidade e dia, sem recompor tentativas entre lutas',async t=>{
  const {send,DB}=social(t);
  const start=kind=>send('a','battle',{op:'open',kind,level:60,stage:0,step:0,boss:false,
    field:false,elite:false,party:[[400,100,50,100]],rivals:[[11000101,60]]});
  for(const kind of [72,71]){
    for(let i=0;i<3;i++){
      const {ticket}=await start(kind);
      const finish=()=>send('a','battle',{op:'finish',ticket,turn:5,allies:[100],enemies:[0]});
      const win=await finish();
      assert.equal(win.status,200);
      assert.equal(kind===72?win.money:win.xp,kind===72?180000:84000);
      assert.equal((await finish()).status,409);
      assert.equal((await start(5)).status,200);
    }
    assert.equal((await start(kind)).error,'daily_limit');
  }
  DB.sqlite.exec("UPDATE luna_battles SET encounter=json_set(encounter,'$.daily.day',0)");
  assert.equal((await start(71)).status,200);
});

test('Salão: uma entrega por conta, sete dias e metas com progresso', async t=>{
  const DB=database(t);
  const day=Math.floor(Date.now()/86400000);
  const progress={day,wins:3,field:2,quests:1};
  DB.sqlite.prepare('UPDATE profiles SET save=? WHERE id=1').run(JSON.stringify({payload:JSON.stringify({state:{hall_today:progress}})}));
  async function get(claim,rev=0) {
    const body=JSON.stringify({claim,rev,day});
    return worker.fetch(new Request('https://luna.invalid/v1/hall',{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+'a'.repeat(64)
    }}),{DB});
  }
  assert.equal((await get('win',7)).status,409);
  assert.equal((await get('unknown')).status,409);
  await Promise.all([get('launcher'),get('launcher')]);
  assert.equal((await (await get('launcher')).json()).balance.dianquan,150);
  for(let i=1;i<=6;i++)DB.sqlite.prepare("INSERT INTO luna_hall VALUES(1,'login',?,10)").run(day-i);
  const pay=await (await get('login')).json();
  assert.equal(pay.slot,6);
  assert.equal(pay.credited,75);
  assert.equal((await (await get('login')).json()).balance.dianquan,285);
  for(const id of ['win','quest','patrol','event']) assert.equal((await get(id)).status,200);
  assert.equal((await (await get('event')).json()).balance.dianquan,365);
  const {hall}=await import('./hall.mjs');
  const one=async(sql,...v)=>DB.sqlite.prepare(sql).get(...v);
  const later=(day+1)*86400+1;
  DB.sqlite.prepare('UPDATE profiles SET expires=? WHERE id=1').run(later+30);
  const next=await hall(one,createHash('sha256').update('a'.repeat(64)).digest('hex'),{},later,()=>({}),data=>data);
  assert.equal(next.slot,0);
  assert.equal(next.rows[0].taken,true);
  assert.equal(next.rows[2].count,0);
});
function send(DB, key, values={}) {
  const body=JSON.stringify({...defaults,name:({a:'Lúcia',b:'B',c:'C'})[key]||defaults.name,...values});
  const request = new Request('https://luna.invalid/v1/presence', {
    method:'POST', body, headers:{
      'Authorization':'Bearer ' + key.repeat(64),
      'Content-Type':'application/json', 'Content-Length':String(Buffer.byteLength(body))
    }
  });
  return worker.fetch(request,{DB});
}

test('two players see only same-scene peers and stale presence expires', async t => {
  const DB = database(t);
  assert.deepEqual(await (await send(DB,'a')).json(), {server:1,players:[]});
  const second = await (await send(DB,'b',{name:'B'})).json();
  assert.deepEqual(second.players,[{...defaults,id:2}]);
  assert.deepEqual((await (await send(DB,'a')).json()).players,[{...defaults,id:3,name:'B'}]);
  assert.equal((await (await send(DB,'c',{scene:1003001})).json()).players.length,0);
  assert.equal(DB.sqlite.prepare('SELECT count(*) AS n FROM presence').get().n,3);
  assert.notEqual(DB.sqlite.prepare('SELECT identity FROM presence WHERE id=1').get().identity,'a'.repeat(64));
  DB.sqlite.exec('UPDATE presence SET seen=0');
  assert.deepEqual((await (await send(DB,'b')).json()).players,[]);
  await worker.scheduled({scheduledTime:Date.now()},{DB});
  assert.equal(DB.sqlite.prepare('SELECT count(*) AS n FROM presence').get().n,1);
});

test('invalid inputs do not write to the database', async t => {
  const DB=database(t);
  for (const item of [{level:0},{category:6},{name:'<tag>'},{x:-1},{scene:1.5},{money:900}])
    assert.equal((await send(DB,'a',item)).status,400);
  assert.equal((await send(DB,'!')).status,401);
  assert.equal((await send(DB,'e')).status,401);
  assert.equal((await send(DB,'a',{name:'B'})).status,401);
  assert.equal((await send(DB,'a',{name:'X'.repeat(1100)})).status,413);
  assert.equal(DB.sqlite.prepare('SELECT count(*) AS n FROM presence').get().n,0);
});

test('unavailable database and player limit', async t => {
  const DB=database(t);
  for(let i=0;i<28;i++) {
    DB.sqlite.prepare('INSERT INTO profiles(id,login,nickname,category,salt,verifier,session,expires) VALUES(?,?,?,1,?,?,?,?)')
      .run(100+i,'other'+i,'P'+i,'salt','test','session'+i,Math.floor(Date.now()/1000)+300);
    DB.sqlite.prepare(
    'INSERT INTO presence(identity,name,category,level,scene,x,y,seen) VALUES(?,?,1,1,2015001,500,400,?)'
  ).run('profile:'+(100+i),'P'+i,Math.floor(Date.now()/1000));
  }
  assert.equal((await (await send(DB,'a')).json()).players.length,24);
  assert.equal((await send({},'a')).status,503);
});
test('the daily cap stops writes and resets only after a UTC day change', async t => {
  const DB=database(t);
  await send(DB,'a');
  DB.sqlite.exec("UPDATE daily SET used=8000");
  assert.equal((await send(DB,'b')).status,429);
  assert.equal((await send(DB,'c')).status,429);
  assert.equal(DB.sqlite.prepare('SELECT count(*) AS n FROM presence').get().n,1);
  DB.sqlite.exec("UPDATE daily SET day=day-1");
  assert.equal((await send(DB,'b')).status,200);
  assert.equal(DB.sqlite.prepare('SELECT used FROM daily').get().used,1);
});
test('separate accounts, bad password, session invalidation, save and replay protection',async t=>{
  const DB=database(t);
  const post=async (route,params,token='')=>{
    const body=JSON.stringify(params);
    const req=new Request('https://luna.invalid/v1/'+route,{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+token
    }});
    const r=await worker.fetch(req,{DB});
    return [r.status,await r.json()];
  };
  const player={login:'player_1',secret:'a'.repeat(64),salt:'b'.repeat(32),category:2,name:'Teste A'};
  const [rc,a]=await post('register',player);
  assert.equal(rc,200);
  assert.equal((await post('register',player))[0],409);
  assert.equal((await post('salt',{login:player.login}))[1].salt,player.salt);
  assert.equal((await post('login',{login:player.login,secret:'c'.repeat(64)}))[0],401);
  const snapshot=(nickname,n)=>({rev:0,save:{payload:JSON.stringify({version:1,character:[nickname,2,1],owned:[],
    state:{yuanbao:n,dianquan:n}}),mac:'d'.repeat(64)}});
  const save=snapshot('Teste A',0);
  save.journey=2;
  const early=JSON.parse(save.save.payload);
  early.state.task_history=[10021];
  early.state.journey_awards_v2=[10021];
  const reject=await post('save',{...save,save:{...save.save,payload:JSON.stringify(early)}},a.token);
  assert.equal(reject[0],409);
  assert.equal(reject[1].error,'journey');
  assert.equal((await post('save',snapshot('Teste A',20000),a.token))[0],409);
  assert.equal((await post('save',snapshot('Teste B',0),a.token))[0],409);
  assert.equal((await post('save',save,a.token))[1].rev,1);
  assert.equal((await post('save',save,a.token))[0],409);
  const [,b]=await post('register',{...player,login:'player_2',name:'Teste B'});
  assert.notEqual(a.id,b.id);
  assert.equal(b.save,null);
  DB.sqlite.prepare('INSERT INTO wallets VALUES(?,?,?)').run(b.id,20000,20000);
  assert.equal((await post('save',snapshot('Teste B',20000),b.token))[0],200);
  assert.equal((await post('save',{...snapshot('Teste A',20000),rev:1},a.token))[0],409);
  const [,c]=await post('login',player);
  assert.deepEqual(c.save,save.save);
  const withReceipt=(state,rev)=>({...save,rev,save:{...save.save,payload:JSON.stringify({
    ...JSON.parse(save.save.payload),state:{yuanbao:0,dianquan:0,...state}})}});
  const paid={luna_launcher_gift:true};
  assert.equal((await post('save',withReceipt(paid,1),c.token))[1].rev,2);
  for(const fields of [{},{...paid,luna_welcome_bonus:'upgrade'},{...paid,luna_welcome_bonus:'full'}]){
    const replay=await post('save',{...withReceipt(fields,2),journey:undefined},c.token);
    assert.equal(replay[0],409);
    assert.equal(replay[1].error,'gift');
  }
  assert.equal((await post('save',withReceipt({...paid,auto_battle:false},2),c.token))[1].rev,3);
  assert.equal((await post('save',{...save,rev:1},a.token))[0],409);
  assert.equal((await post('logout',{},c.token))[0],200);
  assert.equal((await post('save',{...save,rev:1},c.token))[0],409);
});
function social(t) {
  const DB=database(t),sockets=[];
  const ctx={getWebSockets:id=>sockets.filter(s=>!s.closed && (!id||s.data.id===Number(id)))};
  const room=new LiveChat(ctx,{DB});
  const env={DB,CHAT:{getByName:()=>room}};
  for(const [i,key] of ['a','b','c'].entries()){
    sockets.push({data:{id:i+1,session:createHash('sha256').update(key.repeat(64)).digest('hex'),scene:i===2?2:1,next:0},
      inbox:[],send(text){this.inbox.push(JSON.parse(text));},close(){this.closed=true;},
      deserializeAttachment(){return this.data;},serializeAttachment(d){this.data=d;}});
  }
  async function send(key,route,fields) {
    const body=JSON.stringify(fields);
    const r=await worker.fetch(new Request('https://luna.invalid/v1/'+route,{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+key.repeat(64)}}),env);
    return {status:r.status,...await r.json()};
  }
  const act=(key,op,fields={})=>send(key,'guild',{op,...fields});
  return {DB,send,sockets,act,room};
}

test('S1 directory uses saved characters across maps, including offline accounts',async t=>{
  const {DB,send:post,sockets,room}=social(t);
  const save=JSON.stringify({mac:'private',power:2431,payload:JSON.stringify({
    character:['B',2,1],state:{level:12,exp:42,secret:'private'},owned:[[1,101,1,1]]
  })});
  DB.sqlite.prepare('UPDATE profiles SET save=? WHERE id<=2').run(save);
  assert.deepEqual(await post('a','players',{}),{status:200,next:0,players:[
    {id:3,name:'B',level:12,category:2,exp:42,ninjas:2,power:2431,scene:null}]});
  assert.equal((await post('a','players',{after:-1})).status,400);
  assert.equal((await post('d','players',{})).status,401);
  await send(DB,'b',{scene:2015001,category:3,level:14});
  const b=(await post('a','players',{})).players[0];
  assert.equal(b.scene,2015001);
  assert.equal(b.level,14);
  assert.equal(b.category,3);
  sockets[1].data.nickname='B';
  room.webSocketMessage(sockets[1],JSON.stringify({scene:2015001,x:14,y:44,category:3,level:14}));
  assert.deepEqual(await post('a','online',{}),{status:200,total:2,players:[
    {name:'B',level:14,scene:2015001},{name:'C',level:null,scene:null}]});
  DB.sqlite.exec('UPDATE profiles SET expires=0 WHERE id=2');
  sockets[2].closed=true;
  assert.equal((await post('a','online',{})).total,0);
  assert.equal((await post('b','online',{})).status,401);
  assert.equal((await post('a','players',{})).players[0].scene,null);
  assert.equal((await post('b','players',{})).status,401);
  const stmt=DB.sqlite.prepare('INSERT INTO profiles(login,nickname,category,salt,verifier,save,expires) VALUES(?,?,1,?,?,?,0)');
  for(let i=0;i<101;i++)stmt.run('login'+i,'P'+i,'salt','v',save);
  const page=await post('a','players',{});
  assert.equal(page.players.length,100);
  const rest=await post('a','players',{after:page.next});
  assert.equal(rest.next,0);
  assert.equal(rest.players.length,2);
  assert.equal(new Set([...page.players,...rest.players].map(p=>p.id)).size,102);
});

test('real players move in one scene, never leak credentials, leave on portal',t=>{
  const {room,sockets:[a,b,c]}=social(t);
  const place=(s,scene,x)=>{
    s.data.nickname='Player '+s.data.id;
    s.data.moved=0;
    s.data.expires=Math.floor(Date.now()/1000)+100;
    room.webSocketMessage(s,JSON.stringify({scene,x,y:20,category:2,level:12,id:99,name:'Fake'}));
  };
  place(c,2,10);place(a,1,5);place(b,1,25);
  assert.equal(a.inbox.length,1);
  assert.deepEqual(b.inbox[0],{actor:{id:2,name:'Player 1',x:5,y:20,category:2,scene:1,level:12}});
  place(a,1,55);
  assert.equal(b.inbox.at(-1).actor.x,55);
  assert.equal(c.inbox.length,0);
  place(a,2,30);
  assert.deepEqual(b.inbox.at(-1),{gone:2});
  assert.equal(c.inbox.at(-1).actor.x,30);
  room.webSocketClose(a);
  assert.deepEqual(c.inbox.at(-1),{gone:2});
});

test('online duo, consent, concurrent actions, posture, disconnect, no spectator leak',async t=>{
  const {send,sockets,room}=social(t);
  const [a,b,c]=sockets;
  const play=async (key,cmd)=>{
    sockets['abc'.indexOf(key)].data.next=0;
    assert.equal((await send(key,'chat',{channel:2,body:'/dupla '+cmd,scene:1})).status,200);
  };
  await play('a','C');
  assert.ok(!a.data.duo);
  await play('a','B');
  await play('a','aceitar');
  assert.equal(a.data.duo.turn,0);
  await play('b','aceitar');
  await play('a','aparar');
  await play('a','tecnica');
  assert.equal(a.data.duo.moves[0],'aparar');
  await play('b','tecnica');
  assert.equal(b.data.duo.hp,324);
  assert.equal(b.data.duo.life[0],100);
  await Promise.all([play('a','atacar'),play('b','atacar')]);
  assert.equal(a.data.duo.poise,0);
  assert.deepEqual(a.data.duo.life,[75,75]);
  await play('a','executar');await play('b','executar');
  assert.equal(b.data.duo.hp,100);
  await play('a','tecnica');await play('b','tecnica');
  assert.match(a.inbox.at(-1).body,/Vitória/);
  assert.equal(b.data.duo,null);
  assert.equal(c.inbox.length,0);
  await play('a','B');await play('b','aceitar');
  room.webSocketMessage(b,'2');
  assert.equal(a.data.duo,null);
  assert.equal(b.data.duo,null);
});

test('ephemeral fanout, whisper, scene, guild isolation and session revocation',async t=>{
  const {DB,sockets,send,act}=social(t);
  const chat=(channel,to,body='Olá')=>send('a','chat',{channel,scene:1,body,to});
  const counts=()=>sockets.map(s=>s.inbox.length);
  assert.equal((await chat(6)).status,400);
  assert.equal((await chat(2,null,'<html>')).status,400);
  assert.equal((await chat(2)).status,200);
  assert.deepEqual(counts(),[1,1,1]);
  assert.equal((await chat(2)).status,429);
  sockets[0].data.next=0;
  assert.equal((await chat(6,'C')).status,200);
  assert.deepEqual(counts(),[2,1,2]);
  sockets[0].data.next=0;
  assert.equal((await chat(9)).status,200);
  assert.deepEqual(counts(),[3,2,2]);
  const g=await act('a','create',{name:'Aurora'});
  assert.equal(g.me.rank,4);
  assert.equal((await act('b','join',{target:g.me.guild})).status,200);
  sockets[0].data.next=0;
  assert.equal((await chat(4)).status,200);
  assert.deepEqual(counts(),[4,3,2]);
  await act('b','leave');
  sockets[0].data.next=0;
  await chat(4);
  assert.deepEqual(counts(),[5,3,2]);
  DB.sqlite.exec('UPDATE profiles SET session=NULL WHERE id=3');
  sockets[0].data.next=0;
  assert.equal((await chat(6,4)).status,404);
  assert.deepEqual((await send('a','inbox',{})).messages,[]);
  assert.equal(DB.sqlite.prepare("SELECT count(*) AS n FROM sqlite_master WHERE name='messages'").get().n,0);
});

test('executive permissions, progress, trips, single claim and single robbery',async t=>{
  const {DB,act}=social(t);
  const a=await act('a','create',{name:'Orvalho'});
  const b=await act('b','create',{name:'Nuvens'});
  assert.equal((await act('c','join',{target:a.group.id})).me.rank,0);
  assert.equal((await act('c','upgrade',{kind:0})).status,403);
  assert.equal((await act('a','upgrade',{kind:0})).group.level,2);
  assert.equal((await act('a','upgrade',{kind:0})).status,409);
  assert.equal((await act('a','donate',{amount:250})).group.funds,250);
  assert.equal((await act('a','upgrade',{kind:1})).group.wheel,2);
  assert.equal((await act('a','learn',{kind:1})).me.points,240);
  assert.ok((await act('c','spin')).prize>0);
  const trip=(await act('a','escort')).trip;
  assert.ok(trip.id);
  assert.equal((await act('a','escort')).trip.id,trip.id);
  assert.equal((await act('c','raid',{target:trip.id})).status,409);
  assert.equal((await act('b','routes')).routes[0].id,trip.id);
  assert.equal((await act('b','raid',{target:trip.id})).me.points,30);
  assert.equal((await act('b','raid',{target:trip.id})).status,409);
  DB.sqlite.exec('UPDATE luna_routes SET due=0');
  assert.equal((await act('a','escort')).trip,null);
  assert.equal((await act('a','view')).me.points,290);
  assert.equal((await act('a','transfer',{target:3})).me.rank,0);
  assert.equal((await act('a','leave')).me,null);
  assert.equal((await act('c','view')).me.rank,4);
  assert.equal(b.me.guild!==a.me.guild,true);
});

test('one free Genin and Chunin, priced renewals, and atomic Jounin purchase',async t=>{
  const DB=database(t);
  const buy=async(tier,previous,key='a')=>{
    const body=JSON.stringify({tier,previous});
    const reply=await worker.fetch(new Request('https://luna.invalid/v1/medal',{method:'POST',body,headers:{
      Authorization:'Bearer '+key.repeat(64),'Content-Type':'application/json','Content-Length':String(body.length)
    }}),{DB});
    return {status:reply.status,...await reply.json()};
  };
  DB.sqlite.prepare('INSERT INTO wallets VALUES(1,20000,20000)').run();
  DB.sqlite.prepare('INSERT INTO wardrobe VALUES(1)').run();
  assert.equal((await buy(1,0)).balance.dianquan,20000);
  assert.equal((await buy(1,0)).status,409);
  assert.equal((await buy(1,1)).status,409);
  DB.sqlite.prepare('UPDATE medals SET expires=0 WHERE profile_id=1 AND tier=1').run();
  assert.equal((await buy(1,1)).balance.dianquan,19500);
  assert.equal((await buy(2,0)).balance.dianquan,19500);
  DB.sqlite.prepare('UPDATE medals SET expires=0 WHERE profile_id=1 AND tier=2').run();
  assert.equal((await buy(2,1)).balance.dianquan,18000);
  const first=await buy(3,0);
  assert.equal(first.balance.yuanbao,18500);
  assert.equal(first.balance.wardrobe,1);
  assert.equal(first.balance.dianquan,21600);
  assert.equal((await buy(3,1)).status,409);
  DB.sqlite.prepare('UPDATE medals SET expires=0 WHERE profile_id=1 AND tier=3').run();
  assert.equal((await buy(3,1)).balance.dianquan,21600);
  assert.equal((await buy(3,0)).status,409);
  assert.equal((await buy(3,0,'b')).status,409);
  const other=await buy(2,0,'b');
  assert.equal(other.balance.wardrobe,0);
  assert.equal(other.balance.dianquan,0);
  assert.equal((await buy(2,1,'b')).status,409);
});

test('shop receipts, independent currencies and daily encounter limits',async t=>{
  const DB=database(t);
  const s=DB.sqlite;
  s.prepare('INSERT INTO wallets VALUES (1,50,100)').run();
  const store=(seq=0,family=0)=>s.prepare('UPDATE profiles SET save=? WHERE id=1').run(
      JSON.stringify({payload:JSON.stringify({state:{market_seq:seq,last_drop:{family,day:Math.floor(Date.now()/86400000)}}})}));
  const post=async(seq,currency,item,qty,reward=0)=>{
    const body=JSON.stringify({seq,rev:0,item,qty,currency,reward});
    const res=await worker.fetch(new Request('https://luna.invalid/v1/market',{method:'POST',body,headers:{
      Authorization:'Bearer '+'a'.repeat(64),'Content-Type':'application/json','Content-Length':String(body.length)}}),{DB});
    return res.ok?(await res.json()).balance:res.status;
  };
  store();
  let r=await post(0,'dianquan',40701101,2);
  assert.equal(r.dianquan,90);assert.equal(r.yuanbao,50);assert.equal(r.qty,2);
  assert.equal(await post(0,'dianquan',40701101,2),409);
  assert.equal(await post(1,'yuanbao',40701101,2),409);
  store(1);
  assert.equal(await post(1,'yuanbao',40701101,20),409);
  r=await post(1,'yuanbao',40701101,2);
  assert.equal(r.yuanbao,40);assert.equal(r.dianquan,90);
  store(2);
  assert.equal(await post(2,'drop',0,0,2),409);
  store(2,2);
  r=await post(2,'drop',0,0,2);
  assert.equal(r.yuanbao,45);assert.equal(r.dianquan,115);
  store(3,2);
  assert.equal(await post(3,'drop',0,0,2),409);
  assert.equal(await post(3,'drop',0,0,9),400);
});

test('guild shop: verified member, batch price, stale quote and replay', async t=>{
  const DB=database(t), s=DB.sqlite;
  s.prepare('INSERT INTO wallets VALUES (1,20,100)').run();
  s.prepare('UPDATE profiles SET save=? WHERE id=1').run(JSON.stringify({payload:JSON.stringify({state:{market_seq:0}})}));
  const buy=async(qty,price=3)=>{
    const body=JSON.stringify({seq:0,rev:0,item:40701101,currency:'guild',price,qty,reward:0});
    return worker.fetch(new Request('https://s1.test/v1/market',{method:'POST',body,headers:{
      Authorization:'Bearer '+'a'.repeat(64),'Content-Type':'application/json','Content-Length':String(body.length)}}),{DB});
  };
  assert.equal((await buy(4)).status,409);
  s.prepare("INSERT INTO luna_guilds(name,chief) VALUES ('Luna',1)").run();
  assert.equal((await buy(4,1)).status,400);
  assert.equal((await buy(100)).status,400);
  assert.equal((await buy(40)).status,409);
  const {balance}=await (await buy(4)).json();
  assert.deepEqual([balance.dianquan,balance.yuanbao,balance.qty],[88,20,4]);
  assert.equal((await buy(4)).status,409);
});

import {validJourney} from './accounts.mjs';
test('não desfaz vitória, não duplica recibos e preserva migrações',()=>{
  const old={task_history:[10021]}, paid={...old,journey_awards_v2:[10021]};
  assert.ok(validJourney(old,paid));
  assert.ok(!validJourney(paid,old));
  assert.ok(!validJourney({},paid));
  const won={...paid,cleared:{2031:1}};
  assert.ok(validJourney({},won));
  assert.ok(!validJourney(won,paid));
  assert.ok(!validJourney(won,{...won,journey_awards_v2:[10021,10021]}));
});
test('publicação confirmada sem a cota da API do GitHub',async t=>{
  const assets=['Luna-S1.zip','Instalar-Luna-S1-BNO.exe'].map(name=>({name,size:12,digest:'sha256:'+'a'.repeat(64)}));
  t.mock.method(globalThis,'fetch',async url=>{
    if(url.includes('api.github.com')) return new Response(null,{status:403});
    if(url.endsWith('/VERSION')) return new Response('1.4.3');
    assert.ok(url.endsWith('/luna-s1-v1.4.3/luna-release.json'));
    return Response.json({version:'1.4.3',assets});
  });
  const request=new Request('https://s1.test/v1/updates');
  const data=await (await worker.fetch(request,{})).json();
  assert.equal(data.latest.version,'1.4.3');
  assets.pop();
  assert.equal((await worker.fetch(request,{})).status,503);
});

test('mantém a publicação anterior enquanto a próxima compila',async t=>{
  t.mock.method(globalThis,'fetch',async url=>{
    if(url.includes('api.github.com')) return new Response(null,{status:403});
    if(url.endsWith('/VERSION')) return new Response('1.4.5');
    if(url.endsWith('/luna-s1-v1.4.5/luna-release.json')) return new Response(null,{status:404});
    assert.ok(url.endsWith('/luna-s1-v1.4.4/luna-release.json'));
    return Response.json({version:'1.4.4',assets:['Luna-S1.zip','Instalar-Luna-S1-BNO.exe']
      .map(name=>({name,size:99,digest:'sha256:'+'d'.repeat(64)}))});
  });
  const res=await worker.fetch(new Request('https://s1.test/v1/updates'),{});
  assert.equal((await res.json()).latest.version,'1.4.4');
});
test('Duelo na aldeia sinaliza o cone fixo e respeita flanco, esquiva, aparo e interrupção',()=>{
  for(const action of ['hit','side','dodge','parry','art']){
    const room=new EcosSimulation({raiders:[],intro:'prova'});
    const p=room.join(42,'Sol',{path:'storm',quest:0,marks:0});
    Object.assign(p,{x:6,z:32});
    const input={move:'use',x:0,z:0};
    room.act(42,input,1000);
    const foe=room.training(42);
    Object.assign(p,{x:foe.x,z:foe.z+4,angle:Math.PI});
    room.step(1050);
    assert.equal(room.snapshot(1050).enemies[0][9],true);
    assert.equal(p.hp,p.max);
    if(action==='side')p.x+=4;
    if(action==='art'){
      room.act(42,{...input,move:'art',target:foe.id},1150);
      room.step(1450);
      assert.ok(foe.hp<foe.max);
      assert.ok(room.effects.some(e=>e.kind==='hit'&&e.technique&&e.actor===foe.id));
      assert.equal(room.snapshot(1450).enemies[0][9],false);
    }
    room.act(42,{...input,move:['parry','dodge'].includes(action)?action:''},2320);
    room.step(2410);
    assert.equal(p.hp,action==='hit'?p.max-23:p.max,action);
    assert.equal(room.effects.some(e=>e.kind==='fire'),action!=='art');
    if(action==='parry')assert.ok(foe.stunned>2410);
  }
});
