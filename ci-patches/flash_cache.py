"""Bounded, passive extraction of recognizable SWF assets from local CEF caches."""
from __future__ import annotations

import hashlib
import os
import threading
import zlib
from pathlib import Path
from typing import Iterable, Iterator

try:
    import psutil
except ImportError:  # pragma: no cover - optional in source-only environments
    psutil = None

PROCESS_NAMES = {"naruto online.exe", "cefsharp.browsersubprocess.exe", "launcher blue.exe"}
CACHE_FLAGS = ("--user-data-dir=", "--disk-cache-dir=", "--cache-path=")
SKIP_NAMES = {"cookies", "cookies-journal", "login data", "login data-journal", "web data", "history", "preferences"}
SKIP_SUFFIXES = {".sol", ".sqlite", ".sqlite3", ".db", ".db-journal"}
MAX_SWF_BYTES = 64 * 1024 * 1024
MAX_CACHE_FILE_BYTES = 128 * 1024 * 1024
MAX_CACHE_FILES_PER_SCAN = 20000
MAX_CACHE_SCAN_BYTES = 512 * 1024 * 1024
MAX_CACHE_SWF_TOTAL = 512 * 1024 * 1024


def extract_swf_assets(data: bytes, max_asset_bytes: int = MAX_SWF_BYTES) -> Iterator[tuple[int, bytes]]:
    """Yield validated FWS/CWS files embedded in a cache blob, with their offsets."""
    blob = bytes(data)
    cursor = 0
    while cursor + 8 <= len(blob):
        positions = [blob.find(signature, cursor) for signature in (b"FWS", b"CWS")]
        positions = [position for position in positions if position >= 0]
        if not positions:
            return
        offset = min(positions)
        signature = blob[offset:offset + 3]
        version = blob[offset + 3]
        declared_length = int.from_bytes(blob[offset + 4:offset + 8], "little")
        if not 1 <= version <= 50 or not 8 <= declared_length <= max_asset_bytes:
            cursor = offset + 3
            continue
        if signature == b"FWS":
            end = offset + declared_length
            if end <= len(blob):
                yield offset, blob[offset:end]
                cursor = end
                continue
        else:
            compressed = blob[offset + 8:]
            try:
                decoder = zlib.decompressobj()
                decoded = decoder.decompress(compressed, declared_length - 8)
                if decoder.eof and len(decoded) == declared_length - 8:
                    consumed = len(compressed) - len(decoder.unused_data)
                    end = offset + 8 + consumed
                    if consumed > 0 and end <= len(blob):
                        yield offset, blob[offset:end]
                        cursor = end
                        continue
            except zlib.error:
                pass
        cursor = offset + 3


def _process_info(proc) -> tuple[str, list[str], str]:
    try:
        info = getattr(proc, "info", {}) or {}
        name = info.get("name") or getattr(proc, "name", lambda: "")()
        cmdline = info.get("cmdline")
        if cmdline is None:
            cmdline = proc.cmdline()
        executable = info.get("exe")
        if not executable:
            executable = proc.exe()
        return str(name or "").lower(), [str(item) for item in (cmdline or [])], str(executable or "")
    except Exception:
        return "", [], ""


def _iter_processes():
    if psutil is None:
        return []
    try:
        return list(psutil.process_iter(["pid", "name", "cmdline", "exe"]))
    except Exception:
        return []


def inspect_runtime(processes=None) -> list[dict[str, object]]:
    """Report module basenames and cache/debug flags, never full user paths."""
    processes = _iter_processes() if processes is None else processes
    result = []
    for proc in processes:
        name, cmdline, _executable = _process_info(proc)
        if name not in PROCESS_NAMES:
            continue
        modules: set[str] = set()
        try:
            for item in proc.memory_maps(grouped=False):
                module = Path(str(getattr(item, "path", ""))).name
                if module and any(tag in module.lower() for tag in ("cef", "flash", "pepper")):
                    modules.add(module[:120])
        except Exception:
            pass
        flags = set()
        for argument in cmdline:
            lowered = argument.lower()
            if lowered.startswith("--user-data-dir="):
                flags.add("user-data-dir")
            elif lowered.startswith("--disk-cache-dir="):
                flags.add("disk-cache-dir")
            elif lowered.startswith("--cache-path="):
                flags.add("cache-path")
            elif lowered.startswith("--remote-debugging-port="):
                flags.add("remote-debugging-port")
        pid = getattr(proc, "pid", None)
        result.append({
            "process": name,
            "pid": pid if isinstance(pid, int) else None,
            "modules": sorted(modules),
            "cache_flags": sorted(flags),
        })
    return result


def discover_cache_roots(processes=None, environ=None) -> list[Path]:
    """Find only cache roots explicitly associated with the game/CEF processes."""
    processes = _iter_processes() if processes is None else processes
    env = dict(os.environ if environ is None else environ)
    candidates: set[Path] = set()
    for proc in processes:
        name, cmdline, executable = _process_info(proc)
        if name not in PROCESS_NAMES:
            continue
        for argument in cmdline:
            lowered = argument.lower()
            for flag in CACHE_FLAGS:
                if lowered.startswith(flag):
                    value = argument[len(flag):].strip().strip('"')
                    if value:
                        root = Path(value).expanduser()
                        candidates.add(root)
                        if flag == "--user-data-dir=":
                            candidates.add(root / "Cache")
                            candidates.add(root / "Default" / "Cache")
        if executable:
            parent = Path(executable).expanduser().parent
            for relative in (
                Path("Cache"), Path("cache"), Path("User Data") / "Default" / "Cache",
                Path("CEF") / "Cache", Path("Pepper Data"),
            ):
                candidates.add(parent / relative)
    for variable in ("LOCALAPPDATA", "APPDATA"):
        value = env.get(variable)
        if not value:
            continue
        base = Path(value)
        for game_folder in (
            Path("OASGames") / "Naruto Online",
            Path("OASGames") / "NarutoOnline",
            Path("Naruto Online"),
        ):
            game_root = base / game_folder
            for relative in (Path("Cache"), Path("User Data") / "Default" / "Cache", Path("CEF") / "Cache"):
                candidates.add(game_root / relative)
    valid = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            if resolved.is_dir():
                valid.add(resolved)
        except (OSError, RuntimeError):
            continue
    return sorted(valid, key=lambda path: str(path).casefold())


class FlashCacheCollector:
    """Scan associated cache directories and copy only validated SWF assets."""

    def __init__(
        self,
        capture_dir: Path | str,
        roots: Iterable[Path | str] | None = None,
        interval: float = 5.0,
        max_total_bytes: int = MAX_CACHE_SWF_TOTAL,
    ):
        self.capture_dir = Path(capture_dir)
        self.assets_dir = self.capture_dir / "assets" / "flash_cache"
        self.runtime = inspect_runtime()
        self.roots = [Path(path).resolve() for path in (roots if roots is not None else discover_cache_roots())]
        self.interval = max(1.0, float(interval))
        self.max_total_bytes = max(0, int(max_total_bytes))
        self.assets_count = 0
        self.assets_bytes = 0
        self.files_scanned = 0
        self.files_skipped = 0
        self.errors = 0
        self.records: list[dict[str, object]] = []
        self._seen: dict[str, tuple[int, int]] = {}
        self._hashes: set[str] = set()
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def scan_once(self) -> int:
        previous_count = self.assets_count
        file_count = 0
        scanned_bytes = 0
        for root in self.roots:
            if not root.is_dir():
                continue
            for directory, subdirs, filenames in os.walk(root):
                subdirs[:] = [name for name in subdirs if name.casefold() not in {
                    "crashpad", "gpu cache", "code cache", "shadercache", "grshadercache"
                }]
                for filename in filenames:
                    file_count += 1
                    if file_count > MAX_CACHE_FILES_PER_SCAN:
                        self.files_skipped += 1
                        return self.assets_count - previous_count
                    path = Path(directory) / filename
                    if path.is_symlink() or filename.casefold() in SKIP_NAMES or path.suffix.casefold() in SKIP_SUFFIXES:
                        self.files_skipped += 1
                        continue
                    try:
                        stat = path.stat()
                        if not path.is_file() or stat.st_size < 8 or stat.st_size > MAX_CACHE_FILE_BYTES:
                            self.files_skipped += 1
                            continue
                        signature = (int(stat.st_mtime_ns), int(stat.st_size))
                        key = str(path)
                        if self._seen.get(key) == signature:
                            continue
                        if scanned_bytes + stat.st_size > MAX_CACHE_SCAN_BYTES:
                            self.files_skipped += 1
                            return self.assets_count - previous_count
                        data = path.read_bytes()
                        self._seen[key] = signature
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
                                temporary = target.with_suffix(".tmp")
                                temporary.write_bytes(swf)
                                temporary.replace(target)
                            self._hashes.add(digest)
                            self.assets_count += 1
                            self.assets_bytes += len(swf)
                            self.records.append({
                                "file": "assets/flash_cache/" + target.name,
                                "source_root": root.name[:100],
                                "source_file": path.name[:120],
                                "offset": offset,
                                "bytes": len(swf),
                                "sha256": digest,
                            })
        return self.assets_count - previous_count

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
            return {
                "roots": [path.name[:100] for path in self.roots],
                "runtime": list(self.runtime),
                "assets_count": self.assets_count,
                "assets_bytes": self.assets_bytes,
                "files_scanned": self.files_scanned,
                "files_skipped": self.files_skipped,
                "errors": self.errors,
                "records": list(self.records),
            }
