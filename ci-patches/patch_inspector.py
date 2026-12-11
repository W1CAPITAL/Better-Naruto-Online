from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(path, old, new):
    target = root / path
    text = target.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one patch anchor, found {count}: {old[:80]!r}")
    target.write_text(text.replace(old, new, 1), encoding="utf-8")

replace_once("inspector/inspector_core.py",
'''from typing import Any, Callable
''',
'''from typing import Any, Callable

try:
    from flash_cache import FlashCacheCollector
except ImportError:  # pragma: no cover - package import fallback
    from .flash_cache import FlashCacheCollector
''')

replace_once("inspector/inspector_core.py",
'''STATIC_EXTENSIONS = {
    ".swf", ".json", ".xml", ".cfg", ".dat", ".bin", ".png", ".jpg",
    ".jpeg", ".gif", ".webp", ".mp3", ".ogg", ".wav", ".atlas", ".fnt",
}
API_PATH_MARKERS = ("/api/", "/api?", "/imsdk/", "/login/", "/account/", "/user/")
MAX_SCHEMA_BODY = 2 * 1024 * 1024
MAX_ASSET_BODY = 8 * 1024 * 1024
MAX_TOTAL_ASSETS = 64 * 1024 * 1024
''',
'''STATIC_EXTENSIONS = {
    ".swf", ".swc", ".sws", ".swz", ".json", ".xml", ".cfg", ".dat", ".bin",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp3", ".ogg", ".wav",
    ".flac", ".aac", ".m4a", ".flv", ".f4v", ".mp4", ".webm", ".css", ".js",
    ".mjs", ".atlas", ".fnt", ".plist", ".atf", ".pvr", ".dds", ".ktx", ".pak",
    ".bundle", ".bytes", ".data", ".ttf", ".otf", ".woff", ".woff2",
}
API_PATH_MARKERS = ("/api/", "/api?", "/api.php", "/imsdk/", "/login/", "/account/", "/user/")
MIME_EXTENSIONS = {
    "application/x-shockwave-flash": ".swf", "application/vnd.adobe.flash-movie": ".swf",
    "application/javascript": ".js", "text/javascript": ".js", "text/css": ".css",
    "application/json": ".json", "text/xml": ".xml", "application/xml": ".xml",
    "image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp",
    "image/svg+xml": ".svg", "audio/mpeg": ".mp3", "audio/ogg": ".ogg",
    "audio/wav": ".wav", "audio/x-wav": ".wav", "video/x-flv": ".flv",
    "video/mp4": ".mp4", "font/woff": ".woff", "font/woff2": ".woff2",
}
MAX_SCHEMA_BODY = 2 * 1024 * 1024
MAX_ASSET_BODY = 64 * 1024 * 1024
MAX_TOTAL_ASSETS = 512 * 1024 * 1024
''')

replace_once("inspector/inspector_core.py",
'''            {"maxTotalBufferSize": 67108864, "maxResourceBufferSize": 8388608, "maxPostDataSize": 262144},
''',
'''            {"maxTotalBufferSize": 134217728, "maxResourceBufferSize": 67108864, "maxPostDataSize": 1048576},
''')

replace_once("inspector/inspector_core.py",
'''def safe_static_asset(url: str, enabled: bool) -> bool:
    if not enabled:
        return False
    safe = sanitize_url(url)
    if not safe:
        return False
    path = safe["path"].lower()
    if any(marker in path for marker in API_PATH_MARKERS):
        return False
    ext = os.path.splitext(path)[1]
    return ext in STATIC_EXTENSIONS
''',
'''def _is_api_path(path: str) -> bool:
    return any(marker in (path or "").lower() for marker in API_PATH_MARKERS)


def asset_extension(path: str, mime_type: str | None = None) -> str:
    ext = os.path.splitext((path or "").lower())[1]
    if ext in STATIC_EXTENSIONS:
        return ext
    mime = (mime_type or "").split(";", 1)[0].strip().lower()
    return MIME_EXTENSIONS.get(mime, "")


def safe_static_asset(url: str, enabled: bool, mime_type: str | None = None, resource_type: str | None = None) -> bool:
    if not enabled:
        return False
    safe = sanitize_url(url)
    if not safe or _is_api_path(safe["path"]):
        return False
    return asset_extension(safe["path"], mime_type) in STATIC_EXTENSIONS


def _sanitize_static_text(raw: bytes) -> bytes:
    text = raw.decode("utf-8-sig", "replace")
    text = re.sub(r"(?i)\\bBearer\\s+[A-Za-z0-9._~+/-]+=*", "Bearer [REDACTED]", text)
    text = re.sub(
        r"(?i)([\\\"']?(?:access_token|refresh_token|token|sign|signature|authorization|cookie|session|secret|password|api[_-]?key)[\\\"']?\\s*[:=]\\s*[\\\"'])[^\\\"']*([\\\"'])",
        r"\\1[REDACTED]\\2", text,
    )
    text = re.sub(r"(?i)([?&](?:token|sign|auth|session|ticket|key|sid)=)[^&#\\s\\\"']+", r"\\1[REDACTED]", text)
    return text.encode("utf-8")
''')

replace_once("inspector/inspector_core.py",
'''        self.socket_monitor: ProcessSocketMonitor | None = None
        self.last_saved_path: Path | None = None
''',
'''        self.socket_monitor: ProcessSocketMonitor | None = None
        self.flash_cache_collector: FlashCacheCollector | None = None
        self.last_saved_path: Path | None = None
''')

replace_once("inspector/inspector_core.py",
'''        else:
            socket_note = ""
        self.on_update("Conectado ao DevTools local. Captura de APIs/JSON/recursos iniciada." + socket_note)
''',
'''        else:
            socket_note = ""
        cache_note = ""
        if self.save_assets:
            try:
                self.flash_cache_collector = FlashCacheCollector(self._ensure_capture_dir())
                self.flash_cache_collector.start()
                roots = len(self.flash_cache_collector.roots)
                cache_note = f" Cache CEF/Flash: {roots} pasta(s) associada(s) monitorada(s); extraindo SWF reconheciveis."
            except Exception as exc:
                self.flash_cache_collector = None
                cache_note = f" Captura de cache CEF/Flash indisponivel: {str(exc)[:100]}"
        self.on_update("Conectado ao DevTools local. Captura de APIs/JSON/recursos iniciada." + socket_note + cache_note)
''')

replace_once("inspector/inspector_core.py",
'''                "request_body_schema": summarize_request_body(post_data, content_type),
                "status": None,
''',
'''                "request_body_schema": summarize_request_body(post_data, content_type),
                "request_content_type": content_type[:160],
                "request_body_pending": bool(request.get("hasPostData") and not post_data),
                "status": None,
''')

replace_once("inspector/inspector_core.py",
'''            if safe_body is not None:
                self._save_json_capture("requests", record, safe_body, "request_body_file")
            self.on_update(f"{record['method']} {record['host']}{record['path']}")
''',
'''            if safe_body is not None:
                self._save_json_capture("requests", record, safe_body, "request_body_file")
            elif record["request_body_pending"]:
                future = self.executor.submit(self._fetch_request_body, request_id, record)
                with self.body_futures_lock:
                    self.body_futures.add(future)
                future.add_done_callback(self._body_done)
            self.on_update(f"{record['method']} {record['host']}{record['path']}")
''')

replace_once("inspector/inspector_core.py",
'''                record["asset_candidate"] = safe_static_asset(
                    f"{record['scheme']}://{record['host']}{record['path']}", self.save_assets
                )
''',
'''                record["asset_ext"] = asset_extension(record["path"], record["mime_type"])
                record["asset_candidate"] = safe_static_asset(
                    f"{record['scheme']}://{record['host']}{record['path']}", self.save_assets,
                    record["mime_type"], record["resource_type"],
                )
''')

replace_once("inspector/inspector_core.py",
'''        return (
            "json" in mime or path.endswith(".json")
            or resource_type in {"xhr", "fetch"}
        )
''',
'''        return (
            "json" in mime or path.endswith(".json") or _is_api_path(path)
            or resource_type in {"xhr", "fetch"}
        )
''')

replace_once("inspector/inspector_core.py",
'''    def _fetch_body(self, request_id: str, record: dict[str, Any]) -> None:
''',
'''    def _fetch_request_body(self, request_id: str, record: dict[str, Any]) -> None:
        if not self.client or self.stopped:
            return
        try:
            result = self.client.command("Network.getRequestPostData", {"requestId": request_id}, timeout=8)
            post_data = result.get("postData")
            safe_body = sanitize_request_body(post_data, record.get("request_content_type")) if post_data else None
            if safe_body is not None:
                self._save_json_capture("requests", record, safe_body, "request_body_file")
                record["request_body_schema"] = summarize_request_body(post_data, record.get("request_content_type"))
            record["request_body_pending"] = False
        except Exception as exc:
            record["request_body_pending"] = False
            record["request_body_capture_note"] = str(exc)[:160]

    def _fetch_body(self, request_id: str, record: dict[str, Any]) -> None:
''')

replace_once("inspector/inspector_core.py",
'''        try:
            value = json.loads(raw.decode("utf-8-sig", "replace"))
        except (ValueError, UnicodeDecodeError):
            with self.lock:
                record["body_capture"] = "non_json_or_unavailable"
            return
''',
'''        text = raw.decode("utf-8-sig", "replace").strip()
        try:
            value = json.loads(text)
        except (ValueError, UnicodeDecodeError):
            match = re.fullmatch(r"[A-Za-z_$][\\w.$]*\\s*\\((.*)\\)\\s*;?", text, re.DOTALL)
            if not match:
                with self.lock:
                    record["body_capture"] = "non_json_or_unavailable"
                return
            try:
                value = json.loads(match.group(1))
            except (ValueError, TypeError):
                with self.lock:
                    record["body_capture"] = "non_json_or_unavailable"
                return
''')

replace_once("inspector/inspector_core.py",
'''        if len(raw) > MAX_ASSET_BODY:
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "arquivo excede 8 MB"
            return
        path = record.get("path", "")
        ext = os.path.splitext(path)[1].lower()
''',
'''        if len(raw) > MAX_ASSET_BODY:
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "arquivo excede 64 MB"
            return
        path = record.get("path", "")
        ext = record.get("asset_ext") or asset_extension(path, record.get("mime_type"))
''')

replace_once("inspector/inspector_core.py",
'''        if ext == ".xml":
''',
'''        if ext in {".js", ".mjs", ".css", ".svg"}:
            safe_raw = _sanitize_static_text(raw)
        if ext in {".xml", ".svg"}:
''')

replace_once("inspector/inspector_core.py",
'''                record["asset_note"] = "limite local de captura de 64 MiB atingido"
''',
'''                record["asset_note"] = "limite local de captura de 512 MiB atingido"
''')

replace_once("inspector/inspector_core.py",
'''        ws_json_frames = sum(item.get("json_frames_sent", 0) + item.get("json_frames_received", 0) for item in websockets)
        lines = [
''',
'''        ws_json_frames = sum(item.get("json_frames_sent", 0) + item.get("json_frames_received", 0) for item in websockets)
        cache_summary = self.flash_cache_collector.summary() if self.flash_cache_collector else None
        lines = [
''')

replace_once("inspector/inspector_core.py",
'''        if sockets:
            lines.extend(["", "SOCKETS TCP DOS PROCESSOS DO JOGO (metadados):"])
''',
'''        if cache_summary is not None:
            lines.extend(["", "RUNTIME CEF/FLASH (modulos locais):"])
            flash_detected = False
            for runtime in cache_summary.get("runtime", []):
                modules = runtime.get("modules", [])
                if any("flash" in str(module).lower() or "pepper" in str(module).lower() for module in modules):
                    flash_detected = True
                lines.append(
                    f"- {runtime.get('process')} pid={runtime.get('pid') or '?'} | "
                    f"modulos: {', '.join(modules) if modules else 'nao identificados'} | "
                    f"flags: {', '.join(runtime.get('cache_flags', [])) or 'nenhuma'}"
                )
            lines.append(f"- Flash PPAPI mapeado: {'sim' if flash_detected else 'nao identificado'}")
            lines.extend(["", "CACHE LOCAL CEF/FLASH (somente SWF reconheciveis):"])
            lines.append(
                f"- Pastas associadas: {len(cache_summary['roots'])} | Arquivos examinados: {cache_summary['files_scanned']} "
                f"| SWF salvos: {cache_summary['assets_count']} | Bytes: {cache_summary['assets_bytes']}"
            )
            if cache_summary["roots"]:
                lines.append("- Raizes: " + ", ".join(str(name) for name in cache_summary["roots"][:20]))
            else:
                lines.append("- Nenhuma pasta de cache associada foi localizada; o cliente pode usar cache em memoria ou caminho nao publicado.")
            if cache_summary["errors"]:
                lines.append(f"- Arquivos inacessiveis/erros de leitura: {cache_summary['errors']}")
            for item in cache_summary["records"][:100]:
                lines.append(f"- {item['file']} | {item['bytes']} bytes | sha256 {str(item['sha256'])[:16]} | origem {item['source_file']}")
        if sockets:
            lines.extend(["", "SOCKETS TCP DOS PROCESSOS DO JOGO (metadados):"])
''')

replace_once("inspector/inspector_core.py",
'''            "Frames binarios sao descritos por tamanho, hash e prefixo hexadecimal; o payload completo nao e exportado.",
''',
'''            "Frames binarios sao descritos por tamanho, hash e prefixo hexadecimal; o payload completo nao e exportado. "
            "O scanner de cache copia apenas SWF identificaveis; nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos.",
''')

replace_once("inspector/inspector_core.py",
'''        if self.socket_monitor:
            self.socket_monitor.stop()
        if self.client:
''',
'''        if self.socket_monitor:
            self.socket_monitor.stop()
        if self.flash_cache_collector:
            self.flash_cache_collector.stop()
        if self.client:
''')

replace_once("inspector/inspector.py",
'''            text="Captura HTTP/HTTPS, JSON, recursos estaticos e frames WebSocket observaveis no CEF. O monitor TCP registra apenas metadados de conexao.",
''',
'''            text="Captura HTTP/HTTPS observavel no CEF, corpos JSON/JSONP e recursos estaticos. Tambem procura SWFs reconheciveis no cache local CEF/Flash. Sockets TCP ficam somente em metadados.",
''')
replace_once("inspector/inspector.py",
'''            text="Salvar SWF/JSON/XML/imagens/audio localmente (64 MB)",
''',
'''            text="Salvar recursos HTTP e SWF do cache localmente (ate 512 MB)",
''')
replace_once("inspector/inspector.py",
'''            text="Capturas permanecem locais. Credenciais e identificadores de conta sao redigidos antes da exportacao.",
''',
'''            text="Capturas permanecem locais. Credenciais e identificadores sao redigidos. O cache Flash so exporta SWFs reconheciveis; sockets brutos nao sao interceptados.",
''')

replace_once("bno/__init__.py", '__version__ = "0.3.2"', '__version__ = "0.3.3"')
replace_once("installer/BetterNarutoOnline.iss", '#define AppVersion "0.3.2"', '#define AppVersion "0.3.3"')
print("Inspector capture upgrade applied.")
