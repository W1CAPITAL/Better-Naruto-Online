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
# This particular sheet turns the entire actor cyan, including its skin.
# A corrected sheet for the same timeline should still load normally.
BAD_SHEET = 'f7b006a5af92be2641257fe709b92850fe01f1cd25d129c48276e2f4623e4c0e'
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
                    if prefix=='frames/Luta/11000251' and hashlib.sha256(raw).hexdigest()==BAD_SHEET:
                        return data
                    with ZipFile(io.BytesIO(raw)) as sheet:
                        if signed and sheet.read('timeline.sha256').decode().strip()!=signature:
                            return data
                        return bind(data,tags,sheet,signed)
                except INVALID as error:
                    print('[BNO] animação original:',key,type(error).__name__,flush=True)
                    return data
        return data
