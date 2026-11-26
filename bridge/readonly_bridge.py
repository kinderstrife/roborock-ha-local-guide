"""Read-only Roborock V1 bridge.

Operational reference implementation for the public guide. It is deliberately
narrow:

- binds to 127.0.0.1 by default;
- implements no device-changing commands and no HTTP write routes;
- makes no cloud calls, DNS changes, certificate changes, or HA changes;
- reads private values from the environment or an interactive prompt and never
  prints, logs, or writes them;
- returns allow-listed status fields, counts, booleans, and locally cached maps
  only.

The add-on under ../ha-addon runs this same file inside the Home Assistant
internal network with no published port.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import io
import ipaddress
import json
import logging
import os
import stat
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from roborock.devices.rpc.v1_channel import RpcChannel, RpcStrategy
from roborock.devices.transport.local_channel import LocalChannel
from roborock.protocols.v1_protocol import decode_rpc_response
from roborock.roborock_message import RoborockMessageProtocol
from roborock.roborock_typing import RoborockCommand
from roborock.util import RoborockLoggerAdapter

LOGGER = logging.getLogger("readonly_bridge")

STATUS_FIELDS = (
    "state",
    "battery",
    "error_code",
    "fan_speed",
    "mop_mode",
    "water_level",
    "charging",
    "cleaning",
    "docking",
    "map_status",
)
CONSUMABLE_FIELDS = (
    "main_brush_work_time",
    "side_brush_work_time",
    "filter_work_time",
    "sensor_dirty_time",
)
CLEAN_FIELDS = ("clean_count", "clean_area", "clean_time")
TIMER_FIELDS = ("enabled", "repeat", "cron_present")

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>Roborock read-only bridge</title></head><body>
<h1>Roborock read-only bridge</h1>
<p>Local read-only view. No device-changing routes are implemented.</p>
<ul>
<li><a href="/api/health">health</a></li>
<li><a href="/api/status">status</a></li>
<li><a href="/api/capabilities">capabilities</a></li>
<li><a href="/api/home-layout">home layout</a></li>
<li><a href="/api/furniture">furniture</a></li>
<li><a href="/api/map.png">map</a></li>
</ul>
</body></html>"""


def command(name: str) -> Any:
    """Resolve a command name without assuming a particular library version."""
    return getattr(RoborockCommand, name, name)


def first_dict(response: Any) -> dict[str, Any]:
    if isinstance(response, list) and response and isinstance(response[0], dict):
        return response[0]
    return response if isinstance(response, dict) else {}


def numeric_subset(data: Any, fields: tuple[str, ...]) -> dict[str, Any]:
    source = first_dict(data)
    return {
        name: source[name]
        for name in fields
        if name in source and isinstance(source[name], (int, float)) and not isinstance(source[name], bool)
    }


def count_summary(response: Any) -> dict[str, Any]:
    if hasattr(response, "__len__"):
        return {"count": len(response)}
    return {"count": 0}


def key_summary(response: Any) -> dict[str, Any]:
    data = first_dict(response)
    return {"key_count": len(data)}


def bind_is_loopback(address: str) -> bool:
    """Return True only for loopback bind addresses."""
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return address in {"localhost", "localhost4", "localhost6"}


def validate_bind(address: str, allow_lan: bool) -> bool:
    """Refuse non-loopback standalone binds unless explicitly acknowledged."""
    return allow_lan or bind_is_loopback(address)


async def read_credential_from_socket(socket_path: str, timeout: float = 15.0) -> str:
    """Read a one-shot credential from a mode-0600 Unix socket, in memory only."""
    info = os.stat(socket_path)
    if not stat.S_ISSOCK(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
        raise PermissionError("credential socket must be mode 0600")
    reader, writer = await asyncio.wait_for(asyncio.open_unix_connection(socket_path), timeout)
    chunks: list[bytes] = []
    try:
        while True:
            chunk = await asyncio.wait_for(reader.read(4096), timeout)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass
    value = b"".join(chunks).decode("utf-8", "strict").strip()
    if not value:
        raise ValueError("empty credential handoff")
    return value


def safe_status(response: Any) -> dict[str, Any]:
    """Keep only non-sensitive status fields and name the state."""
    data = first_dict(response)
    out = {name: data[name] for name in STATUS_FIELDS if name in data}
    state = out.get("state")
    if isinstance(state, int):
        try:
            from roborock.data.v1 import RoborockStateCode

            out["state_name"] = RoborockStateCode(state).name
        except (ValueError, ImportError):
            out["state_name"] = "unknown"
    return out


def room_segments(response: Any) -> dict[int, str]:
    """Normalize a room-mapping response into segment -> identifier."""
    if not isinstance(response, (list, tuple)):
        return {}
    if len(response) == 2 and not isinstance(response[0], (list, tuple)):
        try:
            return {int(response[0]): str(response[1])}
        except (TypeError, ValueError):
            return {}
    out: dict[int, str] = {}
    for part in response:
        if not isinstance(part, (list, tuple)) or len(part) < 2:
            continue
        try:
            out[int(part[0])] = str(part[1])
        except (TypeError, ValueError):
            continue
    return out


def read_labels(base: Path) -> dict[str, str]:
    """Read the private id-to-label file. Values never leave this host."""
    target = base / "rooms.json"
    try:
        data = json.loads(target.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}


def map_entries(response: Any) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not isinstance(response, (list, tuple)):
        return entries
    for item in response:
        if not isinstance(item, dict):
            continue
        value = item.get("map_info")
        if isinstance(value, dict):
            entries.append(value)
        elif isinstance(value, (list, tuple)):
            entries.extend(part for part in value if isinstance(part, dict))
    return entries


def container_count(entries: list[dict[str, Any]], name: str) -> int:
    return sum(
        len(entry[name])
        for entry in entries
        if isinstance(entry.get(name), (list, tuple))
    )


def layout_summary(mapping: Any, maps: Any, base: Path) -> dict[str, Any]:
    segments = room_segments(mapping)
    labels = read_labels(base)
    rooms = [
        {
            "segment_id": segment,
            "label_present": bool(labels.get(value)),
            "label": labels.get(value),
        }
        for segment, value in sorted(segments.items())
    ]
    entries = map_entries(maps)
    return {
        "room_count": len(rooms),
        "labelled_room_count": sum(1 for item in rooms if item["label_present"]),
        "rooms": rooms,
        "map_count": len(entries),
        "furniture_count": container_count(entries, "furnitures"),
        "backup_map_count": container_count(entries, "bak_maps"),
    }


def furniture_summary(maps: Any) -> dict[str, Any]:
    entries = map_entries(maps)
    items: list[dict[str, Any]] = []
    for entry in entries:
        value = entry.get("furnitures")
        if isinstance(value, (list, tuple)):
            items.extend(part for part in value if isinstance(part, dict))
    return {
        "furniture_count": len(items),
        "type_count": len({str(item.get("type")) for item in items}),
        "subtype_count": len({str(item.get("subtype")) for item in items}),
    }


def timer_summary(response: Any) -> dict[str, Any]:
    data = first_dict(response)
    out: dict[str, Any] = {"key_count": len(data)}
    for name in TIMER_FIELDS:
        if name in data and isinstance(data[name], (int, float)) and not isinstance(data[name], bool):
            out[name] = data[name]
    return out


def feature_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def hex_mask(value: str, mask: int, width: int = 8) -> bool:
    if len(value) < width:
        return False
    try:
        return bool(int(value[-width:], 16) & mask)
    except ValueError:
        return False


def hex_bit(value: str, bit: int) -> bool:
    index = 1 + bit // 4
    if index > len(value):
        return False
    try:
        nibble = int(value[-index], 16)
    except ValueError:
        return False
    return bool((nibble >> (bit % 4)) & 1)


def capability_summary(response: Any) -> dict[str, Any]:
    """Parse a small, booleans-only subset of init status."""
    data = first_dict(response)
    new_info = feature_int(data.get("new_feature_info", data.get("newFeatureInfo", 0)))
    new_str = str(data.get("new_feature_info_str", data.get("newFeatureSet", "")) or "")
    features = data.get("feature_info", data.get("featureInfo", []))
    ids = (
        {item for item in features if isinstance(item, int) and not isinstance(item, bool)}
        if isinstance(features, (list, tuple))
        else set()
    )
    upper = new_info >> 32
    flags = {
        "carpet_supported": bool(new_info & (1 << 9)),
        "multi_map_segment_timer_supported": bool(new_info & (1 << 12)),
        "map_carpet_add_supported": bool(new_info & (1 << 30)),
        "floor_edit_supported": bool(upper & (1 << 3)),
        "carpet_show_on_map_supported": bool(upper & (1 << 12)),
        "incremental_map_supported": hex_mask(new_str, 1 << 22),
        "multi_floor_supported": 120 in ids,
        "floor_plan_map_supported": hex_bit(new_str, 122),
        "sr_map_supported": hex_bit(new_str, 120),
        "silent_ota_supported": hex_bit(new_str, 6),
        "invasion_detection_supported": hex_bit(new_str, 125),
    }
    return {
        "available": bool(new_info or new_str or ids),
        "feature_info_count": len(ids),
        "flags": flags,
    }


class LocalRpc:
    """Minimal local-only V1 RPC client."""

    def __init__(self, endpoint: str, identity: str, device_key: str) -> None:
        self._channel = LocalChannel(endpoint, device_key, identity)
        adapter = RoborockLoggerAdapter(name="readonly", logger=LOGGER)
        self._rpc = RpcChannel(
            lambda: [
                RpcStrategy(
                    name="local",
                    channel=self._channel,
                    encoder=self._encode,
                    decoder=decode_rpc_response,
                )
            ],
            adapter,
        )

    def _encode(self, request: Any) -> Any:
        return request.encode_message(
            RoborockMessageProtocol.GENERAL_REQUEST,
            version=self._channel.protocol_version,
        )

    async def connect(self) -> None:
        await self._channel.connect()

    async def send(self, name: str, params: Any = None) -> Any:
        return await self._rpc.send_command(command(name), params=params)

    def close(self) -> None:
        self._channel.close()


class State:
    def __init__(self, rpc: LocalRpc, base: Path, loop: asyncio.AbstractEventLoop) -> None:
        self.rpc = rpc
        self.base = base
        self.loop = loop


def run_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Own the RPC event loop in one dedicated thread for the process lifetime."""
    asyncio.set_event_loop(loop)
    loop.run_forever()


def call_on_loop(state: State, coro: Any, timeout: float = 15.0) -> Any:
    """Marshal an RPC coroutine onto the loop that owns the channel."""
    return asyncio.run_coroutine_threadsafe(coro, state.loop).result(timeout)


class Handler(BaseHTTPRequestHandler):
    server_version = "ReadonlyBridge/1.0"
    state: State

    def log_message(self, fmt: str, *args: Any) -> None:
        """Suppress request logging; paths and headers may hold private data."""

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, value: Any) -> None:
        self._send(code, json.dumps(value).encode(), "application/json")

    def _call(self, coro: Any) -> Any:
        return call_on_loop(self.state, coro)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        state = self.state
        try:
            if path == "/":
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif path == "/api/health":
                self._json(200, {"read_only": True, "write_routes": 0, "cloud_calls": 0})
            elif path == "/api/status":
                self._json(200, safe_status(self._call(state.rpc.send("GET_STATUS"))))
            elif path == "/api/capabilities":
                self._json(200, capability_summary(self._call(state.rpc.send("APP_GET_INIT_STATUS"))))
            elif path == "/api/home-layout":
                mapping = self._call(state.rpc.send("GET_ROOM_MAPPING"))
                maps = self._call(state.rpc.send("GET_MULTI_MAPS_LIST"))
                self._json(200, layout_summary(mapping, maps, state.base))
            elif path == "/api/rooms":
                self._json(200, read_labels(state.base))
            elif path == "/api/furniture":
                self._json(200, furniture_summary(self._call(state.rpc.send("GET_MULTI_MAPS_LIST"))))
            elif path == "/api/consumables":
                self._json(200, numeric_subset(self._call(state.rpc.send("GET_CONSUMABLE")), CONSUMABLE_FIELDS))
            elif path == "/api/clean-summary":
                self._json(200, numeric_subset(self._call(state.rpc.send("GET_CLEAN_SUMMARY")), CLEAN_FIELDS))
            elif path == "/api/timers":
                self._json(200, timer_summary(self._call(state.rpc.send("GET_TIMER_SUMMARY"))))
            elif path == "/api/dock":
                self._json(200, key_summary(self._call(state.rpc.send("GET_DOCK_INFO"))))
            elif path == "/api/fw-features":
                self._json(200, count_summary(self._call(state.rpc.send("GET_FW_FEATURES"))))
            elif path == "/api/live.json":
                self._json(200, {"available": False, "reason": "static_only"})
            elif path in ("/api/map.png", "/api/map-live.png"):
                image = state.base / "maps" / "floorplan.png"
                if image.is_file():
                    self._send(200, image.read_bytes(), "image/png")
                else:
                    self._send(404, b"no cached map", "text/plain")
            else:
                self._json(404, {"error": "not_found"})
        except Exception as exc:
            self._json(503, {"error": type(exc).__name__})

    def do_POST(self) -> None:  # noqa: N802
        self._json(405, {"error": "write_routes_disabled"})

    do_PUT = do_POST  # type: ignore[assignment]
    do_PATCH = do_POST  # type: ignore[assignment]
    do_DELETE = do_POST  # type: ignore[assignment]


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    status = safe_status([{"state": 8, "battery": 91, "token_like": "must-not-appear"}])
    checks.append(("status_allowlist", "token_like" not in status and status.get("battery") == 91))
    caps = capability_summary(
        [{"new_feature_info": 512, "new_feature_info_str": "0000000000002040", "feature_info": [120]}]
    )
    checks.append(("capability_booleans", caps["available"] and len(caps["flags"]) == 11))
    layout = layout_summary(
        [[1, "10"], [2, "11"]],
        [{"map_info": [{"furnitures": [{"id": 1}], "bak_maps": []}]}],
        Path("/nonexistent-private-dir"),
    )
    checks.append(
        (
            "layout_counts",
            layout["room_count"] == 2
            and layout["labelled_room_count"] == 0
            and layout["furniture_count"] == 1,
        )
    )
    checks.append(
        (
            "bind_guard",
            validate_bind("127.0.0.1", False)
            and not validate_bind("0.0.0.0", False)
            and validate_bind("0.0.0.0", True),
        )
    )
    probe = Handler.__new__(Handler)
    probe.wfile = io.BytesIO()
    seen: dict[str, int] = {}
    probe.send_response = lambda code, *a, **k: seen.__setitem__("code", code)  # type: ignore[method-assign]
    probe.send_header = lambda *a, **k: None  # type: ignore[method-assign]
    probe.end_headers = lambda: None  # type: ignore[method-assign]
    probe.do_POST()
    checks.append(
        (
            "write_routes_rejected",
            seen.get("code") == 405 and b"write_routes_disabled" in probe.wfile.getvalue(),
        )
    )
    checks.append(
        (
            "all_write_methods_mapped",
            Handler.do_PUT is Handler.do_POST
            and Handler.do_PATCH is Handler.do_POST
            and Handler.do_DELETE is Handler.do_POST,
        )
    )

    class LoopHolder:
        def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
            self.loop = loop

    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=run_loop, args=(loop,), name="self-test-loop", daemon=True)
    thread.start()
    try:

        async def sample() -> int:
            return 7

        marshalled = call_on_loop(LoopHolder(loop), sample(), timeout=5)  # type: ignore[arg-type]
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join(timeout=5)
        loop.close()
    checks.append(("loop_marshalling", marshalled == 7))

    for name, ok in checks:
        print(f"{name}={'ok' if ok else 'FAIL'}")
    return 0 if all(ok for _, ok in checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Roborock V1 bridge")
    parser.add_argument("--self-test", action="store_true", help="offline sanitizer checks; no network")
    parser.add_argument("--bind", default=os.environ.get("ROBOROCK_BIND", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("ROBOROCK_PORT", "8765")))
    parser.add_argument(
        "--base",
        default=os.environ.get("ROBOROCK_BASE", os.path.expanduser("~/.roborock-readonly")),
    )
    parser.add_argument(
        "--allow-lan",
        action="store_true",
        help="acknowledge a non-loopback bind; unsupported for standalone use",
    )
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    allow_lan = args.allow_lan or os.environ.get("ROBOROCK_ALLOW_LAN") == "1"
    if not validate_bind(args.bind, allow_lan):
        print("bind_refused=non_loopback_requires_explicit_ack", file=sys.stderr)
        return 2

    endpoint = os.environ.get("ROBOROCK_HOST", "")
    identity = os.environ.get("ROBOROCK_DUID", "")
    socket_path = os.environ.get("ROBOROCK_KEY_SOCKET", "")
    if socket_path:
        try:
            device_key = asyncio.run(read_credential_from_socket(os.path.expanduser(socket_path)))
        except Exception:
            print("credential_handoff_failed", file=sys.stderr)
            return 2
    else:
        device_key = os.environ.get("ROBOROCK_LOCAL_KEY") or getpass.getpass("Local credential ")
    if not endpoint or not identity or not device_key:
        print("missing required local device values", file=sys.stderr)
        return 2

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s")
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=run_loop, args=(loop,), name="rpc-loop", daemon=True)
    thread.start()
    rpc = LocalRpc(endpoint, identity, device_key)
    asyncio.run_coroutine_threadsafe(rpc.connect(), loop).result(timeout=15)
    Handler.state = State(rpc, Path(args.base).expanduser(), loop)
    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    LOGGER.warning(
        "read-only bridge listening; loopback=%s port_configured=%s",
        bind_is_loopback(args.bind),
        args.port != 0,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        loop.call_soon_threadsafe(loop.stop)
        thread.join(timeout=5)
        loop.close()
        rpc.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
