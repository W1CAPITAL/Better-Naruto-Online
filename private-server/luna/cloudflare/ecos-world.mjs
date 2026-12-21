// The room owns all positions, attacks, summoning, loot and checkpoints.
const paths={
  warden:{hp:125,vigor:92,damage:26},
  scout:{hp:98,vigor:118,damage:24},
  mystic:{hp:108,vigor:104,damage:27}
};
const origin={x:0,z:43};
const shrine={x:-12,z:28};
const guide={x:6,z:32};
const court={x:10,z:22};
const range=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
const pad=[[-5,-42,1.7],[5,-42,1.7],[-10,-50,1.8],[10,-50,1.8],[-10,-62,1.8],[10,-62,1.8]];
const round=n=>Math.round(n*100)/100;
const walkable=(x,z)=>!(x>3.4&&x<16.25&&Math.abs(z-16.27)<0.62) &&
  !pad.some(([a,b,r])=>Math.hypot(x-a,z-b)<r);

function creature(id,type,x,z,now=0,owner=0) {
  const hp={hound:68,warden:315,echo:62,cadet:78}[type];
  return {id,type,x,z,start:{x,z},hp,max:hp,angle:0,wind:0,ready:0,dead:0,summon:now,owner};
}

export class EcosSimulation {
  constructor(){
    this.players=new Map();
    this.enemies=new Map([[-15,12],[14,5],[-12,-8],[16,-12],[-26,1],[28,-4]].map(([x,z],i)=>
      [i+1,creature(i+1,'hound',x,z)]));
    this.effects=[];
    this.changed=new Set();
    this.nextId=20;
    this.last=0;
  }
  join(id,name,hero) {
    const base=paths[hero.path],point=hero.checkpoint?shrine:origin;
    const p={id,name,path:hero.path,quest:hero.quest,marks:hero.marks,checkpoint:hero.checkpoint,
      x:point.x,z:point.z,max:base.hp,hp:base.hp,vigor:base.vigor,angle:Math.PI,
      moveX:0,moveZ:0,seen:0,ready:0,block:0,dodge:0,hit:0,dead:0,notice:''};
    this.players.set(id,p);
    return p;
  }
  depart(id){
    this.players.delete(id);
    for(const e of this.enemies.values()){
      if(e.type==='cadet' && e.owner===id)this.enemies.delete(e.id);
    }
  }
  training(id){
    return [...this.enemies.values()].find(e=>e.type==='cadet' && e.owner===id && e.hp>0);
  }
  push(kind,at,now,to=0,actor=0){
    this.effects.push({kind,x:at.x,z:at.z,at:now,to,actor});
  }
  move(p,x,z){
    x=clamp(x,-57,57);z=clamp(z,-79,49);
    const dx=x-p.x,dz=z-p.z;
    // Subdivide movement so a dodge cannot skip through the courtyard wall.
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/0.38));
    for(let i=0;i<steps;i++){
      if(walkable(p.x+dx/steps,p.z))p.x+=dx/steps;
      if(walkable(p.x,p.z+dz/steps))p.z+=dz/steps;
    }
  }
  act(id,input,now) {
    const p=this.players.get(id);
    if(!p)return;
    p.seen=now;
    p.moveX=input.x;p.moveZ=input.z;
    if(input.x||input.z)p.angle=Math.atan2(input.x,input.z);
    const target=this.enemies.get(input.target);
    if(target?.hp && range(p,target)<=18 && (target.type!=='cadet'||target.owner===id)){
      p.angle=Math.atan2(target.x-p.x,target.z-p.z);
    }
    if(p.dead)return;
    if(input.move==='use'){
      if(range(p,guide)<3.6){
        if(p.quest===0){
          if(!this.training(id)){
            const foe=this.nextId++;
            this.enemies.set(foe,creature(foe,'cadet',court.x,court.z,now,id));
            this.push('lesson',court,now,id);
          }
          p.notice='Íria da Vigília · Encontre Téo no pátio. Espere a abertura, apare e devolva o golpe.';
        }else if(p.quest===4){
          p.notice='Íria da Vigília · O sino foi devolvido. O caminho está livre.';
        }else{
          p.notice=p.quest===1?'Íria da Vigília · Três cães guardam a trilha antes das ruínas.':'Íria da Vigília · Toque o sino no arco das ruínas.';
        }
      }else if(range(p,shrine)<3){
        p.checkpoint=1;p.hp=p.max;p.vigor=paths[p.path].vigor;p.notice='Santuário ativado. Vida e vigor restaurados.';
        this.changed.add(id);this.push('heal',p,now,id);
      }else if(range(p,{x:0,z:-45})<4.2){
        if(p.quest<2){p.notice='Fale com Íria e conclua a patrulha antes de tocar o sino.';return;}
        if(!this.enemies.has(19)){
          const boss=creature(19,'warden',0,-60,now,id);
          this.enemies.set(19,boss);
          this.summon(boss,now);
        }
        if(p.quest===2){p.quest=3;this.changed.add(id);}
        p.notice='O Zelador saiu do arco. Derrube os ecos ou proteja sua abertura.';
      }
      return;
    }
    if(!input.move || now<p.ready)return;
    if(input.move==='dodge' && p.vigor>=22){
      p.vigor-=22;p.dodge=now+360;p.ready=now+350;
      const x=input.x||input.z?input.x:Math.sin(p.angle);
      const z=input.x||input.z?input.z:Math.cos(p.angle);
      this.move(p,p.x+2.7*x,p.z+2.7*z);
      this.push('dodge',p,now,id);
    }else if(input.move==='parry' && p.vigor>=16){
      p.vigor-=16;p.block=now+290;p.ready=now+360;
      this.push('parry',p,now,id);
    }else if(input.move==='attack' && p.vigor>=13){
      p.vigor-=13;p.ready=now+490;
      p.hit=now+140;
      this.push('swing',p,now,id);
    }
  }
  summon(boss,now) {
    boss.summon=now+15500;
    this.push('summon',boss,now);
    for(const offset of [-3,3]){
      if([...this.enemies.values()].filter(e=>e.type==='echo'&&e.hp>0).length>=4)break;
      const id=this.nextId++;
      this.enemies.set(id,creature(id,'echo',boss.x+offset,boss.z+2,now,boss.owner));
    }
  }
  kill(enemy,p,now) {
    enemy.dead=now;
    this.push('fall',enemy,now,p.id);
    if(enemy.type==='cadet' && p.quest===0 && p.id===enemy.owner){
      p.quest=1;p.hp=p.max;p.vigor=paths[p.path].vigor;
      p.notice='Prova concluída. Agora proteja a trilha: derrote três cães de cinza.';
      this.changed.add(p.id);
    }
    if(enemy.type==='hound' && p.quest===1){
      p.marks++;
      if(p.marks>=3){p.quest=2;p.notice='Patrulha concluída. Toque o sino no arco das ruínas.';}
      this.changed.add(p.id);
    }
    if(enemy.type==='warden'){
      for(const hero of this.players.values()){
        if(hero.quest===3 && range(hero,enemy)<19){
          hero.quest=4;hero.notice='Os ecos se apagaram. Volte até Íria.';
          this.changed.add(hero.id);
        }
      }
      for(const echo of this.enemies.values()){
        if(echo.type==='echo'&&echo.hp>0){echo.hp=0;echo.dead=now;this.push('fall',echo,now);}
      }
    }
  }
  step(now) {
    const dt=this.last?clamp((now-this.last)/1000,0,0.22):0;
    this.last=now;
    const active=[...this.players.values()].filter(p=>now-p.seen<1400);
    this.effects=this.effects.filter(e=>now-e.at<720);
    for(const p of active){
      if(p.dead){
        if(now<p.dead)continue;
        const point=p.checkpoint?shrine:origin;
        p.x=point.x;p.z=point.z;p.dead=0;p.hp=p.max;p.vigor=paths[p.path].vigor;
        p.notice='Você voltou ao último santuário.';
      }
      const slow=now<p.ready ? 0.35 : 1;
      this.move(p,p.x+p.moveX*6.4*dt*slow,p.z+p.moveZ*6.4*dt*slow);
      p.vigor=Math.min(paths[p.path].vigor,p.vigor+dt*(now>=p.ready?24:7));
      if(p.hit && now>=p.hit){
        p.hit=0;
        const dx=Math.sin(p.angle),dz=Math.cos(p.angle);
        for(const e of this.enemies.values()){
          const r=range(p,e);
          if(!e.hp || r>3.05 || e.type==='cadet'&&e.owner!==p.id ||
             (e.x-p.x)*dx+(e.z-p.z)*dz<-0.1)continue;
          const damage=paths[p.path].damage*(now<e.stunned?1.65:1);
          e.hp=Math.max(0,e.hp-Math.round(damage));
          this.push('hit',e,now);
          if(!e.hp)this.kill(e,p,now);
        }
      }
    }
    for(const e of this.enemies.values()){
      if(!e.hp){
        if(e.type==='cadet' && now-e.dead>1400){this.enemies.delete(e.id);continue;}
        if(e.type==='echo' && now-e.dead>900){this.enemies.delete(e.id);continue;}
        if(e.type==='warden' && now-e.dead>7500){this.enemies.delete(e.id);continue;}
        if(e.type==='hound' && now-e.dead>12000){Object.assign(e,creature(e.id,e.type,e.start.x,e.start.z));}
        continue;
      }
      if(now<e.stunned)continue;
      const near=active.filter(p=>p.hp && (e.type!=='cadet'||p.id===e.owner) &&
        range(p,e)<(e.type==='warden'?21:e.type==='cadet'?8:15));
      const target=near.sort((a,b)=>range(a,e)-range(b,e))[0];
      if(!target){e.wind=0;continue;}
      if(e.type==='warden' && now>=e.summon){this.summon(e,now);}
      const boss=e.type==='warden', reach=boss?4.2:2.0;
      if(e.wind){
        if(now<e.wind)continue;
        const locked=this.players.get(e.target);
        e.wind=0;e.ready=now+(boss?1150:750);
        this.push('enemySwing',e,now,0,e.id);
        if(locked?.hp && range(e,locked)<reach+0.5 && now>=locked.dodge){
          if(now<locked.block){
            e.stunned=now+(boss?1800:1150);locked.vigor+=10;
            this.push('counter',e,now,locked.id);
          }else{
            locked.hp=Math.max(0,locked.hp-(boss?(e.hp*2<e.max?33:24):e.type==='echo'?15:e.type==='cadet'?8:13));
            this.push('hurt',locked,now,locked.id);
            if(!locked.hp){locked.dead=now+2600;locked.hit=0;}
          }
        }
        continue;
      }
      e.angle=Math.atan2(target.x-e.x,target.z-e.z);
      const d=range(e,target);
      if(d<=reach && now>=e.ready){
        e.target=target.id;e.wind=now+(boss?(e.hp*2<e.max?1030:760):e.type==='cadet'?930:480);
        this.push('warning',e,now,target.id);
      }else if(d>reach*.75 && now>=e.ready && range(e,e.start)<24){
        const amount=(boss?2.55:e.type==='echo'?3.6:3.05)*dt;
        this.move(e,e.x+Math.sin(e.angle)*amount,e.z+Math.cos(e.angle)*amount);
      }
    }
  }
  snapshot(now) {
    return {now,players:[...this.players.values()].map(p=>[p.id,p.name,p.path,round(p.x),round(p.z),round(p.angle),p.hp,p.max]),
      enemies:[...this.enemies.values()].map(e=>[e.id,e.type,round(e.x),round(e.z),round(e.angle),e.hp,e.max,e.wind>now,now<e.stunned]),
      effects:this.effects};
  }
}

export function playerInput(message){
  try{
    if(typeof message!=='string'||message.length>180)return null;
    const {x,z,move,target=null}=JSON.parse(message);
    if(!Number.isFinite(x)||!Number.isFinite(z)||Math.abs(x)>1||Math.abs(z)>1||
       !['','attack','dodge','parry','use'].includes(move)||
       target!==null&&(!Number.isSafeInteger(target)||target<1))return null;
    const len=Math.max(1,Math.hypot(x,z));
    return {x:x/len,z:z/len,move,target};
  }catch{return null;}
}

export class EcosRoom {
  constructor(ctx,env){
    this.ctx=ctx;this.env=env;this.game=new EcosSimulation();this.sent=0;this.inputs=new Map();
    for(const socket of ctx.getWebSockets()){
      const h=socket.deserializeAttachment();
      if(h && paths[h.hero?.path])this.game.join(h.id,h.name,h.hero);
    }
  }
  async fetch(request) {
    const id=Number(request.headers.get('X-Ecos-Id'));
    const name=request.headers.get('X-Ecos-Name');
    const hero=JSON.parse(request.headers.get('X-Ecos-Hero')||'null');
    if(!Number.isSafeInteger(id)||id<1||!name||!paths[hero?.path])return new Response(null,{status:403});
    const current=this.slot(id);
    if(!current && this.game.players.size>=16)return new Response('O S1 está cheio.',{status:503});
    if(current)current.close(4001,'Personagem conectado novamente');
    const pair=new WebSocketPair();
    this.ctx.acceptWebSocket(pair[1],[String(id)]);
    const tag={id,name:decodeURIComponent(name),hero,expires:Number(request.headers.get('X-Ecos-Expires'))};
    pair[1].serializeAttachment(tag);
    const p=this.game.join(id,tag.name,hero);
    pair[1].send(JSON.stringify({welcome:id,path:p.path,...this.game.snapshot(Date.now())}));
    return new Response(null,{status:101,webSocket:pair[0]});
  }
  slot(id){return this.ctx.getWebSockets(String(id)).find(ws=>ws.readyState===1);}
  async webSocketMessage(socket,message){
    const tag=socket.deserializeAttachment();
    if(!tag)return;
    const now=Date.now();
    if(now>=1000*tag.expires){socket.close(4003,'Entre novamente');return;}
    if(this.slot(tag.id)!==socket || now-(this.inputs.get(tag.id)||0)<70)return;
    const input=playerInput(message);
    if(!input)return;
    this.inputs.set(tag.id,now);
    this.game.act(tag.id,input,now);
    this.game.step(now);
    if(now-this.sent>=105){
      this.sent=now;
      const snapshot=this.game.snapshot(now);
      for(const peer of this.ctx.getWebSockets()){
        const meta=peer.deserializeAttachment(),p=this.game.players.get(meta?.id);
        if(!p||peer.readyState!==1)continue;
        const notice=p.notice;p.notice='';
        try{peer.send(JSON.stringify({...snapshot,your:{quest:p.quest,marks:p.marks,
          training:this.game.training(p.id)?.id??null,vigor:Math.round(p.vigor),maxVigor:paths[p.path].vigor,notice}}));}catch{}
      }
    }
    const changed=[...this.game.changed];this.game.changed.clear();
    for(const id of changed){
      const p=this.game.players.get(id),peer=this.slot(id);
      if(!p)continue;
      try{
        await this.env.DB.prepare(`UPDATE ecos_heroes SET quest=max(quest,?),marks=max(marks,?),
          checkpoint=max(checkpoint,?),updated=unixepoch() WHERE profile_id=?`).bind(p.quest,p.marks,p.checkpoint,id).run();
        if(peer?.readyState===1){
          const a=peer.deserializeAttachment();
          peer.serializeAttachment({...a,hero:{path:p.path,quest:p.quest,marks:p.marks,checkpoint:p.checkpoint}});
        }
      }catch{this.game.changed.add(id);}
    }
  }
  webSocketClose(socket){
    const id=socket.deserializeAttachment()?.id;
    if(!this.slot(id)){this.game.depart(id);this.inputs.delete(id);}
  }
  webSocketError(socket){this.webSocketClose(socket);}
}
