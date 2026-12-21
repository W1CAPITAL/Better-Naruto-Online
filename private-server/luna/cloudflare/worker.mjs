import {chatRoute} from "./live.mjs";
export {LiveChat} from "./live.mjs";
export {EcosRoom} from "./ecos-world.mjs";
import {ecos} from "./ecos.mjs";
import {accounts} from "./accounts.mjs";
import {updates} from "./updates.mjs";
import {content} from "./content.mjs";
// Luna S1. Authenticated sessions share short-lived positions within a scene.
const reply = (json, status = 200) => Response.json(json, {
  status, headers: {"Cache-Control": "no-store"}
});
const ranges = {category:[1,5], level:[1,200], scene:[1,2147483647], x:[0,65535], y:[0,65535]};

function valid(p) {
  return p && typeof p === "object" && Object.keys(p).length === 6 &&
    typeof p.name === "string" && /^[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{1,24}$/u.test(p.name) &&
    p.name.trim().length > 0 &&
    Object.entries(ranges).every(([k,[min,max]]) =>
      Number.isInteger(p[k]) && p[k] >= min && p[k] <= max);
}

export default {
  async fetch(request, env) {
    const path=new URL(request.url).pathname;
    if(path==='/ecos'||path.startsWith('/ecos/')){
      try{return await ecos(request,env,path);}catch{return reply({error:'O mundo 3D está indisponível.'},503);}
    }
    if (path==="/v1/content") return content(request);
    if (path==="/v1/updates") return updates(request);
    if (["/v1/live","/v1/chat","/v1/inbox","/v1/online"].includes(path))return chatRoute(request,env,path);
    if (["/v1/players","/v1/battle","/v1/hall","/v1/vigilia","/v1/market","/v1/medal","/v1/guild","/v1/claim","/v1/register","/v1/login","/v1/salt","/v1/save","/v1/logout"].includes(path))
      return accounts(request,env,path);
    if (path !== "/v1/presence") return reply({error:"route"},404);
    if (request.method !== "POST") return reply({error:"method"},405);
    const auth = request.headers.get("Authorization");
    if (!auth || !/^Bearer [0-9a-f]{64}$/.test(auth)) return reply({error:"identity"},401);
    if (request.headers.get("Content-Type")?.split(";")[0] !== "application/json")
      return reply({error:"media"},415);
    const length = Number(request.headers.get("Content-Length"));
    if (!length || length > 1024) return reply({error:"size"},413);
    let p;
    try {
      const body = await request.arrayBuffer();
      if (body.byteLength > 1024) return reply({error:"size"},413);
      p = JSON.parse(new TextDecoder().decode(body));
    } catch { return reply({error:"json"},400); }
    if (!valid(p)) return reply({error:"fields"},400);
    const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(auth.slice(7)));
    const session = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2,"0")).join("");
    const now = Math.floor(Date.now() / 1000);
    const {DB} = env;
    try {
      const user=(await DB.prepare("SELECT id,nickname FROM profiles WHERE session=? AND expires>?")
        .bind(session,now).all()).results[0];
      if (!user || p.name!==user.nickname) return reply({error:"session"},401);
      const identity='profile:'+user.id;
      // A single transaction reserves a daily heartbeat before any presence writes.
      const [slot,,view] = await DB.batch([
        DB.prepare(`INSERT INTO daily(id,day,used) VALUES(1,?,1)
          ON CONFLICT(id) DO UPDATE SET day=excluded.day,
          used=CASE WHEN daily.day<>excluded.day THEN 1 ELSE daily.used+1 END
          WHERE daily.day<>excluded.day OR daily.used<=8000 RETURNING used`)
          .bind(Math.floor(now/86400)),
        DB.prepare(`INSERT INTO presence(identity,name,category,level,scene,x,y,seen)
                    SELECT ?,?,?,?,?,?,?,? WHERE (SELECT used FROM daily WHERE id=1)<=8000
                    ON CONFLICT(identity) DO UPDATE SET
                      name=excluded.name,category=excluded.category,level=excluded.level,
                      scene=excluded.scene,x=excluded.x,y=excluded.y,seen=excluded.seen
                    WHERE presence.seen <= excluded.seen - 5`)
          .bind(identity,p.name,p.category,p.level,p.scene,p.x,p.y,now),
        DB.prepare(`SELECT p.id+1 AS id,p.nickname AS name,v.category,v.level,v.scene,v.x,v.y FROM presence v
                    JOIN profiles p ON p.session IS NOT NULL AND p.expires>? AND v.identity='profile:'||p.id
                    WHERE (SELECT used FROM daily WHERE id=1)<=8000 AND scene=? AND seen>=? AND identity<>? ORDER BY seen DESC LIMIT 24`)
          .bind(now,p.scene,now-40,identity)
      ]);
      if (!slot.results.length || slot.results[0].used>8000) return reply({error:"daily_limit"},429);
      return reply({server:1,players:view.results});
    } catch { return reply({error:"unavailable"},503); }
  },
  async scheduled(event, env) {
    const expiry = Math.floor(event.scheduledTime / 1000) - 3600;
    await env.DB.prepare("DELETE FROM luna_routes WHERE claimed=1 AND due<?").bind(expiry).run();
    await env.DB.prepare("DELETE FROM presence WHERE seen < ?").bind(expiry).run();
  }
};
