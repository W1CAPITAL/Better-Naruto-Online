"""Reconcile the local BR catalog with explicit, user-supplied captures."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
from zipfile import ZipFile
import zlib

from bno.cache_export import OBJECT, cache_groups, cache_items, inputs
from bno.cosmetics import classify
from bno.resources import LIMIT, catalog, reference_key

PT = re.compile(r'PT_NarutoAlpha[0-9.]+Build[0-9]+/[^:?#\\]+\Z')
CATEGORIES = (
    ('Configuração', r'(?:config/|[^/]+/.*\.(?:cfg|xml)$)'),
    ('Mapa', r'assets/scene/map/'),
    ('Veste', r'assets/(?:fashion|role/fashion)/'),
    ('Luta', r'assets/battle/role/(?:left|right)/'),
    ('NPC', r'assets/(?:role/npc/|npc/)'),
    ('Efeito', r'assets/(?:battle/effect|scene/effect)/'),
    ('Vídeo', r'assets/(?:battle/video|video)/'),
    ('Áudio', r'assets/(?:sound|music|audio)/'),
    ('Retrato', r'assets/battle/role/head_'),
    ('Interface', r'(?:flash/|assets/(?:interface|ui)/)'),
    ('Item', r'assets/bag/'),
    ('Pacote', r'.*\.pkg$'),
)
KEY_ID = re.compile(r'(?:^|/)([0-9]{4,12})(?:[_./]|$)')


def resource_metadata(key):
    path=key.split('/',1)[1]
    if path.startswith('assets/scene/map/'):
        return 'Mapa',path.split('/')[3]
    if path.startswith('assets/battle/video/'):
        return 'Vídeo',Path(path).stem
    found=classify(key)
    if found:
        return found
    for label,pattern in CATEGORIES:
        if re.match(pattern,path,re.I):
            hint=KEY_ID.search(path)
            return label,hint[1] if hint else ''
    return 'Outros',''


def recognized(path,index):
    key=reference_key(path,index)
    if key and PT.fullmatch(key) and not any(p in ('','..','.') for p in key.split('/')):
        return key
    return None


def zip_media(path,index,packages):
    with ZipFile(path) as z:
        if len(z.infolist())>LIMIT:
            raise ValueError('ZIP acima do limite de entradas')
        claims={}
        if 'inventario.json' in z.namelist() and z.getinfo('inventario.json').file_size<16<<20:
            data=json.loads(z.read('inventario.json'))
            for row in data.get('itens',[]):
                key=row.get('recurso')
                if isinstance(key,str) and key in index:
                    claims[key]=(row.get('bytes'),row.get('sha256'))
        for item in z.infolist():
            if item.is_dir() or item.flag_bits&1 or stat.S_ISLNK(item.external_attr>>16):
                continue
            if '../' in item.filename or not 0<item.file_size<=OBJECT:
                continue
            key=recognized(item.filename,index)
            if key is None:
                continue
            with z.open(item) as stream:
                digest=sha256()
                for block in iter(lambda:stream.read(1<<20),b''):
                    digest.update(block)
            result=(item.file_size,digest.hexdigest())
            if key in claims and claims[key]!=result:
                raise ValueError('SHA-256 ou tamanho divergente no inventário de '+path.name)
            if key.endswith('.pkg') and (key,result[1]) not in packages:
                packages[key,result[1]]=z.read(item)
            yield key,*result


class ClientMedia:
    """When reading a supplied CEF cache, include extra versioned media paths."""
    _path=re.compile(
        r'PT_NarutoAlpha[0-9.]+Build[0-9]+/(?:assets|config|flash)/'
        r'[A-Za-z0-9_./-]+\.(?:png|jpe?g|gif|bmp|webp|swf|cfg|xml|map|mp3|wav|ogg|'
        r'mp4|flv|f4v|pkg|bin|mme)\Z',re.I)

    def __init__(self,index):
        self.index=index

    def __contains__(self,key):
        return key in self.index or (bool(self._path.fullmatch(key)) and not any(
            part in ('','..','.') for part in key.split('/')))


def cef_media(path,index,packages):
    with inputs(path) as (members,get):
        allowed=ClientMedia(index)
        for group in cache_groups(members):
            for key,data in cache_items(group,members,get,allowed):
                digest=sha256(data).hexdigest()
                if key.endswith('.pkg'):
                    packages.setdefault((key,digest),data)
                yield key,len(data),digest


def package_members(raw):
    unpack=zlib.decompressobj()
    data=unpack.decompress(raw,64<<20)
    if not unpack.eof or unpack.unused_data:
        raise ValueError('Pacote incompleto ou acima do limite')
    offset=0
    while offset<len(data):
        if len(data)-offset<7:
            raise ValueError('Cabeçalho incompleto')
        width=int.from_bytes(data[offset:offset+2],'big')
        name_end=offset+2+width
        if not 0<width<=1024 or name_end+4>len(data):
            raise ValueError('Nome interno inválido')
        name=data[offset+2:name_end].decode('utf-8')
        size=int.from_bytes(data[name_end:name_end+4],'big')
        offset=name_end+4+size
        if offset>len(data):
            raise ValueError('Tamanho interno inválido')
        if re.fullmatch(r'(?:assets|config|flash)/[A-Za-z0-9_./-]+',name) and not any(
                part in ('','..','.') for part in name.split('/')):
            yield name,size,sha256(memoryview(data)[name_end+4:offset]).hexdigest()


def inspect_packages(target,packages):
    invalid=0
    members=set()
    with (target/'conteudo-pacotes.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(('pacote','sha256_do_pacote','caminho_interno','categoria','id_ou_referencia','bytes','sha256'))
        for (key,digest),raw in sorted(packages.items()):
            try:
                rows=list(package_members(raw))
            except (ValueError,zlib.error):
                invalid+=1
                continue
            for name,size,payload in rows:
                kind,hint=resource_metadata(key.split('/',1)[0]+'/'+name)
                members.add((name,payload))
                w.writerow((key,digest,name,kind,hint,size,payload))
    return {'pacotes_identificados':len(packages),'pacotes_com_formato_confirmado':len(packages)-invalid,
            'itens_internos_por_caminho_e_sha256':len(members)}


def report(index,archives,roots,target):
    copies=defaultdict(lambda:defaultdict(set))
    source_rows=[]
    packages={}
    for paths,reader in ((archives,zip_media),(roots,cef_media)):
        for path in paths:
            prior=set(copies)
            observed=set()
            for name,size,digest in reader(path,index,packages):
                copies[name][(size,digest)].add(path.name)
                observed.add(name)
            source_rows.append({'arquivo':path.name,'caminhos_verificados':len(observed),
                                'caminhos_novos_na_ordem_da_leitura':len(observed-prior)})
    categories=defaultdict(Counter)
    build_rows=defaultdict(Counter)
    target.mkdir(parents=True,exist_ok=True)
    columns=('caminho','build','categoria','id_ou_referencia','bytes_declarados',
             'estado','variantes_sha256','bytes_verificados_variantes')
    with (target/'catalogo-br.csv').open('w',newline='',encoding='utf-8-sig') as f, (
            target/'copias-verificadas.csv').open('w',newline='',encoding='utf-8-sig') as found:
        main=csv.writer(f,delimiter=';'); main.writerow(columns)
        proof=csv.writer(found,delimiter=';')
        proof.writerow(('caminho','build','categoria','id_ou_referencia','bytes','sha256','fontes'))
        for key,declared in sorted(index.items()):
            versions=copies.get(key,{})
            kind,hint=resource_metadata(key)
            build=key.split('/',1)[0]
            for group in (build_rows[build],categories[kind]):
                group['catalogados']+=1
                group['verificados']+=bool(versions)
                group['bytes_declarados']+=declared
            main.writerow((key,build,kind,hint,declared,'Verificado' if versions else 'Sem arquivo conferido',
                           len(versions),sum(size for size,_ in versions)))
            for (size,digest),sources in sorted(versions.items()):
                proof.writerow((key,build,kind,hint,size,digest,' | '.join(sorted(sources))))
    outside=copies.keys()-index.keys()
    with (target/'fora-do-catalogo.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(('caminho','build','categoria','id_ou_referencia','bytes','sha256','fontes'))
        for key in sorted(outside):
            kind,hint=resource_metadata(key)
            for (size,digest),sources in sorted(copies[key].items()):
                w.writerow((key,key.split('/',1)[0],kind,hint,size,digest,' | '.join(sorted(sources))))
    catalogued=[copies[key] for key in copies.keys()&index.keys()]
    summary={
        'caminhos_catalogados':len(index),'bytes_declarados':sum(index.values()),
        'caminhos_verificados':len(catalogued),'caminhos_sem_arquivo':len(index)-len(catalogued),
        'variantes_por_caminho_e_sha256':sum(map(len,catalogued)),
        'bytes_variantes_por_caminho':sum(size for values in catalogued for size,_ in values),
        'caminhos_fora_catalogo_verificados':len(outside),
        'bytes_variantes_fora_catalogo':sum(size for key in outside for size,_ in copies[key]),
        'fontes':source_rows,'categorias':dict(sorted(categories.items())),
        'conteudo_dos_pacotes':inspect_packages(target,packages),
        'builds_no_catalogo':len(build_rows),'builds_com_arquivo':sum(bool(c['verificados']) for c in build_rows.values()),
    }
    (target/'cobertura.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (target/'builds.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';');w.writerow(('build','catalogados','verificados','bytes_declarados'))
        w.writerows((key,c['catalogados'],c['verificados'],c['bytes_declarados']) for key,c in sorted(build_rows.items()))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogo',type=Path,required=True)
    parser.add_argument('--zip',action='append',type=Path,default=[])
    parser.add_argument('--cef',action='append',type=Path,default=[])
    parser.add_argument('--saida',type=Path,required=True)
    args=parser.parse_args()
    data=report(catalog(args.catalogo),args.zip,args.cef,args.saida)
    print(json.dumps(data,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
