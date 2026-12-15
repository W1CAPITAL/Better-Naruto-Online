"""Winter materials for the BR gallery, village, quest actors and illustrated panels."""
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from .wardrobe import encode, paint, picture, sprites


@lru_cache(maxsize=8)
def fabric(data):
    return picture(data).convert('RGB').resize((48,48),Image.Resampling.LANCZOS)


def cloth(im, textile, portrait=False):
    """The mask stays inside opaque fabric. Never add an outline around a sprite."""
    src = im.convert('RGBA')
    r,g,b,a = src.split()
    box = a.getbbox()
    if not box:
        return None
    x,y,right,bottom = box
    h = bottom-y
    if h<42 or right-x<16 or max(im.size)>1024:
        return None
    mul, sub = ImageChops.multiply, ImageChops.subtract
    opaque = a.point(lambda v:255 if v==255 else 0).filter(ImageFilter.MinFilter(3))
    light = src.convert('L')
    mask = mul(opaque,light.point(lambda v:255 if 20<v<232 else 0))
    warm = mul(sub(r,b).point(lambda v:255 if v>12 else 0),
               r.point(lambda v:255 if v>112 else 0))
    mask = sub(mask,warm)
    mask.paste(0,(0,0,im.width,y+h*(57 if portrait else 30)//100))
    if not portrait:
        mask.paste(0,(0,y+h*87//100,im.width,im.height))
    if mask.histogram()[255]<16:
        return None
    tile = fabric(textile)
    weave = Image.new('RGB',im.size)
    for j in range(y,bottom,48):
        for i in range(x,right,48):
            weave.paste(tile,(i,j))
    shades = ImageOps.colorize(light,'#09132b','#ffefc8',mid='#566781',midpoint=100)
    silk = ImageChops.multiply(weave,light.point(lambda t:min(255,114+t)).convert('RGB'))
    dye = Image.blend(shades,silk,.82)
    out = src.convert('RGB')
    out.paste(dye,mask=mask)
    out.putalpha(a)
    return out,mask


def palette_cloth(im, textile, portrait=False):
    # Each index has exactly one alpha value. Only change opaque colours
    # concentrated on the garment. Shared face and edge indices stay intact.
    x,y,right,bottom = im.convert('RGBA').getbbox() or (0,0,0,0)
    h = bottom-y
    if h<42 or right-x<16 or max(im.size)>1024:
        return None
    hist = im.histogram()
    inner = im.crop((x,y+h*(57 if portrait else 30)//100,right,y+h*(100 if portrait else 87)//100))
    covered = inner.histogram()
    pal = im.getpalette()
    opacity = im.info.get('transparency')
    tint = fabric(textile).resize((1,1),Image.Resampling.BOX).getpixel((0,0))
    used = []
    for i,n in enumerate(covered):
        if n<3 or n*2<hist[i] or 3*i+2>=len(pal):
            continue
        if opacity==i or (isinstance(opacity,bytes) and i<len(opacity) and opacity[i]!=255):
            continue
        r,g,b = pal[i*3:i*3+3]
        level = (54*r+183*g+19*b)//256
        if not 20<level<232 or (r>112 and r-b>12):
            continue
        # Consistent highlights across all directions and successive poses.
        base = tuple(min(255,(level+55)*v//130) for v in tint)
        tone = tuple((v*3+old)//4 for v,old in zip(base,(r,g,b)))
        pal[i*3:i*3+3] = tone
        used.append((level,i))
    if not used:
        return None
    out = im.copy()
    out.putpalette(pal)
    return out,sorted(used)


def compact(im, used):
    # Merge only close opaque material tones. Keep all transparency levels.
    table = list(range(256))
    last = -100
    for light,i in used:
        if light-last<18:
            table[i] = previous
        else:
            last,previous = light,i
    return im.point(table)


def actor(raw, textile, kind):
    frames, actions = sprites(raw)
    if kind=='Provador' and not actions.get('C_idle'):
        raise ValueError('Provador sem pose de repouso')
    used = {k for name,keys in actions.items() if name not in
            ('D_HPSite','C_defaultAttackPoint','C_defaultDefencePoint') for k in keys}
    updates, smaller, direct = {}, {}, {}
    pixels = 0
    for key in used:
        im = picture(frames[key])
        pixels += im.width*im.height
        if pixels>32000000:
            raise ValueError('Modelo acima do limite de pixels')
        if im.mode=='P':
            patch = palette_cloth(im,textile)
            if patch:
                styled,indices = patch
                updates[key] = encode(styled)
                smaller[key] = (styled,indices)
        else:
            patch = cloth(im,textile)
            if patch:
                updates[key] = encode(patch[0])
                direct[key] = patch[0]
    if not updates:
        return None
    if kind=='Provador' and not set(actions['C_idle']).issubset(updates):
        raise ValueError('Provador com poses incompletas')
    try:
        return paint(raw,0,({**frames,**updates},actions),exact_only=True)
    except ValueError as error:
        if not str(error).startswith('Animação maior'):
            raise
        for key,(im,indices) in smaller.items():
            candidate = encode(compact(im,indices))
            if len(candidate)<len(updates[key]):
                updates[key]=candidate
        for bits in (1,2,3):
            for key,im in direct.items():
                updates[key] = encode(reduce_rgb(im,bits))
            try:
                return paint(raw,0,({**frames,**updates},actions),exact_only=True)
            except ValueError as retry:
                if not direct or not str(retry).startswith('Animação maior'):
                    raise
        raise


def reduce_rgb(image, bits):
    reduced = image.convert('RGB').point([v>>bits<<bits for v in range(256)]*3)
    if 'A' in image.getbands():
        reduced.putalpha(image.getchannel('A'))
    return reduced


def border(im):
    """Garland along the top, corner snow crystals, no changes to panel alpha."""
    rgba = im.convert('RGBA')
    w,h = rgba.size
    rgb = rgba.convert('RGB')
    d = ImageDraw.Draw(rgb)
    r = max(2,min(w,h)//30)
    for x in range(0,w,r):
        y = r+round(1.3*r*(1-abs((x%(12*r))/(6*r)-1)**2))
        d.line((x-r,y-r,x+r,y+r),fill='#193644',width=r)
        d.line((x,y+r,x+r,y-r),fill='#258270',width=max(1,r//2))
        if x%(4*r)==0:
            d.ellipse((x-r//2,y-r//2,x+r//2,y+r//2),fill='#ffe197')
    for x in (r*3,w-r*3):
        y = 4*r
        for dx,dy in ((0,2),(2,0),(1,1),(-1,1)):
            d.line((x-dx*r,y-dy*r,x+dx*r,y+dy*r),fill='#fff1c7',width=max(1,r//4))
        d.ellipse((x-r//2,y-r//2,x+r//2,y+r//2),fill='#b0284a')
    rgb.putalpha(rgba.getchannel('A'))
    return rgb


def fit_indexed(styled, size):
    """Keep every alpha level and merge nearby opaque shades if space is tight."""
    rgba = styled.convert('RGBA')
    alpha = rgba.getchannel('A')
    levels = [v for v,n in enumerate(alpha.histogram()) if v!=255 and n]
    rgb = rgba.convert('RGB')
    if len(levels)>220:
        raise ValueError('Transparência complexa')
    # Reserve one entry per non-opaque level. Preserve the average edge colour.
    edge = []
    if levels:
        from PIL import ImageStat
        for v in levels:
            mask = alpha.point([255 if i==v else 0 for i in range(256)])
            edge.extend(round(n) for n in ImageStat.Stat(rgb,mask).mean)
    for n in (144,80,48,32,24,16,12):
        if n+len(levels)>256:continue
        out = rgb.quantize(n,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE)
        if levels:
            table = [0]*256
            for i,v in enumerate(levels):
                table[v]=n+i
            pixels = Image.frombytes('L',out.size,out.tobytes())
            pixels.paste(alpha.point(table),mask=alpha.point(lambda v:255 if v!=255 else 0))
            pal = out.getpalette()[:n*3]
            out = Image.frombytes('P',out.size,pixels.tobytes())
            out.putpalette(pal+[0]*(n*3-len(pal))+edge)
            out.info['transparency']=bytes([255]*n+levels)
        try:
            result = encode(out,size=size)
        except ValueError:
            continue
        if picture(result).convert('RGBA').getchannel('A').tobytes()==alpha.tobytes():
            return result
    raise ValueError('Painel sem espaço no cache')


def panel(raw, kind, textile=None):
    im = picture(raw)
    if im.format!='PNG' or max(im.size)>1600:
        raise ValueError('Painel incompatível')
    if kind in ('Diálogo','Perfil'):
        if im.mode=='P':
            patch = palette_cloth(im,textile,kind=='Diálogo')
            if not patch:
                return None
            styled = patch[0]
        else:
            patch = cloth(im,textile,portrait=kind=='Diálogo')
            if not patch:
                return None
            styled = patch[0]
    else:
        styled = border(im)
    if im.mode=='RGB' and 'transparency' not in im.info:
        styled=styled.convert('RGB')
    try:
        return encode(styled,size=len(raw))
    except ValueError:
        if styled.mode=='P':
            return recolor_palette(raw,styled)
        if kind=='Fase':
            return fit_indexed(styled,len(raw))
        for bits in (1,2,3,4):
            img = reduce_rgb(styled,bits)
            if im.mode=='LA':
                img = img.convert('LA')
            try:
                return encode(img,size=len(raw))
            except ValueError:
                continue
    raise ValueError('Painel sem espaço no cache')


def recolor_palette(raw, styled):
    from struct import pack
    from zlib import crc32
    pos = 8
    while pos+12<=len(raw):
        n = int.from_bytes(raw[pos:pos+4],'big')
        if raw[pos+4:pos+8]==b'PLTE' and n==len(styled.getpalette()):
            block = b'PLTE'+bytes(styled.getpalette())
            return raw[:pos+4]+block+pack('>I',crc32(block))+raw[pos+12+n:]
        pos += 12+n
    raise ValueError('Paleta incompatível')


def tailored_panel(raw):
    """Blend a textile into dark fabric with a gradual mask below the neckline."""
    image=picture(raw)
    rgba=image.convert('RGBA')
    alpha=rgba.getchannel('A')
    bounds=alpha.getbbox()
    if not bounds:
        return raw
    _,top,_,bottom=bounds
    h=max(1,bottom-top)
    ramp=Image.new('L',(1,rgba.height))
    ramp.putdata([max(0,min(255,round(1020*((y-top)/h-.58)))) for y in range(rgba.height)])
    light=rgba.convert('L')
    red,green,blue,_=rgba.split()
    mask=ImageChops.multiply(ramp.resize(rgba.size),alpha.filter(ImageFilter.MinFilter(3)))
    mask=ImageChops.multiply(mask,light.point(lambda v:255 if 25<v<158 else 0))
    mask=ImageChops.subtract(mask,ImageChops.subtract(red,blue).point(lambda v:255 if v>17 else 0))
    # Preserve chroma in the fabric and threads, including neutral whites.
    rgb=rgba.convert('RGB')
    textile=rgb.point([round(v*.91) for v in range(256)]*3)
    stitches=Image.new('L',rgba.size)
    stitched=ImageDraw.Draw(stitches)
    d=max(8,h//14)
    for x in range(-rgba.height,rgba.width,d):
        stitched.line((x,0,x+rgba.height,rgba.height),fill=255,width=1)
    textile.paste(rgb.point([min(255,v+23) for v in range(256)]*3),mask=stitches)
    styled=Image.composite(textile,rgba.convert('RGB'),mask)
    styled.putalpha(alpha)
    for bits in (0,1,2,3):
        try:
            return encode(reduce_rgb(styled,bits) if bits else styled,size=len(raw))
        except ValueError:
            pass
    if image.mode=='P':
        # Preserve the native alpha at every index for tiny slots.
        from .interface_icons import indexed
        return indexed(raw)
    return fit_indexed(styled,len(raw))
