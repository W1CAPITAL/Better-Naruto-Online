"""Adapt the Luna menu actions in the supplied 9.43 HUD. Keep hitboxes and layout."""
from functools import lru_cache
from hashlib import sha256
from xml.etree import ElementTree as ET
import zlib
from bno_media import assemble
from zero_four import unpack

ABC='fdbb41986189bb6b762ddae7477870427ff1f07b64df3ba1a5a5f87735a8848c'


def uint(n):
    return bytes([(n&127)|128])+uint(n>>7) if n>=128 else bytes([n])


def bridge(abc):
    # Append constant pool entries, leaving the original indices intact.
    # onClickMenuBarIcons now dispatches ExternalInterface.call("luna...").
    if sha256(abc).hexdigest()!=ABC:
        return abc
    code=bytearray(abc)
    # Keep friendHomeIcon's original RequestEnterHomeCommand and ChangeSceneCommand.
    for offset,length,index in ((92362,11,3156),(92224,11,3157),(92257,11,3157)):
        action=b'\x60'+uint(2779)+b'\x2c'+uint(index)+b'\x4f'+uint(1104)+b'\x01'
        code[offset:offset+length]=action.ljust(length,b'\x02')
    for start,end,count,more,entries in (
        (58944,70694,2779,1,b'\x07'+uint(520)+uint(3155)),
        (56605,58022,520,1,b'\x16'+uint(3154)),
        (282,56605,3154,4,b''.join(uint(len(s))+s for s in
            [b'flash.external',b'ExternalInterface',b'lunaHall',b'lunaWeek']))):
        assert abc[start:start+2]==uint(count)
        code[end:end]=entries
        code[start:start+2]=uint(count+more)
    return bytes(code)


@lru_cache(maxsize=2)
def plugin(data):
    tags=unpack(data)
    for i,(tag,value) in enumerate(tags):
        if tag==82 and sha256(value).hexdigest()==ABC:
            tags[i]=(tag,bridge(value))
            return assemble(tags)
    return data


def menus(data):
    packed=not data.lstrip().startswith(b'<')
    root=ET.fromstring(zlib.decompress(data) if packed else data)
    # Sort just before Ranking, rather than after the survival icon.
    for row in root.iter('menuData'):
        if row.get('menuId')=='33' and row.get('conditionProtoHudNotify')=='34':
            row.attrib.update(sort='997',label='Pacote 7 dias',msg='Resgate o prêmio de hoje',flyAppear='false',hideNewOpen='1',triggerHide='0')
        if row.get('menuId')=='29' and row.get('conditionProtoHudNotify')=='40':
            row.set('sort','999')
            row.set('flyAppear','false')
            row.set('hideNewOpen','1')
    body=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    return zlib.compress(body) if packed else body


@lru_cache(maxsize=1)
def archive(data):
    # Flash prefers its startup bundle over individual XML requests.
    raw=zlib.decompress(data)
    p=0
    while p+6<=len(raw):
        n=int.from_bytes(raw[p:p+2],'big')
        key=raw[p+2:p+2+n]
        p+=2+n
        size=int.from_bytes(raw[p:p+4],'big')
        end=p+4+size
        if end>len(raw):
            return data
        if key==b'flash/hud/menusCfg.xml':
            menu=menus(raw[p+4:end])
            return zlib.compress(raw[:p]+len(menu).to_bytes(4,'big')+menu+raw[end:],9)
        p=end
    return data
