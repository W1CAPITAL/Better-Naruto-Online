"""Bounded local launcher events. Never receives arbitrary client messages, URLs or paths."""
from collections import deque
from time import monotonic

from . import __version__


class Session:
    def __init__(self):
        self.start = monotonic()
        self.lines = deque(maxlen=120)
        self.note('Launcher iniciado')

    def note(self, label):
        self.lines.append(f'+{monotonic() - self.start:7.1f} s   {label}')

    def exit(self, code):
        value = f'0x{code & 0xFFFFFFFF:08X}' if isinstance(code, int) else 'indisponível'
        self.note('Cliente encerrado • código ' + value)

    def text(self):
        return f'BNO Play {__version__} • Windows\n' + '\n'.join(self.lines)
