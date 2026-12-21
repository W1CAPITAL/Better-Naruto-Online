"""Authenticated S1 socket. Only the local profile has a bounded history."""
import json
import os
import subprocess
import threading
from pathlib import Path
from urllib.parse import urlsplit
from login_window import ROOT, FRAMEWORK


def executable():
    source=ROOT/'LunaStream.cs'
    target=ROOT/'data'/'LunaStream.exe'
    target.parent.mkdir(exist_ok=True)
    if not target.exists() or target.stat().st_mtime_ns<source.stat().st_mtime_ns:
        subprocess.run([str(FRAMEWORK/'csc.exe'),'/nologo','/target:exe','/codepage:65001',
                        '/out:'+str(target),str(source)],check=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    return target


def cache(account):
    return getattr(account,'chat_file',Path(account.path).parent/'chat-cache.json')


def valid(m,account):
    if not (isinstance(m,dict) and m.get('channel') in (2,4,6,9)
            and type(m.get('sender')) is int and type(m.get('scene')) is int
            and isinstance(m.get('body'),str) and 0<len(m['body'])<=180
            and isinstance(m.get('nickname'),str) and len(m['nickname'])<=24
            and not any(c in '<>' or ord(c)<32 for c in m['nickname']+m['body'])):
        return False
    if m['channel']==6:
        return (type(m.get('to')) is int and account.row['id']+1 in (m['sender'],m['to'])
                and isinstance(m.get('listener'),str) and len(m['listener'])<=24)
    return m['channel']!=4 or (m.get('guild') and m['guild']==(account.guild.get('me') or {}).get('guild'))


def clear(account):
    with account.chat_lock:
        cache(account).unlink(missing_ok=True)
        account.messages.clear()
        account.history.clear()


def receive(account,m):
    service=getattr(account,'presence',None)
    if service and isinstance(m,dict) and ('actor' in m or 'gone' in m):
        service.receive_actor(m,account.row['id']+1)
        return
    if not valid(m,account):
        return
    with account.chat_lock:
        account.messages=(account.messages+[m])[-100:]
        if m.get('duo'):
            return
        path=cache(account)
        if not path.exists():
            account.history=[]
        account.history=(account.history+[m])[-100:]
        path.parent.mkdir(exist_ok=True,parents=True)
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(account.history,ensure_ascii=False),'utf8')
        os.replace(temp,path)


def restore(account):
    with account.chat_lock:
        try:
            path=cache(account)
            if path.is_file() and path.stat().st_size<250000:
                items=json.loads(path.read_text('utf8'))
                if isinstance(items,list):
                    account.history=[m for m in items[-100:] if valid(m,account)]
                    account.messages.extend(account.history[-20:])
        except (OSError,ValueError):
            pass


def move(account,scene,actor=None):
    import time
    with account.stream_lock:
        stream=account.stream
        now=time.monotonic()
        elapsed=now-getattr(account,'sent_at',0)
        update=actor is not None and (elapsed>=15 or (elapsed>=0.4 and actor!=getattr(account,'sent_actor',None)))
        if stream and (account.scene!=scene or update):
            try:
                data=json.dumps(actor,separators=(',',':')) if actor else str(scene)
                stream.write(data.encode('ascii')+b'\n')
                stream.flush()
                account.scene=scene
                account.sent_at=now if actor else 0
                account.sent_actor=actor
            except OSError:
                account.stream=None


def run(account):
    import guild
    from local_protocol import LocalProtocol
    origin=urlsplit(account.origin)
    if origin.scheme!='https' or not origin.hostname or origin.username or origin.password:
        return
    try:
        guild.query(account,'view')
    except (ValueError,OSError) as error:
        account.diag.issue('guild_sync',reason=type(error).__name__)
    restore(account)
    delay=2
    while not account.stop.is_set():
        try:
            with subprocess.Popen([str(executable())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as p:
                try:
                    p.stdin.write(('wss://'+origin.hostname+'/v1/live\n'+account.token+'\n').encode('ascii'))
                    with account.stream_lock:
                        account.stream=p.stdin
                        account.scene=None
                        account.sent_actor=None
                    service=getattr(account,'presence',None)
                    if service and service.last_play is not None:
                        service.send_actor()
                    else:
                        move(account,LocalProtocol(account.path).world()['scene'])
                    while not account.stop.is_set():
                        raw=p.stdout.readline(4097)
                        if not raw or len(raw)>4096:
                            break
                        receive(account,json.loads(raw))
                        delay=2
                finally:
                    with account.stream_lock:
                        account.stream=None
                    if p.poll() is None:
                        p.terminate()
        except (ValueError,OSError,subprocess.SubprocessError) as error:
            account.diag.issue('live_chat',reason=type(error).__name__)
        if not account.stop.is_set():
            account.diag.issue('chat_reconnect',delay=delay)
        account.stop.wait(delay)
        delay=min(60,delay*2)


def start(account):
    account.reader=threading.Thread(target=run,args=(account,),daemon=True,name='LunaChat')
    account.reader.start()


def finish(account):
    with account.stream_lock:
        if account.stream:
            try:
                account.stream.close()
            except OSError:
                pass
            account.stream=None
    if account.reader:
        account.reader.join(2)
