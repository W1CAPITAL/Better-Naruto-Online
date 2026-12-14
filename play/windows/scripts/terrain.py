"""Original 3840x2160 illustrated terrain for the three local development maps."""
import math
from random import Random
from PIL import Image, ImageDraw

PALETTES = {
    "vila": ("#315954","#447265","#608477","#233F43","#EB9254"),
    "floresta": ("#1F4549","#2A5951","#447765","#17363D","#E4B955"),
    "campo": ("#69734A","#88915A","#A2A66A","#4B5E4C","#D86C42"),
}


def terrain(zone):
    low, mid, high, shade, accent = PALETTES[zone]
    rng = Random(zone)
    img = Image.new("RGB",(3840,2160),mid)
    d = ImageDraw.Draw(img)
    def disc(x,y,r,col,sy=1):
        d.ellipse((x-r,y-r*sy,x+r,y+r*sy),fill=col)
    def river(y):
        return int(2350+265*math.cos(y/305)+188*math.sin(y/158)+120*math.sin(y/493))
    def road(x):
        return int(1080+140*math.sin(x/315)+65*math.cos(x/160))
    # Rounded meadow contours.
    for i in range(54):
        x, y = rng.randrange(3840),rng.randrange(2160)
        radius = rng.randint(180,490)
        disc(x,y,radius,low if i%2 else high,.65)
        disc(x,y,radius-15,mid,.65)
    for _ in range(20000):
        x, y = rng.randrange(3840),rng.randrange(2160)
        d.line((x,y,x+rng.randint(3,15),y-rng.randint(0,7)),fill=rng.choice([low,high]),width=3)
    bend = [(river(y),y) for y in range(-180,2400,7)]
    for w,c in [(391,shade),(351,"#CDBF8C"),(302,"#286575"),(248,"#3594A1"),(197,"#43AAB2")]:
        d.line(bend,fill=c,width=w,joint="curve")
    for i in range(520):
        y = rng.randrange(2160)
        x = river(y)+rng.randint(-80,80)
        d.line((x,y,x+rng.randint(12,49),y),fill=rng.choice(["#80D0CC","#29858F"]),width=4)
    route = [(x,road(x)) for x in range(-100,3970,10)]
    for path in (route,[(730,road(730)),(1070,1700),(1470,2200)],[(1660,road(1660)),(1530,510),(1200,-30)]):
        for w,col in [(100,shade),(81,"#B89461"),(57,"#DCC088")]:
            d.line(path,fill=col,width=w,joint="curve")
    y = 1080
    for _ in range(10):
        x=river(y)
        y=road(x)
    d.rounded_rectangle((x-225,y-93,x+225,y+100),14,fill="#4D3937")
    for n in range(-7,8):
        left = x+28*n
        d.rectangle((left-12,y-74,left+12,y+74),fill="#AD6441")
        d.line((left-10,y-65,left-10,y+60),fill="#D99756",width=5)
    for dy in (-70,70):
        d.line((x-223,y+dy,x+223,y+dy),fill="#713B30",width=14)
        for dx in (-210,0,210):
            disc(x+dx,y+dy,19,"#412E2D")
            disc(x+dx,y+dy-7,12,"#EBB368")

    def tree(x,y,r):
        disc(x+r*.5,y+4,r,shade,.34)
        d.line((x,y-32,x,y+8),fill="#533F36",width=12)
        for h,k in [(0,1),(1,.81),(2,.62)]:
            v=y-r*(.4+h*.55)
            d.polygon([(x-r*k,v),(x,v-r*1.55*k),(x+r*k,v),(x,v+8)],fill=shade)
            d.polygon([(x-r*k,v-6),(x,v-r*1.55*k),(x-.22*r,v-.17*r)],fill="#569172")
            d.polygon([(x+r*k,v-6),(x,v-r*1.55*k),(x-.22*r,v-.17*r)],fill="#286052")

    def roof(x,y,s):
        disc(x+20,y+18,s*1.2,shade,.35)
        d.rectangle((x-s*.8,y-s,x+s*.8,y),fill="#704035")
        for dx in (-.55,.32):
            d.rectangle((x+dx*s,y-s*.5,x+(dx+.23)*s,y-s*.21),fill="#FFCF79")
        d.rectangle((x-s*.12,y-s*.6,x+s*.12,y),fill="#352E30")
        for tier in range(2):
            v = y-s*(.65+tier*.52)
            r = s*(1.15-tier*.29)
            d.polygon([(x-r,v-8),(x,v-r*.69),(x+r,v-8),(x+r*.84,v+10),(x-r*.84,v+10)],fill="#1A303B")
            d.polygon([(x-r,v-13),(x,v-r*.72),(x+r,v-13),(x,v-r*.20)],fill=accent)
            d.line((x-r,v-13,x,v-r*.72,x+r,v-13),fill="#FFD47A",width=5)
    items=[]
    for _ in range({"vila":54,"floresta":89,"campo":22}[zone]):
        cx,cy=rng.randrange(3840),rng.randrange(2160)
        for _ in range(18):
            x,y=cx+rng.randint(-245,245),cy+rng.randint(-172,172)
            if abs(x-river(y))>232 and abs(y-road(x))>170:
                items.append((y,x,rng.randint(32,64),tree))
    for (x,y) in [(553,850),(1230,1450),(3350,735),(3100,1645)][:{"vila":4,"campo":2,"floresta":1}[zone]]:
        for dx,dy,s in [(-161,25,74),(135,46,85),(0,-140,115)]:
            items.append((y+dy,x+dx,s,roof))
    for y,x,s,draw in sorted(items,key=lambda e:e[0]):
        draw(x,y,s)
    return img


def generate(path):
    for name in PALETTES:
        terrain(name).save(path / f"terrain-{name}.png",compress_level=5)
