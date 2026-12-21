import {createScene} from './scene.js';
import {scryptAsync} from './lib/auth/scrypt.js';
import {paths} from './disciplines.js';
import {guide,court,shrine,bell,waymarks} from './vale.js';

const $=id=>document.getElementById(id);
const solo=location.hostname==='solo.luna.invalid'||(location.hostname==='localhost'&&location.pathname.startsWith('/play3d/'));
const local=solo?await import('/solo.js'):null;
let region=null;
if(solo){
  $('login').hidden=true;
  $('gateNote').textContent='Abrindo o mapa local…';
  try{region=await local.loadRegion();}
  catch(error){$('gateNote').textContent='Não foi possível abrir a aldeia. '+error.message;throw error;}
}
const controls={register:false,socket:null,id:null,drag:false,lastX:0,lastY:0,move:'',sent:0,
  position:null,enemies:[],training:null,locked:null,style:null,lastAction:0};
let scene;
try{scene=createScene($('viewport'),region);}
catch{
  $('gateNote').textContent='O WebGL não iniciou. Ative a aceleração gráfica no navegador.';
  $('submit').disabled=true;
}
if(scene?.light)$('quality').textContent='Qualidade leve';
const input=new Set();
const labels=region?[
  'Fale com Naruto na rua da Academia.','Expulse os mascarados da aldeia.',
  'Toque o sino junto à muralha.','Recupere o pergaminho do ladrão.','Devolva o pergaminho a Naruto.'
]:[
  'Fale com Íria da Vigília na entrada do vale.',
  'Afaste três invasores mascarados da trilha.',
  'Toque o sino no arco das ruínas.',
  'Derrote o Zelador do Arco junto dos seus ecos.',
  'O caminho está livre. Volte até Íria.'
];
const steps=region?['A formatura','O mensageiro','Três selos','O ladrão de nomes','De volta à Academia']:
  ['Apresentação','Patrulha dos Juncos','Sino do Arco','O Zelador','Entrega a Íria'];
const landmarks=[guide,region?.patrol??{x:0,z:6},bell,region?.boss??{x:0,z:-60},guide];
const enemyNames={warden:'Zelador do Arco',echo:'Eco do Zelador',raider:'Invasor dos Juncos',cadet:'Téo · Prova do Cedro'};
if(region)Object.assign(enemyNames,{warden:'Ladrão de nomes',echo:'Eco do ladrão',raider:'Mascarado da Muralha',cadet:'Sasuke Uchiha'});
const hx=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
const unhex=s=>Uint8Array.from(s.match(/../g),v=>parseInt(v,16));

async function api(path,body){
  if(solo)return local.api(path,body);
  const op=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
  const response=await fetch(path,op);
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||'O S1 não respondeu.');
  return data;
}
async function enter(){
  const me=await api('./api/me');
  $('login').hidden=true;
  if(!me.path){
    $('origin').hidden=false;
    $('gateNote').textContent=me.name;
    return;
  }
  $('origin').hidden=true;
  $('gateNote').textContent='Preparando personagens e animações…';
  await scene.prepareFigures(me.path);
  connect();
}
function connect(){
  if(controls.socket?.readyState===WebSocket.OPEN)return;
  const url=new URL('./live',location.href);
  url.protocol=location.protocol==='https:'?'wss:':'ws:';
  $('gateNote').textContent=region?'Entrando na aldeia…':'Conectando ao Vale da Vigília…';
  const socket=solo?local.start(region):new WebSocket(url);
  controls.socket=socket;
  socket.onmessage=event=>{
    const data=JSON.parse(event.data);
    if(data.welcome){
      controls.id=data.welcome;
      $('gate').hidden=true;
      $('hud').hidden=false;
    }
    if(!controls.id)return;
    scene.data(data,controls.id);
    const own=data.players.find(p=>p[0]===controls.id);
    controls.enemies=data.enemies;
    if(data.your)controls.training=data.your.training;
    if(own){
      controls.position=own;
      $('hero').textContent=region?.names[own[2]]??own[1]+' · '+paths[own[2]]?.title;
      if(region?.portraits[own[2]]&&$('status').dataset.path!==own[2]){
        $('status').dataset.path=own[2];
        $('status').style.setProperty('--portrait','url('+region.portraits[own[2]]+')');
      }
      $('life').style.width=(100*own[6]/own[7])+'%';
      $('lifeLabel').textContent=own[6]+' / '+own[7]+' PV';
      if($('map').open)markAtlas();
    }
    if(controls.locked!==null && !targets(18).some(e=>e[0]===controls.locked))setLock(null);
    $('online').textContent=solo?'Solo':data.players.length+' online';
    if(data.your){
      const p=data.your;
      $('vigor').style.width=(100*p.vigor/p.maxVigor)+'%';
      $('vigorLabel').textContent=p.vigor+' / '+p.maxVigor+' vigor';
      const training=p.quest===0&&p.training;
      const seal=region?.sealsRequired&&p.quest===2&&waymarks.find((mark,i)=>!(p.survey&(1<<i)));
      $('questStage').textContent=p.completed?'Missão entregue':training?(region?'Duelo com Sasuke':'Prova do Cedro'):steps[p.quest];
      $('objective').textContent=p.completed?'Insígnia · +12 de vida máxima':seal?'Use E na lanterna · '+seal.label:
        training?(region?'Enfrente Sasuke. Trave o alvo com R.':'Prova do Cedro. Enfrente Téo no pátio da vila.'):
        labels[p.quest]+(p.quest===1?' '+p.marks+'/3':'');
      const surveyed=waymarks.filter((_,i)=>p.survey&(1<<i)).length;
      $('survey').hidden=p.quest<1;
      $('survey').textContent=(region?'Selos da Folha':'Trilha dos Marcos')+(surveyed===3?' · +8 vigor':' · '+surveyed+'/3');
      for(const [i,entry] of [...$('journal').children].entries()){
        entry.classList.toggle('done',p.completed||i<p.quest);
        entry.classList.toggle('active',!p.completed&&i===p.quest);
      }
      $('art').textContent=own?paths[own[2]]?.art??'Técnica':'Técnica';
      if(p.artWait>0)$('art').textContent+=' · '+Math.ceil(p.artWait/1000)+' s';
      const foe=training?data.enemies.find(e=>e[0]===p.training):
        p.quest===3?data.enemies.find(e=>e[1]==='warden'&&e[5]):
        p.quest===1?data.enemies.filter(e=>e[1]==='raider'&&e[5]).sort((a,b)=>enemyDistance(a)-enemyDistance(b))[0]:null;
      const point=foe?{x:foe[2],z:foe[3]}:seal|| (training?court:landmarks[p.quest]);
      scene.objective(p.completed?null:point);
      if($('map').open)$('mapGoal').textContent=$('objective').textContent;
      if(own){
        const {x,z}=point,distance=Math.hypot(x-own[3],z-own[4]);
        const direction=Math.abs(z-own[4])>Math.abs(x-own[3])?(z<own[4]?'norte':'sul'):x>own[3]?'leste':'oeste';
        $('direction').textContent=p.completed?'':distance<4?'Objetivo próximo':Math.round(distance)+' m ao '+direction;
        $('changeStyle').hidden=!(p.checkpoint&&Math.hypot(shrine.x-own[3],shrine.z-own[4])<3);
        let prompt='';
        for(const [point,label,reach] of [[guide,region?'Falar com Naruto':'Falar com Íria',3.6],[shrine,'Descansar no santuário',3],[bell,'Tocar o sino',4.2]]){
          if(Math.hypot(point.x-own[3],point.z-own[4])<reach)prompt='E · '+label;
        }
        if(!prompt&&p.quest>=1){
          const mark=waymarks.find(p=>Math.hypot(p.x-own[3],p.z-own[4])<2);
          if(mark)prompt='E · '+mark.label;
        }
        const trainee=training&&data.enemies.find(e=>e[0]===p.training&&Math.hypot(e[2]-own[3],e[3]-own[4])<6);
        if(trainee)prompt='';
        $('prompt').textContent=own[6]===0?'Retornando ao santuário…':prompt;
      }
      if(p.notice)notice(p.notice);
    }
    const enemy=targets(24).find(e=>e[0]===controls.locked)??targets(24).find(e=>e[1]==='warden'||e[9])??targets(5).sort((a,b)=>enemyDistance(a)-enemyDistance(b))[0];
    $('boss').hidden=!enemy;
    if(enemy){
      $('enemyName').textContent=enemyNames[enemy[1]]??'Adversário';
      $('bossLife').style.width=(100*enemy[5]/enemy[6])+'%';
      $('tell').textContent=enemy[8]?'Guarda aberta · F para contra-atacar':enemy[9]?'Bola de Fogo · Esquive para o lado com A ou D e Espaço':enemy[7]?'Golpe a caminho · Q para aparar':'';
    }
  };
  socket.onclose=()=>{
    if($('map').open)$('map').close();
    if($('styles').open)$('styles').close();
    setLock(null);controls.position=null;controls.enemies=[];controls.training=null;
    scene.objective(null);
    controls.socket=null;controls.id=null;input.clear();
    $('hud').hidden=true;$('gate').hidden=false;$('login').hidden=false;
    $('gateNote').textContent='A conexão terminou. Entre para voltar ao último posto.';
  };
}
let noticeTimer;
function notice(message){
  $('notice').textContent=message;
  const portrait=message.startsWith('Naruto ·')?region?.portraits.guide:message.startsWith('Sasuke ·')?region?.portraits.cadet:null;
  $('notice').classList.toggle('speaker',Boolean(portrait));
  if(portrait)$('notice').style.setProperty('--portrait','url('+portrait+')');
  clearTimeout(noticeTimer);
  noticeTimer=setTimeout(()=>{$('notice').textContent='';},5500);
}
if(solo){
  local.menu(region);
  document.documentElement.dataset.solo='ready';
}
if(scene)enter().catch(error=>{if(solo)$('gateNote').textContent=error.message;});
$('switch').onclick=()=>{
  controls.register=!controls.register;
  $('nameLabel').hidden=!controls.register;$('heroName').required=controls.register;
  $('submit').textContent=controls.register?'Criar personagem':'Entrar no vale';
  $('switch').textContent=controls.register?'Já tenho conta':'Criar conta';
  $('pass').autocomplete=controls.register?'new-password':'current-password';
};
$('login').onsubmit=async event=>{
  event.preventDefault();
  if(!scene)return;
  const login=$('user').value.toLowerCase().trim();
  if(!/^[a-z0-9_]{3,24}$/.test(login)){$('gateNote').textContent='Usuário com 3 a 24 letras sem acentos, números ou _.';return;}
  $('submit').disabled=true;
  $('gateNote').textContent='Conferindo a conta do S1…';
  try{
    const registering=controls.register;
    const salt=registering?hx(crypto.getRandomValues(new Uint8Array(16))):(await api('/v1/salt',{login})).salt;
    if(!/^[a-f0-9]{32}$/.test(salt))throw new Error('Sal do S1 inválido.');
    const key=await scryptAsync($('pass').value,unhex(salt),{N:131072,r:8,p:1,dkLen:64,maxmem:256*1024*1024,asyncTick:16});
    await api('./api/auth',{login,salt,secret:hx(key.slice(0,32)),register:registering,name:$('heroName').value.trim()});
    key.fill(0);$('pass').value='';
    await enter();
  }catch(error){$('gateNote').textContent=error.message;}
  finally{$('submit').disabled=false;}
};
for(const b of document.querySelectorAll('[data-path]'))b.onclick=async ()=>{
  const buttons=document.querySelectorAll('[data-path]');buttons.forEach(b=>{b.disabled=true;});
  try{await api('./api/hero',{path:b.dataset.path});await enter();}
  catch(error){$('gateNote').textContent=error.message;}
  finally{buttons.forEach(b=>{b.disabled=false;});}
};
function send(){
  if(!scene || controls.socket?.readyState!==WebSocket.OPEN || !controls.id)return;
  const sides=Number(input.has('KeyD')||input.has('ArrowRight'))-Number(input.has('KeyA')||input.has('ArrowLeft'));
  const forward=Number(input.has('KeyW')||input.has('ArrowUp'))-Number(input.has('KeyS')||input.has('ArrowDown'));
  const [x,z]=scene.vector(sides,forward);
  const l=Math.max(1,Math.hypot(x,z));
  const now=performance.now();
  if(now-(controls.move?controls.lastAction:controls.sent)<82)return;
  if(controls.move)controls.lastAction=now;
  controls.sent=now;
  controls.socket.send(JSON.stringify({x:x/l,z:z/l,move:controls.move,target:controls.locked,style:controls.style}));
  controls.move='';controls.style=null;
}
function markAtlas(){
  if(!controls.position)return;
  if(region){
    $('atlasPlayer').hidden=true;
    $('mapGoal').textContent=$('objective').textContent+' · '+$('direction').textContent;
    return;
  }
  const x=controls.position[3],z=controls.position[4];
  $('atlasPlayer').style.left=(50+x/57*30)+'%';
  $('atlasPlayer').style.top=(7+(z+79)/128*83)+'%';
}
const enemyDistance=e=>Math.hypot(e[2]-controls.position[3],e[3]-controls.position[4]);
function targets(distance){
  if(!controls.position?.[6])return [];
  return controls.enemies.filter(e=>e[5]>0&&(e[1]!=='cadet'||e[0]===controls.training)&&enemyDistance(e)<=distance);
}
function setLock(id){
  controls.locked=id;
  scene.lock(id);
  $('lockLabel').textContent=id===null?'Travar alvo':'Soltar alvo';
}
function toggleLock(){
  if(controls.locked!==null){setLock(null);return;}
  const [closest]=targets(13).sort((a,b)=>enemyDistance(a)-enemyDistance(b));
  if(closest)setLock(closest[0]);
}
function toggleMap(){
  if($('map').open){$('map').close();$('openMap').blur();return;}
  if(!controls.id)return;
  input.clear();controls.move='';controls.drag=false;
  setLock(null);
  $('mapGoal').textContent=$('objective').textContent;
  $('map').showModal();markAtlas();
}
setInterval(send,115);
function queue(move){controls.move=move;send();}
addEventListener('keydown',e=>{
  if(!controls.id || e.ctrlKey || e.metaKey || e.altKey || e.target.tagName==='INPUT')return;
  if($('styles').open)return;
  if(e.code==='KeyM'){e.preventDefault();if(!e.repeat)toggleMap();return;}
  if($('map').open||e.target.tagName==='BUTTON')return;
  if(e.code==='KeyR'){e.preventDefault();if(!e.repeat)toggleLock();return;}
  const button={Space:'dodge',KeyQ:'parry',KeyE:'use',KeyF:'attack',KeyT:'art',KeyV:'jump'}[e.code];
  if(button){e.preventDefault();if(!e.repeat)queue(button);return;}
  if(/^(Key[WASD]|Arrow(Up|Down|Left|Right))$/.test(e.code)){
    e.preventDefault();input.add(e.code);
  }
});
addEventListener('keyup',e=>input.delete(e.code));
addEventListener('blur',()=>{input.clear();controls.drag=false;});
$('viewport').oncontextmenu=e=>e.preventDefault();
$('viewport').onpointerdown=e=>{
  if(!controls.id)return;
  if(e.button===0)queue('attack');
  if(e.button===1){e.preventDefault();toggleLock();}
  if(e.button===2){setLock(null);controls.drag=true;controls.lastX=e.clientX;controls.lastY=e.clientY;e.target.setPointerCapture(e.pointerId);}
};
$('viewport').onpointermove=e=>{
  if(!controls.drag)return;
  scene.orient(e.clientX-controls.lastX,e.clientY-controls.lastY);
  controls.lastX=e.clientX;controls.lastY=e.clientY;
};
$('viewport').onpointerup=$('viewport').onpointercancel=()=>{controls.drag=false;};
$('viewport').onwheel=e=>{if(controls.id){e.preventDefault();scene.zoom(e.deltaY);}};
$('quality').onclick=()=>{
  $('quality').textContent=scene.quality()?'Qualidade equilibrada':'Qualidade leve';
  $('quality').blur();
};
$('openMap').onclick=toggleMap;
$('closeMap').onclick=toggleMap;
$('changeStyle').onclick=()=>{
  if($('changeStyle').hidden||!controls.id)return;
  input.clear();setLock(null);controls.drag=false;
  $('styleChoices').replaceChildren(...Object.entries(paths).map(([key,path])=>{
    const button=document.createElement('button');
    button.type='button';button.textContent=(region?.names[key]??path.title)+' · '+path.art;
    if(key===controls.position?.[2])button.setAttribute('aria-current','true');
    button.onclick=()=>{
      $('styles').close();
      $('changeStyle').blur();
      controls.style=key;queue('style');
    };
    return button;
  }));
  $('styles').showModal();
};
$('logout').onclick=async ()=>{
  if(solo){location.reload();return;}
  try{await api('./api/logout',{});}catch(error){notice(error.message);return;}
  controls.socket?.close();
};
