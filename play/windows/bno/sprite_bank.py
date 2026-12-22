"""R8.7. One atlas for the launcher, campaign and reviewed PT bitmap slots."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageOps

from . import wardrobe, outfit

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
ROOT = ROOT / ("assets" if getattr(sys, "frozen", False) else "art") / "sprites"
MAPS = {"10015": ROOT / "canion.webp", "10057": ROOT / "vila.webp"}
GRIDS = json.loads((ROOT / "grades.json").read_text(encoding="utf8"))
BR_GRIDS = json.loads((ROOT / "mapas-br.json").read_text(encoding="utf8"))
BOXES = json.loads((ROOT / "atlas.json").read_text(encoding="utf8"))
PLANS = json.loads((ROOT / "br.json").read_text(encoding="utf8"))
EDITION = "-atlas87-" + sha256((ROOT / "br.json").read_bytes() + (ROOT / "atlas.json").read_bytes()).hexdigest()[:16]


@lru_cache(maxsize=4)
def sheet(name):
    with Image.open(ROOT / (name + ".webp")) as src:
        return src.convert("RGBA")


def frame(name, index, mirror=False):
    result = sheet(name).crop(BOXES[name][index])
    return ImageOps.mirror(result) if mirror else result


# Alternative BR streams with verified pose IDs, timing and body bounds.
REVIEWED = {
    "Luta10000101": "9bcf32dcfcfafcac5dfca6b608bf22220ea51ea0814987d93500d29c7ac0f9c6",
    "Vila10000101": "cbf861326ccc96cf9a45ed558d649c5add0f447915790e3c0f40bfe0c1081182",
    "Luta13104401": "fd75df9b0c158c40c5eb6308ba66640922ede1cde1a2c3df457966e50bbfe081",
}
# Match the action XML, public symbols and EVERY bitmap id and dimension.
# Recompression or a previous palette edit can change the file hash alone.
GEOMETRY = {
    "Vila10000101": "dd06a8d3bbd399fade9c28a3a25d42a6a4e80d4d94d3d64f167b77771f5c46aa",
    "Luta10000101": "672a69820bb8e174dcf38d12d1b7d0f1de729d20451410186110cb6e96bfcd2d",
    "Luta13104401": "4332245869b1998045844d88b92751b68df73b74729d6d40cc7db9260bfb68d3",
    "Ficha10000101": "59740ed6fefa30b61b926ff273f9a9ab519f122619cf196217b2831ad4ff9e15",
    "Vila19000301": "722ec4c68daaf6e5a6e10adbacb37fe03ff82b2fc1e8552e4b31a8af0bf79717",
    "Vila19000701": "886f9831ec3537b6008f82afec61054ab5554d5c9d7aad5cc5655e8fde1fa039",
}
EXTRA = {
    "Ficha10000101": {
        "digest": "39f6fd4ae29fed886ffbb1c96bdb88cb9b6254bb4900ea98528d9b49bf769599",
        "poses": {"3": ["rubi-luta", 0, False]},
    },
}


def native_battle(slot):
    # Keep the body of each side and action, including its native anchor.
    return slot.kind == "Luta" and slot.key.startswith(("110001", "110016"))


def plan(slot):
    label = slot.kind + slot.key
    return PLANS.get(label) or EXTRA.get(label)


@lru_cache(maxsize=8)
def revision(label):
    digest = sha256()
    for name in sorted({row[0] for row in (PLANS.get(label) or EXTRA[label])["poses"].values()}):
        digest.update((ROOT / (name + ".webp")).read_bytes())
    if label in GEOMETRY:
        digest.update(GEOMETRY[label].encode())
    pose_revision = "-direcao3" if label == "Vila10000101" else ""
    return EDITION + "-" + digest.hexdigest()[:16] + pose_revision


def mass(image):
    return sum(i * n for i, n in enumerate(image.getchannel("A").histogram())) / 255


def place(src, original):
    """Keep the baseline and center, accounting for the new costume silhouette."""
    ow, oh = original.size
    fraction = mass(src) / (src.width * src.height)
    target = mass(original) / fraction
    ratio = src.width / src.height
    h = min(oh, max(round(oh * .84), round((target / ratio) ** .5)))
    w = min(ow, max(round(ow * .67), round(h * ratio)))
    if w * h > 1.54 * target:
        h = max(round(oh * .83), round(1.50 * target / w))
        w = min(w, max(round(ow * .65), round(1.53 * target / h)))
    if w * h < .68 * target:
        h = oh
        w = min(ow, max(w, round(.70 * target / h)))
    canvas = Image.new("RGBA", original.size)
    canvas.paste(src.resize((w,h), Image.Resampling.LANCZOS), ((ow-w)//2, oh-h))
    return canvas


def encode_pose(image, colors, minimum_mass):
    encoded = wardrobe.encode(image, colors)
    if minimum_mass and mass(wardrobe.picture(encoded).convert("RGBA")) < minimum_mass <= mass(image):
        # Increase precision only for poses whose alpha lost too much area.
        # Raising every pose's palette would exceed the native SWF slot.
        for extra in (32, 48, 64, 96, 0):
            if extra and extra <= colors:
                continue
            encoded = wardrobe.encode(image, extra)
            if mass(wardrobe.picture(encoded).convert("RGBA")) >= minimum_mass:
                break
    return encoded


def rubi_village_pose(row, original):
    sheet_name, index, mirror = row
    # The lateral running drawings face the opposite way from their idle
    # counterparts. The native timeline already mirrors the shared right side.
    if sheet_name == "rubi-vila" and index >= 5 and index % 5 in (1, 2, 3):
        mirror = not mirror
    sprite = frame(sheet_name, index, mirror)
    target = original.getchannel("A").getbbox()
    bounds = sprite.getchannel("A").getbbox()
    if not target or not bounds:
        raise ValueError("Pose de vila sem silhueta")
    x, y, right, bottom = target
    fitted = sprite.crop(bounds).resize((right-x, bottom-y), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", original.size)
    canvas.paste(fitted, (x,y))
    return canvas


def render(slot, raw):
    spec = plan(slot)
    if not spec:
        return None
    label = slot.kind + slot.key
    exact = sha256(raw).hexdigest() in (spec["digest"], REVIEWED.get(label))
    if not exact and label not in GEOMETRY:
        return None
    try:
        frames, actions = wardrobe.sprites(raw)
        if not exact:
            sizes = [(i,*wardrobe.picture(data).size) for i,data in sorted(frames.items())]
            fingerprint = sha256((outfit.signature(raw)+repr(sizes)).encode()).hexdigest()
            if fingerprint != GEOMETRY[label]:
                return None
    except (ValueError, IndexError, OSError):
        if exact:
            raise
        return None
    mapped = {int(k): row for k, row in spec["poses"].items()}
    if set(mapped) - frames.keys() or len(frames) - len(mapped) != (2 if slot.kind == "Luta" else 0):
        raise ValueError("Atlas incompleto")
    replacements = {}
    minimum_mass = {}
    for key, row in mapped.items():
        original = wardrobe.picture(frames[key]).convert("RGBA")
        if label == "Vila10000101":
            replacements[key] = rubi_village_pose(row, original)
            minimum_mass[key] = outfit.MIN_BODY_MASS * mass(original)
        else:
            replacements[key] = place(frame(*row), original)
    for colors in (48, 24, 16, 12, 8):
        source = frames.copy()
        for key, im in replacements.items():
            source[key] = encode_pose(im, colors, minimum_mass.get(key, 0))
        try:
            output, count, swapped = wardrobe.paint(raw, 0, (source, actions), exact_only=True)
        except ValueError as exc:
            if "maior que o espaço" not in str(exc):
                raise
            continue
        if swapped != len(mapped) or wardrobe.sprites(output) != (source, actions):
            raise ValueError("Sequência parcial do atlas")
        if slot.kind == "Vila":
            outfit.check_walk(frames, actions, source)
        return output, count, swapped
    raise ValueError("Atlas acima do espaço disponível")
