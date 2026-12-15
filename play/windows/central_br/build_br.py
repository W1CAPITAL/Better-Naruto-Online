"""Build a private, offline BR dashboard using the decoded PT resources supplied with the project."""
from pathlib import Path
import re, json, argparse
here=Path(__file__).resolve().parent
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def names(client):
    ns=load(client/'NinjaInfoCFG.json')
    sk=load(client/'SkillCFG.json')
    mapping=load(client/'NinjaSkill.json')
    rows={}
    entries={}
    states={1:'Flutuação',2:'Voo',3:'Queda',4:'Repelimento'}
    needs={1:'Queda',2:'Flutuação',3:'Voo',7:'Repelimento'}
    def add(k):
        s=sk.get(str(k))
        if not s or not s['name'] or s['type'] not in (0,1,2,3,4):return False
        desc=re.sub('<[^>]+>','',str(s.get('desc',''))).lower()
        # Two unrelated enumerations. Require explicit PT text as a second signal.
        trigger=next((needs[i]for i in s.get('beHitState1',[]) if i in needs and
                      re.search(r'persegue[^.]{0,70}?'+needs[i].lower(),desc)),None) if s['type']==1 else None
        result=next((states[i]for i in s.get('exStates',[]) if i in states and
                     states[i].lower() in desc and states[i]!=trigger),None)
        entries[str(k)]=[s['name'],s['type'],trigger,result,s.get('mp'),s.get('cd')]
        return True
    for i,element in enumerate(['Água','Fogo','Vento','Relâmpago','Terra'],1):
        prefix='20000'+str(i)
        ids=[k for k in sorted(sk) if k.startswith(prefix) and len(k)==8 and add(k)]
        rows['10000'+str(i)+'01']=['Main · '+element,ids]
    for k,m in sorted(mapping.items()):
        if k not in ns or not k.startswith('11') or not ns[k]['name'] or not m.get('normals'):continue
        ids=[str(i) for key in ('normals','specials','skills') for i in m.get(key,[]) if add(i)]
        if ids:rows[k]=[ns[k]['name'],list(dict.fromkeys(ids))]
    return rows,entries
def build(client,docs,output):
    farm=load(docs/'farm-regions-reference-063.json')
    know=load(docs/'knowledge-reference-063.json')
    people,skills=names(client)
    events=load(here/'br.json')
    assert len(events['events'])==19 and events['region']=='BR'
    data=dict(roster=people,skills=skills,announcement=events,est=farm['community_28d']['rows'],
              user=farm['user_farm']['rows'],video=farm['video_index'],
              sources={k:farm['sources'][k] for k in ['farm_forum','illusion','community_month','wpg','br_current','br_forum_current']},
              ref={k:know[k] for k in ['unlocks','magatamas','amulets','cave','outfit']})
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    output.write_text((here/'central.html').read_text(encoding='utf-8').replace('/*CATALOG*/',payload),encoding='utf-8')
    print(len(people),len(skills),sum(v[1]==1 and v[2]!=None for v in skills.values()),output.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for field in ['client','docs','output']:p.add_argument(field,type=Path)
    a=p.parse_args()
    build(a.client,a.docs,a.output)
