// An original short campaign. D1 owns every turn, checkpoint and reward.
const route=[
  {area:'Passagem dos Sinos',enemy:'Sentinela do Desfiladeiro',hp:88,poise:32,damage:22,
   story:'Os sinos de Mira ficaram mudos. Siga até a torre para descobrir quem cortou as cordas.'},
  {area:'Pátio das Cinzas',enemy:'Guarda da Fornalha',hp:126,poise:43,damage:27,
   story:'Mira abriu o caminho. A guarda da fornalha intercepta viajantes que passam pelo pátio.'},
  {area:'Torre da Vigília',enemy:'Arauto da Brasa',hp:174,poise:60,damage:33,
   story:'O Arauto roubou o sino da torre. Faça o sino tocar e devolva o caminho à Vigília.'},
];

function battle(stage,playerHP=100) {
  const enemy=route[stage];
  return {stage,status:'fighting',turn:1,playerHP,vigor:4,hp:enemy.hp,poise:enemy.poise,log:[]};
}

function warning(state) {
  const enemy=route[state.stage];
  if (!state.poise) return {name:'Guarda quebrada',type:'open',damage:0};
  const phase=state.hp*2<=enemy.hp;
  const moves=state.stage===0?['cut','cut','wave']:state.stage===1?['cut','wave','cut']:
    phase?['delay','wave','cut']:['cut','wave','cut'];
  const type=moves[(state.turn-1)%moves.length];
  return {type,name:{cut:'Corte frontal',wave:'Onda de calor',delay:'Finta e avanço'}[type],
    damage:enemy.damage+(phase?7:0)};
}

function actions(state) {
  if (state.status==='rest') return ['continue'];
  if (state.status==='fallen' || state.status==='finished') return ['retry'];
  return ['attack',...(state.vigor>=2?['technique']:[]),
    ...(state.vigor>=1?['parry','dodge']:[]),...(!state.poise?['execute']:[])];
}

function view(state,rev) {
  return {...state,rev,encounter:route[state.stage],places:route.map(r=>r.area),
    warning:state.status==='fighting'?warning(state):null,actions:actions(state),prize:75};
}

function resolve(state,move) {
  if (move==='continue') return battle(state.stage);
  if (move==='retry') return battle(state.status==='finished'?0:state.stage);
  const next={...state,log:[]};
  const enemy=route[state.stage];
  const attack=warning(state);
  const health=attack.type==='open'?0:attack.damage;
  let strike=0,posture=0,hurt=health;
  if (move==='attack') {
    strike=19;
    posture=12;
    next.vigor=Math.min(4,state.vigor+2);
  } else if (move==='technique') {
    strike=37;
    posture=22;
    next.vigor-=2;
  } else if (move==='execute') {
    strike=52;
    next.vigor=Math.min(4,state.vigor+1);
  } else if (move==='parry') {
    next.vigor--;
    if (attack.type==='cut') {
      hurt=0;
      strike=14;
      posture=28;
      next.log.push('Aparou o corte e atingiu a guarda.');
    } else if (attack.type==='delay') {
      hurt=Math.floor(health/2);
      next.log.push('O golpe atrasado rompeu a defesa.');
    }
  } else if (move==='dodge') {
    next.vigor--;
    hurt=0;
    next.log.push('Você saiu do alcance do golpe.');
  }
  next.hp=Math.max(0,state.hp-strike);
  next.poise=attack.type==='open'?enemy.poise:Math.max(0,state.poise-posture);
  if (strike) next.log.push('Inimigo sofreu '+strike+' de dano.');
  if (next.hp===0) {
    next.status=state.stage+1===route.length?'finished':'rest';
    if(next.status==='rest') {
      next.stage++;
      next.hp=route[next.stage].hp;
      next.poise=route[next.stage].poise;
    }
    next.log.push(next.status==='finished'?'O sino voltou a tocar.':'Mira acendeu uma fogueira no próximo posto.');
    return next;
  }
  next.playerHP=Math.max(0,state.playerHP-hurt);
  if (hurt) next.log.push('Você sofreu '+hurt+' de dano.');
  if (next.playerHP===0) {
    next.status='fallen';
    next.log.push('A expedição volta ao último posto conquistado.');
  } else {
    if (!next.poise && state.poise) next.log.push('Postura quebrada. Sua próxima ação pode ser Executar.');
    next.turn++;
  }
  return next;
}

export async function vigilia(one,session,data,now,balance,reply) {
  const user=await one('SELECT id FROM profiles WHERE session=? AND expires>? AND save IS NOT NULL',session,now);
  if (!user) return reply({error:'session'},401);
  const row=await one('SELECT rev,state FROM luna_vigilia WHERE profile_id=?',user.id);
  const state=row?JSON.parse(row.state):battle(0);
  const revision=row?.rev??0;
  const result=async (state,rev)=>reply({...view(state,rev),
    ...(state.status==='finished'?{balance:await balance(user.id)}:{})});
  if (data.op==='view') return await result(state,revision);
  if (data.op!=='act' || !Number.isSafeInteger(data.rev)) return reply({error:'action'},400);
  if (data.rev!==revision) return reply({error:'conflict'},409);
  if (!actions(state).includes(data.move)) return reply({error:'action'},400);
  const next=resolve(state,data.move);
  const saved=row?await one(
    `UPDATE luna_vigilia SET state=?,rev=rev+1 WHERE profile_id=? AND rev=?
      AND EXISTS (SELECT 1 FROM profiles WHERE id=? AND session=? AND expires>?) RETURNING rev`,
    JSON.stringify(next),user.id,revision,user.id,session,now
  ):await one(
    `INSERT OR IGNORE INTO luna_vigilia(profile_id,state,rev)
      SELECT id,?,1 FROM profiles WHERE id=? AND session=? AND expires>? RETURNING rev`,
    JSON.stringify(next),user.id,session,now
  );
  return saved?await result(next,saved.rev):reply({error:'conflict'},409);
}
