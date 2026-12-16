"""Native-size artwork for PNG icons that the BR client loads independently."""
import re
from struct import pack
from zlib import crc32

from .winter_media import fit_indexed
from .wardrobe import PNG, encode, picture

RESOURCE = re.compile(
    r'(?:bag/item|skill/40|user/ninja/(?:propertyIcon|ninjaPropertyIcon)|'
    r'ninjaManual/icons|dungeon/previewDungeonIcon|baoju/icon|arena3v3/taskIcon|'
    r'activityHub/background|rank/title|user/notice|growUpStronger|operatingActivity/core|'
    r'mapAttack/skill|npc/functionIcon|cardPackage/toolbar)/[A-Za-z0-9_-]{1,80}\.png'
)
REVISION = 'interface-5-engraving'


def accent(rgb):
    # One tonal correction for all channels preserves the source hue.
    y=(54*rgb[0]+183*rgb[1]+19*rgb[2])//256
    d=3 if y>=100 and y<251 else -3
    return tuple(max(0,min(255,x+d)) for x in rgb)


def garment(raw,art):
    from PIL import Image, ImageOps
    size=picture(raw).size
    source=picture(art).convert('RGBA')
    if not source.getbbox() or source.getchannel('A').getextrema()[0]:
        raise ValueError('Recorte de roupa inválido')
    cloth=ImageOps.contain(source.crop(source.getbbox()),(size[0]-4,size[1]-5),Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',size)
    canvas.paste(cloth,((size[0]-cloth.width)//2,(size[1]-cloth.height)//2))
    return portrait(raw,encode(canvas))


def decorate(image):
    from PIL import ImageFilter, ImageChops
    src=image.convert('RGBA')
    mask=src.getchannel('A')
    opaque=mask.point(lambda a:255 if a>250 else 0).filter(ImageFilter.MinFilter(3))
    rgb=src.convert('RGB')
    detail=rgb.filter(ImageFilter.UnsharpMask(radius=1.1,percent=105,threshold=5))
    rgb.paste(detail,mask=opaque)
    # Light from upper left, engraved along the inside edge. Never recolor
    # transparent pixels or add an external contour to an item.
    shine=ImageChops.subtract(opaque,ImageChops.offset(opaque,1,1))
    rgb.paste((255,248,235),mask=shine.point(lambda x:x//3))
    if not ImageChops.difference(rgb,src.convert('RGB')).getbbox():
        # Fully flat or translucent icons have no edges to sharpen.
        rgb=rgb.point([min(255,max(0,round(128+(v-128)*.96))) for v in range(256)]*3)
    rgb.putalpha(mask)
    return rgb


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
        indexed.putpalette((indexed.getpalette()+[0]*(3*n+3))[:3*n+3])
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
    if image.mode == 'RGB' and 'transparency' not in image.info:
        styled = styled.convert('RGB')
    try:
        output = encode(styled,size=len(source))
    except ValueError:
        # The existing cache slot cannot grow. Palette remapping keeps the
        # indices and transparency exactly when the color grade does not fit.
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
        if image.mode=='RGBA':
            return fit_indexed(styled,len(source))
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
