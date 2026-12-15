"""Repaint only the verified PT effect resources. Preserve frame order, alpha and geometry."""
from hashlib import sha256
import struct
import zlib
from .wardrobe import fixed_stream, inflate, tags, LIMIT

WIND = 'fengnv-jlzw'
WHIRL = 'tmr_ZanZanWu'
EARTH = 'TUNANsyr'
CAPTURE_5 = {
    'ASM_huijishao': ('2da2bc5a6d744b5289e4bed30879d353bf6226fe964f0062b822569a4f1aa90c', 64),
    'BJhjs3tx': ('2b8ea4789c7d4325153f41cd474268a173fd8939d76afb5367b4d74a02e2a3e9', 43),
    'DASHEWAN_tongyongfuhuo': ('c1d561b344ea07f9e1f812e4da9abd22e609b4b67682355b229ad0f8061e1948', 52),
    'DIYUANYUfh': ('370d18bd117e19688f7ac97cdda85a91e28b360a2aa69950a47171a4d2599ca2', 1),
    'HEITUsdslb': ('83b9d2f0d00869079ffc16db8cf1aff6732fd576c94f5e22ac24c75156468725', 23),
    'JIAODUdyy': ('f9f63c09f49c72dbab8a50a71148fa2763759dbf7d9e7060a0b1c49c5af05f55', 45),
    'SHUINVdw': ('3187b539f97b7e7b11784ce19c5df74f25a1f5bb8da32e2a7d25a578b52df0fe', 37),
    'TONGLINGSHOUOYpk': ('60105bd1c42ff585a4054aa828a3f89d4701bcb1df6504f85ac6ab7516d010ba', 73),
    'Wuyinshu': ('cb5b94a9c340ffc69b017963540068573e0eae6a76871066f192eea5023c4443', 59),
    'YUANFEI3hit': ('428d81d49ca580e5d663d64857a1d97e5456eec7e2432e56d22ba30b7c0ecbd3', 12),
    'ZHUJUE_huinanguideng': ('62b1481461e9974ad59d2c7dcc7d892b504b780bd8f2ffaac69084083cd0d35b', 48),
    'Zschuafa': ('7b97b2985e06c13c643f58e23fbf6246249e818a35247df7f8946ee4c567b751', 16),
    'Zschuafamubiao': ('7b97b2985e06c13c643f58e23fbf6246249e818a35247df7f8946ee4c567b751', 16),
    'fengxueqidong': ('9b04cec1fd1a6bf828917ed2c8b2908a4e45e4946e6e6c5567fa7c15b32b8839', 9),
    'myw_yanwan': ('81a297c9463ad9688eefa4e4f1be1e887761abd62eb0b21befa0d957f8dc2ce4', 63),
    'tianlaoqidong': ('1662c8b7ed09bfd070a70ae1a06fb2e3e48572049cbf4fb99d452f4068122846', 10),
    'zhongdu': ('1ffd704f62a3a7b844d98a744490df960355ad1683d0dd855ff2b96eff0b309b', 22),
}
SOURCES = {
    **CAPTURE_5,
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


def palette(data, key, compact=False, *, neutral=False):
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
            pixels[i+c]=min(a,round(src*1.045) if neutral else (src*2+peak*tint[c]//255)//3)
    if compact or key==WIND or key in CAPTURE_5:
        # Fit fixed PT slots without dropping textures.
        # Reduce RGB precision only, retaining every alpha value and pixel index.
        for i in range(length):
            if i%4 != 3:
                pixels[i] &= 0xf0
    return data[:8]+zlib.compress(pixels,9)


def render(raw, key, reviewed=None):
    digest, expected=reviewed or SOURCES[key]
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
            row=palette(d,key,reviewed is not None and key not in SOURCES)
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


def texture(data, *, neutral=False):
    """Grade an ARGB texture in premultiplied space without changing its alpha."""
    from PIL import Image, ImageChops
    w,h=struct.unpack_from('<HH',data,3)
    size=4*w*h
    if not size or size>LIMIT or data[2]!=5:
        raise ValueError('Formato de textura inválido')
    reader=zlib.decompressobj()
    raw=reader.decompress(data[7:],size+1)
    if len(raw)!=size or not reader.eof or reader.unused_data:
        raise ValueError('Textura incompleta')
    a,r,g,b=Image.frombytes('RGBA',(w,h),raw).split()
    # Blue-white highlights. The alpha plane is copied exactly.
    peak=ImageChops.lighter(ImageChops.lighter(r,g),b)
    channels=[ImageChops.darker(a,Image.blend(channel,peak,weight).point(lambda v:v&252))
              for channel,weight in zip((r,g,b),(.04,.14,.27))]
    if neutral:
        channels=[ImageChops.darker(a,channel.point(lambda x:min(255,round(x*1.045))&248))
                  for channel in (r,g,b)]
    result=Image.merge('RGBA',(a,*channels)).tobytes()
    if raw[::4]!=result[::4]:
        raise ValueError('Canal alfa divergente')
    return data[:7]+zlib.compress(result,6)


def mixed(raw,*,indexed=False,neutral=False):
    """Rebuild only supported bitmap records. Preserve all vector and event bytes."""
    from .wardrobe import picture, encode, PNG
    body=inflate(raw)
    factors=(1.045,)*3 if neutral else (.92,1.04,1.13)
    parts=[]
    cursor=count=total=0
    for tag,start,pos,data in tags(body):
        if tag==36 and data[2:3] in (b'\x03',b'\x05'):
            w,h=struct.unpack_from('<HH',data,3)
            total+=w*h
            if total>64_000_000:
                raise ValueError('Lote de texturas grande')
            row=texture(data,neutral=neutral) if data[2]==5 else palette(data,'',True,neutral=neutral)
        elif tag==35 and data[6:14]==PNG and int.from_bytes(data[2:6],'little')==len(data)-6:
            source=picture(data[6:])
            im=source.convert('RGBA')
            total+=im.width*im.height
            if total>64_000_000:
                raise ValueError('Lote de texturas grande')
            rgb=im.convert('RGB').point([max(0,min(255,round(i*s)))&248 for s in factors for i in range(256)])
            rgb.putalpha(im.getchannel('A'))
            if indexed and source.mode=='P':
                # Preserve the indexed PNG, including tRNS, without a second
                # quantization or conversion of antialiased alpha into RGB.
                from .winter_media import recolor_palette
                source.putpalette([max(0,min(255,round(v*factors[i%3])))&248
                                   for i,v in enumerate(source.getpalette())])
                png=recolor_palette(data[6:],source)
            else:
                png=encode(rgb)
            row=data[:2]+struct.pack('<I',len(png))+png
        else:
            continue
        if row==data:
            continue
        count+=1
        parts.extend([body[cursor:start],struct.pack('<HI',tag*64+63,len(row)),row])
        cursor=pos+len(data)
    if not count:
        raise ValueError('Sem texturas compatíveis')
    result=b''.join(parts+[body[cursor:]])
    stream=fixed_stream(result,len(raw)-8)
    if not stream:
        raise ValueError('Efeito maior que o espaço disponível')
    new=raw[:4]+struct.pack('<I',len(result)+8)+stream
    if inflate(new)!=result:
        raise ValueError('Efeito divergente')
    return new,count,count
