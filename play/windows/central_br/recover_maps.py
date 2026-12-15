"""Recompose incomplete BR map captures from local archives and preserve the geometry."""
from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import tempfile
import re
import struct
from zipfile import ZipFile

from PIL import Image

PREFIX = re.compile(r'(?:resources/(?:upstream/cdnnaruto-pt\.oasgames\.com/)?)?(PT_NarutoAlpha[\d.]+Build\d+/assets/scene/map/(\d+)/.+)')
TILE = re.compile(r'assets/scene/map/(\d+)/ImgItem/([a-f0-9]{32}\.jpg)')


class MapBackground:
    """AMF3 dictionary restricted to MapBgImgInfo. No generic object loading."""
    def __init__(self, data):
        if len(data) > 4 << 20:
            raise ValueError("CFG acima do limite")
        self.data = BytesIO(data)
        self.strings = []

    def byte(self):
        v = self.data.read(1)
        if not v:
            raise ValueError("CFG truncado")
        return v[0]

    def expect(self, value):
        if self.byte() != value:
            raise ValueError("Campo inesperado no CFG")

    def uint(self):
        result = 0
        for _ in range(3):
            b = self.byte()
            result = result << 7 | b & 127
            if b < 128:
                return result
        return result << 8 | self.byte()

    def string(self):
        header = self.uint()
        size = header >> 1
        if not header & 1:
            if size >= len(self.strings):
                raise ValueError("Referência inválida")
            return self.strings[size]
        if size > 256:
            raise ValueError("Caminho acima do limite")
        value = self.data.read(size)
        if len(value) != size:
            raise ValueError("Caminho truncado")
        text = value.decode("ascii")
        if text:
            self.strings.append(text)
        return text

    def rows(self):
        self.expect(17)
        header = self.uint()
        if not header & 1 or not 0 < header >> 1 <= 4096:
            raise ValueError("Quantidade de blocos inválida")
        self.expect(0)
        rows = []
        for i in range(header >> 1):
            self.expect(6)
            key = self.string()
            self.expect(10)
            self.expect(51 if i == 0 else 1)
            if i == 0:
                if [self.string() for _ in range(4)] != ["MapBgImgInfo_Class_Alias","imgY","imgX","url"]:
                    raise ValueError("Esquema de mapa incompatível")
            self.expect(4)
            y = self.uint()
            self.expect(4)
            x = self.uint()
            self.expect(6)
            rows.append((key, x, y, self.string()))
        if self.data.read(1):
            raise ValueError("Dados após a grade")
        return rows


def coordinates(map_id, map_info, cfg):
    if len(map_info) < 16:
        raise ValueError("MapInfo truncado")
    w,h,tw,th = struct.unpack_from(">4I", map_info)
    if not (0 < w*h <= 32000000 and 1 <= tw <= 4096 and 1 <= th <= 4096):
        raise ValueError("Dimensões incompatíveis")
    by_name = {}
    grid = set()
    for key,x,y,path in MapBackground(cfg).rows():
        match = TILE.fullmatch(path)
        if (not match or match[1] != map_id or key != str(x*1000+y)
                or x*tw >= w or y*th >= h or (x,y) in grid or path in by_name):
            raise ValueError("Grade com identificadores, caminhos ou coordenadas conflitantes")
        grid.add((x,y))
        by_name[path] = (x*tw,y*th,min((x+1)*tw,w),min((y+1)*th,h))
    if len(grid) != ((w+tw-1)//tw)*((h+th-1)//th):
        raise ValueError("Grade incompleta")
    return (w,h),by_name


def compose(review_path, archives, output):
    manifest = []
    with ExitStack() as stack:
        review = stack.enter_context(ZipFile(review_path))
        catalog = {}
        for archive in archives:
            z = stack.enter_context(ZipFile(archive))
            for info in z.infolist():
                match = PREFIX.fullmatch(info.filename)
                if (match and '/ImgItem/' in match[1] and not info.flag_bits&1
                        and 0 < info.file_size < 2 << 20):
                    catalog.setdefault(match[1], []).append((z,info,archive.name))
        maps = sorted(n for n in review.namelist() if re.fullmatch(r'\d+/manifest\.json',n))
        if not maps:
            raise ValueError("Pacote sem mapas revisados")
        out = stack.enter_context(ZipFile(output,"x"))
        for n in maps:
            map_id = n.split("/")[0]
            base = json.loads(review.read(n))
            metadata = {p:review.read(f"{map_id}/{p}") for p in
                        ("MapInfo.map","_scene_bg.cfg","alphaMap.png","sceneMap.jpg","captura.png")}
            for p,data in metadata.items():
                if sha256(data).hexdigest() != base["files"][p]:
                    raise ValueError(f"Arquivo alterado • {map_id}/{p}")
            dimensions, boxes = coordinates(map_id, metadata["MapInfo.map"], metadata["_scene_bg.cfg"])
            with Image.open(BytesIO(metadata.pop("captura.png"))) as im:
                canvas = im.convert("RGBA")
            with Image.open(BytesIO(metadata["alphaMap.png"])) as im:
                if im.size != dimensions:
                    raise ValueError("Máscara com dimensões divergentes")
            if canvas.size != dimensions or len(boxes) != len(base["tiles"]):
                raise ValueError(f"Captura incompatível • {map_id}")
            seen = set()
            recovered = 0
            for r in base["tiles"]:
                key = PREFIX.fullmatch(r["path"])
                path = key[1].split("/",1)[1] if key else ""
                if not key or path in seen or tuple(r["box"]) != boxes.get(path):
                    raise ValueError(f"Referência fora da grade • {map_id}")
                seen.add(path)
                if r["present"]:
                    continue
                box = boxes[path]
                if canvas.crop(box).getbbox():
                    raise ValueError(f"Mapa contém pixels no bloco marcado ausente • {map_id}")
                options = catalog.get(key[1],[])
                if not options:
                    continue
                raw = [(z.read(info),source) for z,info,source in options]
                image, source = raw[0]
                if any(data!=image for data,_ in raw):
                    raise ValueError(f"Fontes divergentes para {path}")
                with Image.open(BytesIO(image),formats=("JPEG",)) as im:
                    if im.size != (box[2]-box[0],box[3]-box[1]):
                        raise ValueError(f"Dimensões divergentes em {path}")
                    canvas.paste(im.convert("RGBA"),box[:2])
                r.update(present=True, recovered=True, source=source, sha256=sha256(image).hexdigest())
                recovered += 1
            buff = BytesIO()
            canvas.save(buff,format="PNG")
            metadata["captura.png"] = buff.getvalue()
            present = sum(bool(r["present"]) for r in base["tiles"])
            base.update(present=present, missing=len(boxes)-present, recovered=recovered, pixel_checks=present)
            base["files"]={p:sha256(data).hexdigest() for p,data in metadata.items()}
            for p,data in metadata.items():
                out.writestr(f"{map_id}/{p}",data)
            out.writestr(n,json.dumps(base,indent=2,ensure_ascii=False))
            manifest.append({p:base[p] for p in ("id","width","height","expected","present","missing","recovered","files")})
        out.writestr("verification.json",json.dumps(manifest,indent=2,ensure_ascii=False))
        out.writestr("LEIA-ME.txt","Capturas recompostas para revisão offline.\n"
                     "As lacunas permanecem transparentes. Use verification.json para conferir a cobertura.\n"
                     "MapInfo, alphaMap, sceneMap e o CFG são cópias verificadas dos arquivos anteriores.\n"
                     "A imagem de captura mantém as coordenadas originais e não é um arquivo de instalação.\n")
    return manifest


def export_installable_tiles(review_path, output):
    """Export reviewed recovered map blocks as installable BNO visual overrides.

    The review archive contains a verified composite PNG rather than the original
    recovered JPEG bytes. Crops are therefore re-encoded as JPEG at the original
    tile dimensions and are explicitly labelled as visual reconstructions.
    """
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = []
    total_tiles = 0
    with ZipFile(review_path) as review, ZipFile(output, "w", compression=8) as out:
        maps = sorted(n for n in review.namelist() if re.fullmatch(r"[0-9]+/manifest\.json", n))
        if not maps:
            raise ValueError("Pacote sem mapas revisados")
        for name in maps:
            map_id = name.split("/")[0]
            base = json.loads(review.read(name))
            if str(base.get("id")) != map_id:
                raise ValueError(f"ID divergente no mapa {map_id}")
            metadata = {p: review.read(f"{map_id}/{p}") for p in
                        ("MapInfo.map", "_scene_bg.cfg", "alphaMap.png", "sceneMap.jpg", "captura.png")}
            for path, data in metadata.items():
                expected = base.get("files", {}).get(path)
                if not isinstance(expected, str) or sha256(data).hexdigest() != expected:
                    raise ValueError(f"Hash ou integridade divergente • {map_id}/{path}")
            dimensions, boxes = coordinates(map_id, metadata["MapInfo.map"], metadata["_scene_bg.cfg"])
            with Image.open(BytesIO(metadata["captura.png"])) as image:
                capture = image.convert("RGBA")
            if capture.size != dimensions:
                raise ValueError(f"Dimensões da captura divergentes • {map_id}")
            exported = []
            for tile in base.get("tiles", []):
                if not tile.get("recovered"):
                    continue
                match = PREFIX.fullmatch(tile.get("path", ""))
                if not match or match[2] != map_id:
                    raise ValueError(f"Caminho de bloco inválido • {map_id}")
                relative = match[1].split("/", 1)[1]
                box = boxes.get(relative)
                if not box or tuple(tile.get("box", ())) != box:
                    raise ValueError(f"Coordenadas divergentes • {map_id}/{relative}")
                crop = capture.crop(box)
                if crop.size != (box[2]-box[0], box[3]-box[1]) or not crop.getbbox():
                    raise ValueError(f"Bloco recuperado vazio • {map_id}/{relative}")
                if crop.getchannel("A").getextrema() != (255, 255):
                    raise ValueError(f"Bloco recuperado contém transparência • {map_id}/{relative}")
                encoded = BytesIO()
                crop.convert("RGB").save(encoded, format="JPEG", quality=95, subsampling=0, optimize=True)
                data = encoded.getvalue()
                target = f"Natal/Mapas/{map_id}/{Path(relative).name}"
                out.writestr(target, data)
                exported.append({
                    "path": target,
                    "source_path": tile["path"],
                    "source_archive": tile.get("source"),
                    "source_sha256": tile.get("sha256"),
                    "sha256": sha256(data).hexdigest(),
                    "width": crop.width,
                    "height": crop.height,
                    "encoding": "JPEG re-encoded from verified review composite"
                })
            total_tiles += len(exported)
            manifest.append({"id": map_id, "tiles": len(exported), "items": exported})
        if not total_tiles:
            raise ValueError("Nenhum bloco recuperado e validado para instalação")
        out.writestr("mapas-importados.json", json.dumps({
            "format": 1,
            "tiles": total_tiles,
            "maps": manifest,
            "notes": [
                "Extraia o conteúdo dentro da pasta Arte, preservando a pasta Natal.",
                "Os blocos são recortes re-encodados de capturas de revisão verificadas.",
                "A alteração é somente visual; MapInfo, CFG, colisões e dados do servidor não são modificados."
            ]
        }, ensure_ascii=False, indent=2))
        out.writestr("LEIA-ME.txt",
                     "BNO • Blocos de mapas revisados\n\n"
                     "Feche o Naruto Online e o BNO Play. Extraia a pasta Natal dentro de Arte. "
                     "Abra o launcher e execute novamente a preparação visual. "
                     "Os arquivos são blocos visuais re-encodados; colisões e dados do servidor permanecem originais.\n")
    return {"maps": len(manifest), "tiles": total_tiles, "output": str(output)}


def install_review_tiles(review_path, arte_root):
    """Install verified review crops into Arte without replacing existing files."""
    arte_root = Path(arte_root).resolve()
    with tempfile.TemporaryDirectory(prefix="bno-map-review-") as tmp:
        package = Path(tmp) / "mapas-instalaveis.zip"
        result = export_installable_tiles(review_path, package)
        imported = unchanged = conflicts = 0
        with ZipFile(package) as archive:
            manifest = json.loads(archive.read("mapas-importados.json"))
            for group in manifest.get("maps", []):
                for item in group.get("items", []):
                    relative = PurePosixPath(item.get("path", ""))
                    if (not relative.parts or relative.parts[0] != "Natal" or
                            any(part in ("", ".", "..") for part in relative.parts)):
                        raise ValueError("Caminho de instalação inválido")
                    data = archive.read(relative.as_posix())
                    if sha256(data).hexdigest() != item.get("sha256"):
                        raise ValueError("Hash do bloco exportado diverge")
                    destination = arte_root.joinpath(*relative.parts)
                    if not destination.resolve().is_relative_to(arte_root):
                        raise ValueError("Destino fora da pasta Arte")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    if destination.exists():
                        old = destination.read_bytes()
                        if sha256(old).digest() == sha256(data).digest():
                            unchanged += 1
                        else:
                            conflicts += 1
                        continue
                    destination.write_bytes(data)
                    imported += 1
        return {
            "maps": result["maps"],
            "tiles": result["tiles"],
            "imported": imported,
            "unchanged": unchanged,
            "conflicts": conflicts
        }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("review",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("archives",type=Path,nargs="+")
    args = cli.parse_args()
    results = compose(args.review,args.archives,args.output)
    print(json.dumps(results,ensure_ascii=False,indent=2))
