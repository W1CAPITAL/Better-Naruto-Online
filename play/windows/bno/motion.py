"""Bitmap-only motion projects. Never load ActionScript or import a timeline."""
from hashlib import sha256
import json
import math
import re
import zipfile
from xml.etree import ElementTree
from PIL import Image, ImageOps, ImageChops, ImageFilter
from .wardrobe import inflate, tags, sprites, picture, encode, LIMIT, PNG, paint


def timeline(raw,*,bounds_only=False):
    """Map MME public asset numbers to internal SWF bitmap tags and frame intervals."""
    frames, actions = sprites(raw)
    ids, clips = {}, {}
    doc = None
    for kind, _, _, data in tags(inflate(raw)):
        if kind == 76:
            i = 2
            for _ in range(int.from_bytes(data[:2], 'little')):
                end = data.index(0, i+2)
                key = int.from_bytes(data[i:i+2], 'little')
                name = data[i+2:end]
                if key in frames and re.fullmatch(rb'Asset_[0-9]{1,8}', name):
                    ids[int(name[6:])] = key
                i = end+1
        elif kind == 87 and data[6:].startswith(b'<actions '):
            doc = ElementTree.fromstring(data[6:])
    if doc is None or not ids:
        raise ValueError('Não há sequência numérica MME')
    def num(e, attr, default=0):
        n = float(e.get(attr, default))
        # Some BR scenery exports have a NaN rotation on spark layers. The
        # silhouette check only reads membership, scale and visibility. Do not
        # change the file or accept NaN for rendering, positions or scales.
        if bounds_only and attr=='rotation' and math.isnan(n):
            return 0.
        if not math.isfinite(n) or abs(n)>100000:
            raise ValueError('Coordenada fora do limite')
        return n
    anchors = {int(e.get('id')): (num(e,'x'),num(e,'y')) for e in doc.findall('asset')
               if e.get('id','').isdigit()}
    fps = min(120,max(1,num(doc,'frameRate',24)))
    for a in doc.findall('action'):
        name = a.get('name','')
        if name not in actions:
            continue
        length, layers = 0, []
        for layer in a.findall('layer'):
            for f in layer.findall('frame'):
                start = int(num(f,'index'))
                stop = start+max(1,int(num(f,'length',1)))
                length = max(length,stop)
                for el in f.findall('element'):
                    # External layers (e.g. the shadow) reuse asset 0 without
                    # referencing the actor's internal bitmap of the same name.
                    if el.get('extname') or not el.get('assetId','').isdigit():
                        continue
                    idx = int(el.get('assetId'))
                    if idx not in ids:
                        continue
                    ax,ay = anchors.get(idx,(0,0))
                    layers.append([start,stop,idx,num(el,'x'),num(el,'y'),ax,ay,
                                   num(el,'scaleX',1),num(el,'scaleY',1),
                                   num(el,'rotation'),num(el,'alpha',1)])
        if layers and 0<length<=100000:
            clips[name] = [length,layers]
    if not clips:
        raise ValueError('Nenhuma ação com imagens')
    return fps, ids, clips


def export_project(path, raw):
    frames, _ = sprites(raw)
    fps, ids, clips = timeline(raw)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('poses.json', json.dumps(dict(fps=fps, clips=clips, modelo=sha256(raw).hexdigest()),
                                            ensure_ascii=False, separators=(',',':')))
        for idx,key in sorted(ids.items()):
            z.writestr(str(idx)+'.png',frames[key])


def read_project(path, raw):
    """An exported ZIP may have fewer PNGs. Only the same base accepts the edits."""
    frames, actions = sprites(raw)
    _, ids, _ = timeline(raw)
    changed = {}
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        if len(entries)>2049 or sum(e.file_size for e in entries)>LIMIT:
            raise ValueError('Projeto acima do limite de 32 MiB')
        if len(entries)!=len(set(z.namelist())) or 'poses.json' not in z.namelist():
            raise ValueError('Mantenha poses.json e os PNGs sem duplicatas')
        info = json.loads(z.read('poses.json'))
        if not isinstance(info,dict) or info.get('modelo')!=sha256(raw).hexdigest():
            raise ValueError('Modelo ou versão diferente do arquivo exportado')
        for e in entries:
            if e.filename=='poses.json':
                continue
            if not re.fullmatch(r'(0|[1-9][0-9]{0,7})\.png',e.filename):
                raise ValueError('O projeto aceita apenas PNGs numerados e poses.json')
            key = ids.get(int(e.filename[:-4]))
            if key is None:
                raise ValueError('Número de imagem desconhecido')
            data = z.read(e)
            if data==frames[key]:
                continue
            if not data.startswith(PNG):
                raise ValueError('Use somente PNG')
            original = picture(frames[key]).convert('RGBA')
            img = picture(data).convert('RGBA')
            if img.size!=original.size or not img.getbbox() or min(img.size)<8:
                raise ValueError('Dimensões ou transparência inválidas em '+e.filename)
            if img.tobytes()!=original.tobytes():
                changed[key] = encode(img)
    if not changed:
        raise ValueError('Nenhuma imagem mudou')
    return changed


def transplant(raw, name, sequence):
    frames, _ = sprites(raw)
    _,ids,clips = timeline(raw)
    if name not in clips:
        raise ValueError("Ação sem quadros internos")
    last = -1
    for start,end,*_ in sorted(clips[name][1]):
        if start<last:
            raise ValueError('Ação com camadas simultâneas. Edite os PNGs por número.')
        last = end
    targets = list(dict.fromkeys(ids[layer[2]] for layer in clips[name][1]))
    # Each distinct destination tag is updated once, including held poses.
    if not targets or not sequence:
        raise ValueError('Sequência vazia')
    out = {}
    for i,k in enumerate(targets):
        original = picture(frames[k])
        if min(original.size)<8:
            raise ValueError('Esta ação usa pontos auxiliares')
        index = round(i*(len(sequence)-1)/max(1,len(targets)-1))
        im = picture(sequence[index]).convert('RGBA')
        if not im.getbbox():
            raise ValueError('Pose vazia')
        result = ImageOps.pad(im, original.size, Image.Resampling.LANCZOS,
                              color=(0,0,0,0), centering=(.5,1))
        out[k] = encode(result,96)
    return out


def validate_effect_edits(actions, name, updates):
    """Do not silently edit another effect action through shared bitmap tags."""
    if name not in actions or not updates or not set(updates) <= set(actions[name]):
        raise ValueError('Os quadros devem pertencer à ação do efeito selecionada')
    if any(other != name and not set(updates).isdisjoint(keys)
           for other, keys in actions.items()):
        raise ValueError('Quadros compartilhados com outra ação; use um pacote validado por ID')


def effect_transplant(raw, name, sequence):
    _, actions = sprites(raw)
    if len(sequence) > 1 and len(set(actions.get(name, []))) < 2:
        raise ValueError('O efeito não tem quadros distintos para preservar o movimento')
    changes = transplant(raw, name, sequence)
    validate_effect_edits(actions, name, changes)
    return changes


def compose(raw, source, changes):
    """Overlay edited tags only after resolving the theme for this same model."""
    frames, actions = sprites(raw)
    if source:
        base, order = source
        if order!=actions or base.keys()!=frames.keys():
            raise ValueError('O traje usa outra versão deste modelo')
    else:
        base = frames
    if not changes.keys()<=frames.keys():
        raise ValueError('Pose fora do modelo')
    signatures = {}
    def visual(data):
        if data not in signatures:
            im = picture(data).convert('RGBA')
            signatures[data] = (im.size,sha256(im.convert('RGBa').tobytes()).digest())
        return signatures[data]
    def check(pics):
        for seq in actions.values():
            if len(set(seq))<2 or changes.keys().isdisjoint(seq):
                continue
            if len({visual(pics[k]) for k in seq})==1 and len({visual(frames[k]) for k in seq})>1:
                raise ValueError('A troca congelaria uma ação')
    combined = {**base, **changes}
    check(combined)
    data, count, n = paint(raw,0,(combined,actions))
    out, actual = sprites(data)
    check(out)
    if actions!=actual or any(out[k]==frames[k] and changes[k]!=frames[k] for k in changes):
        raise ValueError('Alguma pose não foi aplicada')
    return data,count,n


def charge_body_tags(raw, frames):
    """Find visible body-sized tags used when standing and preparing a jutsu."""
    _, ids, clips = timeline(raw)
    def visible(rows):
        return {ids[row[2]] for row in rows if row[-1]>0 and row[7]!=0 and row[8]!=0}

    idle = visible(clips.get('C_idle',(0,()))[1])
    charge = set()
    for name, (_, rows) in clips.items():
        if name=='C_skillIdle' or name.startswith('C_skillIdle_'):
            charge.update(visible(rows))
    sizes = {}
    for key in idle | charge:
        alpha = picture(frames[key]).convert('RGBA').getchannel('A')
        box = alpha.getbbox()
        if box:
            width,height = box[2]-box[0],box[3]-box[1]
            # A long curved stroke can have the height of a body while
            # covering only a fraction of its own bounding box.
            if sum(alpha.histogram()[96:])*8>=width*height:
                sizes[key]=(width,height)
    standing = [sizes[key] for key in idle & sizes.keys()]
    reference = max(standing,key=lambda size:size[1],default=(0,0))
    width,height = reference
    if height<32:
        return set(),set()

    def body(keys):
        return {key for key in keys & sizes.keys()
                if 10<=sizes[key][0]<=2.5*width and .6*height<=sizes[key][1]<=1.4*height}
    return body(idle),body(charge)



def embroidery(raw, swatch, *, battle=False):
    """Apply a woven motif within opaque clothing areas on additional local models."""
    frames, actions = sprites(raw)
    out = frames.copy()
    tile = picture(swatch).convert('RGB')
    touched = False
    charge = charge_body_tags(raw,frames)[1] if battle else set()
    for k, data in frames.items():
        im = picture(data).convert('RGBA')
        w,h = im.size
        if (k not in charge and (h<48 or w<22)) or max(w,h)>600:
            continue
        r,g,b,a = im.split()
        # Exclude face, warm skin, blown highlights, outlines and transparent pixels.
        mask = a.point(lambda v: 255 if v>230 else 0)
        skin = ImageChops.subtract(r,b).point(lambda v: 255 if v>12 else 0)
        skin = ImageChops.multiply(skin,r.point(lambda v: 255 if v>100 else 0))
        mask = ImageChops.subtract(mask,skin)
        mask = ImageChops.multiply(mask,im.convert('L').point(lambda v:255 if 26<v<210 else 0))
        mask.paste(0,(0,0,w,h*30//100))
        mask.paste(0,(0,h*86//100,w,h))
        mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
        if mask.histogram()[255]<40:
            if k not in charge:
                continue
            # A raised arm can place the cloth outside the standing mask.
            # Paint only the opaque interior of this confirmed body bitmap.
            box = a.getbbox()
            if not box:
                continue
            x0,y0,x1,y1 = box
            panel = Image.new('L',im.size)
            panel.paste(255,(x0+(x1-x0)//5,y0+(y1-y0)*2//5,
                             x1-(x1-x0)//5,y1-(y1-y0)//6))
            inset = a.point(lambda v:255 if v>235 else 0).filter(ImageFilter.MinFilter(5))
            mask = ImageChops.multiply(panel,ImageChops.subtract(inset,skin))
            if mask.histogram()[255]<24:
                continue
        if battle:
            # Keep highlights inside the garment instead of tracing a glowing
            # border along the outside of the silhouette or a particle.
            interior = a.point(lambda v:255 if v==255 else 0).filter(ImageFilter.MinFilter(3))
            mask = ImageChops.multiply(mask,interior)
            if not mask.getbbox():
                continue
        ribbon = ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(3)))
        rgb = im.convert('RGB')
        silk = ImageOps.fit(tile, im.size, Image.Resampling.BILINEAR)
        silk = ImageChops.multiply(silk,im.convert('L').point(lambda v:min(255,v+113)).convert('RGB'))
        rgb.paste(Image.blend(rgb,silk,.72),mask=mask)
        if not battle:
            rgb.paste((221,181,109),mask=ribbon.point(lambda v:v//2))
        rgb.putalpha(a)
        out[k] = encode(rgb,64)
        touched = True
    return (out,actions) if touched else None
