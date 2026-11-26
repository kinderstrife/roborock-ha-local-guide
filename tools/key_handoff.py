#!/usr/bin/env python3
"""Serve a local credential once over a mode-0600 Unix socket.

The credential is read from ROBOROCK_LOCAL_KEY or an interactive prompt. It is
never read from a file, printed, logged, or written to disk. The socket exists
only in the local filesystem and is unlinked after one successful handoff.

Usage:
    python3 tools/key_handoff.py --socket <SOCKET_PATH>
    python3 tools/key_handoff.py --self-test
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "bridge" / "readonly_bridge.py"
DEFAULT_SOCKET = os.path.join(tempfile.gettempdir(), "roborock-readonly-key.sock")


def load_bridge() -> object:
    """Import the bridge module without adding the repository to sys.path."""
    spec = importlib.util.spec_from_file_location("readonly_bridge_for_tool", BRIDGE)
    if spec is None or spec.loader is None:
        raise RuntimeError("bridge module unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def serve_once(socket_path: str, material: str, timeout: float) -> bool:
    """Serve one credential handoff; return True when a client connected."""
    delivered = asyncio.Event()
    path = Path(os.path.expanduser(socket_path))

    async def client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            writer.write(material.encode("utf-8"))
            await writer.drain()
            delivered.set()
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

    if path.exists():
        path.unlink()
    server = await asyncio.start_unix_server(client, path=str(path))
    os.chmod(path, 0o600)
    try:
        await asyncio.wait_for(delivered.wait(), timeout)
        served = True
    except TimeoutError:
        served = False
    finally:
        server.close()
        await server.wait_closed()
        if path.exists():
            path.unlink()
    return served


def self_test() -> int:
    bridge = load_bridge()
    checks: list[tuple[str, bool]] = []
    material = "synthetic-handoff-value"
    with tempfile.TemporaryDirectory(prefix="rr-key-handoff-test-") as temporary:
        socket_path = str(Path(temporary) / "handoff.sock")

        async def scenario() -> tuple[str, bool]:
            server_task = asyncio.create_task(serve_once(socket_path, material, 5.0))
            await asyncio.sleep(0.05)
            received = await bridge.read_credential_from_socket(socket_path, timeout=5.0)  # type: ignore[attr-defined]
            served = await server_task
            return received, served

        received, served = asyncio.run(scenario())
        checks.append(("handoff_received", received == material))
        checks.append(("server_completed", served))
        checks.append(("socket_removed", not Path(socket_path).exists()))

    for name, ok in checks:
        print(f"{name}={'ok' if ok else 'FAIL'}")
    print("values_printed=false")
    return 0 if all(ok for _, ok in checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="One-shot in-memory credential handoff")
    parser.add_argument("--self-test", action="store_true", help="offline synthetic handoff check")
    parser.add_argument("--socket", default=os.environ.get("ROBOROCK_KEY_SOCKET", DEFAULT_SOCKET))
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    material = os.environ.get("ROBOROCK_LOCAL_KEY") or getpass.getpass("Local credential ")
    if not material:
        print("missing local credential", file=sys.stderr)
        return 2

    served = asyncio.run(serve_once(args.socket, material, args.timeout))
    print(f"key_handoff_served={1 if served else 0}")
    print("values_printed=false")
    return 0 if served else 1


if __name__ == "__main__":
    raise SystemExit(main())
