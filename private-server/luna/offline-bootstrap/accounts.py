"""Luna accounts. Password derivation happens on the player's computer."""
from contextlib import closing
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import threading
from urllib.error import HTTPError
from urllib.request import Request, build_opener
from urllib.parse import urlsplit

from presence import NoRedirect
from local_protocol import LocalProtocol


def remote(origin, route, data, token=None):
    u=urlsplit(origin)
    if (u.scheme!='https' or not u.hostname or u.username or u.password or u.path not in ('','/')
            or u.query or u.fragment or u.port not in (None,443)):
        raise ValueError('Origem do servidor inválida.')
    headers={'Content-Type':'application/json','User-Agent':'Luna-S1/1.0 (+https://github.com/W1CAPITAL/Better-Naruto-Online)'}
    if token:
        headers['Authorization']='Bearer '+token
    req=Request(origin.rstrip('/')+'/v1/'+route,data=json.dumps(data).encode(),headers=headers)
    try:
        with build_opener(NoRedirect()).open(req,timeout=4 if route in ('battle','players','online') else 10) as reply:
            raw=reply.read(150000)
            if len(raw)>=150000:
                raise ValueError('Resposta de conta muito grande.')
            return json.loads(raw)
    except HTTPError as e:
        reason={401:'Usuário ou senha inválidos.',429:'Limite de acesso. Aguarde um minuto.',
                409:'Usuário ou personagem já existe.' if route=='register' else
                    'Sessão ou versão do save mudou. O perfil local foi preservado.'}
        if route=='chat':
            reason.update({404:'O destinatário não está online.',409:'Reconectando o chat. Aguarde alguns segundos.',
                           403:'Entre em uma guilda primeiro.',429:'Aguarde dois segundos antes de enviar.'})
        if route=='guild':
            reason.update({409:'Confira o nome, os limites, o saldo e o estado da guilda.',
                           403:'Você não tem permissão para esta ação da guilda.'})
        if route=='hall':
            reason.update({404:'Salão indisponível nesta versão do servidor.',
                           409:'Reabra o salão e confira a meta e o dia da recompensa.'})
        if route=='vigilia':
            reason.update({400:'Essa ação está indisponível neste turno.',
                           409:'O turno já foi processado. Reabra a Vigília para continuar.'})
        if route=='battle':
            if e.code==409 and b'daily_limit' in e.read(512):
                raise ValueError('As três vitórias desta atividade já foram resgatadas hoje.') from None
            reason.update({400:'Formação inválida no S1.',409:'Combate expirado, incompleto ou já encerrado no S1.'})
        raise ValueError(reason.get(e.code,f'Falha do Luna (HTTP {e.code}).')) from None


def authenticate(origin,login,password,register=False,name='',category=2):
    login=login.lower().strip()
    if not re.fullmatch('[a-z0-9_]{3,24}',login):
        raise ValueError('Use 3 a 24 letras sem acentos, números ou _ no usuário.')
    if not 12<=len(password)<=128:
        raise ValueError('Use uma senha de 12 a 128 caracteres exclusiva do Luna.')
    owner = Path(__file__).parent / 'data' / 'claim-s1.key'
    claim = register and owner.is_file() and login == 'jogadorlocal' and origin == 'https://luna-s1.corporacaow1capital.workers.dev'
    if register and not claim and not re.fullmatch(r'[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{1,24}',name.strip()):
        raise ValueError('Escolha um nome de personagem com 1 a 24 caracteres.')
    salt=secrets.token_hex(16) if register else remote(origin,'salt',{'login':login})['salt']
    if not re.fullmatch('[a-f0-9]{32}',salt):
        raise ValueError('Sal de autenticação inválido.')
    keys=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=131072,r=8,p=1,
                        maxmem=256*1024*1024,dklen=64)
    body={'login':login,'secret':keys[:32].hex()}
    if register:
        body.update(salt=salt,name=name.strip(),category=category)
    if claim:
        body['claim']=owner.read_text('ascii').strip()
    result=remote(origin,'claim' if claim else 'register' if register else 'login',body)
    return Account(origin,result,keys[32:])


def export_profile(path):
    with closing(sqlite3.connect(path)) as db:
        db.execute('BEGIN')
        data=dict(version=1, character=db.execute('SELECT name,category,portrait FROM character WHERE id=1').fetchone(),
                  state=json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0]),
                  owned=db.execute('SELECT sequence,ninja_id,level,formation_slot FROM owned_ninja ORDER BY sequence').fetchall())
    return json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)


class Account:
    def __init__(self,origin,row,signing_key):
        self.origin,self.row,self.key=origin,row,signing_key
        self.token=row['token']
        self.rev=row['rev']
        self.last=None
        self.last_power=(row.get('save') or {}).get('power')
        self.lock=threading.RLock()
        self.pending_award=threading.Event()
        self.checkpoint=threading.Event()
        self.wallet_changed=threading.Event()
        self.stop=threading.Event()
        self.worker=None
        self.error=None
        self.guild={}
        self.guild_lock=threading.Lock()
        self.guild_time=0
        self.guild_changed=False
        self.chat_lock=threading.Lock()
        self.stream_lock=threading.Lock()
        self.stream=self.reader=self.scene=None
        self.history=[]
        self.messages=[]
        if not re.fullmatch('[a-f0-9]{64}',self.token) or type(row['id'])!=int or row['id']<1:
            raise ValueError('Resposta de conta inválida.')

    def sign(self,payload):
        return hmac.new(self.key,payload.encode(),'sha256').hexdigest()

    def install(self,base,resources):
        from prepare import create_profile
        # Always use a new session file. An interrupted session remains recoverable.
        ident=hashlib.sha256((self.origin+'#'+str(self.row['id'])).encode()).hexdigest()[:24]
        directory=Path(base)/'profiles'/ident
        local=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local')
        self.chat_file=local/'S1Luna'/'Chat'/ident/'chat-cache.json'
        directory.mkdir(parents=True,exist_ok=True)
        self.path=directory/(secrets.token_hex(12)+'.sqlite3')
        save=self.row['save']
        if save is None:
            origin=Path(base)/'claim-s1.key'
            existing=Path(base)/'account.sqlite3'
            if (self.origin=='https://luna-s1.corporacaow1capital.workers.dev' and self.row['nickname']=='JogadorLocal'
                    and origin.is_file() and existing.is_file()):
                with closing(sqlite3.connect(existing)) as src,closing(sqlite3.connect(self.path)) as dst:
                    src.backup(dst)
                if LocalProtocol(self.path).character()[0]!='JogadorLocal':
                    raise ValueError('Perfil reservado incompatível.')
            else:
                create_profile(self.path,self.row['nickname'],self.row['category'],resources=resources)
            self.flush()
            if self.row.get('claimed') and origin.exists():
                origin.unlink()
        else:
            if not hmac.compare_digest(self.sign(save['payload']),save['mac']):
                raise ValueError('Assinatura do save inválida. O arquivo local foi preservado.')
            data=json.loads(save['payload'])
            if (data.get('version')!=1 or data['character'][0]!=self.row['nickname']
                    or len(data['owned'])>128 or not isinstance(data['state'],dict)):
                raise ValueError('Versão ou personagem incompatível.')
            local=LocalProtocol(self.path)
            name,category,portrait=data['character']
            local.register({1:category,2:name.encode(),3:portrait})
            with closing(sqlite3.connect(self.path)) as db,db:
                db.execute('INSERT INTO world VALUES(1,?)',(json.dumps(data['state']),))
                db.executemany('INSERT INTO owned_ninja VALUES(?,?,?,?)',data['owned'])
            self.last=export_profile(self.path)
        if self.row.get('balance') is not None:
            from benefits import apply
            from chapter import resume
            game=LocalProtocol(self.path)
            game.world_data().resources=resources
            apply(game,self.row['balance'])
            resume(game)
            self.flush(game)
        return self.path

    def flush(self,protocol=None):
        with self.lock:
            payload=export_profile(self.path)
            power=self.last_power
            service=getattr(self,'presence',None)
            if protocol is not None or service or payload!=self.last or power is None:
                try:
                    game=protocol or (service.game if service else LocalProtocol(self.path))
                    game.account=self
                    value=game.formation_power()
                    if 0<value<=2147483647:
                        power=value
                except (ValueError,KeyError,OSError,sqlite3.Error):
                    pass  # A transient stats read must not block a checkpoint.
            if payload==self.last and power==self.last_power:
                return
            data=dict(rev=self.rev,journey=2,save=dict(payload=payload,mac=self.sign(payload)))
            if power is not None:
                data['save']['power']=power
            result=remote(self.origin,'save',data,self.token)
            if result.get('rev')!=self.rev+1:
                raise ValueError('Versão remota inesperada.')
            self.rev+=1
            self.last=payload
            self.last_power=power
            self.error=None

    def send_text(self,request,scene):
        from local_protocol import fields
        if request.get(1) not in (2,4,6,9) or request.get(2)!=1 or not isinstance(request.get(3),bytes):
            raise ValueError('Use Mundo, Atual, Guilda ou Privado.')
        msg=request[3].decode('utf8').strip()
        if not 1<=len(msg)<=180 or re.search(r'[<>\x00-\x1f]',msg):
            raise ValueError('Envie de 1 a 180 caracteres de texto simples.')
        data=dict(channel=request[1],body=msg,scene=scene)
        if request[1]==6:
            target=request.get(4,b'').decode('utf8').strip() if isinstance(request.get(4,b''),bytes) else ''
            uid=fields(request[5]).get(1) if isinstance(request.get(5),bytes) else None
            if not target and (type(uid) is not int or uid<2):
                raise ValueError('Escolha um destinatário online.')
            data['to']=target or uid
        remote(self.origin,'chat',data,self.token)

    def inbox(self,scene):
        # Read only the buffered messages on the game thread.
        from local_protocol import number,blob
        import live_chat
        live_chat.move(self,scene)
        with self.chat_lock:
            queued,self.messages=self.messages,[]
        result=[]
        for m in queued:
            if not live_chat.valid(m,self) or m['channel']==9 and m['scene']!=scene:
                continue
            if m.get('duo'):
                who=number(1,1)+number(2,1)+number(3,1)
                result.append(number(1,1)+number(2,1)+blob(3,'[Dupla] '+m['body'])+
                              blob(4,'S1 Luna')+blob(5,who)+blob(8,b'')+number(9,0)+number(12,0))
                continue
            pid=1 if m['sender']==self.row['id']+1 else m['sender']
            key=number(1,pid)+number(2,1)+number(3,1)
            extra=b''
            if m['channel']==6:
                to=1 if m['to']==self.row['id']+1 else m['to']
                extra=blob(6,m['listener'])+blob(7,number(1,to)+number(2,1)+number(3,1))+blob(10,b'')+number(11,0)
            result.append(number(1,m['channel'])+number(2,1)+blob(3,m['body'])+
                          blob(4,m['nickname'])+blob(5,key)+extra+blob(8,b'')+number(9,0)+number(12,0))
        return result

    def pay_encounter(self):
        if not self.pending_award.is_set():
            return
        self.pending_award.clear()
        import market
        game=LocalProtocol(self.path)
        game.account=self
        battle=game.world().get('last_drop',{})
        if battle:
            market.settle(game,reward=battle['family'])
            self.wallet_changed.set()

    def start(self,diagnostics):
        import time
        import live_chat
        self.diag=diagnostics
        live_chat.start(self)
        if self.last_power is None:
            self.checkpoint.set()
        def run():
            next_save=time.monotonic()+60
            while not self.stop.wait(1):
                if self.pending_award.is_set():
                    try:
                        self.pay_encounter()
                    except (OSError,ValueError) as error:
                        diagnostics.issue('award_sync',reason=type(error).__name__)
                if self.checkpoint.is_set():
                    self.checkpoint.clear()
                    try:
                        self.flush()
                    except (OSError,ValueError) as error:
                        diagnostics.issue('checkpoint',reason=type(error).__name__)
                if time.monotonic()<next_save:
                    continue
                next_save=time.monotonic()+60
                try:
                    import guild
                    guild.query(self)
                except (ValueError,OSError) as error:
                    diagnostics.issue('guild_sync',reason=type(error).__name__)
                try:
                    self.flush()
                except Exception as error:
                    self.error=str(error)
                    diagnostics.issue('save_sync',reason=self.error[:140])
        self.worker=threading.Thread(target=run,daemon=True)
        self.worker.start()

    def finish(self):
        self.stop.set()
        import live_chat
        live_chat.finish(self)
        if self.worker:
            self.worker.join(12)
        try:
            try:
                self.pay_encounter()
            except (OSError,ValueError):
                pass
            self.flush()
            remote(self.origin,'logout',{},self.token)
        except Exception as error:
            print(f'Falha ao finalizar sessão. {error} Cópia em {self.path}',file=sys.stderr)
            if hasattr(self,'diag'):
                self.diag.issue('save_close',reason=str(error)[:140])
            return False
        return True


def prompt_account(origin):
    import tkinter as tk
    from tkinter import ttk
    from queue import SimpleQueue
    root=tk.Tk()
    root.title('S1 Luna • Conta online')
    root.resizable(False,False)
    box=ttk.Frame(root,padding=24)
    box.grid()
    ttk.Label(box,text='S1 Luna',font=('Segoe UI',20,'bold')).grid(row=0,column=0,columnspan=2,sticky='w')
    ttk.Label(box,text=urlsplit(origin).hostname).grid(row=1,column=0,columnspan=2,sticky='w',pady=(0,14))
    signup=tk.BooleanVar(value=False)
    account=[]
    result=SimpleQueue()
    fields=[]
    def toggle():
        for widget in extras:
            if signup.get():
                widget.grid()
            else:
                widget.grid_remove()
        submit.configure(text='Criar conta' if signup.get() else 'Entrar')
        status.set('Use uma senha exclusiva do Luna.' if signup.get() else 'O perfil offline permanece separado.')
    for i,label in enumerate(('Entrar','Criar conta')):
        ttk.Radiobutton(box,text=label,variable=signup,value=bool(i),command=toggle).grid(row=2,column=i,sticky='w',pady=8)
    extras=[]
    for i,label in enumerate(('Usuário','Senha','Repetir senha','Personagem','Classe')):
        a=ttk.Label(box,text=label)
        a.grid(row=i+3,column=0,sticky='w',pady=6)
        if i==4:
            b=ttk.Combobox(box,values=['Água','Fogo','Vento','Relâmpago','Terra'],state='readonly',width=29)
            b.current(1)
        else:
            b=ttk.Entry(box,width=32,show='*' if i in (1,2) else '')
        b.grid(row=i+3,column=1,sticky='w')
        fields.append(b)
        if i>=2:
            extras.extend([a,b])
    status=tk.StringVar()
    ttk.Label(box,textvariable=status,wraplength=342).grid(row=8,column=0,columnspan=2,pady=10,sticky='w')
    def submit_login():
        if submit.instate(['disabled']):
            return
        user,pw,confirm,name,cls=fields
        if signup.get() and pw.get()!=confirm.get():
            status.set('As senhas não coincidem.')
            return
        params=(origin,user.get(),pw.get(),signup.get(),name.get(),cls.current()+1)
        submit.state(['disabled'])
        status.set('Conectando ao Luna…')
        def work():
            try:
                result.put(authenticate(*params))
            except Exception as error:
                result.put(error)
        threading.Thread(target=work,daemon=True).start()
        root.after(80,complete)
    def complete():
        if result.empty():
            root.after(80,complete)
            return
        answer=result.get()
        if isinstance(answer,Exception):
            submit.state(['!disabled'])
            status.set(str(answer)[:150])
        else:
            account.append(answer)
            root.destroy()
    submit=ttk.Button(box,command=submit_login)
    submit.grid(row=9,column=0,columnspan=2,sticky='ew')
    root.bind('<Return>',lambda _event:submit_login())
    if (Path(__file__).parent/'data'/'claim-s1.key').is_file() and origin=='https://luna-s1.corporacaow1capital.workers.dev':
        signup.set(True)
        fields[0].insert(0,'jogadorlocal')
        fields[3].insert(0,'JogadorLocal')
        fields[4].current(0)
        for i in (0,3,4):
            fields[i].configure(state='disabled')
        toggle()
        status.set('Crie a senha para importar o JogadorLocal deste PC. Se a conta já foi ativada, use Entrar.')
        fields[1].focus_set()
    else:
        toggle()
        fields[0].focus_set()
    root.mainloop()
    return account[0] if account else None
