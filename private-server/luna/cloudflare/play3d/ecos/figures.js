import * as T from './lib/three.js';
import {GLTFLoader} from './lib/GLTFLoader.js';
import {clone} from './lib/SkeletonUtils.js';

const loader=new GLTFLoader();
const requests=new Map();
const definitions={
  warden:['vigia',0xffffff],mystic:['vigia',0x77ad99],
  scout:['batedora',0xffffff],guide:['batedora',0xd8b991],
  boss:['vigia',0xe79355],echo:['vigia',0xbd8a72],cadet:['vigia',0x81b69d]
};
const names={
  idle:'Idle',walk:'Walk',run:'Run',attack:'Sword slash',parry:'Sword block',
  dodge:'Forward roll',hurt:'Hit from front',death:'Death (fall forward)'
};
const actions={attack:.42,parry:.35,dodge:.36,hurt:.32,death:.96,windup:.30};
function source(name){
  if(!requests.has(name))requests.set(name,loader.loadAsync('./art/'+name+'.glb'));
  return requests.get(name);
}
export function prepareFigures(){
  for(const name of ['vigia','batedora'])source(name).catch(()=>{});
}
export function equipFigure(actor,type){
  const def=definitions[type];
  if(!def)return;
  source(def[0]).then(asset=>{
    if(actor.retired)return;
    const model=clone(asset.scene);
    model.updateMatrixWorld(true);
    const box=new T.Box3().setFromObject(model);
    const height=box.max.y-box.min.y;
    if(!Number.isFinite(height)||height<.3)return;
    const scale=(type==='scout'||type==='guide'?1.69:1.81)/height;
    model.scale.setScalar(scale);
    model.position.y=-box.min.y*scale;
    model.traverse(node=>{
      if(!node.isMesh)return;
      node.frustumCulled=false; // Skinning changes the local bounds during rolls.
      const m=node.material;
      if(m?.name==='Outfit'&&def[1]!==0xffffff){
        node.material=m.clone();node.material.color.multiply(new T.Color(def[1]));
      }
      if(type==='guide' && ['Blade steel','Brass','Grip leather'].includes(m?.name))node.visible=false;
    });
    actor.body.children.forEach(node=>{node.visible=false;});
    actor.body.position.y=0;
    actor.body.rotation.z=0;
    actor.body.add(model);
    actor.figure=new Figure(model,asset.animations);
  }).catch(()=>{ /* Keep the procedural rig if the connection loses the model. */ });
}

class Figure {
  constructor(model,clips){
    this.model=model;
    this.mixer=new T.AnimationMixer(model);
    this.current=null;this.active='';this.until=0;
    this.clips=Object.fromEntries(Object.entries(names).map(([key,n])=>[key,clips.find(c=>c.name===n)]));
    if(this.clips.attack)this.clips.windup=T.AnimationUtils.subclip(this.clips.attack,'Preparar golpe',
      0,Math.ceil(this.clips.attack.duration*12),30);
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
    this.play(mode);
  }
  tick(dt,speed,now,dead,visible,wind=false){
    if(dead)this.play('death');
    else if(wind && now>=this.until)this.play('windup');
    else if(now>=this.until||this.active==='death')this.play(speed>.38?'run':speed>.055?'walk':'idle');
    if(visible)this.mixer.update(dt);
  }
}
