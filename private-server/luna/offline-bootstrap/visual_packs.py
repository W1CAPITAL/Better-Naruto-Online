"""Read a local BNO visual manifest without modifying the client cache."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import struct
import zlib

MAX_FILE=64*1024*1024
MAX_MANIFEST=8*1024*1024
BUILD=re.compile(r'/PT_NarutoAlpha[0-9.]+Build[0-9]+(/assets/.+)')
MEDIA={
    '.png':b'\x89PNG\r\n\x1a\n',
    '.jpg':b'\xff\xd8\xff',
    '.jpeg':b'\xff\xd8\xff',
    '.flv':b'FLV',
}
MODEL_PREFIXES=(
    '/assets/battle/role/left/', '/assets/battle/role/right/',
    '/assets/battle/effect/', '/assets/user/ninja/ninjaImg/',
    '/assets/role/npc/scene/npcres/', '/assets/role/role_idle/',
)


def image_tags(data):
    from zero_four import chunks
    if len(data)<12:
        raise ValueError('SWF incompleto.')
    length=int.from_bytes(data[4:8],'little')
    if not 12<=length<=MAX_FILE:
        raise ValueError('Tamanho de SWF inválido.')
    if data[:3]==b'CWS':
        decoder=zlib.decompressobj()
        expanded=decoder.decompress(data[8:],length-7)
        if len(expanded)!=length-8 or not decoder.eof or decoder.unconsumed_tail:
            raise ValueError('SWF compactado inválido.')
        data=b'FWS'+data[3:8]+expanded
    if data[:3]!=b'FWS' or len(data)!=length:
        raise ValueError('SWF incompatível.')
    for tag,body in chunks(data):
        if tag is None:
            yield tag,body[3:4]+body[8:]
        elif tag==35:
            yield tag,body[:2]  # DefineBitsJPEG3. Preserve the bitmap ID.
        elif tag==36 and body[2:3] in (b'\x03',b'\x05'):
            yield tag,body[:7]  # DefineBitsLossless2. Preserve layout and size.
        else:
            yield tag,body


def compatible(alias,original,source):
    extension=source.suffix.lower()
    if extension in MEDIA:
        with source.open('rb') as f:
            return f.read(len(MEDIA[extension]))==MEDIA[extension]
    if extension=='.webp':
        with source.open('rb') as f:
            header=f.read(12)
        return header[:4]==b'RIFF' and header[8:12]==b'WEBP'
    if extension=='.mp3':
        with source.open('rb') as f:
            header=f.read(3)
        return header==b'ID3' or len(header)>=2 and header[0]==255 and header[1]&0xe0==0xe0
    if extension=='.swf' and alias.startswith(MODEL_PREFIXES):
        # The mod may exchange textures. Timeline and script bytes must match.
        return original.stat().st_size<=MAX_FILE and list(image_tags(original.read_bytes()))==list(
            image_tags(source.read_bytes()))
    return False


def apply_manifest(resources,manifest):
    if not manifest.is_file():
        return 0,0
    tree=manifest.parent.resolve()
    if manifest.stat().st_size>MAX_MANIFEST:
        raise ValueError('Manifesto visual grande demais.')
    records=json.loads(manifest.read_text('utf-8-sig')).get('resources')
    if not isinstance(records,list):
        raise ValueError('O manifesto precisa listar resources.')
    accepted=rejected=0
    for row in records:
        if (not isinstance(row,dict) or row.get('source')=='upstream'
                or row.get('completeFile') is not True):
            continue
        uri=row.get('path','')
        if not isinstance(uri,str):
            continue
        match=BUILD.fullmatch(uri)
        if not match or uri not in resources:
            continue
        alias=match[1]
        if Path(alias).suffix.lower() not in (*MEDIA,'.mp3','.webp','.swf'):
            continue
        try:
            file=row.get('archive')
            if not isinstance(file,str) or '\\' in file or ':' in file:
                raise ValueError('Caminho do pacote inválido.')
            rel=PurePosixPath(file)
            if rel.is_absolute() or '..' in rel.parts:
                raise ValueError('Arquivo fora do pacote.')
            disk=(tree/Path(*rel.parts)).resolve()
            if not disk.is_relative_to(tree) or disk.suffix.lower()!=Path(uri).suffix.lower():
                raise ValueError('Arquivo fora do pacote ou extensão incorreta.')
            if not disk.is_file():
                rejected+=1
                continue
            actual=disk.stat().st_size
            if not 0<actual<=MAX_FILE or row.get('bytes')!=actual:
                raise ValueError('Tamanho divergente.')
            with disk.open('rb') as f:
                if sha256(f.read(MAX_FILE+1)).hexdigest()!=row.get('sha256'):
                    raise ValueError('SHA-256 divergente.')
            original=resources[uri]
            if not compatible(alias,original,disk):
                raise ValueError('Tipo de mídia ou lógica do SWF divergente.')
        except (OSError,ValueError,struct.error,zlib.error,IndexError):
            rejected+=1
            continue
        resources[uri]=disk
        # Replace the short alias only if it already selects the same build.
        if resources.get(alias)==original:
            resources[alias]=disk
        accepted+=1
    return accepted,rejected
