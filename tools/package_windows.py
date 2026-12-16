"""Assemble a standalone Windows launcher distribution from approved media and CI outputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import time
import urllib.request
import zipfile

PANELS = {
    "BNO-Conferir-Recursos-BR.html", "Central-BR.html", "BNO-Jutsus-0.6.5.html",
    "Revisao/Acervo-PT/BNO-Previa-Acervo-PT.html",
}
LAUNCHER = {"BetterNarutoOnline.exe", "LICENSE", "TERMO-DE-USO.txt",
            "THIRD_PARTY_NOTICES.md", "LEIA-ME-R8.8.txt"}
MEDIA_TYPES = {".jpg", ".png", ".bin", ".flv", ".json", ".mp3", ".zip"}


def check(condition, why):
    if not condition:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def fetch_blob(sha):
    check(re.fullmatch("[0-9a-f]{40}", sha), "Invalid blob ID")
    url = "https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"] + "/git/blobs/" + sha
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github.raw+json",
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read(4 << 20)
            git_id = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            check(git_id == sha, "Unexpected media part " + sha)
            return data
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def download(manifest, target):
    parts = manifest["blobs"]
    check(0 < len(parts) <= 200, "Unexpected number of media parts")
    with target.open("xb") as dest, ThreadPoolExecutor(max_workers=3) as pool:
        for offset in range(0, len(parts), 12):
            for data in pool.map(fetch_blob, parts[offset:offset+12]):
                dest.write(data)
            print(f"{min(len(parts), offset+12)}/{len(parts)}", flush=True)


def validate_media(archive, count):
    names = archive.namelist()
    check(PANELS.issubset(names), "Missing desktop panel")
    check(len(names) == len(set(x.casefold() for x in names)) == count + len(PANELS),
          "Duplicate or missing file")
    for name in names:
        if name in PANELS:
            continue
        path = PurePosixPath(name)
        check(name.startswith("Arte/") and path.as_posix() == name and ".." not in path.parts
              and not re.search(r'[\\:\x00-\x1f]', name) and path.suffix.lower() in MEDIA_TYPES,
              "Unexpected package entry " + name)
    manifest = json.loads(archive.read("Arte/Natal/Edicao85/pacote.json"))
    for key, sha in manifest.items():
        check(hashlib.sha256(archive.read("Arte/Natal/" + key)).hexdigest() == sha,
              "Artwork mismatch " + key)


def assemble(spec, media, launcher, output):
    check(digest(media) == spec["sha256"], "Media checksum mismatch")
    check(digest(launcher) == spec["launcher_sha256"], "Launcher checksum mismatch")
    check(not output.exists(), "Use an empty output path")
    with zipfile.ZipFile(media) as asset, zipfile.ZipFile(launcher) as app:
        validate_media(asset, spec["assets"])
        check(set(app.namelist()) == LAUNCHER and len(app.namelist()) == len(LAUNCHER),
              "Unexpected files in Windows artifact")
        check(app.read("BetterNarutoOnline.exe")[:2] == b"MZ", "Invalid EXE")
        check(b"R8.8" in app.read("TERMO-DE-USO.txt"), "Missing current terms")
        shutil.copyfile(media, output)
        with zipfile.ZipFile(output, "a", zipfile.ZIP_DEFLATED) as bundle:
            for name in sorted(LAUNCHER):
                bundle.writestr(app.getinfo(name), app.read(name))
    with zipfile.ZipFile(output) as final:
        check(final.testzip() is None, "Failed CRC")
        print(f"{len(final.namelist())} files verified")
    value = digest(output)
    output.with_suffix(".sha256").write_text(f"{value}  {output.name}\n", encoding="ascii")
    print(value, output.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("launcher", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--media", type=Path)
    args = parser.parse_args()
    spec = json.loads(args.manifest.read_text())
    media = args.media or args.output.with_suffix(".media")
    if not args.media:
        download(spec, media)
    assemble(spec, media, args.launcher, args.output)
