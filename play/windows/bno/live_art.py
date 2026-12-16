"""Session updates for released, standalone local media. No proxy or network code."""
from collections import Counter
from hashlib import sha256
import os
from collections import OrderedDict
from time import monotonic
import sqlite3
import threading
from zipfile import BadZipFile

from . import cosmetics as fx, panorama, sprite_bank
from .cache_export import cache_items, cache_locations, live_cache, ordinary_directory
from .core import user_data_dir
from .media_watch import Changes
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
        pack.enable_atlas()
        self.editions={}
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

    def edition(self,slot):
        if sprite_bank.native_battle(slot):
            return "-poses883"
        if sprite_bank.plan(slot):
            return sprite_bank.revision(slot.kind + slot.key)
        if slot.kind=='Mapa' and slot.key in sprite_bank.MAPS and fx.map_prefix(slot) in self.pack.panorama_groups:
            key=slot.key
            if key not in self.editions:
                self.editions[key]=sha256(fx.limited(self.pack.panoramas[key])).hexdigest()
            return self.editions[key]
        return ''

    def __contains__(self,name):
        if name in self.pack.layout or (name.endswith('/sceneMap.jpg') and name[:-12] in self.pack.panorama_groups):
            return True
        kind,key=fx.classify(name) or ('','')
        # Unmapped tiles may have a verified, URL-specific relighting receipt.
        # Observe them for exact replay, never invent coordinates for new input.
        return kind in fx.ACTORS+fx.EXTRA_ACTORS or kind in ('Mapa','Veste','Ícone','Retrato','Arena','Barreira','Música','Efeito',*fx.PANELS) or (kind=='Cena' and key in self.pack.scenes)

    def render(self,slot,raw):
        if slot.kind=='Mapa':
            if slot.name not in self.pack.layout and not (
                    slot.name.endswith('/sceneMap.jpg') and slot.name[:-12] in self.pack.panorama_groups):
                return
            if raw[:2]!=b'\xff\xd8':
                return
            if picture(raw).format!='JPEG':
                return
        result=fx.change(slot,raw,self.pack,dict(theme=EXTENDED,map=WINTER,arena=fx.NATAL,safe_visuals=True,adaptive=True,effects=True,automatic="session85"),None)
        if not result or result[0]==raw or len(result[0])!=slot.size:
            return
        new=result[0]
        if slot.kind=='Mapa':
            if picture(new).size!=picture(raw).size:
                return
        elif slot.kind in ('Veste','Ícone','Retrato','Arena','Barreira',*fx.PANELS):
            a,b=(picture(data).convert('RGBA') for data in (raw,new))
            if a.size!=b.size or not b.getbbox():
                return
            cutout=((slot.kind=='Veste' and slot.key in self.pack.garments)
                    or (slot.kind in ('Diálogo','Perfil') and (slot.key in self.pack.cast or slot.key in self.pack.busts)))
            if cutout and b.getchannel('A').getextrema()[0]!=0:
                return
            if not cutout and slot.kind in ('Ícone','Veste',*fx.PANELS) and a.getchannel('A').tobytes()!=b.getchannel('A').tobytes():
                return
        elif slot.kind not in ('Cena','Música'):
            if not fx.unchanged_logic(raw,new):
                return
            if slot.kind!='Efeito':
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
        self.deferred={}
        self.stamps={}
        self.memo=OrderedDict()
        self.bytes=0
        self.replays=0
        self.retry_at={}
        self.cooldown={}
        self.saved_bytes=8<<20

    def remember(self,key,data):
        if key in self.memo or len(data)>16<<20:
            return
        while self.bytes+len(data)>16<<20:
            self.bytes-=len(self.memo.popitem(last=False)[1])
        self.memo[key]=data
        self.bytes+=len(data)

    def start(self,installation,preferred,art):
        def run():
            watcher=Changes()
            try:
                catalogue=Catalogue(fx.Pack(art))
                self.backup.parent.mkdir(parents=True,exist_ok=True)
                db=sqlite3.connect(self.backup)
                try:
                    with db:
                        db.execute('create table if not exists originals(k blob,applied blob,old blob,checksum blob,primary key(k,applied))')
                        db.execute('create table if not exists prepared(k blob,digest blob,version text,primary key(k,digest))')
                finally:
                    db.close()
                refresh=0
                roots=[]
                while not self.stop.is_set():
                    if monotonic()>=refresh:
                        try:
                            roots=list(cache_locations(installation,preferred))
                        except (OSError,ValueError):
                            self.errors+=1
                        watcher.refresh(roots)
                        refresh=monotonic()+3
                    for root in roots:
                        if self.stop.is_set():
                            return
                        try:
                            self.tick(root,catalogue)
                        except (OSError,ValueError,sqlite3.Error,fx.struct.error):
                            self.errors+=1
                    watcher.wait(self.stop,any(self.pending.values()))
            except Exception:
                self.failed=True
                self.errors+=1
            finally:
                watcher.close()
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
        # Postpone busy files before the 48 MiB budget. A locked large model
        # should not prevent later tiles or enemies from getting a turn.
        pauses=self.cooldown.setdefault(root,{})
        for file in list(pauses):
            until,previous=pauses[file]
            if monotonic()>=until or files.get(file)!=previous:
                del pauses[file]
            else:
                changed.discard(file)
        # A body often arrives before its URL and response metadata. Invalidate
        # only unresolved observations when the CEF index or entry blocks change.
        def stamp():
            return tuple((p.name,st.st_size,st.st_mtime_ns,st.st_ino)
                         for p in [root/'index',*sorted(root.glob('data_*'))]
                         for st in (p.stat(follow_symlinks=False),))
        index_stamp=stamp()
        waiting=self.deferred.setdefault(root,set())
        waiting.intersection_update(files)
        now=monotonic()
        if self.stamps.get(root)!=index_stamp or now>=self.retry_at.get(root,0):
            self.retry_at[root]=now+4
            self.stamps[root]=index_stamp
            changed.update(waiting)
            for name in waiting:
                seen.pop(name,None)
            waiting.clear()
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
        # Ignore unrelated index activity. Before writing, confirm the exact
        # URL, file, byte length and digest if the index moved during rendering.
        rows.sort(key=lambda row:row[0].file not in pending)
        for file in changed-{slot.file for slot,_ in rows}:
            # Keep only file names for unresolved slots, never response contents.
            waiting.add(file)
            seen[file]=files[file]
            pending.pop(file,None)
        writes=0
        db=sqlite3.connect(self.backup,timeout=.2)
        try:
            fx.replay_table(db)
            for slot,raw in rows:
                if self.stop.is_set() or writes>=8:
                    break
                file=slot.file
                if duplicates[file]!=1:
                    waiting.add(file)
                    pending.pop(file,None)
                    seen[file]=files[file]
                    self.errors+=1
                    continue
                waiting.discard(file)
                key=fx.backup_id(root,slot)
                receipt=db.execute('select p.version from originals o left join prepared p '
                                   'on p.k=o.k and p.digest=o.applied where o.k=? and o.applied=?',
                                   (key,slot.digest)).fetchone()
                base=raw
                try:
                    edition=catalogue.edition(slot)
                except (OSError,ValueError):
                    self.errors+=1
                    waiting.add(file)
                    seen[file]=files[file]
                    pending.pop(file,None)
                    continue
                if receipt:
                    version=receipt[0]
                    # The owner may have made an independent manual change. An
                    # obsolete automatic render must use the original clean source.
                    if not version or (edition in version and (version.startswith('session85') or '-compat85' in version)):
                        seen[file]=files[file]
                        pending.pop(file,None)
                        continue
                    base,checksum=db.execute('select old,checksum from originals where k=? and applied=?',
                                             (key,slot.digest)).fetchone()
                    if len(base)!=len(raw) or sha256(base).digest()!=checksum:
                        self.errors+=1
                        seen[file]=files[file]
                        continue
                # A downloader can rewrite the same bytes on every pass.
                # Compare the actual body and URL, not its changing timestamp.
                marker=(slot.name,slot.digest)
                lookup=(key,slot.digest)
                memo_key=(*lookup,edition)
                new=self.memo.get(memo_key)
                if new is None and not receipt:
                    saved=db.execute('select r.media,r.digest from replay85 r '
                                     'join prepared p on p.k=r.k and p.digest=r.digest '
                                     'join originals o on o.k=r.k and o.applied=r.digest and o.checksum=r.origin '
                                     'where r.k=? and r.origin=? and length(r.media)=? '
                                     "and (p.version like '%-compat85%' or p.version like 'session85%') "
                                     "and instr(p.version,?)>0",
                                     (*lookup,len(raw),edition)).fetchone()
                    if saved and sha256(saved[0]).digest()==saved[1]:
                        candidate=saved[0]
                        try:
                            if slot.kind not in fx.ANIMATED+fx.EXTRA_ACTORS or fx.unchanged_logic(raw,candidate):
                                new=candidate
                        except (ValueError,fx.struct.error):
                            self.errors+=1
                replay=new is not None
                if not replay and pending.get(file)!=marker:
                    pending[file]=marker
                    continue
                try:
                    if replay:
                        if memo_key in self.memo:
                            self.memo.move_to_end(memo_key)
                    else:
                        new=catalogue.render(slot,base)
                    if new is None or new==raw:
                        seen[file]=files[file]
                        pending.pop(file,None)
                        continue
                    if self.stop.is_set():
                        return
                    digest=sha256(new).digest()
                    # Avoid a stale receipt if this URL was reassigned during rendering.
                    if stamp()!=index_stamp and [s for s,_ in media(root,catalogue,{file})]!=[slot]:
                        pending.pop(file,None)
                        continue
                    with db:
                        origin=sha256(base).digest()
                        db.execute('insert or ignore into originals values(?,?,?,?)',(key,digest,base,origin))
                        saved=db.execute('select old,checksum from originals where k=? and applied=?',(key,digest)).fetchone()
                        if saved!=(base,origin):
                            raise ValueError('Outra origem para a mesma mídia')
                        if not replay:
                            db.execute('insert or replace into prepared values(?,?,?)',(key,digest,'session85'+edition))
                    if self.stop.is_set():
                        return
                    # The media is a whole file, never a region in an active block.
                    # Acquire an exclusive handle, compare again, write and read back.
                    if stamp()!=index_stamp:
                        refreshed=[s for s,_ in media(root,catalogue,{file})]
                        if refreshed!=[slot]:
                            pending.pop(file,None)
                            continue
                    if self.stop.is_set():
                        return
                    fx.checked_write(root,slot,raw,new,whole=True)
                    self.remember(memo_key,new)
                    if not replay:
                        # Persist only verified whole-file writes, including first
                        # sightings made while the game was already running.
                        with db:
                            db.execute('insert or replace into replay85 values(?,?,?,?)',
                                       (key,origin,digest,new))
                            self.saved_bytes+=len(new)
                            if self.saved_bytes>=8<<20:
                                fx.trim_replays(db)
                                self.saved_bytes=0
                    self.replays+=int(replay)
                    self.written+=1
                    writes+=1
                    pending.pop(file,None)
                except (OSError,sqlite3.Error):
                    # A large queue should keep draining even if a model stays locked.
                    if volume>48<<20:
                        pauses[file]=(monotonic()+.6,files[file])
                        pending.pop(file,None)
                    self.errors+=1
                except (ValueError,KeyError,IndexError,fx.ParseError,fx.struct.error,BadZipFile,OverflowError):
                    self.errors+=1
                    # Isolate the invalid revision, retry on change or periodic rescan.
                    seen[file]=files[file]
                    waiting.add(file)
                    pending.pop(file,None)
        finally:
            db.close()


def begin(installation,preferred,art):
    return Session(user_data_dir()/'arte.sqlite3').start(installation,preferred,art)
