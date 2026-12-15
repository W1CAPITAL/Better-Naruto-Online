"""Session updates for released, standalone local media. No proxy or network code."""
from collections import Counter
from hashlib import sha256
import os
import sqlite3
import threading
from zipfile import BadZipFile

from . import cosmetics as fx, panorama
from .cache_export import cache_items, cache_locations, live_cache, ordinary_directory
from .core import user_data_dir
from .wardrobe import EXTENDED, WINTER, picture


def media(root, wanted, changed):
    unavailable=set()
    names,read=live_cache(root,unavailable)
    def get(name,limit):
        if name.startswith('f_') and name not in changed:
            return b''
        return read(name,limit)
    group={n:n for n in names}
    for name,raw,file,offset in cache_items(group,names,get,wanted,locations=True,separate=True):
        if file in changed and not offset and len(raw)==names[file]:
            yield fx.Slot(name,*fx.classify(name),file,0,len(raw),sha256(raw).digest()),raw


class Catalogue:
    def __init__(self,pack):
        self.pack=pack
        for prefix,grid in pack.grids.items():
            match=panorama.LAYOUT.fullmatch(prefix+'MapInfo.map')
            if not match or not isinstance(grid,dict):
                continue
            key=match[2]
            if key not in pack.panoramas:
                continue
            local=panorama.local_grid(prefix,key,grid,{prefix+n for n in grid})
            if local and panorama.reviewed(key,next(iter(local.values())),pack.panoramas[key]):
                pack.layout.update(local)
                pack.panorama_groups.add(prefix)

    def __contains__(self,name):
        if name in self.pack.layout:
            return True
        kind,key=fx.classify(name) or ('','')
        return kind in fx.ACTORS+fx.EXTRA_ACTORS or kind in ('Veste','Ícone') or (kind=='Cena' and key in self.pack.scenes)

    def render(self,slot,raw):
        if slot.kind=='Mapa':
            if slot.name not in self.pack.layout or raw[:2]!=b'\xff\xd8' or raw[2:4]==b'\xff\xfe':
                return
            if picture(raw).format!='JPEG':
                return
        result=fx.change(slot,raw,self.pack,dict(theme=EXTENDED,map=WINTER,safe_visuals=True,adaptive=True,effects=True),None)
        if not result or result[0]==raw or len(result[0])!=slot.size:
            return
        new=result[0]
        if slot.kind=='Mapa':
            if picture(new).size!=picture(raw).size:
                return
        elif slot.kind in ('Veste','Ícone'):
            a,b=(picture(data).convert('RGBA') for data in (raw,new))
            if a.size!=b.size or a.getchannel('A').tobytes()!=b.getchannel('A').tobytes():
                return
        elif slot.kind!='Cena':
            if not fx.unchanged_logic(raw,new):
                return
            fx.outfit.check_body_bounds(raw,new,battle=slot.kind=='Luta')
        return new


def fingerprint(entry):
    info=entry.stat(follow_symlinks=False)
    return (info.st_size,info.st_mtime_ns,info.st_ino)


class Session:
    """Poll timestamps. Recheck mapping and bytes on two passes before committing."""
    def __init__(self,backup):
        self.backup=backup
        self.stop=threading.Event()
        self.pending={}
        self.seen={}
        self.written=0
        self.errors=0
        self.worker=None
        self.failed=False

    def start(self,installation,preferred,art):
        def run():
            try:
                catalogue=Catalogue(fx.Pack(art))
                while not self.stop.wait(1.6):
                    try:
                        for root in cache_locations(installation,preferred):
                            if self.stop.is_set():
                                return
                            self.tick(root,catalogue)
                    except (OSError,ValueError,sqlite3.Error):
                        self.errors+=1
            except Exception:
                self.failed=True
                self.errors+=1
        self.worker=threading.Thread(target=run,name='BNO-Media')
        self.worker.start()
        return self

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join()

    def tick(self,root,catalogue):
        if not self.backup.is_file() or not ordinary_directory(root):
            return
        seen=self.seen.setdefault(root,{})
        pending=self.pending.setdefault(root,{})
        with os.scandir(root) as directory:
            files={item.name:fingerprint(item) for item in directory
                   if item.name.startswith('f_') and item.is_file(follow_symlinks=False)}
        changed={n for n,stamp in files.items() if seen.get(n)!=stamp}
        for n in seen.keys()-files.keys():
            del seen[n]
        for n in pending.keys()-changed:
            del pending[n]
        if not changed:
            return
        rows=[]
        volume=0
        for row in media(root,catalogue,changed):
            if self.stop.is_set():
                return
            rows.append(row)
            volume+=len(row[1])
            if volume>48<<20:
                # Remaining bodies stay unprocessed until the next pass.
                changed={s.file for s,_ in rows}
                break
        duplicates=Counter(slot.file for slot,_ in rows)
        # Unrelated or not-yet-indexed files may acquire a mapping on a later pass.
        index_stamp=tuple((root/n).stat().st_mtime_ns for n in ('index','data_1'))
        for file in changed-{slot.file for slot,_ in rows}:
            if pending.get(file)==index_stamp:
                seen[file]=files[file]
                pending.pop(file,None)
            else:
                pending[file]=index_stamp
        writes=0
        db=sqlite3.connect(self.backup,timeout=.2)
        try:
            for slot,raw in rows:
                if self.stop.is_set() or writes>=8:
                    break
                file=slot.file
                if duplicates[file]!=1:
                    seen[file]=files[file]
                    self.errors+=1
                    continue
                key=fx.backup_id(root,slot)
                if db.execute('select 1 from originals where k=? and applied=?',(key,slot.digest)).fetchone():
                    seen[file]=files[file]
                    pending.pop(file,None)
                    continue
                marker=(files[file],slot.name,slot.digest)
                if pending.get(file)!=marker:
                    pending[file]=marker
                    continue
                try:
                    new=catalogue.render(slot,raw)
                    if new is None:
                        seen[file]=files[file]
                        pending.pop(file,None)
                        continue
                    if self.stop.is_set():
                        return
                    digest=sha256(new).digest()
                    with db:
                        db.execute('insert or ignore into originals values(?,?,?,?)',(key,digest,raw,slot.digest))
                        saved=db.execute('select old,checksum from originals where k=? and applied=?',(key,digest)).fetchone()
                        if saved!=(raw,slot.digest):
                            raise ValueError('Outra origem para a mesma mídia')
                        db.execute('insert or ignore into prepared values(?,?,?)',(key,digest,'session83'))
                    if self.stop.is_set():
                        return
                    # The media is a whole file, never a region in an active block.
                    # Acquire an exclusive handle, compare again, write and read back.
                    fx.checked_write(root,slot,raw,new,whole=True)
                    self.written+=1
                    writes+=1
                    pending.pop(file,None)
                except (OSError,ValueError,KeyError,IndexError,fx.ParseError,fx.struct.error,BadZipFile,sqlite3.Error):
                    self.errors+=1
        finally:
            db.close()


def begin(installation,preferred,art):
    return Session(user_data_dir()/'arte.sqlite3').start(installation,preferred,art)
