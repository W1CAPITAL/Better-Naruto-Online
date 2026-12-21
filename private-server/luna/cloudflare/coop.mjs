// A single S1 room resolves each pair synchronously after session validation.
// Both socket attachments carry the same small snapshot across hibernation.
const commands=['atacar','aparar','esquivar','tecnica','proteger','executar'];
const write=(socket,duo)=>{
  const a=socket.deserializeAttachment();
  socket.serializeAttachment({...a,duo});
};
const notify=(socket,body)=>{
  const {scene}=socket.deserializeAttachment();
  try{socket.send(JSON.stringify({channel:2,nickname:'S1 • Dupla',sender:0,scene,body,duo:true}));}catch{}
};
const info=r=>{
  const type=r.hp<=160?'onda':r.turn%2?'corte':'onda';
  const target=(r.turn-1)%2;
  return {type,target,damage:r.hp<=160?34:25,
    hint:type==='onda'?'Onda nos dois. Esquive!':'Corte em '+r.names[target]+'. Apare!'};
};
const board=r=>'T'+r.turn+' · Guardião '+r.hp+'/400 · postura '+r.poise+'/60 · '+
  r.names.map((name,i)=>name+' '+r.life[i]+' PV '+r.stamina[i]+' V').join(' · ')+
  ' · '+(r.poise?info(r).hint:'Vulnerável! Execute.');

export function resolve(r){
  const {type,target,damage}=info(r);
  const vulnerable=!r.poise;
  let hit=0,breaks=0;
  for(const [i,action] of r.moves.entries()){
    if(action==='atacar'){
      hit+=27;breaks+=10;r.stamina[i]=Math.min(4,r.stamina[i]+2);
    }else if(action==='tecnica'){
      hit+=54;breaks+=20;r.stamina[i]-=2;
    }else if(action==='executar'){
      hit+=85;r.stamina[i]=Math.min(4,r.stamina[i]+1);
    }else r.stamina[i]--;
  }
  r.hp=Math.max(0,r.hp-hit);
  if(r.hp && !vulnerable){
    for(let i=0;i<2;i++){
      if(type==='corte' && i!==target)continue;
      const guard=r.moves[1-i]==='proteger'?1-i:i;
      if(r.moves[guard]==='esquivar')continue;
      if(type==='corte' && r.moves[guard]==='aparar'){
        r.hp=Math.max(0,r.hp-22);breaks+=30;
      }else{
        const amount=r.moves[guard]==='proteger'?Math.ceil(damage/2):damage;
        r.life[guard]=Math.max(0,r.life[guard]-amount);
      }
    }
  }
  r.poise=vulnerable?60:Math.max(0,r.poise-breaks);
  r.moves=[null,null];
  if(!r.hp)return 'Vitória! A dupla derrotou o Guardião em '+r.turn+' rodadas.';
  if(r.life.includes(0) || r.turn>=10)return 'A dupla caiu. Tentem novamente e protejam o aliado em risco.';
  r.turn++;
  return '';
}

export function leave(ctx,socket,reason){
  const a=socket.deserializeAttachment();
  if(!a?.duo)return;
  const other=a.duo.ids.find(id=>id!==a.id);
  const peer=ctx.getWebSockets(String(other)).find(s=>s.deserializeAttachment()?.duo?.key===a.duo.key);
  if(peer){write(peer,null);notify(peer,reason);}
  write(socket,null);
}

export function coop(ctx,sender,byId,body,now){
  const a=sender.deserializeAttachment();
  const say=text=>notify(sender,text);
  const arg=body.slice(6).trim(),cmd=arg.toLowerCase();
  const online=id=>ctx.getWebSockets(String(id)).find(s=>{
    const p=s.deserializeAttachment();
    return p.session===byId.get(id)?.session && p.scene===a.scene;
  });
  if(a.duo && now>=a.duo.until){
    leave(ctx,sender,'A dupla expirou por inatividade.');
    a.duo=null;
  }
  if(!a.duo){
    if(!arg || [...commands,'sair','aceitar','status'].includes(cmd))
      return say('Para jogar com outro jogador no mapa, use /dupla Nome. O convidado responde /dupla aceitar.');
    const other=[...byId.values()].find(p=>p.nickname.toLowerCase()===cmd);
    const peer=other && other.id!==a.id && online(other.id);
    if(!peer)return say('Encontre o outro jogador online no mesmo mapa.');
    const old=peer.deserializeAttachment().duo;
    if(old && old.until>now)return say('Esse jogador já tem uma dupla ou convite.');
    if(old)leave(ctx,peer,'Convite expirado.');
    const r={key:crypto.randomUUID(),ids:[a.id,other.id],names:[byId.get(a.id).nickname,other.nickname],
      turn:0,until:now+60,life:[100,100],stamina:[4,4],hp:400,poise:60,moves:[null,null]};
    write(sender,r);write(peer,r);
    notify(peer,r.names[0]+' convidou para enfrentar o Guardião. Use /dupla aceitar ou /dupla sair em até 60 s.');
    return say('Convite enviado para '+other.nickname+'. Use /dupla sair para cancelar.');
  }
  const r=a.duo,i=r.ids.indexOf(a.id),peer=online(r.ids[1-i]);
  if(cmd==='sair'|| !peer || peer.deserializeAttachment().duo?.key!==r.key){
    leave(ctx,sender,'O aliado saiu da dupla.');
    return say('Dupla encerrada.');
  }
  const both=text=>{say(text);notify(peer,text);};
  if(!r.turn){
    if(cmd!=='aceitar'||i!==1)return say('Aguardando /dupla aceitar do convidado. Use /dupla sair para cancelar.');
    r.turn=1;
    both('/dupla atacar (+2 vigor), tecnica (-2), aparar, esquivar, proteger (-1), executar ou sair. Um comando por pessoa a cada rodada.');
  }else{
    if(!cmd||cmd==='status')return say(board(r));
    if(!commands.includes(cmd))return say('Use /dupla atacar, tecnica, aparar, esquivar, proteger, executar, status ou sair.');
    if(r.moves[i])return say('Sua escolha já foi enviada. Aguarde o aliado.');
    if(cmd==='executar' && r.poise)return say('Quebre a postura antes de executar.');
    if(r.stamina[i]<(cmd==='tecnica'?2:['atacar','executar'].includes(cmd)?0:1))return say('Sem vigor. Use /dupla atacar.');
    r.moves[i]=cmd;
    if(r.moves[1-i]){
      const end=resolve(r);
      if(end){write(sender,null);write(peer,null);return both(end);}
    }
  }
  r.until=now+180;
  write(sender,r);write(peer,r);
  if(r.moves[i]){
    notify(peer,r.names[i]+' preparou '+cmd+'. É sua vez.');
    return say('Ação confirmada. Aguardando '+r.names[1-i]+'.');
  }
  both(board(r));
}
