"""Bounded current-run diagnostics, without payloads, credentials or chat text."""
from collections import Counter, deque
import json
import os
from pathlib import Path
import re
import threading
import time


class Diagnostics:
    def __init__(self, root):
        self.root = Path(root)
        self.started = time.strftime('%Y-%m-%d %H:%M:%S')
        self.lock = threading.RLock()
        self.pending = {}
        self.recent = deque(maxlen=60)
        self.counts = Counter()
        self.commands = Counter()
        self.frames = self.replies = 0
        self.cef = self.root / 'cef.log'
        self.cursor = self.cef.stat().st_size if self.cef.exists() else 0
        self.stop_event = threading.Event()
        self.worker = None
        self.last_saved = None

    def issue(self, kind, **details):
        with self.lock:
            self.counts[kind] += 1
            if 'cmd' in details:
                self.commands[str(details['cmd'])] += 1
            self.recent.append(dict(at=time.strftime('%H:%M:%S'), kind=kind, **details))

    def event(self, row):
        cid, cmd, idx = (row.get(k) for k in ('cid','cmd','index'))
        key = cid, cmd, idx
        kind = row['t']
        with self.lock:
            meta = dict(cid=cid, cmd=cmd, index=idx)
            if kind == 'frame':
                self.frames += 1
                if key in self.pending:
                    self.issue('duplicate_index', **meta)
                if len(self.pending) >= 512:
                    self.pending.pop(next(iter(self.pending)))
                    self.issue('pending_overflow')
                self.pending[key] = time.monotonic(), row.get('name', '?')
            elif kind in ('reply','unhandled','handler_error'):
                start = self.pending.pop(key, None)
                if start:
                    meta['name'] = start[1]
                    meta['ms'] = round((time.monotonic() - start[0])*1000)
                if kind != 'reply':
                    self.issue(kind, **meta, reason=row.get('reason', ''))
                    return
                self.replies += 1
                if meta.get('ms',0) >= 1500:
                    self.issue('slow_reply', **meta)
                code = row.get('code', 0)
                if 'training' in row:
                    self.recent.append(dict(kind='training', reason=row['training'], **meta))
                elif code and (cmd,code) not in ((196723,-8037),(212993,-14001)):
                    self.issue('rejected', **meta, code=code, reason=row.get('reason','')[:180])
            elif kind == 'disconnect':
                for k in list(self.pending):
                    if k[0] == cid:
                        self.pending.pop(k)
                        self.issue('unfinished', cid=cid, cmd=k[1], index=k[2])
                if row.get('buffered'):
                    self.issue('partial_frame', cid=cid, size=row['buffered'])
            elif kind in ('error','unknown_prefix','oversized','bad_frame'):
                self.issue(kind, cid=cid, reason=row.get('err','')[:160])

    def read_client(self):
        if not self.cef.exists():
            return
        if self.cef.stat().st_size < self.cursor:
            self.cursor = 0
        with self.cef.open('rb') as f:
            f.seek(self.cursor)
            for _ in range(3000):
                line = f.readline(65536)
                if not line or (not line.endswith(b'\n') and len(line) < 65536):
                    break
                self.cursor = f.tell()
                text = line.decode('utf-8','replace')
                marker = re.search(r'BNO_(RPC|BYTES|LOADER)_ERROR|Uncaught (?:\w+Error|exception)', text)
                if marker:
                    desc = text[marker.start():].split('", source:')[0].split('?')[0][:220]
                    command = re.search(r'cmd=(\d+) idx=(\d+)', desc)
                    meta = dict(cmd=int(command[1]), index=int(command[2])) if command else {}
                    self.issue('client_error', reason=desc, **meta)

    def report(self):
        with self.lock:
            pending = [dict(cid=c, cmd=n, index=i, name=name, ms=round((time.monotonic()-start)*1000))
                       for (c,n,i),(start,name) in self.pending.items()]
            return dict(started=self.started, frames=self.frames, replies=self.replies,
                        counts=dict(self.counts), commands=dict(self.commands.most_common(40)),
                        pending=pending, recent=list(self.recent))

    def save(self):
        self.read_client()
        data = json.dumps(self.report(), ensure_ascii=False, indent=2)
        if data != self.last_saved:
            dest = self.root / 'diagnostico.json'
            tmp = dest.with_suffix(f'.{os.getpid()}.tmp')
            tmp.write_text(data, encoding='utf-8')
            # File sync tools and viewers can briefly hold the previous snapshot.
            for attempt in range(6):
                try:
                    tmp.replace(dest)
                    break
                except PermissionError:
                    if attempt==5:
                        raise
                    time.sleep(0.05 * 2**attempt)
            self.last_saved = data

    def run(self):
        while True:
            ending = self.stop_event.wait(1)
            try:
                self.save()
            except OSError as error:
                self.issue('diagnostic_io', reason=str(error)[:160])
            if ending:
                return

    def start(self):
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        if self.worker:
            self.worker.join(timeout=3)

