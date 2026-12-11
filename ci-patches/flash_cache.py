"""Passive extraction of recognizable SWF assets from Naruto Online CEF/Flash caches."""
from __future__ import annotations

import hashlib
import os
import threading
import zlib
from pathlib import Path
from typing import Iterable, Iterator

try:
    import psutil
except ImportError:
    psutil = None

PROCESS_NAMES = {"naruto online.exe", "cefsharp.browsersubprocess.exe", "launcher blue.exe"}
CACHE_FLAGS = ("--user-data-dir=", "--disk-cache-dir=", "--cache-path=")
MAX_SWF_BYTES = 64 * 1024 * 1024
MAX_CACHE_FILE_BYTES = 128 * 1024 * 1024
MAX_CACHE_FILES_PER_SCAN = 20000
MAX_CACHE_SCAN_BYTES = 512 * 1024 * 1024
MAX_CACHE_SWF_TOTAL = 512 * 1024 * 1024
SKIP_NAMES = {"cookies", "cookies-journal", "login data", "login data-journal", "web data", "history", "preferences"}
SKIP_SUFFIXES = {".sol", ".sqlite", ".sqlite3", ".db", ".db-journal"}


def extract_swf_assets(data: bytes, max_asset_bytes: int = MAX_SWF_BYTES) -> Iterator[tuple[int, bytes]]:
    blob = bytes(data)
    cursor = 0
    while cursor + 8 <= len(blob):
        positions = [blob.find(sig, cursor) for sig in (b"FWS", b"CWS", b"ZWS")]
        positions = [pos for pos in positions if pos >= 0]
        if not positions:
            return
        offset = min(positions)
        signature = blob[offset:offset + 3]
        version = blob[offset + 3]
        declared = int.from_bytes(blob[offset + 4:offset + 8], "little")
        if not 1 <= version <= 50 or not 8 <= declared <= max_asset_bytes:
            cursor = offset + 3
            continue
        if signature == b"FWS":
            end = offset + declared
            if end <= len(blob):
                yield offset, blob[offset:end]
                cursor = end
                continue
        elif signature == b"CWS":
            compressed = blob[offset + 8:]
            try:
                decoder = zlib.decompressobj()
                decoded = decoder.decompress(compressed, declared)
                if decoder.eof and len(decoded) == declared - 8:
                    used = len(compressed) - len(decoder.unused_data)
                    end = offset + 8 + used
                    if used and end <= len(blob):
                        yield offset, blob[offset:end]
                        cursor = end
                        continue
            except zlib.error:
                pass
        elif signature == b"ZWS" and offset + 12 <= len(blob):
            compressed_size = int.from_bytes(blob[offset + 8:offset + 12], "little")
            end = offset + 12 + compressed_size
            if 5 <= compressed_size <= max_asset_bytes and end <= len(blob):
                yield offset, blob[offset:end]
                cursor = end
                continue
        cursor = offset + 3


def _process_info(proc):
    try:
        info = getattr(proc, "info", {}) or {}
        name = info.get("name") or getattr(proc, "name", lambda: "")()
        cmdline = info.get("cmdline")
        if cmdline is None:
            cmdline = proc.cmdline()
        exe = info.get("exe")
        if not exe:
            exe = proc.exe()
        return str(name or "").lower(), [str(x) for x in (cmdline or [])], str(exe or "")
    except Exception:
        return "", [], ""


def inspect_runtime(processes=None) -> list[dict[str, object]]:
    if processes is None:
        processes = psutil.process_iter(["pid", "name", "cmdline", "exe"]) if psutil else []
    result = []
    for proc in processes:
        name, cmdline, _ = _process_info(proc)
        if name not in PROCESS_NAMES:
            continue
        modules = []
        try:
            for item in proc.memory_maps(grouped=False):
                module = Path(str(getattr(item, "path", ""))).name
                if module and any(tag in module.lower() for tag in ("cef", "flash", "pepper")) and module not in modules:
                    modules.append(module[:120])
        except Exception:
            pass
        flags = []
        for arg in cmdline:
            low = arg.lower()
            if low.startswith("--user-data-dir="):
                flags.append("user-data-dir")
            elif low.startswith("--disk-cache-dir="):
                flags.append("disk-cache-dir")
            elif low.startswith("--remote-debugging-port="):
                flags.append("remote-debugging-port")
        pid = getattr(proc, "pid", None)
        result.append({"process": name, "pid": pid if isinstance(pid, int) else None,
                       "modules": sorted(modules), "cache_flags": sorted(set(flags))})
    return result


def discover_cache_roots(processes=None, environ=None) -> list[Path]:
    env = dict(os.environ if environ is None else environ)
    if processes is None:
        processes = psutil.process_iter(["pid", "name", "cmdline", "exe"]) if psutil else []
    roots = set()
    flash_found = False
    for proc in processes:
        name, cmdline, exe = _process_info(proc)
        if name not in PROCESS_NAMES:
            continue
        for arg in cmdline:
            low = arg.lower()
            for flag in CACHE_FLAGS:
                if low.startswith(flag):
                    value = arg[len(flag):].strip().strip('"')
                    if value:
                        candidate = Path(value).expanduser()
                        roots.add(candidate)
                        if flag == "--user-data-dir=":
                            roots.add(candidate / "Cache")
                            roots.add(candidate / "Default" / "Cache")
        if exe:
            parent = Path(exe).expanduser().parent
            for child in ("Cache", "cache", "User Data", "CEF", "Pepper Data"):
                roots.add(parent / child)
        try:
            if any("flashplayer" in str(m.path).lower() or "pepflashplayer" in str(m.path).lower()
                   for m in proc.memory_maps(grouped=False)):
                flash_found = True
        except Exception:
            pass
    for key in ("APPDATA", "LOCALAPPDATA"):
        if not env.get(key):
            continue
        base = Path(env[key])
        for relative in (Path("OASGames") / "Naruto Online", Path("OASGames") / "NarutoOnline", Path("Naruto Online")):
            game_root = base / relative
            roots.add(game_root)
            for child in ("Cache", "CEF", "User Data", "Pepper Data"):
                roots.add(game_root / child)
        if flash_found:
            flash = base / "Macromedia" / "Flash Player"
            roots.add(flash / "#SharedObjects")
            roots.add(flash / "macromedia.com" / "support" / "flashplayer" / "sys")
            roots.add(flash / "AssetCache")
    valid = []
    for root in roots:
        try:
            path = root.resolve()
            if path.is_dir() and path not in valid:
                valid.append(path)
        except (OSError, RuntimeError):
            pass
    return sorted(valid, key=lambda p: str(p).casefold())


class FlashCacheCollector:
    def __init__(self, capture_dir: Path | str, roots: Iterable[Path | str] | None = None,
                 interval: float = 2.0, max_total_bytes: int = MAX_CACHE_SWF_TOTAL):
        self.capture_dir = Path(capture_dir)
        self.assets_dir = self.capture_dir / "assets" / "flash_cache"
        self.runtime = inspect_runtime()
        self.roots = [Path(p).resolve() for p in (roots if roots is not None else discover_cache_roots())]
        self.interval = max(0.5, float(interval))
        self.max_total_bytes = max(0, int(max_total_bytes))
        self.assets_count = self.assets_bytes = 0
        self.files_scanned = self.files_skipped = self.errors = 0
        self.records: list[dict[str, object]] = []
        self._seen: dict[str, tuple[int, int]] = {}
        self._hashes: set[str] = set()
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def scan_once(self) -> int:
        before = self.assets_count
        count = scanned_bytes = 0
        for root in self.roots:
            if not root.is_dir():
                continue
            for directory, subdirs, filenames in os.walk(root):
                subdirs[:] = [d for d in subdirs if d.casefold() not in {"crashpad", "gpu cache", "code cache", "shadercache"}]
                for filename in filenames:
                    count += 1
                    if count > MAX_CACHE_FILES_PER_SCAN:
                        self.files_skipped += 1
                        return self.assets_count - before
                    path = Path(directory) / filename
                    if filename.casefold() in SKIP_NAMES or path.suffix.casefold() in SKIP_SUFFIXES:
                        self.files_skipped += 1
                        continue
                    try:
                        stat = path.stat()
                        if not path.is_file() or stat.st_size < 8 or stat.st_size > MAX_CACHE_FILE_BYTES:
                            self.files_skipped += 1
                            continue
                        sig = (int(stat.st_mtime_ns), int(stat.st_size))
                        key = str(path)
                        if self._seen.get(key) == sig:
                            continue
                        if scanned_bytes + stat.st_size > MAX_CACHE_SCAN_BYTES:
                            self.files_skipped += 1
                            return self.assets_count - before
                        data = path.read_bytes()
                        self._seen[key] = sig
                        scanned_bytes += len(data)
                        self.files_scanned += 1
                    except OSError:
                        self.errors += 1
                        continue
                    for offset, swf in extract_swf_assets(data):
                        digest = hashlib.sha256(swf).hexdigest()
                        with self._lock:
                            if digest in self._hashes:
                                continue
                            if self.assets_bytes + len(swf) > self.max_total_bytes:
                                self.files_skipped += 1
                                break
                            self.assets_dir.mkdir(parents=True, exist_ok=True)
                            target = self.assets_dir / (digest[:24] + ".swf")
                            if not target.exists():
                                tmp = target.with_suffix(".tmp")
                                tmp.write_bytes(swf)
                                tmp.replace(target)
                            self._hashes.add(digest)
                            self.assets_count += 1
                            self.assets_bytes += len(swf)
                            self.records.append({"file": "assets/flash_cache/" + target.name,
                                "source_root": root.name, "source_file": path.name[:120],
                                "offset": offset, "bytes": len(swf), "sha256": digest})
        return self.assets_count - before

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.scan_once()
        self._thread = threading.Thread(target=self._run, name="FlashCacheCollector", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self.scan_once()
            except Exception:
                self.errors += 1

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)

    def summary(self) -> dict[str, object]:
        with self._lock:
            return {"roots": [p.name for p in self.roots], "runtime": list(self.runtime),
                    "assets_count": self.assets_count, "assets_bytes": self.assets_bytes,
                    "files_scanned": self.files_scanned, "files_skipped": self.files_skipped,
                    "errors": self.errors, "records": list(self.records)}
