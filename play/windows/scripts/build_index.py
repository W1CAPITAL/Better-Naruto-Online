"""Compile the pinned W1 resource.cfg into a local reference index. No game files or URLs."""
from __future__ import annotations

import gzip
import hashlib
import lzma
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parents[1] / "Resources/upstream/cdnnaruto-pt.oasgames.com/Versões/PT_NarutoAlpha9.44Build300/assets/resource.cfg"
SHA256 = "ff3d6614e01c3b30f41c753765e1f35114905837150dbabd936cfdb109aeb025"


class ReferenceReader:
    """Only the AMF3 dictionary and FileAssetInfo schema used by this exact build."""
    def __init__(self, source):
        if hashlib.sha256(source).hexdigest() != SHA256:
            raise ValueError("O catálogo de referência mudou. Verifique o formato e a versão.")
        raw = lzma.decompress(source, format=lzma.FORMAT_ALONE, memlimit=64 << 20)
        size = int.from_bytes(raw[:4], 'big')
        self.data = raw[4:4+size]
        self.pos = 0
        self.strings = []

    def byte(self):
        self.pos += 1
        return self.data[self.pos-1]

    def expect(self, value):
        if self.byte() != value:
            raise ValueError(f"Campo AMF inesperado em {self.pos-1}")

    def uint(self):
        value = 0
        for _ in range(3):
            b = self.byte()
            value = (value << 7) | (b & 127)
            if b < 128:
                return value
        return (value << 8) | self.byte()

    def string(self):
        head = self.uint()
        if head & 1 == 0:
            return self.strings[head >> 1]
        end = self.pos + (head >> 1)
        text = self.data[self.pos:end].decode('utf-8')
        self.pos = end
        if text:
            self.strings.append(text)
        return text

    def entries(self):
        self.expect(17)
        count = self.uint() >> 1
        self.expect(0)
        for i in range(count):
            self.expect(6)
            name = self.string()
            if name == "version":
                self.expect(6)
                self.string()
                continue
            self.expect(10)
            if not i:
                self.expect(83)
                self.string()
                if [self.string() for _ in range(5)] != ['size','ver','belong','tag','url']:
                    raise ValueError("Formato desconhecido")
            else:
                self.expect(1)
            self.expect(4)
            size = self.uint()
            self.expect(4)
            self.uint()
            self.expect(1)
            self.expect(6)
            tag = self.string()
            self.expect(6)
            if self.string() != name or not re.fullmatch(r'PT_NarutoAlpha[0-9.]+Build[0-9]+', tag):
                raise ValueError("Referência inconsistente")
            yield tag + '/' + name, size
        if self.pos != len(self.data):
            raise ValueError("Dados AMF não consumidos")


def build():
    rows = dict(ReferenceReader(SOURCE.read_bytes()).entries())
    if (len(rows),sum(rows.values())) != (57806,8344500149):
        raise ValueError("Índice incompleto")
    path = ROOT / 'assets/catalog.tsv.gz'
    path.parent.mkdir(exist_ok=True)
    table = ''.join(f'{name}\t{rows[name]}\n' for name in sorted(rows))
    path.write_bytes(gzip.compress(table.encode('utf-8'), compresslevel=6, mtime=0))
    print(len(rows), "itens no índice de referência")


if __name__ == '__main__':
    build()
