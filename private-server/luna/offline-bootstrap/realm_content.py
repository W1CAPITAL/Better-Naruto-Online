"""Versioned server data, independent of the executable update channel."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from tempfile import NamedTemporaryFile
from threading import Lock,Thread
from urllib.request import Request,urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile,BadZipFile
import zlib

from updater import ORIGIN,PROJECT
from world_data import xml_file

BASE=Path(__file__).resolve().parent
CACHE=BASE/'data'/'regions'
TILE=re.compile(r'/assets/scene/map/([0-9]{4,8})/(ImgItem/[a-f0-9]{32}\.jpg)')
ERRORS=(OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,BadZipFile,struct.error,ET.ParseError,zlib.error)


def download(url,limit):
    from http.client import HTTPException
    try:
        with urlopen(Request(url,headers={'User-Agent':'Luna-S1/1.4.5'}),timeout=12) as stream:
            raw=stream.read(limit+1)
    except HTTPException as error:
        raise ValueError('Conteúdo interrompido') from error
    if len(raw)>limit:
        raise ValueError('Conteúdo maior que o catálogo')
    return raw


def cache_file(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    with NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        stream.write(data)
    Path(stream.name).replace(path)


def validate(raw):
    d=json.loads(raw)
    if (d.get('schema')!=1 or not re.fullmatch('[0-9a-f]{40}',d['revision']) or
        type(d['freePlay']) is not bool or not isinstance(d['hud'],list) or
        not set(d['hud'])<={26,34,40} or len(d['maps'])>300):
        raise ValueError('Catálogo não reconhecido')
    from market import PRICES
    if (not isinstance(d.get('guildShop',{}),dict) or type(d.get('batch',1)) is not int
        or not 1<=d.get('batch',1)<=99 or not isinstance(d.get('tabs',[]),list)
        or not set(d.get('tabs',[]))<={'hall','guild','loja','skills'}
        or not isinstance(d.get('combat',{}),dict)
        or any(type(v) is not int or not 1<=v<=300 for v in d.get('combat',{}).values())):
        raise ValueError('Regras do S1 inválidas')
    if (not isinstance(d.get('effects',{}),dict) or not isinstance(d.get('targets',{}),dict)
        or not set(d.get('effects',{}).values())<={'burn','disabled','sealed','paralysis'}
        or any(type(n) is not int or not 1<=n<=12 for n in d.get('targets',{}).values())):
        raise ValueError('Efeitos de combate inválidos')
    for item,price in d.get('guildShop',{}).items():
        if not item.isdecimal() or int(item) not in PRICES or type(price) is not int or not 1<=price<=999:
            raise ValueError('Preço de guilda inválido')
    for region,(digest,size,count) in d['maps'].items():
        if not (re.fullmatch('[0-9]{4,8}',region) and re.fullmatch('[0-9a-f]{64}',digest) and
                type(size) is int and 0<size<=16000000 and type(count) is int and 0<count<=512):
            raise ValueError('Região inválida')
    for place in ('garden','spring'):
        lines=d['dialog'][place]
        if not isinstance(lines,list) or not lines or not all(isinstance(x,str) and 0<len(x)<=180 for x in lines):
            raise ValueError('Diálogo inválido')
    return d


def catalog():
    path=CACHE/'content.json'
    try:
        raw=download(ORIGIN+'/v1/content',65536)
        config=validate(raw)
        cache_file(path,raw)
        return config
    except ERRORS:
        try:
            return validate(path.read_bytes())
        except ERRORS:
            return {'hud':[40,26],'freePlay':True,'maps':{}}


def verify(raw,resources,region,record):
    digest,size,count=record
    if len(raw)!=size or sha256(raw).hexdigest()!=digest:
        raise ValueError('Região não confere com o catálogo')
    prefix='/assets/scene/map/'+region+'/'
    w,h,dx,dy=struct.unpack('>4I',resources.fetch(prefix+'MapInfo.map').read_bytes()[:16])
    if not dx or not dy or ((w+dx-1)//dx)*((h+dy-1)//dy)!=count:
        raise ValueError('Dimensões divergentes')
    original=xml_file(resources.fetch(prefix+'_scene_bg.xml'))
    boxes={}
    cells=set()
    for item in original.iter('img'):
        path='/'+item.get('url').lstrip('/')
        x,y=int(item.get('imgX'))*dx,int(item.get('imgY'))*dy
        if (not path.startswith(prefix) or path not in resources or not TILE.fullmatch(path)
                or not (0<=x<w and 0<=y<h) or (x,y) in cells):
            raise ValueError('Bloco incompatível')
        cells.add((x,y))
        boxes[path[len(prefix):]]=[x,y,min(x+dx,w),min(y+dy,h),w,h]
    with ZipFile(BytesIO(raw)) as z:
        if (len(boxes)!=count or len(z.infolist())!=count+1 or
            any(i.compress_type or i.file_size>524288 for i in z.infolist()) or
            json.loads(z.read('grid.json'))!=boxes):
            raise ValueError('Grade incompleta')
        tiles={key:z.read(key) for key in boxes}
        if not all(b.startswith(b'\xff\xd8') and b.endswith(b'\xff\xd9') for b in tiles.values()):
            raise ValueError('Imagem inválida')
        return tiles


class Regions:
    def __init__(self,resources,config):
        self.resources=resources
        self.config=config
        self.ready={}
        self.locks={region:Lock() for region in config['maps']}

    def load(self,region):
        record=self.config['maps'][region]
        digest,size,_=record
        file=CACHE/(region+'-'+digest+'.lmap')
        for source in (file,BASE.parent/'regions'/(region+'.lmap')):
            if source.is_file() and source.stat().st_size==size:
                data=source.read_bytes()
                if sha256(data).hexdigest()==digest:
                    return verify(data,self.resources,region,record)
        # Do not stall every tile request on a remote visual pack. When
        # a complete local map exists use it consistently for this session.
        prefix='/assets/scene/map/'+region+'/'
        local=[p for k,p in self.resources.items() if k.startswith(prefix) and TILE.fullmatch(k)]
        if len(local)==record[2] and all(p.is_file() and p.stat().st_size for p in local):
            Thread(target=self.prefetch,args=(region,file),name='luna-map-'+region,daemon=True).start()
            return {}
        return self.fetch_tiles(region,file)

    def prefetch(self,region,file):
        try:
            self.fetch_tiles(region,file)
        except ERRORS as error:
            print('[S1] Terreno original',region,type(error).__name__,flush=True)

    def fetch_tiles(self,region,file):
        record=self.config['maps'][region]
        size=record[1]
        path=f"https://raw.githubusercontent.com/{PROJECT}/{self.config['revision']}/private-server/luna/regions/{region}.lmap"
        data=download(path,size)
        tiles=verify(data,self.resources,region,record)
        cache_file(file,data)
        return tiles

    def asset(self,path):
        match=TILE.fullmatch(path)
        if not match or match[1] not in self.locks:
            return None
        region,key=match.groups()
        with self.locks[region]:
            # Decide once per region per session, even when concurrent requests fail.
            if region not in self.ready:
                try:
                    self.ready[region]=self.load(region)
                except ERRORS as e:
                    self.ready[region]={}
                    print('[S1] Terreno original',region,type(e).__name__,flush=True)
            return self.ready[region].get(key)
