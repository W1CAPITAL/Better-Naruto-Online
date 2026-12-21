// Only open sockets receive data. No messages are written to D1 or object storage.
import {coop,leave} from './coop.mjs';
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
    const user=(await this.db.prepare('SELECT id,nickname,expires FROM profiles WHERE session=? AND expires>?')
      .bind(session,now).all()).results[0];
    if(!user)return reject('session',401);
    if(request.method==='GET' && request.headers.get('Upgrade')?.toLowerCase()==='websocket'){
      const pair=new WebSocketPair();
      const id=String(user.id);
      for(const old of this.ctx.getWebSockets(id)){
        this.detach(old);
        old.close(1000,'session');
      }
      this.ctx.acceptWebSocket(pair[1],[id]);
      pair[1].serializeAttachment({id:user.id,session,scene:0,next:0,nickname:user.nickname,expires:user.expires});
      return new Response(null,{status:101,webSocket:pair[0]});
    }
    if(request.method!=='POST')return reject('method',405);
    const len=Number(request.headers.get('Content-Length'));
    if(!len || len>2048)return reject('size',413);
    const packet=await request.json().catch(()=>null);
    if(!packet || typeof packet!=='object')return reject('message',400);
    if(new URL(request.url).pathname==='/v1/online'){
      const page=packet.page??1;
      if(!Number.isSafeInteger(page)||page<1||page>1000000)return reject('page',400);
      // Cross-map lookup without sharing positions, account names or chat history.
      const records=(await this.db.prepare('SELECT id,nickname,session FROM profiles WHERE expires>? AND session IS NOT NULL')
        .bind(now).all()).results;
      const active=new Map(records.map(p=>[p.id,p]));
      const others=new Map();
      for(const socket of this.ctx.getWebSockets()){
        const peer=socket.deserializeAttachment();
        if(!peer || peer.id===user.id || !peer.scene || peer.expires<=now)continue;
        const p=active.get(peer.id);
        if(p && p.session===peer.session)
          others.set(p.id,{name:p.nickname,level:peer.actor?.level??null,scene:peer.actor?.scene??null});
      }
      const rows=[...others.values()].sort((a,b)=>a.name.localeCompare(b.name));
      return reply({total:rows.length,players:rows.slice((page-1)*8,page*8)});
    }
    const {body,channel,scene,to}=packet;
    if(![2,4,6,9].includes(channel)||!Number.isSafeInteger(scene)||scene<1||
       typeof body!=='string'||!body.trim()||body.length>180||/[<>\x00-\x1f\x7f]/.test(body))
      return reject('message',400);
    if(channel===6 && !(Number.isSafeInteger(to)&&to>1 || typeof to==='string' && to.trim() && to.length<=24))
      return reject('destination',400);
    const sender=this.ctx.getWebSockets(String(user.id)).find(s=>s.deserializeAttachment().session===session);
    if(!sender)return reject('connect',409);
    const self=sender.deserializeAttachment();
    const isDuo=channel===2 && /^\/dupla( |$)/i.test(body);
    if(isDuo && (self.scene!==scene || !self.scene))return reject('connect',409);
    if(self.next>now)return reject('wait',429);
    sender.serializeAttachment({...self,next:now+(isDuo?1:2)});
    const people=(await this.db.prepare('SELECT p.id,p.nickname,p.session,m.guild FROM profiles p LEFT JOIN luna_members m ON m.player=p.id WHERE p.expires>? AND p.session IS NOT NULL')
      .bind(now).all()).results;
    const byId=new Map(people.map(row=>[row.id,row]));
    const author=byId.get(user.id);
    if(author?.session!==session)return reject('session',401);
    if(isDuo){
      if(sender.deserializeAttachment().scene!==scene)return reject('connect',409);
      coop(this.ctx,sender,byId,body,now);
      return reply({ok:true});
    }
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
  publish(socket,a,remove=false,join=false){
    if(!a.actor)return;
    const data=JSON.stringify(remove?{gone:a.actor.id}:{actor:a.actor});
    let n=0;
    for(const s of this.ctx.getWebSockets()){
      if(s===socket)continue;
      const peer=s.deserializeAttachment();
      if(!peer?.actor || peer.scene!==a.scene || peer.expires*1000<=Date.now())continue;
      try{
        s.send(data);
        if(join && n++<24)socket.send(JSON.stringify({actor:peer.actor}));
      }catch{}
    }
  }
  detach(socket){
    const old=socket.deserializeAttachment();
    if(!old)return;
    leave(this.ctx,socket,'O aliado desconectou ou mudou de mapa.');
    this.publish(socket,old,true);
    socket.serializeAttachment({...old,actor:null,duo:null,scene:0});
  }
  webSocketMessage(socket,data) {
    const old=socket.deserializeAttachment(),now=Date.now();
    if(!old||old.expires*1000<=now)return socket.close(1008,'session');
    if(typeof data!=='string'||data.length>160)return socket.close(1008,'scene');
    if(/^[1-9][0-9]{0,9}$/.test(data)){
      if(old.scene!==Number(data))this.detach(socket);
      socket.serializeAttachment({...socket.deserializeAttachment(),scene:Number(data)});
      return;
    }
    let p;
    try{p=JSON.parse(data);}catch{return socket.close(1008,'scene');}
    if(!p||!old.nickname||![p.scene,p.level,p.category,p.x,p.y].every(Number.isSafeInteger)||
       p.scene<1||p.scene>2147483647||p.level<1||p.level>200||p.category<1||p.category>5||
       p.x<0||p.y<0||p.x>65535||p.y>65535)return socket.close(1008,'actor');
    if(old.moved>now-250 && old.scene===p.scene)return;
    if(old.scene!==p.scene)this.detach(socket);
    const actor={id:old.id+1,name:old.nickname,scene:p.scene,x:p.x,y:p.y,level:p.level,category:p.category};
    const state={...socket.deserializeAttachment(),scene:p.scene,moved:now,actor};
    socket.serializeAttachment(state);
    this.publish(socket,state,false,!old.actor||old.scene!==p.scene);
  }
  webSocketClose(socket){try{this.detach(socket);}finally{try{socket.close(1000);}catch{}}}
  webSocketError(socket){try{this.detach(socket);}finally{try{socket.close(1011);}catch{}}}
}

export function chatRoute(request,env,path) {
  if(path==='/v1/inbox')return reply({messages:[]});
  if(path==='/v1/live' && request.method!=='GET' || path!=='/v1/live' && request.method!=='POST')
    return reject('method',405);
  return env.CHAT.getByName('S1').fetch(request);
}
