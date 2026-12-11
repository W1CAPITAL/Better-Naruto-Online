from __future__ import annotations

import base64
import io
import lzma
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def safe_extract_bundle(encoded_path: Path, destination: Path) -> None:
    compressed = base64.b64decode(encoded_path.read_text(encoding="ascii"), validate=True)
    archive_bytes = lzma.decompress(compressed)
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as archive:
        for member in archive.getmembers():
            if not member.isfile():
                continue
            target = (destination / member.name).resolve()
            if target != root and root not in target.parents:
                raise RuntimeError(f"Unsafe path in scraper bundle: {member.name}")
            source = archive.extractfile(member)
            if source is None:
                raise RuntimeError(f"Could not read scraper bundle member: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read())


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: install.py <extracted Better-Naruto-Online project root>", file=sys.stderr)
        return 2

    project = Path(sys.argv[1]).resolve()
    if not (project / "inspector" / "inspector_core.py").is_file():
        print(f"Invalid project root: {project}", file=sys.stderr)
        return 2

    bundle_dir = Path(__file__).resolve().parent
    bundle_file = bundle_dir / "resource-catalog-bundle.b64"
    if not bundle_file.is_file():
        print(f"Missing resource catalog bundle: {bundle_file}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="bno-pc-scraper-") as temporary:
        extracted = Path(temporary)
        safe_extract_bundle(bundle_file, extracted)
        patch = extracted / "patch_resource_catalog.py"
        if not patch.is_file():
            print("The resource catalog bundle is incomplete: patch script missing.", file=sys.stderr)
            return 2
        result = subprocess.run([sys.executable, str(patch), str(project)], check=False)
        if result.returncode != 0:
            return result.returncode

    print("PC Scraper 0.4.0 installed from the verified local source bundle.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
