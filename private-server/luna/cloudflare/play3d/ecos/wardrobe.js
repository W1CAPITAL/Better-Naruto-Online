import * as T from './lib/three.js';
import {mergeGeometries} from './lib/BufferGeometryUtils.js';

// Build in rest-pose metres. Bone.attach converts these to each rig's bind space.
const shared=new Map();
function makeKit(role){
  const hair={mensageiro:0xffc735,rival:0x192035,vigia:0xcc592a,brasa:0x37242a,trovao:0xe6eef7}[role];
  const kit=new T.Group(),back=new T.Group();
  const fabric=color=>new T.MeshStandardMaterial({color,roughness:.78,side:T.DoubleSide});
  const indigo=fabric(0x192032),steel=fabric(0xa8b4c3),ruby=fabric(0xb33139);
  function part(parent,geometry,material,x,y,z){
    const mesh=new T.Mesh(geometry,material);
    mesh.position.set(x,y,z);mesh.castShadow=true;parent.add(mesh);return mesh;
  }
  if(hair){
    // Sweep curved locks from two rings around the scalp, tapering each to a point.
    const pieces=[],light=role==='trovao',fire=role==='brasa',rival=role==='rival';
    for(let j=0;j<2;j++){
      const count=j?9:13;
      for(let k=0;k<count;k++){
        const a=k*2*Math.PI/count+j*.28,side=Math.sin(a),front=Math.cos(a);
        if((rival||fire)&&front>.15)continue;
        const r=j?.046:.078,h=j?.122:.081;
        const tilt=.85+.27*Math.sin(k*3.1+j*5.3);
        const curve=new T.QuadraticBezierCurve3(
          new T.Vector3(side*r,h,r*front-.013),
          new T.Vector3(side*r*1.5+.012,h+.044,r*front*1.34-.034),
          new T.Vector3(side*r*1.75*tilt+(light?.074:.021),h+(j?.104:.08)*tilt,
            front*r*1.77-(rival?.098:fire?.087:.042)+(light?.034:0)));
        const geo=new T.TubeGeometry(curve,5,j?.043:.033,7,false);
        const pos=geo.attributes.position;
        for(let i=0;i<pos.count;i++){
          const t=Math.floor(i/8)/5,c=curve.getPointAt(t);
          const v=new T.Vector3().fromBufferAttribute(pos,i).lerp(c,Math.pow(t,1.33));
          pos.setXYZ(i,v.x,v.y,v.z);
        }
        geo.computeVertexNormals();pieces.push(geo);
      }
    }
    part(kit,mergeGeometries(pieces),fabric(hair),0,0,0);
    for(const geo of pieces)geo.dispose();
  }
  const band=['mensageiro','rival','trovao'].includes(role);
  if(band){
    const sash=part(kit,new T.CylinderGeometry(.095,.092,.049,32,1,true),indigo,0,.079,-.005);
    sash.scale.z=1.21;
    const plate=part(kit,new T.CylinderGeometry(.098,.097,.038,17,1,true,-.77,1.54),steel,0,.08,-.004);
    plate.scale.z=1.21;
    for(const s of [-1,1]){
      part(kit,new T.SphereGeometry(.004,8,5),indigo,s*.056,.081,.095);
      const tie=part(kit,new T.PlaneGeometry(.027,.25,1,5),indigo,0,.03,-.2);
      tie.rotation.set(1.15,.08,s*.38,'ZXY');
    }
    const line=[];
    for(let i=0;i<35;i++){
      const r=.001+.00032*i;
      line.push(new T.Vector3(Math.cos(i*.26)*r,.080+Math.sin(i*.26)*r,.115));
    }
    part(kit,new T.TubeGeometry(new T.CatmullRomCurve3(line),32,.00165,5),indigo,0,0,0);
  }
  if(role==='batedora'){
    // A folded war fan carried diagonally, fixed to the thoracic joint.
    const fan=new T.Group();back.add(fan);fan.rotation.z=-.57;fan.position.set(-.19,-.04,-.128);
    const dark=fabric(0x45364b),pink=fabric(0xe2aec1);
    for(let i=-5;i<=5;i++){
      const slat=part(fan,new T.BoxGeometry(.029,.83,.025),i%2?dark:indigo,i*.016,.38,.003*i);
      slat.rotation.z=-i*.034;
    }
    for(let i=0;i<3;i++)part(fan,new T.BoxGeometry(.185-i*.038,.028,.065),i===1?pink:ruby,0,.63-i*.18,0);
    part(fan,new T.CylinderGeometry(.017,.018,.29,12),indigo,0,-.131,0);
  }
  if(role==='nascente'){
    const scroll=part(back,new T.CylinderGeometry(.065,.065,.44,20),fabric(0xe6ceb5),0,.035,-.145);
    scroll.rotation.z=Math.PI/2;
    for(const x of [-.166,.166])part(scroll,new T.CylinderGeometry(.068,.068,.052,20),indigo,0,x,0);
  }
  if(role==='rival'||role==='brasa'||role==='mensageiro'){
    const badge=part(back,new T.CircleGeometry(.068,30),ruby,0,.165,-.093);
    badge.rotation.y=Math.PI;
    if(role==='rival'){
      part(badge,new T.CircleGeometry(.068,30,Math.PI,Math.PI),steel,0,0,.002);
      part(badge,new T.PlaneGeometry(.018,.056),steel,0,-.077,.002);
    }else{
      const points=Array.from({length:46},(_,i)=>new T.Vector3(.00125*i*Math.cos(i*.24),.00125*i*Math.sin(i*.24),.004));
      part(badge,new T.TubeGeometry(new T.CatmullRomCurve3(points),46,.004,5),indigo,0,0,0);
    }
  }
  return {Head:kit,Spine2:back};
}
export function dress(model,role){
  if(!shared.has(role))shared.set(role,makeKit(role));
  for(const [name,template] of Object.entries(shared.get(role))){
    if(!template.children.length)continue;
    const bone=model.getObjectByName(name);
    if(!bone)continue;
    const item=template.clone();
    item.position.copy(model.worldToLocal(bone.getWorldPosition(new T.Vector3())));
    model.add(item);
    model.updateMatrixWorld(true);
    bone.attach(item);
  }
}
