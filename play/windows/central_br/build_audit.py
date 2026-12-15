"""Create a private browser index. Parse only PT battle paths from an exported ZIP."""
import argparse
import csv
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from build_br import names, load

PATH = re.compile(r'(?:resources/)?(PT_NarutoAlpha[0-9.]+Build[0-9]+)/(assets/battle/(?:role/left|effect|video)/[a-z0-9_./-]+\.(?:swf|flv))', re.I)


def baseline(archive):
    found = {}
    with zipfile.ZipFile(archive) as source:
        for item in source.infolist():
            match = PATH.fullmatch(item.filename)
            if not match or not item.file_size or '..' in item.filename:
                continue
            build, path = match.groups()
            found.setdefault(path.lower(), []).append([build, item.file_size, '%08x' % item.CRC])
    return found


def records(folder, roster):
    people, _ = names(folder)
    skills = load(folder/'SkillCFG.json')
    xml = ElementTree.parse(folder/'SkillAction.xml').getroot()
    fx = {e.get('id'): e.get('res', '').replace('\\', '/') for e in ElementTree.parse(folder/'Effect.xml').getroot()}
    with roster.open(encoding='utf-8-sig') as f:
        reader = csv.reader(f, delimiter=';')
        next(reader)
        models = {row[0]: row[1] for row in reader if row[2] in ('Direta','Compartilhada') and re.fullmatch('[1-9][0-9]{7}', row[1])}
    links = {}
    for unit, (_, codes) in people.items():
        for code in codes:
            links.setdefault(code, []).append(unit)
    # Two wardrobe models verified against the standard protagonist timelines.
    for outfit, unit in [('13104401','10000101'),('13104402','10000201')]:
        people[outfit] = [people[unit][0]+' · veste',people[unit][1]]
        models[outfit] = outfit
        for code in people[unit][1]:
            links.setdefault(code, []).append(outfit)
    actions = {}
    for node in xml:
        key = node.get('id','')
        if not key.isdigit():
            continue
        references = []
        def attach(kind, src, code=''):
            if src and src.lower().startswith('assets/battle/') and '..' not in src:
                entry = [kind, src, code]
                if entry not in references:
                    references.append(entry)
        attach('Cena', node.get('videoUrl','').replace('\\','/'))
        charge = node.get('skillIdleEffectId','')
        attach('Preparo',fx.get(charge),charge)
        for child in node:
            if child.tag in ('FullScreenEffect','SkillEffect'):
                code = child.get('id')
                attach('Tela' if child.tag=='FullScreenEffect' else 'Efeito',fx.get(code),code)
            if child.tag=='HitPointInfo':
                for attr in ('majorHitEffectId','minorHitEffectId'):
                    code = child.get(attr)
                    attach('Impacto',fx.get(code),code)
        if not references and not node.get('attackAction'):
            continue
        actions[key]=[skills.get(key,{}).get('name') or 'Sem nome PT',node.get('attackAction',''),references]
    units = {k:[v[0],models.get(k,''),list(dict.fromkeys(i for i in v[1] if i in actions))] for k,v in people.items()}
    units['0']=['Técnicas sem vínculo confirmado','',[k for k in actions if k not in links]]
    return units, actions


def build(folder, roster, archive, output):
    units, actions = records(folder, roster)
    data = dict(units=units, actions=actions, base=baseline(archive))
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    html=Path(__file__).with_name('audit.html').read_text(encoding='utf-8')
    output.write_text(html.replace('/*INDEX*/',payload),encoding='utf-8')
    print(len(units)-1,len(actions),len(data['base']),output.stat().st_size)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for field in ('folder','roster','archive','output'):
        parser.add_argument(field,type=Path)
    build(**vars(parser.parse_args()))
