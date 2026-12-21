export const origin={x:0,z:43};
export const guide={x:6,z:32};
export const shrine={x:-12,z:28};
export const court={x:10,z:22};
export const bell={x:0,z:-45};
export const houses=[[11,37,1,-.34],[19,28,.81,-.63],[-19,37,.90,.49],[-22,24,.75,.68],[20,17,1.16,-1.34]];
export const towers=[[0,-56,3,7.2],[0,-67,2,12],
  ...[[-10,-50],[10,-50],[-10,-62],[10,-62]].map(([x,z])=>[x,z,1,1])];
export const trainingWall={x:9.8,z:16.27,width:11.94,depth:.47};
export const waymarks=[
  {x:-6,z:20,label:'Marco do Pátio'},
  {x:8,z:4,label:'Marco dos Juncos'},
  {x:-4,z:-19,label:'Marco do Desfiladeiro'}
];
let landscape;
// The desktop expedition runs in its own document, with its own ground and points.
export function setLandscape(map){
  landscape=map;
  for(const [key,point] of Object.entries({origin,shrine,guide,court,bell})){
    Object.assign(point,map[key]);
  }
  waymarks.forEach((point,i)=>Object.assign(point,map.waymarks[i]));
}
export const lanterns=[[-8,40],[8,32],[5,-42],...waymarks.map(mark=>[mark.x,mark.z])];
export const riverX=z=>-38+Math.sin(z*.075)*4.4+Math.cos(z*.036)*2.1;
export const inCourt=(x,z)=>x>3.3&&x<17&&z>15.4&&z<28;
export const range=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z);
export const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
export const rimPoint=angle=>[57*Math.sin(angle),-11+68*Math.cos(angle)];
const rim=(x,z)=>Math.hypot(x/57,(z+11)/68);
const seedRandom=seed=>()=>((seed=Math.imul(1664525,seed)+1013904223|0)>>>0)/4294967296;
const groveRandom=seedRandom(8251);
export const courtyardTrees=[[3.7,18.4],[16.8,23.9]];
export const forest=Array.from({length:225},(_,i)=>{
  const x=(groveRandom()-.5)*143,z=(groveRandom()-.68)*144;
  return {x,z,size:4+groveRandom()*5.5,angle:groveRandom()*Math.PI*2,autumn:i%4===0};
}).filter(({x,z})=>Math.abs(x)>8.5 && !inCourt(x,z) && !(z<-36&&Math.abs(x)<16) &&
  !houses.some(([a,b])=>Math.hypot(x-a,z-b)<6.4) && range({x,z},shrine)>4.5);
const trunks=[
  ...forest.map(({x,z,size})=>[x,z,size*.047]),
  ...courtyardTrees.map(([x,z])=>[x,z,.31]),
  ...lanterns.map(([x,z])=>[x,z,.26])
];
const grids=new Map();
const cell=(x,z)=>Math.floor(x/5)+100*Math.floor(z/5);
for(const trunk of trunks){
  const bucket=cell(trunk[0],trunk[1]);
  if(!grids.has(bucket))grids.set(bucket,[]);
  grids.get(bucket).push(trunk);
}
function smooth(n,a,b){
  const t=clamp((n-a)/(b-a),0,1);
  return t*t*(3-2*t);
}
export function terrain(x,z){
  if(landscape)return landscape.height(x,z);
  const trail=Math.exp(-((x-1.7*Math.sin(z*.13))**2)/30);
  const hills=Math.sin(x*.17+z*.09)*1.35+Math.cos(z*.12-x*.045)*1.05+Math.sin(x*.49)*.19;
  const ridge=Math.min(7,Math.max(0,(Math.abs(x)-30)*.27))*(.74+.26*Math.sin(z*.095));
  const creek=Math.exp(-((x-riverX(z))**2)/9);
  const patio=1-smooth(Math.max(Math.abs(x-10.2)/7.1,Math.abs(z-21.9)/6.5),1,1.46);
  const land=hills*(1-.8*trail)*Math.min(1,Math.hypot(x,z+53)/15)+ridge-creek*1.65;
  return land*(1-patio)+2.04*patio+6.5*smooth(rim(x,z),.96,1.05);
}
const footprints=[
  ...houses.map(([x,z,s,angle])=>[x,z,s*3.125,s*2.05,angle]),
  ...towers.flatMap(([x,z,count,d])=>Array.from({length:count},(_,i)=>[x+(i-(count-1)*.5)*d,z,1.1,1.05,0])),
  [trainingWall.x,trainingWall.z,trainingWall.width/2,trainingWall.depth/2,0],
  [bell.x,bell.z,.775,.70,0],
  ...[-1.55,1.55].map(x=>[-9+x*Math.cos(-.36),27-x*Math.sin(-.36),.28,.29,-.36])
].map(([x,z,w,d,angle])=>({x,z,w,d,c:Math.cos(angle),s:Math.sin(angle)}));
export function blocks(x,z,padding=0){
  if(landscape)return landscape.solid(x,z,padding);
  if(rim(x,z)>=1)return true;
  const bucket=cell(x,z);
  for(let row=-100;row<=100;row+=100)for(let col=-1;col<=1;col++){
    const nearby=grids.get(bucket+row+col);
    if(nearby)for(const [a,b,r] of nearby){
      const dx=x-a,dz=z-b,radius=r+padding;
      if(dx*dx+dz*dz<radius*radius)return true;
    }
  }
  return footprints.some(({x:a,z:b,w,d,c,s})=>{
    const dx=x-a,dz=z-b;
    return Math.abs(dx*c-dz*s)<w+padding && Math.abs(dx*s+dz*c)<d+padding;
  });
}
export function clearPath(a,b,padding=0){
  const steps=Math.ceil(range(a,b)/.38);
  for(let i=1;i<steps;i++){
    const t=i/steps;
    if(blocks(a.x+(b.x-a.x)*t,a.z+(b.z-a.z)*t,padding))return false;
  }
  return true;
}
