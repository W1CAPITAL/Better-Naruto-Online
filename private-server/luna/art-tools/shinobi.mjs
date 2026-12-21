import {spawnSync} from 'node:child_process';
import {mkdirSync,writeFileSync,existsSync} from 'node:fs';
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,prune,resample,simplify,weld} from '@gltf-transform/functions';
import {MeshoptSimplifier} from 'meshoptimizer';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
await MeshoptSimplifier.ready;
const cast={
 mensageiro:[1,2031,'short03','#ffcf4b','techwear_jacket','#ff7827','cargo_pants','#fe862c','utility_belt neck_scarf','#e9e3dc'],
 rival:[1,7014,'bob01','#17203a','fatigue_shirt','#1a2248','cargo_shorts','#e1ddcf','utility_belt arm_wraps neck_scarf','#252d55'],
 brasa:[1,84623,'bob02','#392923','uniform_shirt_long','#4a3730','cargo_pants','#322834','waist_sash arm_guards','#692b24','biker_vest','#f18334'],
 trovao:[1,18934,'short04','#faf6ff','techwear_jacket','#44395b','techwear_pants','#22233c','utility_belt neck_scarf arm_wraps','#36293e'],
 vigia:[1,54723,'short03','#d57640','tank_top','#2a2633','cargo_pants','#2d2434','waist_sash arm_guards neck_scarf','#ac233e','biker_vest','#eee6d6'],
 batedora:[0,28741,'ponytail01','#f9c64f','long_tunic','#e65c77','techwear_pants','#2d1e33','waist_sash arm_cuffs neck_scarf','#9b1640'],
 nascente:[0,58931,'ponytail01','#9ad9ed','tunic','#504b77','cargo_pants','#453956','waist_sash arm_wraps','#faf4dc'],
 ronin:[1,74671,'short01','#181827','techwear_jacket','#384a57','techwear_pants','#272432','crossed_straps utility_belt arm_wraps face_mask','#232432']
};
const dir='shinobi';mkdirSync(dir,{recursive:true});mkdirSync(dir+'/ready',{recursive:true});
for(const [name,[gender,seed,hair,hairTint,top,body,bottom,legs,addons,trim,jacket='none',vest]] of Object.entries(cast)){
 const accessories=addons.split(' ');
 const styles={[top]:{color:body},[bottom]:{color:legs}};
 if(vest)styles[jacket]={color:vest};
 for(const id of accessories)styles[id]={color:['neck_scarf','waist_sash'].includes(id)?trim:id==='arm_wraps'?'#e9e1d4':'#282634'};
 const params={name,gender,seed,ageYears:name==='ronin'?37:22,asian:1,caucasian:0,african:0,muscle:name==='vigia'?.89:.52,weight:name==='vigia'?.61:.42,
 hair,hairTint,top,bottom,outfit:'none',jacket,shoes:'combat_boots',accessories,garmentStyles:styles,teeth:'none',tongue:false};
 const file=dir+'/'+name;
 writeFileSync(file+'.json',JSON.stringify({kind:'ara-character',version:1,params},null,2));
 if(!existsSync(file+'.glb')){
 const r=spawnSync(process.execPath,['node_modules/ara3d/dist/cli.js','export','--params',file+'.json','--out',dir,'--detail','medium','--weapon','sword','--animations','idle,walk,run,sword_slash,sword_block,roll_forward,hit_front,death_forward,jump,sword_thrust,sword_combo,punch,kick_roundhouse,punch_combo,fight_idle,block'],{stdio:'inherit'});
 if(r.status!==0)throw Error('Export failed: '+name);}
 const doc=await io.read(file+'.glb');
 await doc.transform(dedup(),weld(),resample(),simplify({simplifier:MeshoptSimplifier,ratio:.76,error:.001,lockBorder:true}),prune());
 console.log(name,doc.getRoot().listMeshes().flatMap(m=>m.listPrimitives().map(p=>p.getMaterial().getName())),doc.getRoot().listAnimations().map(a=>a.getName()));
 await io.write(file+'-mesh.glb',doc);
 const encode=spawnSync(process.execPath,['pack.mjs',name],{stdio:'inherit'}); if(encode.status!==0)throw Error('Encoding failed: '+name);
}
