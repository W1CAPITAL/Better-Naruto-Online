"""Winter panoramas. The original client owns all geometry and layout files."""
import re
import struct

from PIL import Image, ImageChops, ImageFilter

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
    '10057': (3000,3000), '30034': (1300,1000), '30035': (3200,1900),
    '10004': (2700,3300), '10005': (3000,3000), '10006': (2000,2000),
    '10007': (3600,2400), '10008': (3200,2800), '10054': (3000,3000),
    '10055': (2700,3300), '300302': (3500,2500), '300401': (2600,2100),
    '300140': (2600,2200), '30101': (1000,700),
    '10012': (3000,2200), '10015': (3000,3000), '30073': (3000,3000), '300169': (2500,3000),
    '10002': (3000,3000), '30007': (3000,3000), '30008': (2000,1500),
    '30016': (2500,3000), '30021': (2500,3000), '30023': (3000,1500),
    '30037': (700,900), '30100': (1000,700),
    '10013': (3000,1000), '30074': (1500,1200),
}


def reviewed(key,box,path):
    if REVIEWED.get(key)!=box[-2:]:
        return False
    try:
        with Image.open(path,formats=('PNG','JPEG','WEBP')) as image:
            w,h = box[-2:]
            return min(image.size)>=720 and abs(image.width*h/(image.height*w)-1)<.02
    except (OSError,ValueError,Image.DecompressionBombError):
        return False


def transitions(tiles,names,layout):
    # Compute missing neighbours in grid space. The content ID is not a position.
    occupied={layout[n][:2] for n in tiles & names}
    dx=max(layout[n][2]-layout[n][0] for n in tiles)
    dy=max(layout[n][3]-layout[n][1] for n in tiles)
    result={}
    for n in tiles & names:
        x,y,r,b,w,h=layout[n]
        result[n]=(x>0 and (x-dx,y) not in occupied, r<w and (r,y) not in occupied,
                   y>0 and (x,y-dy) not in occupied, b<h and (x,b) not in occupied)
    return result


def canvas(art,size):
    """Resolve the whole painting once. The sharpen kernel crosses tile boundaries."""
    w,h=size
    if not 0<w<=4096 or not 0<h<=4096 or w*h>12_000_000:
        raise ValueError('Dimensões de panorama fora do limite')
    painted=art.convert('RGB').resize(size,Image.Resampling.LANCZOS)
    detail=painted.filter(ImageFilter.UnsharpMask(radius=1.25,percent=82,threshold=3))
    # Prevent overshoot on ink, highlights and flat snow.
    lower=painted.filter(ImageFilter.MinFilter(3))
    upper=painted.filter(ImageFilter.MaxFilter(3))
    return ImageChops.lighter(lower,ImageChops.darker(upper,detail))


def render(raw,art,box,edges=None):
    size = picture(raw).size
    if box:
        l,t,r,b,w,h=box
        if size!=(r-l,b-t):
            raise ValueError('Dimensões do bloco não coincidem com MapInfo')
        box=(l*art.width/w,t*art.height/h,r*art.width/w,b*art.height/h)
    rendered=art.resize(size,Image.Resampling.LANCZOS,box=box)
    if edges and any(edges):
        def ramp(n,start,end):
            line=Image.new('L',(n,1))
            feather=max(1,min(64,n//3))
            line.putdata([255*min(feather,i if start else n,n-i-1 if end else n)//feather for i in range(n)])
            return line
        horizontal=ramp(size[0],*edges[:2]).resize(size)
        vertical=ramp(size[1],*edges[2:]).transpose(Image.Transpose.TRANSPOSE).resize(size)
        rendered=Image.composite(rendered,picture(raw).convert('RGB'),ImageChops.multiply(horizontal,vertical))
    # Image.composite inherits the old JPEG comment from its second operand.
    # The new cache entry supplies its own size padding.
    rendered.info.pop('comment',None)
    return jpeg(rendered,len(raw),minimum=1)



def relight(raw):
    # A single transfer curve for every tile. No per-tile histogram or crop.
    image = picture(raw)
    if image.format!='JPEG':
        raise ValueError('Fundo em formato desconhecido')
    curve = [round(x+.035*x*(1.-x/255.)) for x in range(256)]*3
    image.info.pop('comment',None)
    return jpeg(image.convert('RGB').point(curve),len(raw),minimum=12)


def expand_grid(prefix, record):
    """Decode the reviewed BR export in row-major order, including edge tiles."""
    match = LAYOUT.fullmatch(prefix + 'MapInfo.map')
    w,h,ids = record
    if not match or (w,h) != REVIEWED.get(match[2]):
        raise ValueError('Grade BR de outra edição')
    positions = ((x,y) for y in range(0,h,256) for x in range(0,w,256))
    grid = {'ImgItem/'+name+'.jpg':[x,y,min(x+256,w),min(y+256,h),w,h]
            for name,(x,y) in zip(ids,positions,strict=True)}
    if len(grid)!=len(ids) or not local_grid(prefix,match[2],grid,{prefix+n for n in grid}):
        raise ValueError('Grade BR incompleta')
    return grid


def local_grid(prefix,key,grid,names):
    """Recover missing metadata only for a verified build, map and tile set."""
    if key not in REVIEWED or not grid or len(grid)>16384:
        return {}
    w,h=REVIEWED[key]
    local={}
    positions=set()
    for name,box in grid.items():
        if (not re.fullmatch(r'ImgItem/[0-9a-f]{32}\.jpg',name) or
            not isinstance(box,list) or len(box)!=6 or not all(type(v) is int for v in box)):
            return {}
        x,y,r,b,wx,hy=box
        if (wx,hy)!=(w,h) or not (0<=x<r<=w and 0<=y<b<=h) or (x,y) in positions:
            return {}
        positions.add((x,y))
        local[prefix+name]=tuple(box)
    dx=max(r-x for x,y,r,b,_,_ in local.values())
    dy=max(b-y for x,y,r,b,_,_ in local.values())
    if ((w+dx-1)//dx)*((h+dy-1)//dy)!=len(local):
        return {}
    if any(x%dx or y%dy or r!=min(w,x+dx) or b!=min(h,y+dy) for x,y,r,b,_,_ in local.values()):
        return {}
    resident=names-{prefix+'sceneMap.jpg'}
    return local if resident and resident<=local.keys() else {}
