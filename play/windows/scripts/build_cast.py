"""Fit supplied actor drawings to the bitmap slots of a supplied BR capture."""
import json
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageOps
from bno import cosmetics as fx, festival, motion, wardrobe as w, outfit


def visible(im):
    return im.getchannel('A').point(lambda a:255 if a>16 else 0).getbbox()


def indexed(im,colors):
    rgb=im.convert('RGB')
    mask=im.getchannel('A').point(lambda v:255 if v<115 else 0)
    rgb.paste((0,0,0),mask=mask)
    pal=rgb.quantize(colors-1,dither=Image.Dither.NONE)
    pal.paste(colors-1,mask=mask)
    pal.putpalette((pal.getpalette()+[0]*(3*colors))[:3*colors])
    pal.info['transparency']=colors-1
    return w.encode(pal)


def assemble(raw,kind,name,cast):
    frames,actions=w.sprites(raw)
    _,ids,clips=motion.timeline(raw)
    poses={}
    for i,src in cast.items():
        im=w.picture(src).convert('RGBA')
        poses[i]=im.crop(visible(im))
    idle,charge=motion.charge_body_tags(raw,frames) if kind=='Luta' else (set(),set())
    anchors={k for a in ('D_HPSite','C_defaultAttackPoint','C_defaultDefencePoint') for k in actions.get(a,[])}
    targets={}
    for action in sorted(clips,key=lambda a:(a!='C_idle',not a.startswith('C_skillIdle'),a)):
        rows=clips[action][1]
        seq=festival.sequence(kind,action,len(poses))
        if not seq and action.startswith('D_'):
            seq=[7,1] if len(poses)>=8 else [1,0]
        if not seq:
            continue
        keys=list(dict.fromkeys(ids[row[2]] for row in rows if row[-1]>0 and row[7] and row[8]))
        for j,k in enumerate(keys):
            if k in targets or (k in anchors and k not in idle|charge):
                continue
            ref=w.picture(frames[k]).convert('RGBA')
            box=visible(ref)
            if not box:
                continue
            l,t,r,b=box
            width,height=r-l,b-t
            if height<24 or width<10 or width>height*3 or width*5<height:
                continue
            if kind=='Luta' and k not in idle|charge and height<46:
                continue
            occupied=sum(v*n for v,n in enumerate(ref.getchannel('A').histogram()))/255
            if occupied*8<width*height:
                continue
            pref=seq[round(j*(len(seq)-1)/max(1,len(keys)-1))]
            flip='/right/' in name or (kind=='Vila' and action[-1] in '123')
            order=sorted(poses,key=lambda i:(i!=pref,i not in seq,abs(poses[i].width/poses[i].height-width/height),i))
            for i in order:
                src=poses[i]
                ratio=src.width*height/(src.height*width)
                if not .63<=ratio<=1.24:
                    continue
                body=ImageOps.contain(src,(width,height),Image.Resampling.LANCZOS)
                n=sum(body.getchannel('A').histogram()[115:])
                if not .64*occupied<=n<=1.56*occupied or body.height<height*.82:
                    continue
                out=Image.new('RGBA',ref.size)
                out.paste(ImageOps.mirror(body) if flip else body,(l+(width-body.width)//2,b-body.height))
                targets[k]=out
                break
    if not targets or not (idle|charge)<=targets.keys():
        raise ValueError(f'faltam {len((idle|charge)-targets.keys())} poses de repouso/preparo')
    for colors in (32,20,14,8,6):
        edited={**frames,**{k:indexed(im,colors) for k,im in targets.items()}}
        try:
            result,count,_=w.paint(raw,0,(edited,actions),exact_only=True)
            after,seq=w.sprites(result)
            if after!=edited or actions!=seq or not fx.unchanged_logic(raw,result):
                raise ValueError('movimento divergente')
            outfit.check_body_bounds(raw,result,battle=kind=='Luta')
            return edited,actions,count
        except ValueError as err:
            reason=str(err)
    raise ValueError(reason)


def build(art,archives):
    pack=fx.Pack(art)
    folder=pack.winter/'Elenco'
    folder.mkdir(exist_ok=True)
    done=set()
    for archive in archives:
        with ZipFile(archive) as z:
            for file in z.namelist():
                kind,key=fx.classify(file[10:]) or ('','')
                if kind not in fx.ACTORS or key not in pack.cast:
                    continue
                raw=z.read(file)
                dest=folder/f'{kind}-{key}-{sha256(raw).hexdigest()}.zip'
                if dest in done or dest.is_file():
                    continue
                done.add(dest)
                try:
                    frames,actions,count=assemble(raw,kind,file,fx.model(pack.cast[key])[0])
                    with ZipFile(dest,'w',ZIP_DEFLATED) as target:
                        target.writestr('acoes.json',json.dumps(actions))
                        target.writestr('timeline.sha256',outfit.signature(raw))
                        for k,data in frames.items():
                            target.writestr(f'{k}.png',data)
                    print(kind,key,count,len(frames),flush=True)
                except ValueError as err:
                    print(kind,key,err,flush=True)


if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2:])
