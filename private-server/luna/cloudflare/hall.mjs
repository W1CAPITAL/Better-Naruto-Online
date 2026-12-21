// Every claim is tied to a saved revision. The wallet trigger and receipt
// commit together; a repeated request can only return the current balance.
const weekly = [10,15,20,25,30,40,75];

export async function hall(one,session,data,now,balance,reply) {
  const day=Math.floor(now/86400);
  const user=await one(`SELECT id,rev,json_extract(json_extract(save,'$.payload'),'$.state.hall_today') progress
    FROM profiles WHERE session=? AND expires>?`, session,now);
  if(!user) return reply({error:'session'},401);
  const p=JSON.parse(user.progress || '{}') || {};
  const count=k=>p.day===day && Number.isSafeInteger(p[k]) ? Math.min(99,Math.max(0,p[k])) : 0;
  const state=async()=> {
    const row=await one(`SELECT
      count(*) FILTER(WHERE prize='login') visits,
      count(*) FILTER(WHERE prize='launcher') launcher,
      group_concat(CASE WHEN day=? THEN prize END) today
      FROM luna_hall WHERE profile_id=?`,day,user.id);
    const taken=new Set((row.today||'').split(','));
    const slot=(row.visits+6*Number(taken.has('login')))%7;
    const entry=(id,title,coupons,n=1,total=1)=>({
      id,title,coupons,count:Math.min(n,total),total,taken:id==='launcher'?!!row.launcher:taken.has(id)
    });
    const wins=count('wins');
    return {day,slot,weekly,rows:[
      entry('launcher','Boas-vindas do launcher',150),
      entry('login','Login do dia '+(slot+1),weekly[slot]),
      entry('win','Vença uma luta PvE',10,wins),
      entry('quest','Conclua uma fase ou missão',20,count('quests')),
      entry('patrol','Vença dois inimigos no mapa',20,count('field'),2),
      entry('event','Desafio da Folha: três vitórias PvE',30,wins,3)
    ]};
  };
  let view=await state();
  const action=data.claim || '';
  if(action) {
    const prize=view.rows.find(r=>r.id===action);
    if(!prize || prize.count<prize.total || data.day!==day || data.rev!==user.rev)
      return reply({error:'unavailable'},409);
    if(!prize.taken) {
      const inserted=await one(`INSERT OR IGNORE INTO luna_hall(profile_id,prize,day,coupons)
        SELECT id,?,?,? FROM profiles WHERE id=? AND rev=? AND session=? AND expires>? AND save IS NOT NULL
        RETURNING coupons`,prize.id,day,prize.coupons,user.id,user.rev,session,now);
      view=await state();
      if(!inserted && !view.rows.find(r=>r.id===action).taken) return reply({error:'conflict'},409);
      view.credited=inserted?.coupons || 0;
    }
  }
  return reply({...view,balance:await balance(user.id)});
}
