import * as T from './play3d/ecos/lib/three.js';
import {streets} from './streets.js';

const base='/village/';
const offsetX=-6.5,offsetZ=189;
const point=(x,z)=>({x,z});
const maples=[[-5.9,39],[4.7,31],[-5.8,24],[5.7,16],[-6,4],[7,1],[-4.8,-8],[7,-14],[-5,-24],[7.8,-33]];
function festival(world,loader){
  const bark=loader.load('./art/cipreste-tabua.webp');
  const spray=loader.load('./art/bordo-ramo.webp');
  bark.colorSpace=spray.colorSpace=T.SRGBColorSpace;
  const leaves=new T.PlaneGeometry(1,1);
  const wood=new T.MeshLambertMaterial({map:bark,color:0x845035});
  const canopy=new T.InstancedMesh(leaves,new T.MeshBasicMaterial({map:spray,side:T.DoubleSide,alphaTest:.32}),maples.length*15);
  const dummy=new T.Object3D(),color=new T.Color();
  let index=0;
  for(const [x,z] of maples){
    const height=5.6+Math.sin(z)*.85;
    const trunk=new T.Mesh(new T.CylinderGeometry(.105,.27,height,11),wood);
    trunk.position.set(x,height*.5,z);trunk.castShadow=true;world.add(trunk);
    for(let i=0;i<15;i++){
      const a=i*2.4+z,r=i<4?.62:1.98;
      dummy.position.set(x+r*Math.cos(a),height+.9*Math.sin(a*2.4)-r*.24,z+r*Math.sin(a));
      dummy.rotation.set(-.22-.5*Math.sin(a),a,Math.cos(a)*.22);
      dummy.scale.set(5,3.48,1);dummy.updateMatrix();
      canopy.setMatrixAt(index,dummy.matrix);
      canopy.setColorAt(index++,color.setHex([0xffcc8a,0xff9064,0xffefb9,0xdb8e83][i%4]));
    }
  }
  world.add(canopy);
  const shade=new T.MeshStandardMaterial({color:0xe34420,emissive:0xc22b0a,emissiveIntensity:.46});
  const frame=new T.MeshLambertMaterial({color:0x46252a});
  const lantern=new T.LatheGeometry(Array.from({length:27},(_,n)=>{
    const a=(n/26-.5)*2.6;
    return new T.Vector2(.208*Math.cos(a)+(n%2)*.009,.296*Math.sin(a));
  }),16);
  const cap=new T.CylinderGeometry(.108,.108,.052,14);
  for(const z of [39,26,12,-8,-29]){
    const ends=[-8.4,0,8.4].map(x=>new T.Vector3(x,4.5+.022*x*x,z));
    world.add(new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(ends),28,.014,4),frame));
    for(let x=-6;x<=6;x+=1.5){
      const y=4.17+.022*x*x;
      const lamp=new T.Mesh(lantern,shade);lamp.position.set(x,y,z);world.add(lamp);
      for(const sign of [-1,1]){
        const rim=new T.Mesh(cap,frame);rim.position.set(x,y+.3*sign,z);world.add(rim);
      }
    }
  }
  const shadows=new T.Mesh(new T.PlaneGeometry(18,94).rotateX(-Math.PI/2),
    new T.ShadowMaterial({opacity:.38,color:0x161532,depthWrite:false}));
  shadows.position.set(0,.017,1);shadows.receiveShadow=true;world.add(shadows);
}

export async function buildVillage(){
  const cards=await fetch(base+'portraits.json').then(r=>r.ok?r.json():[]).catch(()=>[]);
  const portraits=Object.fromEntries(['mystic','ember','scout','storm','warden','guide','cadet']
    .map((key,i)=>[key,/^\d{8}$/.test(cards[i])?base+cards[i]+'.png':'']));
  const index=await fetch(base+'aldeia.json');
  if(!index.ok)throw Error('Importe os arquivos da vila.');
  const {chunks,textures}=await index.json();
  const source=await fetch(base+'aldeia.gz');
  const stream=source.body.pipeThrough(new DecompressionStream('gzip'));
  const bytes=new Float32Array(await new Response(stream).arrayBuffer());
  if(bytes.length!==chunks.reduce((n,[,count])=>n+count*5,0))throw Error('Geometria incompleta.');
  const walls=streets(bytes);
  const groups=[];
  let start=0;
  for(const [tex,count] of chunks){
    const end=start+count*5;
    const array=bytes.subarray(start,end);
    start=end;
    const bounds=new T.Box3();
    const data=new T.InterleavedBuffer(array,5);
    const positions=new T.InterleavedBufferAttribute(data,3,0);
    bounds.setFromBufferAttribute(positions);
    if(bounds.max.y<3||bounds.min.y>65)continue;
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',positions);
    geometry.setAttribute('uv',new T.InterleavedBufferAttribute(data,2,3));
    geometry.boundingBox=bounds;
    geometry.boundingSphere=bounds.getBoundingSphere(new T.Sphere());
    groups.push({geometry,bounds,tex,mesh:null});
  }
  const mats=new Map(),loader=new T.TextureLoader();
  const earth=loader.load('./art/mata-difusa.webp');
  earth.wrapS=earth.wrapT=T.RepeatWrapping;
  earth.colorSpace=T.SRGBColorSpace;earth.anisotropy=4;
  function surface(id){
    if(!mats.has(id)){
      const map=id>=0&&id<textures?loader.load(base+id+'.webp'):null;
      if(map){
        map.colorSpace=T.SRGBColorSpace;
        map.wrapS=map.wrapT=T.RepeatWrapping;
      }
      const material=new T.MeshBasicMaterial({map,alphaTest:.48,color:map?0xfff4e9:0xad9471,side:T.DoubleSide,toneMapped:false});
      material.onBeforeCompile=shader=>{
        shader.uniforms.trail={value:earth};
        shader.vertexShader='varying vec3 villagePoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',
          '#include <begin_vertex>\n villagePoint=(modelMatrix*vec4(position,1.)).xyz;');
        shader.fragmentShader='uniform sampler2D trail;varying vec3 villagePoint;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
          #include <map_fragment>
          vec3 n=normalize(cross(dFdx(villagePoint),dFdy(villagePoint)));
          float sun=max(0.,dot(n,normalize(vec3(-.61,.61,.43))));
          float street=1.-smoothstep(0.,1.25,abs(villagePoint.y));
          float lane=abs(villagePoint.x+.29*villagePoint.z+1.6*sin(villagePoint.z*.31));
          float shade=street*smoothstep(3.,9.,lane);
          vec3 tinted=diffuseColor.rgb*vec3(.59,.70,.90);
          diffuseColor.rgb=mix(tinted,diffuseColor.rgb*vec3(1.16,1.04,.91),
            clamp(.31+sun*.92-shade*.77,0.,1.));
          diffuseColor.rgb*=.82+.18*smoothstep(.02,1.52,villagePoint.y)+.1*street;
          vec2 uv=villagePoint.xz;
          vec3 gravel=texture2D(trail,uv*.24).rgb;
          float detail=dot(gravel,vec3(.32,.56,.12));
          float road=1.-smoothstep(2.85,5.25,abs(uv.x)+.61*sin(uv.y*.53)+detail*1.72);
          float shadow=.36+.64*smoothstep(.05,.37,texture2D(trail,uv*.06+vec2(.2,.38)).g);
          vec3 dust=vec3(.49,.345,.215)*(.59+1.82*detail);
          vec3 soil=mix(gravel*vec3(.86,.88,.75),dust,road);
          diffuseColor.rgb=mix(diffuseColor.rgb,soil*mix(vec3(.41,.52,.76),vec3(1.22,1.09,.96),shadow),
            street*abs(n.y)*.92);
        `);
      };
      mats.set(id,material);
    }
    return mats.get(id);
  }
  const district=new T.Group();
  district.position.set(-offsetX,-9.31,-offsetZ);
  const probe=new T.Vector3();
  const last=new T.Vector3(Infinity,0,0);
  let previousMode=null;
  return {
    portraits,
    names:{warden:'Punho de Pedra',scout:'Dançarina dos Ventos',ember:'Olho das Chamas',
      storm:'Lâmina das Trevas',mystic:'Garra das Águas'},
    intro:'Naruto · O pergaminho da Academia sumiu! Enquanto procuro as pegadas, mostre ao Sasuke que você dá conta da missão.',
    afterDuel:'Sasuke · Ouvi o sino três vezes. Encontre os mascarados antes que queimem o pergaminho.',
    afterPatrol:'O pergaminho revela um selo em cada uma das três lanternas. Examine as lanternas com E.',
    summoned:'O ladrão saiu de trás do sino. Os dois ecos protegem a sua fuga.',
    ending:'Naruto · Os nomes dos formandos estão a salvo. Leve esta insígnia da aldeia. +12 de vida máxima.',
    sealsRequired:true,
    origin:point(0,43),shrine:point(-4,29),guide:point(1.8,34),court:point(0,22),
    bell:point(0,-36),boss:point(2,-30),patrol:point(0,1),
    raiders:[[2,5],[-3,-6],[4,-18],[-1,-24],[17,-4],[-24,2]],
    waymarks:[{...point(-3,21),label:'Selo da Academia'},{...point(6,-3),label:'Selo da Rua Leste'},
      {...point(6,-29),label:'Selo da Muralha'}],
    height:()=>0,
    solid(x,z,pad){
      return walls(x+offsetX,z+offsetZ,pad)||maples.some(([a,b])=>(a-x)**2+(b-z)**2<(.23+pad)**2)||
        Math.abs(x)<.78+pad&&Math.abs(z+36)<.7+pad;
    },
    install(world){world.add(district);festival(world,loader);},
    update(camera,mode){
      if(previousMode===mode&&camera.distanceToSquared(last)<4)return;
      last.copy(camera);previousMode=mode;
      probe.copy(camera).sub(district.position);
      const radius=mode?114:55;
      for(const group of groups){
        const visible=group.bounds.distanceToPoint(probe)<radius;
        if(visible&&!group.mesh){
          group.mesh=new T.Mesh(group.geometry,surface(group.tex));
          district.add(group.mesh);
        }
        if(group.mesh)group.mesh.visible=visible;
      }
    }
  };
}
