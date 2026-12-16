"""A última lanterna • solo campaign for the Windows launcher."""
from __future__ import annotations

import math
import sqlite3
import time
import tkinter as tk
from tkinter import simpledialog, messagebox

from . import sprite_bank
from .campaign import Journey, Slots, COUNT, REGIONS, HEROES, FOES, SKILLS, GEAR, ENDING
from .core import user_data_dir
from .scene import Stage, play, INK, NAVY, BLUE, LINE, CREAM, MUTED, GOLD, MINT, PINK, VIOLET, DARK

ROUTES = (
    ((132,389),(316,277),(531,426),(723,309)),
    ((118,291),(299,447),(508,312),(714,427)),
    ((134,432),(320,318),(537,448),(725,265)),
)
LIGHTS = (
    ((108,238),(382,526),(575,238)),
    ((173,514),(358,232),(628,539)),
    ((136,238),(402,534),(666,412)),
)
ALLY_X = (411,113,258)
BATTLEFIELDS = ("valley.webp","area1","sprites/canion.webp")


class OfflineGame(Stage):
    def __init__(self, app, assets):
        self.app = app
        self.outfit = "rosa" if app.settings.get("campaign_outfit") == "rosa" else "rubi"
        self.facing = 0
        self.right = False
        self.key_step = 0
        self.idle_job = None
        self.slots = Slots(user_data_dir())
        c = tk.Canvas(app.content,highlightthickness=0,bg=DARK,takefocus=1)
        super().__init__(c,assets)
        c.pack(fill="both",expand=True)
        self.job = self.resize_job = None
        self.zoom = False
        self.last_report = ""
        self.hint = ""
        self.resume()
        c.bind("<Configure>", self.resize)
        c.bind("<Map>", lambda e: self.enter())
        c.bind("<Unmap>", lambda e: self.pause())
        c.bind("<Motion>",lambda e:c.configure(cursor="hand2" if self.find(e) else ""))
        c.bind("<Button-1>",self.click)
        c.bind("<Button-3>",self.teleport)
        c.bind("<KeyPress>",self.key)

    @property
    def game(self):
        return self.slots.game

    @property
    def region(self):
        return min(2,self.stage//4)

    def resume(self):
        self.stage = self.game.battle.stage if self.game.battle else self.game.cleared
        self.page = "fight" if self.game.battle else ("intro" if not self.game.cleared else "map")
        self.pos = self.node()
        self.hint = self.last_report = ""

    def node(self):
        return (740,328) if self.stage==COUNT else ROUTES[self.region][self.stage%4]

    def sound(self,*notes):
        if self.game.sound:
            play(*notes,speed=self.game.speed)

    def enter(self):
        self.canvas.focus_set()
        self.resize()

    def pause(self):
        for name in ("job","resize_job","idle_job"):
            if getattr(self,name,None):
                self.canvas.after_cancel(getattr(self,name))
                setattr(self,name,None)

    def resize(self, event=None):
        self.pause()
        self.resize_job = self.canvas.after(65,self.draw)

    def draw(self):
        self.pause()
        if not self.canvas.winfo_ismapped() or self.canvas.winfo_width()<10:
            return
        self.layout()
        self.box(0,0,1280,720,INK)
        getattr(self,"draw_"+self.page)()
        self.header()

    def show(self,page):
        self.hint = ""
        self.page = page
        self.draw()

    def fullscreen(self):
        if not self.zoom:
            self.window_state = self.app.root.state()
        self.zoom = not self.zoom
        self.app.root.attributes("-fullscreen",self.zoom)
        if not self.zoom and self.window_state=="zoomed":
            self.app.root.state("zoomed")
        self.canvas.focus_set()
        self.resize()

    def leave(self):
        if self.zoom:
            self.fullscreen()
        self.pause()

    def safe(self,fn):
        try:
            fn()
        except (ValueError,sqlite3.Error,OSError) as error:
            self.draw()
            messagebox.showerror("Campanha offline",str(error),parent=self.app.root)

    def click(self,event):
        self.canvas.focus_set()
        fn = self.find(event)
        if self.job is not None:
            return
        if fn:
            self.safe(fn)
        elif self.page=="map":
            x,y=self.logical(event)
            if 35<=x<=815 and 214<=y<=605:
                self.walk(x,y)

    def key(self,e):
        key = e.keysym.lower()
        if key=="f11":
            self.fullscreen()
            return "break"
        if self.job:
            return "break"
        if key=="escape":
            if self.zoom:
                self.fullscreen()
            elif self.page=="collection":
                self.show("options")
            elif self.page in ("shop","options"):
                self.back()
            else:
                self.app.show_page("dashboard")
        elif self.page=="fight" and key in ("1","2","3","4"):
            self.safe(lambda:self.action(int(key)-1))
        elif self.page=="fight" and key=="tab":
            b=self.game.battle
            self.safe(lambda:self.aim(b.alive[(b.alive.index(b.target)+1)%len(b.alive)]))
        elif self.page=="map" and key in ("a","d","w","s","left","right","up","down"):
            x,y=self.pos
            delta=13
            self.pos=(max(45,min(810,x+delta*((key in ("d","right"))-(key in ("a","left"))))),
                      max(220,min(595,y+delta*((key in ("s","down"))-(key in ("w","up"))))))
            if self.idle_job:
                self.canvas.after_cancel(self.idle_job)
            self.key_step += 1
            self.canvas.delete("avatar")
            sprite = self.travel_frame(self.pos[0]-x,self.pos[1]-y,self.key_step)
            self.image(sprite,*self.pos,90,90,"s","avatar")
            self.idle_job = self.canvas.after(140,self.draw)
            self.safe(self.collect)
        elif key=="return":
            if self.page in ("intro","map"):
                self.safe(self.begin)
            elif self.page=="result":
                self.safe(self.continue_after)
        return "break"

    def header(self):
        g=self.game
        self.box(0,0,1280,70,DARK)
        self.line(0,69,1280,69,color="#97724c",width=1)
        self.button(18,14,114,40,"‹  Painel",lambda:self.app.show_page("dashboard"))
        self.text(155,25,"A ÚLTIMA LANTERNA",17,GOLD,bold=True)
        self.text(155,47,f"OFFLINE   /   PERFIL {self.slots.slot}",12,MUTED,bold=True)
        self.text(402,35,f"Nv. {g.level}",19,CREAM,bold=True)
        self.bar(494,27,92,7,g.xp%100,100)
        self.text(540,46,f"{g.xp%100} / 100 XP",12,MUTED,"center")
        for x,icon,value,color in ((610,3,g.coins,GOLD),(693,2,g.coupons,PINK),
                                   (770,13,f"{sum(g.stars)}/36",CREAM)):
            self.image(("hud",icon),x,35,28,28,"center")
            self.text(x+17,35,str(value),14 if len(str(value))<7 else 11,color,bold=True)
        self.button(852,14,70,40,f"{g.speed}×",self.change_speed)
        self.button(932,14,99,40,"Som ligado" if g.sound else "Sem som",self.toggle_sound,size=14)
        self.button(1041,14,107,40,"Opções" if self.page!="options" else "Voltar",self.options)
        self.button(1158,14,103,40,"Janela" if self.zoom else "Tela  F11",self.fullscreen,size=15)

    def change_speed(self, speed=None):
        self.slots.commit(Journey.set_speed, self.game.speed % 10 + 1 if speed is None else speed)
        self.draw()

    def toggle_sound(self):
        self.slots.commit(lambda g:setattr(g,"sound",not g.sound))
        self.sound(660,880)
        self.draw()

    def change_outfit(self):
        self.outfit = "rosa" if self.outfit == "rubi" else "rubi"
        self.app.settings["campaign_outfit"] = self.outfit
        self.app._save_settings()
        self.draw()

    def character(self,index,x,y,size,tag=""):
        if index == 0:
            index = (self.outfit+"-luta",0)
        super().character(index,x,y,size,tag)

    def travel_frame(self, dx, dy, step):
        if dx or dy:
            self.right = dx > 0
            self.facing = round(math.atan2(abs(dx), dy) * 4 / math.pi)
        if step is None:
            return (self.outfit+"-vila", self.facing, self.right)
        if self.outfit == "rosa":
            return ("rosa-corrida", 5*(step%4)+self.facing, self.right)
        return ("rubi-vila", 5*(1,2,3,2)[step%4]+self.facing, self.right)

    def draw_intro(self):
        self.image("sprites/vila.webp",0,0,1280,720)
        self.character(1,656,492,238)
        self.character(2,1115,509,261)
        self.character(0,860,650,369)
        self.button(710,662,300,42,"Trocar traje  •  "+self.outfit.capitalize(),self.change_outfit)
        self.box(44,130,467,497,INK,"#deaf70",13)
        self.box(72,166,54,4,GOLD)
        self.text(74,204,"CAMPANHA SOLO    /    12 MISSÕES",15,MINT,bold=True)
        self.text(71,255,"A última",51,CREAM,bold=True)
        self.text(71,312,"lanterna",51,GOLD,bold=True)
        self.text(74,379,"A chama do festival desapareceu. Guie Aya, Lio e Taro pelos três vales e descubra quem silenciou os sinos.",20,CREAM,"nw",False,400)
        self.button(74,491,405,61,"INICIAR MISSÃO  01    ›",self.begin,True,19)
        self.button(74,565,405,41,"Explorar o mapa",lambda:self.show("map"))

    def go_map(self,stage):
        self.stage = min(self.game.cleared,stage)
        self.pos = self.node()
        self.show("map")

    def pick(self,stage):
        if stage>self.game.cleared:
            self.hint=f"Conclua a missão {self.game.cleared+1:02} para avançar."
            self.draw()
            return
        self.stage=stage
        self.hint=""
        self.walk(*self.node())

    def teleport(self,e):
        if self.page!="map" or self.job:
            return
        x,y=self.logical(e)
        if 35<=x<=815 and 214<=y<=605:
            self.pos=(x,y)
            self.canvas.coords("avatar",*self.points(x,y))
            self.safe(self.collect)

    def collect(self):
        for i,(x,y) in enumerate(LIGHTS[self.region]):
            n=3*self.region+i
            if not (self.game.lanterns & (1<<n)) and math.dist(self.pos,(x,y))<40:
                self.slots.commit(Journey.collect,n)
                self.hint=f"Lanterna {self.game.lanterns.bit_count()}/9 encontrada!   +20 moedas    +10 XP"
                self.sound(784,988,1175)
                self.draw()
                return

    def walk(self,x,y):
        if self.idle_job:
            self.canvas.after_cancel(self.idle_job)
            self.idle_job=None
        ax,ay=self.pos
        started=time.monotonic()
        seconds=max(.1,math.hypot(x-ax,y-ay)/580)/self.game.speed
        self.pos=(x,y)
        def step():
            t=min(1,(time.monotonic()-started)/seconds)
            self.canvas.delete("avatar")
            sprite = self.travel_frame(x-ax,y-ay,int(t*seconds*self.game.speed*11))
            self.image(sprite,ax+(x-ax)*t,ay+(y-ay)*t,90,90,"s","avatar")
            if t<1:
                self.job=self.canvas.after(16,step)
            else:
                self.job=None
                self.safe(self.collect)
                self.draw()
        step()

    def draw_map(self):
        g=self.game
        zone=self.region
        name,terrain=REGIONS[zone]
        self.image(("sprites/vila.webp",f"terrain-{terrain}.png","sprites/canion.webp")[zone],0,70,850,575)
        for i,x in enumerate((115,410,732)):
            self.image(("festival", (0,3,12,14,15,18,2,6,10)[zone*3+i]),x,222,70,77,"s")
        for i,(label,_) in enumerate(REGIONS):
            fn=(lambda i=i:self.go_map(min(i*4+3,g.cleared))) if i*4<=g.cleared else None
            self.button(20+i*273,89,262,47,f"{i+1}   {label}",fn,zone==i)
        routes=list(ROUTES[zone])
        if zone==2 and g.cleared==COUNT:
            routes.append((740,328))
        for i,((x,y),(a,b)) in enumerate(zip(routes,routes[1:])):
            self.line(x,y,a,b,color="#362e32",width=9)
            self.line(x,y,a,b,color=GOLD if g.cleared>4*zone+i else MUTED,width=4)
        for i,(x,y) in enumerate(routes):
            stage=zone*4+i
            highlight=stage==self.stage
            self.oval(x,y,31,31,GOLD if highlight else INK,CREAM if highlight else LINE,3)
            self.text(x,y,"T" if stage==COUNT else str(stage+1),22,INK if highlight else CREAM if stage<=g.cleared else MUTED,"center",True)
            if stage<COUNT:
                self.box(x-43,y+34,86,27,DARK,r=6)
                for j in range(3):
                    self.star(x+(j-1)*23,y+47,10,g.stars[stage]>j)
            self.hit(x-46,y-92,92,157,lambda s=stage:self.pick(s))
        for i,(x,y) in enumerate(LIGHTS[zone]):
            if g.lanterns & (1<<(3*zone+i)):
                continue
            self.oval(x,y,28,28,INK,GOLD,2)
            self.line(x,y+13,x,y+21,color=GOLD,width=3)
            self.oval(x,y,14,16,"#e25d2c","#ffe0a3")
            self.oval(x,y,8,15,GOLD)
            self.box(x-9,y-18,18,5,"#a03f29")
            self.box(x-9,y+13,18,5,"#a03f29")
            self.star(x,y,8,True)
            self.hit(x-28,y-28,56,56,lambda x=x,y=y:self.walk(x,y))
        px,py=self.pos
        self.image(self.travel_frame(0,0,None),px,py,90,90,"s","avatar")
        self.box(0,645,850,75,NAVY)
        self.text(24,671,self.hint or f"Lanternas   {g.lanterns.bit_count()}/9      •      Clique para andar. Botão direito para teleportar.",16,GOLD,bold=True)
        self.text(24,698,"WASD ou setas para andar    •    Enter para lutar    •    Esc para voltar",15,MUTED)
        self.box(850,70,430,650,INK)
        self.line(850,70,850,720,color="#97724c")
        m=g.mission(self.stage)
        self.text(882,107,"TORRE SEM FIM" if self.stage==COUNT else f"MISSÃO {self.stage+1:02}  /  12",16,MINT,bold=True)
        self.text(881,136,m.title,27,CREAM,"nw",True,374)
        self.text(882,214,m.tale,18,MUTED,"nw",False,368)
        for n,k in enumerate(m.foes):
            x=1065+(n-(len(m.foes)-1)/2)*113
            self.image(3+k,x,417,105,105,"s")
            self.text(x,435,FOES[k],15,CREAM,"center",True)
        if self.stage<g.cleared and not g.chests & (1<<self.stage):
            self.button(882,461,365,52,"Abrir baú  +1.000 cupons locais",self.claim_chest,True)
        else:
            self.text(882,481,"Meta de 3 estrelas",16,GOLD,bold=True)
            self.text(882,509,f"Até {m.par} turnos com ao menos 50% de vida.",16,MUTED)
        replay=self.stage<g.cleared
        reward="20 moedas   +   25 XP" if replay else f"{55+self.stage*6} moedas   +   100 XP"
        self.text(882,545,reward,16,MINT,bold=True)
        self.button(882,578,365,59,"REPETIR MISSÃO" if replay else "ENTRAR EM BATALHA   ›",self.begin,True,18)
        self.button(882,649,179,47,"Melhorias",lambda:self.show("shop"))
        self.button(1070,649,177,47,"Traje  •  "+self.outfit.capitalize(),self.change_outfit)

    def claim_chest(self):
        self.slots.commit(Journey.chest,self.stage)
        self.sound(659,784)
        self.draw()

    def begin(self):
        self.slots.commit(Journey.begin,self.stage)
        self.sound(392,523,659)
        self.last_report="Escolha um alvo e use uma técnica. A equipe compartilha vida e energia."
        if self.stage==0:
            self.last_report="Use Faísca duas vezes para carregar Sol nascente. Escolha as técnicas pelo mouse ou pelas teclas 1 a 4."
        self.show("fight")

    @staticmethod
    def positions(count):
        return {1:(988,),2:(895,1110),3:(775,966,1155)}[count]

    def aim(self,i):
        if i in self.game.battle.alive:
            self.slots.commit(lambda g:setattr(g.battle,"target",i))
            self.draw()

    def draw_fight(self):
        g=self.game
        b=g.battle
        m=g.mission(b.stage)
        self.image(BATTLEFIELDS[self.region],0,0,1280,720)
        self.box(18,85,414,115,INK,LINE,9)
        self.image(("hud",0),53,110,31,31,"center")
        self.text(76,111,f"Força  {g.power}",16,GOLD,bold=True)
        self.image(("hud",1),246,110,29,29,"center")
        self.text(410,111,f"{b.hp} / {g.hp} HP",17,CREAM,"e",True)
        self.bar(39,134,371,12,b.hp,g.hp,PINK if b.hp*3<g.hp else MINT)
        self.text(39,172,"ENERGIA",14,GOLD,bold=True)
        for i in range(5):
            self.box(129+57*i,164,51,15,GOLD if i<b.focus else LINE,r=3)
        self.box(448,85,400,87,INK,LINE,9)
        self.text(648,110,f"TURNO {b.turn}    /    META {m.par}",14,GOLD,"center",True)
        self.text(648,143,m.title,20,CREAM,"center",True)
        self.button(1075,88,180,40,"Pausar e sair",lambda:self.app.show_page("dashboard"),False,15)
        self.button(1075,137,180,38,"Recuar ao mapa",self.retreat,False,14)
        for i in (1,2,0):
            x=ALLY_X[i]
            self.character(i,x,444 if i!=1 else 422,204 if i==0 else 176,"hero"+str(i))
            self.box(x-52,447,104,26,INK,r=5)
            self.text(x,460,HEROES[i],14,CREAM,"center",True)
        for i,x in enumerate(self.positions(len(m.foes))):
            if i not in b.alive:
                continue
            k=m.foes[i]
            intent,n=g.intent(i)
            active=i==b.target
            color=GOLD if active else MUTED
            self.box(x-86,186,172,79,INK,color,8)
            self.text(x-74,204,FOES[k],14,CREAM,bold=True)
            self.text(x+74,204,f"{b.foes[i]} HP",14,color,"e",True)
            self.bar(x-74,220,148,7,b.foes[i],m.health[i],PINK)
            label=f"{intent.capitalize()} {n}" if n else "Preparando"
            self.text(x,244,label,15,PINK if intent in ("impacto","duplo") else MINT if intent=="cura" else MUTED,"center",True)
            self.character(3+k,x,447,185 if k==2 else 167,"enemy"+str(i))
            if active:
                self.oval(x,443,86,13,"",GOLD,3)
                self.box(x-49,447,98,25,GOLD,r=4)
                self.text(x,459,"ALVO",14,INK,"center",True)
            self.hit(x-92,181,184,297,lambda i=i:self.aim(i))
        self.box(0,488,1280,232,DARK)
        self.line(0,488,1280,488,color=GOLD,width=1)
        self.text(640,516,self.last_report or "Batalha salva. Selecione um alvo e use uma técnica.",16,CREAM,"center",True,width=1216)
        detail=(f"{g.power} de dano",f"{g.power*2//3} de dano e 75% de defesa",
                f"Cura {g.healing} HP e causa {g.power//3}",f"{2*g.power} em todos os inimigos")
        price=("+2 de energia","+1 de energia","Custa 2 de energia","Custa 4 de energia")
        for i,accent in enumerate((GOLD,VIOLET,MINT,PINK)):
            x=22+311*i
            enabled=g.available(i)
            col=accent if enabled else MUTED
            btn=self.box(x,544,300,128,NAVY if enabled else INK,accent if enabled else LINE,9)
            self.box(x+13,558,31,31,accent if enabled else LINE,r=5)
            self.text(x+28,574,str(i+1),17,INK if enabled else MUTED,"center",True)
            self.text(x+57,574,SKILLS[i],20,col,bold=True)
            self.image(("tecnicas",(0,7,15,12)[i]),x+246,550,44,44)
            self.text(x+14,611,detail[i],16,CREAM)
            cost=price[i]
            if i==1 and b.guard_lock:
                cost="Disponível no próximo turno"
            if i==2:
                if b.heal_lock:
                    cost=f"Recarga de {b.heal_lock} turno(s)"
                elif b.hp==g.hp:
                    cost="Vida completa"
            self.text(x+14,645,cost,15,col,bold=True)
            if enabled:
                self.canvas.itemconfigure(btn,activefill=BLUE)
                self.hit(x,544,300,128,lambda i=i:self.action(i))
        self.text(640,696,"Clique no inimigo ou use Tab para trocar de alvo. Veja a próxima ação dele junto à barra de vida.",14,MUTED,"center")

    def retreat(self):
        if messagebox.askyesno("Voltar ao mapa","Encerrar esta batalha sem receber recompensas? O restante do progresso será mantido.",parent=self.app.root):
            self.slots.commit(lambda g:setattr(g,"battle",None))
            self.go_map(self.stage)

    def action(self,move):
        if self.job or not self.game.available(move):
            return
        prev=self.game.battle
        self.result=r=self.slots.commit(Journey.act,move)
        self.finished_turn=prev.turn
        self.last_report=(f"{SKILLS[move]}   /   {sum(r.damage)} de dano causado   •   {r.taken} recebido"
                          + (f"   •   +{r.healed} de cura" if r.healed else "")
                          + (f"   •   Inimigo recuperou {r.restored} HP" if r.restored else ""))
        self.page="result" if r.outcome else "fight"
        hero=(0,2,1,0)[move]
        sx=ALLY_X[hero]
        ex=self.positions(len(prev.foes))
        target=ex[prev.target]
        col=(GOLD,VIOLET,MINT,PINK)[move]
        self.sound(*((440,660),(196,330),(587,784,988),(523,659,784,1046))[move])
        sequence = ((0,4,5,6,7,5,0), (0,1,2,3,3,2,1),
                    (0,8,9,10,11,8,0), (0,28,29,30,31,11,0))[move]
        started=time.monotonic()
        def animate():
            t=min(1,(time.monotonic()-started)*self.game.speed/.93)
            self.canvas.delete("flash")
            if t==1:
                self.job=None
                if r.outcome:
                    self.sound(*((523,659,784,1046) if r.outcome=="win" else (349,293,220)))
                self.draw()
                return
            dash=math.sin(math.pi*min(1,t*2))
            x=sx+dash*(155 if move in (0,1) else 32)
            if hero:
                self.canvas.coords("hero"+str(hero),*self.points(x,(422 if hero==1 else 444)-dash*28))
            pose=sequence[min(6,int(t*11))]
            if t>.63 and r.taken:
                hits=(12,13,14,15) if r.outcome=="loss" else ((3,3,2,1) if move==1 else (12,13,2,0))
                pose=hits[min(3,int((t-.63)*11))]
            self.canvas.delete("hero0")
            self.image((self.outfit+("-aerea" if pose>=16 else "-luta"),pose%16),
                       x if not hero else ALLY_X[0],444-(dash*10 if not hero else 0),
                       210,204 if pose!=15 else 80,"s","hero0")
            if move==3 and .08<t<.60:
                q=(t-.08)/.52
                wolf="neve" if self.outfit=="rubi" else "sombra"
                self.image((wolf+"-luta",(1,4,5,6,10,7)[min(5,int(q*6))]),
                           430+q*(target-430),430-65*math.sin(math.pi*q),200,105,"s","flash")
            if t<.38:
                q=t/.38
                for z in range(6):
                    u=max(0,q-z*.034)
                    px=x+(target-x)*u
                    py=368-math.sin(u*math.pi)*94
                    self.oval(px,py,16-z*2,13-z*2,col if z else CREAM,tag="flash")
            if .28<t<.78:
                for i,d in enumerate(r.damage):
                    if not d:
                        continue
                    q=(t-.28)*2
                    self.image(("efeitos",(8,0,12,4)[move]+min(3,int(q*4))),
                               ex[i],356,220,220,"center","flash")
                    self.canvas.coords("enemy"+str(i),*self.points(ex[i]+math.sin(q*math.pi)*23,447))
                    self.box(ex[i]-39,327-86*q,78,41,INK,col,7,tag="flash")
                    self.text(ex[i],347-86*q,f"−{d}",22,col,"center",True,tag="flash")
            if r.healed:
                self.text(ALLY_X[1],265-t*63,f"+{r.healed}",30,MINT,"center",True,tag="flash")
            if t>.58 and r.taken:
                self.box(239,305-(t-.58)*155,110,42,INK,PINK,6,tag="flash")
                self.text(294,326-(t-.58)*155,f"−{r.taken} HP",19,PINK,"center",True,tag="flash")
            self.job=self.canvas.after(16,animate)
        animate()

    def draw_result(self):
        r=self.result
        win=r.outcome=="win"
        self.image(BATTLEFIELDS[self.region],0,0,1280,720)
        self.character(0 if win else 5,886,638,421)
        self.character(2 if win else 4,1140,533,236)
        self.box(65,125,533,539,INK,GOLD if win else PINK,12)
        self.text(98,170,"VITÓRIA" if win else "DERROTA",19,GOLD if win else PINK,bold=True)
        self.text(98,214,self.game.mission(self.stage).title if self.stage<COUNT else "Torre sem fim",28,CREAM,bold=True)
        if win:
            for i in range(3):
                self.star(120+i*54,274,23,i<r.stars)
            self.text(98,330,f"+{r.coins} moedas      +{r.xp} XP      {self.finished_turn} turnos",19,MINT,bold=True)
            if self.stage==COUNT-1:
                msg=ENDING
            elif self.stage==COUNT:
                msg=f"Andar {self.game.challenge} concluído. Os inimigos ficaram mais fortes no próximo andar."
            elif self.stage%4==3:
                msg="O caminho se abriu. A equipe pode viajar até "+REGIONS[self.region+1][0]+"."
            else:
                msg="A chama segue acesa. Use as moedas para fortalecer a equipe ou siga para a próxima missão."
        else:
            self.text(98,290,f"A equipe resistiu por {self.finished_turn} turnos.",20,MUTED)
            msg="Use Muralha contra impactos, ataque os corvos antes que curem os aliados e acumule quatro pontos de energia para Sol nascente."
        self.text(98,361,msg,18,CREAM,"nw",False,459)
        if win and self.stage<COUNT:
            if r.coupons:
                self.text(98,449,"Primeira vitória  +100.000 cupons locais",16,GOLD,bold=True)
            if not self.game.chests & (1<<self.stage):
                self.button(98,460,467,38,"Abrir baú  +1.000 cupons locais",self.claim_chest)
            else:
                self.text(98,480,f"Baú aberto   •   Saldo local {self.game.coupons}",16,MINT)
        self.button(98,505,467,59,"CONTINUAR   ›" if win else "TENTAR DE NOVO",self.continue_after,True,18)
        self.button(98,578,225,51,"Mapa",lambda:self.go_map(self.stage))
        self.button(339,578,226,51,"Melhorias",lambda:self.show("shop"))

    def continue_after(self):
        if self.result.outcome=="loss":
            self.begin()
        else:
            self.go_map(min(self.stage+1,COUNT))

    def draw_shop(self):
        g=self.game
        self.image("valley.webp",0,0,1280,720)
        self.box(40,103,1200,571,INK,LINE,10)
        self.text(80,162,"Oficina da vila",34,GOLD,bold=True)
        self.text(80,203,f"Cupons locais   {g.coupons}     •     Escolha pagar com cupons ou moedas.",18,MUTED)
        self.button(1035,142,159,49,"Voltar",self.back)
        for i,info in enumerate(("+4 de poder por nível","+22 de vida por nível","+1 de energia inicial até 4 e +5 de cura")):
            y=251+i*127
            self.box(80,y,1116,111,NAVY,LINE,8)
            self.image(("trajes",(3,10,17)[i]),100,y+5,102,102)
            self.text(221,y+32,GEAR[i],23,CREAM,bold=True)
            self.text(221,y+74,info,17,MUTED)
            for j in range(5):
                self.box(614+41*j,y+46,32,16,GOLD if j<g.gear[i] else LINE,r=4)
            caption=f"Melhorar   /   {g.cost(i)} moedas"
            can=g.coins>=g.cost(i) and g.gear[i]<5
            if g.gear[i]==5:
                caption="Nível máximo"
            elif not can:
                caption=f"Faltam {g.cost(i)-g.coins} moedas"
            self.button(865,y+9,305,44,caption,(lambda i=i:self.buy(i)) if can else None,can,16)
            cost=1000*g.cost(i)
            paid=g.coupons>=cost and g.gear[i]<5
            if g.gear[i]<5:
                self.button(865,y+58,305,43,f"Usar {cost} cupons",(lambda i=i:self.buy_coupons(i)) if paid else None,False,15)
        self.text(83,645,f"Vida  {g.hp}      •      Poder  {g.power}      •      Cura  {g.healing}",17,MINT,bold=True)

    def buy_coupons(self,part):
        self.slots.commit(Journey.buy_with_coupons,part)
        self.sound(660,880)
        self.draw()

    def buy(self,part):
        self.slots.commit(Journey.buy,part)
        self.sound(660,880)
        self.draw()

    def options(self):
        if self.page=="collection":
            self.show("options")
        elif self.page=="options":
            self.back()
        else:
            self.return_page=self.page
            self.show("options")

    def back(self):
        if self.page=="options":
            self.show(self.return_page)
        else:
            self.go_map(self.stage)

    def select(self,n):
        self.slots.select(n)
        self.resume()
        self.draw()

    def level_step(self,amount):
        self.slots.commit(Journey.set_level,max(1,min(999,self.game.level+amount)))
        self.draw()

    def set_level(self):
        value=simpledialog.askinteger("Nível livre","Nível de 1 a 999. Use 0 para voltar ao nível por XP.",
                                      initialvalue=self.game.custom_level,minvalue=0,maxvalue=999,parent=self.app.root)
        if value is not None:
            self.slots.commit(Journey.set_level,value)
            self.draw()
        self.canvas.focus_set()

    def draw_options(self):
        g=self.game
        self.image("area2",0,0,1280,720)
        self.box(82,107,1116,564,INK,LINE,9)
        self.text(128,164,"Perfis de campanha",32,GOLD,bold=True)
        self.text(128,216,"Cada perfil salva o progresso e o turno atual neste computador.",19,MUTED)
        for i in range(3):
            n=i+1
            active=n==self.slots.slot
            self.button(128+345*i,253,321,72,f"Perfil {n}"+("   •   atual" if active else ""),
                        lambda n=n:self.select(n),active,19)
        self.text(128,377,f"Missões   {g.cleared}/12      •      Estrelas   {sum(g.stars)}/36      •      Torre   {g.challenge} vitórias",19,MINT,bold=True)
        self.text(128,435,"Nível livre" if g.custom_level else "Nível por experiência",21,CREAM,bold=True)
        self.text(128,470,"Clique no nível para editar. Digite 0 para voltar ao XP da história.",17,MUTED)
        if g.battle:
            self.button(877,414,262,62,"Batalha em curso",None)
        else:
            self.button(850,414,58,62,"−",lambda:self.level_step(-1),size=22)
            self.button(916,414,159,62,f"Nível {g.level}",self.set_level)
            self.button(1083,414,58,62,"+",lambda:self.level_step(1),size=22)
        self.text(128,523,"Ritmo solo",17,GOLD,bold=True)
        for speed in range(1,11):
            self.button(259+(speed-1)*89,501,78,44,f"{speed}×",
                        lambda speed=speed:self.change_speed(speed),speed==g.speed)
        self.text(128,566,"Viagens, ataques, reações e efeitos seguem o ritmo escolhido. Cada turno espera sua jogada.",16,MUTED)
        self.button(128,596,260,49,"Voltar ao jogo",self.back,True)
        self.button(403,596,241,49,"Coleção de arte",self.open_collection)
        caption = ("Em batalha" if g.battle else "Volte ao nível por XP" if g.custom_level
                   else "Nível máximo" if g.level >= 999 else "Pílula de XP   +100 XP")
        enabled = not (g.battle or g.custom_level or g.level >= 999)
        self.button(660,596,286,49,caption,self.pill if enabled else None,enabled)
        self.text(966,621,f"{g.xp} XP locais",16,MINT,bold=True)

    def pill(self):
        self.slots.commit(Journey.xp_pill)
        self.sound(523,659,784)
        self.draw()

    def open_collection(self):
        self.album = 0
        self.show("collection")

    def turn_page(self,delta):
        self.album = (self.album+delta) % len(sprite_bank.BOXES)
        self.draw()

    def draw_collection(self):
        names = tuple(sprite_bank.BOXES)
        name = names[self.album]
        count = len(sprite_bank.BOXES[name])
        self.box(75,94,1130,592,INK,LINE,10)
        self.text(117,142,name.replace("-", " ").title(),27,GOLD,bold=True)
        self.text(1162,142,f"{count} imagens    •    {self.album+1} / {len(names)}",17,MUTED,"e")
        cols = 3 if count==3 else 6 if count==24 else 5 if count in (15,20,25) else 4
        rows = math.ceil(count/cols)
        width,height = 1050/cols,414/rows
        for i in range(count):
            x,y = 115+(i%cols)*width,178+(i//cols)*height
            self.box(x+3,y+3,width-6,height-6,NAVY,LINE,6)
            self.image((name,i),x+width/2,y+height/2,width-16,height-14,"center")
        self.button(115,611,235,48,"‹   Anterior",lambda:self.turn_page(-1))
        self.button(521,611,237,48,"Voltar às opções",lambda:self.show("options"),True)
        self.button(930,611,235,48,"Próxima   ›",lambda:self.turn_page(1))
