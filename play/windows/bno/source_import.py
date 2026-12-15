"""Safely import local OSSIA/Kaguya media into the BNO asset pack.

The importer parses SWF bitmap/action metadata only. It never executes ActionScript,
loads a Flash runtime, or modifies the online account/server.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import stat
import zipfile

from PIL import Image

from . import cosmetics, motion
from .wardrobe import LIMIT, picture, sprites

MAX_ARCHIVE_ENTRIES = 100000
MAX_ARCHIVE_BYTES = 2 << 30
MAX_ENTRY_BYTES = LIMIT
MODEL_PATHS = (
    (re.compile(r"battle/role/(?:left|right)/([0-9]{8})\.swf"), "Luta"),
    (re.compile(r"role/npc/scene/npcres/([0-9]{8})_outdoor\.swf"), "Vila"),
    (re.compile(r"user/ninja/ninjaImg/([0-9]{8})\.swf"), "Ficha"),
    (re.compile(r"role/npc/scene/npcres/([0-9]{8})_rpg\.swf"), "Missão"),
)
PORTRAIT = re.compile(r"battle/role/head_(?:176_68|110_100)/([0-9]{8})(?:/[0-9]+)?\.png")
FASHION = re.compile(r"fashion/([0-9]{8})\.png")
TRACK = re.compile(r"sound/scene/SE/([A-Za-z0-9_-]{1,90})\.mp3")
EFFECT = re.compile(r"battle/effect/([A-Za-z0-9_-]{1,90})\.swf")


def _asset_path(name):
    name = name.replace("\\", "/")
    parts = name.split("/")
    if name.startswith("/") or any(part in ("", ".", "..") for part in parts):
        return None
    try:
        index = parts.index("assets")
    except ValueError:
        return None
    return "/".join(parts[index + 1:])


def _read_archive(path):
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ARCHIVE_ENTRIES or sum(i.file_size for i in infos) > MAX_ARCHIVE_BYTES:
            raise ValueError("Arquivo de fontes acima dos limites")
        for info in infos:
            if info.is_dir() or info.flag_bits & 1 or info.file_size <= 0 or info.file_size > MAX_ENTRY_BYTES:
                continue
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                continue
            asset = _asset_path(info.filename)
            if asset is None:
                continue
            yield asset, archive.read(info)


def _model_package(raw):
    frames, actions = sprites(raw)
    motion.timeline(raw)
    if not frames or not actions:
        raise ValueError("Modelo sem imagens ou ações")
    uncompressed = len(raw) + sum(len(data) for data in frames.values())
    if uncompressed > LIMIT:
        raise ValueError("Modelo e origem acima de 32 MiB")
    out = BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr("acoes.json", json.dumps(actions, ensure_ascii=False, separators=(",", ":")))
        archive.writestr("source.swf", raw)
        for key, data in sorted(frames.items()):
            archive.writestr(f"{key}.png", data)
    package = out.getvalue()
    if len(package) > LIMIT:
        raise ValueError("Modelo convertido acima de 32 MiB")
    return package


def _write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = path.read_bytes()
        return "unchanged" if sha256(old).digest() == sha256(data).digest() else "conflict"
    path.write_bytes(data)
    return "imported"


def import_archives(archives, arte_root):
    """Import supported media without overwriting any existing local asset."""
    arte_root = Path(arte_root)
    counts = {
        "models": Counter(), "effects": Counter(), "tracks": Counter(),
        "portraits": Counter(), "fashion": Counter(), "skipped": Counter()
    }
    candidates = defaultdict(list)
    portraits, fashion, tracks, effects = {}, {}, {}, {}

    for archive_path in archives:
        archive_path = Path(archive_path)
        try:
            entries = _read_archive(archive_path)
            for asset, raw in entries:
                match = None
                for pattern, kind in MODEL_PATHS:
                    match = pattern.fullmatch(asset)
                    if match:
                        code = match.group(1)
                        priority = 0 if "/left/" in "/" + asset else 1
                        if kind != "Luta":
                            priority = 0
                        candidates[(kind, code)].append((priority, archive_path.name, asset, raw))
                        break
                if match:
                    continue
                match = PORTRAIT.fullmatch(asset)
                if match:
                    try:
                        im = picture(raw)
                        if im.size not in ((176, 68), (110, 100)):
                            raise ValueError
                    except (OSError, ValueError):
                        counts["skipped"]["portrait_invalid"] += 1
                        continue
                    portraits.setdefault(match.group(1), []).append((archive_path.name, asset, raw))
                    continue
                match = FASHION.fullmatch(asset)
                if match:
                    try:
                        im = picture(raw)
                        if im.size != (71, 84):
                            raise ValueError
                    except (OSError, ValueError):
                        counts["skipped"]["fashion_invalid"] += 1
                        continue
                    fashion.setdefault(match.group(1), []).append((archive_path.name, asset, raw))
                    continue
                match = TRACK.fullmatch(asset)
                if match:
                    try:
                        cosmetics.music(raw, len(raw) + 10)
                    except (ValueError, IndexError):
                        counts["skipped"]["track_invalid"] += 1
                        continue
                    tracks.setdefault(match.group(1), []).append((archive_path.name, asset, raw))
                    continue
                match = EFFECT.fullmatch(asset)
                if match:
                    try:
                        _model_package(raw)
                    except (ValueError, OSError, zipfile.BadZipFile):
                        counts["skipped"]["effect_incompatible"] += 1
                        continue
                    effects.setdefault(match.group(1), []).append((archive_path.name, asset, raw))
        except (OSError, zipfile.BadZipFile, ValueError):
            counts["skipped"]["invalid_archive"] += 1
            continue

    for (kind, code), options in sorted(candidates.items()):
        options.sort(key=lambda item: (item[0], item[1], item[2]))
        best_priority = options[0][0]
        preferred = [item for item in options if item[0] == best_priority]
        chosen = preferred[0]
        if any(sha256(item[3]).digest() != sha256(chosen[3]).digest() for item in preferred[1:]):
            counts["models"]["ambiguous"] += 1
            continue
        try:
            package = _model_package(chosen[3])
        except (ValueError, OSError, zipfile.BadZipFile):
            counts["models"]["incompatible"] += 1
            continue
        destination = (arte_root / "Natal" / "Atores" / f"{code}.zip" if kind == "Missão"
                       else arte_root / "Modelos" / f"{kind}-{code}.zip")
        counts["models"][_write_once(destination, package)] += 1
        counts["models"]["sources"] += 1

    for code, options in sorted(portraits.items()):
        unique = {sha256(item[2]).digest(): item for item in options}
        if len(unique) != 1:
            counts["portraits"]["ambiguous"] += 1
            continue
        counts["portraits"][_write_once(arte_root / "Natal" / "OSSIA" / f"{code}.png", next(iter(unique.values()))[2])] += 1

    for code, options in sorted(fashion.items()):
        unique = {sha256(item[2]).digest(): item for item in options}
        if len(unique) != 1:
            counts["fashion"]["ambiguous"] += 1
            continue
        counts["fashion"][_write_once(arte_root / "Natal" / "Veste" / f"{code}.png", next(iter(unique.values()))[2])] += 1

    for name, options in sorted(tracks.items()):
        unique = {sha256(item[2]).digest(): item for item in options}
        if len(unique) != 1:
            counts["tracks"]["ambiguous"] += 1
            continue
        counts["tracks"][_write_once(arte_root / "Trilhas" / f"{name}.mp3", next(iter(unique.values()))[2])] += 1

    for name, options in sorted(effects.items()):
        unique = {sha256(item[2]).digest(): item for item in options}
        if len(unique) != 1:
            counts["effects"]["ambiguous"] += 1
            continue
        try:
            package = _model_package(next(iter(unique.values()))[2])
        except (ValueError, OSError, zipfile.BadZipFile):
            counts["effects"]["incompatible"] += 1
            continue
        counts["effects"][_write_once(arte_root / "Natal" / "Efeitos" / f"{name}.zip", package)] += 1

    result = {key: dict(value) for key, value in counts.items()}
    report = {
        "format": 1,
        "source_archives": [Path(p).name for p in archives],
        "counts": result,
        "notes": [
            "SWF files were parsed as bitmap/action data only; ActionScript was never executed.",
            "Actor models retain source.swf so the launcher can validate exact action timing before swapping.",
            "MP3 files are validated but are not assigned to unrelated game tracks automatically.",
            "Existing files are never overwritten; ambiguous source variants are reported instead."
        ]
    }
    arte_root.mkdir(parents=True, exist_ok=True)
    (arte_root / "importacao-fontes.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
