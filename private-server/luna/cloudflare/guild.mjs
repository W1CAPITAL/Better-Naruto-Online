// The social state belongs to the S1, not to the exported character save.
const answer=(body,status=200)=>Response.json(body,{status,headers:{'Cache-Control':'no-store'}});
const fail=(error,status=409)=>answer({error},status);
export async function guild(db,id,data,now) {
  const rows=async(sql,...args)=>(await db.prepare(sql).bind(...args).all()).results;
  const one=async(...args)=>(await rows(...args))[0];
  const {op,name,target,kind,amount}=data,day=Math.floor(now/86400);
  const membership=()=>one('SELECT * FROM luna_members WHERE player=?',id);
  let me=await membership(),prize=0;
  const norms=['level','wheel','school','technology','tasks'];
  const safeName=typeof name==='string' && /^[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{2,20}$/u.test(name) && name.trim()===name;
  if(me && me.day!==day) {
    await one('UPDATE luna_members SET day=?,donated=0,spins=0,guards=0,raids=0 WHERE player=? AND day<>? RETURNING player',day,id,day);
    me=await membership();
  }
  if(op==='create'){
    if(me || !safeName)return fail('guild_name');
    if(!await one('INSERT INTO luna_guilds(name,chief) VALUES(?,?) ON CONFLICT DO NOTHING RETURNING id',name,id))
      return fail('guild_name');
  }else if(op==='join'){
    if(me||!Number.isSafeInteger(target))return fail('member');
    if(!await one('INSERT INTO luna_members(player,guild,day) SELECT ?,id,? FROM luna_guilds WHERE id=? AND (SELECT count(*) FROM luna_members WHERE guild=?)<20+level*2 ON CONFLICT DO NOTHING RETURNING guild',id,day,target,target))
      return fail('full');
  }else if(!['view','list','routes'].includes(op)){
    if(!me)return fail('membership',403);
    const gid=me.guild;
    const leader=me.rank===4;
    if(['notice','rename','rank','remove','transfer','upgrade'].includes(op) && !leader)return fail('role',403);
    if(op==='leave'||op==='remove'){
      const who=op==='leave'?id:target;
      if(!Number.isSafeInteger(who)||!await one('DELETE FROM luna_members WHERE player=? AND guild=? AND rank<>4 AND NOT EXISTS(SELECT 1 FROM luna_routes WHERE player=? AND claimed=0) RETURNING player',who,gid,who))
        return fail('lead_or_travel');
    }else if(op==='transfer'||op==='rank'){
      if(!Number.isSafeInteger(target)||id===target)return fail('target');
      if(op==='rank'){
        if(![0,1,2,3].includes(kind)||!await one('UPDATE luna_members SET rank=? WHERE player=? AND guild=? AND rank<4 RETURNING player',kind,target,gid))
          return fail('rank');
      }else if(!await one('UPDATE luna_guilds SET chief=? WHERE id=? AND chief=? AND EXISTS(SELECT 1 FROM luna_members WHERE player=? AND guild=?) RETURNING id',target,gid,id,target,gid))
        return fail('target');
    }else if(op==='notice'||op==='rename'){
      if(op==='notice'){
        if(typeof name!=='string'||name.length>140||/[<>\x00-\x1f]/.test(name))return fail('notice',400);
        await one('UPDATE luna_guilds SET notice=? WHERE id=? AND chief=? RETURNING id',name,gid,id);
      }else if(!safeName||!await one('UPDATE OR IGNORE luna_guilds SET name=? WHERE id=? AND chief=? RETURNING id',name,gid,id))
        return fail('guild_name');
    }else if(op==='upgrade'){
      if(!Number.isInteger(kind)||!norms[kind])return fail('upgrade',400);
      const col=norms[kind];
      const cap=col==='level'?'20':'level';
      if(!await one('UPDATE luna_guilds SET funds=funds-100*'+col+','+col+'='+col+'+1 WHERE id=? AND chief=? AND '+col+'<? AND '+col+'<'+cap+' AND funds>=100*'+col+' RETURNING id',gid,id,21))
        return fail('funds');
    }else if(op==='donate'){
      if(!Number.isSafeInteger(amount)||amount<1||amount>1000)return fail('donation',400);
      if(!await one('UPDATE luna_members SET earned=earned+?,points=points+?,donated=donated+? WHERE player=? AND guild=? AND donated+?<=1000 RETURNING points',amount,amount,amount,id,gid,amount))
        return fail('daily');
    }else if(op==='spin'){
      if(!await one('UPDATE luna_members SET points=points-(CASE WHEN spins=0 THEN 0 ELSE 10 END),spins=spins+1 WHERE player=? AND guild=? AND (spins=0 OR points>=10) AND spins<(SELECT wheel+1 FROM luna_guilds WHERE id=?) RETURNING spins',id,gid,gid))
        return fail('wheel');
      prize=crypto.getRandomValues(new Uint32Array(1))[0]%6+1;
    }else if(op==='learn'){
      if(!Number.isInteger(kind)||kind<0||kind>=12)return fail('skill',400);
      const key='$."'+kind+'"';
      if(!await one("UPDATE luna_members SET points=points-10,skills=json_set(skills,?,coalesce(json_extract(skills,?),0)+1) WHERE player=? AND guild=? AND points>=10 AND coalesce(json_extract(skills,?),0)<(SELECT school*5 FROM luna_guilds WHERE id=?) RETURNING points",key,key,id,gid,key,gid))
        return fail('skill');
    }else if(op==='escort'){
      const trip=await one('SELECT id,due FROM luna_routes WHERE player=? AND claimed=0',id);
      if(trip && trip.due<=now){
        if(!await one('UPDATE luna_routes SET claimed=1 WHERE id=? AND claimed=0 AND player=? RETURNING id',trip.id,id))
          return fail('trip');
      }else if(!trip && !await one('INSERT INTO luna_routes(player,guild,due) SELECT player,guild,? FROM luna_members WHERE player=? AND guards<3 ON CONFLICT DO NOTHING RETURNING id',now+120,id))
        return fail('daily');
    }else if(op==='raid'){
      if(!Number.isSafeInteger(target)||!await one('UPDATE luna_routes SET raider=? WHERE id=? AND guild<>? AND player<>? AND due>? AND claimed=0 AND raider IS NULL AND EXISTS(SELECT 1 FROM luna_members WHERE player=? AND guild=? AND raids<3) RETURNING id',id,target,gid,id,now,id,gid))
        return fail('raid');
    }else return fail('action',400);
  }
  me=await membership();
  const list=['list','join','create'].includes(op)?await rows('SELECT g.id,g.name,g.chief,g.level,g.funds,p.nickname,(SELECT count(*) FROM luna_members WHERE guild=g.id) AS count FROM luna_guilds g JOIN profiles p ON p.id=g.chief WHERE g.id>? ORDER BY g.level DESC,g.id LIMIT 100',0):[];
  if(!me)return answer({list,me:null});
  const group=await one('SELECT g.*,p.nickname FROM luna_guilds g JOIN profiles p ON p.id=g.chief WHERE g.id=?',me.guild);
  const members=await rows("SELECT m.player,m.rank,m.points,m.earned,p.nickname,p.category,coalesce(v.level,1) level,coalesce(v.seen,0) seen FROM luna_members m JOIN profiles p ON p.id=m.player LEFT JOIN presence v ON v.identity='profile:'||p.id WHERE m.guild=? ORDER BY rank DESC,earned DESC",me.guild);
  const trip=await one('SELECT id,due,raider FROM luna_routes WHERE player=? AND claimed=0',id);
  const routes=op==='routes'?await rows('SELECT r.id,r.guild,r.player,r.due,g.name,p.nickname,p.category FROM luna_routes r JOIN luna_guilds g ON g.id=r.guild JOIN profiles p ON p.id=r.player WHERE r.guild<>? AND r.due>? AND r.claimed=0 AND r.raider IS NULL ORDER BY r.due LIMIT 30',me.guild,now):[];
  return answer({list,me,group,members,trip:trip||null,routes,now,prize});
}
