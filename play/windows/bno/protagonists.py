"""Tailor local PT artwork on the original animation, without assigning another actor."""
from functools import lru_cache
from xml.etree import ElementTree
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from . import motion, outfit
from .wardrobe import encode, inflate, picture, sprites, tags

WIND = '10000301'
BLADE = '10000401'
STONE = '10000501'
ROBE = '13105204'
ACTORS = {WIND: WIND, BLADE: BLADE, ROBE: BLADE, STONE: STONE}
# Signatures from the PT SkillAction table. Shared moves (e.g. SP_skill6
# for two different earth skills) never get a skill-specific motif.
CASTS = {
    WIND: {'SP_skill_6':'petals', 'SP_skill_7':'spiral', 'SP_skill_14':'sand'},
    BLADE: {'SP_skill1':'circle', 'SP_skill2':'spark', 'SP_skill3':'armour',
            'SP_skill6':'seal', 'SP_skill8':'lance'},
    STONE: {'SP_skill_1_1':'stone', 'SP_skill2':'stone', 'SP_skill12':'light'},
}
SIGNS = {WIND: ('SP_skill_6','SP_skill_8'), BLADE: ('SP_skill1','SP_skill4_2'),
         STONE: ('SP_skill_1_1','SP_skill_3')}
PALETTES = {
    WIND: ('#510d30','#cc3159','#ffaf9c','#ffdf93'),
    BLADE: ('#070e26','#17466b','#35859a','#94efff'),
    STONE: ('#361d26','#934121','#f1a554','#fff2bb'),
}


@lru_cache(maxsize=3)
def ornament(hero):
    """Repeat a small embroidered motif inside each clothing panel."""
    tile = Image.new('L', (24,24))
    d = ImageDraw.Draw(tile)
    if hero == WIND:
        for cx,cy in ((6,6),(18,18)):
            for x,y in ((0,3),(0,-3),(3,0),(-3,0)):
                d.ellipse((cx+x-1,cy+y-1,cx+x+1,cy+y+1),fill=185)
            d.point((cx,cy),255)
        d.arc((-5,8,18,22),200,350,fill=110)
    elif hero == BLADE:
        for x in (-12,0,12):
            d.line([(x,0),(x+6,6),(x+2,12),(x+9,18),(x+6,24)],fill=94)
            d.line([(x+5,0),(x+11,6),(x+7,12),(x+14,18),(x+11,24)],fill=44)
    else:
        for x,y in ((6,6),(18,18)):
            d.polygon([(x-5,y),(x-2,y-5),(x+2,y-5),(x+5,y),
                       (x+2,y+5),(x-2,y+5)],outline=106)
            d.rectangle((x-1,y-1,x+1,y+1),fill=215)
    return tile


def fabric_mask(im, hero):
    r,g,b,alpha = im.split()
    light = im.convert('L')
    mul, sub, plus = ImageChops.multiply, ImageChops.subtract, ImageChops.lighter
    if hero == WIND:
        # Pink silk and sash. Ignore blond hair, warm skin and line art.
        cover = mul(sub(r,g).point(lambda v:255 if v>42 else 0),
                    sub(b,g).point(lambda v:255 if v>=4 else 0))
        # The lining is coral instead of pink in the airborne frames.
        lining = mul(sub(r,g).point(lambda v:255 if v>=89 else 0),
                     sub(g,b).point(lambda v:255 if 5<=v<=18 else 0))
        cover = plus(cover,lining)
        cover = mul(cover,sub(r,b).point(lambda v:255 if v>35 else 0))
    elif hero == BLADE:
        cover = mul(sub(b,r).point(lambda v:255 if v>=5 else 0),
                    light.point(lambda v:255 if 28<=v<=120 else 0))
    else:
        tunic = mul(light.point(lambda v:255 if 157<v<248 else 0),
                    sub(b,g).point(lambda v:255 if v>4 else 0))
        gauntlets = mul(light.point(lambda v:255 if 41<v<90 else 0),
                        ImageChops.difference(r,b).point(lambda v:255 if v<6 else 0))
        cover = plus(tunic,gauntlets)
    cover = mul(cover,alpha.point(lambda v:255 if v>216 else 0))
    # Avoid isolated colour noise and thin lines on faces or weapons.
    return mul(cover,cover.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)))


def tailor(im, hero):
    mask = fabric_mask(im,hero)
    box = mask.getbbox()
    if not box or mask.histogram()[255]<18:
        return im
    lo,mid,hi,trim = PALETTES[hero]
    dark = hero==BLADE
    dyes = ImageOps.colorize(im.convert('L'), lo,hi,mid, blackpoint=19,
                             midpoint=56 if dark else 123,whitepoint=129 if dark else 241)
    # Local origin follows the cloth, including when a stride changes the canvas size.
    x,y,x1,y1 = box
    pattern = Image.new('L',im.size)
    tile = ornament(hero)
    for j in range(y,y1,24):
        for i in range(x,x1,24):
            pattern.paste(tile,(i,j))
    inner = mask.filter(ImageFilter.MinFilter(3))
    border = ImageChops.subtract(mask,inner).point(lambda v:v*3//10)
    dyes.paste(trim,mask=ImageChops.lighter(border,ImageChops.multiply(inner,pattern)))
    rgb = im.convert('RGB')
    rgb.paste(dyes,mask=mask)
    rgb.putalpha(im.getchannel('A'))
    return rgb


def cues(raw, hero, ids, clips):
    """Only use body drawings exclusive to a confirmed technique near its own event."""
    if not all(k in clips for k in SIGNS[hero]):
        raise ValueError('As ações não correspondem ao protagonista BR')
    doc = next(ElementTree.fromstring(d[6:]) for t,_,_,d in tags(inflate(raw))
               if t==87 and d[6:].startswith(b'<actions '))
    owners = {}
    for name, (_,rows) in clips.items():
        for row in rows:
            if row[-1]>0:
                owners.setdefault(ids[row[2]],set()).add(name)
    chosen = {}
    for node in doc.findall('action'):
        name = node.get('name')
        mark = CASTS[hero].get(name)
        if not mark or name not in clips:
            continue
        events = [int(f.get('index','0')) for f in node.iter('frame')
                  if 'playSkillEffect' in f.get('event','').split(',')]
        if not events:
            continue
        for start,stop,num,*args in clips[name][1]:
            key = ids[num]
            if args[-1]<=0 or owners.get(key)!={name}:
                continue
            if any(start<=i+14 and stop>max(0,i-2) for i in events):
                chosen[key]=mark
    return chosen


def charge(im, mark):
    """Accents stay within the original bitmap bounds. Never draw the projectile here."""
    alpha=im.getchannel('A')
    box=alpha.getbbox()
    if not box:
        return im
    x,y,r,b=box
    w,h=r-x,b-y
    if min(w,h)<22:
        return im
    ink=Image.new('RGBA', im.size)
    d=ImageDraw.Draw(ink)
    cx,cy=x+w//2,y+h//2
    if mark in ('spark','lance','armour','circle','seal'):
        tint=(102,223,255)
    elif mark in ('petals','spiral'):
        tint=(134,250,215)
    else:
        tint=(255,196,100)
    rim=ImageChops.subtract(alpha,alpha.filter(ImageFilter.MinFilter(5)))
    if mark not in ('armour','light'):
        rim.paste(0,(0,0,im.width,y+h//4))
    if mark in ('armour','spark','lance'):
        for sign in (1,-1):
            pts=[(cx+sign*w*(3+i%3)//13, y+h*(4+i)//14) for i in range(9)]
            d.line(pts,fill=(*tint,165),width=2)
            d.line(pts,fill=(225,252,255,220))
    elif mark in ('circle','spiral','seal'):
        d.arc((x,cy-h//6,r-1,cy+h//5),-22,150,fill=(*tint,210),width=2)
        d.arc((x+4,cy-h//6+4,r-5,cy+h//5),8,132,fill=(242,255,255,202))
    elif mark in ('sand','petals','stone'):
        for i in range(8):
            a=x+(i*29+7)%w
            v=cy+(i*13)%max(1,h//3)
            d.polygon([(a-2,v),(a,v-4),(a+2,v),(a,v+2)],fill=(*tint,203))
    rgb=im.convert('RGB')
    # Keep accents inside the original opaque bitmap. Never recolor the outer rim:
    # this prevents the recurring yellow/red/colored halo around the actor.
    rgb.paste(ink.convert('RGB'),mask=ImageChops.multiply(alpha,ink.getchannel('A')))
    rgb.putalpha(alpha)
    return rgb


def prepare(raw, kind, key):
    hero = ACTORS[key]
    frames, actions = sprites(raw)
    _,ids,clips = motion.timeline(raw)
    marks = cues(raw,hero,ids,clips) if kind=='Luta' else {}
    if kind=='Vila' and not any(k.startswith(('idle_', 'run_')) for k in clips):
        raise ValueError('Ações de vila ausentes')
    if kind=='Ficha' and 'C_idle' not in clips:
        raise ValueError('Ficha sem pose')
    used = {ids[row[2]] for name, (_,layers) in clips.items()
            if name not in ('D_HPSite','C_defaultAttackPoint','C_defaultDefencePoint')
            for row in layers if row[-1]>0}
    out = frames.copy()
    pixels=0
    for k in used:
        im = picture(frames[k]).convert('RGBA')
        pixels+=im.width*im.height
        if pixels>32000000:
            raise ValueError('Modelo acima do limite de pixels')
        if min(im.size)<18 or not im.getbbox():
            continue
        updated=tailor(im,hero)
        if k in marks:
            updated=charge(updated,marks[k])
        if updated is not im:
            out[k]=encode(updated,96)
    if out==frames:
        raise ValueError('Nenhum painel de tecido compatível')
    return out,actions


def render(raw, kind, key):
    source=prepare(raw,kind,key)
    return outfit.full_swap(raw,source)
