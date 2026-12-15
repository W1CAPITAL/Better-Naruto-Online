"""Match local art to the existing bitmap channels. No timeline edits."""
import re

from PIL import Image, ImageOps

from . import motion
from .wardrobe import sprites, picture, encode


def sequence(kind, action, n):
    # Pose numbers: stand, guard, stride, strike, rear, passing, seal, recoil.
    # Optional combo poses: transition, wind-up, kick and landing.
    # Two-pose NPCs supply a guard and a stride. Do not fake a hit reaction.
    if kind=='Ficha':
        return [0] if action=='C_idle' else []
    if kind=='Vila':
        if re.fullmatch('idle_[0-7]',action):
            return [4 if n>=8 and action[-1] in '345' else 0]
        if re.fullmatch('run_[0-7]',action):
            return [2,5] if n>=8 else ([2,1] if n>=4 else [1,0])
        return []
    if action=='C_idle':
        return [0,8,1,8,0] if n==12 else [0,1,0]
    if action.startswith('C_skillIdle'):
        return [1,6,1] if n>=8 else ([1,0] if n>=4 else [])
    if action.startswith(('C_run','C_entry','C_exeunt')):
        return [5,2,5] if n>=8 else ([1,2,1] if n>=4 else [0,1,0])
    if action.startswith(('A_','S_','SP_skill')) and n>=4:
        if n==12:
            if action.startswith(('S_','SP_skill')):
                return [1,6,9,3,11,8,1]
            combo=[1,9,2,3]
            if action.startswith(('A_2','A_3')):
                combo.extend([9,10])
            if action.startswith('A_3'):
                combo.extend([11,9,3])
            return combo+[11,8,1]
        return [1,6,2,3,1] if n>=8 else [1,2,3,1]
    if action.startswith(('D_land_stand','D_air_stand','D_air_land')) and n==12:
        return [11,9,8,1]
    if action.startswith('D_stand_behit') and n>=8:
        return [1,7,1]
    return []


def adapt(raw,slot,source):
    """Use only isolated, body-sized frames. Keep particles and shared FX intact."""
    poses,_ = source
    count = len(poses)
    if count not in (2,4,8,12) or sorted(poses)!=list(range(count)):
        raise ValueError('Folha de poses incompatível')
    frames,actions = sprites(raw)
    _,ids,clips = motion.timeline(raw)
    anchors = {k for name in ('D_HPSite','C_defaultAttackPoint','C_defaultDefencePoint')
               for k in actions.get(name,[])}
    isolated = {}
    for name,(_,layers) in clips.items():
        # Determine visibility per occurrence, not per clip. An isolated idle
        # bitmap may also be reused beneath a visual effect in another clip.
        end = -1
        ordered=sorted(layers)
        usable=set()
        for i,(start,stop,idx,*_) in enumerate(ordered):
            if start>=end and (i+1==len(ordered) or stop<=ordered[i+1][0]):
                usable.add(ids[idx])
            end=max(end,stop)
        isolated[name]=usable-anchors
    images = {}
    for idx,png in poses.items():
        im = picture(png).convert('RGBA')
        box = im.getbbox()
        if not box or min(im.size)<12 or max(im.size)>1024:
            raise ValueError('Desenho ausente ou incompatível')
        images[idx]=im.crop(box)
    changes={}
    for name in sorted(actions,key=lambda a:(a!='C_idle',a[0:2]!='C_',a)):
        if name not in clips:
            continue
        order=sequence(slot.kind,name,count)
        if not order:
            continue
        targets = [k for k in dict.fromkeys(actions[name]) if k in isolated[name]]
        if len(targets)==1:
            order = [order[len(order)//2] if name!='C_idle' else 0]
        elif len(targets)<len(order):
            if name.startswith(('A_','S_','SP_skill')) and count>=4:
                order = [1,3] if len(targets)==2 else [1,3,1]
            else:
                order = order[:len(targets)]
        flip = ('/right/' in slot.name or
                (slot.kind=='Vila' and name[-1] in '123'))
        for j,k in enumerate(targets):
            if k in changes:
                continue
            src=picture(frames[k]).convert('RGBA')
            box=src.getbbox()
            if not box:
                continue
            x,y,r,b=box
            w,h=r-x,b-y
            if min(w,h)<22 or w>h*2.8 or h>w*5:
                continue
            # Narrow flashes, trails and labels have very different bounds.
            if name.startswith(('A_','S_','SP_skill')) and (w>h*1.85 or h<48):
                continue
            if name.startswith('run_'):
                idx=order[j%len(order)]
            else:
                idx=order[round(j*(len(order)-1)/max(1,len(targets)-1))]
            art=images[idx]
            body=ImageOps.contain(ImageOps.mirror(art) if flip else art,(w,h),Image.Resampling.LANCZOS)
            out=Image.new('RGBA',src.size)
            out.paste(body,(x+(w-body.width)//2,b-body.height))
            changes[k]=encode(out,96)
    if not changes:
        raise ValueError('Sem poses individuais compatíveis')
    # Do not collapse an existing action into a single static bitmap.
    for keys in actions.values():
        if len(set(keys))>1 and len({changes.get(k,frames[k]) for k in keys})==1:
            for k in keys:
                changes.pop(k,None)
    if not changes:
        raise ValueError('A troca eliminaria o movimento')
    return motion.compose(raw,None,changes)


def portrait(raw,donor,border=None):
    size=picture(raw).size
    face=picture(donor).convert('RGBA')
    if size[0]>size[1]*1.5:
        out=ImageOps.pad(face,size,Image.Resampling.LANCZOS,centering=(.12,.5))
    else:
        out=ImageOps.fit(face,size,Image.Resampling.LANCZOS,centering=(.5,.08))
    if border:
        out=Image.alpha_composite(out,picture(border).convert('RGBA'))
    # Prefer detail in the face when the client gives us a small fixed slot.
    for scale in (1,.8,.65,.5):
        im=out
        if scale!=1:
            im=out.resize(tuple(max(1,round(v*scale)) for v in size),Image.Resampling.LANCZOS)
            im=im.resize(size,Image.Resampling.NEAREST)
        for colors in (128,64,40,24,16,12):
            pal=im.convert('RGB').quantize(colors=colors-1,method=Image.Quantize.MEDIANCUT,
                                         dither=Image.Dither.NONE)
            pal.paste(colors-1,mask=im.getchannel('A').point(lambda v:255 if v<110 else 0))
            pal.putpalette((pal.getpalette()+[0]*(3*colors))[:3*colors])
            pal.info['transparency']=colors-1
            try:
                return encode(pal,0,len(raw))
            except ValueError:
                pass
    raise ValueError('Sem espaço para o retrato')


def panel_actor(raw,pose):
    """Anchor the supplied bust to the original speaker's position."""
    base=picture(raw).convert('RGBA')
    box=base.getchannel('A').point(lambda a:255 if a>16 else 0).getbbox()
    if not box:
        raise ValueError('Painel sem personagem')
    x,y,r,b=box
    source=picture(pose).convert('RGBA')
    source=source.crop(source.getbbox())
    # Portrait slots generally end near the waist. Crop the drawing before
    # scaling uniformly. Never flatten a standing figure into a wide panel.
    h=min(source.height,max(round(.38*source.height),round(source.width*(b-y)/max(1,r-x))))
    bust=source.crop((0,0,source.width,h))
    fitted=ImageOps.contain(bust,(r-x,b-y),Image.Resampling.LANCZOS)
    layer=Image.new('RGBA',base.size)
    layer.paste(fitted,(x+(r-x-fitted.width)//2,b-fitted.height))
    return portrait(raw,encode(layer))
