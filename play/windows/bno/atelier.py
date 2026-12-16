"""Retain the actual BR pose artwork, palette transparency and timing."""
from PIL import Image, ImageChops, ImageFilter
from . import wardrobe as w, winter_media, motion, outfit

def frost(data,step,*,fixed=False):
    """Cool lighting for scenery, single poses and effects without clothing."""
    image=w.picture(data)
    if min(image.size)<8 or not image.convert("RGBA").getbbox():
        return data
    curves=[[max(0,min(255,round(v + shift*4*(v/255)*(1-v/255)))) for v in range(256)]
            for shift in (-24,4,33)]
    if image.mode=="P":
        image.putpalette([curves[i%3][v] for i,v in enumerate(image.getpalette())])
        result=winter_media.recolor_palette(data,image)
        return compact(result,step) if step else result
    if image.mode=="RGBA":
        rgb=image.convert("RGB").point(sum(curves,[]))
        rgb.putalpha(image.getchannel("A"))
        return w.encode(winter_media.reduce_rgb(rgb,step.bit_length()-1) if step else rgb,
                        size=len(data) if fixed else 0)
    return data


def dye(data, key, trim, texture=None):
    im=w.picture(data)
    if min(im.size)<8:
        return data
    if key.isdigit() and len(key)==5:
        return frost(data,0,fixed=True)
    if im.mode!='P':
        return data
    rgba=im.convert('RGBA')
    alpha=rgba.getchannel('A')
    box=alpha.getbbox()
    if not box or box[3]-box[1]<23:
        return data
    creature=key.startswith('19')

    pal=im.getpalette()
    used=im.histogram()
    trans=im.info.get('transparency')
    def opacity(i):
        if isinstance(trans,bytes) and i<len(trans):
            return trans[i]
        return 0 if i==trans else 255
    cloth=[]
    edited=pal[:]
    for i in range(len(pal)//3):
        if not used[i] or not opacity(i):
            continue
        r,g,b=pal[3*i:3*i+3]
        lum=(54*r+183*g+19*b)//256
        # Colour native battle poses consistently, without replacing silhouettes.
        if key.startswith('110001') and r>g+28 and g>b+15 and b<80 and lum>45:
            cloth.append(i)
            edited[3*i:3*i+3]=[min(255,round(1.54*lum)),min(244,round(1.24*lum)),round(.34*lum)]
            continue
        if key.startswith('110016') and g>=r and g>b+3 and 30<lum<173:
            cloth.append(i)
            edited[3*i:3*i+3]=[round(.68*lum),round(.78*lum),round(.77*lum)]
            continue
        # Avoid warm skin, highlights, and line art. Saturated reds are cloth.
        skin=r>94 and r>=g>=b-12 and g*2>r and r-b>9 and b>47
        if lum<13 or lum>225 or (skin and not creature):
            continue
        if not creature and (lum>140 or (r<b and b-r>18 and lum>95)):
            continue
        cloth.append(i)
        # Midnight-blue cloth and icy highlights. Keep warm accents, faces,
        # line work, the alpha table and the brightness order of the folds.
        cold=(lum*.58,lum*.98+3,lum*1.32+11)
        mix=.38 if r>g+36 else .70
        edited[3*i:3*i+3]=[min(255,round(v*(1.-mix)+t*mix))
                           for v,t in zip((r,g,b),cold)]
    if not cloth:
        return data
    im.putpalette(edited)
    if trim and not creature:
        # Follow narrow folds inside solid cloth. No band across empty space,
        # fingers, or the outside of the sprite, even in a horizontal run.
        free=[i for i,n in enumerate(used) if not n and opacity(i)==255]
        if free:
            mask=Image.frombytes('L',im.size,im.tobytes()).point([255 if i in cloth else 0 for i in range(256)])
            inside=ImageChops.multiply(mask,alpha.point(lambda v:255 if v==255 else 0)).filter(ImageFilter.MinFilter(3))
            seam=ImageChops.subtract(inside,ImageChops.offset(inside,0,-1))
            height=box[3]-box[1]
            seam.paste(0,(0,0,im.width,box[1]+height*2//5))
            seam.paste(0,(0,box[1]+height*4//5,im.width,im.height))
            if seam.getbbox():
                j=free[0]
                edited.extend([0]*max(0,3*j+3-len(edited)))
                if texture:
                    # Follow the highlights from the supplied embroidery.
                    pattern=texture.resize(im.size,Image.Resampling.BILINEAR)
                    seam=ImageChops.multiply(seam,pattern.point(lambda p:255 if p>105 else 0))
                base=max(cloth,key=lambda i:used[i])
                edited[3*j:3*j+3]=[v+(250-v)//3 for v in pal[3*base:3*base+3]]
                im.putpalette(edited)
                im.paste(j,mask=seam)
                if trans is not None:
                    im.info['transparency']=trans
                return w.encode(im)
    return winter_media.recolor_palette(data,im)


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


def render(raw,key,kind,template=None,*,fabric=None):
    texture=None
    if fabric:
        with Image.open(fabric,formats=('PNG',)) as source:
            texture=source.convert('L').resize((96,96))
    frames,actions=w.sprites(raw)
    src=frames
    if template:
        src,seq=template
        if actions!=seq or frames.keys()!=src.keys():
            raise ValueError('Sequência diferente da base do figurino')
    ids=set(w.correspondence(actions,actions))
    if kind=='Luta':
        idle,charge=motion.charge_body_tags(raw,frames)
        ids.update(idle|charge)
    if not any(w.picture(frames[i]).convert('RGBA').getbbox() for i in ids):
        return None
    attempts=[(True,0,False),(True,8,False),(False,16,False),(False,32,False)]
    if not template and kind in ('Vila','Missão'):
        attempts.extend((False,step,True) for step in (0,4,8,16,32))
    for trim,step,ambient in attempts:
        try:
            out=frames.copy()
            for i in ids:
                if ambient:
                    new=frost(src[i],step)
                else:
                    new=dye(src[i],key,trim,texture)
                    if step and new!=src[i]:
                        new=compact(new,step)
                if new==src[i]:
                    continue
                a=w.picture(src[i]).convert('RGBA').getchannel('A')
                b=w.picture(new).convert('RGBA').getchannel('A')
                if a.size!=b.size or a.tobytes()!=b.tobytes() or w.picture(frames[i]).size!=a.size:
                    raise ValueError('Máscara da pose mudou')
                out[i]=new
            if frames==out:
                raise ValueError('Sem tecido visível nas poses')
            result=w.paint(raw,0,(out,actions),exact_only=True)
            if w.sprites(result[0])!=(out,actions):
                raise ValueError('Aplicação incompleta de poses')
            if kind=='Vila' and any(a.startswith(('run_','idle_')) for a in actions):
                outfit.check_walk(frames,actions,out)
            outfit.check_body_bounds(raw,result[0],battle=kind=='Luta')
            return result
        except ValueError:
            if (trim,step,ambient)==attempts[-1]:
                raise
