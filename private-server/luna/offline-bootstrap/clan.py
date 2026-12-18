"""S1 custom main loadouts. Membership is a local ruleset, never inferred from skill names."""
from functools import lru_cache
import json
import re
from html import unescape
import unicodedata
from pathlib import Path
from local_protocol import catalog, MAIN_IDS
from world_data import xml_file
import packs

ROOT=Path(__file__).parent
# Exact character names in NinjaInfoCFG, matched only after we check their cards.
MEMBERS={
    'Aburame':('Shino','Torune Aburame'),
    'Akimichi':('Choji','Choza Akimichi'),
    'Hozuki':('Suigetsu','Gengetsu Hozuki','Mangetsu Hozuki'),
    'Hyuga':('Neji','Hinata'),
    'Inuzuka':('Kiba',),
    'Nara':('Shikamaru','Shikaku Nara'),
    'Sarutobi':('Konohamaru','Asuma','Hiruzen Sarutobi'),
    'Senju':('Tobirama Senju','Hashirama Senju','Tsunade'),
    'Uchiha':('Sasuke','Itachi Uchiha','Obito','Madara Uchiha'),
    'Uzumaki':('Naruto','Karin','Pain: Caminho Animal','Pain: Caminho Asura',
               'Pain: Caminho Humano','Pain: Caminho Naraka','Pain: Caminho Preta','Pain: Deva'),
    'Haruno':('Sakura',),
    'Shimura':('Danzou Shimura',),
    'Yuki':('Haku',),
    'Momochi':('Zabuza',),
    'Terumi':('Mei Terumi',),
    'Karatachi':('Yagura',),
    'Yūhi':('Kurenai',),
    'Yamanaka':('Ino','Fuu Yamanaka','Inoichi Yamanaka'),
    'Hatake':('Kakashi',),
    'Hoshigaki':('Kisame Hoshigaki',),
    'Kaguya':('Kimimaro',),
}
JOBS=('Água','Fogo','Vento','Relâmpago','Terra')
SLOTS=('special','normal','chase','passive','passive')


def family(title):
    plain=unicodedata.normalize('NFKD',title.casefold())
    plain=re.sub(r'\s*(?:\+\s*\d+|[ⅰ-ⅹ]+|i{1,3}|iv|v)\s*$', '',plain) if re.search(r'\+\d+$|\s+(?:i{1,3}|iv|v)$',plain) else plain
    return ''.join(c for c in plain if c.isalnum())


def overlaps(a,b):
    return a['base']==b['base'] or a['family']==b['family']


@lru_cache(maxsize=2)
def available(cards,signatures):
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    ninjas=catalog(cfg,'ninja_catalog')
    names={name:clan for clan,members in MEMBERS.items() for name in members}
    eligible={rid:row for rid,row in ninjas.items() if row['name'] in names
              and row['risingStarTatter'] in cards and rid not in MAIN_IDS}
    data={}
    wanted={}
    upgrades={}
    for row in xml_file(ROOT/cfg['ninja_skill_catalog']):
        rid=int(row.findtext('id'))
        if rid not in eligible:
            continue
        for tag in ('specials','normals','skills'):
            for element in row.findall(tag):
                if element.text and element.text.isdecimal():
                    sid=int(element.text)
                    wanted.setdefault(sid,[]).append((rid,tag,sid))
        # The ItemIds lists contain both breakthrough skill IDs and material pairs.
        # Only accept a standalone ID backed by an actual, visible skill of this type.
        for key,tag,index in [('normalItemIds','normals',0),('specialItemIds','specials',0),
                              *((f'skillItem{i+1}Ids','skills',i) for i in range(5))]:
            base=row.findall(tag)
            if index>=len(base) or not (base[index].text or '').isdecimal():
                continue
            for upgrade in row.findall(key):
                if (upgrade.text or '').isdecimal():
                    upgrades.setdefault(int(upgrade.text),[]).append((rid,tag,int(base[index].text)))
    candidates={}
    for sid in wanted.keys()|upgrades.keys():
        candidates[sid]=wanted.get(sid,[])+upgrades.get(sid,[])
    for row in xml_file(ROOT/cfg['skill_catalog']):
        sid=int(row.findtext('id'))
        if sid not in candidates or row.findtext('showIcon')!='1' or not row.findtext('name'):
            continue
        kind={'0':'normal','1':'chase','2':'special','3':'passive','4':'passive'}.get(row.findtext('type'))
        if not kind:
            continue
        for rid,tag,base in candidates[sid]:
            if tag!={'special':'specials','normal':'normals'}.get(kind,'skills'):
                continue
            ninja=eligible[rid]
            clan=names[ninja['name']]
            options=data.setdefault(clan,{})
            cost=int(row.findtext('mp') or 0)
            if not 0<=cost<=100:
                continue
            if not (row.findtext('iconId') or '').isdecimal():
                continue
            label=(ninja['name']+' '+(ninja['title'] or '')).strip()
            options.setdefault(sid,dict(id=sid,kind=kind,role=rid,source=label,card=int(ninja['risingStarTatter']),
                title=row.findtext('name'),icon_id=row.findtext('iconId'),base=base,
                family=family(row.findtext('name')),variant=sid!=base,
                desc=unescape(re.sub(r'<[^>]*>', '',row.findtext('desc') or '')).strip(),
                element=int(row.findtext('ninJutsuTypeList') or 0) if (row.findtext('ninJutsuTypeList') or '').isdigit() else 0,
                cost=cost,cd=max(0,int(row.findtext('cd') or 0)),
                entry=max(0,int(row.findtext('enterCd') or 0))))
    result={}
    for name,opts in sorted(data.items()):
        if not {'normal','special','passive'}<={o['kind'] for o in opts.values()}:
            continue
        # Prefer two different passives as the initial pair, before variants.
        ordered=sorted(opts.values(),key=lambda s:s['variant'])
        first=next(o for o in ordered if o['kind']=='passive')
        independent=next((o for o in ordered if o['kind']=='passive' and not overlaps(o,first)),None)
        if independent:
            ordered.remove(independent)
            ordered.insert(ordered.index(first)+1,independent)
        result[name]={o['id']:o for o in ordered}
    return result


def options(game):
    listed=packs.catalog(game)[0]
    # Eligibility is across the S1 catalog, independent of the player's current level.
    cards=frozenset(str(item) for row,pool in listed.values() if row['type']=='1' for _,item in pool)
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    keys=('ninja_catalog','ninja_skill_catalog','skill_catalog')
    return available(cards,tuple((ROOT/cfg[k]).stat().st_mtime_ns for k in keys))


def validate(game,choice,*,restore=False):
    if not isinstance(choice,dict) or set(choice)!={'clan','skills'}:
        raise ValueError('Escolha clã e técnicas do catálogo.')
    clan=choice['clan']
    skills=choice['skills']
    if not isinstance(clan,str) or clan not in options(game):
        raise ValueError('Clã indisponível no catálogo dos baús.')
    if not isinstance(skills,list) or len(skills)!=5 or any(type(x) is not int for x in skills):
        raise ValueError('O conjunto deve conter cinco espaços.')
    allowed=options(game)[clan]
    seen=set()
    result=[]
    for i,(sid,kind) in enumerate(zip(skills,SLOTS)):
        if not sid and i>=2:
            result.append(None)
            continue
        if i==4 and result[3] and sid in allowed and allowed[sid]['kind']=='passive' and overlaps(result[3],allowed[sid]):
            if restore:  # Older versions allowed two IDs of the same passive.
                result.append(None)
                continue
            raise ValueError('Essa passiva ou uma variação dela já está equipada.')
        if sid in seen or sid not in allowed or allowed[sid]['kind']!=kind:
            raise ValueError('Habilidade repetida, fora do clã ou no espaço errado.')
        seen.add(sid)
        result.append(allowed[sid])
    return result


def configure(game,category,choice):
    if type(category) is not int or not 1<=category<=len(MAIN_IDS):
        raise ValueError('Classe inválida.')
    visual=isinstance(choice,dict) and 'body' in choice
    if visual:
        if set(choice)!={'body','look','build','reset'} or type(choice['reset']) is not bool:
            raise ValueError('Seleção de personagem inválida.')
        body,look,reset=choice['body'],choice['look'],choice['reset']
        if type(body) is not int or not 1<=body<=len(MAIN_IDS) or type(look) is not int:
            raise ValueError('Aparência inválida.')
        choice=choice['build']
        if reset!=(choice is None) or (reset and look):
            raise ValueError('Conjunto inválido.')
    if choice is not None:
        validate(game,choice)
    with game.update_world() as (state,db):
        actual=db.execute('SELECT category FROM character WHERE id=1').fetchone()[0]
        if actual!=category:
            raise ValueError('A classe mudou. Abra novamente o criador.')
        if visual:
            if look and (not state.get('wardrobe_all') or len(game.benefits.wardrobe(game).get(look,()))<body):
                raise ValueError('Veste indisponível para este personagem.')
            if reset:
                state.pop('visual_body',None)
            else:
                state['visual_body']=body
            state.update(current_look=look,show_look=True)
            state.pop('appearance_until',None)
            state.pop('appearance',None)
        slot=str(MAIN_IDS[category-1])
        saved=state.setdefault('main_builds',{})
        if choice is None:
            saved.pop(slot,None)
        else:
            saved[slot]=choice


def active(game,state,ninja):
    choice=state.get('main_builds',{}).get(str(ninja))
    if not choice:
        return None
    skills=validate(game,choice,restore=True)
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    levels=[1,1,*cfg['local_talent_unlock_levels']['passive']]
    return [(skill,lv) for skill,lv in zip(skills,levels)]


def combat(game,state,ninja):
    skills=active(game,state,ninja)
    return [skill for skill,level in skills if skill and state['level']>=level] if skills else []


def bonus(game,state,role):
    # Local balance. Each passive grants 10% of the donor's five base attributes.
    from local_protocol import STAT_NAMES
    result=[0]*len(STAT_NAMES)
    for skill in combat(game,state,role):
        if skill['kind']=='passive':
            donor=game.ninja_definition(skill['role'])
            for i,key in enumerate(STAT_NAMES):
                result[i]+=int(donor['base'+key])//10
    return result
