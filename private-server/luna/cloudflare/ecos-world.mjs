// The room owns all positions, attacks, summoning, loot and checkpoints.
import {paths} from './play3d/ecos/disciplines.js';
import {origin,shrine,guide,court,bell,waymarks,range,clamp,blocks,clearPath,terrain} from './play3d/ecos/vale.js';

const round=n=>Math.round(n*100)/100;
const tick=1/60;
const maxVigor=p=>paths[p.path].vigor+(p.survey===7?8:0);
const raiders=[[-9,9],[9,2],[-10,-10],[14,-12],[-22,1],[25,-4]];

function creature(id,type,x,z,now=0,owner=0) {
  const hp={raider:68,warden:315,echo:62,cadet:78}[type];
  return {id,type,x,z,start:{x,z},hp,max:hp,angle:0,wind:0,ready:0,dead:0,summon:now,owner};
}

export class EcosSimulation {
  constructor(region=null){
    this.region=region;
    this.players=new Map();
    this.enemies=new Map((region?.raiders??raiders).map(([x,z],i)=>[i+1,creature(i+1,'raider',x,z)]));
    this.effects=[];
    this.sequence=0;
    this.remainder=0;
    this.changed=new Set();
    this.nextId=20;
    this.last=0;
  }
  join(id,name,hero) {
    const point=hero.checkpoint?shrine:origin,max=paths[hero.path].hp+(hero.completed?12:0);
    const p={id,name,path:hero.path,quest:hero.quest,marks:hero.marks,checkpoint:hero.checkpoint,
      completed:hero.completed??0,survey:hero.survey??0,x:point.x,z:point.z,max,hp:max,angle:Math.PI,
      moveX:0,moveZ:0,vx:0,vz:0,air:0,vertical:0,rollX:0,rollZ:0,rollLeft:0,
      seen:0,ready:0,block:0,dodge:0,hit:0,cast:0,artReady:0,guard:0,dead:0,notice:''};
    p.vigor=maxVigor(p);
    this.players.set(id,p);
    if(p.quest===3&&!this.enemies.get(19)?.hp)p.quest=2;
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
  push(kind,at,now,to=0,actor=0,technique=false){
    this.effects.push({seq:++this.sequence,kind,x:at.x,z:at.z,at:now,to,actor,technique});
  }
  move(p,x,z){
    const foe=p.locked&&this.enemies.get(p.locked);
    if(foe?.hp&&!p.rollLeft){
      const distance=Math.hypot(x-foe.x,z-foe.z);
      const gap=Math.min(range(p,foe),foe.type==='warden'?1.75:1.24);
      if(distance<gap&&distance>0){
        x=foe.x+(x-foe.x)*gap/distance;
        z=foe.z+(z-foe.z)*gap/distance;
      }
    }
    const dx=x-p.x,dz=z-p.z;
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/0.38));
    for(let i=0;i<steps;i++){
      if(!blocks(p.x+dx/steps,p.z,.34))p.x+=dx/steps;
      if(!blocks(p.x,p.z+dz/steps,.34))p.z+=dz/steps;
    }
  }
  act(id,input,now) {
    const p=this.players.get(id);
    if(!p)return;
    p.seen=now;
    p.moveX=input.x;p.moveZ=input.z;
    if(input.x||input.z)p.angle=Math.atan2(input.x,input.z);
    const target=this.enemies.get(input.target);
    p.locked=null;
    if(target?.hp && range(p,target)<=18 && (target.type!=='cadet'||target.owner===id)){
      p.locked=target.id;
      p.angle=Math.atan2(target.x-p.x,target.z-p.z);
    }
    if(p.dead)return;
    if(input.move==='style'){
      if(!p.checkpoint||range(p,shrine)>=3||!Object.hasOwn(paths,input.style))return;
      p.path=input.style;p.max=paths[p.path].hp+(p.completed?12:0);
      p.hp=p.max;p.vigor=maxVigor(p);p.cast=0;p.guard=0;
      this.changed.add(id);
      p.notice='Disciplina ativa · '+paths[p.path].title;
      return;
    }
    if(input.move==='use'){
      if(range(p,guide)<3.6){
        if(p.quest===0){
          if(!this.training(id)){
            const foe=this.nextId++;
            this.enemies.set(foe,creature(foe,'cadet',court.x,court.z,now,id));
            this.push('lesson',court,now,id);
          }
          p.notice=this.region?.intro??'Íria da Vigília · Encontre Téo no pátio. Espere a abertura, apare e devolva o golpe.';
        }else if(p.quest===4){
          if(!p.completed){
            p.completed=1;p.max+=12;p.hp=p.max;
            this.changed.add(id);this.push('heal',p,now,id);
            p.notice=this.region?.ending??'Missão concluída. Insígnia da Vigília recebida. +12 de vida máxima.';
          }else{
            p.notice=this.region?'Naruto · A Academia está segura. Obrigado pela ajuda!':'Íria da Vigília · A trilha está livre. Os cartógrafos retomaram o trabalho.';
          }
        }else{
          p.notice=this.region?(p.quest===1?this.region.afterDuel:this.region.afterPatrol):
            p.quest===1?'Íria da Vigília · Afaste os mascarados. Aproveite para registrar os três marcos do caminho.':'Íria da Vigília · Toque o sino no arco das ruínas.';
        }
      }else if(range(p,shrine)<3){
        p.checkpoint=1;p.hp=p.max;p.vigor=maxVigor(p);p.notice='Santuário ativado. Vida e vigor restaurados.';
        this.changed.add(id);this.push('heal',p,now,id);
      }else if(range(p,bell)<4.2){
        const contact=this.region?'Naruto':'Íria';
        if(p.quest<2){p.notice='Fale com '+contact+' e conclua a patrulha antes de tocar o sino.';return;}
        if(p.completed||p.quest===4){p.notice='O sino repousa. A missão termina com '+contact+'.';return;}
        if(this.region?.sealsRequired&&p.survey!==7){p.notice='O sino está selado. Desfaça os três selos de papel nas lanternas.';return;}
        if(this.enemies.has(19)&&!this.enemies.get(19).hp){p.notice='Aguarde até o eco do sino desaparecer.';return;}
        if(!this.enemies.has(19)){
          const boss=creature(19,'warden',this.region?.boss.x??0,this.region?.boss.z??-60,now,id);
          this.enemies.set(19,boss);
          this.summon(boss,now);
        }
        if(p.quest===2){p.quest=3;this.changed.add(id);}
        p.notice=this.region?.summoned??'O Zelador saiu do arco. Derrube os ecos ou proteja sua abertura.';
      }else if(p.quest>=1){
        const index=waymarks.findIndex(mark=>range(p,mark)<2);
        if(index>=0){
          const flag=1<<index;
          if(p.survey&flag){
            p.notice=waymarks[index].label+' já registrado.';
            return;
          }
          p.survey|=flag;this.changed.add(id);this.push('heal',p,now,id);
          if(p.survey===7){p.vigor=maxVigor(p);p.notice='Trilha dos Marcos concluída. +8 de vigor máximo.';}
          else p.notice=waymarks[index].label+' registrado.';
        }
      }
      return;
    }
    if(!input.move || now<p.ready)return;
    if(input.move==='jump' && !p.air && !p.vertical){
      p.vertical=5.7;this.push('jump',p,now,id);
    }else if(input.move==='art' && p.vigor>=32 && now>=p.artReady){
      const art=paths[p.path];
      p.vigor-=32;p.ready=now+580;p.artReady=now+art.cooldown;p.cast=now+250;
      if(art.dash){
        p.rollX=Math.sin(p.angle);p.rollZ=Math.cos(p.angle);p.rollLeft=art.dash/9.3;
      }
      this.push('art',p,now,id);
    }else if(input.move==='dodge' && p.vigor>=22 && !p.air){
      p.vigor-=22;p.dodge=now+360;p.ready=now+350;
      const angle=input.x||input.z?Math.atan2(input.x,input.z):p.angle;
      p.rollX=Math.sin(angle);p.rollZ=Math.cos(angle);p.rollLeft=.29;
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
  strike(p,now,art=null){
    const dx=Math.sin(p.angle),dz=Math.cos(p.angle);
    for(const e of this.enemies.values()){
      const distance=range(p,e);
      if(!e.hp || distance>(art?.reach??3.05) || e.type==='cadet'&&e.owner!==p.id ||
         !art?.area&&(e.x-p.x)*dx+(e.z-p.z)*dz<-0.1 || !clearPath(p,e))continue;
      const damage=(art?.power??paths[p.path].damage)*(now<e.stunned?1.65:1);
      e.hp=Math.max(0,e.hp-Math.round(damage));
      if(art?.stagger){
        e.wind=0;
        e.stunned=Math.max(e.stunned??0,now+art.stagger);
        e.ready=e.stunned+250;
      }
      this.push('hit',e,now,p.id,e.id,Boolean(art));
      if(!e.hp)this.kill(e,p,now);
    }
  }
  summon(boss,now) {
    boss.summon=now+15500;
    this.push('summon',boss,now);
    for(const offset of [-3,3]){
      if([...this.enemies.values()].filter(e=>e.type==='echo'&&e.hp>0).length>=4)break;
      const id=this.nextId++;
      const x=boss.x+offset,z=boss.z+2;
      this.enemies.set(id,blocks(x,z,.34)?creature(id,'echo',boss.x,boss.z,now,boss.owner):creature(id,'echo',x,z,now,boss.owner));
    }
  }
  kill(enemy,p,now) {
    enemy.dead=now;
    this.push('fall',enemy,now,p.id);
    if(enemy.type==='cadet' && p.quest===0 && p.id===enemy.owner){
      p.quest=1;p.hp=p.max;p.vigor=maxVigor(p);
      p.notice=this.region?.afterDuel??'Prova do Cedro concluída. Afaste três invasores mascarados da trilha.';
      this.changed.add(p.id);
    }
    if(enemy.type==='raider' && p.quest===1){
      p.marks++;
      if(p.marks>=3){p.quest=2;p.notice=this.region?.afterPatrol??'Patrulha concluída. Toque o sino no arco das ruínas.';}
      this.changed.add(p.id);
    }
    if(enemy.type==='warden'){
      for(const hero of this.players.values()){
        if(hero.quest===3 && range(hero,enemy)<19){
          hero.quest=4;hero.notice='Os ecos se apagaram. Volte até '+(this.region?'Naruto':'Íria')+'.';
          this.changed.add(hero.id);
        }
      }
      for(const echo of this.enemies.values()){
        if(echo.type==='echo'&&echo.hp>0){echo.hp=0;echo.dead=now;this.push('fall',echo,now);}
      }
    }
  }
  step(now) {
    const elapsed=this.last?clamp((now-this.last)/1000,0,0.25):0;
    this.last=now;
    this.remainder+=elapsed;
    const ticks=Math.floor((this.remainder+1e-9)/tick);
    this.remainder-=ticks*tick;
    const dt=ticks*tick;
    const active=[...this.players.values()].filter(p=>now-p.seen<1400);
    this.effects=this.effects.filter(e=>now-e.at<720);
    for(const p of active){
      if(p.dead){
        if(now<p.dead)continue;
        const point=p.checkpoint?shrine:origin;
        p.x=point.x;p.z=point.z;p.dead=0;p.hp=p.max;p.vigor=maxVigor(p);
        p.vx=p.vz=p.air=p.vertical=p.rollLeft=p.moveX=p.moveZ=0;p.locked=null;
        p.notice='Você voltou ao último santuário.';
      }
      const accel=tick*(p.moveX||p.moveZ?13:25);
      for(let i=ticks-1;i>=0;i--){
        const busy=now-i*tick*1000<p.ready;
        const speed=busy?2.17:6.2;
        p.vx+=(p.moveX*speed-p.vx)*accel;
        p.vz+=(p.moveZ*speed-p.vz)*accel;
        const roll=Math.min(tick,p.rollLeft);
        if(roll||Math.abs(p.vx)+Math.abs(p.vz)>.0001)
          this.move(p,p.x+p.vx*(tick-roll)+p.rollX*roll*9.3,p.z+p.vz*(tick-roll)+p.rollZ*roll*9.3);
        p.rollLeft-=roll;
        if(p.vertical||p.air){
          p.air=Math.max(0,p.air+p.vertical*tick-9.4*tick*tick);
          p.vertical=p.air>0?p.vertical-18.8*tick:0;
        }
        p.vigor=Math.min(maxVigor(p),p.vigor+tick*(busy?7:24));
      }
      const locked=this.enemies.get(p.locked);
      if(locked?.hp)p.angle=Math.atan2(locked.x-p.x,locked.z-p.z);
      if(p.hit && now>=p.hit){
        p.hit=0;
        this.strike(p,now);
      }
      if(p.cast && now>=p.cast){
        p.cast=0;
        const art=paths[p.path];
        if(art.guard){p.guard=now+art.guard;this.push('heal',p,now,p.id);}
        else this.strike(p,now,art);
      }
    }
    for(const e of this.enemies.values()){
      if(!e.hp){
        if(e.type==='cadet' && now-e.dead>1400){this.enemies.delete(e.id);continue;}
        if(e.type==='echo' && now-e.dead>900){this.enemies.delete(e.id);continue;}
        if(e.type==='warden' && now-e.dead>7500){this.enemies.delete(e.id);continue;}
        if(e.type==='raider' && now-e.dead>12000){Object.assign(e,creature(e.id,e.type,e.start.x,e.start.z));}
        continue;
      }
      if(now<e.stunned)continue;
      const near=active.filter(p=>p.hp && (e.type!=='cadet'||p.id===e.owner) && (e.type!=='raider'||p.quest>=1) &&
        range(p,e)<(e.type==='warden'?21:e.type==='cadet'?8:15));
      const target=near.sort((a,b)=>range(a,e)-range(b,e))[0];
      if(!target){e.wind=0;e.fire=false;continue;}
      if(e.type==='warden' && now>=e.summon){this.summon(e,now);}
      const boss=e.type==='warden', reach=boss?4.2:2.0;
      if(e.wind){
        if(now<e.wind)continue;
        const locked=this.players.get(e.target);
        e.wind=0;e.ready=now+(boss?1150:750);
        const flame=e.fire;
        e.fire=false;
        this.push(flame?'fire':'enemySwing',e,now,0,e.id);
        const distance=locked?range(e,locked):Infinity;
        const inside=flame?distance<7.4&&(locked.x-e.x)*Math.sin(e.angle)+(locked.z-e.z)*Math.cos(e.angle)>=distance*.84:
          distance<reach+.5;
        if(locked?.hp && inside && now>=locked.dodge && clearPath(e,locked)){
          if(now<locked.block){
            e.stunned=now+(boss?1800:1150);locked.vigor=Math.min(maxVigor(locked),locked.vigor+10);
            this.push('counter',e,now,locked.id);
          }else{
            const damage=flame?23:boss?(e.hp*2<e.max?33:24):e.type==='echo'?15:e.type==='cadet'?8:13;
            locked.hp=Math.max(0,locked.hp-Math.round(damage*(now<locked.guard ? .36 : 1)));
            this.push('hurt',locked,now,locked.id);
            if(!locked.hp){locked.dead=now+2600;locked.hit=locked.cast=0;}
          }
        }
        continue;
      }
      e.angle=Math.atan2(target.x-e.x,target.z-e.z);
      const d=range(e,target);
      if(this.region&&e.type==='cadet'&&d<=7&&now>=e.ready&&now>=(e.nextFire??0)&&clearPath(e,target)){
        e.fire=true;e.wind=now+1350;e.target=target.id;e.nextFire=now+6700;
        this.push('warning',e,now,target.id);
      }else if(d<=reach && now>=e.ready && clearPath(e,target)){
        e.fire=false;
        e.target=target.id;e.wind=now+(boss?(e.hp*2<e.max?1030:760):e.type==='cadet'?930:480);
        this.push('warning',e,now,target.id);
      }else if(now>=e.ready && range(e,e.start)<24){
        // Seek an open side of the pillar or gate before pursuing the player again.
        if(!e.detour||now>=e.repath||range(e,e.detour)<.46){
          e.detour=null;
          if(now>=(e.repath??0)&&!clearPath(e,target,.32)){
            let score=Infinity;
            for(const radius of [2.1,4.3,7.5]){
              for(const sign of [-1,1])for(const turn of [.45,.86,1.34,1.9]){
                const a=e.angle+turn*sign;
                const via={x:e.x+radius*Math.sin(a),z:e.z+radius*Math.cos(a)};
                const length=radius+range(via,target);
                if(length>=score||blocks(via.x,via.z,.4)||!clearPath(e,via,.36)||!clearPath(via,target,.34))continue;
                e.detour=via;score=length;
              }
              if(e.detour)break;
            }
          }
          if(now>=(e.repath??0))e.repath=now+(e.detour?1350:480);
        }
        if(e.detour)e.angle=Math.atan2(e.detour.x-e.x,e.detour.z-e.z);
        const amount=(boss?2.55:e.type==='echo'?3.6:3.05)*dt;
        this.move(e,e.x+Math.sin(e.angle)*amount,e.z+Math.cos(e.angle)*amount);
      }
    }
  }
  snapshot(now) {
    return {now,players:[...this.players.values()].map(p=>[p.id,p.name,p.path,round(p.x),round(p.z),round(p.angle),p.hp,p.max,
      round(terrain(p.x,p.z)+p.air)]),
      enemies:[...this.enemies.values()].map(e=>[e.id,e.type,round(e.x),round(e.z),round(e.angle),e.hp,e.max,e.wind>now,now<e.stunned,
        Boolean(e.fire&&e.wind>now)]),
      effects:this.effects};
  }
}

export function playerInput(message){
  try{
    if(typeof message!=='string'||message.length>180)return null;
    const {x,z,move,target=null,style=null}=JSON.parse(message);
    if(!Number.isFinite(x)||!Number.isFinite(z)||Math.abs(x)>1||Math.abs(z)>1||
       !['','attack','dodge','parry','use','jump','art','style'].includes(move)||
       target!==null&&(!Number.isSafeInteger(target)||target<1)||
       move==='style'&&(typeof style!=='string'||!Object.hasOwn(paths,style)))return null;
    const len=Math.max(1,Math.hypot(x,z));
    return {x:x/len,z:z/len,move,target,style};
  }catch{return null;}
}

export class EcosRoom {
  constructor(ctx,env){
    this.ctx=ctx;this.env=env;this.game=new EcosSimulation();this.sent=0;this.inputs=new Map();
    this.actions=new Map();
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
    if(this.slot(tag.id)!==socket)return;
    const input=playerInput(message);
    if(!input)return;
    // A movement packet must not swallow a discrete button press that arrives alongside it.
    const channel=input.move?this.actions:this.inputs;
    if(now-(channel.get(tag.id)??0)<70)return;
    if(input.move)this.actions.set(tag.id,now);
    this.inputs.set(tag.id,now);
    this.game.step(now);
    this.game.act(tag.id,input,now);
    if(now-this.sent>=105){
      this.sent=now;
      const snapshot=this.game.snapshot(now);
      for(const peer of this.ctx.getWebSockets()){
        const meta=peer.deserializeAttachment(),p=this.game.players.get(meta?.id);
        if(!p||peer.readyState!==1)continue;
        const notice=p.notice;p.notice='';
        try{peer.send(JSON.stringify({...snapshot,your:{quest:p.quest,marks:p.marks,completed:p.completed,survey:p.survey,checkpoint:p.checkpoint,
          training:this.game.training(p.id)?.id??null,vigor:Math.round(p.vigor),maxVigor:maxVigor(p),
          artWait:Math.max(0,p.artReady-now),notice}}));}catch{}
      }
    }
    const changed=[...this.game.changed];this.game.changed.clear();
    for(const id of changed){
      const p=this.game.players.get(id),peer=this.slot(id);
      if(!p)continue;
      try{
        await this.env.DB.prepare(`UPDATE ecos_heroes SET quest=max(quest,?),marks=max(marks,?),
          checkpoint=max(checkpoint,?),completed=max(completed,?),survey=survey|?,discipline=?,updated=unixepoch() WHERE profile_id=?`)
          .bind(p.quest,p.marks,p.checkpoint,p.completed,p.survey,p.path,id).run();
        if(peer?.readyState===1){
          const a=peer.deserializeAttachment();
          peer.serializeAttachment({...a,hero:{path:p.path,quest:p.quest,marks:p.marks,checkpoint:p.checkpoint,
            completed:p.completed,survey:p.survey}});
        }
      }catch{this.game.changed.add(id);}
    }
  }
  webSocketClose(socket){
    const id=socket.deserializeAttachment()?.id;
    if(!this.slot(id)){this.game.depart(id);this.inputs.delete(id);this.actions.delete(id);}
  }
  webSocketError(socket){this.webSocketClose(socket);}
}
