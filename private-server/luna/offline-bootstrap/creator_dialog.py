"""Visual creator. The UI receives local image paths and public catalog data only."""
from pathlib import Path
import json
import subprocess
from functools import lru_cache
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from tempfile import NamedTemporaryFile

from login_window import FRAMEWORK, ROOT
from world_data import xml_file


def creator_keys(catalog, clothes):
    keys = set()
    for rows in catalog.values():
        for skill in rows.values():
            keys.add(f"/assets/skill/40/{skill['icon_id']}.png")
            keys.add(f"/assets/battle/role/head_110_100/{skill['role']}.png")
    for row in clothes:
        keys.update(f'/assets/fashion/{c.text}.png' for c in row.findall('swfname')
                    if c.text and c.text.isdecimal())
    return keys


def image_paths(resources, keys, cache=None):
    # WPF needs real files. Extract only the requested images, keeping the
    # original CDN cache intact and invalidating old art when its CRC changes.
    from bno_media import Media, PNG
    from zipfile import BadZipFile
    import zlib
    cache = cache or ROOT/'creator-images'
    cache.mkdir(exist_ok=True)
    paths = {}
    missing = set(keys)
    try:
        with closing(Media()) as media:
            for key in sorted(keys):
                info = media.archive.NameToInfo.get(key)
                if not info or not key.endswith('.png'):
                    continue
                path = cache/f'{info.CRC:08x}-{Path(key).name}'
                if not (path.is_file() and path.stat().st_size==info.file_size
                        and zlib.crc32(path.read_bytes())==info.CRC):
                    raw = media.asset(key)
                    if not raw or not raw.startswith(PNG):
                        continue
                    with NamedTemporaryFile(dir=cache,delete=False) as tmp:
                        tmp.write(raw)
                    partial = Path(tmp.name)
                    try:
                        partial.replace(path)
                    finally:
                        partial.unlink(missing_ok=True)
                paths[key] = str(path)
                missing.remove(key)
    except (BadZipFile,OSError) as error:
        print('[creator] biblioteca local:',type(error).__name__,flush=True)

    pending = []
    for key in sorted(missing):
        path = resources.get(key)
        if path and path.is_file() and path.stat().st_size:
            paths[key] = str(path)
        elif path and hasattr(resources,'fetch'):
            pending.append(key)
    if pending:
        from threading import Event
        unavailable = Event()
        def resolve(key):
            if not unavailable.is_set():
                try:
                    path = resources.fetch(key)
                    if path and path.is_file():
                        return key,str(path)
                except (OSError,ValueError) as exc:
                    if isinstance(exc,OSError) or not str(exc).startswith(('HTTP 404:', 'HTTP 403:')):
                        unavailable.set()
            return key,''
        with ThreadPoolExecutor(max_workers=5) as pool:
            paths.update(pool.map(resolve,pending))
    return paths


def warm_images():
    from types import SimpleNamespace
    import clan
    from world_data import installed_resources
    resources = installed_resources()
    world = SimpleNamespace(asset=lambda key:resources['/'+key])
    catalog = clan.options(SimpleNamespace(world_data=lambda:world))
    keys = creator_keys(catalog, xml_file(world.asset('config/tabard/FashionConfigCFG.xml')))
    paths = image_paths(resources,keys)
    print(f'Imagens do criador: {sum(bool(p) for p in paths.values())}/{len(keys)}',flush=True)


def model(game):
    import clan
    from run import load_resources
    name,category,_=game.character()
    state=game.world()
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    world=game.world_data()
    resources=world.resources or load_resources()
    catalog=clan.options(game)
    wardrobe=xml_file(world.asset('config/tabard/FashionConfigCFG.xml')) if state.get('wardrobe_all') else []
    keys=creator_keys(catalog,wardrobe)
    roster=game.roster()
    team=game.formation(state,roster)
    for seq in team['keys']:
        row=next(r for r in roster if r[0]==seq)
        keys.add(f'/assets/battle/role/head_110_100/{game.effective_role(row,state)}.png')
    for role in clan.MAIN_IDS:
        keys.add(f'/assets/battle/role/head_110_100/{role}.png')
        keys.add(f'/assets/user/ninja/ninjaBigImg/trim/{role}.png')
    images=image_paths(resources,keys)
    def asset(path):
        if images.get(path):
            return images[path]
        local=resources.get(path)
        return str(local) if local and local.is_file() else ''
    def head(role):
        return asset(f'/assets/battle/role/head_110_100/{role}.png') or asset(f'/assets/battle/role/head_45_45/{role}.png')
    from collections import Counter
    from native_fight import TRIGGERED_PASSIVES
    versions=Counter()
    def card(skill):
        key=(skill['role'],skill['kind'],skill['family'])
        versions[key]+=1
        version=('V'+str(versions[key])+'  ·  ') if versions[key]>1 else ('◆  ' if skill['variant'] else '')
        icon=asset(f"/assets/skill/40/{skill['icon_id']}.png")
        effect={
            'normal':'Ataque comum escolhido',
            'special':f"{skill['cost']} chakra  ·  Recarga de {skill['cd']} rodada(s)  ·  Entrada em {skill['entry']}",
            'chase':'Ativa quando o alvo recebe o estado compatível',
            'passive':'Efeito ativo em combate' if skill['id'] in TRIGGERED_PASSIVES else 'Bônus parcial de 10% dos atributos básicos do ninja de origem'
        }[skill['kind']]
        return dict(skill,version=version,icon=icon,face=head(skill['role']),effect='Luna   /   '+effect)
    faces=[dict(id=i,title=game.ninja_definition(role)['title'].strip('[]'),
                gender='Feminino' if i in (1,3) else 'Masculino',icon=head(role),
                portrait=asset(f'/assets/user/ninja/ninjaBigImg/trim/{role}.png')
                    or asset(f'/assets/user/ninja/ninjaBigImg/{role}.png'))
           for i,role in enumerate(clan.MAIN_IDS,1)]
    clothes=[]
    for row in wardrobe:
        icons=[asset(f'/assets/fashion/{c.text}.png') for c in row.findall('swfname') if c.text and c.text.isdecimal()]
        if len(icons)>=5:
            clothes.append(dict(id=int(row.findtext('id')),title=row.findtext('name'),icons=icons))
    current=state.get('main_builds',{}).get(str(clan.MAIN_IDS[category-1]))
    if current:
        restored=clan.validate(game,current,restore=True)
        current=dict(clan=current['clan'],skills=[s['id'] if s else 0 for s in restored])
    import equipment,market
    members=[]
    for seq in team['keys']:
        row=next(r for r in roster if r[0]==seq)
        role=game.effective_role(row,state)
        ids=[0]*5
        for i,_,uid in equipment.equipped_items(state,seq):
            ids[i]=uid
        members.append(dict(seq=seq,name=name if not seq else game.ninja_definition(role)['name'],
                            ids=ids,icon=head(role)))
    pets=[dict(id=0,title='Nenhuma',special=True)]
    for sid in state.get('summons',{}):
        r=game.supplies.table('SummonMonster').get(int(sid))
        if r is not None:
            pets.append(dict(id=int(sid),title=r.findtext('name'),special=bool(r.findtext('majorKathaSkill'))))
    equipped=state.get('talents',{}).get(str(clan.MAIN_IDS[category-1]),{}).get('pets',[0,0])
    selected=state.get('current_look',0) if state.get('show_look',True) else 0
    import avatars
    active,profiles=avatars.profiles(state,str(clan.MAIN_IDS[category-1]),category)
    for variant,profile in profiles.items():
        build=profile['build']
        if build:
            profile['build']=dict(clan=build['clan'],skills=[s['id'] if s else 0
                                      for s in clan.validate(game,build,restore=True)])
        if variant!=avatars.ZERO and profile['look'] and not any(c['id']==profile['look'] for c in clothes):
            profile['look']=0
    return dict(active=active,profiles=profiles,zero=str(ROOT/'ZeroFour.png'),category=category,members=members,grades=state.get('gear_levels',{}),stones=state.get('inlays',{}),
            swimsuit=str(ROOT/'ZeroOnsen.png'),resort=str(ROOT/'ZeroResort.png'),zeroClothes=[dict(id=i,title=v[0],column=-1 if i==avatars.ONSEN else n) for n,(i,v) in enumerate(avatars.RESORT.items())],
            donors=state.get('head_model',0),pets=pets,equipped=equipped,
            name=name,job=clan.JOBS[category-1],level=state['level'],current=current,
            levels=[1,1,*cfg['local_talent_unlock_levels']['passive']],
            options={key:[card(s) for s in rows.values()] for key,rows in catalog.items()},
            body=state.get('visual_body',category),look=selected if any(x['id']==selected for x in clothes) else 0,
            style=state.get('portrait_style') if clan.valid_style(state.get('portrait_style')) else None,
            scene=asset('/assets/login/background.jpg'),faces=faces,clothes=clothes)


_compile=Lock()


def executable():
    with _compile:
        return compile_creator()


def compile_creator():
    sources=[ROOT/'Creator.cs',ROOT/'HeroArt.cs']
    icon=ROOT/'Luna.ico'
    exe=ROOT/'data'/'LunaCreator.exe'
    exe.parent.mkdir(exist_ok=True,parents=True)
    if not exe.exists() or exe.stat().st_mtime_ns<max(f.stat().st_mtime_ns for f in [*sources,icon]):
        references=[FRAMEWORK/'WPF'/(name+'.dll') for name in ('PresentationCore','PresentationFramework','WindowsBase')]
        references.extend([FRAMEWORK/'System.Xaml.dll',FRAMEWORK/'System.Web.Extensions.dll'])
        subprocess.run([str(FRAMEWORK/'csc.exe'),'/nologo','/target:exe','/codepage:65001','/nowarn:0649',
            '/win32icon:'+str(icon),'/out:'+str(exe),*('/reference:'+str(f) for f in references),*map(str,sources)],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return exe


@lru_cache(maxsize=64)
def portrait(body,style,source,head,size='',column=-1):
    data=json.dumps(dict(body=body,style=style,scene=str(source),zero=str(source) if not body else '',size=size,column=column)).encode('ascii')
    result=subprocess.run([str(executable()),'--head' if head else '--body'],input=data,stdout=subprocess.PIPE,timeout=10,
        check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not result.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('O retrato não gerou uma imagem PNG.')
    return result.stdout


def portrait_for(game,path):
    import clan,re
    # Heads can be versioned paths such as head_110_100/10000201/1.png.
    match=re.search(r'/(head_\d+_\d+|battle/role/avatar|bag/ninja/preview|newplot/dialog|ninjaBigImg(?:/trim|/H120)?)/(10000[1-5]01|1310(?:02|18)0[1-5])(?:/\d+)?[.]png$',path)
    if not match or not game.character():
        return None
    category=game.character()[1]
    state=game.world()
    body=state.get('visual_body',category)
    style=state.get('portrait_style')
    if (state.get('avatar_slot',{}).get(str(clan.MAIN_IDS[category-1]))=='Zero Four'
            and int(match[2]) in (clan.MAIN_IDS[category-1],clan.MAIN_IDS[body-1],game.benefits.costume(game,state,body))):
        import struct
        size=match[1]
        resources=game.world_data().resources
        file=resources.get(path[path.index('/assets/'):]) if '/assets/' in path and resources else None
        if file and file.is_file():
            with file.open('rb') as fp:
                png=fp.read(24)
            if len(png)==24 and png.startswith(b'\x89PNG'):
                width,height=struct.unpack_from('>II',png,16)
                if 0<width<=1600 and 0<height<=1600:
                    kind='head' if size.startswith('head_') or size=='battle/role/avatar' else 'figure'
                    size=f'{kind}_{width}_{height}'
        if size=='battle/role/avatar':
            size='head_60_67'
        from avatars import RESORT,ONSEN
        look=state.get('current_look',0)
        if state.get('show_look',True) and (look==ONSEN or not look and state.get('zero_swim')):
            return portrait(0,None,str(ROOT/'ZeroOnsen.png'),size.startswith('head_'),size)
        if state.get('show_look',True) and look in RESORT:
            return portrait(0,None,str(ROOT/'ZeroResort.png'),size.startswith('head_'),size,list(RESORT).index(look))
        return portrait(0,None,str(ROOT/'ZeroFour.png'),size.startswith('head_'),size)
    if match[1] in ('battle/role/avatar','bag/ninja/preview'):
        return None
    if (body in range(1,6) and clan.valid_style(style)
            and int(match[2]) in (clan.MAIN_IDS[category-1],clan.MAIN_IDS[body-1])):
        rid=clan.MAIN_IDS[body-1]
        source=game.world_data().resources.get(f'/assets/user/ninja/ninjaBigImg/trim/{rid}.png')
        if source and source.is_file():
            return portrait(body,tuple(style),str(source),match[1].startswith('head_'))
    return None


def choose(game,preview=None):
    category=game.character()[1]
    data=model(game)
    exe=executable()
    args=[str(exe),str(ROOT/'Creator.xaml')]
    if preview:
        args.append(str(preview))
    result=subprocess.run(args,input=json.dumps(data).encode('ascii'),stdout=subprocess.PIPE,
        check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not result.stdout.strip():
        return None
    return category,json.loads(result.stdout)


def setup(game,session):
    # The game thread continues answering ping and movement while the window is open.
    import queue,threading
    if session.get('creator_queue'):
        return
    pending=queue.SimpleQueue()
    session['creator_queue']=pending
    def open_editor():
        try:
            pending.put(choose(game))
        except (OSError,ValueError,subprocess.SubprocessError) as error:
            print('[creator]',type(error).__name__,flush=True)
            pending.put(None)
    threading.Thread(target=open_editor,daemon=True,name='luna-creator').start()


def collect(game,session):
    pending=session.get('creator_queue')
    if not pending or pending.empty():
        return
    result=pending.get()
    session.pop('creator_queue',None)
    if result:
        from clan import configure
        try:
            configure(game,*result)
        except ValueError as error:
            print('[creator]',error,flush=True)
        else:
            session.update(changed_player=True,changed_ninja=0)
            if getattr(game.account,'checkpoint',None):
                game.account.checkpoint.set()
            if isinstance(result[1],dict) and result[1].get('gear'):
                session.update(changed_bag=True,refresh_gear=set(game.formation(game.world(),game.roster())['keys'])-{0})


@lru_cache(maxsize=8)
def event_texture(source,icon):
    cfg=json.dumps(dict(scene=str(source),zero=str(icon) if icon else '')).encode('ascii')
    png=subprocess.run([str(executable()),'--event'],input=cfg,stdout=subprocess.PIPE,check=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=25).stdout
    import struct
    if png[:4]!=b'\x89PNG' or struct.unpack('>II',png[16:24])!=(554,90):
        raise ValueError('Dimensões inválidas do cabeçalho de evento.')
    return png
