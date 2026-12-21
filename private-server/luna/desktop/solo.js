import {EcosSimulation,playerInput} from './ecos-world.mjs';
import {paths} from './play3d/ecos/disciplines.js';
import {setLandscape} from './play3d/ecos/vale.js';

const village=location.search==='?village';
const key=village?'luna.folha.1':'luna.vale.1';
let hero;
try{hero=JSON.parse(localStorage.getItem(key));}catch{}
if(!hero||!Object.hasOwn(paths,hero.path))hero=null;
const get=id=>document.getElementById(id);

export async function loadRegion(){
  if(!village)return null;
  const {buildVillage}=await import('./village.js');
  const region=await buildVillage();
  setLandscape(region);
  return region;
}
export function menu(region){
  const locationName=region?'Vila da Folha':'Vale da Vigília';
  get('gate').querySelector('.stamp').textContent='LUNA · AVENTURA OFFLINE';
  get('gate').querySelector('.lede').textContent=locationName+' · Seu progresso fica neste computador.';
  get('status').querySelector('.stamp').replaceChildren(document.createTextNode(locationName+' '),get('online'));
  get('logout').textContent='Reabrir';
  if(region){
    document.body.classList.add('leaf');
    get('gate').querySelector('h1').textContent='Vila da Folha';
    get('gate').querySelector('.lede').textContent='País do Fogo   /   Capítulo 01';
    get('origin').querySelector('p').textContent='Escolha seu ninja';
    get('stylesTitle').textContent='Ninjas da Folha';
    get('changeStyle').textContent='Trocar ninja';
    get('closeMap').firstChild.textContent='Voltar à aldeia ';
    for(const button of get('origin').querySelectorAll('[data-path]')){
      const key=button.dataset.path;
      const path=paths[key];
      button.querySelector('b').textContent=region.names[key];
      button.style.setProperty('--accent','#'+path.color.toString(16).padStart(6,'0'));
      const portrait=document.createElement('i');
      if(region.portraits[key])portrait.style.backgroundImage='url('+region.portraits[key]+')';
      else portrait.textContent=({warden:'土',ember:'火',mystic:'水',scout:'風',storm:'雷'})[key];
      const title=document.createElement('strong');
      title.textContent=path.art;
      button.prepend(portrait);
      button.querySelector('b').after(title);
    }
    get('mapTitle').textContent='País do Fogo';
    const img=get('atlas').querySelector('img');
    img.alt='Atlas do mundo ninja';
    img.onerror=()=>{get('atlas').hidden=true;get('map').style.gridTemplateColumns='1fr';};
    img.src='/village/atlas.png';
    for(const label of get('atlas').querySelectorAll('.label,.north'))label.hidden=true;
    document.querySelector('.mapSidebar dl').textContent='Vila da Folha · siga o marcador dourado da sua missão na vila. O atlas é uma referência regional.';
    document.querySelector('.mapSidebar .stamp').textContent='ATLAS DA ALDEIA';
    get('quest').querySelector('h2').textContent='O pergaminho dos formandos';
    const entries=['Treinar com Sasuke','Proteger a rua dos mascarados','Romper os três selos e tocar o sino','Vencer o ladrão e seus ecos','Devolver o pergaminho a Naruto'];
    [...get('journal').children].forEach((li,i)=>{li.textContent=entries[i]});
  }
}
export async function api(route,body){
  if(route==='./api/me')return {path:hero?.path,name:village?'Aventura offline   ·   O progresso é salvo neste computador.':'Viajante · aventura offline'};
  if(route==='./api/hero'&&!hero&&Object.hasOwn(paths,body.path)){
    hero={path:body.path,quest:0,marks:0,checkpoint:0,survey:0,completed:0};
    localStorage.setItem(key,JSON.stringify(hero));
    return {ok:true};
  }
  throw Error('Opção indisponível no modo solo.');
}
export function start(region){
  const game=new EcosSimulation(region);
  const p=game.join(1,'Viajante',hero);
  hero.quest=p.quest;
  const socket={readyState:1,send(payload){
    const input=playerInput(payload);
    if(input)game.act(1,input,performance.now());
  }};
  function emit(welcome){
    const now=performance.now();
    game.step(now);
    if(game.changed.delete(1)){
      const {path,quest,marks,checkpoint,survey,completed}=p;
      hero={path,quest,marks,checkpoint,survey,completed};
      try{localStorage.setItem(key,JSON.stringify(hero));}
      catch{p.notice='Não foi possível salvar. Verifique o espaço livre.';}
    }
    const snapshot={...game.snapshot(now),your:{...hero,training:game.training(1)?.id??null,
      vigor:Math.round(p.vigor),maxVigor:paths[p.path].vigor+(p.survey===7?8:0),
      artWait:Math.max(0,p.artReady-now),notice:p.notice}};
    if(welcome){snapshot.welcome=1;snapshot.path=p.path;}
    p.notice='';
    socket.onmessage({data:JSON.stringify(snapshot)});
  }
  queueMicrotask(()=>emit(true));
  const interval=setInterval(()=>{if(!document.hidden)emit(false);},50);
  socket.close=()=>{clearInterval(interval);socket.readyState=3;socket.onclose();};
  return socket;
}
