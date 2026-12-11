#!/usr/bin/env python3
"""Diagnostico local do endpoint DevTools do CEF/Chromium.

Nao captura dados do jogo. Apenas identifica listeners locais e targets DevTools.
"""
from __future__ import annotations

import argparse
import json
import socket
import urllib.request
from typing import Any


def _is_loopback_target(value: Any) -> bool:
    if not isinstance(value, dict) or value.get("type") != "page":
        return False
    ws = str(value.get("webSocketDebuggerUrl") or "")
    return ws.startswith("ws://127.0.0.1:") or ws.startswith("ws://localhost:") or ws.startswith("ws://[::1]:")


def _tcp_open(port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def inspect_port(port: int, timeout: float = 1.0) -> tuple[str, list[dict[str, Any]]]:
    if not _tcp_open(port):
        return "TCP fechado", []
    errors: list[str] = []
    for route in ("/json/list", "/json/version", "/json"):
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{route}",
            headers={"Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read(1_000_000).decode("utf-8", "replace"))
            if isinstance(payload, list):
                targets = [item for item in payload if _is_loopback_target(item)]
                if targets:
                    return "DevTools disponivel", targets
            elif isinstance(payload, dict) and _is_loopback_target({"type": "page", **payload}):
                return "DevTools disponivel", [{"type": "page", **payload}]
        except Exception as exc:
            errors.append(f"{route}: {type(exc).__name__}: {str(exc)[:100]}")
    return "TCP aberta, HTTP DevTools sem resposta/alvo: " + "; ".join(errors[-3:]), []


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica portas DevTools locais do Naruto Online.")
    parser.add_argument("--port", type=int, default=9222)
    parser.add_argument("--first", type=int, default=9222)
    parser.add_argument("--last", type=int, default=9232)
    args = parser.parse_args()
    if not (1 <= args.port <= 65535 and 1 <= args.first <= args.last <= 65535):
        parser.error("Informe portas validas.")
    ports = [args.port] + [p for p in range(args.first, args.last + 1) if p != args.port]
    found = False
    for port in ports:
        status, targets = inspect_port(port)
        if status != "TCP fechado":
            print(f"[{port}] {status}")
        for target in targets:
            print(f"  titulo: {str(target.get('title') or '')[:120]}")
            print(f"  url: {str(target.get('url') or '')[:180]}")
            found = True
    if not found:
        print(f"Nenhum endpoint DevTools encontrado em 127.0.0.1:{args.first}-{args.last}.")
        print("Inicie o cliente pelo Better Naruto Online com todas as instancias anteriores fechadas.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
