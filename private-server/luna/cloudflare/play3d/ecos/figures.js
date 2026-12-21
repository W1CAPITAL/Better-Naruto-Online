import * as T from './lib/three.js';
import {GLTFLoader} from './lib/GLTFLoader.js';
import {clone} from './lib/SkeletonUtils.js';
import {dress} from './wardrobe.js';

const loader=new GLTFLoader();
const requests=new Map();
const definitions={
  warden:['vigia',0xffffff],mystic:['nascente',0xffffff],
  scout:['batedora',0xffffff],guide:['batedora',0xd8b991],
  ember:['brasa',0xffffff],storm:['trovao',0xffffff],
  boss:['ronin',0xffb574],echo:['ronin',0x779ca8],cadet:['vigia',0x81b69d],raider:['ronin',0xffffff]
};
const names={
  idle:'Idle',walk:'Walk',run:'Run',attack:'Sword slash',parry:'Sword block',
  dodge:'Forward roll',hurt:'Hit from front',death:'Death (fall forward)',jump:'Jump'
};
const techniques={scout:'Sword thrust',ember:'Sword combo (three cuts)',storm:'Sword thrust',
  warden:'Sword block',mystic:'Sword combo (three cuts)'};
const actions={attack:.42,parry:.35,dodge:.36,hurt:.32,death:.96,windup:.30,jump:.60,art:.55};
function source(name){
  if(!requests.has(name))requests.set(name,loader.loadAsync('./art/'+name+'.glb'));
  return requests.get(name);
}
export function prepareFigures(path,leaf){
  const files=new Set([definitions[path]?.[0],leaf?'rival':'vigia',leaf?'mensageiro':'batedora','ronin']);
  return Promise.all([...files].filter(Boolean).map(name=>source(name).catch(error=>{
    requests.delete(name);throw error;
  })));
}
export function equipFigure(actor,type,leaf){
  const def=leaf&&type==='guide'?['mensageiro',0xffffff]:leaf&&type==='cadet'?['rival',0xffffff]:definitions[type];
  if(!def)return;
  source(def[0]).then(asset=>{
    if(actor.retired)return;
    const model=clone(asset.scene);
    model.updateMatrixWorld(true);
    const box=new T.Box3().setFromObject(model);
    const height=box.max.y-box.min.y;
    if(!Number.isFinite(height)||height<.3)return;
    const scale=({batedora:1.69,nascente:1.72,brasa:1.79,trovao:1.76,mensageiro:1.66,rival:1.69}[def[0]]??1.81)/height;
    const unarmed=['mensageiro','rival','vigia','nascente','batedora','brasa'].includes(def[0]);
    model.scale.setScalar(scale);
    model.position.y=-box.min.y*scale;
    model.traverse(node=>{
      if(!node.isMesh)return;
      node.castShadow=true;
      node.frustumCulled=false; // Skinning changes the local bounds during rolls.
      const m=node.material;
      if(m?.name==='Outfit'&&def[1]!==0xffffff){
        node.material=m.clone();node.material.color.multiply(new T.Color(def[1]));
      }
      if((type==='guide'||unarmed)&&['Blade steel','Brass','Grip leather'].includes(m?.name))node.visible=false;
      if(/club patch|front patches/.test(m?.name))node.visible=false;
    });
    if(type==='raider'){
      let head=null;
      model.traverse(node=>{if(node.isBone&&/^(mixamorig)?[\s:_.]*head$/i.test(node.name))head=node;});
      if(head){
        const headPoint=model.worldToLocal(head.getWorldPosition(new T.Vector3()));
        const mask=new T.Mesh(new T.SphereGeometry(.117,14,8,0,Math.PI*2,0,Math.PI*.6),
          new T.MeshStandardMaterial({color:0xc7c2a9,roughness:.69}));
        // Place the shell relative to the animated head rather than the weapon's bounds.
        mask.scale.set(.84/scale,.93/scale,.55/scale);
        mask.rotation.x=Math.PI*.43;
        mask.position.copy(headPoint);
        mask.position.y+=.036/scale;
        mask.position.z+=.070/scale;
        model.add(mask);
        model.updateMatrixWorld(true);
        head.attach(mask);
      }
    }
    dress(model,def[0]);
    actor.body.children.forEach(node=>{node.visible=false;});
    actor.body.position.y=0;
    actor.body.rotation.z=0;
    actor.body.add(model);
    actor.figure=new Figure(model,asset.animations,type,unarmed);
  }).catch(error=>{console.warn('Modelo indisponível',def[0],error.message);});
}

class Figure {
  constructor(model,clips,type,unarmed){
    this.model=model;
    this.mixer=new T.AnimationMixer(model);
    this.current=null;this.active='';this.until=0;
    const moves=unarmed?{...names,attack:'Punch',parry:'Block (unarmed)',idle:type==='cadet'?'Fighting stance':'Idle'}:names;
    this.clips=Object.fromEntries(Object.entries(moves).map(([key,n])=>[key,clips.find(c=>c.name===n)]));
    if(this.clips.attack)this.clips.windup=T.AnimationUtils.subclip(this.clips.attack,'Preparar golpe',
      0,Math.ceil(this.clips.attack.duration*12),30);
    const art=unarmed?({scout:'Roundhouse kick',warden:'Block (unarmed)'}[type]??'Punch combo (jab, cross, hook)'):techniques[type];
    this.clips.art=clips.find(c=>c.name===art)?.clone()??this.clips.attack?.clone();
    this.play('idle');
  }
  play(mode){
    if(this.active===mode||!this.clips[mode])return;
    const next=this.mixer.clipAction(this.clips[mode]);
    next.reset().setEffectiveWeight(1).setEffectiveTimeScale(1);
    if(actions[mode]){
      next.loop=T.LoopOnce;next.clampWhenFinished=true;
      next.setEffectiveTimeScale(next.getClip().duration/actions[mode]);
    }else{
      next.loop=T.LoopRepeat;next.clampWhenFinished=false;
    }
    next.play();
    if(this.current)this.current.crossFadeTo(next,mode==='death'?.06:.13,false);
    this.current=next;this.active=mode;
  }
  trigger(mode,now){
    if(this.active==='death')return;
    this.until=now+actions[mode]*1000;
    if(this.active===mode)this.current.reset().play();
    else this.play(mode);
  }
  tick(dt,speed,now,dead,visible,wind=false){
    if(dead)this.play('death');
    else if(wind && now>=this.until)this.play('windup');
    else if(now>=this.until||this.active==='death')this.play(speed>.38?'run':speed>.055?'walk':'idle');
    if(visible)this.mixer.update(dt);
  }
}
