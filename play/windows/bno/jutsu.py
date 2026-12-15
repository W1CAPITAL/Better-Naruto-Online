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


def illustrated(raw, source):
    """Replace the complete set of embedded PNGs, retaining all timeline records."""
    frames, index = source
    keys = index.get(sha256(raw).hexdigest())
    if not keys or len(index) != 1 or len(keys) != len(frames) or set(keys) != set(frames):
        raise ValueError('Sequência de efeito incompleta ou de outra versão')
    body = inflate(raw)
    parts = []
    cursor = pixels = 0
    seen = set()
    for tag, start, pos, data in tags(body):
        if tag != 35:
            continue
        key = int.from_bytes(data[:2], 'little')
        if (key in seen or key not in frames or data[6:14] != PNG or
                int.from_bytes(data[2:6], 'little') != len(data)-6):
            raise ValueError('Textura do efeito não identificada')
        png = frames[key]
        original = picture(data[6:])
        pixels += original.width * original.height
        if pixels > LIMIT or not png.startswith(PNG) or picture(png).size != original.size:
            raise ValueError('Dimensões de efeito divergentes')
        if bool(picture(png).convert('RGBA').getbbox()) != bool(original.convert('RGBA').getbbox()):
            raise ValueError('Visibilidade divergente no quadro de efeito')
        seen.add(key)
        row = data[:2] + struct.pack('<I', len(png)) + png
        parts.extend((body[cursor:start], struct.pack('<HI', 35*64+63, len(row)), row))
        cursor = pos + len(data)
    if seen != set(frames):
        raise ValueError('Quadros ausentes no efeito')
    changed = b''.join(parts + [body[cursor:]])
    if len(changed) > LIMIT-8 or changed == body:
        raise ValueError('Sem sequência compatível')
    stream = fixed_stream(changed, len(raw)-8)
    if not stream:
        raise ValueError('Sequência maior que o espaço disponível')
    result = raw[:4] + struct.pack('<I', len(changed)+8) + stream
    if inflate(result) != changed:
        raise ValueError('Efeito divergente')
    return result, len(seen), len(seen)
