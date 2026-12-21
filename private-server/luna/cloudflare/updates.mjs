const project = 'W1CAPITAL/Better-Naruto-Online';
const prefix = 'luna-s1-v';

export function catalog(releases) {
  const packages = [];
  for (const r of releases) {
    if (r.draft || r.prerelease || !/^luna-s1-v\d+\.\d+\.\d+$/.test(r.tag_name)) continue;
    const files = {};
    for (const asset of r.assets || []) {
      const name = asset.name;
      if (!['Luna-S1.zip','Instalar-Luna-S1-BNO.exe'].includes(name)) continue;
      const url = 'https://github.com/'+project+'/releases/download/'+r.tag_name+'/'+name;
      if (asset.browser_download_url !== url || asset.state !== 'uploaded' ||
          !/^sha256:[0-9a-f]{64}$/.test(asset.digest) || !(asset.size>0)) continue;
      files[name]={url,sha256:asset.digest.slice(7),size:asset.size};
    }
    if (Object.keys(files).length===2) packages.push({version:r.tag_name.slice(prefix.length),files});
  }
  packages.sort((a,b)=>b.version.localeCompare(a.version,'en',{numeric:true}));
  return {channel:'stable',latest:packages[0]||null};
}

// Public release metadata is also served without the shared API rate limit.
async function published() {
  const opts=()=>({headers:{'User-Agent':'Luna-S1'},signal:AbortSignal.timeout(4500)});
  const current=await fetch('https://raw.githubusercontent.com/'+project+'/main/private-server/luna/VERSION',opts());
  if(!current.ok) throw new Error('version');
  const v=(await current.text()).trim();
  if(!/^\d{1,6}\.\d{1,6}\.\d{1,6}$/.test(v)) throw new Error('version');
  // VERSION reaches main before Actions has finished publishing both files.
  const [major,minor,patch]=v.split('.').map(Number);
  const result=await manifest(v,opts);
  if(result) return result;
  if(patch>0) {
    const previous=await manifest([major,minor,patch-1].join('.'),opts);
    if(previous) return previous;
  }
  throw new Error('release');
}

async function manifest(v,opts) {
  const tag_name=prefix+v;
  const root='https://github.com/'+project+'/releases/download/'+tag_name+'/';
  const res=await fetch(root+'luna-release.json',opts());
  if(res.status===404) return null;
  if(!res.ok) throw new Error('release');
  const data=await res.json();
  if(data.version!==v) throw new Error('manifest');
  const assets=data.assets.map(({name,size,digest})=>({
    name,size,digest,browser_download_url:root+name,state:'uploaded'
  }));
  const result=catalog([{tag_name,assets}]);
  if(!result.latest) throw new Error('files');
  return result;
}

export async function updates(request) {
  if (request.method !== 'GET') return new Response(null,{status:405});
  const key = new Request(new URL('/v1/updates',request.url));
  const cache=globalThis.caches?.default;
  const hit=await cache?.match(key).catch(()=>null);
  if (hit) return hit;
  try {
    let result;
    try {
      const r=await fetch('https://api.github.com/repos/'+project+'/releases?per_page=50',
        {headers:{'User-Agent':'Luna-S1','Accept':'application/vnd.github+json'},signal:AbortSignal.timeout(4500)});
      if (!r.ok) throw new Error('releases');
      result=catalog(await r.json());
    } catch {
      result=await published();
    }
    const response=Response.json(result,{headers:{'Cache-Control':'public, max-age=300'}});
    await cache?.put(key,response.clone()).catch(()=>{});
    return response;
  } catch {
    return Response.json({error:'catalog'},{status:503});
  }
}
