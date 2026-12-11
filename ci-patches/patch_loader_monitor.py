from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()

def sub(path, old, new):
    target = root / path
    source = target.read_text(encoding="utf-8")
    if source.count(old) != 1:
        raise SystemExit(f"Patch anchor mismatch in {path}: {old[:70]!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

sub("inspector/flash_cache.py",
'''MAX_CACHE_SWF_TOTAL = 512 * 1024 * 1024


def extract_swf_assets''',
'''MAX_CACHE_SWF_TOTAL = 512 * 1024 * 1024
NARUTO_OBFUSCATED_SWF_HEADER = b"ZWS\\\\x00\\\\xff\\\\xff\\\\xff\\\\xff"


def find_obfuscated_swf_candidates(data: bytes) -> list[int]:
    """Find Naruto's fake SWF header without decoding or guessing its length."""
    blob = bytes(data)
    offsets = []
    cursor = 0
    while True:
        offset = blob.find(NARUTO_OBFUSCATED_SWF_HEADER, cursor)
        if offset < 0:
            return offsets
        if offset + 19 < len(blob):
            offsets.append(offset)
        cursor = offset + len(NARUTO_OBFUSCATED_SWF_HEADER)


def extract_swf_assets''')
sub("inspector/flash_cache.py",
'''        positions = [blob.find(signature, cursor) for signature in (b"FWS", b"CWS")]
''',
'''        positions = [blob.find(signature, cursor) for signature in (b"FWS", b"CWS", b"ZWS")]
''')
sub("inspector/flash_cache.py",
'''        if not 1 <= version <= 50 or not 8 <= declared_length <= max_asset_bytes:
            cursor = offset + 3
            continue
        if signature == b"FWS":
''',
'''        if signature == b"ZWS" and version == 0 and declared_length == 0xFFFFFFFF:
            cursor = offset + 8
            continue
        if not 1 <= version <= 50 or not 8 <= declared_length <= max_asset_bytes:
            cursor = offset + 3
            continue
        if signature == b"FWS":
''')
sub("inspector/flash_cache.py",
'''        else:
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
''',
'''        elif signature == b"CWS":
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
        elif signature == b"ZWS" and offset + 12 <= len(blob):
            compressed_size = int.from_bytes(blob[offset + 8:offset + 12], "little")
            end = offset + 12 + compressed_size
            if 5 <= compressed_size <= max_asset_bytes and end <= len(blob):
                yield offset, blob[offset:end]
                cursor = end
                continue
''')
sub("inspector/flash_cache.py",
'''        self.errors = 0
        self.records: list[dict[str, object]] = []
''',
'''        self.errors = 0
        self.obfuscated_candidates = 0
        self.obfuscated_records: list[dict[str, object]] = []
        self.records: list[dict[str, object]] = []
''')
sub("inspector/flash_cache.py",
'''                        data = path.read_bytes()
                        self._seen[key] = signature
                        scanned_bytes += len(data)
                        self.files_scanned += 1
''',
'''                        data = path.read_bytes()
                        self._seen[key] = signature
                        scanned_bytes += len(data)
                        self.files_scanned += 1
                        for offset in find_obfuscated_swf_candidates(data):
                            self.obfuscated_candidates += 1
                            self.obfuscated_records.append({
                                "source_root": root.name[:100],
                                "source_file": path.name[:120],
                                "offset": offset,
                                "note": "cabecalho obfuscado detectado; tamanho do SWF nao inferido do blob de cache",
                            })
''')
sub("inspector/flash_cache.py",
'''                "files_skipped": self.files_skipped,
                "errors": self.errors,
                "records": list(self.records),
''',
'''                "files_skipped": self.files_skipped,
                "errors": self.errors,
                "obfuscated_candidates": self.obfuscated_candidates,
                "obfuscated_records": list(self.obfuscated_records),
                "records": list(self.records),
''')

sub("inspector/inspector_core.py",
'''MAX_TOTAL_ASSETS = 512 * 1024 * 1024
MAX_TOTAL_API_BODIES = 32 * 1024 * 1024
''',
'''MAX_TOTAL_ASSETS = 512 * 1024 * 1024
MAX_TOTAL_API_BODIES = 32 * 1024 * 1024
NARUTO_OBFUSCATED_SWF_HEADER = b"ZWS\\\\x00\\\\xff\\\\xff\\\\xff\\\\xff"
LOADER_CATEGORIES = {
    ".swf": "flash", ".swc": "flash", ".sws": "flash", ".swz": "flash",
    ".cfg": "config", ".xml": "config", ".json": "config", ".dat": "config",
    ".mp3": "audio", ".ogg": "audio", ".wav": "audio", ".flac": "audio", ".aac": "audio", ".m4a": "audio",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image", ".webp": "image", ".svg": "image",
    ".js": "script", ".mjs": "script", ".css": "style", ".fnt": "font", ".ttf": "font", ".otf": "font", ".woff": "font", ".woff2": "font",
    ".flv": "video", ".f4v": "video", ".mp4": "video", ".webm": "video",
    ".atlas": "texture", ".atf": "texture", ".pvr": "texture", ".dds": "texture", ".ktx": "texture",
    ".pak": "package", ".bundle": "package", ".bytes": "package",
}
''')
sub("inspector/inspector_core.py",
'''def safe_static_asset(
    url: str, enabled: bool, mime_type: str | None = None, resource_type: str | None = None
) -> bool:
''',
'''def loader_resource_category(path: str, mime_type: str | None = None) -> str | None:
    if _is_api_path(path):
        return None
    return LOADER_CATEGORIES.get(asset_extension(path, mime_type))


def is_obfuscated_naruto_swf(raw: bytes) -> bool:
    return len(raw) > 19 and raw.startswith(NARUTO_OBFUSCATED_SWF_HEADER)


def safe_static_asset(
    url: str, enabled: bool, mime_type: str | None = None, resource_type: str | None = None
) -> bool:
''')
sub("inspector/inspector_core.py",
'''                "resource_type": str(params.get("type", "Other"))[:40],
                "request_header_names": _safe_header_names(headers),
''',
'''                "resource_type": str(params.get("type", "Other"))[:40],
                "resource_category": loader_resource_category(safe["path"]),
                "loader_state": "requested" if loader_resource_category(safe["path"]) else None,
                "response_time": None,
                "finished_time": None,
                "duration_ms": None,
                "request_header_names": _safe_header_names(headers),
''')
sub("inspector/inspector_core.py",
'''            self.on_update(f"{record['method']} {record['host']}{record['path']}")
            return
''',
'''            if record.get("resource_category") == "flash":
                self.on_update(f"SWF solicitado: {record['path']}")
            else:
                self.on_update(f"{record['method']} {record['host']}{record['path']}")
            return
''')
sub("inspector/inspector_core.py",
'''                record["asset_ext"] = asset_extension(record["path"], record["mime_type"])
                record["asset_candidate"] = safe_static_asset(
''',
'''                record["asset_ext"] = asset_extension(record["path"], record["mime_type"])
                record["resource_category"] = loader_resource_category(record["path"], record["mime_type"])
                record["response_time"] = float(params.get("timestamp", 0)) or None
                if record.get("resource_category"):
                    record["loader_state"] = "response"
                record["asset_candidate"] = safe_static_asset(
''')
sub("inspector/inspector_core.py",
'''        if method == "Network.loadingFinished":
            with self.lock:
                record = self.request_map.get(request_id)
                if not record:
                    return
                record["encoded_bytes"] = int(params.get("encodedDataLength", 0))
                candidate = bool(record.get("body_candidate") or record.get("asset_candidate"))
                size = record["encoded_bytes"] or 0
            if candidate and size <= max(MAX_SCHEMA_BODY, MAX_ASSET_BODY):
                future = self.executor.submit(self._fetch_body, request_id, record)
                with self.body_futures_lock:
                    self.body_futures.add(future)
                future.add_done_callback(self._body_done)
            return

        if method == "Network.loadingFailed":
            with self.lock:
                record = self.request_map.get(request_id)
                if record:
                    record["error"] = str(params.get("errorText", "failed"))[:160]
            return
''',
'''        if method == "Network.loadingFinished":
            loader_message = None
            with self.lock:
                record = self.request_map.get(request_id)
                if not record:
                    return
                record["encoded_bytes"] = int(params.get("encodedDataLength", 0))
                record["finished_time"] = float(params.get("timestamp", 0)) or None
                if record.get("resource_category"):
                    record["loader_state"] = "completed"
                    if record.get("finished_time") and record.get("time"):
                        record["duration_ms"] = max(0, round((record["finished_time"] - record["time"]) * 1000))
                    label = "SWF concluido" if record["resource_category"] == "flash" else "Recurso concluido"
                    loader_message = f"{label}: {record['path']} | {record['encoded_bytes']} bytes"
                candidate = bool(record.get("body_candidate") or record.get("asset_candidate"))
                size = record["encoded_bytes"] or 0
            if candidate and size <= max(MAX_SCHEMA_BODY, MAX_ASSET_BODY):
                future = self.executor.submit(self._fetch_body, request_id, record)
                with self.body_futures_lock:
                    self.body_futures.add(future)
                future.add_done_callback(self._body_done)
            if loader_message:
                self.on_update(loader_message)
            return

        if method == "Network.loadingFailed":
            loader_message = None
            with self.lock:
                record = self.request_map.get(request_id)
                if record:
                    record["error"] = str(params.get("errorText", "failed"))[:160]
                    record["finished_time"] = float(params.get("timestamp", 0)) or None
                    if record.get("resource_category"):
                        record["loader_state"] = "failed"
                        if record.get("finished_time") and record.get("time"):
                            record["duration_ms"] = max(0, round((record["finished_time"] - record["time"]) * 1000))
                        loader_message = f"Recurso falhou: {record['path']} | {record['error']}"
            if loader_message:
                self.on_update(loader_message)
            return
''')
sub("inspector/inspector_core.py",
'''        if not ext and raw.startswith((b"FWS", b"CWS")):
            ext = ".swf"
        if ext not in STATIC_EXTENSIONS:
            return
        if ext == ".swf" and not raw.startswith((b"FWS", b"CWS")):
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "resposta nao possui assinatura SWF valida"
            return
        directory = self._ensure_capture_dir() / "assets"
        digest = hashlib.sha256(raw).hexdigest()
        name = f"{digest[:20]}{ext}"
''',
'''        if not ext and raw.startswith((b"FWS", b"CWS", b"ZWS")):
            ext = ".swf"
        if ext not in STATIC_EXTENSIONS:
            return
        obfuscated_swf = ext == ".swf" and is_obfuscated_naruto_swf(raw)
        standard_swf = (
            raw.startswith((b"FWS", b"CWS"))
            or (raw.startswith(b"ZWS") and len(raw) >= 12 and 1 <= raw[3] <= 50
                and 8 <= int.from_bytes(raw[4:8], "little") <= MAX_ASSET_BODY)
        )
        if ext == ".swf" and not (obfuscated_swf or standard_swf):
            with self.lock:
                record["asset_saved"] = False
                record["asset_note"] = "resposta nao possui assinatura SWF reconhecida"
            return
        directory = self._ensure_capture_dir() / "assets"
        digest = hashlib.sha256(raw).hexdigest()
        storage_ext = ".swf.obfuscated" if obfuscated_swf else ext
        name = f"{digest[:20]}{storage_ext}"
''')
sub("inspector/inspector_core.py",
'''            record["asset_saved"] = True
            record["asset_file"] = f"assets/{name}"
            record["asset_sha256"] = digest
            record["asset_size"] = len(safe_raw)

    def summary_text(self) -> str:
''',
'''            record["asset_saved"] = True
            record["asset_file"] = f"assets/{name}"
            record["asset_sha256"] = digest
            record["asset_size"] = len(safe_raw)
            if obfuscated_swf:
                record["asset_obfuscated"] = True
                record["asset_format"] = "naruto-obfuscated-swf-raw"

    def loader_timeline(self) -> list[dict[str, Any]]:
        with self.lock:
            records = list(self.records)
        timeline = []
        for record in records:
            if record.get("kind") != "http":
                continue
            category = record.get("resource_category") or loader_resource_category(
                record.get("path", ""), record.get("mime_type", "")
            )
            if not category:
                continue
            timeline.append({
                "name": str(record.get("path", "")).rsplit("/", 1)[-1][:180],
                "path": record.get("path", ""),
                "category": category,
                "resource_type": record.get("resource_type", "Other"),
                "state": record.get("loader_state") or "requested",
                "status": record.get("status"),
                "mime_type": record.get("mime_type"),
                "bytes": record.get("encoded_bytes"),
                "duration_ms": record.get("duration_ms"),
                "error": record.get("error"),
                "asset_saved": bool(record.get("asset_saved")),
                "asset_file": record.get("asset_file"),
                "asset_sha256": record.get("asset_sha256"),
                "asset_obfuscated": bool(record.get("asset_obfuscated")),
                "time": record.get("time"),
            })
        return sorted(timeline, key=lambda item: item.get("time") or 0)

    def summary_text(self) -> str:
''')
sub("inspector/inspector_core.py",
'''        if websockets:
            lines.extend(["", "WEBSOCKETS:"])
''',
'''        timeline = self.loader_timeline()
        if timeline:
            lines.extend(["", "TIMELINE DO CARREGADOR FLASH E RECURSOS:"])
            for item in timeline[:250]:
                status = f"HTTP {item['status']}" if item.get("status") else "sem status"
                size = f"{item['bytes']} bytes" if item.get("bytes") is not None else "tamanho desconhecido"
                duration = f"{item['duration_ms']} ms" if item.get("duration_ms") is not None else "duracao desconhecida"
                line = f"- [{item['category']}] {item['path']} | {item['state']} | {status} | {size} | {duration}"
                if item.get("error"):
                    line += f" | erro: {item['error']}"
                if item.get("asset_file"):
                    line += f" | salvo: {item['asset_file']}"
                if item.get("asset_obfuscated"):
                    line += " | SWF obfuscado preservado sem decodificacao"
                lines.append(line)
        if websockets:
            lines.extend(["", "WEBSOCKETS:"])
''')
sub("inspector/inspector_core.py",
'''            lines.append(
                f"- Pastas associadas: {len(cache_summary['roots'])} | Arquivos examinados: {cache_summary['files_scanned']} "
                f"| SWF salvos: {cache_summary['assets_count']} | Bytes: {cache_summary['assets_bytes']}"
            )
''',
'''            lines.append(
                f"- Pastas associadas: {len(cache_summary['roots'])} | Arquivos examinados: {cache_summary['files_scanned']} "
                f"| SWF salvos: {cache_summary['assets_count']} | Bytes: {cache_summary['assets_bytes']}"
            )
            lines.append(
                f"- Cabecalhos SWF obfuscados candidatos: {cache_summary.get('obfuscated_candidates', 0)} "
                "(nao extraidos de blobs sem tamanho verificavel)"
            )
''')
sub("inspector/inspector_core.py",
'''            "O scanner de cache copia somente SWFs FWS/CWS reconheciveis; nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos.",
''',
'''            "O scanner de cache copia somente SWFs FWS/CWS/ZWS com tamanho verificavel; cabecalhos obfuscados sao apenas contabilizados. "
            "Respostas SWF obfuscadas expostas integralmente pelo CDP podem ser preservadas em formato bruto, sem decodificacao. "
            "Cookies, bancos de login, arquivos SOL ou binarios desconhecidos nao sao copiados.",
''')
sub("inspector/inspector_core.py",
'''        (target / "events.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "tcp_connections.json").write_text(json.dumps(sockets, ensure_ascii=False, indent=2), encoding="utf-8")
''',
'''        (target / "events.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "loader_events.json").write_text(json.dumps(self.loader_timeline(), ensure_ascii=False, indent=2), encoding="utf-8")
        (target / "tcp_connections.json").write_text(json.dumps(sockets, ensure_ascii=False, indent=2), encoding="utf-8")
''')

sub("launcher.py",
'''        try:
            debug_port = find_available_debug_port()
        except OSError as exc:
            messagebox.showerror("Porta de captura", str(exc), parent=self.root)
            return
        result = self.game_launcher.launch(path, debug_port=debug_port)
''',
'''        try:
            debug_port = find_available_debug_port()
        except OSError as exc:
            messagebox.showerror("Porta de captura", str(exc), parent=self.root)
            return
        self._ensure_inspector_page()
        result = self.game_launcher.launch(path, debug_port=debug_port)
''')
sub("launcher.py",
'''        self.game_status.set(f"Cliente PID {result.process_id}; preparando incorporacao e captura na porta {debug_port}.")
        self.game_embed_attempts = 0
        self.root.after(500, self._try_embed_game_window)
        self._ensure_inspector_page()
''',
'''        self.game_status.set(f"Cliente PID {result.process_id}; Scraper procurando a porta {debug_port}. Aguarde a captura conectar antes de selecionar o servidor.")
        if self.inspector_app:
            self.inspector_app.start_auto_connect(debug_port)
        self.game_embed_attempts = 0
        self.root.after(500, self._try_embed_game_window)
''')
sub("inspector/inspector.py",
'''            text="Captura HTTP/HTTPS, JSON/JSONP, recursos estaticos e SWFs reconheciveis do cache CEF/Flash. O monitor TCP registra metadados, sem ler payloads de sockets.",
''',
'''            text="Captura HTTP/HTTPS e exibe a linha do tempo de SWF, CFG, XML, imagens, audio e outros recursos. Preserva SWFs obfuscados quando o CDP fornece o arquivo completo; nao decodifica o conteudo.",
''')
sub("inspector/inspector.py",
'''            text="Capturas permanecem locais. Credenciais e IP local sao omitidos; cache Flash exporta somente SWFs reconheciveis.",
''',
'''            text="Abra o Scraper e aguarde a conexao antes de selecionar o servidor. A linha do tempo registra recursos vistos pelo CDP; recursos fora dele podem nao aparecer.",
''')
sub("bno/__init__.py", '__version__ = "0.3.3"', '__version__ = "0.3.4"')
sub("installer/BetterNarutoOnline.iss", '#define AppVersion "0.3.3"', '#define AppVersion "0.3.4"')
print("Loader timeline 0.3.4 applied.")
