"""Bitmap-only overrides for indexed DefineBitsLossless2 spell textures."""
from hashlib import sha256
import struct
import zlib
from PIL import Image
from .wardrobe import PNG, LIMIT, picture, tags, inflate, fixed_stream


def indexed(data, png):
    """Encode one indexed RGBA PNG as a premultiplied SWF bitmap, with padded rows."""
    if len(data)<9 or data[2]!=3 or not png.startswith(PNG):
        raise ValueError('Tipo de textura de jutsu incompatível')
    width,height=struct.unpack_from('<HH',data,3)
    if min(width,height)<2 or max(width,height)>2048:
        raise ValueError('Medidas de textura fora do limite')
    im=picture(png)
    if im.mode!='P' or im.size!=(width,height):
        raise ValueError('Use PNG indexado com as mesmas dimensões')
    n=im.getextrema()[1]+1
    ramp=Image.frombytes('P',(n,1),bytes(range(n)))
    ramp.putpalette(im.getpalette())
    ramp.info.update(im.info)
    palette=bytearray()
    for r,g,b,a in struct.iter_unpack('BBBB',ramp.convert('RGBA').tobytes()):
        palette.extend(((r*a+127)//255,(g*a+127)//255,(b*a+127)//255,a))
    if im.convert('RGBA').getbbox() is None:
        raise ValueError('Efeito vazio')
    stride=(width+3)&~3
    rows=im.tobytes('raw','P',stride)
    if len(rows)!=stride*height:
        raise ValueError('Textura incompleta')
    return data[:7]+bytes([n-1])+zlib.compress(palette+rows,9)


def rebuild(raw,source):
    frames,index=source
    keys=index.get(sha256(raw).hexdigest())
    if len(index)!=1 or not keys or len(keys)!=len(frames) or set(keys)!=set(frames):
        raise ValueError('Jutsu de outra versão ou incompleto')
    body=inflate(raw)
    out=[]
    cursor=0
    seen=set()
    total=0
    for kind,start,pos,data in tags(body):
        if kind!=36:
            continue
        key=int.from_bytes(data[:2],'little')
        if key not in frames:
            continue
        if key in seen or len(data)<9:
            raise ValueError('Identificador de textura inválido')
        seen.add(key)
        w,h=struct.unpack_from('<HH',data,3)
        total+=w*h
        if total>LIMIT:
            raise ValueError('Lote de texturas muito grande')
        bitmap=indexed(data,frames[key])
        out.extend((body[cursor:start],struct.pack('<HI',36*64+63,len(bitmap)),bitmap))
        cursor=pos+len(data)
    if len(seen)!=len(keys):
        raise ValueError('Fase ausente no efeito')
    changed=b''.join(out+[body[cursor:]])
    if len(changed)>LIMIT-8 or body==changed:
        raise ValueError('Sem mudança compatível')
    stream=fixed_stream(changed,len(raw)-8)
    if not stream:
        raise ValueError('Jutsu maior que a entrada disponível')
    result=raw[:4]+struct.pack('<I',len(changed)+8)+stream
    if inflate(result)!=changed:
        raise ValueError('Falha na validação do jutsu')
    return result,len(seen),len(seen)
