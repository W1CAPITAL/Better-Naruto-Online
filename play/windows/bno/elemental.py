"""Repaint only the verified PT effect resources. Preserve frame order, alpha and geometry."""
from hashlib import sha256
import struct
import zlib
from .wardrobe import fixed_stream, inflate, tags, LIMIT

WIND = 'fengnv-jlzw'
WHIRL = 'tmr_ZanZanWu'
EARTH = 'TUNANsyr'
SOURCES = {
    WIND: ('61961e0fbf2c8e410f21377bb12ed376ab1a32418b677b2b7ede7bd0ae6f09e5', 80),
    WHIRL: ('9f0cad97f0c3260fc99f744d79d8d4da58216ddef663c378ad3a20597364dbf3', 28),
    EARTH: ('e7d029bbfd6151fe80a91af3a061cbceced8a148e440e099d0f768e1526c5043', 21),
}
# Exact radial fill records of the PT source. Each stop is offset, RGB and alpha.
# The launch remains blue with a turquoise edge and a white-gold core.
OLD = bytes.fromhex('03 00 5565dd 2d 7e 3362ff 82 ff 93ffff e5')
NEW = bytes.fromhex('03 00 2175bc 2d 7e 35c7ff 82 ff fff2af e5')


def stone_body(data):
    output=bytearray(data)
    n=0
    for tag,_,pos,row in tags(data):
        if tag==83:
            n+=row.count(OLD)
            output[pos:pos+len(row)]=row.replace(OLD,NEW)
    if n!=53:
        raise ValueError('Gradientes de Terra incompletos')
    return bytes(output)


def same_stone(before, after):
    # Permit only a reversible transition between this exact source and its verified fill.
    for raw,other in ((before,after),(after,before)):
        if sha256(raw).hexdigest()==SOURCES[EARTH][0]:
            return stone_body(inflate(raw))==inflate(other)
    return False


def palette(data, key):
    if len(data)<9 or data[2]!=3:
        raise ValueError('Efeito sem paleta indexada')
    width,height=struct.unpack_from('<HH',data,3)
    length=(data[7]+1)*4
    size=length+((width+3)&~3)*height
    if not width or not height or size>LIMIT:
        raise ValueError('Textura inválida')
    dec=zlib.decompressobj()
    pixels=bytearray(dec.decompress(data[8:],size+1))
    if len(pixels)!=size or not dec.eof or dec.unused_data:
        raise ValueError('Textura truncada')
    for i in range(0,length,4):
        r,g,b,a=pixels[i:i+4]
        if not a or max(r,g,b)*10<a:
            continue
        # Work directly in premultiplied RGB. Keep the bright highlights distinct.
        tint=(86,224,204) if key==WIND else (111,219,251)
        if a>190:
            tint=(255,229,169) if key==WIND else (225,255,249)
        peak=max(r,g,b)
        for c,src in enumerate((r,g,b)):
            pixels[i+c]=min(a,(src*2+peak*tint[c]//255)//3)
    if key==WIND:
        # Fit the fixed PT slot without dropping any of the 80 textures.
        # Reduce RGB precision only, retaining every alpha value and pixel index.
        for i in range(length):
            if i%4 != 3:
                pixels[i] &= 0xf0
    return data[:8]+zlib.compress(pixels,9)


def render(raw, key):
    digest, expected=SOURCES[key]
    if sha256(raw).hexdigest()!=digest:
        raise ValueError('Outra edição do efeito BR')
    body=inflate(raw)
    if key==EARTH:
        changed=stone_body(body)
        count=sum(t==83 for t,*_ in tags(body))
    else:
        segments=[]
        cursor=count=0
        for t,start,pos,d in tags(body):
            if t!=36:
                continue
            row=palette(d,key)
            segments.extend((body[cursor:start],struct.pack('<HI',36*64+63,len(row)),row))
            cursor=pos+len(d)
            count+=1
        changed=b''.join(segments+[body[cursor:]])
    if count!=expected or changed==body:
        raise ValueError('Efeito incompleto')
    stream=fixed_stream(changed,len(raw)-8)
    if not stream:
        raise ValueError('Efeito maior que a entrada')
    result=raw[:4]+struct.pack('<I',len(changed)+8)+stream
    if inflate(result)!=changed or len(result)!=len(raw):
        raise ValueError('Falha ao verificar o efeito')
    return result,count,count
