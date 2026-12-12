"""Prepare one or both Play downloads, or verify the complete release in CI."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "release"
FILES = {"windows": "BetterNarutoOnline.exe", "android": "BetterNarutoOnline.apk"}
MANIFEST = ROOT / "versions.json"
SUMS = ROOT / "SHA256SUMS.txt"


def version(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", value):
        raise SystemExit(f"Use uma versão no formato X.Y.Z: {value}")
    return tuple(map(int, value.split(".")))


def inspect_file(platform, path):
    if not path.is_file() or path.is_symlink():
        raise SystemExit(f"Arquivo ausente ou inválido: {path}")
    with path.open("rb") as stream:
        if platform == "windows" and stream.read(2) != b"MZ":
            raise SystemExit(f"EXE inválido: {path}")
        if platform == "android":
            with zipfile.ZipFile(stream) as apk:
                if not {"AndroidManifest.xml", "classes.dex"} <= set(apk.namelist()):
                    raise SystemExit(f"APK incompleto: {path}")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_releases(path, builds):
    # Each line is a published Play release from the GitHub API.
    for line in path.read_text(encoding="utf-8").splitlines():
        release = json.loads(line)
        tag = release["tag_name"]
        pair = re.fullmatch(r"play-win-([0-9.]+)-android-([0-9.]+)", tag)
        if not pair:
            continue
        digests = {a["name"]: a.get("digest") for a in release["assets"]}
        for platform, previous in zip(FILES, pair.groups()):
            current = builds[platform]
            if version(current["version"]) < version(previous):
                raise SystemExit(f"Versão de {platform} anterior à de {tag}")
            digest = digests.get(FILES[platform])
            if previous == current["version"] and digest and digest != "sha256:" + current["sha256"]:
                raise SystemExit(f"Arquivo de {platform} alterado sem aumentar a versão de {tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for platform in FILES:
        parser.add_argument("--" + platform, nargs=2, metavar=("VERSION", "FILE"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--published", type=Path)
    args = parser.parse_args()
    updates = {p: getattr(args, p) for p in FILES if getattr(args, p)}
    if args.check == bool(updates) or (args.published and not args.check):
        parser.error("Escolha --check ou uma atualização com --windows e/ou --android.")

    builds = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for platform, name in FILES.items():
        build = builds[platform]
        old_version = version(build["version"])
        if platform in updates:
            new_version, source = updates[platform]
            digest = inspect_file(platform, Path(source))
            if version(new_version) <= old_version or digest == build["sha256"]:
                raise SystemExit(f"{platform} exige uma versão maior e um arquivo novo.")
            builds[platform] = {"version": new_version, "sha256": digest}
        elif inspect_file(platform, ROOT / name) != build["sha256"]:
            raise SystemExit(f"SHA-256 divergente em {name}")

    sums = "".join(f"{builds[p]['sha256']}  {FILES[p]}\n" for p in sorted(FILES))
    if args.check:
        if SUMS.read_text(encoding="utf-8") != sums:
            raise SystemExit("SHA256SUMS.txt diverge do manifesto.")
        if args.published:
            check_releases(args.published, builds)
    else:
        for platform, (_, source) in updates.items():
            target = ROOT / FILES[platform]
            if Path(source).resolve() != target.resolve():
                target.write_bytes(Path(source).read_bytes())
        MANIFEST.write_text(json.dumps(builds, indent=2) + "\n", encoding="utf-8", newline="\n")
        SUMS.write_text(sums, encoding="utf-8", newline="\n")
    for platform, build in builds.items():
        print(platform, build["version"], build["sha256"])


if __name__ == "__main__":
    main()
