"""UI for the existing independent World. No connection to game processes."""
import sqlite3
from pathlib import Path
import sys
import tkinter as tk
from PIL import Image, ImageTk
from .core import user_data_dir

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-admin"))
from world import MAPS, World, WorldError


class Training:
    def __init__(self, app, colors, assets):
        self.assets, self.colors, self.app = assets, colors, app
        self.world = World(user_data_dir() / "treino.sqlite3")
        players = self.world.list()
        if not players:
            self.world.create("Treino")
            players = self.world.list()
        self.player = players[0]
        self.who = self.player["id"]
        self.status = tk.StringVar()
        self.level = tk.StringVar(value=str(self.player.get("level", 1)))
        self.images = None
        self.render_job = None
        self.keys = {}
        panel = app.content
        tk.Label(panel,text="Perfil de teste independente. As mudanças ficam neste PC e não afetam a conta online.",
                 bg=colors["background"],fg=colors["muted"],font=("Segoe UI",10)).pack(anchor="w",pady=(0,12))
        row = tk.Frame(panel,bg=colors["background"])
        row.pack(fill="x",pady=(0,10))
        def control(name, text, fn):
            btn = app._button(row,text,fn,"quiet")
            btn.configure(padx=10,pady=8)
            btn.pack(side="left",padx=(0,5))
            self.keys[name] = btn
        for name in MAPS:
            control(name,name.capitalize(),lambda key=name:self.zone(key))
        for factor in (1,2,3):
            control(factor, f"{factor}×",lambda value=factor:self.speed(value))
        tk.Label(row,text="Nível",bg=colors["background"],fg=colors["text"],
                 font=("Segoe UI",10)).pack(side="left",padx=8)
        control("down","−",lambda:self.step_level(-1))
        entry = tk.Entry(row,textvariable=self.level,bg=colors["panel_alt"],fg=colors["text"],
                         width=5,font=("Segoe UI",11),relief="flat",justify="center",
                         insertbackground=colors["text"])
        entry.pack(side="left",ipady=6,padx=(0,6))
        entry.bind("<Return>",lambda e:self.edit_level())
        control("up","+",lambda:self.step_level(1))
        control("edit","Aplicar",self.edit_level)
        tk.Label(panel,text="Clique direito para teleportar   •   Setas ou WASD para andar",
                 bg=colors["background"],fg=colors["cyan"],font=("Segoe UI",10,"bold")).pack(anchor="w")
        tk.Label(panel,textvariable=self.status,bg=colors["background"],fg=colors["gold"],
                 font=("Segoe UI",10,"bold")).pack(side="bottom",anchor="w",pady=(8,0))
        self.canvas = tk.Canvas(panel,highlightthickness=0,bg=colors["panel"],cursor="crosshair",takefocus=1)
        self.canvas.pack(fill="both",expand=True,pady=(10,0))
        self.canvas.bind("<Configure>",self.schedule)
        self.canvas.bind("<Button-1>",lambda e:self.canvas.focus_set())
        self.canvas.bind("<Button-3>",self.jump)
        self.canvas.bind("<KeyPress>",self.key)
        self.canvas.bind("<Map>",lambda e:self.canvas.focus_set())
        self.canvas.bind("<Destroy>",self.cancel)
        self.describe()

    def cancel(self,event=None):
        if self.render_job:
            self.app.root.after_cancel(self.render_job)
            self.render_job = None

    def schedule(self,event=None):
        self.cancel()
        self.render_job = self.app.root.after(70,self.paint)

    def describe(self):
        p = self.player
        self.status.set(f"{p['map'].capitalize()}   /   X {p['x']:.1f}   Y {p['y']:.1f}     •     "
                        f"Nível {p.get('level',1)}     •     Movimento {p['speed']:g}×")
        for k,btn in self.keys.items():
            active = k in (p["map"],p["speed"])
            btn.configure(fg=self.colors["background" if active else "text"],
                          bg=self.colors["gold" if active else "panel_alt"])

    def paint(self):
        self.render_job = None
        c = self.canvas
        if not c.winfo_exists():
            return
        w,h = c.winfo_width(),c.winfo_height()
        with Image.open(self.assets / f"terrain-{self.player['map']}.png") as im:
            self.images = ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS,reducing_gap=2.0))
        c.delete("all")
        c.create_image(0,0,image=self.images,anchor="nw")
        self.marker()

    def marker(self):
        c = self.canvas
        c.delete("marker")
        xlim,ylim = MAPS[self.player["map"]]
        x = self.player["x"]/xlim*(c.winfo_width()-1)
        y = self.player["y"]/ylim*(c.winfo_height()-1)
        for r,col in ((17,"#F8D090"),(15,"#0A1728"),(8,"#FFB044")):
            c.create_oval(x-r,y-r,x+r,y+r,fill=col,width=0,tags="marker")
        tx = min(max(x,35),c.winfo_width()-35)
        ty = y-32 if y>46 else y+32
        c.create_rectangle(tx-33,ty-11,tx+33,ty+11,fill="#0A1728",width=0,tags="marker")
        c.create_text(tx,ty,text=f"Nv. {self.player.get('level',1)}",fill="#FFFFFF",
                      font=("Segoe UI",9,"bold"),tags="marker")

    def update(self, method, *args):
        old = self.player["map"]
        try:
            self.player = method(self.who,*args)
        except WorldError as e:
            self.status.set(str(e))
            return
        except sqlite3.Error:
            self.status.set("Não foi possível gravar o treino neste PC.")
            return
        self.describe()
        if method.__name__ != "move" and hasattr(self.app, "_log"):
            self.app._log(f"Treino local • {self.player['map'].capitalize()} • nível "
                          f"{self.player.get('level',1)} • movimento {self.player['speed']:g}×")
        if self.player["map"]!=old:
            self.schedule()
        else:
            self.marker()
        self.canvas.focus_set()

    def zone(self, name):
        w,h = MAPS[name]
        self.update(self.world.teleport,name,w/2,h/2,"Troca de mapa local")

    def jump(self, event):
        zone = self.player["map"]
        w,h = MAPS[zone]
        x = max(0,min(1,event.x/max(1,self.canvas.winfo_width()-1)))
        y = max(0,min(1,event.y/max(1,self.canvas.winfo_height()-1)))
        self.update(self.world.teleport,zone,x*w,y*h,"Clique direito")

    def speed(self, factor):
        self.update(self.world.set_speed,factor,"Velocidade de treino")

    def step_level(self, delta):
        value = max(1, min(999, int(self.player.get("level", 1)) + delta))
        self.level.set(str(value))
        self.update(self.world.set_level, value, "Ajuste de treino")

    def edit_level(self):
        try:
            value = int(self.level.get())
        except ValueError:
            self.status.set("Digite um nível de 1 a 999.")
            return
        self.update(self.world.set_level,value,"Ajuste de treino")

    def key(self, event):
        direction = {"up":"norte","down":"sul","left":"oeste","right":"leste",
                     "w":"norte","s":"sul","a":"oeste","d":"leste"}.get(event.keysym.lower())
        if direction:
            self.update(self.world.move,direction)
