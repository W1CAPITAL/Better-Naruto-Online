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

export async function updates(request) {
  if (request.method !== 'GET') return new Response(null,{status:405});
  const key = new Request(new URL('/v1/updates',request.url));
  const cache=globalThis.caches?.default;
  const hit=await cache?.match(key);
  if (hit) return hit;
  try {
    const r=await fetch('https://api.github.com/repos/'+project+'/releases?per_page=50',
      {headers:{'User-Agent':'Luna-S1','Accept':'application/vnd.github+json'},signal:AbortSignal.timeout(4500)});
    if (!r.ok) throw new Error('releases');
    const response=Response.json(catalog(await r.json()),{headers:{'Cache-Control':'public, max-age=300'}});
    await cache?.put(key,response.clone());
    return response;
  } catch {
    return Response.json({error:'catalog'},{status:503});
  }
}
