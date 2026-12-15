"""Offline inspection of the two supplied casting effects against the PT move schedule."""
import argparse
import base64
import json
from pathlib import Path
import zipfile
from xml.etree import ElementTree
from bno.motion import timeline
from .skill_layers import decode


def build(client, art, donors, output):
    actions={e.get('id'):e for e in ElementTree.parse(client/'SkillAction.xml').getroot()}
    effects={e.get('id'):e for e in ElementTree.parse(client/'Effect.xml').getroot()}
    data={'actors':{},'fx':{},'images':{}}
    bg=art/'Arenas'/'Natal 10027 Rio da lua.jpg'
    data['scene']=base64.b64encode(bg.read_bytes()).decode('ascii')
    for code, models, cue in [('20000116',['10000101','13104401'],'2088'),
                              ('20000212',['10000201','13104402'],'2195')]:
        skill=actions[code]
        details=effects[cue]
        if [tag.get('id') for tag in skill if tag.tag=='SkillEffect']!=[cue]:
            raise ValueError('Vínculo da técnica alterado')
        name=skill.get('attackAction')
        file=donors/Path(details.get('res')).name
        clip=data['fx'][cue]=decode(file,details.get('frontAction'))
        clip['pos']=[float(v)for v in details.get('pos').split(',')]
        for m in models:
            xml=ElementTree.parse(client/(m+'.xml'))
            action=xml.find('./action[@name="'+name+'"]')
            def marks(key):
                return sorted({int(e.get('index')) for e in action.iter('frame') if key in e.get('event','').split(',')})
            start,=marks('playSkillEffect')
            fps,ids,clips=timeline((client/('Luta-'+m+'.swf')).read_bytes())
            if fps!=clip['fps']:
                raise ValueError('Taxas de quadros divergentes')
            actor=data['actors'][m]=dict(code=code,cue=cue,start=start,hits=marks('hit'))
            images=data['images'][m]={}
            with zipfile.ZipFile(art/'Natal'/'Modelos'/('Luta-'+m+'.zip'))as z:
                for label,key in [('cast',name),('idle','C_idle')]:
                    duration,layers=clips[key]
                    actor[label]=dict(length=duration,layers=layers)
                    for row in layers:
                        num=row[2]
                        images[num]=base64.b64encode(z.read(str(ids[num])+'.png')).decode('ascii')
    template=Path(__file__).with_name('stage.html').read_text(encoding='utf-8')
    payload=json.dumps(data,separators=(',',':')).replace('<','\\u003c')
    output.write_text(template.replace('/*STAGE*/',payload),encoding='utf-8')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('client','art','donors','output'):
        cli.add_argument(name,type=Path)
    build(**vars(cli.parse_args()))
