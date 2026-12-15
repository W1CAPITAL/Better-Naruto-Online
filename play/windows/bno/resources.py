"""Offline inventory. The reference is mobile. No reads of account data or ZIP extraction."""
from __future__ import annotations

import gzip
import json
import os
import stat
import zipfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from . import priority

LIMIT = 150_000
FAILURES = {"ERROR", "BUSY", "TIMEOUT", "TRUNCATED", "TLS_ERROR", "SOCKET_ERROR", "OUTPUT_ERROR"}


@lru_cache(maxsize=1)
def catalog(path: Path) -> dict[str, int]:
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        rows = {key: int(n) for key, n in (line.rstrip('\n').split('\t') for line in stream)}
    if len(rows) != 57_806 or sum(rows.values()) != 8_344_500_149:
        raise ValueError('Índice de referência incompleto')
    return rows


def reference_key(name: str, index: dict[str, int]) -> str | None:
    if len(name) > 1600 or any(ch in name for ch in ('?', '#', '\0', ':')):
        return None
    name = name.replace('\\', '/').lstrip('/')
    if '..' in name.split('/'):
        return None
    start = name.find('PT_NarutoAlpha')
    if start < 0 or (start and name[start-1] != '/'):
        return None
    key = name[start:]
    return key if key in index else None


def folder_rows(root: Path):
    if not root.is_dir():
        raise ValueError('Pasta inválida')
    def failed(error):
        raise error
    scanned = 0
    for base, dirs, files in os.walk(root, onerror=failed, followlinks=False):
        # Junctions and symbolic links must not expand the user's selection.
        def ordinary(path):
            info = path.lstat()
            return not (stat.S_ISLNK(info.st_mode) or
                        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        dirs[:] = [d for d in dirs if ordinary(Path(base, d))]
        scanned += len(dirs) + len(files)
        if scanned > LIMIT:
            raise ValueError('Selecione uma pasta menor')
        for item in files:
            path = Path(base, item)
            if ordinary(path):
                yield root.name + '/' + path.relative_to(root).as_posix(), path.stat().st_size


@dataclass
class Inventory:
    index: dict[str, int]
    source: str = 'Catálogo mobile'
    found: dict[str, tuple[str, int]] = field(default_factory=dict)
    unlisted: int = 0
    failures: int = 0
    failed_keys: set[str] = field(default_factory=set)
    discarded: int = 0
    location: Path | None = field(default=None, repr=False)
    fingerprints: dict[str,bytes] = field(default_factory=dict, repr=False)
    cache_roots: tuple[Path,...] = field(default=(), repr=False)
    unavailable_reads: set[Path] = field(default_factory=set, repr=False)

    def read(self, path: Path) -> Inventory:
        if path.is_file() and path.suffix.lower() == '.json':
            with path.open('rb') as stream:
                data = stream.read(16_777_217)
            if len(data) > 16_777_216:
                raise ValueError('JSON acima do limite')
            doc = json.loads(data.decode('utf-8-sig'))
            report = doc.get('resumo') if isinstance(doc,dict) else None
            if isinstance(report,dict):
                rows=doc.get('itens')
                if not isinstance(rows,list) or len(rows)>LIMIT:
                    raise ValueError('Inventário do PC inválido')
                self.source='Inventário do PC • só lista'
                for row in rows:
                    if not isinstance(row,dict) or row.get('estado')=='Sem registro' or not isinstance(row.get('recurso'),str):
                        continue
                    key=reference_key(row['recurso'],self.index)
                    if key:
                        self.found[key]=('Listados no JSON',0)
                return self
            if len(data)>4_194_304:
                raise ValueError('Log do Android acima do limite')
            self.source = 'Log do Android'
            rows = doc.get('registros') if isinstance(doc, dict) else None
            if not isinstance(rows, list) or len(rows) > 20000:
                raise ValueError('Esperado um JSON do Scraper BNO')
            if type(doc.get('descartados')) is int:
                self.discarded = max(0, doc['descartados'])
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get('recurso'), str):
                    continue
                phase, status, size = row.get('fase'), row.get('http', 0), row.get('bytes', 0)
                if not isinstance(phase, str) or type(status) is not int or type(size) is not int:
                    continue
                key = reference_key(row['recurso'], self.index)
                if key is None:
                    self.unlisted += 1
                    continue
                if phase == 'REQUEST':
                    self.found[key] = ('Pedido', 0)
                elif phase in FAILURES or (phase == 'HTTP' and status >= 400):
                    if self.found.get(key, ('',))[0] != 'Falha':
                        self.failures += 1
                    self.failed_keys.add(key)
                    self.found[key] = ('Falha', 0)
                elif phase in {'COMPLETE', 'CACHE', 'LOCAL'} and status == 200 and 0 < size < 2**40:
                    self.found[key] = ('Recuperado' if key in self.failed_keys else 'Recebido', size)
            return self

        from .cache_export import scan
        if (path.is_dir() or path.suffix.lower()=='.zip') and scan(self,path):
            return self
        self.location=path
        def consume(rows):
            for name, size in rows:
                key = reference_key(name, self.index)
                if key is None:
                    self.unlisted += 1
                    continue
                state = 'Vazio' if not size else 'Mesmo tamanho' if self.index[key] == size else 'Tamanho difere'
                if key not in self.found or (size and self.found[key][0] != 'Mesmo tamanho'):
                    self.found[key] = (state, size)
        if path.is_dir():
            self.source = 'Pasta local'
            consume(folder_rows(path))
        elif path.suffix.lower() == '.zip':
            self.source = 'Arquivo ZIP'
            with zipfile.ZipFile(path) as archive:
                if len(archive.infolist()) > LIMIT:
                    raise ValueError('ZIP acima do limite de itens')
                consume((item.filename, item.file_size) for item in archive.infolist() if not item.is_dir())
        else:
            raise ValueError('Formato inválido')
        return self

    def summary(self):
        return dict(origem=self.source, referencia='Mobile PT 9.44 Build 300',
                    catalogados=len(self.index), bytesDeclarados=sum(self.index.values()),
                    identificados=len(self.found), comBytes=sum(n > 0 for _, n in self.found.values()),
                    bytesObservados=sum(n for _, n in self.found.values()),
                    falhas=self.failures, recuperados=sum(state == 'Recuperado' for state, _ in self.found.values()),
                    foraDoIndice=self.unlisted, descartados=self.discarded)

    def has_file(self, key):
        return self.location is not None and self.found.get(key, ('', 0))[1] > 0

    def matches(self, query='', mode='Todos'):
        needle = query.strip().casefold()
        keys = self.index if mode in {'Todos', 'Sem registro'} else self.found
        if mode in ('Prioridade BR','Coletados BR'):
            wanted = priority.find(self.index)
            keys = sorted(wanted if mode=='Prioridade BR' else filter(self.has_file, wanted))
        for key in keys:
            if needle and needle not in key.casefold():
                continue
            if mode == 'Sem registro' and key in self.found:
                continue
            state, size = self.found.get(key, ('Sem registro', 0))
            if mode == 'Falhas' and key not in self.failed_keys:
                continue
            if mode == 'Recuperados' and state != 'Recuperado':
                continue
            yield key, self.index[key], state, size

    def export(self, query, mode):
        # Only names from our fixed index can reach the export.
        items = [dict(recurso=k, declarado=d, estado=s, bytes=n)
                 for k, d, s, n in self.matches(query, mode)]
        return json.dumps(dict(resumo=self.summary(), exibidos=len(items), itens=items),
                          ensure_ascii=False, indent=2)
