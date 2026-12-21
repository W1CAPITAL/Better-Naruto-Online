import * as T from './lib/three.js';

const terrain=(x,z)=>{
  const trail=Math.exp(-((x-1.7*Math.sin(z*.13))**2)/30);
  const hills=Math.sin(x*.17+z*.09)*1.35+Math.cos(z*.12-x*.045)*1.05+Math.sin(x*.49)*.19;
  return hills*(1-.8*trail)*Math.min(1,Math.hypot(x,z+53)/15);
};
const palette={warden:0x749ab4,scout:0xa28662,mystic:0x7f9690,hound:0x3f444d,echo:0xc06d51};
const stone=new T.MeshStandardMaterial({color:0x665f57,roughness:1,flatShading:true});
const brass=new T.MeshStandardMaterial({color:0xb17445,roughness:.73,flatShading:true});
const shade=new T.MeshStandardMaterial({color:0x2a3135,roughness:1,flatShading:true});
const trail=new T.Color('#88735c'),moss=new T.Color('#536147'),dark=new T.Color('#293a34');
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
  renderer.toneMappingExposure=1.27;
  const scene=new T.Scene(),world=new T.Group();
  scene.add(world);
  scene.fog=new T.FogExp2(0xafa495,.0157);
  const camera=new T.PerspectiveCamera(56,1,.06,215);
  const sun=new T.DirectionalLight(0xffcf9a,2.25);
  sun.position.set(-22,24,-33);
  scene.add(sun,new T.HemisphereLight(0xa8c5d5,0x58503e,1.35));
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
  const ground=new T.PlaneGeometry(164,190,95,106).rotateX(-Math.PI/2);
  ground.translate(0,0,-15);
  const positions=ground.attributes.position,colors=new Float32Array(positions.count*3),color=new T.Color();
  for(let i=0;i<positions.count;i++){
    const x=positions.getX(i),z=positions.getZ(i),y=terrain(x,z);
    positions.setY(i,y);
    const road=Math.exp(-((x-1.7*Math.sin(z*.13))**2)/16);
    color.copy(dark).lerp(moss,.5+.25*Math.sin(x*1.9+z*.25)+.19*Math.sin(z*.41)).lerp(trail,Math.min(1,road));
    if(z<-42 && z>-68 && Math.abs(x)<12)color.lerp(stone.color,.55);
    color.toArray(colors,i*3);
  }
  ground.setAttribute('color',new T.BufferAttribute(colors,3));ground.computeVertexNormals();
  world.add(new T.Mesh(ground,new T.MeshStandardMaterial({vertexColors:true,roughness:1,flatShading:true})));
  const r=random(1122);
  const dummy=new T.Object3D(),instanceColor=new T.Color();
  function scattered(list,geo,roughness=1) {
    const mesh=new T.InstancedMesh(geo,new T.MeshStandardMaterial({roughness,flatShading:true}),list.length);
    list.forEach(([x,y,z,sx,sy,sz,angle,paint],i)=>{
      dummy.position.set(x,y,z);dummy.rotation.set(0,angle,0);dummy.scale.set(sx,sy,sz);dummy.updateMatrix();
      mesh.setMatrixAt(i,dummy.matrix);mesh.setColorAt(i,instanceColor.setHex(paint));
    });
    world.add(mesh);return mesh;
  }
  const trees=[],trunks=[],rocks=[],grass=[];
  for(let i=0;i<205;i++){
    const x=(r()-.5)*143,z=(r()-.7)*144;
    if(Math.abs(x)<8 || Math.abs(x)<17 && z<-37)continue;
    const s=2+r()*3.8,y=terrain(x,z),a=r()*6.28;
    trunks.push([x,y+s*.38,z,.22,s*.8,.25,a,0x564033]);
    for(let j=0;j<3;j++){
      const size=s*(.30-.055*j);
      trees.push([x,y+s*(.51+.22*j),z,size,s*.68,size,a+.6*j,[0x334c45,0x3e564c,0x58634c][j]]);
    }
  }
  for(let i=0;i<360;i++){
    const x=(r()-.5)*150,z=(r()-.65)*160;
    if(Math.abs(x)<3.8)continue;
    const s=r()>.91?2.2+r()*2.3:.2+r()*.91;
    rocks.push([x,terrain(x,z)+s*.09,z,s,s*.58,s*.9,r()*6.28,0x615e55]);
  }
  for(let i=0;i<4800;i++){
    const x=(r()-.5)*145,z=(r()-.63)*157;
    if(Math.abs(x)<2.8 || z<-43&&Math.abs(x)<12)continue;
    const s=.09+r()*.39;
    grass.push([x,terrain(x,z)+s*.38,z,s*.34,s,s*.27,r()*6.28,r()>.69?0xb99259:0x758149]);
  }
  scattered(trunks,new T.CylinderGeometry(.53,.75,1,6));
  scattered(trees,new T.ConeGeometry(1,1,7));
  scattered(rocks,ball);
  const lawn=scattered(grass,new T.ConeGeometry(1,1,3));
  function tower(x,z,columns,spans){
    const root=new T.Group();onGround(root,x,z);world.add(root);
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
  function rig(type){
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
    return {root,body,legs,arms,ring,shadow,x:0,z:0,angle:0,dead:0,attack:0};
  }
  const npc=rig('guide');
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
    a.ring.scale.setScalar(type==='boss'?3.8:1.65);
    a.ring.material.opacity=stunned?.09:.3;
    return a;
  }
  let acted=0,target=null,yaw=0,pitch=.37,zoom=8.8,myId=null,mode=software?0:1;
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
    for(const [id,a] of entities)if(!seen.has(id)){world.remove(a.root);entities.delete(id);}
    for(const e of snapshot.effects){
      if(e.at<acted || e.at===acted && e.kind===data.last)continue;
      data.last=e.kind;acted=Math.max(acted,e.at);
      if(e.kind==='swing') {
        const actor=entities.get('p'+e.to);if(actor)actor.attack=performance.now()+330;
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
      a.body.rotation.z=T.MathUtils.lerp(a.body.rotation.z,a.dead?1.46:0,f);
      a.body.position.y=a.dead?.15:Math.sin(t*7)*.025;
      a.legs.forEach((leg,i)=>{leg.rotation.x=Math.sin(t*12+i*Math.PI)*Math.min(.65,distance*1.1);});
      a.arms.forEach((arm,i)=>{arm.rotation.x=i===1&&a.attack>now?-Math.sin((a.attack-now)/330*Math.PI)*1.85:Math.sin(t*12+i*Math.PI)*Math.min(.46,distance);});
    }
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
    if(target){
      const p=target.root.position,d=zoom*Math.cos(pitch);
      desired.set(p.x+Math.sin(yaw)*d,p.y+1.65+zoom*Math.sin(pitch),p.z+Math.cos(yaw)*d);
      desired.y=Math.max(desired.y,terrain(desired.x,desired.z)+1.1);
      aim.set(p.x,p.y+1.31,p.z);
    }else{
      desired.set(20+Math.sin(t*.16)*4,10.2,43+Math.cos(t*.16)*4);
      aim.set(-2,1.3,-22);
    }
    if(frame++===0){camera.position.copy(desired);look.copy(aim);}
    camera.position.lerp(desired,1-Math.exp(-dt*7));look.lerp(aim,1-Math.exp(-dt*12));
    camera.lookAt(look);sky.position.copy(camera.position);
    renderer.render(scene,camera);
  }
  requestAnimationFrame(draw);
  return {
    data,
    orient(dx,dy){yaw-=dx*.007;pitch=T.MathUtils.clamp(pitch+dy*.004,.12,.88);},
    zoom(d){zoom=T.MathUtils.clamp(zoom+d*.009,4.8,14);},
    vector(side,ahead){return [Math.cos(yaw)*side-Math.sin(yaw)*ahead,-Math.sin(yaw)*side-Math.cos(yaw)*ahead];},
    quality(){mode=1-mode;resize();return mode;},
    get light(){return mode===0;},
    get stats(){return renderer.info.render;}
  };
}
