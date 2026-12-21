"""S1 updates are installed before login. No profile, runtime or credentials in the ZIP."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

VERSION = '1.4.6'
ORIGIN = 'https://luna-s1.corporacaow1capital.workers.dev'
PROJECT = 'W1CAPITAL/Better-Naruto-Online'
BASE = Path(__file__).resolve().parent
ZIP = 'Luna-S1.zip'
EXE = 'Instalar-Luna-S1-BNO.exe'
LIMIT = 1024**3
PREFIX = 'luna/offline-bootstrap/'


def version(v):
    if not isinstance(v,str) or not re.fullmatch(r'[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}',v):
        raise ValueError('Versão inválida')
    return tuple(map(int,v.split('.')))


def read(url):
    with urlopen(Request(url,headers={'User-Agent':'S1-Luna/'+VERSION}),timeout=4) as response:
        return json.loads(response.read(4194304))


def confirmed(v):
    version(v)
    root='https://github.com/'+PROJECT+'/releases/download/luna-s1-v'+v+'/'
    record=read(root+'luna-release.json')
    if record.get('version')!=v:
        raise ValueError('Manifesto divergente')
    assets={a['name']:a for a in record['assets']}
    for name in (ZIP,EXE):
        a=assets[name]
        if (type(a['size']) is not int or not 0<a['size']<=LIMIT or
                not re.fullmatch('sha256:[0-9a-f]{64}',a['digest'])):
            raise ValueError('Pacote incompleto')
    return v,root+ZIP,assets[ZIP]['size'],assets[ZIP]['digest'][7:]


def lookup():
    candidate=None
    try:
        info=read(ORIGIN+'/v1/updates')
        if info['channel']=='stable':
            if info['latest'] is None:
                return None
            latest=info['latest']
            if version(latest['version'])<=version(VERSION):
                return None
            candidate=latest['version']
    except (ValueError,KeyError,TypeError,OSError):
        pass
    # An update is accepted only when GitHub itself confirms both release files.
    options=[]
    try:
        releases=read('https://api.github.com/repos/'+PROJECT+'/releases?per_page=50')
    except OSError:
        if candidate:
            return confirmed(candidate)
        raise
    for release in releases:
        tag=release['tag_name']
        if release['draft'] or release['prerelease'] or not tag.startswith('luna-s1-v'):
            continue
        v=tag.removeprefix('luna-s1-v')
        try:
            if version(v)<=version(VERSION):
                continue
        except ValueError:
            continue
        files={a['name']:a for a in release['assets'] if a['state']=='uploaded'}
        url='https://github.com/'+PROJECT+'/releases/download/'+tag+'/'
        if not all(name in files and files[name]['browser_download_url']==url+name
                   and re.fullmatch('sha256:[0-9a-f]{64}',files[name].get('digest') or '')
                   and 0<files[name]['size']<=LIMIT for name in (ZIP,EXE)):
            continue
        options.append((v,url+ZIP,files[ZIP]['size'],files[ZIP]['digest'][7:]))
    return max(options,key=lambda o:version(o[0]),default=None)


def stage(archive, folder, v):
    seen=set()
    size=0
    with ZipFile(archive) as z:
        if z.getinfo('luna/VERSION').file_size>32 or z.read('luna/VERSION').decode().strip()!=v:
            raise ValueError('Versão divergente')
        for info in z.infolist():
            if not info.filename.startswith(PREFIX):
                continue
            name=info.filename[len(PREFIX):]
            size+=info.file_size
            if (not re.fullmatch(r'(?:[a-zA-Z0-9_]+\.(?:cs|py|png|xaml)|(?:Garden|Onsen)\.jpg|Luna\.ico|BNO\.pack|local_world\.json)',name)
                    or Path(name).is_reserved() or name.lower() in seen or size>LIMIT
                    or (info.external_attr>>16)&0o170000 not in (0,0o100000)):
                raise ValueError('Arquivo inválido: '+name)
            seen.add(name.lower())
            with z.open(info) as src, (folder/name).open('xb') as dst:
                shutil.copyfileobj(src,dst)
            if name.endswith('.py'):
                compile((folder/name).read_bytes(),name,'exec')
    if not {'updater.py','run.py','bno.pack','offlineclient.cs','hall.cs','local_world.json'}<=seen:
        raise ValueError('Pacote incompleto')
    with ZipFile(folder/'BNO.pack') as media:
        if media.testzip() or '/assets/sound/scene/SE/rpg00.mp3' not in media.namelist():
            raise ValueError('Mídia inválida')


def apply(folder,base,backup):
    backup.mkdir()
    changed=[]
    try:
        for path in sorted(folder.iterdir(),key=lambda p:p.name=='updater.py'):
            dest=base/path.name
            if dest.resolve()!=dest or dest.is_symlink():
                raise ValueError('Destino inválido')
            old=backup/path.name
            if dest.exists():
                # Replacing the media breaks existing hard links in a synced installation.
                if path.name=='BNO.pack' and path.stat().st_size==dest.stat().st_size:
                    from hashlib import file_digest
                    with path.open('rb') as incoming,dest.open('rb') as installed:
                        if file_digest(incoming,'sha256').digest()==file_digest(installed,'sha256').digest():
                            continue
                os.replace(dest,old)
            changed.append((dest,old))
            os.replace(path,dest)
    except BaseException:
        for dest,old in reversed(changed):
            if old.exists():
                os.replace(old,dest)
            else:
                dest.unlink(missing_ok=True)
        raise


def install(update,progress):
    v,url,size,digest=update
    with TemporaryDirectory(dir=BASE.parent) as tmp:
        root=Path(tmp)
        archive=root/ZIP
        sha=sha256()
        with urlopen(url,timeout=30) as response,archive.open('xb') as dst:
            while block:=response.read(1024*1024):
                if dst.tell()+len(block)>size:
                    raise ValueError('Tamanho inesperado')
                dst.write(block)
                sha.update(block)
                progress(dst.tell()*100//size)
        if archive.stat().st_size!=size or sha.hexdigest()!=digest:
            raise ValueError('Falha de integridade')
        folder=root/'stage'
        folder.mkdir()
        stage(archive,folder,v)
        apply(folder,BASE,root/'previous')


def check():
    try:
        update=lookup()
    except Exception as e:
        print('[update] catálogo indisponível:',type(e).__name__)
        return False
    if not update:
        return False
    import tkinter as tk
    from tkinter import messagebox,ttk
    root=tk.Tk()
    root.withdraw()
    try:
        v,_,size,_=update
        if not messagebox.askyesno('S1 Luna',f'Atualizar para {v} pelo GitHub de {PROJECT} ({size//1048576} MB)?\nO jogo abrirá após a atualização.',parent=root):
            return False
        root.title('S1 Luna | Atualização '+v)
        root.protocol('WM_DELETE_WINDOW',lambda:None)
        bar=ttk.Progressbar(root,length=360)
        bar.pack(padx=20,pady=20)
        root.deiconify()
        def progress(value):
            bar['value']=value
            root.update()
        progress(0)
        install(update,progress)
        return True
    except Exception as e:
        messagebox.showerror('S1 Luna','Falha na atualização: '+str(e),parent=root)
        return False
    finally:
        root.destroy()
