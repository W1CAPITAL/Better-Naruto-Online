"""Local, read-only CEF block-file inventory and export of catalog resources."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import struct
import tempfile
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path

from .resources import LIMIT, folder_rows, reference_key

# Per object and per cache ceilings. No profile database, journal or cookie
# file is opened. The only permitted output names come from the built-in index.
OBJECT = 32 << 20
BLOCKS = 128 << 20
CACHE_FILES = re.compile(r'(?:index|data_[0-9]{1,3}|f_[0-9a-fA-F]{6,7})\Z')
URL_KEY = re.compile(rb'https?://cdnnaruto-pt\.oasgames\.com/([^?#\x00\s]+)(?:[?#].*)?\Z', re.I)
UNITS = {2:256, 3:1024, 4:4096}
HEADER = struct.Struct('<18I')


def cache_location(installation):
    candidates = [Path(os.environ[k]) / "Naruto Online"
                  for k in ('APPDATA','LOCALAPPDATA') if os.environ.get(k)]
    if installation:
        candidates.append(Path(installation))
    for root in candidates:
        for name in ('Browers','Browsers'):
            folder = root / name / 'Cache'
            if folder.is_dir():
                return folder
    return None


def cache_groups(names):
    groups = {}
    for item in names:
        prefix, _, name = item.rpartition('/')
        if prefix.rsplit('/',1)[-1].lower()=='cache' and CACHE_FILES.fullmatch(name):
            groups.setdefault(prefix,{})[name] = item
    return [g for g in groups.values() if 'index' in g and 'data_1' in g]


@contextmanager
def inputs(path):
    if path.is_dir():
        names = dict(folder_rows(path))
        root = path.resolve()
        def get(name,limit):
            src = path.joinpath(*name.split('/')[1:])
            if not src.resolve().is_relative_to(root):
                raise ValueError("Arquivo fora da pasta selecionada")
            obj=src.lstat()
            if not stat.S_ISREG(obj.st_mode) or getattr(obj,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("Entrada inválida")
            with src.open('rb') as stream:
                return stream.read(limit+1)
        yield names,get
    else:
        with zipfile.ZipFile(path) as z:
            if len(z.infolist())>LIMIT:
                raise ValueError("ZIP acima do limite")
            names={i.filename:i.file_size for i in z.infolist() if not i.is_dir()
                   and not i.flag_bits&1 and not stat.S_ISLNK(i.external_attr>>16)}
            def get(name,limit):
                with z.open(name) as stream:
                    return stream.read(limit+1)
            yield names,get


def cache_items(group,names,get,index,choose=None,*,locations=False):
    # Read only the index, entry blocks and matching HTTP 200 response bodies.
    def read(key,limit):
        name=group.get(key)
        if not name or not 0<names[name]<=limit:
            return b''
        content=get(name,limit)
        return content if len(content)==names[name] else b''

    table=read('index',8<<20)
    if len(table)<368 or table[:4]!=b'\xc3\xca\x03\xc1':
        return
    count=struct.unpack_from('<I',table,28)[0] or 65536
    if count>1048576 or count&(count-1) or len(table)!=368+4*count:
        return
    blocks={}
    def address(addr, size=None):
        if not addr & 0x80000000:
            return b''
        kind=(addr>>28)&7
        if not kind:
            if not size or size>OBJECT:
                return b''
            name='f_%06x'%(addr&0x0fffffff)
            if names.get(group.get(name))!=size:
                return b''
            return read(name,size)
        if kind not in UNITS:
            return b''
        block=(addr>>16)&255
        if block not in blocks:
            if len(blocks)>=64:
                return b''
            blocks[block]=read('data_'+str(block),BLOCKS-sum(map(len,blocks.values())))
        raw=blocks[block]
        if len(raw)<8192 or raw[:4]!=b'\xc3\xca\x04\xc1':
            return b''
        unit=UNITS[kind]
        if struct.unpack_from('<I',raw,12)[0]!=unit:
            return b''
        off=8192+unit*(addr&65535)
        available=unit*(1+((addr>>24)&3))
        if size is None:
            size=available
        if size>available or off+size>len(raw):
            return b''
        return raw[off:off+size]

    seen=set()
    for bucket,(addr,) in enumerate(struct.iter_unpack('<I',memoryview(table)[368:])):
        while addr and addr not in seen:
            if len(seen)>=LIMIT:
                raise ValueError('Índice grande demais')
            seen.add(addr)
            entry=address(addr)
            if len(entry)<96:
                break
            fields=HEADER.unpack_from(entry)
            addr=fields[1]
            if fields[0] & (count-1)!=bucket or fields[5] or not 0<fields[8]<=4096:
                continue
            key=address(fields[9],fields[8]) if fields[9] else entry[96:96+fields[8]]
            url=URL_KEY.fullmatch(key)
            if not url or len(key)!=fields[8]:
                continue
            try:
                name=url[1].decode('ascii')
            except UnicodeError:
                continue
            if name not in index or (choose is not None and name not in choose):
                continue
            if not 0<fields[10]<=65536 or not 0<fields[11]<=OBJECT:
                continue
            head=address(fields[14],fields[10])
            status=re.search(rb'HTTP/[0-9.]+ (\d{3})\b',head)
            if not status or status[1]!=b'200':
                continue
            data=address(fields[15],fields[11])
            if not data:
                continue
            if locations:
                # Only already validated, uncompressed, fixed-size media slots.
                if not data.startswith(b'\x1f\x8b'):
                    a=fields[15]
                    kind=(a>>28)&7
                    if kind in UNITS:
                        filename='data_'+str((a>>16)&255)
                        offset=8192+UNITS[kind]*(a&65535)
                    else:
                        filename='f_%06x'%(a&0x0fffffff)
                        offset=0
                    yield name,data,filename,offset
                continue
            if data.startswith(b'\x1f\x8b'):
                try:
                    decoder=zlib.decompressobj(31)
                    data=decoder.decompress(data,OBJECT)
                    if not decoder.eof:
                        continue
                except zlib.error:
                    continue
            if data and not data[:512].lstrip().lower().startswith((b'<html',b'<!doctype html')):
                yield name,data


def scan(source,path):
    with inputs(path) as (names,get):
        groups=cache_groups(names)
        if not groups:
            return False
        source.source='Cache do PC'
        source.location=path
        for group in groups:
            for name,data in cache_items(group,names,get,source.index):
                if name in source.fingerprints:
                    continue
                state='Mesmo tamanho' if len(data)==source.index[name] else 'Tamanho difere'
                source.found[name]=(state,len(data))
                source.fingerprints[name]=hashlib.sha256(data).digest()
        return True


def content(source,chosen):
    with inputs(source.location) as (names,get):
        if source.source=='Cache do PC':
            for group in cache_groups(names):
                for name,data in cache_items(group,names,get,source.index,chosen):
                    if name in chosen and hashlib.sha256(data).digest()==source.fingerprints.get(name):
                        yield name,data
        else:
            # Respect the inventory's duplicate/size choice. Prefer the original
            # upstream capture to the AIR-compatible copy if sizes agree.
            for local in sorted(names,key=lambda v:'/upstream/' not in v):
                name=reference_key(local,source.index)
                if name not in chosen or names[local]!=source.found[name][1] or names[local]>OBJECT:
                    continue
                data=get(local,names[local])
                if len(data)==names[local]:
                    yield name,data


def export_all(source, target):
    """Export all files from this capture and its recognized records."""
    return export_zip(source, target, include_records=True)


def export_zip(source,target,query='',mode='Identificados',images=False,*,include_records=False):
    log_only = include_records and source.source == 'Log do Android' and not source.location
    if not source.location and not log_only:
        raise ValueError('Abra um cache, uma pasta ou um ZIP com arquivos reais.')
    target=Path(target)
    if source.location and target.resolve()==source.location.resolve():
        raise ValueError('Escolha outro destino para preservar a origem.')
    chosen={name for name,_,_,size in source.matches(query,mode) if size and
            (not images or name.lower().endswith(('.jpg','.jpeg','.png'))) and
            re.fullmatch(r'PT_NarutoAlpha[0-9.]+Build[0-9]+/[^:?#\\]+',name) and
            not any(p in ('','.','..') for p in name.split('/'))}
    if not chosen and not (log_only and source.found):
        raise ValueError('Nenhum arquivo disponível nesse filtro.')
    records=[]
    seen=set()
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.bno-',suffix='.tmp',delete=False) as temp:
            tmp=Path(temp.name)
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_STORED,allowZip64=True) as dest:
            for name,data in (() if log_only else content(source,chosen)):
                if name not in chosen or name.casefold() in seen:
                    continue
                seen.add(name.casefold())
                chosen.remove(name)
                dest.writestr('resources/'+name,data)
                records.append(dict(recurso=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
            if not records and not log_only:
                raise ValueError('Fonte alterada ou sem arquivos. Releia o cache.')
            if log_only:
                chosen.clear()
            if include_records:
                dest.writestr('registros.json',source.export('', 'Identificados').encode('utf-8'))
            meta=dict(arquivos=len(records),ignorados=len(chosen),itens=records)
            dest.writestr('inventario.json',json.dumps(meta,ensure_ascii=False,indent=2).encode('utf-8'))
        os.replace(tmp,target)
        return len(records),len(chosen)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
