"""Bind Zero Four's poses to the client's own MME animation and event timelines."""
import json
import re
import struct
import subprocess
import zlib
from functools import lru_cache
from threading import Lock
from xml.etree import ElementTree as ET

from login_window import ROOT

_motion=re.compile(r'/assets/(role/npc/scene/npcres|role/player|role/role_idle|battle/role/left|user/ninja/ninjaImg)/(10000[1-5]01|1310(?:02|18)0[1-5])(_outdoor)?\.swf$')
_lock=Lock()


@lru_cache(maxsize=8)
def frames(world,look=0):
    from creator_dialog import executable
    from avatars import RESORT,ONSEN
    name='World' if world else 'Fight'
    if look==ONSEN:
        sheet='Onsen'+name
    elif look in RESORT:
        sheet=RESORT[look][1]+('' if world else 'Fight')
    else:
        sheet=name
    cfg=dict(scene=str(ROOT/('Zero'+sheet+'.png')),size=name.lower())
    raw=subprocess.run([str(executable()),'--sprites'],input=json.dumps(cfg).encode('ascii'),
                       stdout=subprocess.PIPE,timeout=18,check=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout
    result=[]
    pos=0
    for _ in range(25 if world else 16):
        length=int.from_bytes(raw[pos:pos+4],'little')
        pos+=4
        png=raw[pos:pos+length]
        if len(png)!=length or not png.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('Atlas incompleto')
        result.append(png)
        pos+=length
    if pos!=len(raw):
        raise ValueError('Excesso de quadros')
    return result


def _read(data,pos):
    value=0
    for k in range(4):
        b=data[pos]
        pos+=1
        if k==3:
            return value*256+b,pos
        value=value*128+(b&127)
        if b<128:
            return value,pos
    raise ValueError('U29')


def _int(n):
    v=n & 0x1fffffff
    if v<128:
        return bytes([4,v])
    if v<16384:
        return bytes([4,128+(v>>7),v&127])
    if v<2097152:
        return bytes([4,128+(v>>14),128+((v>>7)&127),v&127])
    return bytes([4,128+(v>>22),128+((v>>15)&127),128+((v>>8)&127),v&255])


def _string(data,pos):
    code,pos=_read(data,pos)
    if not code&1:
        return None,pos
    end=pos+(code>>1)
    return data[pos:end].decode('utf8'),end


def origins(data,coords):
    # In these MME files, AssetData is a dictionary whose keys are class names.
    # The property order varies by compilation. Confirm it against the XML twin.
    marker=b'::AssetData'
    pos=data.rindex(marker)+len(marker)
    fields=6 if b'hideInOutdoor' in data[pos:pos+100] else 4
    for _ in range(fields):
        _,pos=_string(data,pos)
    edits=[]
    remaining=dict(coords)
    j=0
    anonymous=None
    while remaining:
        if j:
            if data[pos]!=6:
                raise ValueError('Chave MME')
            _,pos=_string(data,pos+1)
            if data[pos]!=10:
                raise ValueError('Objeto MME')
            ref,pos=_read(data,pos+1)
            if ref&3!=1:
                raise ValueError('Classe MME')
        j+=1
        ints=[]
        name=None
        blank=False
        for _ in range(fields):
            kind=data[pos]
            pos+=1
            if kind==4:
                start=pos-1
                n,pos=_read(data,pos)
                ints.append((n-(1<<29) if n&(1<<28) else n,start,pos))
            elif kind==6:
                text,pos=_string(data,pos)
                if text=='':
                    blank=True
                if text in remaining:
                    name=text
            elif kind not in (2,3):
                raise ValueError('Campo MME')
        if blank and [i[0] for i in ints]==[0,0]:
            # Earth also exports an unused anonymous dictionary entry.
            anonymous=name
            continue
        if name is None and anonymous and len(ints)==2:
            # The full entry references the already interned filename.
            if remaining[anonymous][:2]==(ints[1][0],ints[0][0]):
                name,anonymous=anonymous,None
        if name is None or len(ints)!=2:
            raise ValueError('Arquivo MME sem correspondência')
        x,y,nx,ny=remaining.pop(name)
        if (ints[0][0],ints[1][0])!=(y,x):
            raise ValueError('Origem MME divergente')
        for (old,start,end),new in zip(ints,(ny,nx)):
            if old!=new:
                edits.append((start,end,_int(new)))
    if remaining:
        raise ValueError('Faltam poses no catálogo')
    result=bytearray()
    pos=0
    for start,end,value in edits:
        result.extend(data[pos:start])
        result.extend(value)
        pos=end
    result.extend(data[pos:])
    return bytes(result)


def _actions(tree,world):
    picks={}
    for action in tree.findall('action'):
        name=action.attrib['name']
        for layer in action.findall('layer'):
            sequence=list(dict.fromkeys(int(v.get('assetId')) for v in layer.iter('element')
                                         if v.get('assetId') is not None))
            for i,index in enumerate(sequence):
                fraction=i/max(1,len(sequence)-1)
                if world:
                    if name.startswith(('idle_','run_')):
                        direction=int(name[-1])
                        if direction>4:
                            continue # The other three directions are mirrored by the client.
                        step=0 if name.startswith('idle') else 1+min(3,int(i*4/len(sequence)))
                    elif name.startswith('jump') and name[4].isdigit() and int(name[4])<=4:
                        direction=int(name[4])
                        step={'1':1,'2':2,'3':4}[name[-1]]
                    else:
                        continue
                    picks[index]=direction*5+step
                    continue
                key=name.lower()
                if key in ('c_idle','c_idle1','idle1'):
                    picks[index]=(0,1,2,3,2,1,0)[round(6*fraction)]
                    continue
                if 'dead' in key:
                    frame=15 if fraction>=.65 or len(sequence)==1 else 13 if fraction<.35 else 14
                elif 'run' in key or key in ('c_entry','c_exeunt'):
                    frame=10 if 'run' in key else 11
                elif key.startswith('a_'):
                    frame=(4,5,6,7,4)[round(4*fraction)]
                elif 'land' in key:
                    frame=14 if 'stand' in key else 15
                elif 'air' in key or 'beatback' in key or 'behit' in key:
                    frame=12+i%2
                elif key.startswith('sp_') or 'skill' in key:
                    frame=8 if fraction<.4 else 9
                else:
                    frame=1
                picks.setdefault(index,frame)
    return picks


def chunks(raw):
    pos=8+(5+4*(raw[8]>>3)+7)//8+4
    yield None,raw[:pos]
    while pos<len(raw):
        header,=struct.unpack_from('<H',raw,pos)
        pos+=2
        size=header&63
        if size==63:
            size,=struct.unpack_from('<I',raw,pos)
            pos+=4
        if size>len(raw)-pos:
            raise ValueError('Tag de animação incompleta')
        yield header>>6,raw[pos:pos+size]
        pos+=size


def unpack(data):
    if data[:3]==b'CWS':
        data=b'FWS'+data[3:8]+zlib.decompress(data[8:])
    if data[:3]!=b'FWS' or len(data)!=int.from_bytes(data[4:8],'little'):
        raise ValueError('Animação inválida')
    return list(chunks(data))


@lru_cache(maxsize=9)
def bind(data,world,look=0):
    tags=unpack(data)
    xml=next(v for t,v in tags if t==87 and v[6:14]==b'<actions')
    amf=next((v for t,v in tags if t==87 and v[6]==10 and b'::AssetData' in v),None)
    sym=next(v for t,v in tags if t==76)
    ids={}
    pos=2
    for _ in range(int.from_bytes(sym[:2],'little')):
        code=int.from_bytes(sym[pos:pos+2],'little')
        stop=sym.index(0,pos+2)
        ids[sym[pos+2:stop].decode('utf8')]=code
        pos=stop+1
    tree=ET.fromstring(xml[6:])
    poses=_actions(tree,world)
    atlas=frames(world,look)
    adapted={}
    coords={}
    for element in tree.findall('asset'):
        a=element.attrib
        if 'className' not in a:
            # The Earth class also carries short references to the full asset.
            continue
        i=int(a['id'])
        x,y,w,h=(int(a[k]) for k in ('x','y','width','height'))
        name=a['assetName']
        nx,ny=x,y
        # Leave particles, other actors and summoned creatures intact.
        if i in poses and (world or name.startswith(('0sdv','0fdv','0hdn','0ldn','0tdn','1cmn'))):
            png=atlas[poses[i]]
            width,height=struct.unpack_from('>II',png,16)
            nx=x+(w-width)//2
            ny=y+h-height
            a.update(x=str(nx),y=str(ny),width=str(width),height=str(height))
            adapted[ids[a['className']]]=png
        coords[name]=(x,y,nx,ny)
    if not adapted:
        raise ValueError('Animação sem poses conhecidas')
    config=origins(amf[6:],coords) if amf else None
    out=bytearray(tags[0][1])
    for t,v in tags[1:]:
        if v is xml:
            v=v[:6]+ET.tostring(tree,encoding='utf8',xml_declaration=False)
        elif v is amf:
            v=v[:6]+config
        elif t==35:
            code=int.from_bytes(v[:2],'little')
            if code in adapted:
                png=adapted.pop(code)
                # Native JPEG3 entries here contain PNG with its own alpha channel.
                if v[6:10]!=b'\x89PNG' or int.from_bytes(v[2:6],'little')!=len(v)-6:
                    raise ValueError('Formato de sprite desconhecido')
                v=v[:2]+struct.pack('<I',len(png))+png
        if len(v)<63:
            out.extend(struct.pack('<H',t*64+len(v)))
        else:
            out.extend(struct.pack('<HI',t*64+63,len(v)))
        out.extend(v)
    if adapted:
        raise ValueError('Símbolo de pose ausente')
    struct.pack_into('<I',out,4,len(out))
    return bytes(out)


def render(game,path,data):
    match=_motion.search(path)
    if not match or not game.character():
        return data
    from clan import MAIN_IDS
    category=game.character()[1]
    main=MAIN_IDS[category-1]
    state=game.world()
    if state.get('avatar_slot',{}).get(str(main))!='Zero Four':
        return data
    kind,role,_=match.groups()
    world=kind in ('role/npc/scene/npcres','role/player')
    outfit=game.benefits.costume(game,state,state.get('visual_body',category))
    if (int(role) not in (main,MAIN_IDS[2],outfit)
            or (kind=='battle/role/left' and int(role)!=main)):
        return data
    with _lock:
        from avatars import RESORT,ONSEN
        look=state.get('current_look',0) or (ONSEN if state.get('zero_swim') else 0)
        return bind(data,world,look if state.get('show_look',True) and look in RESORT else 0)
