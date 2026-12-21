import * as T from './lib/three.js';
import {mergeGeometries} from './lib/BufferGeometryUtils.js';
import {equipFigure,prepareFigures} from './figures.js';

const riverX=z=>-38+Math.sin(z*.075)*4.4+Math.cos(z*.036)*2.1;
const inCourt=(x,z)=>x>3.3&&x<17&&z>15.4&&z<28;
const terrain=(x,z)=>{
  const trail=Math.exp(-((x-1.7*Math.sin(z*.13))**2)/30);
  const hills=Math.sin(x*.17+z*.09)*1.35+Math.cos(z*.12-x*.045)*1.05+Math.sin(x*.49)*.19;
  const ridge=Math.min(7,Math.max(0,(Math.abs(x)-30)*.27))*(.74+.26*Math.sin(z*.095));
  const creek=Math.exp(-((x-riverX(z))**2)/9);
  const court=1-T.MathUtils.smoothstep(Math.max(Math.abs(x-10.2)/7.1,Math.abs(z-21.9)/6.5),1,1.46);
  const land=hills*(1-.8*trail)*Math.min(1,Math.hypot(x,z+53)/15)+ridge-creek*1.65;
  return land*(1-court)+2.04*court;
};
const palette={warden:0x749ab4,scout:0xa28662,mystic:0x7f9690,hound:0x3f444d,echo:0xc06d51};
const stone=new T.MeshStandardMaterial({color:0x665f57,roughness:1,flatShading:true});
const brass=new T.MeshStandardMaterial({color:0xb17445,roughness:.73,flatShading:true});
const shade=new T.MeshStandardMaterial({color:0x2a3135,roughness:1,flatShading:true});
const trail=new T.Color('#cbb18f'),moss=new T.Color('#b2bd94'),dark=new T.Color('#727f65');
const block=new T.BoxGeometry(1,1,1),ball=new T.IcosahedronGeometry(1,1);
const joint=new T.CapsuleGeometry(.5,1,3,7);
const angleMix=(a,b,f)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*f;
function part(parent,g,mat,x,y,z,sx,sy,sz){
  const mesh=new T.Mesh(g,mat);
  mesh.position.set(x,y,z);mesh.scale.set(sx,sy,sz);
  parent.add(mesh);
  return mesh;
}
const onGround=(root,x,z)=>root.position.set(x,terrain(x,z),z);
const random=(seed)=>()=>((seed=Math.imul(1664525,seed)+1013904223|0)>>>0)/4294967296;

export function createScene(canvas){
  const renderer=new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance'});
  const gl=renderer.getContext(),details=gl.getExtension('WEBGL_debug_renderer_info');
  const software=Boolean(details && /swiftshader|llvmpipe|software/i.test(gl.getParameter(details.UNMASKED_RENDERER_WEBGL)));
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.24;
  const scene=new T.Scene(),world=new T.Group();
  const structures=new T.Group();
  scene.add(world);
  world.add(structures);
  scene.fog=new T.FogExp2(0x9ba9a8,.0105);
  const camera=new T.PerspectiveCamera(56,1,.06,215);
  const sun=new T.DirectionalLight(0xffd3a0,2.6);
  sun.position.set(-22,24,-33);
  scene.add(sun,new T.HemisphereLight(0xc4dcea,0x74664e,1.6));
  const sky=new T.Mesh(new T.SphereGeometry(165,32,18),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,
    uniforms:{zenith:{value:new T.Color('#38556b')},horizon:{value:new T.Color('#c6aa8d')},lightDir:{value:new T.Vector3(-.42,.245,-.77).normalize()}},
    vertexShader:'varying vec3 direction; void main(){direction=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader:`uniform vec3 zenith;uniform vec3 horizon;uniform vec3 lightDir;varying vec3 direction;
      void main(){vec3 n=normalize(direction);float h=max(0.0,n.y);float l=max(0.0,dot(n,lightDir));
      vec3 sky=mix(horizon,zenith,pow(h,.65))+vec3(1.,.46,.16)*pow(l,16.)*.43;
      sky+=vec3(1.,.81,.5)*smoothstep(.9976,.9991,l)*1.8;
      gl_FragColor=vec4(sky,1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }`
  }));
  sky.renderOrder=-5;scene.add(sky);
  const ground=new T.PlaneGeometry(164,190,108,128).rotateX(-Math.PI/2);
  ground.translate(0,0,-15);
  const positions=ground.attributes.position,colors=new Float32Array(positions.count*3),roads=new Float32Array(positions.count),color=new T.Color();
  for(let i=0;i<positions.count;i++){
    const x=positions.getX(i),z=positions.getZ(i),y=terrain(x,z);
    positions.setY(i,y);
    const road=Math.exp(-((x-1.7*Math.sin(z*.13))**2)/16);
    roads[i]=road;
    color.copy(dark).lerp(moss,.5+.25*Math.sin(x*1.9+z*.25)+.19*Math.sin(z*.41)).lerp(trail,Math.min(1,road));
    if(z<-42 && z>-68 && Math.abs(x)<12)color.lerp(stone.color,.55);
    color.toArray(colors,i*3);
  }
  ground.setAttribute('color',new T.BufferAttribute(colors,3));
  ground.setAttribute('roadBlend',new T.BufferAttribute(roads,1));ground.computeVertexNormals();
  const earth=new T.TextureLoader().load('./art/mata-difusa.webp');
  earth.colorSpace=T.SRGBColorSpace;earth.wrapS=earth.wrapT=T.RepeatWrapping;earth.repeat.set(32,37);
  earth.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());
  const soil=new T.MeshStandardMaterial({map:earth,vertexColors:true,roughness:1});
  soil.onBeforeCompile=shader=>{
    shader.vertexShader='attribute float roadBlend; varying float road;\n'+shader.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\n road=roadBlend;');
    shader.fragmentShader='varying float road;\n'+shader.fragmentShader
      .replace('#include <map_fragment>',`
        #ifdef USE_MAP
          vec4 groundColor=texture2D(map,vMapUv);
          float rock=dot(groundColor.rgb,vec3(.3,.55,.15));
          vec3 mud=vec3(.42,.29,.16)*(rock*.94+.64);
          diffuseColor*=vec4(mix(groundColor.rgb,mud,smoothstep(.40,.90,road)),groundColor.a);
        #endif
      `);
  };
  world.add(new T.Mesh(ground,soil));
  const r=random(1122);
  const dummy=new T.Object3D(),instanceColor=new T.Color();
  function scattered(list,geo,options={}) {
    const mesh=new T.InstancedMesh(geo,new T.MeshStandardMaterial({roughness:1,flatShading:true,...options}),list.length);
    list.forEach(([x,y,z,sx,sy,sz,angle,paint],i)=>{
      dummy.position.set(x,y,z);dummy.rotation.set(0,angle,0);dummy.scale.set(sx,sy,sz);dummy.updateMatrix();
      mesh.setMatrixAt(i,dummy.matrix);mesh.setColorAt(i,instanceColor.setHex(paint));
    });
    world.add(mesh);return mesh;
  }
  const trees=[],maples=[],trunks=[],rocks=[],grass=[],summits=[],paving=[];
  for(let i=0;i<240;i++){
    const x=(r()-.5)*143,z=(r()-.7)*144;
    if(Math.abs(x)<8 || Math.abs(x)<17 && z<-37 || inCourt(x,z))continue;
    const s=3+r()*5.5,y=terrain(x,z),a=r()*6.28;
    const autumn=i%5===0;
    trunks.push([x,y+s*.39,z,s*.036,s*.77,s*.034,a,0x544132]);
    if(autumn){
      const paints=[0x8b3e22,0xb0602f,0xb9793e,0xa04d29,0xc38b4c];
      for(let j=0;j<6;j++){
        const angle=a+j*1.05,span=j===0?0:s*.28;
        maples.push([x+Math.cos(angle)*span,y+s*(.65+.19*r()),z+Math.sin(angle)*span,s*.29,s*.19,s*.27,angle,paints[(j+i)%5]]);
      }
    }else{
      for(let j=0;j<5;j++){
        const size=s*(.25-.035*j);
        trees.push([x+Math.sin(a+j)*s*.025,y+s*(.43+.135*j),z+Math.cos(a+j)*s*.031,
          size,s*.44,size*.93,a+.66*j,[0x2f493d,0x3b5342,0x475d49,0x50664d,0x577057][j]]);
      }
    }
  }
  for(let i=0;i<45;i++){
    const a=i/45*6.28,dist=93+r()*20;
    const x=Math.sin(a)*dist,z=-18+Math.cos(a)*dist;
    summits.push([x,-12,z,8+r()*14,22+r()*28,12+r()*13,r()*6.28,i%2?0x526767:0x687470]);
  }
  for(let i=0;i<173;i++){
    const z=-74+i*.69,x=1.7*Math.sin(z*.13)+(r()-.5)*3.8;
    if(r()<.2)continue;
    paving.push([x,terrain(x,z)+.04,z,.56+r()*.82,.08+r()*.1,.45+r()*.65,r()*6.3,i%3?0x9a8d77:0x756e60]);
  }
  for(let i=0;i<360;i++){
    const x=(r()-.5)*150,z=(r()-.65)*160;
    if(Math.abs(x)<3.8||inCourt(x,z))continue;
    const s=r()>.91?2.2+r()*2.3:.2+r()*.91;
    rocks.push([x,terrain(x,z)+s*.09,z,s,s*.58,s*.9,r()*6.28,0x615e55]);
  }
  for(let i=0;i<4800;i++){
    const x=(r()-.5)*145,z=(r()-.63)*157;
    if(Math.abs(x)<2.8 || z<-43&&Math.abs(x)<12 || inCourt(x,z))continue;
    const s=.09+r()*.39;
    grass.push([x,terrain(x,z)+s*.38,z,s*.34,s,s*.27,r()*6.28,r()>.69?0xb99259:0x758149]);
  }
  scattered(trunks,new T.CylinderGeometry(.53,.75,1,6));
  scattered(trees,new T.ConeGeometry(1,1,9));
  scattered(maples,ball);
  scattered(summits,new T.IcosahedronGeometry(1,1));
  const worn=new T.IcosahedronGeometry(1,2),coords=worn.getAttribute('position');
  for(let i=0;i<coords.count;i++){
    const x=coords.getX(i),y=coords.getY(i),z=coords.getZ(i);
    const scale=.88+.12*Math.sin(5.1*x+7.2*y+8.3*z)+.1*Math.cos(3.2*x-5.3*z);
    coords.setXYZ(i,x*scale,y*scale,z*scale);
  }
  worn.computeVertexNormals();
  scattered(paving,worn,{flatShading:false});
  scattered(rocks,worn,{flatShading:false});
  const lawn=scattered(grass,new T.ConeGeometry(1,1,3));
  function tower(x,z,columns,spans){
    const root=new T.Group();onGround(root,x,z);structures.add(root);
    for(let j=0;j<columns;j++){
      const at=(j-(columns-1)*.5)*spans;
      part(root,block,stone,at,.34,0,2.2,.66,2.1);
      for(let k=0;k<5;k++)part(root,block,stone,at,.83+k*.96,0,1.55,.9,1.57);
      part(root,block,brass,at,4.99,0,1.67,.21,1.64);
      part(root,block,stone,at,5.51,0,2.3,.7,2.1);
    }
    for(let j=0;j<columns-1;j++){
      const at=(j-(columns-2)*.5)*spans;
      for(let i=0;i<9;i++){
        const theta=(i+.5)*Math.PI/9;
        const unit=part(root,block,stone,at+Math.cos(theta)*spans*.46,5.35+Math.sin(theta)*spans*.46,0,1.16,.69,1.56);
        unit.rotation.z=theta;
      }
    }
  }
  tower(0,-56,3,7.2);tower(0,-67,2,12);
  for(const [x,z] of [[-10,-50],[10,-50],[-10,-62],[10,-62]])tower(x,z,1,1);
  const timber=new T.MeshStandardMaterial({color:0x775136,roughness:1});
  const plaster=new T.MeshStandardMaterial({color:0xbea37a,roughness:.96});
  const redwood=new T.MeshStandardMaterial({color:0x8e3b29,roughness:.81});
  const slate=new T.MeshStandardMaterial({color:0x414b48,roughness:.79,flatShading:true});
  const paper=new T.MeshStandardMaterial({color:0xfbd58e,emissive:0xc77430,emissiveIntensity:.34});
  function buildHouse(x,z,size,turn){
    const root=new T.Group();
    onGround(root,x,z);root.rotation.y=turn;root.scale.setScalar(size);structures.add(root);
    part(root,block,stone,0,.16,0,6.25,.46,4.1);
    part(root,block,plaster,0,1.32,0,5.84,2.22,3.69);
    for(const xx of [-2.94,-.73,.73,2.94]){
      part(root,block,timber,xx,1.34,1.88,.16,2.39,.19);
      part(root,block,timber,xx,1.34,-1.88,.16,2.39,.19);
    }
    for(const zz of [-1.9,1.9]){
      part(root,block,timber,0,.36,zz,6.06,.19,.18);
      part(root,block,timber,0,2.39,zz,6.10,.20,.19);
    }
    part(root,block,timber,0,1.26,1.94,1.28,1.75,.13);
    for(const xx of [-1.86,1.86]){
      part(root,block,paper,xx,1.28,1.86,1.13,.81,.08);
      for(let i=-2;i<=2;i++)part(root,block,timber,xx+i*.19,1.28,1.91,.045,.87,.07);
      for(const y of [.86,1.27,1.7])part(root,block,timber,xx,y,1.91,1.18,.065,.07);
    }
    for(const side of [-1,1]){
      const panel=part(root,block,slate,0,2.95,side*1.02,6.75,.15,2.58);
      panel.rotation.x=side*.424;
      for(let i=0;i<4;i++){
        const lap=part(root,block,slate,0,3.46-i*.22,side*(.10+i*.60),6.85,.105,.10);
        lap.rotation.x=side*.424;
      }
    }
    part(root,block,redwood,0,3.55,0,6.85,.19,.19);
  }
  buildHouse(11,37,1,-.34);buildHouse(19,28,.81,-.63);
  buildHouse(-19,37,.90,.49);buildHouse(-22,24,.75,.68);
  buildHouse(20,17,1.16,-1.34);
  const courtFloor=[];
  for(let z=17;z<=27;z+=.95)for(let x=4.25;x<=16.54;x+=1.2){
    const stoneTint=[0x77756a,0x808071,0x878477,0x8e897a][Math.floor(r()*4)];
    courtFloor.push([x,terrain(x,z)+.02,z,1.18,.09,.93,(r()-.5)*.016,stoneTint]);
  }
  part(structures,block,stone,10.25,1.87,21.75,13.25,.35,10.52);
  const pavingTexture=earth.clone();
  pavingTexture.repeat.set(1,1);
  scattered(courtFloor,block,{map:pavingTexture,flatShading:false});
  const cedars=[],branches=[];
  for(const [x,z] of [[3.7,18.4],[16.8,23.9]]){
    const y=terrain(x,z);
    branches.push([x,y+2.05,z,.29,4.18,.27,0,0x64462c]);
    for(let i=0;i<16;i++){
      const a=i*2.399,rr=.65+r()*2.3;
      cedars.push([x+Math.sin(a)*rr,y+3.9+r()*2.5,z+Math.cos(a)*rr,
        .9+r()*.77,.65+r()*.60,.9+r()*.85,a,[0xe6a13d,0xae4929,0xc97c2f,0xc2a253][i%4]]);
    }
  }
  scattered(branches,new T.CylinderGeometry(.5,1,1,7));
  scattered(cedars,ball,{flatShading:false});
  for(const [x,z] of [[4,16.3],[9.8,16.3],[15.55,16.3]]){
    const post=new T.Group();onGround(post,x,z);structures.add(post);
    part(post,block,stone,0,.2,0,.54,.41,.59);
    part(post,block,redwood,0,1.0,0,.29,1.72,.33);
    part(post,block,slate,0,1.97,0,.57,.12,.64);
  }
  const courtyardWall=new T.Group();onGround(courtyardWall,9.8,16.27);structures.add(courtyardWall);
  part(courtyardWall,block,stone,0,.22,0,11.7,.51,.39);
  part(courtyardWall,block,redwood,0,.91,0,11.74,1.08,.21);
  part(courtyardWall,block,slate,0,1.52,0,11.94,.158,.47);
  const gate=new T.Group();onGround(gate,-9,27);gate.rotation.y=-.36;structures.add(gate);
  for(const x of [-1.55,1.55]){
    part(gate,block,stone,x,.26,0,.55,.52,.57);
    part(gate,block,redwood,x,1.92,0,.34,3.1,.35).rotation.z=x*.014;
  }
  part(gate,block,redwood,0,2.83,0,4.19,.22,.27);
  part(gate,block,redwood,0,3.50,0,4.71,.34,.44);
  part(gate,block,slate,0,3.72,0,5.05,.14,.57);
  structures.updateMatrixWorld(true);
  const buildingMaterials=new Map();
  structures.traverse(mesh=>{
    if(!mesh.isMesh)return;
    if(!buildingMaterials.has(mesh.material))buildingMaterials.set(mesh.material,[]);
    buildingMaterials.get(mesh.material).push(mesh.geometry.clone().applyMatrix4(mesh.matrixWorld));
  });
  for(const [material,pieces] of buildingMaterials){
    world.add(new T.Mesh(mergeGeometries(pieces),material));
    for(const piece of pieces)piece.dispose();
  }
  world.remove(structures);
  const water=new T.BufferGeometry(),banks=[],faces=[];
  for(let i=0;i<=84;i++){
    const z=53-i*1.59,x=riverX(z),y=terrain(x,z)+.73;
    banks.push(x-1.35,y,z,x+1.35,y,z);
    if(i)faces.push(i*2-2,i*2,i*2-1,i*2-1,i*2,i*2+1);
  }
  water.setAttribute('position',new T.Float32BufferAttribute(banks,3));water.setIndex(faces);water.computeVertexNormals();
  world.add(new T.Mesh(water,new T.MeshStandardMaterial({color:0x527b7b,roughness:.29,metalness:.13,side:T.DoubleSide})));
  for(const [x,z] of [[-8,40],[8,32],[-6,20],[8,4],[-4,-19],[5,-42]]){
    const post=new T.Group();onGround(post,x,z);world.add(post);
    part(post,block,stone,0,.62,0,.51,1.24,.51);
    part(post,block,brass,0,1.28,0,.6,.14,.6);
    part(post,ball,new T.MeshBasicMaterial({color:0xffbc72}),0,1.49,0,.21,.26,.21);
  }
  const bell=new T.Group();onGround(bell,0,-45);world.add(bell);
  part(bell,block,stone,0,.46,0,1.55,.92,1.4);
  part(bell,new T.CylinderGeometry(.32,.58,.54,16),brass,0,1.19,0,1,1,1);
  const shrine=new T.Group();onGround(shrine,-12,28);world.add(shrine);
  part(shrine,block,stone,0,.22,0,2.6,.44,2.6);
  const crystal=part(shrine,ball,new T.MeshBasicMaterial({color:0xf6b26e}),0,1.05,0,.55,.8,.55);
  const haloMat=new T.MeshBasicMaterial({color:0xffce88,side:T.DoubleSide,transparent:true,opacity:.44,depthWrite:false});
  const halo=part(shrine,new T.RingGeometry(.78,.84,40).rotateX(-Math.PI/2),haloMat,0,.48,0,1.7,1,1.7);
  const entities=new Map(),particles=[];
  const glow=new T.MeshBasicMaterial({color:0xfad98e,transparent:true,opacity:.78,depthWrite:false,side:T.DoubleSide});
  function rig(type,withFigure=true){
    const root=new T.Group(),body=new T.Group();
    root.add(body);world.add(root);
    const color=new T.MeshStandardMaterial({color:palette[type]||0x9a654f,flatShading:true,roughness:.85});
    const leather=new T.MeshStandardMaterial({color:type==='hound'?0x353941:0x40342d,roughness:1,flatShading:true});
    const scale=type==='boss'?1.65:type==='echo'?1.07:1;
    let legs=[],arms=[];
    if(type==='hound'){
      part(body,ball,color,0,.64,0,.40,.43,.78);
      part(body,ball,leather,0,.73,.64,.33,.30,.39);
      for(const side of [-1,1])for(const z of [-.5,.45]){
        const pin=new T.Group();
        pin.position.set(side*.24,.7,z);body.add(pin);
        part(pin,joint,leather,0,-.35,0,.14,.34,.17);legs.push(pin);
      }
      for(const side of [-1,1])part(body,new T.ConeGeometry(.15,.31,4),color,side*.15,1,.61,1,1,1);
    }else{
      part(body,ball,color,0,1.22,0,.44,.54,.25);
      part(body,ball,leather,0,.83,0,.34,.26,.25);
      const head=type==='boss'||type==='echo'?brass:new T.MeshStandardMaterial({color:0xc48d67,roughness:1,flatShading:true});
      part(body,ball,head,0,1.89,0,.22,.24,.21);
      part(body,ball,shade,0,2.01,-.04,.235,.12,.24);
      if(type==='boss'){
        part(body,block,glow,0,1.92,.213,.31,.035,.033);
        for(const side of [-1,1])part(body,new T.ConeGeometry(.11,.44,4),brass,side*.21,2.17,-.03,1,1,1).rotation.z=-side*.42;
      }
      for(const side of [-1,1]){
        const hip=new T.Group(),arm=new T.Group();body.add(hip,arm);
        hip.position.set(side*.16,.78,0);arm.position.set(side*.42,1.55,0);
        part(hip,joint,leather,0,-.32,0,.18,.32,.20);
        part(hip,block,shade,0,-.67,.06,.19,.17,.31);
        part(arm,joint,color,0,-.27,0,.18,.29,.18);
        part(arm,ball,head,0,-.58,0,.115,.13,.115);
        if(side===1 && type!=='guide'){
          part(arm,block,brass,0,-.49,.11,.25,.075,.095);
          part(arm,block,type==='echo'?glow:stone,0,-.51,.59,.082,.091,1.12);
        }
        legs.push(hip);arms.push(arm);
      }
    }
    body.scale.setScalar(scale);
    const ring=new T.Mesh(new T.RingGeometry(.68,1.15,32).rotateX(-Math.PI/2),
      new T.MeshBasicMaterial({color:0xff704e,opacity:.25,transparent:true,depthWrite:false,side:T.DoubleSide}));
    ring.position.y=.04;ring.visible=false;root.add(ring);
    const shadow=part(root,new T.CircleGeometry(.55,16).rotateX(-Math.PI/2),new T.MeshBasicMaterial({color:0x151314,opacity:.23,transparent:true,depthWrite:false}),0,.025,0,1,1,1);
    const actor={root,body,legs,arms,ring,shadow,type,x:0,z:0,angle:0,dead:0,attack:0};
    if(withFigure)equipFigure(actor,type);
    return actor;
  }
  const npc=rig('guide',false);
  onGround(npc.root,6,32);npc.root.rotation.y=-.2;
  const marker=part(npc.root,ball,glow,0,2.75,0,.15,.23,.15);
  const embers=[];
  for(let i=0;i<24;i++){
    const m=part(shrine,ball,glow,0,0,0,.035,.058,.035);
    embers.push({mesh:m,phase:r()*6.28,lift:r(),spread:.2+r()*.8});
  }
  function entity(id,type,x,z,dir,hp,wind,stunned){
    let a=entities.get(id);
    if(!a){a=rig(type);onGround(a.root,x,z);entities.set(id,a);}
    a.x=x;a.z=z;a.angle=dir;a.dead=hp===0;a.ring.visible=Boolean(wind);
    a.wind=Boolean(wind);
    a.ring.scale.setScalar(type==='boss'?3.8:1.65);
    a.ring.material.opacity=stunned?.09:.3;
    return a;
  }
  let acted=0,target=null,yaw=0,pitch=.32,zoom=7.3,myId=null,mode=software?0:1,cue=null;
  let lockId=null;
  const reticle=new T.Mesh(new T.RingGeometry(.10,.14,4),
    new T.MeshBasicMaterial({color:0xffd992,depthTest:false,depthWrite:false}));
  reticle.visible=false;reticle.renderOrder=3;world.add(reticle);
  function data(snapshot,id){
    myId=id;
    const seen=new Set();
    for(const [pid,,path,x,z,a,hp] of snapshot.players){
      const key='p'+pid;seen.add(key);const p=entity(key,path,x,z,a,hp,false,false);
      if(pid===myId)target=p;
    }
    for(const [eid,type,x,z,a,hp,,wind,stunned] of snapshot.enemies){
      const key='e'+eid;seen.add(key);entity(key,type==='warden'?'boss':type,x,z,a,hp,wind,stunned);
    }
    for(const [id,a] of entities)if(!seen.has(id)){a.retired=true;world.remove(a.root);entities.delete(id);}
    for(const e of snapshot.effects){
      if(e.at<acted || e.at===acted && e.kind===data.last)continue;
      data.last=e.kind;acted=Math.max(acted,e.at);
      if(e.kind==='lesson'&&e.to===myId){
        cue={point:new T.Vector3(e.x,terrain(e.x,e.z)+1.2,e.z),until:performance.now()+1520};
      }
      const motion={swing:'attack',parry:'parry',dodge:'dodge',hurt:'hurt'}[e.kind];
      if(motion){
        const actor=entities.get('p'+e.to);
        if(actor){
          if(motion==='attack')actor.attack=performance.now()+330;
          actor.figure?.trigger(motion,performance.now());
        }
      }
      if(e.kind==='enemySwing'){
        entities.get('e'+e.actor)?.figure?.trigger('attack',performance.now());
      }
      if(['parry','summon','hit','hurt','enemySwing','heal','counter'].includes(e.kind)){
        const mesh=part(world,new T.RingGeometry(.63,.78,24).rotateX(-Math.PI/2),glow.clone(),
          e.x,terrain(e.x,e.z)+.085,e.z,1,1,1);
        mesh.material.color.set(e.kind==='summon'?0xf18056:e.kind==='heal'?0xa7d1a5:0xf3cf85);
        particles.push({mesh,expires:performance.now()+390,type:e.kind});
      }
    }
  }
  function resize(){
    renderer.setPixelRatio(mode===1 ? Math.min(devicePixelRatio,1.28) : software ? 0.65 : 0.85);
    renderer.setSize(innerWidth,innerHeight,false);
    camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
    lawn.visible=mode===1;
  }
  addEventListener('resize',resize);resize();
  const look=new T.Vector3(),desired=new T.Vector3(),aim=new T.Vector3();
  let frame=0,last=performance.now();
  function draw(now){
    requestAnimationFrame(draw);
    if(document.hidden || now-last<(target?(mode?15:31):47))return;
    const dt=Math.min(.045,(now-last)/1000);last=now;
    const f=1-Math.exp(-dt*14),t=now*.001;
    for(const a of entities.values()){
      const distance=Math.hypot(a.root.position.x-a.x,a.root.position.z-a.z);
      if(distance>7)onGround(a.root,a.x,a.z);
      a.root.position.x=T.MathUtils.lerp(a.root.position.x,a.x,f);
      a.root.position.z=T.MathUtils.lerp(a.root.position.z,a.z,f);
      a.root.position.y=terrain(a.root.position.x,a.root.position.z);
      a.root.rotation.y=angleMix(a.root.rotation.y,a.angle,f);
      if(a.figure){
        a.figure.tick(dt,distance,now,a.dead,a.root.position.distanceToSquared(camera.position)<2600,a.wind);
      }else{
        a.body.rotation.z=T.MathUtils.lerp(a.body.rotation.z,a.dead?1.46:0,f);
        a.body.position.y=a.dead?.15:Math.sin(t*7)*.025;
        a.legs.forEach((leg,i)=>{leg.rotation.x=Math.sin(t*12+i*Math.PI)*Math.min(.65,distance*1.1);});
        a.arms.forEach((arm,i)=>{arm.rotation.x=i===1&&a.attack>now?-Math.sin((a.attack-now)/330*Math.PI)*1.85:Math.sin(t*12+i*Math.PI)*Math.min(.46,distance);});
      }
    }
    npc.figure?.tick(dt,0,now,false,npc.root.position.distanceToSquared(camera.position)<2100);
    crystal.rotation.y=t*.6;crystal.position.y=1.04+Math.sin(t*1.8)*.1;
    halo.rotation.y=t*.2;marker.rotation.y=t;marker.position.y=2.75+Math.sin(t*2)*.15;
    embers.forEach(({mesh,phase,lift,spread})=>{
      mesh.position.set(Math.sin(phase+t*.9)*spread,((lift+t*.24)%1)*2.4+.43,Math.cos(phase+t*.9)*spread);
    });
    for(let i=particles.length-1;i>=0;i--){
      const p=particles[i],time=(p.expires-now)/390;
      if(time<=0){world.remove(p.mesh);p.mesh.material.dispose();p.mesh.geometry.dispose();particles.splice(i,1);continue;}
      p.mesh.scale.setScalar(1+(1-time)*(p.type==='summon'?5.2:1.8));p.mesh.material.opacity=time*.68;
    }
    const locked=lockId===null?null:entities.get('e'+lockId);
    reticle.visible=Boolean(locked&&!locked.dead);
    if(reticle.visible){
      reticle.position.copy(locked.root.position);
      reticle.position.y+=locked.type==='hound'?.78:1.42;
    }
    if(target){
      const p=target.root.position,d=zoom*Math.cos(pitch);
      if(reticle.visible){
        const e=locked.root.position;
        if(Math.hypot(p.x-e.x,p.z-e.z)>.7)yaw=angleMix(yaw,Math.atan2(p.x-e.x,p.z-e.z),1-Math.exp(-dt*8));
      }
      desired.set(p.x+Math.sin(yaw)*d+Math.cos(yaw)*.67,p.y+1.58+zoom*Math.sin(pitch),p.z+Math.cos(yaw)*d-Math.sin(yaw)*.67);
      desired.y=Math.max(desired.y,terrain(desired.x,desired.z)+1.1);
      aim.set(p.x,p.y+1.31,p.z);
      if(reticle.visible)aim.lerp(reticle.position,.28);
      else if(cue && now<cue.until)aim.lerp(cue.point,0.40*Math.min(1,(cue.until-now)/420));
    }else{
      desired.set(20+Math.sin(t*.16)*4,10.2,43+Math.cos(t*.16)*4);
      aim.set(-2,1.3,-22);
    }
    if(frame++===0){camera.position.copy(desired);look.copy(aim);}
    camera.position.lerp(desired,1-Math.exp(-dt*7));look.lerp(aim,1-Math.exp(-dt*12));
    if(reticle.visible)reticle.quaternion.copy(camera.quaternion);
    camera.lookAt(look);sky.position.copy(camera.position);
    renderer.render(scene,camera);
  }
  requestAnimationFrame(draw);
  return {
    data,
    lock(id){lockId=id;},
    orient(dx,dy){yaw-=dx*.007;pitch=T.MathUtils.clamp(pitch+dy*.004,.12,.88);},
    zoom(d){zoom=T.MathUtils.clamp(zoom+d*.009,4.8,14);},
    vector(side,ahead){return [Math.cos(yaw)*side-Math.sin(yaw)*ahead,-Math.sin(yaw)*side-Math.cos(yaw)*ahead];},
    quality(){mode=1-mode;resize();return mode;},
    get light(){return mode===0;},
    prepareFigures(){
      prepareFigures();
      if(!npc.requested){
        npc.requested=true;
        equipFigure(npc,'guide');
      }
    },
    get stats(){return renderer.info.render;}
  };
}
