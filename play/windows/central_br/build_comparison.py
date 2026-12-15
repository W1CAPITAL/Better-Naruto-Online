"""Build the private, side-by-side PT showcase from two verified local art packs."""
from bno.motion import timeline
from pathlib import Path
from collections import defaultdict
import argparse
import xml.etree.ElementTree as ET

cli=argparse.ArgumentParser()
cli.add_argument("client",type=Path,help="Decoded PT XML, SkillCFG.json and Luta-ID.swf")
cli.add_argument("before",type=Path)
cli.add_argument("after",type=Path)
cli.add_argument("output",type=Path)
args=cli.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
import csv,json,base64,hashlib,math,zipfile
root=args.client
skills=json.loads((root/'SkillCFG.json').read_text(encoding='utf-8'))
eff={e.get('id'):Path(e.get('res','')).stem for e in ET.parse(root/'Effect.xml').getroot()}
action=ET.parse(root/'SkillAction.xml').getroot()
def group(g):
 out=defaultdict(list)
 for el in action:
  k=el.get('id','')
  if len(k)==8 and k.startswith(g) and el.get('attackAction'):
   out[el.get('attackAction')].append((k,skills.get(k,{}).get('name'),el.get('type'),[eff.get(i.get('id')) for i in el if i.tag=='SkillEffect']))
 return out
data={}
assets={}
rows=[]
fx=['zhihuozaishen','HEITUsdslb','OBT_huofengxianmingzhongda','HUONANbflw']
for k,m in enumerate(['10000101','13104401','10000201','13104402']):
 acts={}
 fps,public,clips=timeline((root/('Luta-'+m+'.swf')).read_bytes())
 ids={str(k):v for k,v in public.items()}

 xml=ET.parse(root/(m+'.xml'))
 v='Arte/Natal/Modelos/Luta-'+m+'.zip'
 z=[zipfile.ZipFile(l/v)for l in (args.before,args.after)]
 edits={tag for tag in public.values() if z[0].read(str(tag)+'.png')!=z[1].read(str(tag)+'.png')}
 used={}
 impacts={x.get('id'):[eff[v] for h in x if h.tag=='HitPointInfo' for key,v in h.attrib.items() if key.endswith('HitEffectId') and eff.get(v)] for x in action}
 for act,items in group('20000'+str(k//2+1)).items():
  if not act.startswith(('A_','SP_')):continue
  duration,layers=clips[act]
  mapped={ids[str(l[2])] for l in layers}
  hits=sorted(set(int(e.get('index'))for e in xml.find('./action[@name="'+act+'"]').iter('frame')if 'hit' in e.get('event','').split(',')))
  items=[(i,t,c,f+impacts.get(i,[])) for i,t,c,f in items]
  for skill,title,kind,files in items:
   rows.append([m,skill,title,act,duration,fps,','.join(map(str,hits)),len(mapped&edits),','.join(dict.fromkeys(f for f in files if f)),','.join(dict.fromkeys(f for f in files if f in fx))])
  names=' / '.join(dict.fromkeys(it[1] for it in items if it[1]))
  files=set(f for it in items for f in it[3] if f)
  changed=len(mapped&edits)
  lgs=[]
  for start,end,num,*pos in layers:
   tag=ids[str(num)]
   if tag not in used:
    pair=[]
    for zp in z:
     b=zp.read(str(tag)+'.png')
     h=hashlib.sha256(b).hexdigest()[:20]
     assets[h]=base64.b64encode(b).decode()
     pair.append(h)
    used[tag]=pair
   lgs.append([start,end,tag,*pos])
  acts[act]=dict(title=names,ids=[it[0]for it in items],frames=duration,layers=lgs,hits=hits,modified=changed,external=sorted(files.intersection(fx)),first=next((a for a,b,t,*_ in lgs if t in edits),0))
 for archive in z:archive.close()
 data[m]=dict(title=['Garra das Águas','Olho das Chamas'][k//2],fps=fps,actions=acts,images=used)
 print(m,len(acts),sum(x['modified']>0 for x in acts.values()))
for filename,heading,records in [('Jutsus.csv',['Modelo','Habilidade PT','Nome PT','Ação','Duração em quadros','FPS do clipe','Impactos (base 0)','Imagens do ator alteradas','Efeitos vinculados','Efeitos externos personalizados disponíveis no pacote'],rows)]:
 with open(args.output/filename,'w',encoding='utf-8-sig',newline='')as f:
  writer=csv.writer(f,delimiter=';');writer.writerow(heading);writer.writerows(records)
print('map',len(rows))
(args.output/'BNO-Jutsus-0.6.4.html').write_text(Path(__file__).with_name('compare.html').read_text(encoding='utf-8').replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/')).replace('__PNG__',json.dumps(assets)), encoding="utf-8")
