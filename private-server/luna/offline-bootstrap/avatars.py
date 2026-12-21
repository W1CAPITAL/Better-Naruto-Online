"""Named looks for an existing Luna character. Inventory and XP stay on the account."""
import re
from copy import deepcopy

BASE='Original'
ZERO='Zero Four'
# The local selector and Flash use the same two fashion IDs; no class skin is loaded.
# Creator-only sentinel. Never send this option as a Flash wardrobe ID.
ONSEN=0x7fffffff
RESORT={13100201:('Traje de banho','Swim'),13101801:('Yukata de verão','Summer'),ONSEN:('Onsen','OnsenWorld')}
LIMIT=12


def snapshot(state,key,category):
    return deepcopy(dict(body=state.get('visual_body',category),
                         look=state.get('current_look',0) if state.get('show_look',True) else 0,
                         style=state.get('portrait_style'),build=state.get('main_builds',{}).get(key),
                         equipped=state.get('talents',{}).get(key,{}).get('pets',[0,0])))


def profiles(state,key,category):
    current=snapshot(state,key,category)
    active=state.get('avatar_slot',{}).get(key)
    if not active:
        active='Meu personagem' if current['style'] or current['build'] else BASE
    default=dict(body=category,look=0,style=None,build=None,equipped=list(current['equipped']))
    entries={BASE:default,ZERO:dict(default,body=3,build=current['build'])}
    entries.update(deepcopy(state.get('avatars',{}).get(key,{})))
    entries[active]=current
    if active==ZERO and state.get('zero_swim') and not entries[ZERO].get('look'):
        entries[ZERO]['look']=ONSEN
    if entries[ZERO].get('look') not in RESORT:
        entries[ZERO]['look']=0
    return active,entries


def switch(state,key,category,name,body,style,donor):
    if (not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9À-ÖØ-öø-ÿ _-]{1,24}',name)
            or not name.strip() or name!=name.strip()):
        raise ValueError('Nome de personagem inválido.')
    if donor or (name in (BASE,ZERO) and style is not None) or (name==ZERO and body!=3):
        raise ValueError('O retrato padrão deve permanecer inteiro.')
    active,entries=profiles(state,key,category)
    if any(k!=name and k.casefold()==name.casefold() for k in entries):
        raise ValueError('Já existe um personagem com esse nome.')
    if name not in entries and len(entries)>=LIMIT+2:
        raise ValueError('A classe já tem doze personagens personalizados.')
    state.setdefault('avatars',{}).setdefault(key,{})[active]=entries[active]
    state.setdefault('avatar_slot',{})[key]=name
