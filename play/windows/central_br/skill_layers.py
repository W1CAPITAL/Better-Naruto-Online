"""Read bitmap display lists from a supplied effect. No script engine, no SWF playback."""
import base64
from collections import Counter
from io import BytesIO
import struct
import zlib
from PIL import Image
from bno.wardrobe import inflate, tags, LIMIT


class Bits:
    def __init__(self, data, offset):
        self.data = data
        self.pos = 8*offset

    def get(self, n, signed=False):
        v = 0
        for _ in range(n):
            v = 2*v + ((self.data[self.pos//8] >> (7-self.pos%8)) & 1)
            self.pos += 1
        return v-(1<<n) if signed and n and v&(1<<(n-1)) else v

    def align(self):
        self.pos = (self.pos+7)//8*8

    def pair(self, scale):
        n = self.get(5)
        return [self.get(n,True)/scale for _ in range(2)]

    def matrix(self):
        a,d = self.pair(65536) if self.get(1) else (1,1)
        b,c = self.pair(65536) if self.get(1) else (0,0)
        x,y = self.pair(20)
        self.align()
        return (a,b,c,d,x,y)

    def alpha(self):
        add,mul,n = self.get(1),self.get(1),self.get(4)
        mult = [self.get(n, True) for _ in range(4)] if mul else [256]*4
        plus = [self.get(n, True) for _ in range(4)] if add else [0]*4
        self.align()
        return min(1,max(0,mult[3]/256+plus[3]/255))


def short(d, p=0):
    return struct.unpack_from('<H', d, p)[0]


UNIT = (1,0,0,1,0,0)


def product(m, n):
    a,b,c,d,x,y = m
    u,v,s,t,i,j = n
    return (a*u+c*v, b*u+d*v, a*s+c*t, b*s+d*t, a*i+c*j+x,b*i+d*j+y)


def sprite(d):
    """Read only placement, transforms, removals and frame boundaries."""
    p = 4
    live, frames = {}, []
    if not 0<short(d,2)<=500:
        raise ValueError('Clipe longo demais')
    while p < len(d):
        word = short(d,p)
        p += 2
        tag,n = divmod(word,64)
        if n==63:
            n = struct.unpack_from('<I',d,p)[0]
            p += 4
        item = d[p:p+n]
        p += n
        if len(item)!=n:
            raise ValueError('Comando truncado')
        if tag==0:
            break
        if tag==1:
            if len(frames)>=short(d,2):
                raise ValueError('Quadros excedentes')
            frames.append([live[k] for k in sorted(live)])
        elif tag==28:
            live.pop(short(item),None)
        elif tag in (26,70):
            flags = item[0]
            attr = item[1] if tag==70 else 0
            if attr & 24 or flags & 224:
                raise ValueError('Camada não suportada')
            offset = 2 if tag==70 else 1
            depth = short(item,offset)
            old = live.get(depth, (0,UNIT,1,0,False)) if flags&1 else (0,UNIT,1,0,False)
            key,matrix,alpha,since,add = old
            r = Bits(item,offset+2)
            if flags&2:
                key = short(item,offset+2)
                since = len(frames)
                r.pos += 16
            if flags&4:
                matrix = r.matrix()
            if flags&8:
                alpha = r.alpha()
            if flags&16:
                r.get(16)
            if attr&2 and not attr&1:
                add = r.get(8)==8
            live[depth] = (key,matrix,alpha,since,add)
            if len(live)>1024:
                raise ValueError('Camadas demais')
        else:
            raise ValueError('Comando de clipe não suportado')
    if len(frames)!=short(d,2):
        raise ValueError('Número de quadros inválido')
    return frames


def unpack(data, size):
    if size>LIMIT:
        raise ValueError('Camada grande demais')
    dec=zlib.decompressobj()
    raw=dec.decompress(data,size+1)
    if len(raw)!=size or not dec.eof:
        raise ValueError('Dados de pixel incompletos')
    return raw


def texture(kind,d):
    if kind==36 and d[2]==5:
        w,h=struct.unpack_from('<HH',d,3)
        pixels=unpack(d[7:],w*h*4)
        # ARGB premultiplied, as used by DefineBitsLossless2.
        im=Image.frombytes('RGBA',(w,h),pixels,'raw','ARGB')
        return Image.frombytes('RGBa',(w,h),im.tobytes()).convert('RGBA')
    if kind==35:
        end=6+struct.unpack_from('<I',d,2)[0]
        im=Image.open(BytesIO(d[6:end]),formats=('JPEG',))
        w,h=im.size
        if max(im.size)>4096:
            raise ValueError('Imagem grande demais')
        im=im.convert('RGBA')
        im.putalpha(Image.frombytes('L',(w,h),unpack(d[end:],w*h)))
        return im
    raise ValueError('Textura não suportada')


def bitmap_fill(d):
    r=Bits(d,2)
    width=r.get(5)
    r.pos+=4*width
    r.align()
    for _ in range(r.get(8)):
        if r.get(8) not in (64,65,66,67):
            return None
        key=short(d,r.pos//8)
        r.pos+=16
        a,b,c,e,x,y=r.matrix()
        if key!=65535:
            return key,(a/20,b/20,c/20,e/20,x,y)
    return None


def decode(path, symbol):
    if path.stat().st_size>LIMIT:
        raise ValueError('Formato de efeito muito grande')
    data=inflate(path.read_bytes())
    fps=short(data,(5+4*(data[0]>>3)+7)//8)/256
    clips, images, shapes, symbols = {}, {}, {}, {}
    for kind,_,_,d in tags(data):
        if kind==76:
            pos=2
            for _ in range(short(d)):
                end=d.index(0,pos+2)
                symbols[d[pos+2:end].decode('ascii')]=short(d,pos)
                pos=end+1
        elif kind==39:
            clips[short(d)]=sprite(d)
        elif kind in (2,22,32):
            shapes[short(d)]=bitmap_fill(d)
        elif kind in (35,36):
            images[short(d)]=(kind,d)
    root=symbols[symbol]
    frames=[]
    atlas={}
    used=Counter()
    total=0

    def visit(key, frame, parent=UNIT, alpha=1, add=False, depth=0):
        nonlocal total
        used['steps']+=1
        if depth>24 or used['steps']>150000:
            raise ValueError('Recursão excessiva')
        if key in shapes:
            if not shapes[key]:
                used['vector']+=1
                return
            tex, local = shapes[key]
            if tex not in atlas:
                im=texture(*images[tex])
                total+=im.width*im.height
                if total>36000000:
                    raise ValueError('Limite de texturas')
                buf=BytesIO()
                im.save(buf,format='PNG')
                atlas[tex]=base64.b64encode(buf.getvalue()).decode('ascii')
            frames[-1].append([tex,*[round(x,4) for x in product(parent,local)],round(alpha,3),int(add)])
            return
        if key not in clips:
            raise ValueError('Elemento ausente')
        clip=clips[key]
        tick=frame%len(clip)
        for child, m, opacity, start, plus in clip[tick]:
            if opacity:
                visit(child,tick-start,product(parent,m),alpha*opacity,add or plus,depth+1)

    for t in range(len(clips[root])):
        frames.append([])
        visit(root,t)
    print(symbol,fps,len(frames),len(atlas),used,flush=True)
    return dict(fps=fps,frames=frames,atlas=atlas)
