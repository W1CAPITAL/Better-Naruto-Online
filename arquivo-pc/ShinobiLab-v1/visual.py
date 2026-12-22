"""Small vector controls and artwork drawn with Tk. No external assets."""
import math
import tkinter as tk

BG, MENU, CARD = "#10131b", "#151923", "#1c222f"
FG, DIM, EDGE = "#f2f3f9", "#acb6cb", "#2e3648"
ACCENT, GREEN, INPUT = "#ff895c", "#57d6b1", "#121722"


def icon(parent, key, color, size=21):
    c = tk.Canvas(parent, width=size, height=size, bg=parent["bg"], highlightthickness=0)

    def line(*pts):
        c.create_line(*pts, fill=color, width=1.7, capstyle="round", joinstyle="round", tags="line")

    def ring(*pts):
        c.create_oval(*pts, outline=color, width=1.7, tags="ring")

    if key == "brand":
        for i in range(4):
            pts = []
            for x, y in ((0,-18), (7,-8), (6,0), (2,3), (-5,0), (-9,-6), (-4,-7)):
                for _ in range(i):
                    x, y = -y, x
                pts.extend([18+x,18+y])
            c.create_polygon(*pts, fill=color)
        c.create_oval(13, 13, 23, 23, fill=MENU, outline="")
    elif key == 0:
        line(3,3,6,4,16,15)
        line(3,3,4,6,9,11)
        line(17,3,14,4,4,15)
        line(17,3,16,6,11,11)
        line(3,12,8,17)
        line(17,12,12,17)
        line(5,15,2,18)
        line(15,15,18,18)
    elif key == 1:
        ring(7,2,14,9)
        line(3,18,4,15,7,13,14,13,17,15,18,18,3,18)
    elif key == 2:
        line(3,7,10,3,18,7,18,15,10,19,3,15,3,7,10,11,18,7)
        line(10,11,10,19)
        line(6,5,14,9)
    elif key == 3:
        line(10,2,17,5,17,11,15,15,10,19,5,15,3,11,3,5,10,2)
        line(7,10,9,12,14,7)
    else:
        ring(3,3,18,18)
        line(10,6,10,11,14,13)
    return c


def switch_images(master):
    images = []
    for on in (False, True):
        img = tk.PhotoImage(master=master, width=42, height=24)
        for y in range(24):
            for x in range(42):
                if math.hypot(x-min(30,max(11,x)), y-11.5) > 11:
                    continue
                color = ACCENT if on else "#49546b"
                if math.hypot(x-(30 if on else 11), y-11.5) <= 8:
                    color = "#201b20" if on else FG
                img.put(color, (x, y))
        images.append(img)
    return images


def landscape(c, width, height):
    """Skyline anchored at right, with space for the page title on the left."""
    if width < 20:
        return
    def blend(a, b, t):
        return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}" for i in (1,3,5))

    def shape(color, *pts):
        c.create_polygon(*[(x+width,y) for x,y in zip(pts[::2],pts[1::2])], fill=color, outline="")

    def rect(color, x, y, w, h):
        c.create_rectangle(width+x,y,width+x+w,y+h, fill=color, outline="")

    sky = "#1a1d2b"
    rect(sky, -width, 0, width, height)
    if not hasattr(c, "twilight"):
        pixels = bytearray(f"P6\n490 {height}\n255\n", "ascii")
        base = bytes.fromhex(sky[1:])
        for y in range(height):
            rgb = bytes.fromhex(blend("#302b46", "#f27654", min(y/110,1))[1:])
            for x in range(270):
                t = (1 - math.cos(math.pi*x/270))/2
                pixels.extend(round(a+(b-a)*t) for a,b in zip(base, rgb))
            pixels.extend(rgb * 220)
        c.twilight = tk.PhotoImage(master=c, data=bytes(pixels), format="PPM")
    c.create_image(width-490,0,anchor="nw",image=c.twilight)
    for r, tone in ((55,"#aa5653"),(50,"#db6955"),(46,"#ff9164")):
        c.create_oval(width-162-r,66-r,width-162+r,66+r,outline="",fill=tone)
    for y in range(23,107):
        size = math.sqrt(43**2 - (y-65)**2)
        c.create_line(width-162-size,y,width-162+size,y,fill=blend("#ffad77","#ff7850",(y-23)/84))
    for x, y, length in ((-270,52,44),(-216,55,31),(-120,42,37),(-142,45,52),(-265,72,126),(-198,76,32)):
        rect("#da795f", x,y,length,1)
    shape("#754051",-365,112,-332,82,-320,84,-309,72,-274,78,-247,66,-170,92,-119,77,
          -84,79,-37,51,0,61,0,130,-490,130)
    shape("#472e44",-381,114,-351,88,-335,90,-303,78,-278,87,-250,76,-172,98,-95,77,-55,69,0,78,0,130,-380,130)
    shape("#28263a",-420,118,-371,89,-339,101,-280,94,-261,103,-220,91,-182,103,-110,94,-47,85,0,77,0,130,-420,130)
    dark = "#161926"
    for x, y in ((-241,37),(-225,42),(-251,45),(-204,29)):
        shape(dark, x-6,y-2,x,y,x+5,y-3,x,y+2)
    for x, y, scale in ((-115,74,.56), (-79,45,1), (-49,78,.53)):
        rect(dark, x-1,y-17*scale,2,22*scale)
        rect(dark, x-8*scale,y-1,16*scale,53*scale)
        for i in range(4):
            w = (15+i*3)*scale
            h = y+i*13*scale
            shape(dark,x-w,h-2,x-w*.69,h,x,h-8*scale,x+w*.69,h,x+w,h-2,
                  x+w*.76,h+4*scale,x-w*.76,h+4*scale)
            rect(dark,x-w*.55,h+2,w*1.1,10*scale)
            for dx in (-5,-1,3):
                rect("#e47e58",x+dx*scale,h+5*scale,2*scale,3*scale)
    shape(dark,-490,118,-375,110,-336,116,-305,111,-246,119,-171,108,-135,96,-119,94,-97,87,-52,91,-21,78,0,82,0,130,-490,130)
    for x, y, h in ((-304,112,16),(-290,116,26),(-273,118,17),(-150,102,17),(-134,96,23),(-30,88,36),(-17,84,47),(-2,83,63)):
        for frac in (.4,.62,.85,1.05):
            shape(dark,x-h*.21*frac,y-h+h*frac,x,y-h+h*(frac-.5),x+h*.21*frac,y-h+h*frac)
    shape(sky,-491,42,-412,62,-378,73,-355,89,-314,93,-266,110,-230,114,-190,125,-491,125)
    for x,y in ((-300,38),(-370,48),(-258,22),(-330,68),(-350,24),(-404,37),(-46,20),(-289,56)):
        rect("#ea9475",x,y,2,1)
    rect(EDGE,-width,height-1,width,1)
