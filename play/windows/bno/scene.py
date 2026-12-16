"""Canvas layout and presentation helpers for the offline RPG."""
from collections import OrderedDict
from functools import lru_cache
import io
import math
import os
import struct
import wave

from PIL import Image, ImageTk, ImageOps
from . import sprite_bank

INK = "#0c1526"
NAVY = "#12223a"
BLUE = "#1b314b"
LINE = "#36516a"
CREAM = "#fff6df"
MUTED = "#b7c9d7"
GOLD = "#ffbe58"
MINT = "#63e5c0"
PINK = "#ff847b"
VIOLET = "#cfadff"
DARK = "#08101c"
BOXES = ((0,0,503,506),(517,0,1014,506),(1024,0,1536,506),
         (0,513,481,1024),(484,513,1014,1024),(1021,513,1536,1024))


@lru_cache(maxsize=12)
def chime(notes, speed=1):
    data = io.BytesIO()
    with wave.open(data,"wb") as f:
        f.setparams((1,2,22050,0,"NONE","not compressed"))
        out = bytearray()
        duration = max(210, round(2100/speed))
        for hz in notes:
            for t in range(duration):
                x = t*math.tau*hz/22050
                env = min(1,t/80)*(1-t/duration)**2
                out.extend(struct.pack("<h",round((math.sin(x)+.23*math.sin(x*2))*6400*env)))
        f.writeframes(out)
    return data.getvalue()


def play(*notes, speed=1):
    if os.name == "nt":
        import threading
        import winsound
        data = chime(notes, speed)
        def ring():
            try:
                winsound.PlaySound(data,winsound.SND_MEMORY)
            except RuntimeError:
                pass
        threading.Thread(target=ring,daemon=True).start()


class Stage:
    def __init__(self, canvas, assets):
        self.canvas = canvas
        self.assets = assets
        self.sprites = Image.open(assets/"actors.webp").convert("RGBA")
        self.cache = OrderedDict()
        self.buttons = []
        self.k = 1
        self.dx = self.dy = 0
        self.size = None

    def layout(self):
        w,h = self.canvas.winfo_width(),self.canvas.winfo_height()
        if (w,h) != self.size:
            self.size = w,h
            self.k = min(w/1280,h/720)
            self.dx = (w-1280*self.k)/2
            self.dy = (h-720*self.k)/2
            self.cache.clear()
        self.buttons.clear()
        self.canvas.delete("all")
        self.keep = {}
        self.canvas.configure(cursor="")

    def points(self,*coords):
        return [round(v*self.k+(self.dy if i%2 else self.dx)) for i,v in enumerate(coords)]

    def logical(self,e):
        return ((e.x-self.dx)/self.k,(e.y-self.dy)/self.k)

    def hit(self,x,y,w,h,fn):
        self.buttons.append((x,y,x+w,y+h,fn))

    def find(self,e):
        x,y = self.logical(e)
        return next((fn for a,b,c,d,fn in reversed(self.buttons) if a<=x<c and b<=y<d),None)

    def text(self,x,y,value,size=18,color=CREAM,anchor="w",bold=False,width=0,tag=""):
        font = ("Segoe UI" if os.name=="nt" else "DejaVu Sans",-max(8,round(size*self.k)),
                "bold" if bold else "normal")
        return self.canvas.create_text(*self.points(x,y),text=value,font=font,fill=color,anchor=anchor,
                                      width=round(width*self.k),justify="center" if anchor=="center" else "left",tags=tag)

    def box(self,x,y,w,h,fill,edge="",r=0,tag=""):
        x1,y1 = x+w,y+h
        return self.canvas.create_polygon(*self.points(x+r,y,x1-r,y,x1,y+r,x1,y1-r,x1-r,y1,x+r,y1,x,y1-r,x,y+r),
                                          fill=fill,outline=edge,width=max(1,self.k),tags=tag)

    def line(self,*coords,color=GOLD,width=2,tag=""):
        self.canvas.create_line(*self.points(*coords),fill=color,width=max(1,width*self.k),capstyle="round",tags=tag)

    def oval(self,x,y,rx,ry,fill,edge="",width=1,tag=""):
        return self.canvas.create_oval(*self.points(x-rx,y-ry,x+rx,y+ry),fill=fill,outline=edge,
                                       width=max(1,width*self.k),tags=tag)

    def star(self,x,y,r,lit):
        pts = []
        for i in range(10):
            t = i*math.pi/5
            k = r if i%2==0 else r*.46
            pts.extend([x+k*math.sin(t),y-k*math.cos(t)])
        self.canvas.create_polygon(*self.points(*pts),fill=GOLD if lit else LINE)

    def button(self,x,y,w,h,label,fn,primary=False,size=16):
        fill = (GOLD if primary else BLUE) if fn else INK
        edge = "#ffe1a4" if primary and fn else LINE
        idx = self.box(x,y,w,h,fill,edge,7)
        if fn:
            self.line(x+9,y+2,x+w-9,y+2,color="#fff0bd" if primary else "#537094",width=1)
            self.line(x+9,y+h-2,x+w-9,y+h-2,color="#b06a2c" if primary else "#0c1728",width=1)
        self.text(x+w/2,y+h/2,label,size,(INK if primary else CREAM) if fn else "#8394a7","center",True)
        if fn:
            self.canvas.itemconfigure(idx,activefill="#ffda86" if primary else LINE)
            self.hit(x,y,w,h,fn)

    def image(self,src,x,y,w,h,anchor="nw",tag=""):
        w,h = max(1,round(self.k*w)),max(1,round(self.k*h))
        key = (src,w,h)
        if key not in self.cache:
            if isinstance(src,tuple):
                im = ImageOps.contain(sprite_bank.frame(*src), (w,h), Image.Resampling.LANCZOS)
            elif type(src) is int:
                im = self.sprites.crop(BOXES[src])
                im.thumbnail((w,h),Image.Resampling.LANCZOS)
            else:
                if src.startswith("area"):
                    with Image.open(self.assets/"arenas.webp") as atlas:
                        half = atlas.height//2
                        top = 0 if src=="area1" else half+2
                        im = atlas.crop((0,top,atlas.width,top+half-2))
                else:
                    with Image.open(self.assets/src) as original:
                        im = original.convert("RGB")
                im = ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS)
            self.cache[key] = ImageTk.PhotoImage(im,master=self.canvas)
            if len(self.cache)>58:
                self.cache.popitem(last=False)
        pic = self.cache[key]
        self.keep[key] = pic
        self.cache.move_to_end(key)
        return self.canvas.create_image(*self.points(x,y),image=pic,anchor=anchor,tags=tag)

    def character(self,index,x,y,size,tag=""):
        self.oval(x,y-4,size*.35,10,"#332332")
        self.image(index,x,y,size,size,"s",tag)

    def bar(self,x,y,w,h,n,cap,color=MINT):
        self.box(x,y,w,h,DARK)
        if n:
            self.box(x,y,max(1,w*min(1,n/cap)),h,color)
