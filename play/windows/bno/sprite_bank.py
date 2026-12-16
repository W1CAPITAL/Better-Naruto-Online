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
    if label in REVIEWED or label in EXTRA:
        digest.update(b"883")
    return EDITION + "-" + digest.hexdigest()[:16]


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


def render(slot, raw):
    spec = plan(slot)
    if not spec or sha256(raw).hexdigest() not in (spec["digest"], REVIEWED.get(slot.kind + slot.key)):
        return None
    frames, actions = wardrobe.sprites(raw)
    mapped = {int(k): row for k, row in spec["poses"].items()}
    if set(mapped) - frames.keys() or len(frames) - len(mapped) != (2 if slot.kind == "Luta" else 0):
        raise ValueError("Atlas incompleto")
    replacements = {}
    for key, row in mapped.items():
        original = wardrobe.picture(frames[key]).convert("RGBA")
        replacements[key] = place(frame(*row), original)
    for colors in (48, 24, 16, 12, 8):
        source = frames.copy()
        for key, im in replacements.items():
            source[key] = wardrobe.encode(im, colors)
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
