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
  const max = path === '/v1/save' ? 131072 : 1024;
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
    return one("SELECT * FROM s1_balance WHERE id=?",id);
  }
  try {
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
        SELECT p.id,?,1,? FROM profiles p JOIN s1_balance b ON b.id=p.id
        WHERE p.session=? AND p.expires>? AND (CASE ? WHEN 1 THEN b.g WHEN 2 THEN b.c ELSE b.j END)=?
          AND (CASE ? WHEN 1 THEN b.genin WHEN 2 THEN b.chunin ELSE b.jonin END)<=?
          AND b.yuanbao>=? AND b.dianquan>=?
        ON CONFLICT(profile_id,tier) DO UPDATE SET activations=medals.activations+1,
          expires=MAX(medals.expires,?)+2592000 RETURNING profile_id`,
        tier,now+2592000,session,now,tier,previous,tier,now,tier===3?cost:0,tier===3?0:cost,now);
      if (!applied) return fail("balance_or_revision",409);
      return response({balance:await balance(applied.profile_id)});
    }
    if (path === "/v1/chat" || path === "/v1/inbox") {
      const auth=request.headers.get("Authorization") || "";
      if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return fail("session",401);
      const user=await one("SELECT id FROM profiles WHERE session=? AND expires>?",await digest(auth.slice(7)),now);
      if (!user) return fail("session",401);
      const {scene,channel,body,cursor}=data;
      if (!Number.isSafeInteger(scene) || scene<=0) return fail("scene",400);
      if (path==="/v1/chat") {
        if (![2,9].includes(channel) || typeof body!=="string" || !body.trim() || body.length>180 ||
          /[<>\x00-\x1f\x7f]/.test(body)) return fail("message",400);
        const saved=await one(`INSERT INTO messages(sender,channel,scene,body,sent)
          SELECT ?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM messages WHERE sender=? AND sent>?)
          RETURNING id`,user.id,channel,scene,body.trim(),now,user.id,now-2);
        return saved?response({ok:true}):fail("wait",429);
      }
      if (!Number.isSafeInteger(cursor) || cursor<0) return fail("cursor",400);
      const rows=(await env.DB.prepare(`SELECT m.id,m.sender+1 AS sender,m.channel,m.scene,m.body,p.nickname
        FROM messages m JOIN profiles p ON p.id=m.sender
        WHERE m.id>? AND m.sent>=? AND (m.channel=2 OR m.scene=?)
        ORDER BY m.id DESC LIMIT 20`).bind(cursor,now-900,scene).all()).results;
      return response({messages:rows.reverse()});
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
          || !Array.isArray(profile.owned) || profile.owned.length>128
          || !Number.isSafeInteger(state?.yuanbao) || !Number.isSafeInteger(state?.dianquan))
        return fail("save",400);
      // Premium currency is assigned in D1 only. Reject a stale or altered wallet
      // in the same statement that commits a profile revision.
      const updated = await one(
        `UPDATE profiles SET save=?,rev=rev+1,updated=? WHERE session=? AND expires>? AND rev=?
        AND nickname=? COLLATE BINARY
        AND COALESCE((SELECT yuanbao FROM s1_balance WHERE id=profiles.id),0)=?
        AND COALESCE((SELECT dianquan FROM s1_balance WHERE id=profiles.id),0)=?
        RETURNING rev`,
        JSON.stringify(data.save),now,session,now,data.rev,profile.character[0],state.yuanbao,state.dianquan);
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
