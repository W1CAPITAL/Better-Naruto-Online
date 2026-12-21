import * as T from './lib/three.js';
import {mergeGeometries} from './lib/BufferGeometryUtils.js';
import {equipFigure,prepareFigures} from './figures.js';
import {terrain,riverX,inCourt,blocks,houses,towers,trainingWall,rimPoint,guide,shrine,bell,waymarks,
  forest,courtyardTrees,lanterns} from './vale.js';
import {paths} from './disciplines.js';

const stone=new T.MeshStandardMaterial({color:0x79746d,roughness:1});
const brass=new T.MeshStandardMaterial({color:0xb17445,roughness:.73,flatShading:true});
const trail=new T.Color('#cbb18f'),moss=new T.Color('#b2bd94'),dark=new T.Color('#727f65');
const block=new T.BoxGeometry(1,1,1),ball=new T.SphereGeometry(1,16,12);
const angleMix=(a,b,f)=>a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*f;
function part(parent,g,mat,x,y,z,sx,sy,sz){
  const mesh=new T.Mesh(g,mat);
  mesh.position.set(x,y,z);mesh.scale.set(sx,sy,sz);
  parent.add(mesh);
  return mesh;
}
const onGround=(root,x,z)=>root.position.set(x,terrain(x,z),z);
const random=(seed)=>()=>((seed=Math.imul(1664525,seed)+1013904223|0)>>>0)/4294967296;

export function createScene(canvas,region=null){
  const renderer=new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance'});
  const gl=renderer.getContext(),details=gl.getExtension('WEBGL_debug_renderer_info');
  const software=Boolean(details && /swiftshader|llvmpipe|software/i.test(gl.getParameter(details.UNMASKED_RENDERER_WEBGL)));
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.06;
  const scene=new T.Scene(),world=new T.Group();
  const structures=new T.Group();
  scene.add(world);
  world.add(structures);
  scene.fog=new T.FogExp2(0xa1aaa5,software?.022:.014);
  const camera=new T.PerspectiveCamera(50,1,.06,215);
  const sun=new T.DirectionalLight(0xffdec2,2.36);
  const lightOffset=new T.Vector3(-14,18,10);
  sun.position.copy(lightOffset);
  sun.castShadow=true;
  Object.assign(sun.shadow.camera,{left:-12,right:12,top:12,bottom:-12,near:.45,far:60});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(1536,1536);sun.shadow.bias=-.00025;sun.shadow.normalBias=.018;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  scene.add(sun,sun.target,new T.HemisphereLight(0xf4f8ff,0xc99f7d,1.85));
  const rim=new T.DirectionalLight(0xffd790,2.35);
  rim.position.set(8,6,-15);scene.add(rim);
  const sky=new T.Mesh(new T.SphereGeometry(165,32,18),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,
    uniforms:{zenith:{value:new T.Color('#38556b')},horizon:{value:new T.Color('#c6aa8d')},lightDir:{value:new T.Vector3(-.42,.245,-.77).normalize()}},
    vertexShader:'varying vec3 direction; void main(){direction=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader:`uniform vec3 zenith;uniform vec3 horizon;uniform vec3 lightDir;varying vec3 direction;
      void main(){vec3 n=normalize(direction);float h=max(0.0,n.y);float l=max(0.0,dot(n,lightDir));
      vec3 sky=mix(horizon,zenith,pow(h,.65))+vec3(1.,.46,.16)*pow(l,16.)*.43;
      float az=atan(n.z,n.x);
      for(int i=0;i<3;i++){
        float k=float(i);
        float peak=.28-.092*k+.048*sin(az*9.+k*6.)+.027*cos(az*31.+k*2.)+.013*sin(az*78.+k);
        sky=mix(sky,mix(vec3(.36,.42,.51),vec3(.09,.14,.19),k*.4),1.-smoothstep(peak,peak+.004,n.y));
      }
      sky+=vec3(1.,.81,.5)*smoothstep(.9976,.9991,l)*1.8;
      gl_FragColor=vec4(sky,1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }`
  }));
  sky.renderOrder=-5;scene.add(sky);
  const paper=new T.MeshStandardMaterial({color:0xfbd58e,emissive:0xc77430,emissiveIntensity:.34});
  const slate=new T.MeshStandardMaterial({color:0x53615e,roughness:.86});
  const wood=new T.TextureLoader().load('./art/cipreste-tabua.webp');
  wood.colorSpace=T.SRGBColorSpace;
  const timber=new T.MeshStandardMaterial({color:0xb6a38d,map:wood,roughness:.92});
  const redwood=new T.MeshStandardMaterial({color:0xc46d54,map:wood,roughness:.83});
  let lawn;
  if(region){
    region.install(world);
    scene.fog.color.set(0xc3c9dc);scene.fog.density=software?.015:.009;
  }else{
    const ground=new T.PlaneGeometry(138,158,106,120).rotateX(-Math.PI/2);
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
    const tex=new T.TextureLoader();
    const earth=tex.load('./art/mata-difusa.webp');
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
            vec3 mud=vec3(.39,.32,.23)*(rock*1.86+.31);
            diffuseColor*=vec4(mix(groundColor.rgb,mud,smoothstep(.40,.90,road)),groundColor.a);
          #endif
        `);
    };
    world.add(new T.Mesh(ground,soil));
    const r=random(1122);
    const dummy=new T.Object3D(),instanceColor=new T.Color();
    function scattered(list,geo,options={}) {
      const material=options.map===foliage?new T.MeshBasicMaterial({map:foliage,alphaTest:.37,side:T.DoubleSide}):
        new T.MeshLambertMaterial(options);
      const mesh=new T.InstancedMesh(geo,material,list.length);
      list.forEach(([x,y,z,sx,sy,sz,angle,paint],i)=>{
        dummy.position.set(x,y,z);dummy.rotation.set(0,angle,0);dummy.scale.set(sx,sy,sz);dummy.updateMatrix();
        mesh.setMatrixAt(i,dummy.matrix);mesh.setColorAt(i,instanceColor.setHex(paint));
      });
      world.add(mesh);return mesh;
    }
    const trees=[],maples=[],trunks=[],rocks=[],grass=[],summits=[],paving=[];
    const foliage=tex.load('./art/bordo-ramo.webp');
    foliage.colorSpace=T.SRGBColorSpace;
    const foliageOptions={map:foliage};
    const leaves=new T.PlaneGeometry(1,1);
    leaves.rotateX(-.23);
    const bark=new T.CylinderGeometry(.42,.63,1,8,1,true);
    for(const {x,z,size:s,angle:a,autumn} of forest){
      const y=terrain(x,z);
      trunks.push([x,y+s*.39,z,s*.073,s*.77,s*.073,a,0x896d50]);
      if(autumn){
        const paints=[0xe2be83,0xffd3a0,0xd6b482,0xf1d6ad,0xffede0];
        for(let j=0;j<9;j++){
          const angle=a+j*1.05,span=j===0?0:s*.28;
          maples.push([x+Math.cos(angle)*span,y+s*(.65+.28*r()),z+Math.sin(angle)*span,s*.84,s*.51,1,angle,paints[j%5]]);
        }
      }else{
        for(let j=0;j<9;j++){
          const theta=a+j*2.399,h=j/9,side=s*(.18-.12*h);
          trees.push([x+Math.sin(theta)*side,y+s*(.40+.53*h),z+Math.cos(theta)*side,
            s*(.68-.29*h),s*(.44-.14*h),1,theta+Math.PI*.47,
            [0x719b78,0x66998c,0x93ac7a,0x90b188,0x749f87][j%5]]);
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
      paving.push([x,terrain(x,z)+.012,z,.31+r()*.51,.055+r()*.05,.32+r()*.46,r()*6.3,i%3?0x8a806d:0x786e60]);
    }
    for(let i=0;i<360;i++){
      const x=(r()-.5)*150,z=(r()-.65)*160;
      if(Math.abs(x)<3.8||inCourt(x,z))continue;
      const s=r()>.91?.7+r()*.62:.2+r()*.51;
      rocks.push([x,terrain(x,z)+s*.09,z,s,s*.58,s*.9,r()*6.28,0x615e55]);
    }
    for(let i=0;i<4800;i++){
      const x=(r()-.5)*145,z=(r()-.63)*157;
      if(Math.abs(x)<2.8 || z<-43&&Math.abs(x)<12 || inCourt(x,z))continue;
      const s=.09+r()*.39;
      grass.push([x,terrain(x,z)+s*.38,z,s*.34,s,s*.27,r()*6.28,r()>.69?0xb99259:0x758149]);
    }
    scattered(trunks,bark,{map:wood});
    scattered(trees,leaves,foliageOptions);
    scattered(maples,leaves,foliageOptions);
    scattered(summits,new T.IcosahedronGeometry(1,1));
    const worn=new T.IcosahedronGeometry(1,1),coords=worn.getAttribute('position');
    for(let i=0;i<coords.count;i++){
      const x=coords.getX(i),y=coords.getY(i),z=coords.getZ(i);
      const scale=.88+.12*Math.sin(5.1*x+7.2*y+8.3*z)+.1*Math.cos(3.2*x-5.3*z);
      coords.setXYZ(i,x*scale,y*scale,z*scale);
    }
    // Keep smooth lighting across duplicated UV seams of the original rounded stones.
    const cliff=[];
    for(let i=0;i<100;i++){
      const angle=i/100*Math.PI*2;
      const [x,z]=rimPoint(angle);
      const tint=[0x77796e,0x6c7469,0x7a766d,0x635e52][i%4];
      cliff.push([x,terrain(x,z)+1.4,z,2.3+r()*2.2,3+r()*2.4,2+r()*1.4,angle+r(),tint]);
      if(i%2===0)cliff.push([x*1.04,terrain(x,z)+3.1,z,2+r()*3,4+r()*3,2+r()*2,angle+r(),tint]);
    }
    const rockTexture=earth.clone();rockTexture.repeat.set(1,1);
    scattered(paving,worn,{color:0x9a9389});
    scattered(rocks,new T.IcosahedronGeometry(1,0),{map:rockTexture});
    scattered(cliff,worn,{map:rockTexture});
    lawn=scattered(grass,new T.ConeGeometry(1,1,3));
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
    for(const placement of towers)tower(...placement);
    const plaster=new T.MeshStandardMaterial({color:0xe1cdb1,roughness:.96});
    const ceramic=new T.CylinderGeometry(.09,.10,1,7,1,false,0,Math.PI);
    ceramic.rotateX(Math.PI/2);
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
        for(let i=0;i<30;i++){
          const tile=part(root,ceramic,slate,-3.28+i*.225,3.02,side*1.03,1.06,1,2.57);
          tile.rotation.x=side*.424;
        }
        for(const xEdge of [-3.34,3.34])
          part(root,block,timber,xEdge,2.92,side*1.01,.12,.17,2.55).rotation.x=side*.424;
      }
      part(root,block,redwood,0,3.55,0,6.85,.19,.19);
    }
    for(const placement of houses)buildHouse(...placement);
    const courtFloor=[];
    for(let z=17;z<=27;z+=.95)for(let x=4.25;x<=16.54;x+=1.2){
      const stoneTint=[0x77756a,0x808071,0x878477,0x8e897a][Math.floor(r()*4)];
      courtFloor.push([x,terrain(x,z)+.02,z,1.18,.09,.93,(r()-.5)*.016,stoneTint]);
    }
    part(structures,block,stone,10.25,1.87,21.75,13.25,.35,10.52);
    scattered(courtFloor,block,{map:wood,color:0xe9e2d2});
    const cedars=[],branches=[];
    for(const [x,z] of courtyardTrees){
      const y=terrain(x,z);
      branches.push([x,y+2.15,z,.50,4.34,.41,0,0xa28158]);
      for(let i=0;i<30;i++){
        const a=i*2.399,rr=.65+r()*2.3;
        cedars.push([x+Math.sin(a)*rr,y+3.9+r()*2.5,z+Math.cos(a)*rr,
          2.5+r()*2.1,1.6+r()*1.2,1,a,[0xffd99f,0xfff1cf,0xfad2a4,0xe8c4a2][i%4]]);
      }
    }
    scattered(branches,bark,{map:wood});
    scattered(cedars,leaves,foliageOptions);
    for(const [x,z] of [[4,16.3],[9.8,16.3],[15.55,16.3]]){
      const post=new T.Group();onGround(post,x,z);structures.add(post);
      part(post,block,stone,0,.2,0,.54,.41,.59);
      part(post,block,redwood,0,1.0,0,.29,1.72,.33);
      part(post,block,slate,0,1.97,0,.57,.12,.64);
    }
    const courtyardWall=new T.Group();onGround(courtyardWall,trainingWall.x,trainingWall.z);structures.add(courtyardWall);
    part(courtyardWall,block,stone,0,.22,0,11.7,.51,.39);
    part(courtyardWall,block,redwood,0,.91,0,11.74,1.08,.21);
    part(courtyardWall,block,slate,0,1.52,0,trainingWall.width,.158,trainingWall.depth);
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
  }
  const r=random(591);
  for(const [x,z] of region?waymarks.map(m=>[m.x,m.z]):lanterns){
    const post=new T.Group();onGround(post,x,z);world.add(post);
    part(post,block,stone,0,.62,0,.51,1.24,.51);
    part(post,block,brass,0,1.28,0,.6,.14,.6);
    part(post,ball,paper,0,1.55,0,.23,.29,.23);
    for(const i of [-1,1])for(const j of [-1,1])
      part(post,block,timber,i*.21,1.54,j*.21,.042,.47,.042);
    part(post,new T.ConeGeometry(.45,.23,4),slate,0,1.87,0,1,1,1).rotation.y=Math.PI/4;
  }
  const bellStand=new T.Group();onGround(bellStand,bell.x,bell.z);world.add(bellStand);
  part(bellStand,block,stone,0,.46,0,1.55,.92,1.4);
  for(const x of [-.68,.68])part(bellStand,block,timber,x,1.09,0,.21,2.0,.28);
  part(bellStand,block,redwood,0,2.05,0,1.65,.23,.5);
  const bellShape=new T.LatheGeometry([new T.Vector2(.47,0),new T.Vector2(.41,.14),
    new T.Vector2(.28,.58),new T.Vector2(.17,.66),new T.Vector2(.06,.69)],22);
  part(bellStand,bellShape,brass,0,1.14,0,1,1,1);
  const sanctuary=new T.Group();onGround(sanctuary,shrine.x,shrine.z);world.add(sanctuary);
  part(sanctuary,block,stone,0,.22,0,2.6,.44,2.6);
  const crystal=part(sanctuary,ball,new T.MeshBasicMaterial({color:0xf6b26e}),0,1.05,0,.55,.8,.55);
  const haloMat=new T.MeshBasicMaterial({color:0xffce88,side:T.DoubleSide,transparent:true,opacity:.44,depthWrite:false});
  const halo=part(sanctuary,new T.RingGeometry(.78,.84,40).rotateX(-Math.PI/2),haloMat,0,.48,0,1.7,1,1.7);
  const entities=new Map(),particles=[];
  function discharge(origin,foe){
    const start=origin.root.position.clone(),end=foe.root.position.clone();
    start.y+=1.25;end.y+=1.05;
    for(let strand=0;strand<3;strand++){
      const points=[];
      for(let i=0;i<=12;i++){
        const p=start.clone().lerp(end,i/12);
        if(i>0&&i<12){
          const width=strand===0?.17:.42;
          p.x+=(r()-.5)*width;p.y+=(r()-.5)*width;p.z+=(r()-.5)*width;
        }
        points.push(p);
      }
      const geometry=new T.TubeGeometry(new T.CatmullRomCurve3(points),26,strand?.016:.041,5);
      const material=new T.MeshBasicMaterial({color:strand?0x499eff:0xd6faff,
        transparent:true,blending:T.AdditiveBlending,depthWrite:false});
      const mesh=new T.Mesh(geometry,material);world.add(mesh);
      particles.push({mesh,expires:performance.now()+390,type:'bolt'});
    }
  }
  const angle=Math.acos(.84);
  const cone=new T.RingGeometry(.14,7.4,36,1,Math.PI/2-angle,2*angle).rotateX(Math.PI/2);
  const fireArea=part(world,cone,new T.MeshBasicMaterial({side:T.DoubleSide,color:0xff4c19,transparent:true,opacity:.39,depthWrite:false}),0,0,0,1,1,1);
  fireArea.visible=false;
  const glow=new T.MeshBasicMaterial({color:0xfad98e,transparent:true,opacity:.78,depthWrite:false,side:T.DoubleSide});
  function rig(type,withFigure=true){
    const root=new T.Group(),body=new T.Group();
    root.add(body);world.add(root);
    const scale=type==='boss'?1.32:type==='echo'?1.07:1;
    body.scale.setScalar(scale);
    const ring=new T.Mesh(new T.RingGeometry(.68,1.15,32).rotateX(-Math.PI/2),
      new T.MeshBasicMaterial({color:0xff704e,opacity:.25,transparent:true,depthWrite:false,side:T.DoubleSide}));
    ring.position.y=.04;ring.visible=false;root.add(ring);
    const shadow=part(root,new T.CircleGeometry(.55,16).rotateX(-Math.PI/2),new T.MeshBasicMaterial({color:0x151314,opacity:.23,transparent:true,depthWrite:false}),0,.025,0,1,1,1);
    const actor={root,body,ring,shadow,type,x:0,z:0,angle:0,dead:0,attack:0};
    if(withFigure)equipFigure(actor,type,region);
    return actor;
  }
  const npc=rig('guide',false);
  onGround(npc.root,guide.x,guide.z);npc.root.rotation.y=-.2;
  const marker=part(npc.root,ball,glow,0,2.75,0,.15,.23,.15);
  const embers=[];
  for(let i=0;i<24;i++){
    const m=part(sanctuary,ball,glow,0,0,0,.035,.058,.035);
    embers.push({mesh:m,phase:r()*6.28,lift:r(),spread:.2+r()*.8});
  }
  function entity(id,type,x,z,dir,hp,wind,stunned,y){
    let a=entities.get(id);
    if(a && a.type!==type){
      a.retired=true;world.remove(a.root);entities.delete(id);a=null;
    }
    if(!a){a=rig(type);onGround(a.root,x,z);entities.set(id,a);}
    a.x=x;a.z=z;a.y=y;a.angle=dir;a.dead=hp===0;a.ring.visible=Boolean(wind);
    a.wind=Boolean(wind);
    a.ring.scale.setScalar(type==='boss'?3.8:1.65);
    a.ring.material.opacity=stunned?.09:.3;
    return a;
  }
  let acted=0,target=null,yaw=0,pitch=.105,zoom=3.95,myId=null,mode=software?0:1,cue=null;
  let lockId=null;
  const reticle=new T.Mesh(new T.RingGeometry(.10,.14,4),
    new T.MeshBasicMaterial({color:0xffd992,depthTest:false,depthWrite:false}));
  reticle.visible=false;reticle.renderOrder=3;world.add(reticle);
  const objective=new T.Group();objective.visible=false;world.add(objective);
  part(objective,new T.ConeGeometry(.16,.34,4).rotateX(Math.PI),glow,0,0,0,1,1,1);
  const enemyMotions={swing:'attack',parry:'parry',dodge:'dodge',hurt:'hurt',jump:'jump',art:'art'};
  const cameraProbe=new T.Vector3();
  const slash=new T.TorusGeometry(.78,.029,7,30,Math.PI*1.29);
  function data(snapshot,id){
    myId=id;
    if(snapshot.welcome){acted=0;cue=null;frame=0;yaw=0;}
    const seen=new Set();
    for(const [pid,,path,x,z,a,hp,,y] of snapshot.players){
      const key='p'+pid;seen.add(key);const p=entity(key,path,x,z,a,hp,false,false,y);
      if(pid===myId)target=p;
    }
    fireArea.visible=false;
    for(const [eid,type,x,z,a,hp,,wind,stunned,fire] of snapshot.enemies){
      const key='e'+eid;seen.add(key);entity(key,type==='warden'?'boss':type,x,z,a,hp,wind,stunned);
      if(fire&&hp){fireArea.visible=true;fireArea.position.set(x,.055,z);fireArea.rotation.y=a;}
    }
    for(const [id,a] of entities)if(!seen.has(id)){a.retired=true;world.remove(a.root);entities.delete(id);}
    for(const e of snapshot.effects){
      if(e.seq<=acted)continue;
      acted=e.seq;
      if(e.kind==='lesson'&&e.to===myId){
        cue={point:new T.Vector3(e.x,terrain(e.x,e.z)+1.2,e.z),until:performance.now()+1520};
      }
      const motion=enemyMotions[e.kind];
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
      if(e.kind==='fire'){
        const rival=entities.get('e'+e.actor);
        if(rival){
          rival.figure?.trigger('attack',performance.now());
          for(let j=0;j<24;j++){
            const a=rival.angle+Math.sin(j*2.4)*.45,d=1+j*.266;
            const mat=new T.MeshBasicMaterial({color:j%3?0xff6620:0xffd878,transparent:true,
              blending:T.AdditiveBlending,depthWrite:false});
            const mesh=part(world,ball,mat,e.x+Math.sin(a)*d,.79+.4*Math.sin(j),e.z+Math.cos(a)*d,1,1,1);
            particles.push({mesh,expires:performance.now()+390,type:'fire',arc:true});
          }
        }
      }
      if(e.kind==='hit'){
        const foe=entities.get('e'+e.actor),source=entities.get('p'+e.to);
        foe?.figure?.trigger('hurt',performance.now());
        if(foe&&source?.type==='storm'&&e.technique)discharge(source,foe);
      }
      if(['parry','summon','hit','hurt','enemySwing','heal','counter','art','swing'].includes(e.kind)){
        const actor=entities.get(e.kind==='enemySwing'?'e'+e.actor:'p'+e.to);
        const arc=['swing','enemySwing','art'].includes(e.kind);
        const material=glow.clone();
        const colour=e.kind==='art'?paths[actor?.type]?.color??0xeab387:
          e.kind==='enemySwing'?0xe98760:e.kind==='heal'?0xa7d1a5:0xf3cf85;
        material.color.set(colour);
        const mesh=part(world,arc?slash:new T.RingGeometry(.63,.78,24).rotateX(-Math.PI/2),material,
          e.x,terrain(e.x,e.z)+(arc?1.1:.085),e.z,1,1,1);
        if(arc)mesh.rotation.set(-1.03,actor?.angle??0,.42,'YXZ');
        particles.push({mesh,expires:performance.now()+390,type:e.kind,arc});
      }
    }
  }
  function resize(){
    renderer.shadowMap.enabled=mode===1;
    renderer.setPixelRatio(mode===1 ? Math.min(devicePixelRatio*1.17,1.55) : software ? 0.87 : 1);
    renderer.setSize(innerWidth,innerHeight,false);
    camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
    if(lawn)lawn.visible=mode===1;
  }
  addEventListener('resize',resize);resize();
  const look=new T.Vector3(),desired=new T.Vector3(),aim=new T.Vector3();
  let frame=0,last=performance.now(),preparing=false;
  function draw(now){
    requestAnimationFrame(draw);
    if(document.hidden||preparing||now-last<(target?(mode?15:31):software?950:77))return;
    const dt=Math.min(.115,(now-last)/1000);last=now;
    const f=1-Math.exp(-dt*14),t=now*.001;
    for(const a of entities.values()){
      const distance=Math.hypot(a.root.position.x-a.x,a.root.position.z-a.z);
      if(distance>7){
        onGround(a.root,a.x,a.z);
        if(a===target){frame=0;yaw=0;cue=null;}
      }
      a.root.position.x=T.MathUtils.lerp(a.root.position.x,a.x,f);
      a.root.position.z=T.MathUtils.lerp(a.root.position.z,a.z,f);
      const floor=terrain(a.root.position.x,a.root.position.z);
      a.root.position.y=T.MathUtils.lerp(a.root.position.y,a.y??floor,f);
      a.shadow.position.y=.025+floor-a.root.position.y;
      a.shadow.material.opacity=.23-Math.min(.13,Math.max(0,a.root.position.y-floor)*.13);
      a.root.rotation.y=angleMix(a.root.rotation.y,a.angle,f);
      a.root.visible=a===target||a.root.position.distanceToSquared(camera.position)<(mode?3600:1156);
      if(!a.root.visible)continue;
      if(a.figure){
        a.figure.tick(dt,distance,now,a.dead,a.root.position.distanceToSquared(camera.position)<2600,a.wind);
      }
    }
    npc.figure?.tick(dt,0,now,false,npc.root.position.distanceToSquared(camera.position)<2100);
    crystal.rotation.y=t*.6;crystal.position.y=1.04+Math.sin(t*1.8)*.1;
    halo.rotation.y=t*.2;marker.rotation.y=t;marker.position.y=2.75+Math.sin(t*2)*.15;
    objective.rotation.y=t;objective.children[0].position.y=Math.sin(t*2)*.15;
    embers.forEach(({mesh,phase,lift,spread})=>{
      mesh.position.set(Math.sin(phase+t*.9)*spread,((lift+t*.24)%1)*2.4+.43,Math.cos(phase+t*.9)*spread);
    });
    for(let i=particles.length-1;i>=0;i--){
      const p=particles[i],time=(p.expires-now)/390;
      if(time<=0){
        world.remove(p.mesh);p.mesh.material.dispose();
        if(!p.arc)p.mesh.geometry.dispose();
        particles.splice(i,1);continue;
      }
      const expansion=p.type==='summon'?5.2:p.type==='art'?2.65:p.arc ? .6 : 1.8;
      if(p.type!=='bolt')p.mesh.scale.setScalar(p.type==='fire'?1.26-time*.85:1+(1-time)*expansion);
      p.mesh.material.opacity=time*.71;
    }
    const locked=lockId===null?null:entities.get('e'+lockId);
    reticle.visible=Boolean(locked&&!locked.dead);
    if(reticle.visible){
      reticle.position.copy(locked.root.position);
      reticle.position.y+=locked.type==='boss'?1.36:.94;
    }
    if(target){
      const p=target.root.position,d=zoom*Math.cos(pitch);
      if(reticle.visible){
        const e=locked.root.position;
        const gap=Math.hypot(p.x-e.x,p.z-e.z);
        const offset=T.MathUtils.clamp(1.19-gap*.17,.24,.91);
        if(gap>.7)yaw=angleMix(yaw,Math.atan2(p.x-e.x,p.z-e.z)+offset,1-Math.exp(-dt*8));
      }
      desired.set(p.x+Math.sin(yaw)*d+Math.cos(yaw)*.54,p.y+1.58+zoom*Math.sin(pitch),p.z+Math.cos(yaw)*d-Math.sin(yaw)*.54);
      desired.y=Math.max(desired.y,terrain(desired.x,desired.z)+1.1);
      aim.set(p.x,p.y+1.31,p.z);
      if(reticle.visible){
        aim.lerp(reticle.position,.43);
        aim.y-=.28;desired.y+=.64;
      }
      else if(cue && now<cue.until)aim.lerp(cue.point,0.40*Math.min(1,(cue.until-now)/420));
      for(let t=.2;t<1;t+=.065){
        cameraProbe.set(p.x,p.y+1.51,p.z).lerp(desired,t);
        if(blocks(cameraProbe.x,cameraProbe.z,.14) && cameraProbe.y<terrain(cameraProbe.x,cameraProbe.z)+3.4){
          desired.set(p.x,p.y+1.59,p.z).lerp(desired,Math.max(.14,t-.08));break;
        }
      }
    }else if(region){
      desired.set(Math.sin(t*.09)*1.8,3.4,43);
      aim.set(-5,4.4,10);
    }else{
      desired.set(20+Math.sin(t*.16)*4,10.2,43+Math.cos(t*.16)*4);
      aim.set(-2,1.3,-22);
    }
    if(frame++===0){camera.position.copy(desired);look.copy(aim);}
    camera.position.lerp(desired,1-Math.exp(-dt*7));look.lerp(aim,1-Math.exp(-dt*12));
    if(reticle.visible)reticle.quaternion.copy(camera.quaternion);
    camera.lookAt(look);sky.position.copy(camera.position);
    if(mode){
      sun.target.position.copy(look);
      sun.position.copy(look).add(lightOffset);
    }
    region?.update(camera.position,mode);
    renderer.render(scene,camera);
  }
  requestAnimationFrame(draw);
  return {
    data,
    lock(id){lockId=id;},
    objective(point){
      objective.visible=Boolean(point);
      if(point){
        onGround(objective,point.x,point.z);
        objective.position.y+=2.32;
      }
    },
    orient(dx,dy){yaw-=dx*.007;pitch=T.MathUtils.clamp(pitch+dy*.004,-.22,.88);},
    zoom(d){zoom=T.MathUtils.clamp(zoom+d*.004,2.3,13);},
    vector(side,ahead){
      const enemy=entities.get('e'+lockId);
      const heading=enemy&&!enemy.dead&&target?Math.atan2(target.x-enemy.x,target.z-enemy.z):yaw;
      return [Math.cos(heading)*side-Math.sin(heading)*ahead,-Math.sin(heading)*side-Math.cos(heading)*ahead];
    },
    quality(){mode=1-mode;resize();return mode;},
    get light(){return mode===0;},
    async prepareFigures(path){
      preparing=true;
      try{await prepareFigures(path,region);}
      finally{preparing=false;}
      if(!npc.requested){
        npc.requested=true;
        equipFigure(npc,'guide',region);
      }
    },
    get stats(){return renderer.info.render;}
  };
}
