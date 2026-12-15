"""Compile local walk cycles from the supplied BR art and action tables."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageFilter, ImageChops
from bno import cosmetics as fx, wardrobe as w, outfit
from build_local_costumes import STYLES, refine

GOWN = '13104401'


def fabric(png, tones, velvet=False):
    """Track the garment by its ink and opacity, independently of facing."""
    im=w.picture(png)
    if im.mode!='P':
        return refine(png)
    rgba=im.convert('RGBA')
    alpha=rgba.getchannel('A')
    opaque=alpha.point(lambda a:255 if a==255 else 0)
    interior=opaque.filter(ImageFilter.MinFilter(3))
    luma=rgba.convert('L')
    r,g,b,_=rgba.split()
    high=ImageChops.lighter(ImageChops.lighter(r,g),b)
    low=ImageChops.darker(ImageChops.darker(r,g),b)
    ink=ImageChops.subtract(high,low).point(lambda x:255 if x<21 else 0)
    mask=ImageChops.multiply(ink,luma.point(lambda x:255 if 22<=x<=103 else 0))
    mask=ImageChops.multiply(interior,mask)
    region=mask.getbbox()
    if not region or mask.histogram()[255]<24:
        return refine(png)
    left,top,right,bottom=region
    widths=[mask.crop((left,y,right,y+1)).histogram()[255] for y in range(top,bottom)]
    center=top+widths.index(max(widths))
    # Follow the skirt's broadest fold. Feet, tail and hands move independently.
    if velvet:
        lo=max(top,center-24)
        hi=min(bottom,center+20)
    else:
        lo=max(top,int(im.height*.27))
        hi=min(bottom,int(im.height*.79))
    if hi<=lo:
        return refine(png)
    mask.paste(0,(0,0,im.width,lo))
    mask.paste(0,(0,hi,im.width,im.height))
    trans=im.info.get('transparency')
    free=[i for i,n in enumerate(im.histogram()) if not n and i!=trans and
          (not isinstance(trans,bytes) or i>=len(trans) or trans[i]==255)]
    if len(free)<4 or mask.histogram()[255]<15:
        return refine(png)
    pal=im.getpalette()
    pal.extend([0]*max(0,3*(free[3]+1)-len(pal)))
    for index,color in zip(free,tones):
        pal[3*index:3*index+3]=color
    shadow,fold,trim,pearl=free[:4]
    # Keep the pose's own light and shade and embroider only opaque cloth.
    design=luma.point(lambda v:shadow if v<51 else fold)
    px=design.load()
    area=mask.load()
    for x in range(left,right):
        column=[y for y in range(lo,hi) if area[x,y]]
        if len(column)>=6:
            px[x,column[-1]]=pearl
            px[x,column[-2]]=trim
            if len(column)>=10 and x%6==0:
                px[x,column[-5]]=pearl
    indices=Image.frombytes('L',im.size,im.tobytes())
    indices.paste(design,mask=mask)
    out=Image.frombytes('P',im.size,indices.tobytes())
    out.putpalette(pal)
    if trans is not None:
        out.info['transparency']=trans
    return w.encode(out)


def compact(data,step):
    """Share nearby palette entries with identical alpha and reduce PNG entropy."""
    im=w.picture(data)
    if im.mode!='P':
        return data
    palette=im.getpalette()
    trans=im.info.get('transparency')
    table=bytearray(256)
    indices={}
    for index,count in sorted(enumerate(im.histogram()),key=lambda pair:-pair[1]):
        if not count:
            continue
        a=trans[index] if isinstance(trans,bytes) and index<len(trans) else (0 if index==trans else 255)
        rgb=tuple(min(255,(v+step//2)//step*step) for v in palette[3*index:3*index+3])
        if a<128:
            rgb=(0,0,0)
        rgba=(*rgb,a)
        table[index]=indices.setdefault(rgba,len(indices))
    result=Image.frombytes('P',im.size,im.tobytes().translate(bytes(table)))
    result.putpalette([v for rgba in indices for v in rgba[:3]])
    result.info['transparency']=bytes(rgba[3] for rgba in indices).rstrip(b'\xff')
    return w.encode(result)


def body(frames,actions):
    return {j for a,keys in actions.items() if a.startswith(('idle_','run_')) for j in keys
            if min(w.picture(frames[j]).size)>=10 and w.picture(frames[j]).height>=36
            and w.picture(frames[j]).convert('RGBA').getbbox()}


def compile_walk(raw,key,pack,clean):
    frames,actions=w.sprites(raw)
    target='Vila-'+key+'-'+sha256(raw).hexdigest()
    template=pack.variants.get(target)
    if not template or template.parent.name=='Movimento':
        return
    ids=body(frames,actions)
    art,seq=fx.model(template,raw)
    if not ids or actions!=seq:
        return
    missing={i for i in ids if frames[i]==art[i]}
    if key==GOWN:
        if outfit.signature(raw)!=outfit.signature(clean):
            raise ValueError('outra linha de tempo')
        src,seq=w.sprites(clean)
        if seq!=actions or frames.keys()!=src.keys() or len(ids)!=168:
            raise ValueError('outra numeração de poses')
        art={k:fabric(v,((86,13,39),(153,31,56),(226,166,92),(255,238,214)),True) for k,v in src.items()}
        missing=ids
    elif missing:
        style=STYLES[(int(key)//10)%len(STYLES)]
        for i in missing:
            art[i]=fabric(frames[i],style) if template.parent.name=='Variantes' else refine(frames[i])
    else:
        return
    for step in (0,8,16,24,32):
        edited={i:compact(data,step) if step and i in ids else data for i,data in art.items()}
        try:
            result=w.paint(raw,0,(edited,actions),exact_only=True)[0]
            art=edited
            break
        except ValueError:
            if step==32:
                raise
    for k in ids:
        old=w.picture(frames[k]).convert('RGBA')
        new=w.picture(art[k]).convert('RGBA')
        if old.size!=new.size or old.convert('RGBa').tobytes()==new.convert('RGBa').tobytes():
            raise ValueError('pose sem mudança '+str(k))
        if key==GOWN and new.getchannel('A').tobytes()!=w.picture(src[k]).convert('RGBA').getchannel('A').tobytes():
            raise ValueError('máscara da roupa')
    if w.sprites(result)!=(art,actions) or not fx.unchanged_logic(raw,result):
        raise ValueError('ação divergente')
    outfit.check_body_bounds(raw,result)
    dest=pack.winter/'Movimento'/(target+'.zip')
    dest.parent.mkdir(exist_ok=True)
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        z.writestr('acoes.json',json.dumps(actions))
        z.writestr('timeline.sha256',outfit.signature(raw))
        z.writestr('origem.txt',template.parent.name)
        for k,data in art.items():
            z.writestr(f'{k}.png',data)
    print(key,len(ids),len(missing),target[-64:-56],flush=True)


def build(root,archives):
    pack=fx.Pack(root)
    seen=set()
    with ZipFile(archives[0]) as z:
        clean=z.read(next(n for n in z.namelist() if fx.classify(n[10:])==('Vila',GOWN)))
    for archive in archives:
        with ZipFile(archive) as z:
            for n in z.namelist():
                kind,key=fx.classify(n[10:]) or ('','')
                if kind!='Vila':
                    continue
                raw=z.read(n)
                identity=key,sha256(raw).digest()
                if identity in seen:
                    continue
                seen.add(identity)
                try:
                    compile_walk(raw,key,pack,clean)
                except (ValueError,KeyError,OSError) as exc:
                    print('pendente',key,exc,flush=True)


if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2:])
