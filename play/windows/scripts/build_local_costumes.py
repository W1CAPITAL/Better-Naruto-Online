"""Compile BR costume variants from user-provided indexed actor frames only.

Each output stays bound to the digest of its input. No game logic is exported.
"""
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFilter
from bno import cosmetics, motion, outfit, wardrobe

# Indigo, pine, plum and glacier, with an embroidered sash and pearl clasp.
STYLES = [
    ((25,31,61),(70,119,176),(223,175,91),(255,241,188)),
    ((12,43,53),(45,139,126),(184,54,73),(255,224,163)),
    ((58,19,48),(144,56,102),(68,168,170),(255,226,167)),
    ((21,41,84),(120,167,194),(51,80,127),(208,249,255)),
]


def tailor(data, style, density=1):
    im = wardrobe.picture(data)
    if im.mode!='P' or max(im.size)>600:
        return data
    rgba = im.convert('RGBA')
    alpha = rgba.getchannel('A')
    bounds = alpha.point(lambda v:255 if v>175 else 0).getbbox()
    if not bounds:
        return data
    l,t,r,b = bounds
    h,w = b-t,r-l
    if h<44 or w<15 or w>h*3:
        return data
    # Reserve the outer edge and the entire head. Never remap a global palette
    # index, which can be shared by skin, hair and the garment.
    interior = alpha.point(lambda v:255 if v==255 else 0).filter(ImageFilter.MinFilter(3))
    red,green,blue,_ = rgba.split()
    neutral = ImageChops.subtract(red,blue).point(lambda v:255 if v>16 else 0)
    warm = ImageChops.multiply(red.point(lambda v:255 if v>100 else 0),neutral)
    mask = ImageChops.subtract(interior,warm)
    light = rgba.convert('L')
    mask = ImageChops.multiply(mask,light.point(lambda v:255 if 20<=v<235 else 0))
    top,hem = t+int(.335*h),t+int(.76*h)
    mask.paste(0,(0,0,im.width,top))
    mask.paste(0,(0,hem,im.width,im.height))
    if mask.histogram()[255]<18:
        return data
    pal = im.getpalette()
    trans = im.info.get('transparency')
    free = [i for i,n in enumerate(im.histogram()) if not n and i!=trans and
            (not isinstance(trans,bytes) or i>=len(trans) or trans[i]==255)]
    if len(free)<4:
        return data
    a,m,s,g = free[:4]
    pal += [0]*max(0,(g+1)*3-len(pal))
    for idx,tone in zip((a,m,s,g),style):
        pal[3*idx:3*idx+3] = tone
    design = light.point(lambda v:a if v<82 else m)
    x0,_,x1,_ = mask.getbbox()
    x=(x0+x1)//2
    y=t+int(.52*h)
    unit=max(1,h//55)
    d=ImageDraw.Draw(design)
    if density:
        d.line([(x-4*unit,top),(x,y),(x+4*unit,top)],fill=s,width=unit)
        d.line([(l,hem-2*unit),(x,hem-4*unit),(r,hem-2*unit)],fill=g,width=1)
    d.polygon([(l,y-unit),(x,y-2*unit),(r,y-unit),(r,y+unit),(x,y+unit),(l,y+unit)],fill=s)
    d.polygon([(x,y-2*unit),(x+2*unit,y),(x,y+2*unit),(x-2*unit,y)],fill=g)
    d.point((x,y),fill=a)
    out = Image.frombytes('L',im.size,im.tobytes())
    out.paste(design,mask=mask)
    result = Image.frombytes('P',im.size,out.tobytes())
    result.putpalette(pal)
    if trans is not None:
        result.info['transparency']=trans
    encoded=wardrobe.encode(result)
    check=wardrobe.picture(encoded).convert('RGBA')
    if check.getchannel('A').tobytes()!=alpha.tobytes():
        raise ValueError('Opacidade alterada')
    return encoded


def refine(data, compact=False):
    """Grade indexed NPC art without fitting human garments to other silhouettes."""
    im=wardrobe.picture(data)
    if im.mode=='RGBA' and min(im.size)>=8:
        styled=im.convert('RGB').point([min(255,int(v*s)) for s in (.97,1.02,1.08) for v in range(256)])
        styled.putalpha(im.getchannel('A'))
        return wardrobe.encode(cosmetics.winter_media.reduce_rgb(styled,4 if compact else 2))
    if im.mode!='P' or min(im.size)<8:
        return data
    palette=im.getpalette()
    alpha=im.info.get('transparency')
    for i in range(len(palette)//3):
        a=alpha[i] if isinstance(alpha,bytes) and i<len(alpha) else (0 if i==alpha else 255)
        r,g,b=palette[i*3:i*3+3]
        if a<100 or max(r,g,b)<20:
            continue
        if r>160 and g<95 and b<85 and a<225:
            rgb=(r*2//3,g,b)
        elif max(r,g,b)-min(r,g,b)<55:
            rgb=(r*95//100,min(255,g+5),min(255,b+16))
        else:
            rgb=(r*98//100,g,min(255,b+7))
        palette[i*3:i*3+3]=rgb
    if compact:
        palette=[x&0xf0 for x in palette]
    im.putpalette(palette)
    revised=cosmetics.winter_media.recolor_palette(data,im)
    if compact:
        compressed=wardrobe.encode(wardrobe.picture(revised))
        if len(compressed)<len(revised):
            return compressed
    return revised


def compile_variant(raw,kind,key,folder):
    if kind not in cosmetics.ACTORS+cosmetics.EXTRA_ACTORS:
        return 'fora da seleção'
    digest=sha256(raw).hexdigest()
    path=folder/f'{kind}-{key}-{digest}.zip'
    if path.is_file() or (folder.parent/'Acabamento'/path.name).is_file():
        return 'existente'
    frames,actions=wardrobe.sprites(raw)
    style=STYLES[(int(key)//10)%len(STYLES)]
    if kind=='Luta':
        idle,charge=motion.charge_body_tags(raw,frames)
    else:
        idle,charge=set(actions.get('C_idle',[])),set()
    used=set(wardrobe.correspondence(actions,actions))
    human=key.startswith(('10','11','13')) and key!='11009321'
    for density in ((1,0,-1,-2) if human else (-1,-2)):
        if density<0:
            path=folder.parent/'Acabamento'/path.name
        edited={k:(tailor(data,style,density) if density>=0 else refine(data,density==-2)) if k in used else data for k,data in frames.items()}
        touched={k for k in frames if frames[k]!=edited[k]}
        if not touched or not (idle|charge)<=touched:
            if density>-2:
                continue
            return 'repouso ou preparo incompleto'
        try:
            output,count,_=wardrobe.paint(raw,0,(edited,actions),exact_only=True)
        except ValueError as e:
            if density>-2:
                continue
            raise e
        new,seq=wardrobe.sprites(output)
        if new!=edited or seq!=actions or not cosmetics.unchanged_logic(raw,output):
            return 'sequência divergente'
        outfit.check_body_bounds(raw,output,battle=kind=='Luta')
        path.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(path,'w',ZIP_DEFLATED) as z:
            z.writestr('acoes.json',json.dumps(actions))
            z.writestr('timeline.sha256',outfit.signature(raw))
            for k,data in edited.items():
                z.writestr(f'{k}.png',data)
        return 'compilado '+path.parent.name


if __name__=='__main__':
    import sys
    for archive in sys.argv[2:]:
        with ZipFile(archive) as z:
            for file in z.namelist():
                if not file.startswith('resources/'):
                    continue
                kind,key=cosmetics.classify(file[10:]) or ('','')
                if kind in cosmetics.ACTORS+cosmetics.EXTRA_ACTORS:
                    try:
                        status=compile_variant(z.read(file),kind,key,Path(sys.argv[1]))
                    except (ValueError,OSError,KeyError) as e:
                        status=str(e)
                    print(kind,key,status,flush=True)
