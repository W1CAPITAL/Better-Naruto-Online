import {createScene} from './scene.js';
import {scryptAsync} from './lib/auth/scrypt.js';

const $=id=>document.getElementById(id);
const controls={register:false,socket:null,id:null,drag:false,lastX:0,lastY:0,move:'',sent:0,
  position:null,enemies:[],training:null,locked:null};
let scene;
try{scene=createScene($('viewport'));}
catch{
  $('gateNote').textContent='O WebGL não iniciou. Ative a aceleração gráfica no navegador.';
  $('submit').disabled=true;
}
if(scene?.light)$('quality').textContent='Qualidade leve';
const input=new Set();
const title={
  warden:'Guardião',
  scout:'Batedora',
  mystic:'Místico'
};
const labels=[
  'Fale com Íria da Vigília na entrada do vale.',
  'Afaste três cães de cinza da trilha.',
  'Toque o sino no arco das ruínas.',
  'Derrote o Zelador do Arco junto dos seus ecos.',
  'O caminho está livre. Volte até Íria.'
];
const landmarks=[[6,32],[0,6],[0,-45],[0,-60],[6,32]];
const court=[10,22];
const hx=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
const unhex=s=>Uint8Array.from(s.match(/../g),v=>parseInt(v,16));

async function api(path,body){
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
  connect();
}
function connect(){
  if(controls.socket?.readyState===WebSocket.OPEN)return;
  const url=new URL('./live',location.href);
  url.protocol=location.protocol==='https:'?'wss:':'ws:';
  $('gateNote').textContent='Conectando ao Vale da Vigília…';
  scene.prepareFigures();
  const socket=new WebSocket(url);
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
      $('hero').textContent=own[1]+' · '+title[own[2]];
      $('life').style.width=(100*own[6]/own[7])+'%';
      $('lifeLabel').textContent=own[6]+' / '+own[7]+' PV';
      if($('map').open)markAtlas();
    }
    if(controls.locked!==null && !targets(18).some(e=>e[0]===controls.locked))setLock(null);
    $('online').textContent=data.players.length+' online';
    if(data.your){
      const p=data.your;
      $('vigor').style.width=(100*p.vigor/p.maxVigor)+'%';
      $('vigorLabel').textContent=p.vigor+' / '+p.maxVigor+' vigor';
      const training=p.quest===0&&p.training;
      $('objective').textContent=training?'Prova do Cedro. Enfrente Téo no pátio da vila.':
        labels[p.quest]+(p.quest===1?' '+p.marks+'/3':'');
      if($('map').open)$('mapGoal').textContent=$('objective').textContent;
      if(own){
        const [x,z]=training?court:landmarks[p.quest],distance=Math.hypot(x-own[3],z-own[4]);
        const direction=z<own[4]-4?'norte':z>own[4]+4?'sul':x>own[3]?'leste':'oeste';
        $('direction').textContent=distance<4?'Objetivo próximo':Math.round(distance)+' m ao '+direction;
        let prompt='';
        for(const [px,pz,name] of [[6,32,'Falar com Íria'],[-12,28,'Descansar no santuário'],[0,-45,'Tocar o sino']]){
          if(Math.hypot(px-own[3],pz-own[4])<3.6)prompt='E · '+name;
        }
        const trainee=training&&data.enemies.find(e=>e[0]===p.training&&Math.hypot(e[2]-own[3],e[3]-own[4])<6);
        if(trainee)prompt=trainee[8]?'Guarda aberta. Contra-ataque.':trainee[7]?'Téo prepara um golpe. Q para aparar.':'Téo · '+trainee[5]+'/'+trainee[6]+' PV';
        $('prompt').textContent=own[6]===0?'Retornando ao santuário…':prompt;
      }
      if(p.notice)notice(p.notice);
    }
    const boss=data.enemies.find(e=>e[1]==='warden'&&e[5]>0&&own&&Math.hypot(e[2]-own[3],e[3]-own[4])<24);
    $('boss').hidden=!boss;
    if(boss){
      $('bossLife').style.width=(100*boss[5]/boss[6])+'%';
      $('tell').textContent=boss[8]?'Guarda aberta':boss[7]?'O Zelador prepara um golpe':'';
    }
  };
  socket.onclose=()=>{
    if($('map').open)$('map').close();
    setLock(null);controls.position=null;controls.enemies=[];controls.training=null;
    controls.socket=null;controls.id=null;input.clear();
    $('hud').hidden=true;$('gate').hidden=false;$('login').hidden=false;
    $('gateNote').textContent='A conexão terminou. Entre para voltar ao último posto.';
  };
}
let noticeTimer;
function notice(message){
  $('notice').textContent=message;
  clearTimeout(noticeTimer);
  noticeTimer=setTimeout(()=>{$('notice').textContent='';},5500);
}
if(scene)enter().catch(()=>{});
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
  if(now-controls.sent<82)return;
  controls.sent=now;
  controls.socket.send(JSON.stringify({x:x/l,z:z/l,move:controls.move,target:controls.locked}));
  controls.move='';
}
function markAtlas(){
  if(!controls.position)return;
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
  if(e.code==='KeyM'){e.preventDefault();if(!e.repeat)toggleMap();return;}
  if($('map').open||e.target.tagName==='BUTTON')return;
  if(e.code==='KeyR'){e.preventDefault();if(!e.repeat)toggleLock();return;}
  const button={Space:'dodge',KeyQ:'parry',KeyE:'use',KeyF:'attack'}[e.code];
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
$('logout').onclick=async ()=>{
  try{await api('./api/logout',{});}catch(error){notice(error.message);return;}
  controls.socket?.close();
};
