import {guild} from "./guild.mjs";
import {battle} from "./battles.mjs";
import {hall} from "./hall.mjs";
import {vigilia} from "./vigilia.mjs";
import {guildShop} from "./content.mjs";
const response = (body,status=200) => Response.json(body,{status, headers:{"Cache-Control":"no-store"}});
const hex = bytes => Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,"0")).join("");
const digest = async value => hex(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(value)));
const random = n => hex(crypto.getRandomValues(new Uint8Array(n)));
const validName = name => typeof name === 'string' && /^[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{1,24}$/u.test(name) && !!name.trim();
const keyPattern = /^[0-9a-f]{64}$/;

export async function accounts(request, env, path) {
  const fail = (code,status) => response({error:code},status);
  if (request.method !== "POST") return fail("method",405);
  const len = Number(request.headers.get('Content-Length'));
  const max = path === '/v1/save' ? 131072 : path==='/v1/battle' ? 4096 : 1024;
  if (!(len>0 && len<=max)) return fail('size',413);
  if (request.headers.get("Content-Type")?.split(';')[0]!=="application/json") return fail('media',415);
  const ip = request.headers.get('CF-Connecting-IP') || 'local';
  if (env.AUTH_LIMIT && !(await env.AUTH_LIMIT.limit({key:ip})).success) return fail("wait",429);
  let data;
  try {
    const bytes=await request.arrayBuffer();
    if (bytes.byteLength>max) return fail("size",413);
    data=JSON.parse(new TextDecoder().decode(bytes));
  } catch { return fail("json",400); }
  if (!data || typeof data!=="object" || Array.isArray(data)) return fail('fields',400);
  const now=Math.floor(Date.now()/1000);
  const one = async (sql,...params) => (await env.DB.prepare(sql).bind(...params).all()).results[0];
  async function balance(id) {
    await one(`INSERT OR IGNORE INTO jonin_credit(profile_id)
      SELECT profile_id FROM medals WHERE tier=3 AND profile_id=? RETURNING profile_id`,id);
    return one("SELECT * FROM luna_wallet WHERE id=?",id);
  }
  try {
    if(path==='/v1/vigilia') {
      const auth=request.headers.get('Authorization')||'';
      if(!/^Bearer [a-f0-9]{64}$/.test(auth))return fail('session',401);
      return await vigilia(one,await digest(auth.slice(7)),data,now,balance,response);
    }
    if (path==='/v1/players') {
      const auth=request.headers.get('Authorization')||'';
      if(!/^Bearer [a-f0-9]{64}$/.test(auth))return fail('session',401);
      const me=await one('SELECT id FROM profiles WHERE session=? AND expires>?',await digest(auth.slice(7)),now);
      if(!me)return fail('session',401);
      const after=data.after??0;
      if(!Number.isSafeInteger(after)||after<0)return fail('cursor',400);
      // Project public fields inside SQLite. Never send the save, account
      // login, session, positions or a stale scene to another player.
      const rows=(await env.DB.prepare(`WITH page AS MATERIALIZED (
        SELECT p.id+1 id,p.nickname name,p.category base,
          json_extract(p.save,'$.payload') snapshot,json_extract(p.save,'$.power') power,
          CASE WHEN p.expires>? AND p.session IS NOT NULL AND v.seen>=? THEN v.scene END scene,
          v.level liveLevel,v.category liveClass
        FROM profiles p LEFT JOIN presence v ON v.identity='profile:'||p.id
        WHERE p.id>? AND p.id<>? AND p.save IS NOT NULL ORDER BY p.id LIMIT 101
      )
      SELECT id,name,
        coalesce(CASE WHEN scene IS NOT NULL THEN liveClass END,json_extract(snapshot,'$.character[1]'),base) category,
        coalesce(CASE WHEN scene IS NOT NULL THEN liveLevel END,json_extract(snapshot,'$.state.level'),1) level,
        coalesce(json_extract(snapshot,'$.state.exp'),0) exp,
        coalesce(json_array_length(snapshot,'$.owned'),0)+1 ninjas,
        CASE WHEN power BETWEEN 1 AND 2147483647 THEN power END power,
        CASE WHEN coalesce(json_extract(snapshot,'$.state.dungeon'),0)=0 THEN scene END scene
      FROM page ORDER BY id`).bind(now,now-40,after,me.id).all()).results;
      return response({players:rows.slice(0,100),next:rows.length>100?rows[99].id-1:0});
    }
    if(path==="/v1/battle") {
      const auth=request.headers.get('Authorization')||'';
      if(!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail('session',401);
      return await battle(one,await digest(auth.slice(7)),data,now,()=>random(16),response);
    }
    if(path==="/v1/hall") {
      const auth=request.headers.get("Authorization")||"";
      if(!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      return await hall(one,await digest(auth.slice(7)),data,now,balance,response);
    }
    if (path==="/v1/market") {
      const auth=request.headers.get("Authorization") || "";
      if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      const {seq,rev,item,qty,currency,reward}=data;
      const member=currency==="guild";
      if (![seq,rev,item,qty,reward].every(x=>Number.isSafeInteger(x)&&x>=0)) return fail('order',400);
      const prices={"10600009":2,"10800001":2,"10800003":8,"10800005":12,"10800036":1,"10800037":2,"10800038":5,"10830001":10,"10840001":5,"12300006":6,"12300007":4,"12300008":3,"12300009":6,"12300010":12,"40701101":5,"40702101":5,"40703101":5,"40704101":5,"40705101":5};
      const day=Math.floor(now/86400);
      let gold=0,coupons=0,bit=0;
      if (reward) {
        if (reward>8 || item || qty || currency!=="drop") return fail('order',400);
        // One grant per encounter family per UTC day. PvE runs locally.
        bit=1<<(reward-1);
        gold=reward===1?0:5;
        coupons=reward===1?5:25;
      } else {
        if (!prices[item] || !qty || qty>999 || !["yuanbao","dianquan","guild"].includes(currency)) return fail('order',400);
        if (member && (!guildShop[item] || qty>99 || data.price!==guildShop[item])) return fail('order',400);
        const amount=qty*(member?guildShop[item]:prices[item]);
        if (currency==="yuanbao") gold=-amount; else coupons=-amount;
      }
      const session=await digest(auth.slice(7));
      // Keep the latest receipt until the signed profile acknowledges it.
      const applied=await one(`INSERT INTO s1_ledger(profile_id,seq,gold_delta,coupon_delta,item,qty,day,claimed)
        SELECT p.id,b.seq+1,?,?,?,?,?,(CASE WHEN b.day=? THEN b.claimed ELSE 0 END)|?
        FROM profiles p JOIN luna_wallet b ON p.id=b.id WHERE p.session=? AND p.expires>?
        AND p.rev=? AND b.seq=? AND b.yuanbao+?>=0 AND b.dianquan+?>=0
        AND (?=0 OR EXISTS(SELECT 1 FROM luna_members m WHERE m.player=p.id))
        AND coalesce(json_extract(json_extract(p.save,'$.payload'),'$.state.market_seq'),0)=b.seq
        AND (?=0 OR ((b.day<>? OR (b.claimed&?)=0)
          AND json_extract(json_extract(p.save,'$.payload'),'$.state.last_drop.family')=?
          AND json_extract(json_extract(p.save,'$.payload'),'$.state.last_drop.day')=?))
        ON CONFLICT(profile_id) DO UPDATE SET seq=excluded.seq,gold_delta=s1_ledger.gold_delta+excluded.gold_delta,
          coupon_delta=s1_ledger.coupon_delta+excluded.coupon_delta,item=excluded.item,qty=excluded.qty,
          day=excluded.day,claimed=excluded.claimed RETURNING profile_id`,
        gold,coupons,item,qty,day,day,bit,session,now,rev,seq,gold,coupons,Number(member),reward,day,bit,reward,day);
      if (!applied) return fail('balance_or_revision',409);
      return response({balance:await balance(applied.profile_id)});
    }
    if (path==="/v1/medal") {
      const auth=request.headers.get("Authorization") || "";
      if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      const {tier,previous}=data;
      if (![1,2,3].includes(tier) || !Number.isSafeInteger(previous) || previous<0)
        return fail("medal",400);
      const cost=tier===3?1500:previous===0?0:tier===2?1500:500;
      const session=await digest(auth.slice(7));
      // Compare the activation count and debit through the balance view atomically.
      const applied=await one(`INSERT INTO medals(profile_id,tier,activations,expires)
        SELECT p.id,?,1,? FROM profiles p JOIN luna_wallet b ON b.id=p.id
        WHERE p.session=? AND p.expires>? AND (CASE ? WHEN 1 THEN b.g WHEN 2 THEN b.c ELSE b.j END)=?
          AND (CASE ? WHEN 1 THEN b.genin WHEN 2 THEN b.chunin ELSE b.jonin END)<=?
          AND b.yuanbao>=? AND b.dianquan>=?
        ON CONFLICT(profile_id,tier) DO UPDATE SET activations=medals.activations+1,
          expires=MAX(medals.expires,?)+2592000 RETURNING profile_id`,
        tier,now+2592000,session,now,tier,previous,tier,now,tier===3?cost:0,tier===3?0:cost,now);
      if (!applied) return fail("balance_or_revision",409);
      return response({balance:await balance(applied.profile_id)});
    }
    if (path==="/v1/guild") {
      const auth=request.headers.get("Authorization")||"";
      if(!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      const user=await one("SELECT id FROM profiles WHERE session=? AND expires>?",await digest(auth.slice(7)),now);
      if(!user)return fail('session',401);
      return await guild(env.DB,user.id,data,now);
    }
    if (path === "/v1/save" || path === "/v1/logout") {
      const auth=request.headers.get("Authorization")||"";
      if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      const session=await digest(auth.slice(7));
      if (path==="/v1/logout") {
        await one("UPDATE profiles SET session=NULL,expires=0 WHERE session=? RETURNING id",session);
        return response({ok:true});
      }
      if (!Number.isSafeInteger(data.rev) || data.rev<0 || !data.save ||
          typeof data.save.payload!=="string" || data.save.payload.length>98304 ||
          !keyPattern.test(data.save.mac)) return fail("save",400);
      let profile;
      try { profile=JSON.parse(data.save.payload); } catch { return fail("save",400); }
      const state=profile?.state;
      if (profile?.version!==1 || !Array.isArray(profile.character) || typeof profile.character[0]!=="string"
          || (data.save.power!==undefined && (!Number.isSafeInteger(data.save.power) || data.save.power<1 || data.save.power>2147483647))
          || !Array.isArray(profile.owned) || profile.owned.length>128
          || !Number.isSafeInteger(state?.yuanbao) || !Number.isSafeInteger(state?.dianquan))
        return fail("save",400);
      // Old profiles can contain completed tasks from before the dungeon ledger.
      // Check new claims and preserve all previous receipts at this exact revision.
      const row=await one("SELECT json_extract(save,'$.payload') AS previous FROM profiles WHERE session=? AND expires>? AND rev=?",session,now,data.rev);
      if (!row) return fail('conflict',409);
      const previous=row.previous ? JSON.parse(row.previous).state : {};
      // The UPDATE below compares the same revision. Neither an older client
      // nor a second session may erase or reissue an existing welcome receipt.
      if ((previous.luna_launcher_gift || previous.luna_welcome_bonus) &&
          (!!previous.luna_launcher_gift!==!!state.luna_launcher_gift ||
           previous.luna_welcome_bonus!==state.luna_welcome_bonus)) return fail('gift',409);
      if (data.journey===2 && !validJourney(previous,state)) return fail('journey',409);
      // Premium currency is assigned in D1 only. Reject a stale or altered wallet
      // in the same statement that commits a profile revision.
      const updated = await one(
        `UPDATE profiles SET save=?,rev=rev+1,updated=? WHERE session=? AND expires>? AND rev=?
        AND nickname=? COLLATE BINARY
        AND (SELECT seq FROM luna_wallet WHERE id=profiles.id)=?
        AND COALESCE((SELECT yuanbao FROM luna_wallet WHERE id=profiles.id),0)=?
        AND COALESCE((SELECT dianquan FROM luna_wallet WHERE id=profiles.id),0)=?
        RETURNING rev`,
        JSON.stringify(data.save),now,session,now,data.rev,profile.character[0],state.market_seq??0,state.yuanbao,state.dianquan);
      return updated ? response(updated) : fail("conflict",409);
    }
    const {login,secret,salt,name,category}=data;
    if (typeof login!=="string" || !/^[a-z0-9_]{3,24}$/.test(login)) return fail("login",400);
    if (path==='/v1/salt') {
      const row=await one("SELECT salt FROM profiles WHERE login=?",login);
      return response({salt:row?.salt || random(16)});
    }
    if (typeof secret!=="string" || !keyPattern.test(secret)) return fail("invalid",401);
    const token=random(32);
    const session=await digest(token);
    const verifier=await digest("Luna:v1:"+login+":"+secret);
    let row;
    if (path==='/v1/claim') {
      if (typeof data.claim!=="string" || !keyPattern.test(data.claim)
          || !/^[0-9a-f]{32}$/.test(salt)) return fail("invalid",401);
      row=await one(`UPDATE profiles SET salt=?,verifier=?,session=?,expires=?
        WHERE login=? AND verifier=? AND rev=0 AND save IS NULL
        RETURNING id,nickname,category,rev,save`,salt,verifier,session,now+43200,login,
        "reserved:"+await digest(data.claim));
      if (!row) return fail("invalid",401);
      return response({...row,token,balance:await balance(row.id),save:null,claimed:true});
    } else if (path==='/v1/register') {
      if (typeof salt!=="string" || !/^[0-9a-f]{32}$/.test(salt) || !validName(name)
          || !Number.isInteger(category) || category<1 || category>5) return fail('fields',400);
      row=await one(`INSERT INTO profiles(login,nickname,category,salt,verifier,session,expires)
        VALUES(?,?,?,?,?,?,?) ON CONFLICT DO NOTHING RETURNING id,nickname,category,rev,save`,
        login,name.trim(),category,salt,verifier,session,now+43200);
      if (!row) return fail('taken',409);
    } else if (path==='/v1/login') {
      row=await one(`UPDATE profiles SET session=?, expires=? WHERE login=? AND verifier=?
        RETURNING id,nickname,category,rev,save`,session,now+43200,login,verifier);
      if (!row) return fail('invalid',401);
    } else return fail("route",404);
    return response({...row,token,balance:await balance(row.id),save:row.save?JSON.parse(row.save):null});
  } catch { return fail("unavailable",503); }
}

export const storyStages = {"10011":2030,"10021":2031,"10031":2026,"10041":2027,"10051":2023,"1022":2051,"1023":2052,"1024":2053,"1025":2054,"1996":2060,"1027":2056,"1026":2055,"1028":2057,"1030":2061,"1031":2002};

export function validJourney(previous, state) {
  const history=state.task_history??[], claims=state.journey_awards_v2??[];
  if (![history,claims].every(a=>Array.isArray(a)&&a.length<=4096&&a.every(Number.isSafeInteger))) return false;
  const tasks=new Set(history), paid=new Set(claims), inherited=new Set(previous.task_history??[]);
  if (paid.size!==claims.length || !(previous.journey_awards_v2??[]).every(id=>paid.has(id))) return false;
  if (![...inherited].every(id=>tasks.has(id)) || !claims.every(id=>tasks.has(id))) return false;
  return Object.entries(storyStages).every(([task,stage])=>{
    const count=state.cleared?.[stage]??0;
    return Number.isSafeInteger(count) && count>=(previous.cleared?.[stage]??0) &&
      (!tasks.has(+task)||inherited.has(+task)||count>0);
  });
}
