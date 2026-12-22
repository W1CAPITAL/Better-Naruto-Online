"""Reversible media overrides for the Windows client's local disk cache."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
from PIL import Image, ImageChops
import re
import sqlite3
import stat
import struct
import zipfile

import psutil

from .cache_export import cache_items, cache_groups, inputs
from . import sprite_bank, effect_inks, atelier, winter_media, motion, festival, panorama, jutsu, outfit, protagonists, elemental, interface_icons
from xml.etree.ElementTree import ParseError
from .wardrobe import (LIMIT, WINTER, EXTENDED, picture, jpeg, landscape, fit_background, icon,
                       paint, sprites, inflate, tags)

PANELS = ('Diálogo','Perfil','Fase','Recrutamento','Ilustração','Evento')
PALETTE_BATTLE = frozenset(('11002161','11014001','11009631','11011741','11007911','11009321'))
# The standalone art for these retail IDs depicts the next generation.
# The corresponding cache models still depict the original characters.
CROSS_GENERATION = {
    '11000101': 'Boruto', '11000111': 'Boruto',
    '11000201': 'Mitsuki', '11000211': 'Mitsuki',
    '11000301': 'Sarada', '11000311': 'Sarada',
}
EDITION_IMAGES = ('Ícone','Veste','Retrato','Perfil','Diálogo')
EXTRA_ACTORS = ('Provador','Missão')
PATTERNS = {
    'Provador': r'role/role_idle/(13[0-9]{6})\.swf',
    'Missão': r'role/npc/scene/npcres/([0-9]{8})_rpg\.swf',
    'Diálogo': r'newplot/dialog/([0-9]{8})/[0-9]{1,4}\.png',
    'Perfil': r'(?:user/ninja/ninjaBigImg/(?:H120/)?|bag/ninja/preview/)([0-9]{8})\.png',
    'Evento': r'(?:activityHub/preview|operatingActivity/dailyActivity|loading|ninjaManual/backgrounds|activity(?:/monthActivity)?|dungeon/befall/[0-9]+)/([0-9]+|exercise_exp|7days_[0-9]+|head|bg[0-9]+)\.(?:jpg|png)',
    'Fase': r'dungeon/dungeonImg/([0-9]{8})\.png',
    'Recrutamento': r'cardPackage/bg/([0-9]+)\.png',
    'Ilustração': r'plot/plotimg/([0-9]+)\.jpg',
    'Arena': r'battle/scene/([0-9]+)\.jpg',
    'Barreira': r'battle/enchantment/([0-9]{8})\.jpg',
    'Cena': r'battle/video/(PeienTD_dibaotianxing)\.flv',
    'Efeito': r'battle/effect/([a-zA-Z0-9_-]{1,90})\.swf',
    'Mapa': r'scene/map/([0-9]+)/(?:ImgItem/[a-fA-F0-9]{32}|sceneMap)\.jpg',
    'Luta': r'battle/role/(?:left|right)/([0-9]{8})\.swf',
    'Vila': r'role/npc/scene/npcres/([0-9]{8}|60001|7000[1279]|70153)_outdoor\.swf',
    'Ficha': r'user/ninja/ninjaImg/([0-9]{8})\.swf',
    'Retrato': r'battle/role/head_[0-9]+_[0-9]+/([0-9]{8})(?:/[0-9]+)?\.png',
    'Veste': r'fashion/([0-9]{8})\.png',
    'Música': r'sound/scene/SE/([a-zA-Z0-9_-]+|title_mode2\(2\))\.mp3',
}
ACTORS = ('Luta','Vila','Ficha')
ANIMATED = ACTORS + ('Efeito',)
NATAL = 'Natal por cenário'
AUTO = 'Variar por cenário'
SAME = 'Manter'
PRESETS = {'10022':'Bosque do rio','30013':'Festival noturno',
           '300143':'Pinheiros na neve','30104':'Rio de lava'}


def classify(name):
    parts = re.fullmatch(r'PT_NarutoAlpha[0-9.]+Build[0-9]+/assets/(.+)',name)
    if parts:
        if interface_icons.RESOURCE.fullmatch(parts[1]):
            return 'Ícone',parts[1]
        for kind,pattern in PATTERNS.items():
            m = re.fullmatch(pattern,parts[1])
            if m:
                return kind,m[1]
    return None


class Media:
    def __contains__(self, name):
        return bool(classify(name))


@dataclass(frozen=True)
class Slot:
    name: str
    kind: str
    key: str
    file: str
    offset: int
    size: int
    digest: bytes


def valid_file(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or (
            getattr(s,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError('Arquivo redirecionado ou compartilhado')
    return s.st_size


class ProfileChanged(ValueError):
    """The inventory for this exact index differs from the preview."""


def scan(root,*,profile_only=False,index_stream=None):
    profiles = []
    if root is None or not root.is_dir():
        return profiles
    with inputs(root,profile_only=profile_only,index_stream=index_stream) as (names,get):
        for group in cache_groups(names):
            folder = root.joinpath(*group['index'].split('/')[1:-1])
            if not folder.resolve().is_relative_to(root.resolve()):
                continue
            rows = []
            for name,raw,file,offset in cache_items(group,names,get,Media(),locations=True):
                kind,key = classify(name)
                rows.append(Slot(name,kind,key,file,offset,len(raw),sha256(raw).digest()))
            ordered = sorted(rows,key=lambda a:(a.file,a.offset))
            if any(a.file==b.file and a.offset+a.size>b.offset for a,b in zip(ordered,ordered[1:])):
                raise ValueError('Blocos sobrepostos no cache')
            if rows:
                profiles.append((folder,ordered))
    return sorted(profiles,key=lambda p:-len(p[1]))


def scan_locations(roots,on_error=lambda _:None):
    profiles = []
    failed = 0
    seen = set()
    for root in roots:
        try:
            for folder,rows in scan(root,profile_only=(root/'index').is_file()):
                identity=folder.resolve()
                if identity not in seen:
                    profiles.append((folder,rows))
                    seen.add(identity)
        except (OSError,ValueError) as error:
            failed += 1
            on_error(error)
    return profiles,failed


def ensure_idle():
    for proc in psutil.process_iter(['name']):
        if (proc.info.get('name') or '').casefold() in ('naruto online.exe','narutoonline.exe'):
            raise ValueError('Feche o cliente do jogo antes de aplicar ou restaurar.')


@contextmanager
def exclusive(path,write=False):
    valid_file(path)
    if os.name=='nt':
        import ctypes
        import msvcrt
        from ctypes import wintypes
        api = ctypes.WinDLL('kernel32',use_last_error=True)
        fn = api.CreateFileW
        fn.restype = wintypes.HANDLE
        fn.argtypes = (wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,
                       wintypes.LPVOID,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
        handle = fn(str(path),0xc0000000 if write else 0x80000000,0,None,3,0,None)
        if handle==wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            fd = msvcrt.open_osfhandle(handle,os.O_BINARY|(os.O_RDWR if write else os.O_RDONLY))
        except BaseException:
            api.CloseHandle(wintypes.HANDLE(handle))
            raise
    else:
        import fcntl
        fd = os.open(path,(os.O_RDWR if write else os.O_RDONLY)|os.O_NOFOLLOW)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
    with os.fdopen(fd,'r+b' if write else 'rb') as stream:
        yield stream


def read_slot(folder,slot):
    p = folder/slot.file
    if valid_file(p)<slot.offset+slot.size:
        raise ValueError('O cache mudou. Releia os recursos.')
    with p.open('rb') as f:
        f.seek(slot.offset)
        data = f.read(slot.size)
    if sha256(data).digest()!=slot.digest:
        raise ValueError('O cliente atualizou o arquivo. Releia o cache.')
    return data


def checked_write(folder,slot,before,after,*,whole=False):
    if len(before)!=len(after) or len(before)!=slot.size or slot.file=='index':
        raise ValueError('Tamanho incompatível')
    if whole and (slot.offset or not re.fullmatch(r'f_[0-9a-f]{6,7}',slot.file)):
        raise ValueError('Mídia compartilhada')
    with exclusive(folder/slot.file,True) as f:
        if whole and os.fstat(f.fileno()).st_size!=slot.size:
            raise ValueError('O conteúdo do cache mudou')
        f.seek(slot.offset)
        if f.read(slot.size)!=before:
            raise ValueError('O conteúdo do cache mudou')
        def write(data):
            f.seek(slot.offset)
            if f.write(data)!=len(data):
                raise OSError('Gravação incompleta')
            f.flush()
            os.fsync(f.fileno())
            f.seek(slot.offset)
            if f.read(len(data))!=data:
                raise OSError('Falha na conferência')
        try:
            write(after)
        except BaseException:
            write(before)
            raise


def music(raw,size):
    # Cut at complete MPEG Layer III frames, never concatenate partial frames.
    pos = 0
    if raw[:3]==b'ID3':
        if len(raw)<10 or max(raw[6:10])>=128:
            raise ValueError('Cabeçalho ID3 inválido')
        pos = 10+sum(x<<(7*(3-i)) for i,x in enumerate(raw[6:10]))
    start = pos
    while pos+4<=len(raw):
        a,b,c,d = raw[pos:pos+4]
        v = (b>>3)&3
        r = (c>>2)&3
        if a!=255 or b&0xe6!=0xe2 or v==1 or r==3 or c>>4 in (0,15):
            break
        rates = ((0,32,40,48,56,64,80,96,112,128,160,192,224,256,320) if v==3 else
                 (0,8,16,24,32,40,48,56,64,80,96,112,128,144,160))
        hz = (44100,48000,32000)[r]//{3:1,2:2,0:4}[v]
        n = (144000 if v==3 else 72000)*rates[c>>4]//hz + ((c>>1)&1)
        if pos+n>len(raw) or pos+n-start>size-20:
            break
        pos += n
    if pos-start<4096:
        raise ValueError('MP3 sem quadros suficientes')
    # A leading ID3v2.3 padding area keeps zeroes out of the MPEG stream.
    # Skip metadata from the source file (including any artwork).
    padding = size-(pos-start)-10
    syncsafe = bytes((padding>>shift)&127 for shift in (21,14,7,0))
    return b'ID3\x03\0\0'+syncsafe+bytes(padding)+raw[start:pos]


def limited(p):
    if not 0<valid_file(p)<=LIMIT:
        raise ValueError('Arte acima do limite')
    return p.read_bytes()


def model(f, battle=None):
    # This package format contains only still images and action-to-index lists.
    with zipfile.ZipFile(f) as z:
        if len(z.infolist())>2050 or sum(i.file_size for i in z.infolist())>LIMIT:
            raise ValueError('Modelo muito grande')
        names = z.namelist()
        ids = [int(n[:-4]) for n in names if re.fullmatch(r'[0-9]+\.png',n)]
        if len(names)!=len(set(names)) or len(ids)!=len(set(ids)):
            raise ValueError('Identificador de pose duplicado no modelo')
        if battle is not None and 'timeline.sha256' in names:
            if z.read('timeline.sha256') != outfit.signature(battle).encode('ascii'):
                raise ValueError('O traje não corresponde aos eventos de luta desta versão')
        actions = json.loads(z.read('acoes.json'))
        if not isinstance(actions,dict) or any(not isinstance(v,list) or
                not all(type(i)==int and i>=0 for i in v) for v in actions.values()):
            raise ValueError('Lista de poses inválida')
        frames = {int(n[:-4]):z.read(n) for n in z.namelist() if re.fullmatch(r'[0-9]+\.png',n)}
        if not frames or any(i not in frames for seq in actions.values() for i in seq):
            raise ValueError('Faltam poses')
        return frames,actions


POSE_FOLDERS = ('Elenco','Movimento','Costura','Pranchas','Modelos','Variantes','Acabamento')


class Pack:
    def __init__(self,root):
        def files(sub,ext):
            return {p.stem:p for p in sorted((root/sub).glob('*')) if p.suffix.lower() in ext and p.is_file()}
        self.winter = root/'Natal'
        self.panoramas = files('Natal/Panoramas',('.jpg','.png'))
        self.cast = files('Natal/Atores',('.zip',))
        self.ossia = files('Natal/OSSIA',('.png',))
        self.portraits = files('Natal/Retrato',('.png',))
        self.layout = {}
        self.last_map = (None,None)
        self.panorama_groups = set()
        self.clips = files('Sequencias',('.zip',))
        self.effect_clips = files('Efeitos-Sequencias',('.zip',))
        self.fabrics = files('Natal/Tecidos',('.png',))
        self.borders = files('Natal/Molduras',('.png',))
        self.story = files('Natal/Historia',('.png',))
        self.scenes = files('Natal/Cenas',('.flv',))
        self.jutsus = files('Natal/Jutsus',('.zip',))
        self.illustrated = files('Natal/QuadrosFX',('.zip',))
        self.effects = files('Natal/Efeitos',('.zip',))
        self.sheets = files('Natal/Pranchas',('.zip',))
        self.busts = files('Natal/Personagens',('.png',))
        self.garments = files('Natal/Veste',('.png',))
        self.variants = {}
        self.actor_sources = {}
        for folder in ('Acabamento','Variantes','Elenco','Movimento','Costura','Pranchas'):
            group = self.sheets if folder=='Pranchas' else files('Natal/'+folder,('.zip',))
            if folder!='Pranchas':
                self.variants.update(group)
            for name,path in group.items():
                self.actor_sources.setdefault((name.rpartition('-')[0],folder),{})[name]=path
        def manifest(name):
            try:
                content = json.loads(limited(self.winter/name))
                return {k:v for k,v in content.items() if isinstance(v,dict)} if isinstance(content,dict) else {}
            except (OSError,ValueError):
                return {}
        self.repairs = manifest('Recuperados/indice.json')
        self.fx_index = manifest('efeitos-br.json')
        self.grids = manifest('Grades/indice.json')
        self.tiles = manifest('Edicao85/mapas.json')
        self.canvas_signatures = {}
        self.images = manifest('Edicao85/imagens.json')
        self.seams = {}
        self.recovered_grids = set()
        self.audio = files('Natal/AudioBR',('.mp3',))
        try:
            index = json.loads(limited(self.winter/'AudioBR'/'faixas.json'))
            self.sound_index = {k:v for k,v in index.items() if isinstance(v,dict)} if isinstance(index,dict) else {}
        except (OSError,ValueError):
            self.sound_index = {}
        self.costumes = files('Natal/Modelos',('.zip',))
        self.arenas = files('Arenas',('.jpg','.png','.jpeg'))
        self.tracks = files('Trilhas',('.mp3',))
        self.faces = files('Retratos',('.png',))
        self.outfits = files('Vestes',('.png',))
        self.models = {}
        for key,path in files('Modelos',('.zip',)).items():
            kind,_,code = key.partition('-')
            if kind in ACTORS and re.fullmatch('[0-9]{8}|OSSIA',code):
                self.models[kind,code]=path

    def enable_atlas(self):
        for prefix, grid in sprite_bank.GRIDS.items():
            self.grids.setdefault(prefix, grid)
        for prefix,record in sprite_bank.BR_GRIDS.items():
            self.grids[prefix] = panorama.expand_grid(prefix,record)
        self.panoramas.update(sprite_bank.MAPS)

    def options(self):
        return [SAME,AUTO]+([NATAL] if self.winter.is_dir() else [])+list(self.arenas)

    def scene(self,key,choice):
        if choice==NATAL:
            return next((a for a in self.arenas if a.startswith('Natal '+key+' ')),SAME)
        if choice==AUTO:
            if not self.arenas:
                raise ValueError('Adicione fundos à pasta Arte/Arenas')
            name = PRESETS.get(key)
            return name if name in self.arenas else sorted(self.arenas)[int(key)%len(self.arenas)]
        return choice


def backup_id(folder,slot):
    return sha256((str(folder.resolve())+'\n'+slot.name).encode('utf-8')).digest()


def trim_replays(db):
    # Never evict the original media needed for restoration.
    db.execute('delete from replay85 where rowid in (select rowid from '
               '(select rowid,sum(length(media)) over(order by rowid desc) total '
               'from replay85) where total>?)',(192<<20,))


def replay_table(db):
    db.execute('create table if not exists replay85(k blob primary key, origin blob, digest blob, media blob)')


def original(db,folder,slot):
    raw = read_slot(folder,slot)
    row = db.execute('select old,checksum from originals where k=? and applied=?',
                     (backup_id(folder,slot),slot.digest)).fetchone()
    if row is None:
        return raw,raw
    if sha256(row[0]).digest()!=row[1] or len(row[0])!=len(raw):
        raise ValueError('Cópia de segurança inválida')
    return raw,row[0]


def preview_base(folder,slot,backup):
    if not backup.is_file():
        return read_slot(folder,slot)
    db = sqlite3.connect(backup.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        return original(db,folder,slot)[1]
    finally:
        db.close()


def enemy(slot):
    return slot.kind == "Luta" and "/battle/role/right/" in slot.name


def main_resource(slot):
    return (enemy(slot) or sprite_bank.native_battle(slot) or bool(sprite_bank.plan(slot)) or (slot.kind in ACTORS and slot.key in protagonists.ACTORS)
            or (slot.kind=='Efeito' and slot.key in elemental.SOURCES) or slot.kind=='Ícone')


def hero_art(raw,kind,key,pack,*,allow_tailoring=True):
    # Prefer a complete costume ZIP compiled for this exact client revision.
    path=pack.costumes.get(kind+'-'+key)
    if path:
        with zipfile.ZipFile(path) as z:
            if ('fonte-065.sha256' in z.namelist() and z.getinfo('fonte-065.sha256').file_size==64
                    and z.read('fonte-065.sha256')==sha256(raw).hexdigest().encode('ascii')):
                source=model(path,raw)
                frames,actions=sprites(raw)
                if source[1]!=actions or source[0].keys()!=frames.keys():
                    raise ValueError('Traje incompleto')
                return source
    # R7 stored some full actor models under Arte/Modelos rather than
    # Arte/Natal/Modelos. The automatic path must inspect both locations.
    path=pack.models.get((kind,key))
    if path:
        source=model(path,raw if kind=='Luta' else None)
        frames,actions=sprites(raw)
        if source[1]!=actions or source[0].keys()!=frames.keys():
            raise ValueError('Modelo integral de outra versão')
        return source
    # Keep the three reviewed protagonist recipes as a distinct, pose-validated
    # tailoring path. All other actors require a complete source model.
    return protagonists.prepare(raw,kind,key) if allow_tailoring else None


def recovered(slot,raw,pack):
    old = getattr(pack,'repairs',{}).get(slot.name,{}).get(sha256(raw).hexdigest())
    if not isinstance(old,str) or not re.fullmatch('[a-f0-9]{64}',old):
        return raw
    data = limited(pack.winter/'Recuperados'/(old+'.bin'))
    if len(data)!=len(raw) or sha256(data).hexdigest()!=old or picture(data).size!=picture(raw).size:
        raise ValueError('Mídia recuperada não corresponde ao arquivo')
    return data


def costume_candidates(slot, raw, pack):
    """Retain alternatives that share a basename across costume directories."""
    label = slot.kind+'-'+slot.key
    prefix = label+'-'
    exact = prefix+sha256(raw).hexdigest()
    timeline = outfit.signature(raw)
    for directory in POSE_FOLDERS:
        if directory=='Modelos':
            # Prefer full models over embroidered and palette-only alternatives.
            for path in (pack.costumes.get(label),pack.models.get((slot.kind,slot.key))):
                if path:
                    yield path
            continue
        for name,path in sorted(pack.actor_sources.get((label,directory),{}).items(),
                                key=lambda item: item[0]!=exact):
            if name in (exact,prefix+timeline):
                yield path
                continue
            # Only reuse a different stream if it has the same event timeline.
            try:
                with zipfile.ZipFile(path) as archive:
                    if (archive.getinfo('timeline.sha256').file_size==64 and
                            archive.read('timeline.sha256')==timeline.encode('ascii')):
                        yield path
            except (OSError,KeyError,zipfile.BadZipFile):
                continue


def check_costume_cycle(raw,kind,frames,actions,other):
    """An unchanged body pose would flash the previous outfit during the cycle."""
    if kind=='Vila' and any(a.startswith(('idle_','run_')) for a in actions):
        outfit.check_walk(frames,actions,other)
    if kind=='Luta':
        idle,charge = motion.charge_body_tags(raw,frames)
        required = idle | charge
    else:
        required = set()
    # Exclude special-effect and shadow layers. The BR artwork uses the same
    # public animation IDs for these as for the poses in some special attacks.
    for name,sequence in actions.items():
        if not name.startswith(('C_idle','A_','C_attack','C_hit','C_run','idle_','run_')):
            continue
        for key in set(sequence)-required:
            alpha = picture(frames[key]).convert('RGBA').getchannel('A')
            box = alpha.getbbox()
            if box:
                w,h = box[2]-box[0],box[3]-box[1]
                if h>=32 and w>=10 and sum(alpha.histogram()[96:])*8>=w*h:
                    required.add(key)
    for key in required:
        if frames[key]==other[key] or (
                picture(frames[key]).convert('RGBA').convert('RGBa').tobytes()==
                picture(other[key]).convert('RGBA').convert('RGBa').tobytes()):
            raise ValueError('Ciclo com pose original no traje')


def matching_costume(slot,raw,pack,settings):
    # Prefer an actual replacement to a palette change. Preserve native
    # actions, event references, image dimensions, body bounds and timing.
    original = None
    for path in costume_candidates(slot,raw,pack):
        try:
            if original is None:
                original = sprites(raw)
            frames,actions = original
            other,seq = model(path,raw)
            if seq!=actions or frames.keys()!=other.keys():
                continue
            if frames==other:
                # Plain sheet archives can be reference captures. A matching
                # styled edition needs no additional coat or second source.
                if path.parent.name in ('Elenco','Movimento','Costura','Variantes','Acabamento'):
                    settings.setdefault('costume_source',{})[slot.name]=path.parent.name
                    return raw,0,0
                continue
            if any(picture(frames[i]).size!=picture(img).size for i,img in other.items() if frames[i]!=img):
                continue
            check_costume_cycle(raw,slot.kind,frames,actions,other)
            result=paint(raw,0,(other,seq),exact_only=True)
            if sprites(result[0])!=(other,seq) or not unchanged_logic(raw,result[0]):
                continue
            outfit.check_body_bounds(raw,result[0],battle=slot.kind=='Luta')
            settings.setdefault('costume_source',{})[slot.name]=path.parent.name
            return result
        except (ValueError,KeyError,IndexError,struct.error,OSError,ParseError,zipfile.BadZipFile):
            continue
    return None


def change(slot,raw,pack,settings,donor):
    kind,key = slot.kind,slot.key
    safe = settings.get('safe_visuals')
    swap = settings.get('swaps',{}).get(key)
    if safe and not swap and key in CROSS_GENERATION and kind in ('Retrato','Perfil','Diálogo'):
        # The standalone designs and the native models describe different
        # characters. Keep the matching native images until the set is reviewed.
        return None
    if kind=='Efeito' and settings.get('effects') and not settings.get('edits',{}).get(slot.name):
        info=getattr(pack,'fx_index',{}).get(key,{})
        digest=sha256(raw).hexdigest()
        atlas = getattr(pack,'illustrated',{}).get(key)
        if atlas and settings.get('adaptive'):
            frames, index = model(atlas)
            if digest in index:
                return jutsu.illustrated(raw,(frames,index))
        if digest==info.get('output'):
            if settings.get('matching') is not None:
                settings['matching'][kind]+=1
            return None
        if digest==info.get('original'):
            if 'inks' in info and digest in effect_inks.REVIEWED:
                result=effect_inks.render(raw,effect_inks.REVIEWED[digest])
            elif info.get('mixed'):
                result=elemental.mixed(raw,indexed=bool(info.get('indexed')),neutral=bool(info.get('neutral')))
            else:
                result=elemental.render(raw,key,(digest,info['textures']))
            if sha256(result[0]).hexdigest()!=info.get('output'):
                raise ValueError('Assinatura divergente no efeito de cena')
            return result
    if (safe and settings.get('automatic') and kind=='Efeito' and key not in pack.jutsus
            and key not in pack.effects and key not in elemental.SOURCES):
        return None
    if settings.get('adaptive') and settings.get('theme')==EXTENDED and not settings.get('edits',{}).get(slot.name) and key not in settings.get('swaps',{}):
        target=getattr(pack,'images',{}).get(slot.name,{}).get(sha256(raw).hexdigest())
        if kind in EDITION_IMAGES and isinstance(target,str) and re.fullmatch('[a-f0-9]{64}',target):
            image=limited(pack.winter/'Edicao85'/(target+'.png'))
            rendered=picture(image)
            if (len(image)!=len(raw) or sha256(image).hexdigest()!=target or
                    rendered.format!='PNG' or rendered.size!=picture(raw).size):
                raise ValueError('Imagem da edição incompleta')
            return image,0,0
    if kind=='Ícone':
        if settings.get('theme') in (WINTER,EXTENDED):
            return interface_icons.makeover(raw,key),0,0
        return None
    theme = settings.get('tones',{}).get(key,settings.get('theme',0))
    custom = settings.get('edits',{}).get(slot.name)
    if theme==EXTENDED and not swap and not custom and kind in ACTORS+EXTRA_ACTORS:
        if settings.get('automatic') and sprite_bank.native_battle(slot):
            rendered = atelier.render(raw, key, kind)
            if rendered:
                settings.setdefault('dyed', set()).add(slot.name)
            return rendered
        if settings.get('automatic') and sprite_bank.plan(slot):
            rendered = sprite_bank.render(slot, raw)
            if rendered:
                settings.setdefault('atlas87', set()).add(slot.name)
                return rendered
        if settings.get('resident_art') and settings.get('adaptive'):
            rendered = matching_costume(slot,raw,pack,settings)
            if rendered:
                return rendered
            # Unmatched editions may use the native fabric finish only. Never
            # apply an incomplete sheet that failed one of the checks above.
            if kind in ACTORS and key in protagonists.ACTORS:
                try:
                    tailored=protagonists.prepare(raw,kind,key)
                    if tailored:
                        return outfit.full_swap(raw,tailored)
                except ValueError:
                    pass
            rendered = atelier.render(raw,key,kind,fabric=pack.fabrics.get(str(int(key)%6)))
            if rendered:
                settings.setdefault('dyed',set()).add(slot.name)
            return rendered
        path = getattr(pack,'variants',{}).get(f'{kind}-{key}-{sha256(raw).hexdigest()}')
        if settings.get('adaptive'):
            sheets=getattr(pack,'sheets',{})
            prefix=f'{kind}-{key}-'
            if not path:
                # The same client can redownload an identically timed character
                # in a different compression stream. Only accept an unambiguous
                # cast with the exact event table, dimensions and action names.
                matches=[]
                for name,candidate in getattr(pack,'variants',{}).items():
                    if not name.startswith(prefix) or candidate.parent.name!='Elenco':
                        continue
                    with zipfile.ZipFile(candidate) as archive:
                        if 'timeline.sha256' in archive.namelist() and archive.getinfo('timeline.sha256').file_size==64:
                            if archive.read('timeline.sha256')==outfit.signature(raw).encode('ascii'):
                                matches.append(candidate)
                if len(matches)==1:
                    path=matches[0]
            if any(name.startswith(prefix) for name in sheets):
                sheet=sheets.get(prefix+sha256(raw).hexdigest()) or sheets.get(prefix+outfit.signature(raw))
                if sheet:
                    path=sheet
                    settings.setdefault('sheets',set()).add(slot.name)
        if settings.get('adaptive') and (not path or path.parent.name in ('Variantes','Acabamento','Costura')):
            # Keep exact cast replacements and reviewed walk cycles. For the old
            # flat sash and uncatalogued builds, work from the native action set.
            try:
                dye=atelier.render(raw,key,kind,fabric=getattr(pack,'fabrics',{}).get(str(int(key)%6)))
            except ValueError:
                if not path or path.parent.name=='Costura':
                    raise
            else:
                if dye:
                    settings.setdefault('dyed',set()).add(slot.name)
                    return dye
                if not path:
                    return None
        if path:
            source = model(path,raw)
            frames,actions = sprites(raw)
            if source[1]!=actions or source[0].keys()!=frames.keys():
                raise ValueError('Sequência incompatível')
            actor = path.parent.name in ('Elenco','Movimento','Costura','Pranchas')
            for k,data in source[0].items():
                if data!=frames[k]:
                    a = picture(frames[k]).convert('RGBA')
                    b = picture(data).convert('RGBA')
                    if a.size!=b.size or (not actor and a.getchannel('A').tobytes()!=b.getchannel('A').tobytes()):
                        raise ValueError('Máscara incompatível com o figurino')
            if source[0]==frames:
                return raw,0,0
            if path.parent.name=='Movimento':
                outfit.check_walk(frames,actions,source[0])
            result = paint(raw,0,source,exact_only=True)
            if sprites(result[0])!=source:
                raise ValueError('Substituição incompleta de poses')
            return result
    if safe and not swap and not custom and kind in ('Luta','Vila','Ficha','Missão') and key in ('19000301','19000701','19006002','19007201'):
        # Two wolves, the spider and the toad in the BR capture have no garments.
        return None
    if theme in (WINTER,EXTENDED) and kind in ('Diálogo','Perfil'):
        base = recovered(slot,raw,pack)
        if not swap and key in getattr(pack,'busts',{}):
            pose=pack.busts[key]
            if kind=='Diálogo':
                pose=pack.busts.get(key+'-'+Path(slot.name).stem,pose)
            return festival.panel_actor(base,limited(pose)),0,0
        if (swap or key) in pack.cast:
            poses,_ = model(pack.cast[swap or key])
            return festival.panel_actor(base,poses[0]),0,0
        return winter_media.tailored_panel(base),0,0
    if theme in (WINTER,EXTENDED) and kind in PANELS+EXTRA_ACTORS:
        if kind=='Ilustração':
            if (key!='1071' or key not in pack.story or
                    sha256(raw).hexdigest()!='373d15b6b77252272b7f73469d45d82609a4037b0279350d8d852f6654b2fc0b'):
                return None
            return jpeg(fit_background(raw,limited(pack.story[key])),len(raw),minimum=16),0,0
        if kind=='Evento':
            im = picture(raw)
            if min(im.size)<64 or max(im.size)>1600:
                return None
            if im.format=='JPEG':
                return jpeg(winter_media.border(im),len(raw)),0,0
            return winter_media.panel(raw,kind),0,0
        fabric = pack.fabrics.get(str(int(key)%6))
        if kind in EXTRA_ACTORS:
            if swap:
                src = donor(kind,swap)
                if not src:
                    raise ValueError('Modelo ausente nesta categoria')
                return outfit.full_swap(raw,src)
            path = pack.costumes.get(f'{kind}-{key}')
            if path:
                return outfit.full_swap(raw,model(path))
            if not safe and kind=='Missão' and key in pack.cast:
                return festival.adapt(raw,slot,model(pack.cast[key]))
            if not safe and fabric:
                return winter_media.actor(raw,limited(fabric),kind)
            return None
        if not fabric and kind in ('Diálogo','Perfil'):
            return None
        rendered = winter_media.panel(raw,kind,limited(fabric) if fabric else None)
        return (rendered,0,0) if rendered else None
    if custom and kind == 'Efeito':
        digest, updates = custom
        if sha256(raw).digest() != digest:
            raise ValueError('O efeito mudou. Reabra a animação.')
        base = model(pack.effects[key]) if settings.get('effects') and key in pack.effects else None
        return motion.compose(raw, base, updates)
    if custom and kind in ACTORS:
        digest, updates = custom
        if sha256(raw).digest()!=digest:
            raise ValueError('O modelo mudou. Reabra a animação.')
        if swap or theme not in (0, WINTER, EXTENDED):
            raise ValueError('Escolha Original ou Natal sem trocar o modelo')
        path = (pack.costumes.get(f'{kind}-{key}') or pack.models.get((kind,key))) if theme else None
        if theme and key in protagonists.ACTORS:
            base=hero_art(raw,kind,key,pack,allow_tailoring=not settings.get('safe_visuals'))
        else:
            base = model(path, raw if kind=='Luta' else None) if path else None
        if theme==EXTENDED and not base and kind in ('Vila','Luta') and key.startswith(('10','11','13','19')):
            tile = pack.fabrics.get(str(int(key)%6))
            if tile:
                base = motion.embroidery(raw,limited(tile))
        return motion.compose(raw,base,updates)
    if kind=='Cena':
        if not settings.get('effects') or key not in pack.scenes:
            return None
        if sha256(raw).hexdigest()!='7fe20dcbbf83a8f8002e8ff1f53ed2986204343e9547637dd8e8d81bcdb5db35':
            if raw==limited(pack.scenes[key]) and sha256(raw).hexdigest()=='35d6799eff4524e747fe299df8b92afc8ddd6d70085417e38ecd23ee26c15feb':
                if settings.get('matching') is not None:
                    settings['matching'][kind]+=1
                return None
            raise ValueError('Vídeo de outra versão')
        clip=limited(pack.scenes[key])
        if sha256(clip).hexdigest()!='35d6799eff4524e747fe299df8b92afc8ddd6d70085417e38ecd23ee26c15feb':
            raise ValueError('Vídeo não conferido')
        return clip,0,0
    if kind=='Efeito':
        if settings.get('effects') and key in elemental.CAPTURE_5 and sha256(raw).hexdigest()==elemental.CAPTURE_5[key][0]:
            return elemental.render(raw,key)
        if settings.get('effects') and key in elemental.SOURCES and key not in pack.jutsus:
            return elemental.render(raw,key)
        if settings.get('effects') and key in pack.jutsus:
            return jutsu.rebuild(raw,model(pack.jutsus[key]))
        if settings.get('effects') and key in pack.effects:
            src = model(pack.effects[key],raw if safe else None)
            # Only matching timelines. Never borrow frames between different effects.
            frames,actions = sprites(raw)
            if src[1]!=actions or src[0].keys()!=frames.keys():
                raise ValueError('Fases incompatíveis com o efeito')
            if not safe:
                return paint(raw,0,src)
            if src[0]==frames:
                return None
            if any(picture(src[0][k]).size!=picture(frame).size for k,frame in frames.items()):
                raise ValueError('Dimensões incompatíveis com o efeito')
            result = paint(raw,0,src,exact_only=True)
            if sprites(result[0])!=src or not unchanged_logic(raw,result[0]):
                raise ValueError('Substituição incompleta do efeito')
            return result
        return None
    if kind=='Barreira':
        if settings.get('arena')!=NATAL:
            return None
        path = pack.winter/'Barreiras'/(key+'.png')
        if not path.is_file():
            return None
        return jpeg(fit_background(raw,limited(path)),len(raw)),0,0
    if kind=='Arena':
        choice = settings.get('arenas',{}).get(key,settings.get('arena',SAME))
        if choice==SAME:
            return None
        name = pack.scene(key,choice)
        if name==SAME:
            return None
        return jpeg(fit_background(raw,limited(pack.arenas[name])),len(raw)),0,0
    if kind=='Mapa':
        mode = settings.get('map',0)
        if mode==WINTER:
            # The tile basename is a content ID, not a coordinate.
            if classify(slot.name)!=('Mapa',key):
                raise ValueError('Identificador de mapa inválido')
            path = pack.winter/'Mapas'/key/Path(slot.name).name
            if not path.is_file() or map_prefix(slot) in pack.panorama_groups:
                box = pack.layout.get(slot.name)
                if key not in pack.panoramas or (not box and not slot.name.endswith('/sceneMap.jpg')):
                    raise ValueError('Bloco sem arte ou coordenadas de Natal')
                # All reviewed blocks, including recovered grids, share one raster.
                size=panorama.REVIEWED.get(key)
                if box and size!=box[-2:]:
                    size=None
                # Reuse a tile only for its own grid, panorama and byte budget.
                tile=getattr(pack,'tiles',{}).get(slot.name,{})
                if tile and tile.get('size')==len(raw) and tuple(tile.get('box') or ())==tuple(box or ()) and not any(pack.seams.get(slot.name) or ()):
                    if key not in pack.canvas_signatures:
                        pack.canvas_signatures[key]=sha256(limited(pack.panoramas[key])).hexdigest()
                    h=tile.get('sha','')
                    if tile.get('source')==pack.canvas_signatures[key] and isinstance(h,str) and re.fullmatch('[a-f0-9]{64}',h):
                        if sha256(raw).hexdigest()==h:
                            return raw,0,0
                        ready=pack.winter/'Edicao85'/(h+'.jpg')
                        if ready.is_file():
                            data=limited(ready)
                            if (len(data)==len(raw) and sha256(data).hexdigest()==h and
                                    picture(data).format=='JPEG' and picture(data).size==picture(raw).size):
                                return data,0,0
                identity=(key,size)
                if pack.last_map[0]!=identity:
                    if pack.panoramas[key] == sprite_bank.MAPS.get(key):
                        art=sprite_bank.sheet(pack.panoramas[key].stem).convert('RGB')
                    else:
                        art=picture(limited(pack.panoramas[key])).convert('RGB')
                    pack.last_map=identity,panorama.canvas(art,size) if size else art
                return panorama.render(raw,pack.last_map[1],box,pack.seams.get(slot.name)),0,0
            data = limited(path)
            im = picture(data)
            if im.format!='JPEG' or im.size!=picture(raw).size:
                raise ValueError('Bloco de mapa incompatível')
            return (data if len(data)==len(raw) else jpeg(im,len(raw))),0,0
        if mode:
            return jpeg(landscape(picture(raw),mode),len(raw)),0,0
    elif kind=='Música':
        choice = settings.get('tracks',{}).get(key,settings.get('music',SAME))
        if choice!=SAME:
            return music(limited(pack.tracks[choice]),len(raw)),0,0
        info = getattr(pack,'sound_index',{}).get(key)
        if settings.get('automatic') and info and key in pack.audio:
            audio = limited(pack.audio[key])
            if info.get('audio')!=sha256(audio).hexdigest():
                raise ValueError('Trilha local divergente')
            rendered=music(audio,len(raw))
            if raw==rendered:
                if settings.get('matching') is not None:
                    settings['matching'][kind]+=1
                return None
            if info.get('bytes')!=len(raw) or sha256(raw).hexdigest() not in (info.get('sha256'),*info.get('alternate',[])):
                raise ValueError('Outra versão do áudio de cena')
            return rendered,0,0
    elif theme in (WINTER,EXTENDED) and kind in ACTORS:
        if not swap and key in protagonists.ACTORS:
            source = hero_art(raw,kind,key,pack,allow_tailoring=True)
            return outfit.full_swap(raw,source) if source else None
        if not safe and not swap and kind!='Luta' and key in pack.cast:
            try:
                return festival.adapt(raw,slot,model(pack.cast[key]))
            except ValueError:
                if f'{kind}-{key}' not in pack.costumes:
                    raise
        path = pack.costumes.get(f'{kind}-{swap or key}')
        if not path and not swap:
            path = pack.models.get((kind,key))
        if path:
            source = model(path, raw if kind=='Luta' else None)
            if not swap:
                frames,actions = sprites(raw)
                if source==(frames,actions):
                    if safe and settings.get('automatic') and settings.get('matching') is not None:
                        settings['matching'][kind] += 1
                    return None
                if source[1]!=actions or frames.keys()!=source[0].keys():
                    raise ValueError('Traje de outra versão do modelo')
            if kind=='Luta' or safe:
                return outfit.full_swap(raw,source)
            return paint(raw,0,source)
        if safe and not swap:
            # Safe automatic mode only reports a full-model miss; it does not
            # recolor a cape/fabric fragment and label it as a complete outfit.
            return None
        if not swap and theme==EXTENDED and kind in ('Vila','Luta') and key.startswith(('10','11','13','19')):
            swatch = pack.fabrics.get(str(int(key)%6))
            if swatch:
                src = motion.embroidery(raw,limited(swatch),battle=kind=='Luta')
                if src:
                    return paint(raw,0,src)
        if swap:
            src = donor(kind,swap)
            if not src:
                raise ValueError('Modelo ausente nesta categoria')
            return outfit.full_swap(raw,src)
        return None
    elif theme in (WINTER,EXTENDED) and kind in ('Retrato','Veste'):
        if safe and not swap:
            if kind=='Veste':
                # Keep the exact garment. Never substitute a different cape.
                if picture(raw).size==(71,84):
                    garment=getattr(pack,'garments',{}).get(key)
                    if settings.get('adaptive') and garment:
                        return interface_icons.garment(raw,limited(garment)),0,0
                    return interface_icons.makeover(raw,'fashion/'),0,0
                return None
            source = portrait_source(slot,pack)
            if picture(raw).size==(178,68) and '176x68' in pack.borders:
                # Some BR cards have an extra transparent column on each side.
                trim=picture(limited(pack.borders['176x68'])).convert('RGBA')
                frame=Image.new('RGBA',(178,68))
                frame.paste(trim,(1,0))
                return festival.portrait(raw,raw,motion.encode(frame)),0,0
            if source and picture(raw).size==picture(limited(source)).size:
                frame = pack.borders.get('%dx%d'%picture(raw).size)
                return interface_icons.portrait(raw,limited(source),limited(frame) if frame else None),0,0
        if kind=='Retrato' and not swap and key in pack.portraits:
            frame = pack.borders.get('%dx%d'%picture(raw).size)
            return festival.portrait(raw,limited(pack.portraits[key]),limited(frame) if frame else None),0,0
        if kind=='Retrato' and not swap:
            im = picture(raw).convert('RGBA')
            path = pack.borders.get('%dx%d'%im.size)
            if path:
                frame = picture(limited(path)).convert('RGBA')
                if frame.size!=im.size:
                    raise ValueError('Moldura incompatível')
                out = Image.alpha_composite(im,frame)
                return icon(raw,0,motion.encode(out)),0,0
        path = pack.winter/kind/f'{swap or key}.png'
        if path.is_file():
            return icon(raw,0,limited(path)),0,0
        dest = pack.faces if kind=='Retrato' else pack.outfits
        return (icon(raw,0,limited(dest[swap])),0,0) if swap in dest else None
    elif kind in ACTORS and (theme or swap):
        src = donor(kind,swap) if swap else None
        if swap and not src and (not theme or kind=='Luta'):
            raise ValueError('Modelo ausente nesta categoria')
        if kind=='Luta' and swap:
            return outfit.full_swap(raw,src,theme)
        return paint(raw,theme,src)
    elif kind in ('Retrato','Veste') and (theme or swap):
        dest = pack.faces if kind=='Retrato' else pack.outfits
        src = limited(dest[swap]) if swap in dest else None
        if not src and not theme:
            raise ValueError('Retrato ausente')
        return icon(raw,theme,src),0,0
    return None


def unchanged_logic(before,after):
    def other(data):
        # Keep definition order, IDs and indexed bitmap dimensions, plus all non-image bytes.
        return [(t,d[:2] if t==35 else d[:7] if t==36 and d[2:3] in (b'\x03',b'\x05') else d)
                for t,_,_,d in tags(inflate(data))]
    return other(before)==other(after) or elemental.same_stone(before,after) or effect_inks.same(before,after)


def portrait_source(slot,pack):
    if slot.key in CROSS_GENERATION:
        return None
    path = pack.ossia.get(slot.key)
    if path:
        size = picture(limited(path)).size
        if size in ((176,68),(110,100)) and slot.name.endswith(
                '/head_%d_%d/%s.png'%(*size,slot.key)):
            return path
    return None


def revision(stamp,slot,pack,settings=None):
    if sprite_bank.native_battle(slot):
        return stamp + "-poses887"
    if sprite_bank.plan(slot):
        stamp += sprite_bank.revision(slot.kind + slot.key)
    if slot.kind in ('Perfil','Diálogo','Efeito'):
        meta = (getattr(pack,'fx_index',{}).get(slot.key) if slot.kind=='Efeito'
                else getattr(pack,'repairs',{}).get(slot.name))
        stamp += '-'+sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
    if slot.kind=='Efeito':
        atlas = getattr(pack,'illustrated',{}).get(slot.key)
        if atlas:
            stamp += '-fx-'+sha256(limited(atlas)).hexdigest()
    if slot.kind in EDITION_IMAGES:
        choices = getattr(pack,'images',{}).get(slot.name,{})
        if choices or (slot.key in CROSS_GENERATION and slot.kind in ('Retrato','Perfil','Diálogo')):
            stamp += '-imagens2-'+sha256(json.dumps(choices,sort_keys=True).encode()).hexdigest()
    if slot.kind=='Diálogo':
        pose=getattr(pack,'busts',{}).get(slot.key+'-'+Path(slot.name).stem)
        if pose:
            stamp+='-pose-'+sha256(limited(pose)).hexdigest()
    if slot.kind=='Música':
        path = getattr(pack,'audio',{}).get(slot.key)
        info = getattr(pack,'sound_index',{}).get(slot.key)
        return stamp+'-audio-'+sha256(json.dumps(info,sort_keys=True).encode()+(limited(path) if path else b'')).hexdigest()
    if slot.kind in ACTORS+EXTRA_ACTORS:
        prefix = slot.kind+'-'+slot.key+'-'
        stamp += '-actor887'
        variants = [p for n,p in getattr(pack,'variants',{}).items() if n.startswith(prefix)]
        variants.extend(p for n,p in getattr(pack,'sheets',{}).items() if n.startswith(prefix))
        for directory in POSE_FOLDERS:
            variants.extend(getattr(pack,'actor_sources',{}).get((prefix[:-1],directory),{}).values())
        for path in (pack.costumes.get(prefix[:-1]),pack.models.get((slot.kind,slot.key))):
            if path:
                variants.append(path)
        if variants:
            digest = sha256()
            for path in sorted(set(variants)):
                digest.update(path.parent.name.encode())
                digest.update(path.name.encode())
                digest.update(sha256(limited(path)).digest())
            stamp += '-var-'+digest.hexdigest()
    if slot.kind=='Retrato':
        digest = sha256()
        for path in (pack.ossia.get(slot.key),pack.portraits.get(slot.key),*pack.borders.values()):
            if path:
                digest.update(sha256(limited(path)).digest())
        return stamp+'-retratos7-'+digest.hexdigest()
    if slot.kind=='Veste':
        garment=getattr(pack,'garments',{}).get(slot.key)
        return stamp+'-roupa9-'+(sha256(limited(garment)).hexdigest() if garment else interface_icons.REVISION)
    if slot.kind=='Ícone':
        return stamp+'-'+interface_icons.REVISION
    if slot.kind=='Arena':
        options = settings or {}
        choice = options.get('arenas',{}).get(slot.key,options.get('arena',NATAL))
        art = pack.arenas.get(pack.scene(slot.key,choice))
    elif slot.kind=='Provador':
        art = pack.costumes.get('Provador-'+slot.key)
    elif slot.kind=='Missão':
        art = pack.costumes.get('Missão-'+slot.key) or pack.cast.get(slot.key)
    elif slot.kind in ('Vila','Ficha','Luta'):
        art = pack.costumes.get(slot.kind+'-'+slot.key) or pack.models.get((slot.kind,slot.key))
    elif slot.kind in ('Perfil','Diálogo'):
        art = getattr(pack,'busts',{}).get(slot.key) or pack.cast.get(slot.key) or pack.fabrics.get(str(int(slot.key)%6))
    elif slot.kind=='Ilustração':
        art=pack.story.get(slot.key)
    elif slot.kind=='Efeito':
        if slot.key in elemental.CAPTURE_5:
            stamp += '-efeito7'
        if slot.key in pack.effects:
            stamp += '-zip-efeito2'
        art=pack.jutsus.get(slot.key) or pack.effects.get(slot.key)
    else:
        return stamp
    if not art:
        if slot.kind in ACTORS and slot.key in protagonists.ACTORS:
            return stamp+'-protagonist-tailor-v1'
        if slot.kind in ACTORS+EXTRA_ACTORS:
            return stamp if variants or sprite_bank.plan(slot) else stamp+'-sem-modelo-completo'
        return stamp
    return stamp+'-'+sha256(limited(art)).hexdigest()


def map_prefix(slot):
    return slot.name.split('/assets/scene/map/',1)[0]+'/assets/scene/map/'+slot.key+'/'


def plan_maps(folder,rows,db,pack,settings,stamp,stats,details,progress=lambda *_:None,index_stream=None):
    """Stage complete maps on one source of art. Roll back old partial edits."""
    groups = {}
    for slot in rows:
        if slot.kind == 'Mapa':
            groups.setdefault(map_prefix(slot),[]).append(slot)
    mode = settings.get('map',0)
    if not mode or not groups:
        return [],{}
    complete_only = settings.get('complete_maps_only')
    resident = bool(settings.get('resident_art') and mode==WINTER)
    pack.layout = panorama.layouts(folder,{slots[0].key for slots in groups.values()},index_stream)
    pack.panorama_groups.clear()
    pack.seams.clear()
    pack.recovered_grids.clear()
    expected = {}
    for name in pack.layout:
        prefix = name.rsplit('ImgItem/',1)[0]
        expected.setdefault(prefix,set()).add(name)
    staged, revisions = [],{}
    recipe = str(stamp)+('-panorama-884-' if resident else '-panorama-3-')+str(mode)
    for position,(prefix,slots) in enumerate(groups.items(),1):
        progress(position,len(groups),'Mapas')
        key = slots[0].key
        tiles = expected.get(prefix,set())
        if not tiles and settings.get('consistent_maps'):
            local = panorama.local_grid(prefix,key,pack.grids.get(prefix),{slot.name for slot in slots})
            if local:
                tiles=set(local)
                pack.layout.update(local)
                pack.recovered_grids.add(prefix)
                details.append(f'Mapa {key} • grade recuperada da captura compatível')
        if tiles:
            background = tiles | {prefix+'sceneMap.jpg'}
            extra = [slot for slot in slots if slot.name not in background]
            if extra:
                if complete_only and stamp:
                    # A former build could relight tiles before the grid arrived.
                    # Undo only automatic edits for the same URL and exact digest.
                    for slot in extra:
                        if db.execute('select 1 from prepared where k=? and digest=?',
                                      (backup_id(folder,slot),slot.digest)).fetchone():
                            current,base = original(db,folder,slot)
                            if current!=base:
                                staged.append((slot,current,base,base))
                                stats['Mapa'] += 1
                details.append(f'Mapa {key} • {len(extra)} arquivos fora da grade excluídos do tema')
                slots = [slot for slot in slots if slot.name in background]
        names = {slot.name for slot in slots}
        continuous = settings.get('continuous_maps') and not complete_only
        if resident:
            stats['Blocos previstos'] += len(tiles)
            stats['Blocos presentes'] += len(tiles & names)
        complete = bool(tiles and tiles | {prefix+'sceneMap.jpg'} == names and (len(names)==len(slots) or continuous))
        reason = 'cache incompleto' if tiles else 'coordenadas ausentes ou inválidas'
        # Some clients retain only the visited portion of a map. Enable
        # progressive coverage only for reviewed grids and their matching art.
        partial = (not complete_only and not complete and mode==WINTER and settings.get('progressive_maps')
                   and (prefix+'sceneMap.jpg' in names or continuous)
                   and bool(tiles & names) and key in pack.panoramas
                   and panorama.reviewed(key,pack.layout[next(iter(tiles))],pack.panoramas[key]))
        consistent = settings.get('consistent_maps') and mode==WINTER
        if partial and consistent and not continuous:
            pack.seams.update(panorama.transitions(tiles,names,pack.layout))
        lighting = bool(not resident and not complete_only and consistent and not complete and not partial and (len(names)==len(slots) or continuous))
        eligible = complete or partial or lighting
        if eligible and mode==WINTER and not lighting:
            direct = all((pack.winter/'Mapas'/key/Path(name).name).is_file()
                         for name in tiles | {prefix+'sceneMap.jpg'})
            if (not direct or partial or (consistent and key in pack.panoramas)) and key in pack.panoramas:
                pack.panorama_groups.add(prefix)
            elif not direct:
                lighting = bool(not resident and consistent and not complete_only)
                eligible = lighting
                reason = 'sem arte completa para este mapa'
        if resident and not eligible and tiles:
            reason = ('sem arte do mapa' if key not in pack.panoramas else
                      'sem blocos identificados' if not (tiles & names) else 'panorama e grade incompatíveis')
        category = 'Mapas por trechos' if partial else 'Mapas completos'
        coverage = (f'{len(tiles & names)}/{len(tiles)} blocos por trechos' if partial
                    else f'conjunto completo de {len(slots)} arquivos')
        if lighting:
            category = 'Mapas com luz local'
            coverage = f'iluminação da arte nativa • {len(slots)} arquivos • {len(tiles & names)}/{len(tiles)} blocos identificados'
        if tiles:
            count=len(tiles & names)
            coverage+=f' • cache {count}/{len(tiles)} • faltam {len(tiles)-count} • ' + (
                'visão geral presente' if prefix+'sceneMap.jpg' in names else 'sem visão geral')
        signature = sha256(repr(sorted((n,pack.layout[n]) for n in tiles)).encode()).hexdigest()
        version = recipe+'-'+signature+('-luz2' if lighting else '')
        if prefix in pack.recovered_grids:
            version += '-grade-local'
        if consistent and not (continuous and prefix in pack.panorama_groups):
            version += '-'+sha256(repr(sorted(names)).encode()).hexdigest()
        if eligible and prefix in pack.panorama_groups:
            try:
                version += '-'+sha256(limited(pack.panoramas[key])).hexdigest()
            except (OSError,ValueError):
                eligible = False
                reason = 'panorama indisponível'
        elif eligible and mode==WINTER and not lighting:
            checksums = sha256()
            try:
                for name in sorted(names):
                    path = pack.winter/'Mapas'/key/Path(name).name
                    checksums.update(sha256(limited(path)).digest())
                version += '-'+checksums.hexdigest()
            except (OSError, ValueError):
                eligible = False
                reason = 'arte local indisponível'
        if eligible and stamp and all(db.execute(
                'select 1 from prepared where k=? and digest=? and version=?',
                (backup_id(folder,slot),slot.digest,version)).fetchone() for slot in slots):
            if resident:
                stats['Blocos aplicados'] += len(tiles & names)
            stats[category] += 1
            details.append(f'Mapa {key} • {coverage} • conferido')
            stats['Em dia'] += len(slots)
            stats['Verificado · Mapa'] += len(slots)
            continue
        verified_tiles = set()
        if stamp and eligible and continuous and prefix in pack.panorama_groups:
            pending=[]
            for slot in slots:
                if db.execute('select 1 from prepared where k=? and digest=? and version=?',
                              (backup_id(folder,slot),slot.digest,version)).fetchone():
                    stats['Em dia']+=1
                    stats['Verificado · Mapa']+=1
                    if slot.name in tiles:
                        verified_tiles.add(slot.name)
                else:
                    pending.append(slot)
            slots=pending
        originals = [(slot,*original(db,folder,slot)) for slot in slots]
        manual=[slot for slot,current,base in originals if stamp and current!=base and not db.execute(
                'select 1 from prepared where k=? and digest=?',
                (backup_id(folder,slot),slot.digest)).fetchone()]
        if manual:
            if complete_only:
                eligible = False
                reason = 'edição manual preservada'
            elif not continuous:
                stats['Manuais']+=len(slots)
                details.append(f'Mapa {key} • conjunto manual preservado')
                continue
            stats['Manuais']+=len(manual)
            details.append(f'Mapa {key} • {len(manual)} edições manuais preservadas')
            originals=[row for row in originals if row[0] not in manual]
            category='Mapas por trechos'
            coverage=coverage.replace('conjunto completo','conjunto com edição manual')
        replacements = []
        if eligible:
            deferred = 0
            for slot,current,base in originals:
                try:
                    source = recovered(slot,base,pack) if consistent else base
                    result = ((panorama.relight(source),0,0) if lighting else
                              change(slot,source,pack,settings,None))
                    if not result or len(result[0])!=slot.size or picture(result[0]).size!=picture(base).size:
                        raise ValueError('Bloco incompatível')
                    replacements.append((slot,current,base,result[0]))
                except (ValueError,KeyError,IndexError,struct.error,OSError,OverflowError,Image.DecompressionBombError):
                    if continuous and prefix in pack.panorama_groups:
                        # A tile that is still downloading or too small for the
                        # new JPEG must not undo verified neighbouring tiles.
                        deferred += 1
                        continue
                    eligible = False
                    reason = 'arte incompatível com os blocos ou tamanhos do cache'
                    break
            if deferred:
                stats['Ignorados'] += deferred
                category = 'Mapas por trechos'
                coverage += f' • {deferred} pendentes para nova verificação'
        if eligible:
            if resident:
                verified_tiles.update(s.name for s,_,base,new in replacements if s.name in tiles and new!=base)
                stats['Blocos aplicados'] += len(verified_tiles)
                coverage += f' • {len(verified_tiles)} blocos com arte verificada'
                if not verified_tiles:
                    category = 'Mapas sem conjunto completo'
                elif len(verified_tiles)!=len(tiles):
                    category = 'Mapas por trechos'
            stats[category] += 1
            details.append(f'Mapa {key} • {coverage}')
        else:
            art = 'panorama local' if key in pack.panoramas else 'sem panorama local'
            overview = 'visão geral presente' if prefix+'sceneMap.jpg' in names else 'sem visão geral'
            details.append(f'Mapa {key} • {reason} • {len(tiles & names)}/{len(tiles)} blocos • {overview} • {art}')
            # Older builds could prepare only some tiles. Restore only media
            # with an exact receipt in the existing backup database.
            replacements = [(slot,current,base,base) for slot,current,base in originals]
            stats['Mapas sem conjunto completo'] += 1
            if any(current!=base for _,current,base,_ in replacements):
                details.append(f'Mapa {key} • conjunto parcial restaurado')
        for slot,current,base,new in replacements:
            if stamp and current==new==base and eligible:
                settings.get('matching',Counter())['Mapa'] += 1
            if stamp and current==new and base!=current:
                if settings.get('verified_maps') is not None:
                    settings['verified_maps'].append((backup_id(folder,slot),slot.digest,version))
                stats['Em dia'] += 1
                stats['Verificado · Mapa'] += 1
            if current!=new:
                staged.append((slot,current,base,new))
                revisions[slot.name]=version
                stats['Mapa'] += 1
    return staged,revisions


def record_appearance(slot,source,stats,details):
    stats['Aparência '+source] += 1
    details.append(f'Personagem {slot.kind} {slot.key} • {source}')
    if slot.key=='10000101' and source=='Atlas':
        stats['Rubi '+slot.kind] += 1


def appearance(slot,base,new,options):
    if slot.name in options.get('atlas87',()):
        return 'Atlas'
    if slot.name in options.get('dyed',()):
        return 'Acabamento'
    # A pose ZIP can itself contain just a recolour. Only count a visibly
    # changed contour as a new silhouette, ignoring compression noise.
    before,_ = sprites(base)
    after,_ = sprites(new)
    for key,frame in before.items():
        if frame==after[key]:
            continue
        a=picture(frame).convert('RGBA').getchannel('A')
        b=picture(after[key]).convert('RGBA').getchannel('A')
        if a.size==b.size and a.height>=32:
            delta=ImageChops.difference(a,b)
            if sum(delta.histogram()[128:]) > max(15,a.width*a.height//40):
                return 'Silhueta'
    return 'Acabamento'


def apply(folder,shown,backup,pack,settings,restore=False,progress=lambda *_:None,*,restore_kinds=None):
    ensure_idle()
    progress(0,len(shown),'Conferindo o perfil')
    saved = backup.parent
    saved.mkdir(exist_ok=True,parents=True)
    db = sqlite3.connect(backup)
    try:
        db.execute('create table if not exists originals(k blob,applied blob,old blob,'
                   'checksum blob,primary key(k,applied))')
        db.execute('create table if not exists prepared(k blob, digest blob, version text, primary key(k,digest))')
        stamp = settings.get('automatic') if not restore else None
        db.execute('pragma synchronous=FULL')
        with exclusive(folder/'index') as index_stream:
            ensure_idle()
            # Validate only the selected profile using the already locked
            # index. Opening it a second time on Windows fails with share=0.
            fresh = scan(folder,profile_only=True,index_stream=index_stream)
            if len(fresh)!=1 or fresh[0]!=(folder,shown):
                raise ProfileChanged('A lista mudou. Clique em Atualizar antes de continuar.')
            stats = Counter()
            details = []
            checked = []
            package_matches = set()
            if restore:
                staged,revisions = [],{}
            else:
                if stamp and (settings.get('continuous_maps') or settings.get('complete_maps_only')):
                    pack.enable_atlas()
                staged,revisions = plan_maps(folder,shown,db,pack,dict(settings,verified_maps=checked),stamp,stats,details,progress,index_stream)
            sources = {(s.kind,s.key):s for s in shown if s.kind in ACTORS+EXTRA_ACTORS}
            def donor(kind,code):
                if (kind,code) in sources:
                    return sprites(original(db,folder,sources[kind,code])[1])
                file = pack.costumes.get(kind+'-'+code) or pack.models.get((kind,code))
                return model(file) if file else None
            size = sum(s.size for s,*_ in staged)
            if size>200<<20:
                raise ValueError('Selecione menos grupos por vez. Limite de 200 MiB por operação.')
            for i,s in enumerate(shown):
                if restore and restore_kinds is not None and s.kind not in restore_kinds:
                    continue
                progress(i+1,len(shown),s.kind)
                if s.kind=='Mapa' and not restore:
                    continue
                packaged = stamp and (s.kind,s.key) in getattr(pack,'models',{})
                packaged_arena = False
                if stamp and s.kind=='Arena':
                    choice = settings.get('arenas',{}).get(s.key,settings.get('arena',NATAL))
                    packaged_arena = pack.scene(s.key,choice)!=SAME
                if stamp and settings.get('mains_only') and not packaged and not packaged_arena and not main_resource(s) and not (
                        s.kind=='Evento' or (s.kind=='Vila' and len(s.key)==5)):
                    continue
                if stamp:
                    try:
                        version=revision(stamp,s,pack,settings)
                    except (OSError,ValueError):
                        stats['Ignorados'] += 1
                        continue
                    if (settings.get('adaptive') or enemy(s) or (s.kind=='Vila' and len(s.key)==5)) and version.endswith('-sem-modelo-completo'):
                        version=version.removesuffix('-sem-modelo-completo')+'-tecido-local'
                    revisions[s]=version
                    no_full_source = version.endswith('-sem-modelo-completo')
                    actor = settings.get('resident_art') and s.kind in ACTORS+EXTRA_ACTORS
                    saved = db.execute('select version from prepared where k=? and digest=?',
                                       (backup_id(folder,s),s.digest)).fetchone()
                    if saved and actor and saved[0] in (version+'#Atlas',version+'#Silhueta',version+'#Acabamento',version+'#Pacote'):
                        record_appearance(s,saved[0].rsplit('#',1)[1],stats,details)
                        stats['Em dia'] += 1
                        stats['Verificado · '+s.kind] += 1
                        continue
                    if saved and saved[0]==version and (not actor or no_full_source):
                        if no_full_source:
                            stats['Sem modelo completo'] += 1
                            details.append(f'{s.kind} {s.key} • sem modelo completo compatível')
                        else:
                            stats['Em dia'] += 1
                            stats['Verificado · '+s.kind] += 1
                        continue
                else:
                    no_full_source = False
                current,base = original(db,folder,s)
                if no_full_source and s.kind=='Vila' and s.key=='91000500':
                    if sha256(base).hexdigest() in {'4129d9616fe16cb3a970197f04f3a4837945fc862d9916a7b41654da3de65a41'}:
                        details.append('Vila 91000500 • camada transparente verificada')
                        no_full_source=False
                if no_full_source:
                    stats['Sem modelo completo'] += 1
                    details.append(f'{s.kind} {s.key} • sem modelo completo compatível')
                if stamp and current!=base and not db.execute(
                        'select 1 from prepared where k=? and digest=?',
                        (backup_id(folder,s),s.digest)).fetchone():
                    stats['Manuais'] += 1
                    continue
                # Only retire a previous automatic edit of this exact cache entry.
                # An independent manual edit or a fresh download has no such receipt.
                retire_kind = s.kind in (*ANIMATED,*EXTRA_ACTORS,*PANELS,'Veste','Cena','Retrato','Música','Ícone')
                retire = stamp and retire_kind and current!=base and db.execute(
                    'select 1 from prepared where k=? and digest=?',
                    (backup_id(folder,s),s.digest)).fetchone()
                try:
                    if restore:
                        result = (base,0,0)
                    else:
                        options = settings
                        if stamp and actor:
                            options = dict(settings,dyed=set(),atlas87=set(),costume_source={})
                        if stamp and settings.get("mains_only") and (packaged or enemy(s) or sprite_bank.plan(s) or (s.kind=="Vila" and len(s.key)==5)):
                            options = dict(options, adaptive=True)
                        result = change(s,base,pack,options,donor)
                    if result and s.kind in PANELS+('Ícone','Veste','Retrato') and result[0]!=base:
                        before = picture(base).convert('RGBA')
                        after = picture(result[0]).convert('RGBA')
                        actor_panel = s.kind in ('Perfil','Diálogo') and settings.get('swaps',{}).get(s.key,s.key) in pack.cast
                        if s.kind in ('Perfil','Diálogo') and not settings.get('swaps',{}).get(s.key):
                            actor_panel |= s.key in getattr(pack,'busts',{})
                        actor_panel |= s.kind=='Veste' and bool(settings.get('adaptive')) and s.key in getattr(pack,'garments',{})
                        if actor_panel and (not after.getbbox() or after.getchannel('A').getextrema()[0]!=0):
                            raise ValueError('Recorte de personagem inválido')
                        icon_sources = pack.images.get(s.name) if s.kind=='Ícone' else None
                        icon_art = (icon_sources and
                                    icon_sources.get(sha256(base).hexdigest())==sha256(result[0]).hexdigest())
                        if icon_art and not after.getbbox():
                            raise ValueError('Ícone sem arte visível')
                        if not (actor_panel or icon_art) and (s.kind in PANELS+('Ícone',) or (settings.get('safe_visuals') and s.kind=='Veste')) and before.getchannel('A').tobytes()!=after.getchannel('A').tobytes():
                            raise ValueError('A transparência do painel mudou')
                        if before.convert('RGBa').tobytes()==after.convert('RGBa').tobytes():
                            if stamp:
                                settings.get('matching',Counter())[s.kind]+=1
                            result = None
                    if stamp and actor and result and result[0]==base and s.name in options.get('costume_source',{}):
                        record_appearance(s,'Pacote',stats,details)
                        if current==base:
                            checked.append((backup_id(folder,s),s.digest,version+'#Pacote'))
                            stats['Em dia'] += 1
                            stats['Verificado · '+s.kind] += 1
                            continue
                        # A prior automatic coat may cover an exact ZIP match.
                        # Only record that match once the write is verified.
                        package_matches.add(s)
                        revisions[s] = version+'#Pacote'
                    if stamp and result and result[0]==base and s.kind in ('Retrato','Fase'):
                        settings.get('matching',Counter())[s.kind]+=1
                    if not result and s.kind in ACTORS+EXTRA_ACTORS and (settings.get('adaptive') or (stamp and enemy(s))):
                        if s.key=='91000500' and sha256(base).hexdigest()=='4129d9616fe16cb3a970197f04f3a4837945fc862d9916a7b41654da3de65a41':
                            details.append('Vila 91000500 • camada transparente verificada')
                        else:
                            stats['Sem modelo completo']+=1
                            details.append(f'{s.kind} {s.key} • sem modelo completo compatível')
                    if not result and retire:
                        if actor and saved and saved[0].endswith(('#Atlas','#Silhueta')):
                            details.append(f'Personagem {s.kind} {s.key} • mantido o modelo anterior, sem substituto compatível')
                            continue
                        result = (base,0,0)
                    if no_full_source and stamp:
                        # Remember the missing-source state, but not as an active visual.
                        # A later package with a full model gets a different content hash.
                        checked.append((backup_id(folder,s),s.digest,version))
                    if ((settings.get('safe_visuals') or settings.get('swaps')) and not restore and result and result[0]!=base
                            and s.kind in ACTORS+EXTRA_ACTORS):
                        outfit.check_body_bounds(base,result[0],battle=s.kind=='Luta')
                        path=pack.variants.get(f'{s.kind}-{s.key}-{sha256(base).hexdigest()}')
                        if s.name in options.get('atlas87',()):
                            details.append(f'{s.kind} {s.key} • Atlas R8.7 • {result[1]} imagens vinculadas')
                        elif s.name in settings.get('sheets',()):
                            details.append(f'{s.kind} {s.key} • Prancha por sequência • {result[1]} quadros')
                        elif s.name in options.get('dyed',()):
                            details.append(f'{s.kind} {s.key} • Tecido local • {result[1]} quadros')
                        elif path and not stamp:
                            details.append(f'{s.kind} {s.key} • {path.parent.name} • {result[1]} quadros')
                    if stamp and actor and result and result[0]!=base:
                        if s.name not in options['atlas87'] and s.name not in options['costume_source']:
                            check_costume_cycle(base,s.kind,*sprites(base),sprites(result[0])[0])
                        if len(result[0])!=s.size or not unchanged_logic(base,result[0]):
                            raise ValueError('Estrutura da animação incompatível')
                        source = appearance(s,base,result[0],options)
                        record_appearance(s,source,stats,details)
                        version += '#'+source
                        revisions[s] = version
                        if s.name in options.get('costume_source',{}):
                            details.append(f"Personagem {s.kind} {s.key} • pasta {options['costume_source'][s.name]}")
                    if stamp and result and current==result[0] and base!=current:
                        checked.append((backup_id(folder,s),s.digest,version))
                        stats['Em dia'] += 1
                        stats['Verificado · '+s.kind] += 1
                    if not result or current==result[0]:
                        continue
                    new,count,swapped = result
                    if len(new)!=s.size:
                        raise ValueError('Tamanho inválido')
                    if s.kind in ANIMATED+EXTRA_ACTORS and not unchanged_logic(current,new):
                        raise ValueError('O modelo não preservou os dados da animação')
                    if s.kind in PANELS+('Arena','Barreira','Mapa','Veste','Retrato','Ícone') and picture(new).size!=picture(base).size:
                        raise ValueError('Dimensões diferentes')
                except (ValueError,KeyError,IndexError,struct.error,OSError,ParseError,zipfile.BadZipFile) as e:
                    stats['Ignorados'] += 1
                    if isinstance(e,ValueError) and str(e).startswith('Traje sem todos os quadros'):
                        stats['Trajes sem preparo'] += 1
                    reason = str(e) if isinstance(e,ValueError) and len(str(e))<=60 else type(e).__name__
                    if not retire or (stamp and actor and saved and saved[0].endswith(('#Atlas','#Silhueta'))):
                        details.append(f'{s.kind} {s.key} • ignorado ({reason})')
                        continue
                    new,count,swapped = base,0,0
                    # Retry on the next launch if the missing file is repaired.
                    revisions[s] = 'retry'
                    details.append(f'{s.kind} {s.key} • restaurado ({reason})')
                size += len(new)
                if size>200<<20:
                    raise ValueError('Selecione menos grupos por vez. Limite de 200 MiB por operação.')
                staged.append((s,current,base,new))
                stats[s.kind] += 1
                stats['Quadros'] += count
                stats['Poses trocadas'] += swapped
                details.append(f'{s.kind} {s.key} • {count} quadros • {swapped} trocas' if count else f'{s.kind} {s.key}')
            if not restore and settings.get('linked_swaps'):
                changed={(s.kind,s.key) for s,_,base,new in staged if new!=base}
                for key in settings.get('swaps',{}):
                    # A portrait or hanger icon alone cannot confirm an equipped swap.
                    if key not in settings['linked_swaps']:
                        continue
                    expected={(s.kind,key) for s in shown if s.key==key and s.kind in ('Luta','Vila','Provador','Ficha')}
                    if not expected or not expected<=changed:
                        raise ValueError('Troca incompleta para '+key+'. Confira as poses de vila, provador, ficha e luta.')
            ensure_idle()
            if not restore:
                with db:
                    db.executemany('insert or replace into originals values(?,?,?,?)',
                        ((backup_id(folder,s),sha256(new).digest(),base,sha256(base).digest())
                         for s,old,base,new in staged if new!=base))
            written = []
            try:
                for i,(s,old,base,new) in enumerate(staged):
                    progress(i+1,len(staged),'Gravando')
                    checked_write(folder,s,old,new)
                    written.append((s,old,new))
                    if new!=base:
                        stats['Gravações do tema'] += 1
                        stats['Verificado · '+s.kind] += 1
                    elif s in package_matches:
                        checked.append((backup_id(folder,s),sha256(new).digest(),revisions[s]))
                        stats['Verificado · '+s.kind] += 1
                        stats['Em dia'] += 1
                    else:
                        stats['Restaurados pela preparação'] += 1
            except BaseException as err:
                failed = 0
                for s,old,new in reversed(written):
                    try:
                        checked_write(folder,s,new,old)
                    except Exception:
                        failed += 1
                if failed:
                    raise RuntimeError('Gravação interrompida. Use Restaurar antes de jogar.') from err
                raise
            if not stamp and not restore:
                with db:
                    db.executemany('delete from prepared where k=? and digest=?',
                        ((backup_id(folder,s),sha256(new).digest()) for s,_,_,new in staged))
            if stamp:
                with db:
                    if '-compat85' in stamp:
                        replay_table(db)
                        # One verified result per URL. Keep this disposable cache
                        # separate from the originals used by Restore.
                        db.executemany('insert or replace into replay85 values(?,?,?,?)',
                            ((backup_id(folder,s),sha256(base).digest(),sha256(new).digest(),new)
                             for s,_,base,new in staged if new!=base and s.file.startswith('f_') and not s.offset))
                        if staged:
                            trim_replays(db)
                    db.executemany('insert or replace into prepared values (?,?,?)',
                        checked+[(backup_id(folder,s),sha256(new).digest(),revisions[s.name] if s.kind=='Mapa' else revisions[s])
                                 for s,_,base,new in staged if new!=base])
            stats['Total'] = len(staged)
            return stats,details
    finally:
        db.close()
