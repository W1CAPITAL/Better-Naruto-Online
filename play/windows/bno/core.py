from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import webbrowser
from contextlib import contextmanager
from datetime import datetime, time as clock_time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

try:
    import psutil
except ImportError:  # pragma: no cover - bundled on Windows builds
    psutil = None

APP_NAME = "Better Naruto Online"
GAME_EXE = "Naruto Online.exe"
OFFICIAL_SERVER_LIST = "https://naruto.narutowebgame.com/pt/serverlist/"
GITHUB_REPOSITORY = "https://github.com/W1CAPITAL/Better-Naruto-Online"

REQUIRED_FILES = (
    GAME_EXE,
    "libcef.dll",
    "CefSharp.BrowserSubprocess.exe",
    "CefSharp.BrowserSubprocess.Core.dll",
    "CefSharp.dll",
    "CefSharp.Core.dll",
    "CefSharp.WinForms.dll",
    "chrome_elf.dll",
    "icudtl.dat",
    "cef.pak",
    "cef_100_percent.pak",
    "cef_200_percent.pak",
    "natives_blob.bin",
    "snapshot_blob.bin",
    "v8_context_snapshot.bin",
    "Plugins/pepflashplayer32.dll",
)

OPTIONAL_FILES = (
    "devtools_resources.pak",
    "libEGL.dll",
    "libGLESv2.dll",
    "swiftshader/libEGL.dll",
    "swiftshader/libGLESv2.dll",
)

DEFAULT_SETTINGS: dict[str, Any] = {
    "install_path": "",
    "cache_path": "",
    "theme": "dark",
    "language": "pt-BR",
    "last_page": "dashboard",
    "show_startup_tips": True,
    "embed_game": True,
    "auto_festival": True,
    "arena_preferences": {},
    "campaign_outfit": "rubi",
    "visual_auto_v1": False,
    "visual_auto_v2": False,
    "visual_auto_v3": False,
    "visual_auto_v4": False,
    "visual_last_result": "",
    "auto_fullscreen": True,
    "video_detail": True,
    "video_color": False,
    "video_smooth": True,
    "video_4k": False,
    "video_remaster": False,
    "video_fps": 60,
    "video_hud": True,
    "catchup_3x": False,
    "replay_rate": 0,
    "terms_revision": "",
}

ALLOWED_SETTINGS = frozenset(DEFAULT_SETTINGS)


def user_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "BetterNarutoOnline"


class SettingsStore:
    """Stores launcher preferences only; account credentials are never accepted."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else user_data_dir() / "settings.json"

    def load(self) -> dict[str, Any]:
        settings = dict(DEFAULT_SETTINGS)
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in ALLOWED_SETTINGS:
                    if key in raw and isinstance(raw[key], type(DEFAULT_SETTINGS[key])):
                        settings[key] = raw[key]
        except (OSError, ValueError, TypeError):
            pass
        if settings["theme"] not in {"dark", "light"}:
            settings["theme"] = "dark"
        return settings

    def save(self, values: dict[str, Any]) -> None:
        clean = dict(DEFAULT_SETTINGS)
        for key in ALLOWED_SETTINGS:
            value = values.get(key, clean[key])
            if isinstance(value, type(clean[key])):
                clean[key] = value
        if clean["theme"] not in {"dark", "light"}:
            clean["theme"] = "dark"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)


@dataclass(frozen=True)
class InstallationReport:
    root: Path
    valid: bool
    missing_required: tuple[str, ...]
    missing_optional: tuple[str, ...]
    existing_required: tuple[str, ...]
    total_bytes: int
    cef_version: str
    dotnet_target: str
    executable_sha256: str
    client_version: str = "Não informada"

    @property
    def file_count(self) -> int:
        return len(self.existing_required)


def client_file_version(path):
    """Read only fixed version metadata. Do not run or load the game."""
    import struct
    marker = "VS_VERSION_INFO\0".encode("utf-16-le")
    # The key in a VS_VERSIONINFO resource follows a six-byte header.
    # Scan in chunks and allow records that straddle a chunk boundary.
    try:
        with Path(path).open("rb") as source:
            overlap = b""
            for _ in range(512):
                chunk = source.read(131072)
                if not chunk:
                    break
                window = overlap + chunk
                start = 0
                while True:
                    i = window.find(marker,start)
                    if i < 0:
                        break
                    start = i + len(marker)
                    if i<6 or len(window)<start+54:
                        continue
                    length, size, kind = struct.unpack_from("<HHH",window,i-6)
                    if length<92 or size!=52 or kind:
                        continue
                    signature, version, ms, ls = struct.unpack_from("<4I",window,start+2)
                    if signature==0xFEEF04BD and version==0x10000:
                        return f"{ms>>16}.{ms&65535}.{ls>>16}.{ls&65535}"
                overlap = window[-100:]
    except OSError:
        pass
    return "Não informada"


class InstallationScanner:
    """Inspects the official launcher folder without modifying its files."""

    def inspect(self, folder: Path | str) -> InstallationReport:
        root = Path(folder).expanduser()
        if root.is_file():
            root = root.parent
        root = root.resolve()
        existing: list[str] = []
        missing: list[str] = []
        optional_missing: list[str] = []
        total_bytes = 0
        for relative in REQUIRED_FILES:
            path = root / relative
            try:
                size = path.stat().st_size if path.is_file() else 0
            except OSError:
                size = 0
            if size:
                existing.append(relative)
                total_bytes += size
            else:
                missing.append(relative)
        for relative in OPTIONAL_FILES:
            if not (root / relative).is_file():
                optional_missing.append(relative)

        cef_version = self._read_cef_version(root)
        dotnet_target = self._read_dotnet_target(root)
        exe_hash = self._hash_executable(root / GAME_EXE)
        return InstallationReport(
            root=root,
            valid=not missing,
            missing_required=tuple(missing),
            missing_optional=tuple(optional_missing),
            existing_required=tuple(existing),
            total_bytes=total_bytes,
            cef_version=cef_version,
            dotnet_target=dotnet_target,
            executable_sha256=exe_hash,
            client_version=client_file_version(root / GAME_EXE),
        )

    @staticmethod
    def _read_cef_version(root: Path) -> str:
        readme = root / "README.txt"
        try:
            content = readme.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return "Nao identificado"
        match = re.search(r"CEF Version:\s*([0-9]+\.[0-9]+\.[0-9]+)", content, re.I)
        return match.group(1) if match else "Nao identificado"

    @staticmethod
    def _read_dotnet_target(root: Path) -> str:
        config = root / f"{GAME_EXE}.config"
        try:
            tree = ET.parse(config)
            for node in tree.iter():
                if node.tag.rsplit("}", 1)[-1] == "supportedRuntime":
                    target = node.attrib.get("sku", node.attrib.get("version", ""))
                    if re.fullmatch(r"(?:\.NETFramework,Version=)?v[0-9.]{1,16}", target):
                        return target
        except (OSError, ET.ParseError):
            pass
        return "Nao identificado"

    @staticmethod
    def _hash_executable(path: Path) -> str:
        if not path.is_file():
            return ""
        digest = hashlib.sha256()
        try:
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError:
            return ""
        return digest.hexdigest()


class EventStore:
    """Local event reminders; times are supplied by the player, not inferred."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else user_data_dir() / "events.json"

    def load(self) -> list[dict[str, str]]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return []
        if not isinstance(raw, list):
            return []
        result: list[dict[str, str]] = []
        for item in raw[:40]:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()[:60]
            event_time = str(item.get("time", ""))
            note = str(item.get("note", "")).strip()[:160]
            try:
                clock_time.fromisoformat(event_time)
            except ValueError:
                continue
            if name:
                result.append({"name": name, "time": event_time, "note": note})
        return result

    def add(self, name: str, event_time: str, note: str = "") -> dict[str, str]:
        clean_name = str(name).strip()[:60]
        if not clean_name:
            raise ValueError("Informe o nome do evento.")
        try:
            clock_time.fromisoformat(str(event_time).strip())
        except ValueError as exc:
            raise ValueError("Informe um horario valido no formato HH:MM.") from exc
        event = {"name": clean_name, "time": str(event_time).strip(), "note": str(note).strip()[:160]}
        events = self.load()
        if len(events) >= 40:
            raise ValueError("O limite local e de 40 lembretes.")
        events.append(event)
        self._save(events)
        return event

    def remove(self, index: int) -> None:
        events = self.load()
        if index < 0 or index >= len(events):
            raise IndexError("Lembrete nao encontrado.")
        events.pop(index)
        self._save(events)

    def _save(self, events: list[dict[str, str]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)


def events_due(events: list[dict[str, str]], now: datetime) -> list[dict[str, str]]:
    current = now.strftime("%H:%M")
    return [event for event in events if event.get("time") == current and event.get("name")]


def discover_installation() -> Path | None:
    here = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    candidates: list[Path] = [here / "Naruto Online", here]
    if os.name == "nt":
        for env_key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                candidates.extend((Path(base) / "Naruto Online", Path(base) / "OAS" / "Naruto Online"))
        candidates.extend((Path("C:/Naruto Online"), Path("D:/Naruto Online"), Path("C:/Games/Naruto Online")))
    # Prefer a complete installation over a broken copy found earlier.
    first = None
    for candidate in candidates:
        if (candidate / GAME_EXE).is_file():
            first = first or candidate.resolve()
            try:
                if all((candidate / f).is_file() and (candidate / f).stat().st_size for f in REQUIRED_FILES):
                    return candidate.resolve()
            except OSError:
                continue
    return first


@dataclass(frozen=True)
class LaunchResult:
    started: bool
    message: str
    process_id: int | None = None


def find_running_game_process(folder: Path | str) -> int | None:
    """Return the PID of this installation if it is already running."""
    if psutil is None:
        return None
    root = Path(folder).expanduser()
    if root.is_file():
        root = root.parent
    expected = (root.resolve() / GAME_EXE).as_posix().casefold()
    matches = []
    try:
        for process in psutil.process_iter(("pid", "name")):
            try:
                if (process.info.get("name") or "").casefold() != GAME_EXE.casefold():
                    continue
                executable = process.exe() or ""
                if executable and Path(executable).resolve().as_posix().casefold() == expected:
                    matches.append(int(process.info["pid"]))
            except (OSError, ValueError, TypeError, psutil.Error):
                continue
    except (OSError, psutil.Error):
        return None
    if len(matches)>1 and os.name=="nt":
        try:
            from .windows import NativeWindowEmbedder
            windows = NativeWindowEmbedder()
            for pid in matches:
                if windows.find_window(pid):
                    return pid
        except OSError:
            pass
    return matches[0] if matches else None


@contextmanager
def official_dll_environment():
    """The external CEF process needs the standard Windows DLL search order."""
    if os.name != "nt" or not getattr(sys, "frozen", False):
        yield
        return
    import ctypes
    from ctypes import wintypes
    setter = ctypes.WinDLL("kernel32", use_last_error=True).SetDllDirectoryW
    setter.argtypes = (wintypes.LPCWSTR,)
    setter.restype = wintypes.BOOL
    if not setter(None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        setter(sys._MEIPASS)


class GameLauncher:
    def __init__(self):
        self.process = None

    def running(self):
        if self.process is None:
            return False
        if hasattr(self.process, "poll"):
            return self.process.poll() is None
        try:
            return self.process.is_running()
        except psutil.Error:
            return False

    def follow(self, pid: int) -> bool:
        if psutil is None:
            return False
        try:
            self.process = psutil.Process(pid)
            return self.process.is_running()
        except psutil.Error:
            return False

    def terminate_current(self, pid: int) -> bool:
        """Explicit fallback for the same game the launcher already follows."""
        if self.process is None or int(self.process.pid)!=pid or not self.running():
            return False
        try:
            self.process.terminate()
        except (OSError,ProcessLookupError):
            return False
        except psutil.Error:
            return False
        return True

    def result_code(self):
        return getattr(self.process, "returncode", None)

    def launch(self, folder: Path | str, *, reopen=False) -> LaunchResult:
        root = Path(folder).expanduser()
        if not root.is_absolute():
            return LaunchResult(False, "Selecione a pasta completa do cliente instalado.")
        if root.is_file():
            if root.name.casefold() != GAME_EXE.casefold():
                return LaunchResult(False, "Selecione Naruto Online.exe ou sua pasta.")
            root = root.parent
        root = root.resolve()
        executable = root / GAME_EXE
        if not executable.is_file():
            return LaunchResult(False, f"Nao encontrei {GAME_EXE} nesta pasta.")
        # Only an explicit recovery click may ask the official client to
        # open again. The normal start reuses the session.
        existing_pid = None if reopen else find_running_game_process(root)
        if existing_pid is not None:
            if self.follow(existing_pid):
                return LaunchResult(False, "Esta instalação já está em execução.", process_id=existing_pid)
        command = [str(executable)]
        try:
            with official_dll_environment():
                process = subprocess.Popen(command, cwd=str(root), shell=False)
            self.process = process
        except OSError as exc:
            return LaunchResult(False, f"Nao foi possivel iniciar o launcher oficial: {exc}")
        return LaunchResult(True, "Launcher oficial iniciado.", process_id=int(process.pid))


def open_official_server_list() -> bool:
    return bool(webbrowser.open(OFFICIAL_SERVER_LIST, new=2))


def open_path(path: Path | str) -> bool:
    target = Path(path)
    if not target.exists():
        return False
    if os.name == "nt":
        os.startfile(str(target))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(target)])
    else:
        subprocess.Popen(["xdg-open", str(target)])
    return True


def build_diagnostic_report(report: InstallationReport) -> str:
    """Builds a shareable report without account data, cookies, tokens or raw logs."""
    status = "VALIDA" if report.valid else "INCOMPLETA"
    lines = [
        "BETTER NARUTO ONLINE - DIAGNOSTICO LOCAL",
        f"Status da instalacao: {status}",
        "Pasta da instalação omitida por privacidade.",
        f"Arquivos obrigatorios encontrados: {report.file_count}/{len(REQUIRED_FILES)}",
        f"Tamanho dos arquivos verificados: {report.total_bytes / (1024 * 1024):.2f} MiB",
        f"Versão do arquivo {GAME_EXE} • {report.client_version}",
        f"CEF {report.cef_version}",
        f".NET {report.dotnet_target}",
        f"SHA-256 do executavel: {report.executable_sha256 or 'Nao calculado'}",
        "",
        "Arquivos obrigatorios ausentes:",
    ]
    lines.extend(f"- {item}" for item in report.missing_required or ("Nenhum",))
    lines.extend(("", "Arquivos opcionais ausentes:"))
    lines.extend(f"- {item}" for item in report.missing_optional or ("Nenhum",))
    lines.extend(("", "Privacidade: dados de autenticacao, sessoes e logs brutos nao sao coletados nem exportados."))
    return "\n".join(lines)
