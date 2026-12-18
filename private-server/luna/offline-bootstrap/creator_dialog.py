"""Visual creator. The UI receives local image paths and public catalog data only."""
from pathlib import Path
import json
import subprocess

from login_window import FRAMEWORK, ROOT
from world_data import xml_file


def model(game):
    import clan
    from run import load_resources
    name,category,_=game.character()
    state=game.world()
    cfg=json.loads((ROOT/'local_world.json').read_text('utf8'))
    world=game.world_data()
    resources=world.resources or load_resources()
    def asset(path):
        return str(resources.get(path,''))
    def head(role):
        return asset(f'/assets/battle/role/head_110_100/{role}.png') or asset(f'/assets/battle/role/head_45_45/{role}.png')
    catalog=clan.options(game)
    from collections import Counter
    versions=Counter()
    def card(skill):
        key=(skill['role'],skill['kind'],skill['family'])
        versions[key]+=1
        version=('V'+str(versions[key])+'  ·  ') if versions[key]>1 else ('◆  ' if skill['variant'] else '')
        icon=asset(f"/assets/skill/40/{skill['icon_id']}.png")
        effect={
            'normal':'Ataque comum da classe',
            'special':f"{skill['cost']} chakra  ·  Recarga de {skill['cd']} rodada(s)  ·  Entrada em {skill['entry']}",
            'chase':'Persegue o alvo se ele sobreviver à esotérica',
            'passive':'Soma 10% dos cinco atributos básicos do ninja de origem'
        }[skill['kind']]
        return dict(skill,version=version,icon=icon,face=head(skill['role']),effect='Luna   /   '+effect)
    faces=[dict(id=i,title=game.ninja_definition(role)['title'].strip('[]'),
                gender='Feminino' if i in (1,3) else 'Masculino',icon=head(role),
                portrait=asset(f'/assets/user/ninja/ninjaBigImg/trim/{role}.png')
                    or asset(f'/assets/user/ninja/ninjaBigImg/{role}.png'))
           for i,role in enumerate(clan.MAIN_IDS,1)]
    clothes=[]
    if state.get('wardrobe_all'):
        for row in xml_file(world.asset('config/tabard/FashionConfigCFG.xml')):
            icons=[asset(f'/assets/fashion/{c.text}.png') for c in row.findall('swfname') if c.text and c.text.isdecimal()]
            if len(icons)>=5:
                clothes.append(dict(id=int(row.findtext('id')),title=row.findtext('name'),icons=icons))
    current=state.get('main_builds',{}).get(str(clan.MAIN_IDS[category-1]))
    if current:
        restored=clan.validate(game,current,restore=True)
        current=dict(clan=current['clan'],skills=[s['id'] if s else 0 for s in restored])
    selected=state.get('current_look',0) if state.get('show_look',True) else 0
    return dict(name=name,job=clan.JOBS[category-1],level=state['level'],current=current,
            levels=[1,1,*cfg['local_talent_unlock_levels']['passive']],
            options={key:[card(s) for s in rows.values()] for key,rows in catalog.items()},
            body=state.get('visual_body',category),look=selected if any(x['id']==selected for x in clothes) else 0,
            scene=asset('/assets/login/background.jpg'),faces=faces,clothes=clothes)


def choose(game,preview=None):
    category=game.character()[1]
    data=model(game)
    source=ROOT/'Creator.cs'
    exe=ROOT/'data'/'LunaCreator.exe'
    exe.parent.mkdir(exist_ok=True,parents=True)
    if not exe.exists() or exe.stat().st_mtime_ns<source.stat().st_mtime_ns:
        references=[FRAMEWORK/'WPF'/(name+'.dll') for name in ('PresentationCore','PresentationFramework','WindowsBase')]
        references.extend([FRAMEWORK/'System.Xaml.dll',FRAMEWORK/'System.Web.Extensions.dll'])
        subprocess.run([str(FRAMEWORK/'csc.exe'),'/nologo','/target:exe','/codepage:65001','/nowarn:0649',
            '/out:'+str(exe),*('/reference:'+str(f) for f in references),str(source)],check=True)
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
