"""Visual-only MME sprite and scene transformations. No player or Flash runtime."""
import io
import struct
import zlib
from functools import lru_cache
from xml.etree import ElementTree
from PIL import Image, ImageFilter, ImageOps, ImageEnhance

LIMIT = 32 << 20
THEMES = ('Original', 'Aurora', 'Índigo', 'Carmesim', 'Natal', 'Natal +')
MAPS = ('Original', 'Entardecer', 'Luar', 'Primavera', 'Natal • novos mapas')
WINTER = 4
EXTENDED = 5
PNG = b'\x89PNG\r\n\x1a\n'


def picture(data):
    im = Image.open(io.BytesIO(data), formats=('PNG', 'JPEG'))
    if max(im.size) > 4096:
        raise ValueError('Imagem acima do limite')
    im.load()
    return im


def jpeg(im, size, *, minimum=18):
    # Leave a valid JPEG comment for the fixed-size cache slot.
    buf = io.BytesIO()
    im = im.convert('RGB')
    best = None
    lo, hi = minimum, 95
    while lo <= hi:
        q = (lo+hi)//2
        buf.seek(0)
        buf.truncate()
        im.save(buf, 'JPEG', quality=q, optimize=True)
        if buf.tell() <= size-4:
            best = buf.getvalue()
            lo = q+1
        else:
            hi = q-1
    if not best:
        raise ValueError('JPEG não cabe no espaço disponível')
    extra = size-len(best)
    blocks = []
    while extra:
        n = min(65537, extra)
        if 0 < extra-n < 4:
            n -= 4
        blocks.append(b'\xff\xfe'+struct.pack('>H', n-2)+bytes(n-4))
        extra -= n
    return best[:2]+b''.join(blocks)+best[2:]


def landscape(im, mode):
    im = im.convert('RGB')
    colors = ((), ((25,15,48),(190,87,60),(255,241,167)),
              ((8,12,44),(38,89,150),(140,250,248)),
              ((16,32,55),(74,170,141),(255,241,191)))[mode]
    tint = ImageOps.colorize(im.convert('L'), colors[0], colors[2], mid=colors[1])
    return Image.blend(ImageEnhance.Color(im).enhance(1.24), tint, (0,.39,.64,.34)[mode])


def fit_background(raw, source):
    im = picture(raw).convert('RGB')
    art = ImageOps.fit(picture(source).convert('RGBA'), im.size, Image.Resampling.LANCZOS)
    im.paste(art, (0,0), art)
    return im


@lru_cache(maxsize=65536)
def dye(r,g,b,mode):
    if not mode:
        return r,g,b
    y = (r*54 + g*183 + b*19)//256
    # Keep skin, pure line art and very bright highlights close to the input.
    skin = r>g>b and r-b>18 and r>128 and g>65 and r-g<94
    if skin or y < 13 or y > 237:
        return r,g,b
    a = max(0, 1-abs(y-95)/145)
    accent = ((0,0,0),(-18,10,27),(29,-11,68),(72,-11,-15))[mode]
    weight = (0,0.05,0.34,0.37)[mode]*a
    def channel(c, tone):
        value = (y-114)*1.10+114+(c-y)*1.26
        value = value*(1-weight)+y*weight+tone*a
        return max(0,min(255,round(value)))
    return tuple(channel(c,t) for c,t in zip((r,g,b),accent))


def grade(im, mode):
    if not mode:
        return im
    if im.mode == 'P':
        out = im.copy()
        pal = im.getpalette()
        out.putpalette([v for i in range(0,len(pal),3) for v in dye(*pal[i:i+3],mode)])
        return out
    src = im.convert('RGBA')
    rgb = src.convert('RGB').filter(tables(mode))
    rgb.putalpha(src.getchannel('A'))
    return rgb


@lru_cache(maxsize=4)
def tables(mode):
    def lut(r,g,b):
        return tuple(v/255 for v in dye(round(255*r),round(255*g),round(255*b),mode))
    return ImageFilter.Color3DLUT.generate(22, lut)


def encode(im, colors=0, size=0):
    if colors:
        im = im.convert('RGBA').quantize(colors=colors, method=Image.Quantize.FASTOCTREE,
                                         dither=Image.Dither.NONE)
    buf = io.BytesIO()
    im.save(buf, 'PNG', compress_level=9)
    raw = buf.getvalue()
    if not size or size == len(raw):
        return raw
    n = size-len(raw)-12
    if n<0:
        raise ValueError('PNG grande')
    block = b'bnOp'+bytes(n)
    return raw[:-12]+struct.pack('>I',n)+block+struct.pack('>I',zlib.crc32(block))+raw[-12:]


def palette(raw,mode):
    # A palette edit preserves the original indices, alpha and byte count.
    pos = 8
    while pos+12<=len(raw):
        n = int.from_bytes(raw[pos:pos+4],'big')
        data = raw[pos+4:pos+8+n]
        if data[:4]==b'PLTE' and n<=768 and n%3==0 and len(data)==n+4:
            block = b'PLTE'+bytes(v for i in range(4,len(data),3) for v in dye(*data[i:i+3],mode))
            return raw[:pos+4]+block+struct.pack('>I',zlib.crc32(block))+raw[pos+12+n:]
        pos += 12+n
    raise ValueError('PNG sem paleta')


def icon(raw, mode, donor=None):
    im = picture(raw)
    if not donor and im.mode=='P' and raw.startswith(PNG):
        return palette(raw,mode)
    if donor:
        im = ImageOps.pad(picture(donor).convert('RGBA'), im.size, Image.Resampling.LANCZOS)
    im = grade(im,mode)
    for colors in (0,192,128,80,48,32,20,16):
        try:
            return encode(im,colors,len(raw))
        except ValueError:
            continue
    raise ValueError('Sem espaço para o retrato')


def inflate(data):
    if data[:3]!=b'CWS' or len(data)<12 or len(data)>LIMIT:
        raise ValueError('Formato de animação incompatível')
    expected, = struct.unpack_from('<I',data,4)
    dec = zlib.decompressobj()
    raw = dec.decompress(data[8:],LIMIT)
    if not dec.eof or dec.unused_data or len(raw)+8 != expected:
        raise ValueError('Animação incompleta')
    return raw


def tags(raw):
    pos = (5+4*(raw[0]>>3)+7)//8+4
    while pos+2<=len(raw):
        start = pos
        value, = struct.unpack_from('<H',raw,pos)
        pos += 2
        n = value&63
        if n==63:
            n, = struct.unpack_from('<I',raw,pos)
            pos += 4
        if pos+n>len(raw):
            raise ValueError('Bloco incompleto')
        yield value>>6, start, pos, raw[pos:pos+n]
        pos += n
        if value>>6 == 0:
            if pos != len(raw):
                raise ValueError('Dados após o fim')
            return
    raise ValueError('Animação sem fim')


def sprites(data):
    """Return only validated PNGs and action names, never executable tags."""
    raw = inflate(data)
    doc = None
    symbols = b""
    frames = {}
    for t,start,pos,d in tags(raw):
        if t==35:
            end = 6+int.from_bytes(d[2:6],'little')
            if d[6:14]!=PNG or end>len(d) or d[end:] not in (b'',zlib.compress(b'',9)):
                raise ValueError('Textura incompatível')
            frames[int.from_bytes(d[:2],'little')] = d[6:end]
        elif t==87 and d[6:].startswith(b'<actions '):
            if len(d)>4_000_000 or b'<!' in d:
                raise ValueError('Animação fora do padrão')
            doc = ElementTree.fromstring(d[6:])
        elif t==76:
            symbols = d
    if not frames or doc is None or len(frames)>2048:
        raise ValueError('Sem imagens de personagem')
    lookup = {}
    pos = 2
    for _ in range(int.from_bytes(symbols[:2],'little')):
        key = int.from_bytes(symbols[pos:pos+2],'little')
        end = symbols.index(0,pos+2)
        name = symbols[pos+2:end]
        if key in frames and name.startswith(b'Asset_'):
            lookup[name[6:].decode('ascii')]=key
        pos = end+1
    actions = {}
    for act in doc.findall('action'):
        seq = [lookup[e.get('assetId')] for e in act.iter('element') if e.get('assetId') in lookup]
        if seq:
            actions[act.get('name','')] = seq
    return frames, actions


def correspondence(actions, other):
    mapping = {}
    for action, keys in actions.items():
        src = other.get(action)
        if not src or action in ('D_HPSite','C_defaultAttackPoint','C_defaultDefencePoint'):
            continue
        for i,key in enumerate(keys):
            k = round(i*(len(src)-1)/max(1,len(keys)-1))
            mapping.setdefault(key,src[k])
    return mapping


def moving_poses(frames, actions, donor, mapping):
    # Reject a still donor for a moving action, including two different
    # image IDs containing identical drawings. Preserve the original motion.
    hold=set()
    for seq in actions.values():
        if len(seq)>1 and len({frames[k] for k in seq})>1:
            if len({donor[mapping[k]] if k in mapping else frames[k] for k in seq})<2:
                hold.update(seq)
    return {k:v for k,v in mapping.items() if k not in hold}


def fixed_stream(raw, size):
    # An aligned sync flush plus empty RFC 1951 blocks keeps the CEF entry
    # length exact. No trailing bytes after the Adler checksum.
    comp = zlib.compressobj(9)
    main = comp.compress(raw)+comp.flush(zlib.Z_SYNC_FLUSH)
    room = size-len(main)-6
    if room<0:
        return None
    six = room%5
    if room<six*6:
        return None
    empty5 = b'\x00\x00\x00\xff\xff'
    empty6 = b'\x02'+empty5
    return (main+empty6*six+empty5*((room-six*6)//5)+b'\x03\x00'
            +struct.pack('>I',zlib.adler32(raw)))


def paint(data, mode, source=None, *, exact_only=False):
    frames, actions = sprites(data)
    if len(frames)==1 and not picture(next(iter(frames.values()))).convert('RGBA').getbbox():
        raise ValueError('Imagem totalmente transparente')
    mapping = correspondence(actions,source[1]) if source else {}
    if source:
        mapping = moving_poses(frames,actions,source[0],mapping)
    if source and not mapping:
        raise ValueError('Sem poses compatíveis')
    raw = inflate(data)
    positions = [(start,pos+len(d),d[:2]) for t,start,pos,d in tags(raw) if t==35]
    for colors in ((0,) if exact_only else (0,96,56,32,20,12)):
        result = []
        changed = 0
        replaced = 0
        cursor = 0
        for start,end,ident in positions:
            key = int.from_bytes(ident,'little')
            png = frames[key]
            if not mode and key not in mapping:
                continue
            if not mode and key in mapping and source[0][mapping[key]]==png:
                continue
            im = picture(png)
            exact = None
            if key in mapping:
                candidate = source[0][mapping[key]]
                alt = picture(candidate)
                if not mode and not colors and alt.size == im.size and min(im.size)>=8 and candidate.startswith(PNG):
                    exact = candidate
                    replaced += 1
                elif min(*alt.size,*im.size)>=8:
                    im = ImageOps.pad(alt.convert('RGBA'),im.size,Image.Resampling.LANCZOS,
                                      color=(0,0,0,0),centering=(.5,1.0))
                    replaced += 1
            if key in mapping and min(*alt.size,*im.size)<8:
                continue
            if exact is not None:
                out = exact
            elif key not in mapping and im.mode=='P' and colors==0:
                out = palette(png,mode)
            else:
                out = encode(grade(im,mode),colors)
            if out == png:
                if key in mapping:
                    replaced -= 1
                continue
            result.extend([raw[cursor:start],struct.pack('<HI',35*64+63,len(out)+6),
                           ident,struct.pack('<I',len(out)),out])
            cursor = end
            changed += 1
        if source and not replaced:
            raise ValueError('Nenhuma pose para trocar')
        result.append(raw[cursor:])
        body = b''.join(result)
        stream = fixed_stream(body,len(data)-8)
        if stream is not None:
            new = data[:4]+struct.pack('<I',len(body)+8)+stream
            if inflate(new)!=body or not changed:
                raise ValueError('Sem alteração verificável')
            return new,changed,replaced
    raise ValueError('Animação maior que o espaço disponível')
