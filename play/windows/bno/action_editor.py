"""Compare MME poses and stage local PNG edits for the existing cache transaction."""
import math
import sqlite3
import time
import tkinter as tk
from tkinter import ttk, filedialog
import zipfile
from hashlib import sha256
from xml.etree.ElementTree import ParseError
from PIL import Image, ImageTk, ImageOps
from . import cosmetics as fx, motion
from .wardrobe import picture, sprites, WINTER, EXTENDED

ERRORS = (ValueError, IndexError, OSError, KeyError, RuntimeError, TypeError, ParseError,
          sqlite3.Error, zipfile.BadZipFile, Image.DecompressionBombError)


class Editor:
    def __init__(self, studio, backup):
        self.studio, self.backup = studio,backup
        self.win = tk.Toplevel(studio.host)
        self.win.title('BNO    /    Animações do cliente')
        self.win.geometry('830x550')
        self.win.minsize(660,490)
        self.win.configure(bg=studio.c['background'])
        self.win.transient(studio.host.winfo_toplevel())
        self.win.grab_set()
        self.run = True
        self.job = None
        self.raw = None
        self.slot = None
        self.fps = 24
        self.index = 0
        self.clock = time.monotonic()
        self.status = tk.StringVar()
        self.timecode = tk.StringVar()
        self.speed = tk.StringVar(value='1×')
        head = self.row()
        studio.label(head,'ANIMAÇÕES',color='gold',bold=True,size=12).pack(side='left')
        studio.label(head,var=self.timecode,color='cyan').pack(side='right')
        top = self.row()
        self.slots = sorted((s for s in studio.rows if s.kind in fx.ANIMATED),
                            key=lambda s:(fx.ANIMATED.index(s.kind),s.key,s.name))
        self.source = self.pick(top,[f'{s.kind}   /   {s.key}'+
             ('   /   direita' if '/right/' in s.name else '') for s in self.slots],self.load,26)
        self.action = self.pick(top,[],self.rewind,25)
        self.pick(top,['0,25×','0,5×','1×','2×'],None,7,self.speed).current(2)
        self.canvas = tk.Canvas(self.win,bg='#0d1f34',highlightthickness=0,height=230)
        self.canvas.pack(fill='both',expand=True,padx=15,pady=6)
        self.canvas.bind('<Configure>',self.draw)
        bar = self.row()
        self.btn(bar,'◀',lambda:self.step(-1))
        self.play = self.btn(bar,'Pausar',self.toggle)
        self.btn(bar,'▶',lambda:self.step(1))
        self.btn(bar,'Exportar poses',self.export)
        self.btn(bar,'Ler ZIP editado',self.load_zip)
        self.btn(bar,'Desfazer modelo',self.undo)
        extra = self.row()
        self.clip = self.pick(extra,sorted(studio.pack.clips),None,21)
        self.btn(extra,'Testar nesta ação',self.try_clip)
        self.btn(extra,'Usar prévia',self.stage,'primary')
        self.btn(extra,'Voltar',self.close)
        studio.label(self.win,var=self.status,wrap=630,color='cyan').pack(anchor='w',padx=15,pady=(4,12))
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.win.bind('<Escape>',lambda _:self.close())
        chosen = next((i for i,s in enumerate(self.slots) if s.key==studio.src.get()
                       and (studio.group.get() not in fx.ACTORS or studio.group.get()==s.kind)),0)
        self.source.current(chosen)
        self.load()
        self.tick()

    def row(self):
        box = tk.Frame(self.win,bg=self.studio.c['background'])
        box.pack(fill='x',padx=15,pady=4)
        return box

    def pick(self,box,labels,callback,width,var=None):
        combo = ttk.Combobox(box,values=labels,state='readonly',width=width,
                             textvariable=var,font=('Segoe UI',10))
        combo.pack(side='left',padx=(0,7),fill='x',expand=True)
        if labels:
            combo.current(0)
        if callback:
            combo.bind('<<ComboboxSelected>>',callback)
        return combo

    def btn(self,box,text,fn,kind='quiet'):
        b = self.studio.button(box,text,fn,kind)
        b.configure(padx=7,pady=6)
        b.pack(side='left',padx=(0,5))
        return b

    def load(self,*_):
        self.raw = None
        self.sizing = None
        self.canvas.delete('all')
        self.action.set('')
        self.action.configure(values=[])
        self.slot = self.slots[self.source.current()]
        try:
            raw = fx.preview_base(self.studio.folder,self.slot,self.backup)
            self.fps,self.ids,self.clips = motion.timeline(raw)
            self.before,self.actions = sprites(raw)
            is_effect = self.slot.kind == 'Efeito'
            clips = self.studio.pack.effect_clips if is_effect else self.studio.pack.clips
            self.clip.configure(values=sorted(clips))
            if clips:
                self.clip.current(0)
            else:
                self.clip.set('')
            self.theme = 0 if is_effect else self.studio.pending['tones'].get(self.slot.key,self.studio.theme.current())
            self.target = None
            if is_effect and self.studio.effects.get() and self.slot.key in self.studio.pack.effects:
                model = fx.model(self.studio.pack.effects[self.slot.key])
                if model[1] != self.actions or model[0].keys() != self.before.keys():
                    raise ValueError('Fases incompatíveis com o efeito')
                self.target = model
            if not is_effect and self.theme in (WINTER,EXTENDED):
                path = self.studio.pack.costumes.get(self.slot.kind+'-'+self.slot.key)
                if path:
                    model = fx.model(path)
                    if model[1]==self.actions and model[0].keys()==self.before.keys():
                        self.target = model
            digest,edits = self.studio.edits.get(self.slot.name,(None,{}))
            self.edits = dict(edits) if digest==sha256(raw).digest() else {}
            self.after = {**(self.target[0] if self.target else self.before),**self.edits}
            names = sorted(self.clips,key=lambda n:(n not in ('C_idle','idle_0'),n))
            if self.theme==EXTENDED and not self.target and self.slot.kind in ('Vila','Luta') and self.slot.key.startswith(('10','11','13','19')):
                tile = self.studio.pack.fabrics.get(str(int(self.slot.key)%6))
                if tile:
                    self.target = motion.embroidery(raw,fx.limited(tile))
                    if self.target:
                        self.after = {**self.target[0],**self.edits}
            self.action.configure(values=names)
            self.action.current(0)
            self.raw = raw
            self.rewind()
            self.status.set(f'{len(self.ids)} imagens   •   {len(names)} ações   •   '
                            'A velocidade controla só a prévia. Uma imagem pode participar de várias ações.')
        except ERRORS as e:
            self.status.set('Não foi possível abrir este modelo. '+str(e)[:95])

    def rewind(self,*_):
        self.index = 0
        self.clock = time.monotonic()
        self.draw()

    def tick(self):
        if self.raw and self.run:
            now = time.monotonic()
            speed = float(self.speed.get()[:-1].replace(',','.'))
            steps = int((now-self.clock)*self.fps*speed)
            if steps:
                self.index = (self.index+steps)%self.clips[self.action.get()][0]
                self.clock += steps/(self.fps*speed)
                self.draw()
        self.job = self.win.after(20 if self.run else 90,self.tick)

    def toggle(self):
        self.run = not self.run
        self.clock = time.monotonic()
        self.play.config(text='Pausar' if self.run else 'Reproduzir')

    def step(self,n):
        if self.raw:
            if self.run:
                self.toggle()
            self.index = (self.index+n)%self.clips[self.action.get()][0]
            self.draw()

    def draw(self,*_):
        if not self.raw:
            return
        w,h = self.canvas.winfo_width(),self.canvas.winfo_height()
        if min(w,h)<50:
            return
        length,layers = self.clips[self.action.get()]
        self.canvas.delete('all')
        self.images = []
        self.canvas.create_line(w//2,0,w//2,h,fill='#285172')
        ids = []
        if getattr(self,'sizing',None)!=(id(layers),w,h):
            xs,ys = [],[]
            for _,_,num,dx,dy,ax,ay,sx,sy,deg,_ in layers:
                png = self.before[self.ids[num]]
                iw,ih = int.from_bytes(png[16:20],'big'),int.from_bytes(png[20:24],'big')
                c,s = math.cos(math.radians(deg)),math.sin(math.radians(deg))
                for u in (ax,ax+iw):
                    for v in (ay,ay+ih):
                        xs.append(dx+c*sx*u-s*sy*v)
                        ys.append(dy+s*sx*u+c*sy*v)
            self.scale = min((h-64)/max(55,max(ys)-min(ys)),(w/2-34)/max(55,max(xs)-min(xs)),4)
            self.left,self.bottom = (max(xs)+min(xs))*.5,max(ys)
            self.sizing = (id(layers),w,h)
        scale = self.scale
        for x,title,frames in [(w//4,'ORIGINAL',self.before),(w*3//4,'PRÉVIA',self.after)]:
            self.canvas.create_text(x,19,text=title,fill='#93e4dc',font=('Segoe UI',10,'bold'))
            self.canvas.create_line(x-w//5,h-34,x+w//5,h-34,fill='#43607e')
            for start,end,num,dx,dy,ax,ay,sx,sy,deg,alpha in layers:
                if not start<=self.index<end or not sx or not sy or alpha<=0:
                    continue
                if num not in ids:
                    ids.append(num)
                im = picture(frames[self.ids[num]]).convert('RGBA')
                iw,ih = round(abs(im.width*scale*sx)),round(abs(im.height*scale*sy))
                if not min(iw,ih) or max(iw,ih)>1800:
                    continue
                if sx<0:
                    im = ImageOps.mirror(im)
                if sy<0:
                    im = ImageOps.flip(im)
                im = im.resize((iw,ih),Image.Resampling.BILINEAR)
                if alpha<1:
                    im.putalpha(im.getchannel('A').point(lambda a:int(a*alpha)))
                if deg:
                    im = im.rotate(-deg,expand=True)
                photo = ImageTk.PhotoImage(im)
                self.images.append(photo)
                c,s = math.cos(math.radians(deg)),math.sin(math.radians(deg))
                u,v = ax*sx*scale+math.copysign(iw/2,sx),ay*sy*scale+math.copysign(ih/2,sy)
                self.canvas.create_image(x+(dx-self.left)*scale+c*u-s*v,
                    h-34+(dy-self.bottom)*scale+s*u+c*v,image=photo)
        self.timecode.set(f'{self.fps:g} FPS   /   {self.index+1} de {length}   /   PNG '+', '.join(map(str,ids))[:42])

    def export(self):
        if not self.raw:
            return
        name = filedialog.asksaveasfilename(parent=self.win,defaultextension='.zip',
                  initialfile=f'{self.slot.kind}-{self.slot.key}-poses.zip',filetypes=[('Projeto','*.zip')])
        if name:
            try:
                motion.export_project(name,self.raw)
                self.status.set('Projeto original exportado. Edite os PNGs mantendo medidas, nomes e poses.json.')
            except ERRORS as e:
                self.status.set(str(e)[:110])

    def test_changes(self,changes):
        if self.slot.kind == 'Efeito':
            motion.validate_effect_edits(self.actions, self.action.get(), changes)
        pending = {**self.edits,**changes}
        data,_,_ = motion.compose(self.raw,self.target,pending)
        self.after,_ = sprites(data)
        self.edits = pending
        affected = [name for name,seq in self.actions.items() if not changes.keys().isdisjoint(seq)]
        self.status.set(f'{len(changes)} poses nesta edição, compartilhadas por {len(affected)} ações. '
                        'Revise e clique em Usar prévia para incluir na fila.')
        self.rewind()

    def load_zip(self):
        if not self.raw:
            return
        path = filedialog.askopenfilename(parent=self.win,filetypes=[('Projeto','*.zip')])
        if path:
            try:
                self.test_changes(motion.read_project(path,self.raw))
            except ERRORS as e:
                self.status.set('Projeto recusado. '+str(e)[:100])

    def try_clip(self):
        if not self.raw or not self.clip.get():
            return
        try:
            is_effect = self.slot.kind == 'Efeito'
            packs = self.studio.pack.effect_clips if is_effect else self.studio.pack.clips
            frames,actions = fx.model(packs[self.clip.get()])
            seq = next(iter(actions.values()),[])
            transplant = motion.effect_transplant if is_effect else motion.transplant
            self.test_changes(transplant(self.raw,self.action.get(),[frames[k] for k in seq]))
        except ERRORS as e:
            self.status.set('Sequência recusada. '+str(e)[:100])

    def stage(self):
        if self.raw and self.edits:
            if self.slot.kind != 'Efeito' and (self.theme not in (0,WINTER,EXTENDED) or
                    self.slot.key in self.studio.pending['swaps']):
                self.status.set('Use Original ou Natal e retire a troca de modelo antes de editar esta ação.')
                return
            self.studio.edits[self.slot.name] = (sha256(self.raw).digest(),self.edits.copy())
            self.status.set('Na fila. Volte ao editor e escolha Aplicar ao cache com o jogo fechado.')
        else:
            self.status.set('Teste uma sequência ou leia um projeto editado primeiro.')

    def undo(self):
        self.studio.edits.pop(self.slot.name,None)
        self.load()
        self.status.set('Edições deste modelo retiradas da fila. Para reverter o cache, use Restaurar tudo.')

    def close(self):
        if self.job is not None:
            self.win.after_cancel(self.job)
        self.studio.message.set(f'{len(self.studio.edits)} modelos com poses na fila. Confira o relatório antes de aplicar.')
        self.win.destroy()
