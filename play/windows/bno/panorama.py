"""Winter panoramas. The original client owns all geometry and layout files."""
import re
import struct

from PIL import Image

from .cache_export import inputs, cache_groups, cache_items
from .wardrobe import picture, jpeg

LAYOUT = re.compile(r'(PT_NarutoAlpha[0-9.]+Build[0-9]+/assets/scene/map/([0-9]+)/)(MapInfo\.map|_scene_bg\.cfg)')
TILE = re.compile(rb'\x04(.)\x04(.)\x06\x81.assets/scene/map/([0-9]+)/ImgItem/([a-f0-9]{32}\.jpg)',re.S)


def coordinates(cfg, count):
    """Read only the sealed tile dictionary. Never instantiate AMF classes."""
    if not cfg.startswith(b'\x11'):
        # Legacy flat tile stream.
        for row,col,code,name in TILE.findall(cfg):
            yield col[0],row[0],code,name
        return
    pos = 1

    def take(n):
        nonlocal pos
        if pos+n>len(cfg):
            raise ValueError
        pos += n
        return cfg[pos-n:pos]

    def number():
        value = 0
        for _ in range(3):
            byte = take(1)[0]
            value = (value<<7) | (byte&127)
            if byte<128:
                return value
        return (value<<8) | take(1)[0]

    def literal():
        marker = number()
        # A referenced URL would require different crops in the same file.
        if not marker&1 or marker>513:
            raise ValueError
        return take(marker>>1)

    if number()!=2*count+1 or take(1)!=b'\0':
        raise ValueError
    for i in range(count):
        if take(1)!=b'\x06':
            raise ValueError
        key = literal()
        if i==0:
            if take(2)!=b'\x0a\x33' or literal()!=b'MapBgImgInfo_Class_Alias':
                raise ValueError
            fields = [literal() for _ in range(3)]
            if set(fields)!={b'imgX',b'imgY',b'url'}:
                raise ValueError
        elif take(2)!=b'\x0a\x01':
            raise ValueError
        tile = {}
        for field in fields:
            url = field==b'url'
            if take(1)!=(b'\x06' if url else b'\x04'):
                raise ValueError
            tile[field] = literal() if url else number()
        x,y = tile[b'imgX'],tile[b'imgY']
        match = re.fullmatch(rb'assets/scene/map/([0-9]+)/ImgItem/([a-f0-9]{32}\.jpg)',tile[b'url'])
        if not match or key!=str(1000*x+y).encode():
            raise ValueError
        yield x,y,*match.groups()
    if pos!=len(cfg):
        raise ValueError


def rectangles(key,info,cfg):
    """Require an unambiguous complete grid before touching any tile."""
    if len(info)<16:
        return {}
    w,h,dx,dy = struct.unpack_from('>IIII',info)
    if not (0<w<=65536 and 0<h<=65536 and 1<=dx<=4096 and 1<=dy<=4096):
        return {}
    grid = {}
    used = set()
    count = ((w+dx-1)//dx)*((h+dy-1)//dy)
    if count>16384:
        return {}
    try:
        blocks = list(coordinates(cfg,count))
    except ValueError:
        return {}
    for col,row,code,name in blocks:
        x,y = col*dx,row*dy
        if code.decode()!=key or x>=w or y>=h or name in used or (x,y) in grid:
            return {}
        used.add(name)
        grid[x,y] = name.decode()
    if not grid or len(grid)!=count:
        return {}
    return {'ImgItem/'+name:(x,y,min(x+dx,w),min(y+dy,h),w,h) for (x,y),name in grid.items()}


def layouts(folder,panoramas,index_stream=None):
    class Metadata:
        def __contains__(self,name):
            match = LAYOUT.fullmatch(name)
            return bool(match and match[2] in panoramas)

    by_prefix = {}
    with inputs(folder) as (names,read):
        def get(name,limit):
            if index_stream is not None and name==folder.name+'/index':
                index_stream.seek(0)
                return index_stream.read(limit+1)
            return read(name,limit)

        for group in cache_groups(names):
            # A CEF cache may live below an account/profile directory (for
            # example profile/Cache/index). The caller already scopes this
            # scan to one profile; rejecting nested paths silently drops all
            # MapInfo and _scene_bg metadata for that profile.
            for name,raw,*_ in cache_items(group,names,get,Metadata(),locations=True):
                prefix,key,kind = LAYOUT.fullmatch(name).groups()
                by_prefix.setdefault((prefix,key),{})[kind]=raw
    result = {}
    for (prefix,key),pair in by_prefix.items():
        if len(pair)==2:
            for name,box in rectangles(key,pair['MapInfo.map'],pair['_scene_bg.cfg']).items():
                result[prefix+name]=box
    return result


REVIEWED = {
    '10004': (2700,3300), '10005': (3000,3000), '10006': (2000,2000),
    '10007': (3600,2400), '10008': (3200,2800), '10054': (3000,3000),
    '10055': (2700,3300), '300302': (3500,2500), '300401': (2600,2100),
    '10013': (3000,1000), '30074': (1500,1200),
}


def reviewed(key,box,path):
    if REVIEWED.get(key)!=box[-2:]:
        return False
    try:
        with Image.open(path,formats=('PNG','JPEG')) as image:
            w,h = box[-2:]
            return min(image.size)>=720 and abs(image.width*h/(image.height*w)-1)<.02
    except (OSError,ValueError,Image.DecompressionBombError):
        return False


def render(raw,art,box):
    size = picture(raw).size
    if box:
        l,t,r,b,w,h=box
        if size!=(r-l,b-t):
            raise ValueError('Dimensões do bloco não coincidem com MapInfo')
        box=(l*art.width/w,t*art.height/h,r*art.width/w,b*art.height/h)
    return jpeg(art.resize(size,Image.Resampling.LANCZOS,box=box),len(raw))

