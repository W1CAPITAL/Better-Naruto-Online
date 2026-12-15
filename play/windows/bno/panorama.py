"""Winter panoramas. The original client owns all geometry and layout files."""
import re
import struct

from PIL import Image

from .cache_export import inputs, cache_groups, cache_items
from .wardrobe import picture, jpeg

LAYOUT = re.compile(r'(PT_NarutoAlpha[0-9.]+Build[0-9]+/assets/scene/map/([0-9]+)/)(MapInfo\.map|_scene_bg\.cfg)')
TILE = re.compile(rb'\x04(.)\x04(.)\x06\x81.assets/scene/map/([0-9]+)/ImgItem/([a-f0-9]{32}\.jpg)',re.S)


def rectangles(key,info,cfg):
    """Require an unambiguous complete grid before touching any tile."""
    if len(info)<16:
        return {}
    w,h,dx,dy = struct.unpack_from('>IIII',info)
    if not (0<w<=65536 and 0<h<=65536 and 1<=dx<=4096 and 1<=dy<=4096):
        return {}
    grid = {}
    used = set()
    for row,col,code,name in TILE.findall(cfg):
        x,y = col[0]*dx,row[0]*dy
        if code.decode()!=key or x>=w or y>=h or name in used or (x,y) in grid:
            return {}
        used.add(name)
        grid[x,y] = name.decode()
    if not grid or len(grid)!=((w+dx-1)//dx)*((h+dy-1)//dy):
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
            if len(group['index'].split('/'))!=2:
                continue
            for name,raw,*_ in cache_items(group,names,get,Metadata(),locations=True):
                prefix,key,kind = LAYOUT.fullmatch(name).groups()
                by_prefix.setdefault((prefix,key),{})[kind]=raw
    result = {}
    for (prefix,key),pair in by_prefix.items():
        if len(pair)==2:
            for name,box in rectangles(key,pair['MapInfo.map'],pair['_scene_bg.cfg']).items():
                result[prefix+name]=box
    return result


def render(raw,art,box):
    size = picture(raw).size
    if box:
        l,t,r,b,w,h=box
        if size!=(r-l,b-t):
            raise ValueError('Dimensões do bloco não coincidem com MapInfo')
        box=(l*art.width/w,t*art.height/h,r*art.width/w,b*art.height/h)
    return jpeg(art.resize(size,Image.Resampling.LANCZOS,box=box),len(raw))

