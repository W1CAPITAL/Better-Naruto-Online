import test from 'node:test';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import worker from './worker.mjs';

function database(t) {
  const sqlite = new DatabaseSync(':memory:');
  t.after(() => sqlite.close());
  sqlite.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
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

const defaults = {category:2,level:60,x:500,y:400,name:'Lúcia',scene:2015001};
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
  assert.equal((await post('save',{...save,rev:1},a.token))[0],409);
  assert.equal((await post('logout',{},c.token))[0],200);
  assert.equal((await post('save',{...save,rev:1},c.token))[0],409);
});
test('world chat, local chat, throttling and private channel rejection',async t=>{
  const DB=database(t);
  async function post(route,args,token=''){
    const body=JSON.stringify(args);
    const req=new Request('https://luna.invalid/v1/'+route,{method:'POST',body,headers:{
      'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),
      'Authorization':'Bearer '+token
    }});
    const r=await worker.fetch(req,{DB});
    return {status:r.status,...await r.json()};
  }
  const a=await post('register',{login:'alice',secret:'1'.repeat(64),salt:'a'.repeat(32),name:'Alice',category:1});
  const b=await post('register',{login:'bento',secret:'2'.repeat(64),salt:'b'.repeat(32),name:'Bento',category:2});
  assert.equal((await post('chat',{scene:1,body:'privado',channel:6},a.token)).status,400);
  assert.equal((await post('chat',{scene:1,body:'<tag>',channel:2},a.token)).status,400);
  assert.equal((await post('chat',{scene:1,body:'Olá',channel:2},a.token)).status,200);
  assert.equal((await post('chat',{scene:1,body:'Olá',channel:2},a.token)).status,429);
  assert.equal((await post('chat',{scene:2,body:'Aqui',channel:9},b.token)).status,200);
  const view=await post('inbox',{scene:1,cursor:0},a.token);
  assert.equal(view.messages.length,1);
  const all=await post('inbox',{scene:2,cursor:0},b.token);
  assert.equal(all.messages[0].nickname,'Alice');
  assert.equal(all.messages[1].body,'Aqui');
  assert.equal((await post('inbox',{scene:2,cursor:2},b.token)).messages.length,0);
  assert.equal((await post('inbox',{scene:2,cursor:0})).status,401);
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
