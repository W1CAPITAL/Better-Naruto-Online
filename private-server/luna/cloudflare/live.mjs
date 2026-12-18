// Only open sockets receive data. No messages are written to D1 or object storage.
const reply=(data,status=200)=>Response.json(data,{status,headers:{"Cache-Control":"no-store"}});
const reject=(error,code)=>reply({error},code);
const hash=async value=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',
  new TextEncoder().encode(value))),b=>b.toString(16).padStart(2,'0')).join('');

export class LiveChat {
  constructor(ctx,env) {this.ctx=ctx;this.db=env.DB;}
  async fetch(request) {
    const auth=request.headers.get('Authorization')||'';
    if(!/^Bearer [a-f0-9]{64}$/.test(auth)) return reject('identity',401);
    const now=Math.floor(Date.now()/1000), session=await hash(auth.slice(7));
    const user=(await this.db.prepare('SELECT id,nickname FROM profiles WHERE session=? AND expires>?')
      .bind(session,now).all()).results[0];
    if(!user)return reject('session',401);
    if(request.method==='GET' && request.headers.get('Upgrade')?.toLowerCase()==='websocket'){
      const pair=new WebSocketPair();
      const id=String(user.id);
      for(const old of this.ctx.getWebSockets(id))old.close(1000,'session');
      this.ctx.acceptWebSocket(pair[1],[id]);
      pair[1].serializeAttachment({id:user.id,session,scene:0,next:0});
      return new Response(null,{status:101,webSocket:pair[0]});
    }
    if(request.method!=='POST')return reject('method',405);
    const len=Number(request.headers.get('Content-Length'));
    if(!len || len>2048)return reject('size',413);
    const packet=await request.json().catch(()=>null);
    if(!packet || typeof packet!=='object')return reject('message',400);
    const {body,channel,scene,to}=packet;
    if(![2,4,6,9].includes(channel)||!Number.isSafeInteger(scene)||scene<1||
       typeof body!=='string'||!body.trim()||body.length>180||/[<>\x00-\x1f\x7f]/.test(body))
      return reject('message',400);
    if(channel===6 && !(Number.isSafeInteger(to)&&to>1 || typeof to==='string' && to.trim() && to.length<=24))
      return reject('destination',400);
    const sender=this.ctx.getWebSockets(String(user.id)).find(s=>s.deserializeAttachment().session===session);
    if(!sender)return reject('connect',409);
    const self=sender.deserializeAttachment();
    if(self.next>now)return reject('wait',429);
    sender.serializeAttachment({...self,next:now+2,scene});
    const people=(await this.db.prepare('SELECT p.id,p.nickname,p.session,m.guild FROM profiles p LEFT JOIN luna_members m ON m.player=p.id WHERE p.expires>? AND p.session IS NOT NULL')
      .bind(now).all()).results;
    const byId=new Map(people.map(row=>[row.id,row]));
    const author=byId.get(user.id);
    if(author?.session!==session)return reject('session',401);
    if(channel===4 && !author.guild)return reject('guild',403);
    const listener=channel===6?people.find(p=>typeof to==='number'?p.id+1===to:p.nickname.toLowerCase()===to.trim().toLowerCase()):null;
    if(channel===6 && (!listener || listener.id===user.id))return reject('offline',404);
    const targets=[];
    for(const socket of this.ctx.getWebSockets()){
      const peer=socket.deserializeAttachment(),record=byId.get(peer.id);
      if(!record || record.session!==peer.session){socket.close(1000,'session');continue;}
      if(channel===4 && record.guild!==author.guild)continue;
      if(channel===6 && peer.id!==user.id && peer.id!==listener.id)continue;
      if(channel===9 && peer.scene!==scene)continue;
      targets.push([peer.id,socket]);
    }
    const data=JSON.stringify({channel,scene,nickname:user.nickname,sender:user.id+1,body:body.trim(),
      ...(listener?{to:listener.id+1,listener:listener.nickname}:{}),
      ...(channel===4?{guild:author.guild}:{})});
    // For private messages, only echo after queuing for the other party.
    let delivered=0;
    for(const [id,socket] of targets)if(id!==user.id){
      try{socket.send(data);delivered++;}catch{}
    }
    if(listener&&!delivered)return reject('offline',404);
    try{sender.send(data);}catch{}
    return reply({ok:true});
  }
  webSocketMessage(socket,data) {
    // Only scene changes travel from clients over this connection.
    if(typeof data==='string' && /^[1-9][0-9]{0,9}$/.test(data)){
      const old=socket.deserializeAttachment();
      socket.serializeAttachment({...old,scene:Number(data)});
    }else socket.close(1008,'scene');
  }
  webSocketClose(socket){try{socket.close(1000);}catch{}}
  webSocketError(socket){try{socket.close(1011);}catch{}}
}

export function chatRoute(request,env,path) {
  if(path==='/v1/inbox')return reply({messages:[]});
  if(path==='/v1/live' && request.method!=='GET' || path==='/v1/chat' && request.method!=='POST')
    return reject('method',405);
  return env.CHAT.getByName('S1').fetch(request);
}
