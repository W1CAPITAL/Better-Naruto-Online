// The S1 computes enemy attributes once. The client animates the actions.
const floor=Math.floor;
const int=(n,lo,hi)=>Number.isSafeInteger(n)&&n>=lo&&n<=hi;
const row=(a,n,lo,hi)=>Array.isArray(a)&&a.length===n&&a.every(v=>int(v,lo,hi));
const modes=[1,2,3,4,5,6,13,17,18,22,25,47,65,66,71,72,73];

export function prepare(input,tier) {
  const {party,rivals,kind,step,elite,boss,stage,level,field}=input;
  if(!modes.includes(kind)||!int(step,0,10000)||!int(level,1,200)||
     !int(stage,0,200)||![boss,elite,field].every(v=>typeof v==='boolean')||
     !Array.isArray(party)||!int(party.length,1,12)||
     !party.every(p=>row(p,4,0,100000000)&&p[0]>0)||
     !Array.isArray(rivals)||!int(rivals.length,1,4)||
     !rivals.every(r=>row(r,2,1,2147483647)&&r[1]<=200)) return null;
  const sum=i=>party.reduce((n,p)=>n+p[i],0);
  const avg=i=>floor(sum(i)/party.length);
  const guard=floor(avg(1)*3/4);
  const dpr=party.reduce((n,p)=>n+Math.max(1,p[1]-floor(guard/2)),0);
  let rounds=4;
  if(boss) rounds=10;
  else if(kind===3) rounds=7;
  else if(kind===47) rounds=5+floor(step/2)+Number(elite);
  else if([5,65,66].includes(kind)) rounds=5+Math.min(5,floor(step/30));
  else if(stage && elite) rounds=5;
  const attack=floor(avg(2)/2)+Math.max(1,floor(sum(0)/(rivals.length*(rounds<6?12:9))));
  const stats=rivals.map(([,lv],i)=>{
    const health=Math.max(1,floor(dpr*rounds*(100+(i%3)*8)/(rivals.length*100)));
    const rank=boss&&i===0?Math.min(20,floor(lv/3)):0;
    return [health,attack,guard,avg(3),floor(avg(3)*3/4)]
      .map(v=>Math.min(2147483647,floor(v*(100+2*rank)/100)));
  });
  let xp=10*rivals.reduce((n,r)=>n+r[1],0);
  if(stage) xp+=floor(xp*tier*5/100);
  let money=xp*2+(stage?50*stage:field||kind===47?20*level:0);
  let runes=kind===22?5:2;
  if(kind===71){xp=30000+900*level;money=8000+100*level;runes=8;}
  if(kind===72){xp=5000+100*level;money=60000+2000*level;runes=20+floor(level/5);}
  if(kind===73){xp=500+30*level;money=1200+75*level;runes=3;}
  return {stats,party:party.map(p=>p[0]),xp,money,runes,kind};
}

export async function battle(one,session,data,now,newTicket,reply) {
  const fail=(error,status)=>reply({error},status);
  const user=await one('SELECT p.id,b.genin,b.chunin,b.jonin FROM profiles p JOIN luna_wallet b ON b.id=p.id WHERE p.session=? AND p.expires>?',session,now);
  if(!user) return fail('session',401);
  if(data.op==='open') {
    const tier=user.jonin>now?3:user.chunin>now?2:user.genin>now?1:0;
    const encounter=prepare(data,tier);
    if(!encounter) return fail('formation',400);
    const day=floor(now/86400);
    encounter.daily={day,xp:0,rich:0};
    const mode=data.kind===71?'xp':data.kind===72?'rich':null;
    if(mode){
      const prior=await one("SELECT json_extract(encounter,'$.daily') daily FROM luna_battles WHERE profile_id=?",user.id);
      const counters=JSON.parse(prior?.daily||'null');
      if(counters?.day===day && counters[mode]>=3)return fail('daily_limit',409);
    }
    const ticket=newTicket();
    const created=await one(`INSERT INTO luna_battles(profile_id,ticket,expires,encounter,won)
      SELECT id,?,?,?,0 FROM profiles WHERE id=? AND session=? AND expires>?
      ON CONFLICT(profile_id) DO UPDATE SET ticket=excluded.ticket,expires=excluded.expires,
        encounter=CASE WHEN json_extract(encounter,'$.daily.day')=json_extract(excluded.encounter,'$.daily.day')
          THEN json_set(excluded.encounter,'$.daily',json_extract(encounter,'$.daily'))
          ELSE excluded.encounter END,won=0 RETURNING ticket`,
      ticket,now+3600,JSON.stringify(encounter),user.id,session,now);
    return created?reply({ticket,stats:encounter.stats}):fail('session',401);
  }
  if(data.op!=='finish'||typeof data.ticket!=='string'||!int(data.turn,1,10)) return fail('round',400);
  const match=await one('SELECT encounter FROM luna_battles WHERE profile_id=? AND ticket=? AND expires>?',user.id,data.ticket,now);
  if(!match) return fail('expired',409);
  const {stats,party,xp,money,runes,kind}=JSON.parse(match.encounter);
  if(!row(data.enemies,stats.length,0,0)||!row(data.allies,party.length,0,2147483647)||
     !data.allies.some(hp=>hp>0)) return fail('unfinished',409);
  const path=kind===71?'$.daily.xp':kind===72?'$.daily.rich':null;
  const settled=await one(`UPDATE luna_battles SET won=1,encounter=CASE WHEN ? IS NULL THEN encounter
        ELSE json_set(encounter,?,json_extract(encounter,?)+1) END
    WHERE profile_id=? AND ticket=? AND expires>? AND won=0
    AND (? IS NULL OR (json_extract(encounter,?)<3 AND json_extract(encounter,'$.daily.day')=?))
    AND EXISTS (SELECT 1 FROM profiles WHERE id=? AND session=? AND expires>?) RETURNING ticket`,
    path,path,path,user.id,data.ticket,now,path,path,floor(now/86400),user.id,session,now);
  return settled?reply({xp,money,runes}):fail('settled',409);
}
