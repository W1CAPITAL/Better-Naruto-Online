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
                buffs=re.findall(r'\b4[0-9]{7}\b',row.findtext('buffIds') or ''),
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
        for skill in opts.values():
            # Local progression. Setup cost, cooldown and upgrades increase the tier.
            text=skill['desc'].lower()
            effects=sum(token in text for token in ('confusão','imobil','veneno','paralis','escudo','cura','chamas','repelimento','combo','queda','imun','todos','equipe','crítico','alvos'))
            score=skill['cost']//20+skill['entry']+skill['cd']+effects+int(skill['variant'])*3
            skill['weight']=score
            skill['unlock']=(1,10,25,40,55)[min(4,score//2)]
        for kind in set(x['kind'] for x in opts.values()):
            min((x for x in opts.values() if x['kind']==kind),key=lambda x:x['weight'])['unlock']=1
        ordered=sorted(opts.values(),key=lambda s:(s['weight'],s['variant'],s['id']))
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
        if i==4 and sid in allowed and allowed[sid]['kind']=='chase':
            kind='chase'
            if result[2] and overlaps(result[2],allowed[sid]):
                raise ValueError('Essa perseguição já está equipada.')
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


def valid_style(value):
    limits=(4,4,3,7,5,6,6)
    return isinstance(value,list) and len(value)==len(limits) and all(
        type(n) is int and 0<=n<high for n,high in zip(value,limits))


def configure(game,category,choice):
    if type(category) is not int or not 1<=category<=len(MAIN_IDS):
        raise ValueError('Classe inválida.')
    import avatars
    avatar=None
    visual=isinstance(choice,dict) and 'body' in choice
    if visual:
        avatar=choice.get('avatar')
        if set(choice)-{'style','donors','gear','pets','avatar','swim'}!={'body','look','build','reset'} or type(choice['reset']) is not bool:
            raise ValueError('Seleção de personagem inválida.')
        body,look,reset=choice['body'],choice['look'],choice['reset']
        if type(body) is not int or not 1<=body<=len(MAIN_IDS) or type(look) is not int:
            raise ValueError('Aparência inválida.')
        donor=choice.get('donors')
        if donor is not None and (type(donor) is not int or donor not in range(6)):
            raise ValueError('Modelo de cabeça inválido.')
        transfers=choice.get('gear',[])
        pets=choice.get('pets')
        update_style='style' in choice
        style=choice.get('style')
        if style is not None and (not valid_style(style) or reset):
            raise ValueError('Retrato inválido.')
        swim=choice.get('swim')
        choice=choice['build']
        if (reset and (choice is not None or look)) or (not reset and choice is None and avatar is None):
            raise ValueError('Conjunto inválido.')
    if choice is not None:
        validate(game,choice)
    with game.update_world() as (state,db):
        actual=db.execute('SELECT category FROM character WHERE id=1').fetchone()[0]
        if actual!=category:
            raise ValueError('A classe mudou. Abra novamente o criador.')
        slot=str(MAIN_IDS[category-1])
        if visual:
            if avatar is not None:
                if not update_style or (reset and avatar!=avatars.BASE):
                    raise ValueError('Perfil inválido.')
                avatars.switch(state,slot,category,avatar,body,style,donor)
                if avatar==avatars.ZERO and swim is not None:
                    if type(swim) is not bool:
                        raise ValueError('Veste inválida.')
                    state['zero_swim']=swim
            zero=state.get('avatar_slot',{}).get(slot)==avatars.ZERO
            if zero:
                if swim is True and look==0:
                    look=avatars.ONSEN
                state['zero_swim']=look==avatars.ONSEN
            if zero and (body!=3 or (look!=0 and look not in avatars.RESORT)):
                raise ValueError('A Zero Four usa apenas o traje padrão, o de banho ou o de verão.')
            if not zero and look and (not state.get('wardrobe_all') or len(game.benefits.wardrobe(game).get(look,()))<body):
                raise ValueError('Veste indisponível para este personagem.')
            if reset:
                state.pop('visual_body',None)
                state.pop('portrait_style',None)
            else:
                state['visual_body']=body
                if update_style:
                    if style is None:
                        state.pop('portrait_style',None)
                    else:
                        state['portrait_style']=style
            if reset or donor is not None:
                state['head_model']=0 if reset else donor
            if transfers:
                import equipment
                team=game.formation(state,game.roster())
                if transfers==[[-1,0]]:
                    state['manual_gear']={}
                    equipment.distribute(game,state,team)
                else:
                    equipment.apply_drag(state,team,transfers)
            if pets is not None:
                if (not isinstance(pets,list) or len(pets)!=2 or any(type(p) is not int or
                        (p!=0 and str(p) not in state.get('summons',{})) for p in pets)):
                    raise ValueError('Invocação indisponível.')
                if pets[0] and not game.supplies.table('SummonMonster')[pets[0]].findtext('majorKathaSkill'):
                    raise ValueError('Escolha uma invocação com esotérica.')
                state.setdefault('talents',{}).setdefault(str(MAIN_IDS[category-1]),{}).update(pets=pets)
            state.update(current_look=0 if zero and look==avatars.ONSEN else look,show_look=True)
            state.pop('appearance_until',None)
            state.pop('appearance',None)
        state.get('talent_grids',{}).pop(slot,None)
        saved=state.setdefault('main_builds',{})
        if choice is None:
            saved.pop(slot,None)
        else:
            saved[slot]=choice
        state['skill_order']=2
        if avatar is not None:
            state['avatars'][slot][avatar]=avatars.snapshot(state,slot,category)


def active(game,state,ninja):
    choice=state.get('main_builds',{}).get(str(ninja))
    if not choice:
        return None
    skills=validate(game,choice,restore=True)
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    levels=[1,1,*cfg['local_talent_unlock_levels']['passive']]
    pool=options(game)[choice['clan']]
    result=[]
    for i,(skill,lv) in enumerate(zip(skills,levels)):
        if skill and skill['unlock']>state['level'] and i<2:
            skill=next(x for x in pool.values() if x['kind']==SLOTS[i] and x['unlock']==1)
        result.append((skill,max(lv,skill['unlock'] if skill else 1)))
    return result


def talent_grid(game,state,role):
    """Keep the indices stable when the native window submits several changes."""
    key=str(role)
    build=state.get('main_builds',{}).get(key)
    if not build:
        return None
    chosen=validate(game,build,restore=True)
    pool=options(game)[build['clan']]
    previous=state.get('talent_grids',{}).get(key,[]) if state.get('skill_order')==2 else []
    result=[]
    second_chase=chosen[4] and chosen[4]['kind']=='chase'
    for i,kind in enumerate(SLOTS):
        skill=chosen[i]
        if i==4 and second_chase:
            kind='chase'
        if len(previous)==5 and all(sid in pool and pool[sid]['kind']==kind for sid in previous[i]):
            if not skill or skill['id'] in previous[i]:
                result.append(previous[i])
                continue
        other=(chosen[6-i] if i in (2,4) else None) if second_chase else (chosen[7-i] if i>=3 else None)
        rows=[s for s in pool.values() if s['kind']==kind and (not other or not overlaps(s,other))]
        # Distinct names first. Give the two passive rows different starting points.
        rows.sort(key=lambda x:(x['weight'],x['id']))
        # Preserve equipped choices, and keep the lowest tier available.
        if i==4 and len(rows)>4:
            rows=rows[:1]+rows[3:]+rows[1:3]
        items=[skill] if skill else []
        for variants in (False,True):
            for candidate in rows:
                if len(items)>=4:
                    break
                if candidate in items or (not variants and any(overlaps(candidate,x) for x in items)):
                    continue
                items.append(candidate)
        items.sort(key=lambda item:(item['unlock'],item['weight'],item['id']))
        result.append([s['id'] for s in items])
    return result


def choose_in_grid(game,state,role,selected,supplied):
    key=str(role)
    rows=talent_grid(game,state,role)
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    levels=[1,1,*cfg['local_talent_unlock_levels']['passive']]
    build=state['main_builds'][key]
    previous=validate(game,build,restore=True)
    ids=[s['id'] if s else 0 for s in previous]
    for i,col in enumerate(selected):
        if i>=2 and i-2 not in supplied or not rows[i] or state['level']<levels[i]:
            continue
        if type(col) is not int or not 0<=col<len(rows[i]):
            raise ValueError('Coluna de talento indisponível para o clã.')
        pick=options(game)[build['clan']][rows[i][col]]
        if pick['unlock']>state['level'] and pick['id']!=ids[i]:
            raise ValueError(f"Este talento requer nível {pick['unlock']}.")
        ids[i]=pick['id']
    new=dict(clan=build['clan'],skills=ids)
    validate(game,new)
    if state.get('skill_order')!=2:
        state['talent_grids']={}
    state['skill_order']=2
    state.setdefault('talent_grids',{})[key]=rows
    state['main_builds'][key]=new


def combat(game,state,ninja):
    skills=active(game,state,ninja)
    return [skill for skill,level in skills if skill and state['level']>=level] if skills else []


def bonus(game,state,role):
    # Local balance. Each passive grants 10% of the donor's five base attributes.
    from local_protocol import STAT_NAMES
    from native_fight import TRIGGERED_PASSIVES
    result=[0]*len(STAT_NAMES)
    for skill in combat(game,state,role):
        if skill['kind']=='passive' and skill['id'] not in TRIGGERED_PASSIVES:
            donor=game.ninja_definition(skill['role'])
            for i,key in enumerate(STAT_NAMES):
                result[i]+=int(donor['base'+key])//10
    return result
