"""Map selected battle cues onto the local main actor. No donor images are used."""
from copy import copy
from functools import lru_cache
from xml.etree import ElementTree as ET
import struct
import mme_data
from zero_four import unpack
from world_data import xml_file


@lru_cache(maxsize=2)
def _catalog(action_file,frame_file):
    actions={int(a.get('id')):a.get('attackAction') for a in xml_file(action_file)
             if a.get('id','').isdecimal() and a.get('attackAction')}
    models={}
    for row in xml_file(frame_file):
        for item in row.findall('FrameInfoList'):
            models.setdefault(int(item.findtext('SkillId')),[]).append(int(row.findtext('NinjaId')))
    return actions,models


@lru_cache(maxsize=48)
def _timeline(path):
    from run import localize_swf
    tags=unpack(localize_swf(path.read_bytes()))
    xml=next(v[6:] for t,v in tags if t==87 and v[6:14]==b'<actions')
    tracks={}
    for action in ET.fromstring(xml).findall('action'):
        frames=list(action.iter('frame'))
        if not frames:
            continue
        length=max(int(f.get('index'))+int(f.get('length','1')) for f in frames)
        events={}
        for f in frames:
            if f.get('event'):
                events.setdefault(int(f.get('index')),[]).extend(f.get('event').split(','))
        if 0<length<=600 and any('hit' in cues for cues in events.values()):
            tracks[action.get('name')]=(length,tuple((i,','.join(v)) for i,v in sorted(events.items())))
    return tracks


def plan(game,skills):
    from native_fight import catalog_skills
    asset=game.world_data().asset
    names,models=_catalog(asset('assets/battle/SkillAction.xml'),asset('config/battleFrameData/skill_frame.xml'))
    result=[]
    used={}
    for skill in skills:
        sid=skill['id']
        ref=int(catalog_skills()[sid].findtext('resId') or sid)
        name=names.get(ref)
        if not name or not name.startswith(('A_','SP_')):
            continue
        # Some rarities share the base model. Only accept a model actually
        # listed for this resource and containing the expected hit marker.
        for model in sorted(models.get(ref,()),key=lambda rid:rid!=skill['role']):
            try:
                track=_timeline(asset(f'assets/battle/role/left/{model}.swf')).get(name)
            except (OSError,ValueError,StopIteration,ET.ParseError):
                continue
            if not track:
                continue
            if name in used and used[name]!=track:
                # One actor may have two pursuits named SP_skill1. Only share
                # a timeline with the same sequence of effect and hit cues.
                def markers(t):
                    return [v for _,vs in t[1] for v in vs.split(',') if not v.startswith('playShake')]
                if markers(used[name])!=markers(track):
                    break
                track=used[name]
            used[name]=track
            result.append((sid,name,skill['kind'],track))
            break
    return tuple(result)


def _adapt(action,xml_action,name,track):
    # Keep pose coordinates and actual bitmap references from the main.
    # Retiming the actor must not move the attack's impact/effect frames.
    length,cues=track
    cues=dict(cues)
    adapted=copy(action)
    adapted['name']=name
    layers=copy(action['layerDatas'])
    layers.clear()
    adapted['layerDatas']=layers
    new_xml=ET.Element('action',dict(xml_action.attrib,name=name))
    for layer in action['layerDatas'].values():
        xml_layer=xml_action.find(f"layer[@id='{layer['id']}']")
        if xml_layer is None:
            raise ValueError('Camada ausente na animação')
        originals={int(f.get('index')):f for f in xml_layer.findall('frame')}
        template=list(layer['frameDatas'].values())
        if not template:
            continue
        dest=copy(layer)
        xml_dest=ET.SubElement(new_xml,'layer',xml_layer.attrib)
        output=copy(layer['frameDatas'])
        output.clear()
        dest['frameDatas']=output
        for index in range(length):
            original=template[min(len(template)-1,index*len(template)//length)]
            frame=copy(original)
            event=cues.get(index,'') if not layers else ''
            events=copy(original['events'])
            events.clear()
            events.update(enumerate(event.split(',')))
            frame.update(index=index,length=1,event=event,events=events,useTween=False)
            output[index]=frame
            node=originals[original['index']]
            attrs=dict(node.attrib,index=str(index),length='1')
            for key in ('useTween','event'):
                attrs.pop(key,None)
            if event:
                attrs['event']=event
            ET.SubElement(xml_dest,'frame',attrs).extend(list(node))
        layers[len(layers)]=dest
    if not layers:
        raise ValueError('Ação sem quadros')
    return adapted,new_xml


@lru_cache(maxsize=4)
def attach(raw,planned):
    if not planned:
        return raw,()
    tags=unpack(raw)
    xml=next(v for t,v in tags if t==87 and v[6:14]==b'<actions')
    amf=next(v for t,v in tags if t==87 and v[6]==10 and b'::AssetData' in v)
    tree=ET.fromstring(xml[6:])
    obj=mme_data.read(amf[6:])
    actions=obj['actionDatas']
    lookup={a['name']:i for i,a in actions.items()}
    twin={a.get('name'):a for a in tree.findall('action')}
    sources={kind:next((s for s in candidates if s in lookup and s in twin),None)
             for kind,candidates in {
                 'normal':('A_3hit','A_2hit','A_1hit'),
                 'special':('SP_skill_8','SP_skill3','SP_skill_3','SP_skill1','A_3hit'),
                 'passive':('SP_skill_4','SP_skill4','C_skillIdle_1','C_idle'),
                 'chase':('SP_skill_3','SP_skill1','SP_skill_1','A_2hit')}.items()}
    source_data={k:(actions[lookup[s]],twin[s]) for k,s in sources.items() if s}
    supported=[]
    done=set()
    for sid,name,kind,track in planned:
        if kind not in source_data:
            continue
        if name not in done:
            action,node=_adapt(*source_data[kind],name,track)
            if name in twin:
                tree.remove(twin[name])
            tree.append(node)
            actions[lookup.get(name,len(actions))]=action
            done.add(name)
        supported.append(sid)
    encoded=mme_data.write(obj)
    out=bytearray(tags[0][1])
    for t,v in tags[1:]:
        if v is amf:
            v=v[:6]+encoded
        elif v is xml:
            v=v[:6]+ET.tostring(tree,encoding='utf-8')
        out.extend(struct.pack('<HI',t*64+63,len(v)))
        out.extend(v)
    struct.pack_into('<I',out,4,len(out))
    return bytes(out),tuple(supported)


def serve(game,role,raw):
    import clan
    state=game.world()
    if not state.get('main_builds',{}).get(str(role)):
        return raw
    skills=clan.combat(game,state,role)
    if not skills:
        return raw
    patched,available=attach(raw,plan(game,skills))
    game.actor_motion=(role,frozenset(available))
    return patched


def preload(game):
    # Flash can signal LOADED while still waiting for an uncached actor.
    # Build the same cached animation before the first battle request.
    from local_protocol import MAIN_IDS
    from run import localize_swf
    from zero_four import render
    role=MAIN_IDS[game.character()[1]-1]
    path=f'/assets/battle/role/left/{role}.swf'
    state=game.world()
    if not (state.get('main_builds',{}).get(str(role)) or
            state.get('avatar_slot',{}).get(str(role))=='Zero Four'):
        return
    file=game.world_data().asset(path[1:])
    raw=render(game,path,localize_swf(file.read_bytes()))
    serve(game,role,raw)
