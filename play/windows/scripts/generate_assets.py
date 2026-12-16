from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ICONS = ASSETS / "icons"
ASSETS.mkdir(exist_ok=True)
ICONS.mkdir(exist_ok=True)

NAVY = (8, 16, 30)
PANEL = (17, 29, 47)
GOLD = (242, 174, 83)
CYAN = (112, 207, 218)
WHITE = (238, 243, 248)
MUTED = (146, 163, 184)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_logo() -> Image.Image:
    size = 512
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((18, 18, 494, 494), fill=(12, 24, 41, 255), outline=GOLD + (255,), width=14)
    draw.ellipse((42, 42, 470, 470), outline=(54, 86, 108, 255), width=3)
    # Original leaf / wind emblem.
    draw.arc((104, 92, 406, 394), 205, 28, fill=CYAN + (255,), width=24)
    draw.arc((138, 122, 370, 354), 15, 220, fill=GOLD + (255,), width=18)
    draw.polygon([(246, 96), (355, 168), (300, 258), (222, 218)], fill=(236, 154, 73, 255))
    draw.polygon([(246, 96), (222, 218), (164, 266), (158, 188)], fill=(104, 198, 211, 255))
    draw.line((158, 188, 278, 154, 355, 168), fill=(247, 220, 172, 255), width=8, joint="curve")
    draw.ellipse((230, 218, 270, 258), fill=(12, 24, 41, 255), outline=WHITE + (255,), width=5)
    draw.text((256, 410), "BNO", anchor="mm", font=font(62, True), fill=WHITE + (255,))
    return image


def make_hero() -> Image.Image:
    width, height = 1600, 560
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    top = (8, 17, 33)
    bottom = (42, 54, 74)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(width):
            glow = max(0.0, 1.0 - math.sqrt(((x - 1220) / 720) ** 2 + ((y - 180) / 420) ** 2))
            pixels[x, y] = tuple(min(255, int(color[i] + glow * (28 if i == 0 else 13 if i == 1 else 2))) for i in range(3))
    draw = ImageDraw.Draw(image, "RGBA")
    # Sun and atmospheric rings.
    draw.ellipse((1080, 36, 1480, 436), fill=(232, 137, 75, 34), outline=(243, 179, 108, 65), width=3)
    draw.ellipse((1132, 88, 1428, 384), fill=(239, 164, 91, 230))
    draw.ellipse((1180, 136, 1380, 336), fill=(248, 191, 125, 90))
    for offset in range(0, 360, 24):
        draw.arc((1070 + offset // 5, 28 + offset // 7, 1490 - offset // 5, 450 - offset // 7), 190, 350, fill=(247, 188, 121, 18), width=2)
    # Distant clouds.
    for x, y, scale in [(220, 125, 1.0), (560, 92, 0.75), (910, 170, 0.8), (1430, 110, 0.65)]:
        draw.arc((x, y, x + 180 * scale, y + 55 * scale), 180, 345, fill=(178, 198, 213, 45), width=3)
        draw.arc((x + 34, y + 8, x + 210 * scale, y + 68 * scale), 180, 345, fill=(178, 198, 213, 32), width=2)
    # Mountain silhouettes.
    draw.polygon([(0, 350), (170, 236), (320, 352), (500, 220), (720, 365), (900, 250), (1080, 355), (1300, 230), (1600, 370), (1600, 560), (0, 560)], fill=(24, 39, 59, 255))
    draw.polygon([(0, 420), (240, 300), (410, 420), (650, 286), (840, 440), (1070, 310), (1260, 435), (1470, 300), (1600, 390), (1600, 560), (0, 560)], fill=(15, 29, 48, 255))
    # Ridge highlights.
    draw.line([(170, 236), (320, 352), (500, 220), (720, 365)], fill=(112, 160, 177, 85), width=3)
    draw.line([(900, 250), (1080, 355), (1300, 230), (1600, 370)], fill=(112, 160, 177, 85), width=3)
    # Pagoda silhouette on the left.
    for y, w in [(308, 130), (348, 156), (390, 180)]:
        x = 95 + (180 - w) // 2
        draw.polygon([(x - 18, y), (x + w // 2, y - 26), (x + w + 18, y), (x + w, y + 10), (x, y + 10)], fill=(8, 18, 31, 235))
        draw.rectangle((x + 12, y + 10, x + w - 12, y + 48), fill=(8, 18, 31, 235))
    draw.polygon([(168, 268), (177, 230), (186, 268)], fill=(8, 18, 31, 255))
    draw.rectangle((173, 268, 181, 312), fill=(8, 18, 31, 255))
    # Foreground trees.
    for x, base, size in [(10, 560, 150), (280, 560, 118), (870, 560, 145), (1500, 560, 170)]:
        draw.rectangle((x + size * .43, base - size * .45, x + size * .57, base), fill=(6, 15, 27, 255))
        for j in range(5):
            yy = base - size * (.38 + j * .12)
            half = size * (.5 - j * .07)
            draw.polygon([(x + size / 2, yy - size * .32), (x + size / 2 - half, yy + size * .08), (x + size / 2 + half, yy + size * .08)], fill=(7, 19, 31, 255))
    # Anonymous shinobi silhouette on the right, original art.
    draw.ellipse((1298, 236, 1425, 362), fill=(7, 15, 27, 255))
    draw.polygon([(1278, 280), (1340, 244), (1446, 286), (1414, 310), (1305, 312)], fill=(8, 17, 30, 255))
    draw.polygon([(1270, 330), (1340, 305), (1420, 334), (1480, 560), (1195, 560)], fill=(7, 15, 27, 255))
    draw.polygon([(1295, 334), (1370, 345), (1445, 490), (1375, 462)], fill=(24, 42, 62, 255))
    draw.polygon([(1280, 275), (1325, 260), (1415, 284), (1380, 298), (1305, 294)], fill=(242, 174, 83, 210))
    draw.line([(1320, 270), (1390, 287), (1465, 265)], fill=(245, 205, 154, 220), width=5)
    # Floating leaves and sparks.
    for x, y, r, angle in [(420, 245, 10, 25), (720, 155, 8, -20), (980, 330, 12, 15), (1110, 250, 7, 30), (1510, 215, 10, -15), (600, 430, 6, 0)]:
        leaf = [(x, y-r), (x+r*1.5, y-r*.1), (x, y+r), (x-r*1.5, y+r*.1)]
        draw.polygon(leaf, fill=(242, 174, 83, 155))
        draw.line((x-r, y, x+r, y), fill=(255, 226, 180, 170), width=2)
    # Dark overlay on left for readable text.
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(1050):
        alpha = int(95 * (1 - x / 1050))
        od.line((x, 0, x, height), fill=(5, 13, 25, alpha), width=1)
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    return image


def draw_icon(name: str) -> Image.Image:
    size = 96
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    line = CYAN + (255,)
    accent = GOLD + (255,)
    white = WHITE + (245,)
    w = 5
    if name in {"dashboard", "home"}:
        d.polygon([(18, 45), (48, 17), (78, 45), (72, 45), (72, 78), (54, 78), (54, 57), (41, 57), (41, 78), (24, 78), (24, 45)], outline=line, fill=(0, 0, 0, 0))
        d.line((18, 45, 48, 17, 78, 45), fill=accent, width=w, joint="curve")
    elif name in {"tools", "wrench"}:
        d.line((27, 70, 63, 34), fill=line, width=12)
        d.ellipse((17, 62, 38, 83), outline=accent, width=w)
        d.arc((51, 14, 83, 48), 205, 40, fill=accent, width=8)
    elif name in {"calendar", "events"}:
        d.rounded_rectangle((17, 22, 79, 78), radius=9, outline=line, width=w)
        d.line((17, 39, 79, 39), fill=accent, width=w)
        d.line((32, 15, 32, 30), fill=white, width=w)
        d.line((64, 15, 64, 30), fill=white, width=w)
        for x in (32, 49, 65):
            for y in (52, 66):
                d.ellipse((x-3, y-3, x+3, y+3), fill=accent)
    elif name in {"folder", "install"}:
        d.rounded_rectangle((13, 30, 83, 76), radius=8, outline=line, width=w)
        d.polygon([(15, 31), (15, 23), (43, 23), (51, 32)], fill=accent)
    elif name in {"settings", "gear"}:
        d.ellipse((27, 27, 69, 69), outline=line, width=9)
        d.ellipse((40, 40, 56, 56), outline=accent, width=5)
        for a in range(0, 360, 45):
            x1 = 48 + math.cos(math.radians(a)) * 26
            y1 = 48 + math.sin(math.radians(a)) * 26
            x2 = 48 + math.cos(math.radians(a)) * 37
            y2 = 48 + math.sin(math.radians(a)) * 37
            d.line((x1, y1, x2, y2), fill=line, width=7)
    elif name == "play":
        d.ellipse((13, 13, 83, 83), outline=accent, width=w)
        d.polygon([(39, 29), (39, 67), (68, 48)], fill=line)
    elif name in {"search", "diagnostic"}:
        d.ellipse((17, 15, 61, 59), outline=line, width=7)
        d.line((54, 54, 80, 80), fill=accent, width=9)
        d.line((29, 37, 49, 37), fill=white, width=4)
    elif name in {"quest", "book"}:
        d.rounded_rectangle((18, 18, 78, 78), radius=8, outline=line, width=w)
        d.line((48, 20, 48, 76), fill=accent, width=w)
        d.line((29, 36, 41, 36), fill=white, width=3)
        d.line((56, 36, 68, 36), fill=white, width=3)
        d.line((29, 49, 41, 49), fill=white, width=3)
        d.line((56, 49, 68, 49), fill=white, width=3)
    elif name in {"combo", "bolt"}:
        d.polygon([(54, 9), (25, 51), (45, 51), (37, 87), (73, 39), (53, 39)], fill=accent)
        d.line((54, 9, 25, 51, 45, 51, 37, 87, 73, 39, 53, 39), fill=white, width=3, joint="curve")
    elif name in {"map", "teleport"}:
        d.polygon([(15, 25), (37, 17), (60, 25), (81, 16), (81, 72), (60, 81), (37, 72), (15, 80)], outline=line, width=w)
        d.line((37, 18, 37, 72), fill=accent, width=w)
        d.line((60, 25, 60, 80), fill=accent, width=w)
        d.ellipse((48, 34, 62, 48), fill=accent)
    elif name in {"farm", "leaf"}:
        d.polygon([(48, 12), (78, 26), (74, 56), (48, 82), (22, 56), (18, 26)], outline=line, width=w)
        d.arc((26, 24, 72, 72), 185, 355, fill=accent, width=7)
        d.line((28, 67, 67, 29), fill=white, width=4)
    elif name == "server":
        for y in (18, 43, 68):
            d.rounded_rectangle((17, y, 79, y+18), radius=5, outline=line, width=w)
            d.ellipse((25, y+6, 32, y+13), fill=accent)
            d.line((43, y+9, 69, y+9), fill=white, width=3)
    else:
        d.ellipse((20, 20, 76, 76), outline=line, width=w)
    return image


def main() -> None:
    import shutil
    for name in ("actors", "valley", "arenas"):
        shutil.copyfile(ROOT / "art" / (name+".webp"), ASSETS / (name+".webp"))
    shutil.copyfile(ROOT / "TERMO-DE-USO.txt", ASSETS / "TERMO-DE-USO.txt")
    shutil.copytree(ROOT / "art" / "sprites", ASSETS / "sprites", dirs_exist_ok=True)
    from terrain import generate
    generate(ASSETS)
    logo = make_logo()
    logo.save(ASSETS / "brand_mark.png")
    hero = make_hero()
    hero.save(ASSETS / "hero_background.png", quality=94)
    logo.save(ASSETS / "app.ico", format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    for name in ("dashboard", "tools", "calendar", "folder", "settings", "play", "search", "quest", "combo", "map", "farm", "server"):
        draw_icon(name).save(ICONS / f"{name}.png")
    print("Generated launcher art in", ASSETS)


if __name__ == "__main__":
    main()
