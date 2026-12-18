import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import worker from './worker.mjs';

function database(t) {
  const sqlite = new DatabaseSync(':memory:');
  t.after(() => sqlite.close());
  sqlite.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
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
  const body=JSON.stringify({...defaults,...values});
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
  assert.equal((await send(DB,'a',{name:'X'.repeat(1100)})).status,413);
  assert.equal(DB.sqlite.prepare('SELECT count(*) AS n FROM presence').get().n,0);
});

test('unavailable database and player limit', async t => {
  const DB=database(t);
  for(let i=0;i<28;i++) DB.sqlite.prepare(
    'INSERT INTO presence(identity,name,category,level,scene,x,y,seen) VALUES(?,?,1,1,2015001,500,400,?)'
  ).run('id'+i,'P'+i,Math.floor(Date.now()/1000));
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
