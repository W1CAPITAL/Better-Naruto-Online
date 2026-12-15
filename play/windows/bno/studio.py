"""Editor for local art used by the online client."""
from collections import Counter
import json
from pathlib import Path
import queue
from . import action_editor, source_import
from central_br import recover_maps
import sys
import tkinter as tk
from tkinter import filedialog,messagebox,ttk
from PIL import Image,ImageTk,ImageOps
from . import cosmetics as fx
from .cache_export import cache_locations
from .core import user_data_dir
from .wardrobe import WINTER,EXTENDED,THEMES,MAPS,grade,picture,sprites

ALL = 'Todos'
MIX = 'Luta e vila'
CATEGORIES = (MIX,'Luta','Vila','Veste','Ficha','Retrato')


def asset_root():
    base = Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]
    return base/'Arte'


class Studio:
    def __init__(self,app,colors):
        self.app,self.c,self.host = app,colors,app.content
        self.pack = fx.Pack(asset_root())
        self.pending = {'swaps':{},'tones':{},'arenas':{},'tracks':{}}
        self.profiles,self.rows,self.log = [],[],[]
        self.photos = []
        self.folder = None
        self.busy = False
        self.seq = 0
        self.edits = {}
        self.preview_job = None
        self.cache_job = None
        self.message = tk.StringVar(value='Procurando recursos locais…')
        self.info = tk.StringVar()
        self.style()
        top = self.line(self.host)
        self.profile = self.combo(top,[],self.select_profile,24)
        self.profile.pack(side='left')
        self.button(top,'Atualizar',self.refresh).pack(side='left',padx=6)
        self.button(top,'Localizar cache',self.browse).pack(side='left')
        self.button(top,'Animações e efeitos',self.animations).pack(side='left',padx=6)
        self.button(top,'Jogar online',app.on_play,'primary').pack(side='right')
        self.label(self.host,var=self.info,color='cyan').pack(anchor='w',pady=(5,6))
        foot = self.line(self.host,'bottom')
        self.host.bind('<Destroy>',self.cancel_cache_refresh,add='+')
        self.button(foot,'Aplicar escolhas',self.commit).pack(side='left')
        self.button(foot,'Restaurar tudo',lambda:self.commit(True)).pack(side='left',padx=7)
        self.button(foot,'Relatório',self.report).pack(side='left')
        self.button(foot,'Importar fontes ZIP',self.import_sources).pack(side='left',padx=7)
        self.button(foot,'Instalar mapas ZIP',self.install_map_review).pack(side='left')
        self.button(foot,'Limpar cache',app.on_clear_cache).pack(side='left',padx=7)
        if self.pack.winter.is_dir():
            self.button(foot,'Natal',self.christmas).pack(side='left',padx=7)
        self.button(foot,'Limpar escolhas',self.reset).pack(side='right')
        self.label(self.host,var=self.message,color='muted',wrap=705).pack(side='bottom',anchor='w',pady=6)
        box = tk.Frame(self.host,bg=colors['background'])
        box.pack(fill='both',expand=True)
        box.grid_columnconfigure((0,1),weight=1,uniform='card')
        box.grid_rowconfigure(0,weight=1)
        left = self.card(box,0,'01    Cenários e trilha')
        right = self.card(box,1,'02    Ninjas e vestes')
        self.scene_from,self.scene_to = self.pair(left,'Fundo de batalha',self.scene_change)
        self.scene_to.configure(values=self.pack.options())
        winter = self.pack.winter.is_dir()
        self.scene_to.set(fx.NATAL if winter else fx.SAME)
        self.arena_canvas = self.canvas(left,113)
        self.maps = self.single(left,'Mapas e vilas',MAPS)
        self.maps.current(WINTER if winter else 0)
        self.song_from,self.song = self.pair(left,'Música do jogo',self.song_change)
        self.song.configure(values=[fx.SAME,*self.pack.tracks])
        self.song.set(fx.SAME)
        self.effects = tk.BooleanVar(value=False)
        self.effects_button = tk.Checkbutton(left,text='Efeitos e cenas • Natal',variable=self.effects,
            bg=left['bg'],fg=self.c['cyan'],selectcolor=self.c['background'],activebackground=left['bg'],
            activeforeground=self.c['text'],font=('Segoe UI',10),anchor='w',highlightthickness=0)
        if self.pack.effects:
            self.effects_button.pack(anchor='w',pady=(6,0))
        self.label(right,'Traje ou cor geral       /    Por personagem').pack(anchor='w',pady=(5,2))
        line = self.line(right)
        self.theme = self.combo(line,THEMES,self.preview,13)
        self.theme.pack(side='left',fill='x',expand=True,padx=(0,6))
        self.tone = self.combo(line,['Usar geral',*THEMES],self.actor_change,14)
        self.tone.pack(side='left',fill='x',expand=True)
        self.theme.current(WINTER if winter else 0)
        self.group = self.single(right,'Ver modelos por categoria',CATEGORIES,self.load_actors)
        self.src,self.dest = self.pair(right,'Trocar aparência    •    original → substituto',self.actor_change)
        self.actor_canvas = self.canvas(right,115)
        self.queue_text = tk.StringVar(value='Sem troca de modelo')
        self.label(right,var=self.queue_text,color='cyan',wrap=340).pack(anchor='w',pady=(3,0))
        self.refresh()

    def _run_asset_import(self, title, worker, success):
        if self.busy or self.app.launching or self.app.editing_media or self.app.visual_busy:
            self.message.set('Aguarde a operação atual terminar.')
            return
        try:
            fx.ensure_idle()
        except ValueError as err:
            self.message.set(str(err))
            return
        self.busy = self.app.editing_media = True
        self.profile.configure(state='disabled')
        self.set_controls('disabled')
        self.message.set(title + ' • não feche o launcher até terminar.')

        def done(value,err):
            self.busy = self.app.editing_media = False
            self.profile.configure(state='readonly')
            self.set_controls('readonly')
            if err:
                self.message.set(str(err) if isinstance(err,(ValueError,OSError)) else
                                 'Falha ao importar os arquivos selecionados.')
            else:
                self.message.set(success(value))
                self.refresh(keep=True)

        self.app._background(worker,done)

    def import_sources(self):
        if self.busy:
            return
        paths = filedialog.askopenfilenames(
            title='Selecione os ZIPs OSSIA, Kaguya e/ou Scraper do Naruto Online',
            filetypes=[('Arquivos ZIP','*.zip'),('Todos os arquivos','*.*')])
        if not paths:
            return
        self._run_asset_import(
            'Importando modelos, retratos, efeitos e músicas',
            lambda:source_import.import_archives(paths,asset_root()),
            lambda result:(
                'Importação concluída • '
                f"{result['models'].get('imported',0)} modelos • "
                f"{result['portraits'].get('imported',0)} retratos • "
                f"{result['effects'].get('imported',0)} efeitos • "
                f"{result['maps'].get('imported',0)} blocos de mapa • "
                f"{result['tracks'].get('imported',0)} trilhas • "
                'conflitos preservados, veja Arte/importacao-fontes.json'
            )
        )

    def install_map_review(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(
            title='Selecione BNO-Mapas-Revisao-07.zip',
            filetypes=[('Revisão de mapas BNO','*.zip'),('Todos os arquivos','*.*')])
        if not path:
            return
        self._run_asset_import(
            'Instalando blocos recuperados da revisão de mapas',
            lambda:recover_maps.install_review_tiles(path,asset_root()),
            lambda result:(
                f"Mapas revisados • {result['imported']} blocos instalados • "
                f"{result['unchanged']} já presentes • {result['conflicts']} conflitos preservados"
            )
        )

    def animations(self):
        if self.busy:
            return
        if not any(s.kind in fx.ANIMATED for s in self.rows):
            self.message.set('Carregue uma luta ou vila no cliente e atualize o cache.')
            return
        action_editor.Editor(self,user_data_dir()/'arte.sqlite3')

    def style(self):
        c = self.c
        st = ttk.Style(self.host)
        st.configure('Bno.TCombobox',padding=4,arrowsize=14)
        st.map('Bno.TCombobox',fieldbackground=[('readonly','#F0F5FA')],
               foreground=[('readonly',c['background'])],
               selectforeground=[('readonly',c['background'])],
               selectbackground=[('readonly','#F0F5FA')])

    def card(self,box,col,title):
        card = self.app._card(box,padx=14,pady=10)
        card.grid(row=0,column=col,sticky='nsew',padx=(0,5) if not col else (5,0))
        self.label(card,title,'gold',11,True).pack(anchor='w')
        return card

    def line(self,box,side='top'):
        frame = tk.Frame(box,bg=box['bg'])
        frame.pack(side=side,fill='x')
        return frame

    def button(self,parent,text,command,kind='quiet'):
        btn = self.app._button(parent,text,command,kind)
        btn.config(padx=11,pady=8)
        return btn

    def label(self,box,text='',color='text',size=9,bold=False,var=None,wrap=0):
        return tk.Label(box,text=text,textvariable=var,bg=box['bg'],fg=self.c[color],
                        wraplength=wrap,justify='left',anchor='w',
                        font=('Segoe UI',size,'bold' if bold else 'normal'))

    def combo(self,box,values,fn=None,width=10):
        w = ttk.Combobox(box,values=values,width=width,state='readonly',style='Bno.TCombobox',
                         font=('Segoe UI',10),height=14)
        if values:
            w.current(0)
        if fn:
            w.bind('<<ComboboxSelected>>',fn)
        return w

    def single(self,box,title,values,fn=None):
        self.label(box,title).pack(anchor='w',pady=(5,2))
        w = self.combo(box,values,fn)
        w.pack(fill='x')
        return w

    def pair(self,box,title,fn):
        self.label(box,title).pack(anchor='w',pady=(5,2))
        row = self.line(box)
        a,b = self.combo(row,[],fn,11),self.combo(row,[],fn,15)
        a.pack(side='left',fill='x',expand=True,padx=(0,6))
        b.pack(side='left',fill='x',expand=True)
        return a,b

    def canvas(self,box,h):
        c = tk.Canvas(box,height=h,width=10,bg=self.c['background'],highlightthickness=0)
        c.pack(fill='x',pady=(6,0))
        c.bind('<Configure>',self.preview)
        return c

    def browse(self):
        if self.busy:
            return
        folder = filedialog.askdirectory(title='Pasta Browers/Cache ou pasta Cache do perfil')
        if folder:
            self.app.settings['cache_path'] = folder
            self.app._save_settings()
            self.refresh()

    def cancel_cache_refresh(self,event=None):
        if (event is None or event.widget is self.host) and self.cache_job is not None:
            self.host.after_cancel(self.cache_job)
            self.cache_job = None

    def refresh(self,keep=False):
        if self.busy:
            return
        self.cancel_cache_refresh()
        self.seq += 1
        ticket = self.seq
        installation = self.app.install_path.get().strip()
        preferred = self.app.settings.get('cache_path')
        self.pack = fx.Pack(asset_root())
        self.song.configure(values=[fx.SAME,*self.pack.tracks])
        self.scene_to.configure(values=self.pack.options())
        self.rows = []
        self.folder = None
        if not keep:
            self.message.set('Lendo apenas os recursos gráficos e de áudio…')
        def read():
            roots = cache_locations(installation,preferred)
            profiles,failed = fx.scan_locations(roots)
            return roots,profiles,failed

        def done(result,err):
            if not self.host.winfo_exists() or ticket!=self.seq:
                return
            old_folder = self.profile.current()
            roots,self.profiles,failed = result or ((),[],0)
            names = [f'Perfil {i+1}   •   {len(rows)} arquivos' for i,(_,rows) in enumerate(self.profiles)]
            self.profile.configure(values=names)
            empty = 'Cache em uso' if failed or err else 'Aguardando recursos' if roots else 'Cache não localizado'
            self.profile.set(names[old_folder if 0<=old_folder<len(names) else 0] if names else empty)
            self.select_profile(keep=keep)
            if not self.profiles and not keep:
                if failed or err:
                    self.message.set('O cache está em uso ou inacessível. O BNO tenta novamente ao fechar o jogo.')
                elif roots:
                    self.message.set('Cache localizado. Visite uma vila ou batalha para o cliente carregar os modelos.')
                else:
                    self.message.set('Aguardando o cliente criar o cache. O BNO busca novamente com o jogo aberto.')
            if self.app.game_process_id and not any(s.kind in fx.ACTORS for s in self.rows):
                self.cache_job = self.host.after(6000,self.refresh)
        self.app._background(read,done)

    def select_profile(self,event=None,keep=False):
        if self.busy:
            return
        if event is not None:
            self.reset()
            self.log = []
        i = self.profile.current()
        self.folder,self.rows = self.profiles[i] if 0<=i<len(self.profiles) else (None,[])
        counts = Counter(s.kind for s in self.rows)
        self.info.set(f"{counts['Arena']} fundos  /  {counts['Barreira']} barreiras  /  {counts['Mapa']} blocos  /  {counts['Luta']} luta  /  "
                      f"{counts['Vila']} vila  /  {counts['Provador']} provador  /  {counts['Ícone']} PNGs  /  {sum(s.kind=='Efeito' and (s.key in self.pack.effects or s.key in self.pack.jutsus) for s in self.rows)} efeitos  /  {counts['Música']} faixas")
        for w,kind in ((self.scene_from,'Arena'),(self.song_from,'Música')):
            w.configure(values=[ALL,*sorted({s.key for s in self.rows if s.kind==kind})])
            w.current(0)
        if not keep:
            self.message.set(('Feche o cliente antes de aplicar. O BNO guarda os originais para restauração.'
                              if self.rows else 'Entre no jogo, visite a vila e uma luta, feche o cliente e clique em Atualizar.'))
        self.scene_change()
        self.song_change()
        self.load_actors()

    def assign(self,event,src,dst,field):
        choices = self.pending[field]
        if event is not None and event.widget is dst:
            if src.get()==ALL:
                choices.clear()
            choices[src.get()] = dst.get()
        else:
            dst.set(choices.get(src.get(),choices.get(ALL,dst.get() if src.get()==ALL else fx.SAME)))

    def scene_change(self,event=None):
        self.assign(event,self.scene_from,self.scene_to,'arenas')
        if ALL not in self.pending['arenas']:
            self.pending['arenas'][ALL] = self.scene_to.get()
        self.preview()

    def song_change(self,event=None):
        self.assign(event,self.song_from,self.song,'tracks')
        self.pending['tracks'].setdefault(ALL,fx.SAME)

    def load_actors(self,event=None):
        category = self.group.get()
        kinds = ('Vila','Luta') if category==MIX else (category,)
        self.sources = {s.key:s for s in self.rows if s.kind in kinds and
                        (s.key.startswith('13') if category=='Veste' else True)}
        if category=='Veste':
            self.sources.update({s.key:s for s in self.rows if s.key.startswith('13') and s.kind in fx.ACTORS})
        self.sample_models = {}
        if not self.sources:
            for tag in self.pack.costumes:
                kind,_,key = tag.partition('-')
                if (kind in kinds or (category=='Veste' and kind in fx.ACTORS and key.startswith('13'))) and key.isdigit():
                    self.sample_models.setdefault(key,kind)
        ids = sorted(self.sources or self.sample_models)
        self.src.configure(values=ids)
        self.src.set('13104402' if '13104402' in ids else ids[0] if ids else '')
        self.actor_change()

    def actor_change(self,event=None):
        src = self.src.get()
        readonly = src in self.sources
        self.dest.configure(state='readonly' if readonly else 'disabled')
        self.tone.configure(state='readonly' if readonly else 'disabled')
        if src in self.sample_models:
            self.dest.set(fx.SAME)
            self.queue_text.set('Prévia do pacote. A aplicação está disponível após localizar o modelo no cache.')
            self.preview()
            return
        if event is not None and event.widget is self.tone:
            if not src or not self.tone.current():
                self.pending['tones'].pop(src,None)
            else:
                self.pending['tones'][src] = self.tone.current()-1
        elif event is not None and event.widget is self.dest:
            if self.dest.get()==fx.SAME:
                self.pending['swaps'].pop(src,None)
            elif src:
                self.pending['swaps'][src] = self.dest.get()
        else:
            cat = self.group.get()
            kinds = {s.kind for s in self.rows if s.key==src}
            if cat in fx.ACTORS:
                kinds = {cat}
            ids = {k for kind,k in self.pack.models if kind in kinds}
            ids.update(tag.partition('-')[2] for tag in self.pack.costumes
                       if tag.partition('-')[0] in kinds and tag.partition('-')[2].isdigit())
            ids.update(s.key for s in self.rows if s.kind in kinds and s.kind in fx.ACTORS)
            if cat=='Retrato':
                ids = set(self.pack.faces)
            if cat=='Veste':
                ids = {k for k in ids if k.startswith('13')}
                if 'Veste' in kinds:
                    ids.update(self.pack.outfits)
            self.dest.configure(values=[fx.SAME,*sorted(ids-{src})])
            self.dest.set(self.pending['swaps'].get(src,fx.SAME))
        self.tone.current(1+self.pending['tones'].get(src,-1))
        count = len(self.pending['swaps'])
        self.queue_text.set(f'{count} troca(s) por ID • Só as poses compatíveis mudam.' if count
                            else 'Natal usa as artes disponíveis para cada ID e mantém os demais.' if self.theme.current()==WINTER else 'Escolha dois IDs para trocar as poses compatíveis.')
        self.preview()

    def preview(self,event=None):
        if self.preview_job:
            self.host.after_cancel(self.preview_job)
        self.preview_job = self.host.after(70,self.draw)

    def actor(self,key,kind,mode):
        kinds = [kind]+[v for v in fx.ACTORS if v!=kind] if kind in fx.ACTORS else []
        if mode in (WINTER,EXTENDED):
            mode=0
            path=self.pack.costumes.get(f'{kind}-{key}')
            if path:
                frames,actions=fx.model(path)
                seq=actions.get('C_idle') or actions.get('idle_0') or next(iter(actions.values()))
                return picture(frames[seq[0]])
            path=self.pack.winter/kind/f'{key}.png'
            if path.is_file():
                return picture(fx.limited(path))
        for k in kinds:
            slot = next((s for s in self.rows if s.key==key and s.kind==k),None)
            if slot:
                frames,actions = sprites(fx.read_slot(self.folder,slot))
            elif (k,key) in self.pack.models:
                frames,actions = fx.model(self.pack.models[k,key])
            else:
                continue
            seq = actions.get('C_idle') or actions.get('idle_0') or next(iter(actions.values()))
            return grade(picture(frames[seq[0]]),mode)
        p = self.pack.faces.get(key) or self.pack.outfits.get(key)
        if p:
            return grade(picture(fx.limited(p)),mode)
        slot = self.sources.get(key)
        if slot:
            return grade(picture(fx.read_slot(self.folder,slot)),mode)

    def draw(self):
        self.preview_job = None
        self.photos = []
        def put(canvas,x,y,im,limit):
            if im is None:
                return
            im = ImageOps.contain(im.convert('RGBA'),limit,Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(im)
            self.photos.append(photo)
            canvas.create_image(x,y,image=photo)
        a,b = self.arena_canvas,self.actor_canvas
        for v in (a,b):
            v.delete('all')
        w = max(50,a.winfo_width())
        try:
            code = self.scene_from.get()
            if code==ALL:
                code = next((s.key for s in self.rows if s.kind=='Arena'),'30013')
            name = self.pack.scene(code,self.scene_to.get())
            if name in self.pack.arenas:
                im = picture(fx.limited(self.pack.arenas[name]))
                photo = ImageTk.PhotoImage(ImageOps.fit(im.convert('RGB'),(w,113)))
                self.photos.append(photo)
                a.create_image(w//2,56,image=photo)
            a.create_rectangle(0,88,w,114,fill='#091321',outline='')
            a.create_text(10,101,anchor='w',text=f'Prévia · {code} / {name}',fill=self.c['cyan'],font=('Segoe UI',9,'bold'))
            w = max(50,b.winfo_width())
            key = self.src.get()
            if not key:
                b.create_text(w//2,55,text='Nenhum modelo nesta categoria',fill=self.c['muted'])
                return
            if key in self.sample_models:
                put(b,w//2,46,self.actor(key,self.sample_models[key],WINTER),(max(1,w-22),86))
                b.create_text(w//2,102,text=f'{key} • Prévia do pacote',fill=self.c['muted'],font=('Segoe UI',9))
                return
            kind = self.sources[key].kind
            dst = self.dest.get() if self.dest.get()!=fx.SAME else key
            put(b,w//4,46,self.actor(key,kind,0),(max(1,w//2-22),86))
            put(b,w*3//4,46,self.actor(dst,kind,self.pending['tones'].get(key,self.theme.current())),(max(1,w//2-22),86))
            for x,t in ((w//4,f'Cache · {key}'),(w*3//4,f'Prévia da arte · {dst}')):
                b.create_text(x,102,text=t,fill=self.c['muted'],font=('Segoe UI',9))
            b.create_text(w//2,52,text='→',font=('Segoe UI',17),fill=self.c['gold'])
        except Exception:
            b.create_text(w//2,55,text='Prévia indisponível',fill=self.c['muted'])

    def christmas(self):
        if self.busy:
            return
        self.scene_from.set(ALL)
        self.pending['arenas'] = {ALL:fx.NATAL}
        self.scene_to.set(fx.NATAL)
        self.maps.current(WINTER)
        self.effects.set(False)
        self.theme.current(WINTER)
        self.preview()
        self.message.set('Natal selecionado. As trocas por ID têm prioridade. Clique em Aplicar ao cache.')

    def reset(self):
        if self.busy:
            return
        self.pending = {'swaps':{},'tones':{},'arenas':{ALL:fx.SAME},'tracks':{ALL:fx.SAME}}
        self.edits.clear()
        self.effects.set(False)
        self.maps.current(0)
        self.theme.current(0)
        self.scene_change()
        self.song_change()
        self.actor_change()
        self.message.set('Seleção limpa. Use Restaurar tudo para retirar as mudanças já gravadas.')

    def report(self):
        try:
            coverage = (user_data_dir()/'visual-br.txt').read_text(encoding='utf-8').splitlines()
        except (OSError,UnicodeError):
            coverage = ['Ainda sem relatório de preparo.']
        text = self.log or [f'{s.kind}   {s.key}' for s in self.rows]
        labels = {'swaps':'Modelo','tones':'Cor','arenas':'Fundo','tracks':'Faixa'}
        rules = ['Efeitos • '+('Natal' if self.effects.get() else 'Manter'),'Mapas • '+self.maps.get(),'Traje geral • '+self.theme.get()]+[f'{labels[group]}  {k}  →  {THEMES[v] if group=="tones" else v}'
                 for group,items in self.pending.items() for k,v in items.items()]
        rules.extend('Animação   '+key.rsplit('/',1)[-1]+'   •   '+str(len(v[1]))+' poses' for key,v in self.edits.items())
        win = tk.Toplevel(self.host)
        win.title('BNO   /   Relatório de arte')
        win.geometry('515x430')
        box = tk.Text(win,bg=self.c['background'],fg=self.c['text'],font=('Consolas',10),padx=15,pady=12)
        box.pack(expand=True,fill='both')
        box.insert('1.0','\n'.join(['ÚLTIMO PREPARO AUTOMÁTICO',*coverage,'','ESCOLHAS ATUAIS',*rules,'','ÚLTIMA OPERAÇÃO OU INVENTÁRIO',*text]))
        box.config(state='disabled')

    def set_controls(self,state):
        self.effects_button.configure(state='disabled' if state=='disabled' else 'normal')
        for w in (self.scene_from,self.scene_to,self.song_from,self.song,self.maps,self.theme,
                  self.tone,self.group,self.src,self.dest):
            w.configure(state=state)

    def commit(self,restore=False):
        if self.busy or self.app.launching or self.app.editing_media or self.app.visual_busy or not self.rows:
            self.message.set('Aguarde a leitura ou localize o cache do cliente fechado.')
            return
        try:
            fx.ensure_idle()
        except ValueError as err:
            self.message.set(str(err))
            return
        job = {k:v.copy() for k,v in self.pending.items()}
        job['arena'] = job['arenas'].pop(ALL,fx.SAME)
        job['music'] = job['tracks'].pop(ALL,fx.SAME)
        job.update(edits=self.edits.copy(),theme=self.theme.current(),map=self.maps.current(),effects=self.effects.get())
        title = 'Restaurar os originais' if restore else 'Aplicar as mudanças'
        msg = ('Recupera os recursos do perfil que ainda correspondem à cópia alterada.'
               if restore else 'Altera imagem, vídeo e áudio selecionados no cache deste perfil. '
               'O BNO guarda uma cópia antes de gravar. O cliente pode baixar o original outra vez. '
               'A música pode ser cortada para caber. Confira as regras do jogo antes de usar.')
        if not messagebox.askokcancel(title,msg+'\n\nMantenha o jogo fechado até o fim.',parent=self.host):
            return
        self.profile.configure(state='disabled')
        self.host.focus_set()
        self.app.editing_media = self.busy = True
        self.host.grab_set()
        self.set_controls('disabled')
        folder,rows,pack = self.folder,self.rows,self.pack
        q = queue.SimpleQueue()
        def show():
            if not self.busy:
                return
            while not q.empty():
                n,total,label = q.get()
                self.message.set(f'{label}   •   {n} de {total}   /   Deixe o cliente fechado.')
            if self.busy:
                self.host.after(115,show)
        show()
        def done(value,err):
            self.host.grab_release()
            self.set_controls('readonly')
            self.profile.configure(state='readonly')
            self.app.editing_media = self.busy = False
            while not q.empty():
                q.get()
            if err:
                self.message.set(str(err) if isinstance(err,(ValueError,RuntimeError)) else
                                 'Falha ao acessar o cache. Feche o jogo, atualize e confira a pasta.')
            else:
                if restore:
                    self.edits.clear()
                # A manual theme or restore is an explicit preference.
                if restore or value[0]['Total']:
                    self.app.auto_festival.set(False)
                    self.app._visual_idle_text()
                    self.app._save_settings()
                stats,details = value
                self.log = [*(f'{k}   {v}' for k,v in stats.items()),'',*details]
                msg = ('Restaurados' if restore else 'Alterados')+f"   {stats['Total']} arquivos   /   {stats['Ignorados']} ignorados"
                if not restore:
                    msg += f"   /   {stats['Poses trocadas']} poses trocadas"
                self.message.set(msg+('   •   Automático desligado.' if not self.app.auto_festival.get() else '   •   Veja o relatório.'))
                self.app._log(msg)
            self.refresh(keep=True)
        self.app._background(lambda:fx.apply(folder,rows,user_data_dir()/'arte.sqlite3',pack,job,
                                            restore,lambda *v:q.put(v)),done)
