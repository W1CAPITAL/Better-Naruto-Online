"""Local resource index for PT_NarutoAlpha9.44Build300."""
import hashlib
import lzma
from pathlib import Path

SHA256 = "ff3d6614e01c3b30f41c753765e1f35114905837150dbabd936cfdb109aeb025"


class ReferenceReader:
    def __init__(self, source):
        data = Path(source).read_bytes()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError("resource.cfg hash inesperado")
        raw = lzma.decompress(data, format=lzma.FORMAT_ALONE, memlimit=64 << 20)
        size = int.from_bytes(raw[:4], 'big')
        self.data = raw[4:4 + size]
        self.pos = 0
        self.strings = []

    def byte(self):
        self.pos += 1
        return self.data[self.pos - 1]

    def expect(self, v):
        b = self.byte()
        if b != v:
            raise ValueError(f"AMF inesperado {b}!={v} pos={self.pos-1}")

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
            if name == 'version':
                self.expect(6)
                self.string()
                continue
            self.expect(10)
            if not i:
                self.expect(83)
                self.string()
                self.string(); self.string(); self.string(); self.string(); self.string()
            else:
                self.expect(1)
            self.expect(4)
            size = self.uint()
            self.expect(4)
            ver = self.uint()
            self.expect(1)
            self.expect(6)
            tag = self.string()
            self.expect(6)
            url = self.string()
            yield (tag, name, size, ver, url)
