"""Native-size artwork for PNG icons that the BR client loads independently."""
import re
from struct import pack
from zlib import crc32

from .winter_media import fit_indexed
from .wardrobe import PNG, encode, picture

RESOURCE = re.compile(
    r'(?:bag/item|skill/40|user/ninja/(?:propertyIcon|ninjaPropertyIcon)|'
    r'ninjaManual/icons|dungeon/previewDungeonIcon|baoju/icon|arena3v3/taskIcon|'
    r'activityHub/background|rank/title|user/notice|'
    r'mapAttack/skill|npc/functionIcon|cardPackage/toolbar)/[A-Za-z0-9_-]{1,80}\.png'
)
REVISION = 'interface-2'


def accent(rgb):
    """Deepen shadows and add a cool highlight while retaining category hues."""
    r, g, b = rgb
    light = (54*r + 183*g + 19*b)//256
    if max(rgb)-min(rgb) > 85 and light > 85:
        return rgb
    if light < 110:
        return max(0,r-6), min(255,g+9), min(255,b+22)
    return min(255,r+12), min(255,g+18), min(255,b+19)


def decorate(image):
    output = image.convert('RGBA')
    pixels = output.load()
    width, height = output.size
    for y in range(height):
        for x in range(width):
            r,g,b,alpha = pixels[x,y]
            if alpha == 0:
                continue
            edge = min(x,y,width-x-1,height-y-1)
            if alpha == 255 and edge < 2 and min(width,height) >= 32:
                color = (111,207,223) if x+y < (width+height)//2 else (22,46,71)
                weight = 3 if edge == 0 else 1
                pixels[x,y] = (*(round((c*(4-weight)+d*weight)/4)
                                 for c,d in zip((r,g,b),color)),alpha)
            else:
                pixels[x,y] = (*accent((r,g,b)),alpha)
    # Follow the actual silhouette, including round and transparent icons.
    from PIL import ImageChops, ImageFilter, ImageDraw
    if min(width,height)>=28:
        a = output.getchannel('A')
        body = a.point(lambda v:255 if v>204 else 0)
        body.paste(0,(0,0,width,1))
        body.paste(0,(0,height-1,width,height))
        body.paste(0,(0,0,1,height))
        body.paste(0,(width-1,0,width,height))
        inner = body.filter(ImageFilter.MinFilter(3))
        trim = ImageChops.subtract(body,inner)
        rgb = output.convert('RGB')
        rgb.paste((251,199,102),mask=trim)
        d = ImageDraw.Draw(rgb)
        x,y = max(6,width//4), max(6,height//5)
        d.polygon([(x,y-5),(x+1,y-1),(x+4,y),(x+1,y+1),(x,y+5),(x-1,y+1),(x-4,y),(x-1,y-1)],fill='#fff7d5')
        rgb.putalpha(a)
        output = rgb
    return output


def snow_seal(styled):
    """Place a small enamel snowflake on an opaque corner of an event icon."""
    from PIL import ImageDraw, ImageFilter
    alpha = styled.getchannel('A')
    core = alpha.filter(ImageFilter.MinFilter(13))
    w,h = styled.size
    spots = [(x,y) for y in range(7,h-7) for x in range(7,w-7) if core.getpixel((x,y))>225]
    if not spots:
        return
    x,y = min(spots,key=lambda pt:pt[0]**2+(pt[1]-h)**2)
    brush = ImageDraw.Draw(styled)
    brush.ellipse((x-6,y-6,x+6,y+6),fill='#10344e',outline='#ffd580')
    for dx,dy in ((0,4),(4,2),(4,-2)):
        brush.line((x-dx,y-dy,x+dx,y+dy),fill='#aeeeff')
    brush.point((x,y),fill='white')
    styled.putalpha(alpha)


def portrait(source, donor, border=None):
    """Keep the native crop and dimensions, even in small indexed slots."""
    from PIL import Image
    face = picture(donor).convert('RGBA')
    if face.size!=picture(source).size or not face.getbbox():
        raise ValueError('Retrato de outro formato')
    if border:
        face = Image.alpha_composite(face,picture(border).convert('RGBA'))
    try:
        return encode(face,size=len(source))
    except ValueError:
        pass
    rgb = face.convert('RGB')
    mask = face.getchannel('A').point(lambda a:255 if a<105 else 0)
    rgb.paste((0,0,0),mask=mask)
    for n in (255,159,95,63,47,31,23,15):
        indexed = rgb.quantize(n,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
        indexed.paste(n,mask=mask)
        indexed.putpalette(indexed.getpalette()[:3*n]+[0,0,0])
        indexed.info['transparency'] = n
        try:
            return encode(indexed,size=len(source))
        except ValueError:
            continue
    if border:
        return portrait(source,donor)
    raise ValueError('Retrato sem espaço em tamanho nativo')


def makeover(source,key=''):
    if not source.startswith(PNG):
        raise ValueError('Ícone sem dados PNG')
    image = picture(source)
    if not 12 <= min(image.size) <= max(image.size) <= 256:
        raise ValueError('Ícone fora das dimensões aceitas')
    styled = decorate(image)
    if key.startswith(('activityHub/background/','user/notice/')) and image.size==(60,60):
        snow_seal(styled)
    if image.mode == 'RGB' and 'transparency' not in image.info:
        styled = styled.convert('RGB')
    try:
        output = encode(styled,size=len(source))
    except ValueError:
        # The existing cache slot cannot grow. Palette remapping keeps the
        # indices and transparency exactly when a decorated RGBA won't fit.
        if image.mode == 'P':
            try:
                return fit_indexed(styled,len(source))
            except ValueError:
                return indexed(source)
        if image.mode not in ('RGB','RGBA'):
            raise
        rgb = styled.convert('RGB')
        for bits in (1,2,3,4,5):
            reduced = rgb.point([value>>bits<<bits for value in range(256)]*3)
            if image.mode == 'RGBA' or 'transparency' in image.info:
                reduced.putalpha(styled.getchannel('A'))
            try:
                return encode(reduced,size=len(source))
            except ValueError:
                continue
        raise ValueError('Ícone sem espaço no cache')
    return output


def indexed(source):
    pos = 8
    while pos+12 <= len(source):
        size = int.from_bytes(source[pos:pos+4],'big')
        end = pos+8+size
        if end+4 > len(source):
            break
        if source[pos+4:pos+8] == b'PLTE' and 0 < size <= 768 and size%3 == 0:
            palette = source[pos+8:end]
            new = b'PLTE'+bytes(channel for i in range(0,size,3)
                                for channel in accent(tuple(palette[i:i+3])))
            return source[:pos+4]+new+pack('>I',crc32(new))+source[end+4:]
        pos = end+4
    raise ValueError('Ícone sem paleta compatível')
