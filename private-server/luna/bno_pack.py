"""Compile the supplied BNO art against the indexed S1 resource names."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

BASE = Path(__file__).resolve().parent
RELEASE = '4a89eb7e953aa6fa9ede6f218b8d6cae3529ef30d7dea53e827df9091df12a50'
NATAL = 'Arte/Natal/'
ORDER = ['Modelos', 'Variantes', 'Pranchas', 'Elenco', 'Acabamento', 'Costura', 'Movimento']


def rasterize(folder, source, names, resources):
    rows = []
    for name in sorted(names):
        if name.startswith(NATAL+'Veste/'):
            key = '/assets/fashion/'+Path(name).name
            if key in resources:
                rows.append((name,71,84,key))
    spec = folder/'grade.tsv'
    spec.write_text(''.join('\t'.join(map(str,row))+'\n' for row in rows),encoding='utf8')
    exe = folder/'MapTiles.exe'
    out = folder/'tiles.zip'
    subprocess.run(['C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe','/nologo',
                    '/reference:System.Drawing.dll','/reference:System.IO.Compression.dll',
                    '/reference:System.IO.Compression.FileSystem.dll','/out:'+str(exe),str(BASE/'MapTiles.cs')],check=True)
    subprocess.run([str(exe),str(source),str(out),str(spec)],check=True)
    return out


def direct(z, resources):
    names = set(z.namelist())
    media = {}
    for name in sorted(names):
        filename = Path(name).name
        arena = re.match(r'Arte/Arenas/Natal (\d+) ',name)
        if arena:
            number = arena[1]
            media[f'/assets/battle/scene/{number}.jpg'] = name
        elif name.startswith(NATAL+'Barreiras/'):
            media['/assets/battle/enchantment/'+Path(name).stem+'.jpg'] = name
        elif name.startswith(NATAL+'OSSIA/'):
            media['/assets/battle/role/head_176_68/'+filename] = name
        elif name==NATAL+'Cenas/PeienTD_dibaotianxing.flv':
            media['/assets/battle/video/'+filename] = name
    for index, directory, ext in [('Recuperados/indice','Recuperados/','.bin'),('Edicao85/imagens','Edicao85/','.png')]:
        for path, variants in json.loads(z.read(NATAL+index+'.json')).items():
            key = '/'+path.split('/',1)[1]
            targets = set(variants.values())
            if len(targets)==1 and key.endswith(('.jpg','.png')):
                name = NATAL+directory+next(iter(targets))+ext
                if name in names:
                    media[key] = name
    audio = json.loads(z.read(NATAL+'AudioBR/faixas.json'))
    for cue, track in audio.items():
        name = NATAL+'AudioBR/'+cue+'.mp3'
        if hashlib.sha256(z.read(name)).hexdigest()!=track['audio']:
            raise ValueError(name)
        media['/assets/sound/scene/SE/'+cue+'.mp3'] = name
    for cue, track in {'btl07':'Guerra 01', 'btl09':'Prova 02','cicada':'NIAOJIAO','main':'ZHUZHI1'}.items():
        media['/assets/sound/scene/SE/'+cue+'.mp3'] = 'Arte/Trilhas/'+track+'.mp3'
    return {key:name for key,name in media.items() if key in resources and not key.startswith('/assets/scene/map/')}


def frames(z):
    entries = {}
    for category in ORDER + ['Efeitos','Jutsus','Atores']:
        for name in sorted(z.namelist()):
            if not name.startswith(NATAL+category+'/') or not name.endswith('.zip'):
                continue
            parts = Path(name).stem.split('-')
            kind, role = parts[:2] if category in ORDER else (category,Path(name).stem)
            with ZipFile(io.BytesIO(z.read(name))) as sheet:
                signature = 'legacy'
                if 'timeline.sha256' in sheet.namelist():
                    signature = sheet.read('timeline.sha256').decode('ascii').strip()
                    if not re.fullmatch('[0-9a-f]{64}',signature):
                        raise ValueError(name)
                entries[f'frames/{kind}/{role}/{signature}'] = name
    return entries


def put(out,key,data):
    out.writestr(ZipInfo(key,(2026,1,1,0,0,0)),data)


def build(source, kaguya, destination):
    sys.path.insert(0,str(BASE/'offline-bootstrap'))
    from package import index_file
    from resource_index import ReferenceReader
    from kaguya_pack import collect
    with source.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=RELEASE:
            raise ValueError('O arquivo não corresponde ao BNO R8.8.')
    resources = {'/'+name for _,name,*_ in ReferenceReader(index_file()).entries()}
    extra = collect(kaguya,resources)
    print('Kaguya:',Counter(p.suffix for p in extra.values()),flush=True)
    with TemporaryDirectory(dir=destination.parent) as tmp, ZipFile(source) as z:
        folder = Path(tmp)
        tiles = rasterize(folder, source, z.namelist(), resources)
        media = direct(z,resources)
        actors = frames(z)
        print(len(actors),'conjuntos de poses',flush=True)
        with ZipFile(folder/'BNO.pack','w') as out, ZipFile(tiles) as rendered:
            for key,path in sorted(extra.items()):
                media.pop(key,None)
                put(out,key,path.read_bytes())
            for key in sorted(rendered.namelist()):
                if key not in media and key not in extra:
                    put(out,key,rendered.read(key))
            for key, name in sorted(media.items()):
                raw = z.read(name)
                if raw.startswith((b'\xff\xd8',b'\x89PNG\r\n\x1a\n')) or key.endswith('.mp3') or raw.startswith(b'FLV\x01'):
                    put(out,key,raw)
                else:
                    raise ValueError(name)
            for key,name in sorted(actors.items()):
                put(out,key,z.read(name))
            for notice in ['LICENSE','TERMO-DE-USO.txt','THIRD_PARTY_NOTICES.md']:
                put(out,'notices/'+notice,z.read(notice))
        with ZipFile(folder/'BNO.pack') as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError('Chaves repetidas')
            bad = archive.testzip()
            if bad:
                raise ValueError(bad)
            print(len(archive.namelist()),'recursos em',destination)
        (folder/'BNO.pack').replace(destination)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('kaguya',type=Path)
    args = parser.parse_args()
    build(args.source, args.kaguya, BASE/'offline-bootstrap/BNO.pack')
