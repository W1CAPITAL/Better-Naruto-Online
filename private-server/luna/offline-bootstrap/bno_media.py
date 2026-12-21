"""S1 media library. Only images and sound come from BNO, never executable code."""
import hashlib
from functools import lru_cache
import subprocess
import io
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

from zero_four import unpack

PACK = Path(__file__).with_name('BNO.pack')
PNG = b'\x89PNG\r\n\x1a\n'
# These BNO revisions have baked-in colour casts or split frames. Keep the
# native animation for those bytes only, including on the mirrored team.
DAMAGED_SHEETS = {
    'frames/Luta/11000251': 'f7b006a5af92be2641257fe709b92850fe01f1cd25d129c48276e2f4623e4c0e',
    'frames/Luta/11001701': '015ca4613bb1a521ee203d16ab6a3bef5c7565d396e1678f3bdef6099c10d870',
    'frames/Luta/11002351': '3f3e2b39ba6ecd687c80fff24414e95716a1c1de701b98a27e99f35124ebd915',
    'frames/Luta/11002401': 'abb20d2b6aec8547cdd220377a2b9937e97ceed0a6367cb8bf3dc0b005a23979',
    'frames/Luta/11005611': '9caedd72398bd3e6049b5c3f0374e96fbe71fbe8eff85e249ad5100acb185a11',
    'frames/Luta/11005701': 'd265d7ff9e237d113bae83a67c765ce410920e50590e438db291e980f5d7f52b',
    'frames/Luta/11007801': '7a67b95203ba3d119bdbf8cc876e5650a71e7820776b96e0e0e287efd5dd57c4',
    'frames/Luta/11008511': 'd322553decddeff70b58a19471c6efa7f1f13d18cef0d35e455c9fc5c01cb50b',
    'frames/Luta/11008561': '8bd5b892a4f872fea64ec15f4ab3f29414e101e4c7f6465d92cbd946afba9775',
    'frames/Luta/19000301': '7269ba2bb4f99a7479153a497571a0ad792210a3d43046e1226c0bf6444b8d27',
    'frames/Luta/19000701': '907ecd65f344bbb5a0628d1302348d5180a402a166d39dce2ce794dbb31be96f',
    'frames/Luta/19004801': 'ec5ad65e4490a7ed261050ecc7d4360ac57a59f3e56b4e68bdfc4a0fcffa5877',
    'frames/Missão/11001701': 'e6a584062eff7a8387fffa6046dd43cf13a9d9676248c36967ed6c96a2c1adee',
    'frames/Vila/11008561': '91bbd87d9c74c0c9218daea29f50f57daeeafdc08129b31b2557983e53b4d046',
}
ROLES = (
    (r'role/npc/scene/npcres/(\d+)_outdoor', ('Vila',)),
    (r'role/player/(\d+)', ('Vila',)),
    (r'role/npc/scene/npcres/(\d+)_rpg', ('Missão',)),
    (r'role/role_idle/(\d+)', ('Provador',)),
    (r'battle/role/(?:left|right)/(\d+)', ('Luta',)),
    (r'user/ninja/ninjaImg/(?:right/)?(\d+)', ('Ficha',)),
    (r'newplot/actor/(\d+)', ('Atores',)),
    (r'battle/effect/([\w-]+)', ('Efeitos','Jutsus')),
)
ROUTES = [(re.compile('/assets/'+pattern+r'\.swf'),types) for pattern,types in ROLES]
INVALID = (ValueError, KeyError, IndexError, OSError, BadZipFile, ET.ParseError, zlib.error, struct.error)


def timeline(tags):
    digest = hashlib.sha256()
    for tag, value in tags:
        if tag==76 or (tag==87 and value[6:].startswith(b'<actions ')):
            digest.update(len(value).to_bytes(4,'little'))
            digest.update(value)
    return digest.hexdigest()


def symbols(tags):
    data = next((v for t,v in tags if t==76),b'')
    names = {}
    pos = 2
    for _ in range(int.from_bytes(data[:2],'little')):
        stop = data.index(0,pos+2)
        names[data[pos+2:stop].decode()] = int.from_bytes(data[pos:pos+2],'little')
        pos = stop+1
    return names


def legacy_frames(tags, sheet):
    # Older sheets have no signature. Require the same named actions, lengths,
    # symbol sequence and geometry instead of guessing by character number.
    xml = next((v[6:] for t,v in tags if t==87 and v[6:].startswith(b'<actions ')),None)
    if not xml:
        return {}
    tree = ET.fromstring(xml)
    names = symbols(tags)
    ids = {a.get('id'):names[a.get('className')] for a in tree.findall('asset') if a.get('className') in names}
    actions = {a.get('name'):[ids[e.get('assetId')] for e in a.iter('element') if e.get('assetId') is not None]
               for a in tree.findall('action')}
    result = {}
    for name, sequence in json.loads(sheet.read('acoes.json')).items():
        if sequence and actions.get(name)==sequence:
            for code in sequence:
                result[code] = str(code)+'.png'
    return result


def assemble(tags):
    result = bytearray(tags[0][1])
    for tag,value in tags[1:]:
        size = len(value)
        result.extend(struct.pack('<HI',tag*64+63,size) if size>=63 else struct.pack('<H',tag*64+size))
        result.extend(value)
    struct.pack_into('<I',result,4,len(result))
    return bytes(result)


def bind(data,tags,sheet,signed):
    frames = ({int(n[:-4]):n for n in sheet.namelist() if re.fullmatch(r'\d+\.png',n)}
              if signed else legacy_frames(tags,sheet))
    if not frames:
        return data
    changed = False
    for i,(tag,value) in enumerate(tags):
        if tag!=35 or not value[6:].startswith(PNG):
            continue
        key = int.from_bytes(value[:2],'little')
        if key not in frames:
            continue
        png = sheet.read(frames[key])
        if (not png.startswith(PNG) or png[16:24]!=value[22:30]
                or int.from_bytes(value[2:6],'little')!=len(value)-6):
            return data
        if png!=value[6:]:
            tags[i] = (tag,value[:2]+struct.pack('<I',len(png))+png)
            changed = True
    return assemble(tags) if changed else data


def key_for(path):
    # Both absolute resource URLs and their catalog aliases use the same art.
    pos = path.find('/assets/')
    return path[pos:] if pos>=0 else path


@lru_cache(maxsize=12)
def arena_texture(data):
    from creator_dialog import executable
    try:
        result=subprocess.run([str(executable()),'--arena'],input=data,stdout=subprocess.PIPE,
                              check=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.stdout.startswith(b'\xff\xd8') and result.stdout.endswith(b'\xff\xd9'):
            return result.stdout
    except (OSError,subprocess.SubprocessError):
        pass
    # The caller can still serve the original full-size scene.
    return None


class Media:
    def __init__(self, path=PACK):
        self.archive = ZipFile(path)
        self.actors = {key.rsplit('/',1)[0] for key in self.archive.namelist() if key.startswith('frames/')}

    def close(self):
        self.archive.close()

    def asset(self, path):
        key = key_for(path)
        # The original terrain, foreground, minimap and collision grid must be
        # kept together. Old packs contain backgrounds scaled from thumbnails.
        if key.startswith('/assets/scene/map/'):
            return None
        if key.startswith('/assets/scene/SE/'):
            key = key.replace('/assets/scene/SE/', '/assets/sound/scene/SE/', 1)
        if not key.startswith('/assets/') or key not in self.archive.NameToInfo:
            return None
        if not key.endswith(('.png','.jpg','.mp3','.flv')):
            return None
        try:
            data=self.archive.read(key)
            if key.startswith('/assets/battle/scene/') and key.endswith('.jpg'):
                return arena_texture(data)
            return data
        except INVALID as error:
            print('[BNO] arquivo original:',key,type(error).__name__,flush=True)
            return None

    def sprites(self, path, data):
        key = key_for(path)
        for pattern,kinds in ROUTES:
            match = pattern.fullmatch(key)
            if not match:
                continue
            for kind in kinds:
                prefix = f'frames/{kind}/{match[1]}'
                if prefix not in self.actors:
                    continue
                try:
                    tags = unpack(data)
                    signature = timeline(tags)
                    signed = prefix+'/'+signature in self.archive.NameToInfo
                    name = prefix+'/'+(signature if signed else 'legacy')
                    if name not in self.archive.NameToInfo:
                        continue
                    raw=self.archive.read(name)
                    if prefix in DAMAGED_SHEETS and hashlib.sha256(raw).hexdigest()==DAMAGED_SHEETS[prefix]:
                        return data
                    with ZipFile(io.BytesIO(raw)) as sheet:
                        if signed and sheet.read('timeline.sha256').decode().strip()!=signature:
                            return data
                        return bind(data,tags,sheet,signed)
                except INVALID as error:
                    print('[BNO] animação original:',key,type(error).__name__,flush=True)
                    return data
        return data
