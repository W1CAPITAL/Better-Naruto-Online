// Slice the imported structures at chest height, keeping doorways and alleys open.
export function streets(a){
  const size=4096,occupied=new Uint8Array(size*size);
  const column=x=>Math.floor((x+512)*4),row=z=>Math.floor((z+256)*4);
  function mark(x,z){
    const u=column(x),v=row(z);
    if(u>=0&&u<size&&v>=0&&v<size)occupied[v*size+u]=1;
  }
  const level=10.18;
  for(let i=0;i<a.length;i+=15){
    if((a[i+1]>level)===(a[i+6]>level)&&(a[i+1]>level)===(a[i+11]>level))continue;
    let x0,z0;
    for(let j=0;j<3;j++){
      const b=i+5*j,c=i+5*((j+1)%3);
      if((a[b+1]>level)===(a[c+1]>level))continue;
      const t=(level-a[b+1])/(a[c+1]-a[b+1]);
      const x=a[b]+(a[c]-a[b])*t,z=a[b+2]+(a[c+2]-a[b+2])*t;
      if(x0===undefined){x0=x;z0=z;continue;}
      const steps=Math.max(1,Math.ceil(Math.hypot(x-x0,z-z0)*6));
      for(let n=0;n<=steps;n++)mark(x0+(x-x0)*n/steps,z0+(z-z0)*n/steps);
    }
  }
  return (x,z,pad=0)=>{
    for(let v=row(z-pad);v<=row(z+pad);v++)
      for(let u=column(x-pad);u<=column(x+pad);u++)
        if(occupied[v*size+u])return true;
    return false;
  };
}
