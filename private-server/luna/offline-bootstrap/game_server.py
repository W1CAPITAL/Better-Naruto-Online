"""Loopback server for Luna. The local client sends unencrypted frames."""

from __future__ import annotations

import json
import socket
import sqlite3
import struct
import threading
import time
from pathlib import Path
from diagnostics import Diagnostics
import local_protocol as ids
from presence import Presence
from local_protocol import LocalProtocol, fields

MAGIC = 0x0901
HEAD_LEN = 38
MAX_PKT = 0x400000
CMD_NAMES = {value: key for key, value in vars(ids).items()
             if key.isupper() and type(value) is int and value > 65535}


def parse_frame(buf: bytes) -> dict | None:
    if len(buf) < HEAD_LEN:
        return None
    magic, plen, cmd, index, mtype = struct.unpack(">HIIII", buf[:18])
    if magic != MAGIC:
        return None
    if plen > MAX_PKT or len(buf) < HEAD_LEN + plen:
        return None
    uin, role, srv, zero = struct.unpack(">IHHI", buf[26:38])
    return {
        "cmd": cmd,
        "name": CMD_NAMES.get(cmd, "?"),
        "index": index,
        "type": mtype,
        "uin": uin,
        "role": role,
        "srv": srv,
        "len": plen,
        "total": HEAD_LEN + plen,
    }


POLICY_XML = (
    b'<?xml version="1.0"?>\n'
    b'<cross-domain-policy>\n'
    b'  <allow-access-from domain="127.0.0.1" to-ports="*" />\n'
    b'</cross-domain-policy>\x00'
)


class GameServer:
    def __init__(self, host: str = "127.0.0.1", port: int = 11002, log_path: Path | None = None, endpoint=None, profile=None):
        if host != '127.0.0.1':
            raise ValueError('O protocolo de jogo aceita somente loopback.')
        self.host = host
        self.port = port
        self.log_path = log_path or (Path(__file__).resolve().parent / "game.log.jsonl")
        self.protocol = LocalProtocol(profile or self.log_path.parent / 'data' / 'account.sqlite3')
        self._stop = threading.Event()
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self.connections = 0
        self.diagnostics = Diagnostics(self.log_path.parent)
        if endpoint is not None:
            self.protocol.presence = Presence(self.protocol, endpoint, self.diagnostics)

    def start(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(16)
        self._sock.settimeout(1.0)
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self.diagnostics.start()
        self._thread.start()
        if self.protocol.presence:
            self.protocol.presence.thread.start()
        self._log({"t": "listen", "host": self.host, "port": self.port})
        print(f"[game] listening on {self.host}:{self.port}", flush=True)

    def stop(self):
        self._stop.set()
        try:
            if self._sock:
                self._sock.close()
        except Exception:
            pass
        if self._thread:
            self._thread.join(timeout=2)
        if self.protocol.presence:
            self.protocol.presence.closed.set()
            self.protocol.presence.thread.join(timeout=6)
        self.diagnostics.stop()

    def _log(self, obj: dict):
        self.diagnostics.event(obj)
        obj = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **obj}
        try:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        except Exception:
            pass
        # console-friendly summary
        kind = obj.get("t")
        if kind == "frame":
            print(f"[game] {obj.get('dir')} cmd={obj.get('cmd')}({obj.get('name')}) idx={obj.get('index')} type={obj.get('type')} len={obj.get('len')}", flush=True)
        elif kind in ("connect", "policy", "disconnect", "error", "listen"):
            print(f"[game] {kind}: { {k:v for k,v in obj.items() if k not in ('ts','t')} }", flush=True)

    def _accept_loop(self):
        assert self._sock is not None
        while not self._stop.is_set():
            try:
                conn, addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            self.connections += 1
            t = threading.Thread(target=self._handle_conn, args=(conn, addr, self.connections), daemon=True)
            t.start()

    def _handle_conn(self, conn: socket.socket, addr, cid: int):
        peer = f"{addr[0]}:{addr[1]}"
        self._log({"t": "connect", "cid": cid, "peer": peer})
        conn.settimeout(2.0)
        buf = bytearray()
        session = {}
        try:
            while not self._stop.is_set():
                try:
                    chunk = conn.recv(65536)
                except socket.timeout:
                    # Dispatch motion on the socket owner, never from the cloud thread.
                    pending=getattr(self.protocol,'menu_requests',None)
                    service=self.protocol.presence
                    if service and session.get('in_world'):
                        service.last_play=time.monotonic()
                    account=getattr(self.protocol,'account',None)
                    if ((pending and not pending.empty() or getattr(account,'messages',None)
                         or service and not session.get('pve') and getattr(service,'changed',None) and service.changed.is_set())
                            and session.get('in_world')
                            and not buf and session.get('view_header')):
                        for outgoing in self.protocol.notifications(session['view_header'],session):
                            conn.sendall(outgoing)
                    if (service and session.get('in_world') and not session.get('pve')
                            and session.get('bot_routes') and not buf and session.get('view_header')):
                        moves=service.walk(session)
                        if moves:
                            packet=bytearray(session['view_header'])
                            struct.pack_into('>IIII',packet,2,len(moves),196612,0,3)
                            conn.sendall(bytes(packet)+moves)
                    continue
                if not chunk:
                    break
                buf.extend(chunk)

                # Flash policy-file-request (raw)
                if b"<policy-file-request" in buf:
                    conn.sendall(POLICY_XML)
                    self._log({"t": "policy", "cid": cid, "peer": peer})
                    # some clients close after policy; keep reading anyway
                    # remove the request if present
                    idx = buf.find(b"\x00")
                    if idx != -1:
                        del buf[:idx+1]
                    else:
                        buf.clear()
                    continue

                self._drain_frames(buf, cid, peer, conn, session)
        except Exception as e:
            self._log({"t": "error", "cid": cid, "peer": peer, "err": str(e)})
        finally:
            try:
                conn.close()
            except Exception:
                pass
            self._log({"t": "disconnect", "cid": cid, "peer": peer, "buffered": len(buf)})

    def _drain_frames(self, buf: bytearray, cid: int, peer: str, conn: socket.socket, session=None):
        if session is None:
            session = {}
        # try to parse as many frames as available
        while True:
            if len(buf) < 2:
                return
            # find magic
            if not (buf[0] == 0x09 and buf[1] == 0x01):
                # try to locate magic
                idx = buf.find(b"\x09\x01")
                if idx == -1:
                    # keep last byte in case split magic
                    if len(buf) > 1:
                        del buf[:-1]
                    return
                if idx > 0:
                    # log unknown prefix (could be other protocol)
                    prefix = bytes(buf[:idx])
                    self._log({"t": "unknown_prefix", "cid": cid, "peer": peer, "len": len(prefix)})
                    del buf[:idx]
                if len(buf) < HEAD_LEN:
                    return
            if len(buf) < HEAD_LEN:
                return
            plen = struct.unpack(">I", buf[2:6])[0]
            if plen > MAX_PKT:
                self._log({'t':'oversized','cid':cid,'len':plen})
                # bad frame; skip one byte
                del buf[:1]
                continue
            total = HEAD_LEN + plen
            if len(buf) < total:
                return
            frame = bytes(buf[:total])
            del buf[:total]
            parsed = parse_frame(frame)
            if parsed is None:
                self._log({"t": "bad_frame", "cid": cid, "peer": peer})
                continue
            self._log({"t": "frame", "dir": "C->S", "cid": cid, "peer": peer, **parsed})
            ref = dict(cid=cid, cmd=parsed['cmd'], index=parsed['index'])
            started=time.monotonic()
            try:
                response = self.protocol.reply(frame, session)
            except Exception as error:
                # A broken request must not discard subsequent frames in this buffer.
                self._log(dict(t='handler_error', reason=type(error).__name__ + ' ' + str(error)[:160], **ref))
                continue
            elapsed_ms=int((time.monotonic()-started)*1000)
            if elapsed_ms>=100:
                self._log(dict(t='slow_reply',elapsed_ms=elapsed_ms,**ref))
            if response is None:
                self._log(dict(t='unhandled', name=parsed.get('name','?'), **ref))
                continue
            if response is not None:
                conn.sendall(response)
                result = dict(t='reply', bytes=len(response), **ref)
                # Standard responses begin with ProtoRetInfo. Other layouts have
                # scalar fields or plain text and must not affect the socket.
                if response[38:39] == b'\x0a' and parsed['cmd'] != 397313:
                    try:
                        info = fields(fields(response[38:])[1])
                        if type(info.get(1)) is int and info[1]:
                            result['code'] = (info[1] + 2**31) % 2**32 - 2**31
                            if isinstance(info.get(2), bytes):
                                result['reason'] = info[2].decode('utf-8','replace')[:160]
                    except (ValueError, KeyError, TypeError):
                        self.diagnostics.issue('status_decode_error', **ref)
                if session.pop('battle_opened', False):
                    result['battle_opened'] = True
                    result.pop('code', None)
                self._log(result)
                if session.get('authenticated'):
                    session['view_header']=frame[:38]
                try:
                    pending_packets=self.protocol.notifications(frame,session)
                except sqlite3.OperationalError as error:
                    if getattr(error,'sqlite_errorcode',0)&255 not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                        raise
                    self._log(dict(t='profile_busy',**ref))
                    session.update(changed_player=True,changed_bag=True)
                    continue
                for notification in pending_packets:
                    conn.sendall(notification)
                    command = struct.unpack_from('>I', notification, 6)[0]
                    entry={'t':'notify','cmd':command,'bytes':len(notification)}
                    match=session.get('pve')
                    if match and command==self.protocol.native.TINY:
                        entry['action']=match.last_action
                    if match and command==self.protocol.native.ROUND:
                        entry.update(turn=match.turn,chakra=match.energy)
                    self._log(entry)
