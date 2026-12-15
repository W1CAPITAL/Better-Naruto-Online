"""Offline, explicit crops of authorized actor/VFX sheets. No game/cache access."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import zipfile

from PIL import Image

MAX_SIDE = 4096
MAX_FRAMES = 256
MAX_BYTES = 32 << 20


def digest(data):
    return sha256(data).hexdigest()


def vector(value, count):
    if not isinstance(value, list) or len(value) != count or any(type(x) is not int for x in value):
        raise ValueError("Use coordenadas inteiras explícitas")
    return value


def prepare(source, spec):
    """Return a neutral staging bundle. Names are local labels, never game IDs."""
    if len(source) > MAX_BYTES or not isinstance(spec, dict) or spec.get("source_sha256") != digest(source):
        raise ValueError("Fonte diferente ou acima do limite")
    with Image.open(io.BytesIO(source)) as original:
        if original.format != "PNG" or not 1 <= min(original.size) <= max(original.size) <= MAX_SIDE:
            raise ValueError("Use PNG de até 4096 pixels por lado")
        if "A" not in original.getbands() and "transparency" not in original.info:
            raise ValueError("A prancha precisa de transparência real")
        sheet = original.convert("RGBA")
    canvas = vector(spec.get("canvas"), 2)
    anchor = vector(spec.get("anchor"), 2)
    w, h = canvas
    if not 8 <= min(w, h) <= max(w, h) <= 1024 or not (0 <= anchor[0] < w and 0 <= anchor[1] < h):
        raise ValueError("Canvas ou âncora de destino inválidos")
    entries = spec.get("frames")
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_FRAMES or w*h*len(entries) > 16_777_216:
        raise ValueError("Lote de quadros fora do limite")
    label = spec.get("label")
    if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", label):
        raise ValueError("Rótulo local inválido")
    manifest = dict(schema=1, status="staged_unmapped", source_sha256=digest(source),
                    label=label, canvas=canvas, anchor=anchor, frames=[])
    files = {}
    used = set()
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError("Quadro inválido")
        box = vector(entry.get("box"), 4)
        sx, sy = vector(entry.get("anchor"), 2)
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= sheet.width and 0 <= y0 < y1 <= sheet.height
                and x0 <= sx < x1 and y0 <= sy < y1):
            raise ValueError("Recorte ou âncora fora da prancha")
        if tuple(box) in used or any(x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1 for b in used):
            raise ValueError("Recortes duplicados ou sobrepostos")
        used.add(tuple(box))
        layer = entry.get("layer")
        action = entry.get("action")
        if layer not in ("body", "vfx") or not isinstance(action, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", action):
            raise ValueError("Identifique ação local e camada body/vfx")
        crop = sheet.crop(box)
        a = crop.getchannel("A")
        if a.getextrema()[0] != 0:
            raise ValueError("Quadro sem área transparente")
        bounds = a.getbbox()
        if bounds is None or a.getextrema()[1] < 32:
            raise ValueError("Quadro vazio")
        if bounds[0] == 0 or bounds[1] == 0 or bounds[2] == crop.width or bounds[3] == crop.height:
            raise ValueError("Arte toca a borda do recorte; revise o isolamento")
        # Retain soft alpha and exact pixel positions relative to the declared anchor.
        dx, dy = anchor[0] + x0 - sx, anchor[1] + y0 - sy
        bx, by, br, bb = bounds
        if not (0 <= dx+bx < dx+br <= w and 0 <= dy+by < dy+bb <= h):
            raise ValueError("O canvas cortaria pixels visíveis")
        frame = Image.new("RGBA", (w, h))
        frame.paste(crop.crop(bounds), (dx+bx, dy+by))
        # Clear invisible RGB only; preserve all visible and translucent pixels.
        frame.paste((0, 0, 0, 0), mask=frame.getchannel("A").point(lambda n: 255 if n == 0 else 0))
        buffer = io.BytesIO()
        frame.save(buffer, "PNG", optimize=True)
        data = buffer.getvalue()
        name = f"{layer}/{action}/{i:04d}.png"
        files[name] = data
        manifest["frames"].append(dict(path=name, action=action, layer=layer, box=box,
                                       source_anchor=[sx, sy], sha256=digest(data),
                                       pixel_sha256=digest(frame.tobytes())))
    # Repeated frames may be intentional holds, but report them instead of counting
    # them as different poses. No action timing or target IDs are inferred.
    manifest["distinct_poses"] = len({x["pixel_sha256"] for x in manifest["frames"]})
    if sum(map(len, files.values())) > MAX_BYTES:
        raise ValueError("Pacote de imagens acima de 32 MiB")
    return manifest, files


def write_bundle(source, spec, path):
    manifest, files = prepare(source, spec)
    # Exclusive creation: never overwrite previous production or write to live cache.
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr("staging.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        for name, content in files.items():
            z.writestr(name, content)
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("png", type=Path)
    p.add_argument("spec", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if args.png.stat().st_size > MAX_BYTES or args.spec.stat().st_size > (1 << 20):
        p.error("Entrada acima do limite")
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    result = write_bundle(args.png.read_bytes(), spec, args.output)
    print(json.dumps({"status": result["status"], "frames": len(result["frames"]),
                      "distinct_poses": result["distinct_poses"]}))


if __name__ == "__main__":
    main()
