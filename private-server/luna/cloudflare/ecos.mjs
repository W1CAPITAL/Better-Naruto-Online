import {paths} from './play3d/ecos/disciplines.js';

const cookie='__Secure-luna-ecos';
const legacy={ember:'mystic',storm:'scout'};
const encode=new TextEncoder();
const hex=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
const digest=async s=>hex(new Uint8Array(await crypto.subtle.digest('SHA-256',encode.encode(s))));
const random=()=>hex(crypto.getRandomValues(new Uint8Array(32)));
const json=(data,status=200,headers={})=>Response.json(data,{status,headers:{'Cache-Control':'no-store',...headers}});
const notSigned=()=>json({error:'Entre com sua conta do S1.'},401);

export async function ecos(request,env,path){
  const url=new URL(request.url);
  if(path==='/ecos')return Response.redirect(url.origin+'/ecos/',302);
  if(path==='/ecos/'||path.startsWith('/ecos/lib/')||path.startsWith('/ecos/art/')||
     ['/ecos/app.js','/ecos/scene.js','/ecos/figures.js','/ecos/wardrobe.js','/ecos/style.css','/ecos/vale.js','/ecos/disciplines.js'].includes(path)){
    if(!env.ASSETS)return json({error:'Cliente 3D indisponível.'},503);
    if(path==='/ecos/')url.pathname='/ecos/index.html';
    const asset=await env.ASSETS.fetch(new Request(url,request));
    if(path!=='/ecos/')return asset;
    const headers=new Headers(asset.headers);
    // The GLB loader creates local object URLs for embedded textures.
    const socketSource=(url.protocol==='https:'?'wss:':'ws:')+'//'+url.host;
    headers.set('Content-Security-Policy',
      "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' blob: "+socketSource+
      "; img-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'");
    headers.set('X-Content-Type-Options','nosniff');
    return new Response(asset.body,{status:asset.status,headers});
  }
  const now=Math.floor(Date.now()/1000);
  const one=async(sql,...args)=>(await env.DB.prepare(sql).bind(...args).all()).results[0];
  if(request.method==='POST' && request.headers.get('origin')!==url.origin)return json({error:'Origem inválida.'},403);
  let body;
  if(request.method==='POST'){
    if(Number(request.headers.get('Content-Length'))>1024)return json({error:'Pedido muito longo.'},413);
    try{
      const text=await request.text();
      if(text.length>1024)throw new Error();
      body=JSON.parse(text);
      if(!body || Array.isArray(body) || typeof body!=='object')throw new Error();
    }catch{return json({error:'Pedido inválido.'},400);}
  }
  if(path==='/ecos/api/auth' && request.method==='POST'){
    const key=request.headers.get('CF-Connecting-IP')||'local';
    if(env.AUTH_LIMIT && !(await env.AUTH_LIMIT.limit({key})).success)
      return json({error:'Aguarde um minuto para tentar novamente.'},429);
    const {login,secret,register,name,salt}=body;
    if(typeof login!=='string'||!/^[a-z0-9_]{3,24}$/.test(login)||
       typeof secret!=='string'||!/^[a-f0-9]{64}$/.test(secret))return json({error:'Credenciais inválidas.'},400);
    const verifier=await digest('Luna:v1:'+login+':'+secret);
    let profile;
    if(register===true){
      if(typeof salt!=='string'||!/^[a-f0-9]{32}$/.test(salt)||typeof name!=='string'||
         !/^[\p{L}0-9][\p{L}0-9 _.-]{0,23}$/u.test(name.trim()))return json({error:'Confira o nome do personagem.'},400);
      profile=await one(`INSERT INTO profiles(login,nickname,category,salt,verifier,expires) VALUES(?,?,2,?,?,0)
        ON CONFLICT DO NOTHING RETURNING id,nickname`,login,name.trim(),salt,verifier);
      if(!profile)return json({error:'Usuário já cadastrado.'},409);
    }else{
      profile=await one('SELECT id,nickname FROM profiles WHERE login=? AND verifier=?',login,verifier);
      if(!profile)return notSigned();
    }
    const token=random();
    await one(`INSERT INTO ecos_sessions(token,profile_id,expires) VALUES(?,?,?)
      ON CONFLICT(profile_id) DO UPDATE SET token=excluded.token,expires=excluded.expires RETURNING profile_id`,
      await digest(token),profile.id,now+43200);
    return json({name:profile.nickname},200,{'Set-Cookie':cookie+'='+token+'; Path=/ecos; Secure; HttpOnly; SameSite=Strict; Max-Age=43200'});
  }
  const token=(request.headers.get('Cookie')||'').split(';').map(s=>s.trim())
    .find(s=>s.startsWith(cookie+'='))?.slice(cookie.length+1);
  if(!token||!/^[a-f0-9]{64}$/.test(token))return notSigned();
  const session=await digest(token);
  const p=await one(`SELECT p.id,p.nickname,s.expires,coalesce(h.discipline,h.path) AS path,h.quest,h.marks,h.checkpoint,
    h.completed,h.survey
    FROM ecos_sessions s JOIN profiles p ON p.id=s.profile_id
    LEFT JOIN ecos_heroes h ON h.profile_id=p.id WHERE s.token=? AND s.expires>?`,session,now);
  if(!p)return notSigned();
  if(path==='/ecos/api/me' && request.method==='GET')return json({name:p.nickname,path:p.path});
  if(path==='/ecos/api/hero' && request.method==='POST'){
    if(typeof body.path!=='string'||!Object.hasOwn(paths,body.path))return json({error:'Escolha uma origem.'},400);
    await one(`INSERT OR IGNORE INTO ecos_heroes(profile_id,path,discipline) VALUES(?,?,?)
      RETURNING profile_id`,p.id,legacy[body.path]??body.path,body.path);
    return json({ok:true});
  }
  if(path==='/ecos/api/logout' && request.method==='POST'){
    await one('DELETE FROM ecos_sessions WHERE token=? RETURNING token',session);
    return json({ok:true},200,{'Set-Cookie':cookie+'=; Path=/ecos; Secure; HttpOnly; SameSite=Strict; Max-Age=0'});
  }
  if(path==='/ecos/live' && request.headers.get('Upgrade')?.toLowerCase()==='websocket'){
    if(request.headers.get('Origin')!==url.origin || !p.path)return json({error:'Abra o jogo e escolha a origem.'},403);
    const headers=new Headers({Upgrade:'websocket','X-Ecos-Id':String(p.id),'X-Ecos-Name':encodeURIComponent(p.nickname),
      'X-Ecos-Expires':String(p.expires),'X-Ecos-Hero':JSON.stringify({path:p.path,quest:p.quest,marks:p.marks,
        checkpoint:p.checkpoint,completed:p.completed,survey:p.survey})});
    const room=env.ECOS.get(env.ECOS.idFromName('s1-vale'));
    return await room.fetch(new Request(url.origin+'/room',{headers}));
  }
  return json({error:'Rota indisponível.'},404);
}
