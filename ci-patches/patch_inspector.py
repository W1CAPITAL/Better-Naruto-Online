from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}: {old[:100]!r}")
    return source.replace(old, new, 1)

core_path = root / "inspector" / "inspector_core.py"
text = core_path.read_text(encoding="utf-8")

text = replace_once(text, "import socket\nimport threading\n",
                    "import socket\nimport shutil\nimport threading\n", "imports")
text = replace_once(text, "from typing import Any, Callable\n",
                    "from typing import Any, Callable\n\ntry:\n    from flash_cache import FlashCacheCollector\nexcept ImportError:  # pragma: no cover - package import fallback\n    from .flash_cache import FlashCacheCollector\n",
                    "flash cache import")
text = replace_once(text,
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
    ".mjs", ".map", ".atlas", ".fnt", ".plist", ".atf", ".pvr", ".dds", ".ktx",
    ".pak", ".bundle", ".bytes", ".data", ".ttf", ".otf", ".woff", ".woff2",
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
''', "static limits")
text = replace_once(text, '''        path = path[:300]
        safe_keys = []
''', '''        path = path[:300]
        if path.startswith("/cdn-cgi/challenge-platform/"):
            path = "/cdn-cgi/challenge-platform/:redacted"
        safe_keys = []
''', "challenge path redaction")
text = replace_once(text,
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
    lowered = (path or "").lower()
    return any(marker in lowered for marker in API_PATH_MARKERS)


def asset_extension(path: str, mime_type: str | None = None) -> str:
    extension = os.path.splitext((path or "").lower())[1]
    if extension in STATIC_EXTENSIONS:
        return extension
    mime = (mime_type or "").split(";", 1)[0].strip().lower()
    return MIME_EXTENSIONS.get(mime, "")


def safe_static_asset(
    url: str, enabled: bool, mime_type: str | None = None, resource_type: str | None = None
) -> bool:
    if not enabled:
        return False
    safe = sanitize_url(url)
    if not safe or _is_api_path(safe["path"]):
        return False
    return asset_extension(safe["path"], mime_type) in STATIC_EXTENSIONS


def sanitize_static_text(raw: bytes) -> bytes:
    """Redact credentials from captured JavaScript/CSS/SVG text resources."""
    value = raw.decode("utf-8-sig", "replace")
    value = re.sub(r"(?i)\\bBearer\\s+[A-Za-z0-9._~+/-]+=*", "Bearer [REDACTED]", value)
    value = re.sub(
        r"(?i)([\\\"']?(?:access_token|refresh_token|token|sign|signature|authorization|cookie|session|secret|password|api[_-]?key)[\\\"']?\\s*[:=]\\s*[\\\"'])[^\\\"']*([\\\"'])",
        r"\\1[REDACTED]\\2", value,
    )
    value = re.sub(
        r"(?i)([?&](?:token|sign|auth|session|ticket|key|sid)=)[^&#\\s\\\"']+",
        r"\\1[REDACTED]", value,
    )
    return value.encode("utf-8")
''', "asset helpers")
text = replace_once(text,
'''                        "local_ip": getattr(local, "ip", ""),
                        "local_port": int(getattr(local, "port", 0) or 0),
''',
'''                        "local_port": int(getattr(local, "port", 0) or 0),
''', "local IP privacy")
text = replace_once(text,
'''            {"maxTotalBufferSize": 67108864, "maxResourceBufferSize": 8388608, "maxPostDataSize": 262144},
''',
'''            {"maxTotalBufferSize": 134217728, "maxResourceBufferSize": 67108864, "maxPostDataSize": 1048576},
''', "CDP buffers")
text = replace_once(text,
'''        self.socket_monitor: ProcessSocketMonitor | None = None
        self.last_saved_path: Path | None = None
''',
'''        self.socket_monitor: ProcessSocketMonitor | None = None
        self.flash_cache_collector: FlashCacheCollector | None = None
        self.last_saved_path: Path | None = None
''', "collector state")
text = replace_once(text,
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
                cache_note = (
                    f" Cache CEF/Flash: {len(self.flash_cache_collector.roots)} pasta(s) associada(s) "
                    "monitorada(s); extraindo SWFs reconheciveis."
                )
            except Exception as exc:
                self.flash_cache_collector = None
                cache_note = f" Scanner de cache CEF/Flash indisponivel: {str(exc)[:100]}"
        self.on_update("Conectado ao DevTools local. Captura de APIs/JSON/recursos iniciada." + socket_note + cache_note)
''', "start cache collector")
text = replace_once(text,
'''                "request_body_schema": summarize_request_body(post_data, content_type),
                "status": None,
''',
'''                "request_body_schema": summarize_request_body(post_data, content_type),
                "request_content_type": content_type[:160],
                "request_body_pending": bool(
                    request.get("hasPostData") and not post_data
                    and ("json" in content_type.lower() or "application/x-www-form-urlencoded" in content_type.lower())
                ),
                "status": None,
''', "request metadata")
text = replace_once(text,
'''            if safe_body is not None:
                self._save_json_capture("requests", record, safe_body, "request_body_file")
            self.on_update(f"{record['method']} {record['host']}{record['path']}")
''',
'''            if safe_body is not None:
                self._save_json_capture("requests", record, safe_body, "request_body_file")
            elif record["request_body_pending"] and not record["path"].startswith("/cdn-cgi/challenge-platform/"):
                future = self.executor.submit(self._fetch_request_body, request_id, record)
                with self.body_futures_lock:
                    self.body_futures.add(future)
                future.add_done_callback(self._body_done)
            self.on_update(f"{record['method']} {record['host']}{record['path']}")
''', "request post-data retrieval")
text = replace_once(text,
'''                record["body_candidate"] = self._is_api_body_candidate(record)
                record["asset_candidate"] = safe_static_asset(
                    f"{record['scheme']}://{record['host']}{record['path']}", self.save_assets
                )
''',
'''                record["body_candidate"] = self._is_api_body_candidate(record)
                record["asset_ext"] = asset_extension(record["path"], record["mime_type"])
                record["asset_candidate"] = safe_static_asset(
                    f"{record['scheme']}://{record['host']}{record['path']}", self.save_assets,
                    record["mime_type"], record["resource_type"],
                )
''', "response classification")
text = replace_once(text,
'''    @staticmethod
    def _is_api_body_candidate(record: dict[str, Any]) -> bool:
        mime = (record.get("mime_type") or "").lower()
        path = (record.get("path") or "").lower()
        resource_type = (record.get("resource_type") or "").lower()
        return (
            "json" in mime or path.endswith(".json")
            or resource_type in {"xhr", "fetch"}
        )
''',
'''    @staticmethod
    def _is_api_body_candidate(record: dict[str, Any]) -> bool:
        mime = (record.get("mime_type") or "").lower()
        path = (record.get("path") or "").lower()
        resource_type = (record.get("resource_type") or "").lower()
        if path.startswith("/cdn-cgi/challenge-platform/"):
            return False
        api_path = _is_api_path(path)
        return (
            "json" in mime or path.endswith(".json")
            or resource_type in {"xhr", "fetch"}
            or (api_path and ("javascript" in mime or "text/html" in mime or path.endswith(".php")))
        )
''', "API candidate detection")
text = replace_once(text,
'''    def _fetch_body(self, request_id: str, record: dict[str, Any]) -> None:
''',
'''    def _fetch_request_body(self, request_id: str, record: dict[str, Any]) -> None:
        """Recover JSON/form POST data omitted from Network.requestWillBeSent."""
        if not self.client or self.stopped or record.get("path", "").startswith("/cdn-cgi/challenge-platform/"):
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
''', "request body method")
text = replace_once(text,
'''    def _save_api_response(self, record: dict[str, Any], raw: bytes) -> None:
        if len(raw) > MAX_SCHEMA_BODY:
            return
        try:
            value = json.loads(raw.decode("utf-8-sig", "replace"))
        except (ValueError, UnicodeDecodeError):
            with self.lock:
                record["body_capture"] = "non_json_or_unavailable"
            return
        self._save_json_capture("apis", record, value, "response_body_file")
        with self.lock:
            record["body_capture"] = "json_saved"
''',
'''    def _save_api_response(self, record: dict[str, Any], raw: bytes) -> None:
        if len(raw) > MAX_SCHEMA_BODY:
            return
        text_value = raw.decode("utf-8-sig", "replace").strip()
        try:
            value = json.loads(text_value)
        except (ValueError, UnicodeDecodeError):
            match = re.fullmatch(r"(?:[A-Za-z_$][\\w.$]*\\s*)?\\((.*)\\)\\s*;?", text_value, re.DOTALL)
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
        self._save_json_capture("apis", record, value, "response_body_file")
        with self.lock:
            record["body_capture"] = "json_saved"
''', "JSONP response parsing")
text = replace_once(text,
'''    def _save_static_asset(self, record: dict[str, Any], raw: bytes) -> None:
        if len(raw) > MAX_ASSET_BODY:
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "arquivo excede 8 MB"
            return
        path = record.get("path", "")
        ext = os.path.splitext(path)[1].lower()
        if ext not in STATIC_EXTENSIONS:
            return
''',
'''    def _save_static_asset(self, record: dict[str, Any], raw: bytes) -> None:
        if len(raw) > MAX_ASSET_BODY:
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "arquivo excede 64 MB"
            return
        path = record.get("path", "")
        ext = record.get("asset_ext") or asset_extension(path, record.get("mime_type"))
        if not ext and raw.startswith((b"FWS", b"CWS")):
            ext = ".swf"
        if ext not in STATIC_EXTENSIONS:
            return
        if ext == ".swf" and not raw.startswith((b"FWS", b"CWS")):
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "resposta nao possui assinatura SWF valida"
            return
''', "static asset detection")
text = replace_once(text,
'''        if ext == ".xml":
''',
'''        if ext in {".js", ".mjs", ".css", ".map"}:
            if ext == ".map":
                try:
                    parsed = json.loads(raw.decode("utf-8-sig", "replace"))
                    safe_raw = json.dumps(sanitize_json_values(parsed), ensure_ascii=False, indent=2).encode("utf-8")
                except Exception:
                    with self.lock:
                        record["asset_saved"] = False
                        record["asset_note"] = "source map nao parseavel; conteudo omitido por seguranca"
                    return
            else:
                safe_raw = sanitize_static_text(raw)
        if ext in {".xml", ".svg"}:
''', "static text sanitization")
text = replace_once(text,
'''                record["asset_note"] = "limite local de captura de 64 MiB atingido"
''',
'''                record["asset_note"] = "limite local de captura de 512 MiB atingido"
''', "asset total limit")
text = replace_once(text,
'''            for item in sockets[:200]:
                lines.append(f"- {item['process']} pid={item['pid']} -> {item['remote_ip']}:{item['remote_port']} | {item['status']}")
''',
'''            for item in sockets[:200]:
                lines.append(
                    f"- {item['process']} pid={item['pid']} local_port={item.get('local_port', '?')} -> "
                    f"{item['remote_ip']}:{item['remote_port']} | {item['status']}"
                )
''', "TCP summary")
text = replace_once(text,
'''        if sockets:
            lines.extend(["", "SOCKETS TCP DOS PROCESSOS DO JOGO (metadados):"])
''',
'''        cache_summary = self.flash_cache_collector.summary() if self.flash_cache_collector else None
        if cache_summary is not None:
            lines.extend(["", "RUNTIME CEF/FLASH (modulos locais):"])
            for runtime in cache_summary.get("runtime", []):
                modules = runtime.get("modules", [])
                lines.append(
                    f"- {runtime.get('process')} pid={runtime.get('pid') or '?'} | "
                    f"modulos: {', '.join(modules) if modules else 'nao identificados'} | "
                    f"flags: {', '.join(runtime.get('cache_flags', [])) or 'nenhuma'}"
                )
            lines.extend(["", "CACHE LOCAL CEF/FLASH (somente SWF reconheciveis):"])
            lines.append(
                f"- Pastas associadas: {len(cache_summary['roots'])} | Arquivos examinados: {cache_summary['files_scanned']} "
                f"| SWF salvos: {cache_summary['assets_count']} | Bytes: {cache_summary['assets_bytes']}"
            )
            if cache_summary["roots"]:
                lines.append("- Raizes (nomes): " + ", ".join(cache_summary["roots"][:20]))
            else:
                lines.append("- Nenhuma pasta de cache associada foi localizada.")
            if cache_summary["errors"]:
                lines.append(f"- Erros de leitura: {cache_summary['errors']}")
            for item in cache_summary["records"][:100]:
                lines.append(
                    f"- {item['file']} | {item['bytes']} bytes | sha256 {str(item['sha256'])[:16]} "
                    f"| origem {item['source_file']}"
                )
        if sockets:
            lines.extend(["", "SOCKETS TCP DOS PROCESSOS DO JOGO (metadados):"])
''', "cache report")
text = replace_once(text,
'''            "PRIVACIDADE: cookies, Authorization, tokens, assinaturas, query values e identificadores de conta sao redigidos. "
            "Frames binarios sao descritos por tamanho, hash e prefixo hexadecimal; o payload completo nao e exportado.",
''',
'''            "PRIVACIDADE: cookies, Authorization, tokens, assinaturas, query values, IP local e identificadores de conta sao redigidos ou omitidos. "
            "Frames binarios sao descritos por tamanho, hash e prefixo hexadecimal; o payload completo nao e exportado. "
            "O scanner de cache copia somente SWFs FWS/CWS reconheciveis; nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos.",
''', "privacy report")

old_save = '''        if self.capture_dir and self.capture_dir.exists() and self.capture_dir != target:
            for folder in ("requests", "apis", "websockets", "assets"):
                source = self.capture_dir / folder
                if source.exists():
                    dest = target / folder
                    dest.mkdir(parents=True, exist_ok=True)
                    for child in source.iterdir():
                        if not (dest / child.name).exists():
                            child.replace(dest / child.name)
'''
new_save = '''        if self.capture_dir and self.capture_dir.exists() and self.capture_dir.resolve() != target.resolve():
            for folder in ("requests", "apis", "websockets", "assets"):
                source = self.capture_dir / folder
                if not source.exists():
                    continue
                for child in source.rglob("*"):
                    if not child.is_file() or child.is_symlink():
                        continue
                    relative = child.relative_to(source)
                    destination_file = target / folder / relative
                    destination_file.parent.mkdir(parents=True, exist_ok=True)
                    if not destination_file.exists():
                        shutil.copy2(child, destination_file)
'''
text = replace_once(text, old_save, new_save, "recursive save copy")
text = replace_once(text,
'''    def export_zip(self, destination: str | Path | None = None) -> Path:
        folder = self.save()
        target = Path(destination) if destination else folder.with_suffix(".zip")
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for file in folder.rglob("*"):
                if file.is_file():
                    archive.write(file, file.relative_to(folder.parent))
        return target
''',
'''    def export_zip(self, destination: str | Path | None = None) -> Path:
        folder = self.save()
        target = Path(destination) if destination else folder.with_suffix(".zip")
        target.parent.mkdir(parents=True, exist_ok=True)
        referenced = []
        with self.lock:
            records = list(self.records)
        for record in records:
            for field in ("request_body_file", "response_body_file", "asset_file"):
                if record.get(field):
                    referenced.append(str(record[field]))
            referenced.extend(str(item) for item in record.get("frame_files", []))
        missing = sorted({item for item in referenced if not (folder / item).is_file()})
        files = [file for file in folder.rglob("*") if file.is_file() and file.resolve() != target.resolve()]
        manifest = {
            "format": 1,
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "files": [
                {"path": file.relative_to(folder).as_posix(), "bytes": file.stat().st_size,
                 "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
                for file in sorted(files)
            ],
            "missing_references": missing,
        }
        (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        files = [file for file in folder.rglob("*") if file.is_file() and file.resolve() != target.resolve()]
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for file in files:
                archive.write(file, file.relative_to(folder.parent))
        with zipfile.ZipFile(target, "r") as archive:
            archived_names = set(archive.namelist())
            for file in files:
                expected = file.relative_to(folder.parent).as_posix()
                if expected not in archived_names:
                    raise RuntimeError(f"Arquivo de captura ausente no ZIP: {file.relative_to(folder)}")
        return target
''', "zip manifest and verification")
text = replace_once(text,
'''        if self.socket_monitor:
            self.socket_monitor.stop()
        if self.client:
            try:
                self.client.command("Network.disable", {}, timeout=2)
            except Exception:
                pass
        with self.body_futures_lock:
            pending = list(self.body_futures)
        if pending:
            wait(pending, timeout=8)
        self.stopped = True
''',
'''        if self.socket_monitor:
            self.socket_monitor.stop()
        if self.flash_cache_collector:
            self.flash_cache_collector.stop()
        with self.body_futures_lock:
            pending = list(self.body_futures)
        if pending:
            wait(pending, timeout=8)
        if self.client:
            try:
                self.client.command("Network.disable", {}, timeout=2)
            except Exception:
                pass
        self.stopped = True
''', "stop ordering")
core_path.write_text(text, encoding="utf-8")

ui_path = root / "inspector" / "inspector.py"
ui = ui_path.read_text(encoding="utf-8")
ui = replace_once(ui,
'''            text="Captura HTTP/HTTPS, JSON, recursos estaticos e frames WebSocket observaveis no CEF. O monitor TCP registra apenas metadados de conexao.",
''',
'''            text="Captura HTTP/HTTPS, JSON/JSONP, recursos estaticos e SWFs reconheciveis do cache CEF/Flash. O monitor TCP registra metadados, sem ler payloads de sockets.",
''', "UI description")
ui = replace_once(ui,
'''            text="Salvar SWF/JSON/XML/imagens/audio localmente (64 MB)",
''',
'''            text="Salvar SWF/JS/CSS/imagens/audio e cache Flash (ate 512 MB)",
''', "UI asset label")
ui = replace_once(ui,
'''            text="Capturas permanecem locais. Credenciais e identificadores de conta sao redigidos antes da exportacao.",
''',
'''            text="Capturas permanecem locais. Credenciais e IP local sao omitidos; cache Flash exporta somente SWFs reconheciveis.",
''', "UI privacy note")
ui_path.write_text(ui, encoding="utf-8")

version_path = root / "bno" / "__init__.py"
version = version_path.read_text(encoding="utf-8")
version = replace_once(version, '__version__ = "0.3.2"', '__version__ = "0.3.3"', "version")
version_path.write_text(version, encoding="utf-8")
installer_path = root / "installer" / "BetterNarutoOnline.iss"
installer = installer_path.read_text(encoding="utf-8")
installer = replace_once(installer, '#define AppVersion "0.3.2"', '#define AppVersion "0.3.3"', "installer version")
installer_path.write_text(installer, encoding="utf-8")

print("Inspector 0.3.3 capture upgrade applied.")
