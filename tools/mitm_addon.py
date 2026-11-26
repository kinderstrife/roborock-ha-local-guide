#!/usr/bin/env python3
"""Sanitized mitmproxy add-on: counters only, no captures and no values.

Load this file into an operator-managed mitmproxy instance. It never writes
files, never prints request or response bodies, and never extracts credentials.
It only increments in-memory counters for generic event categories and reports
counts at shutdown.

TLS trust is not modified here. A certificate/pinning failure remains a hard
operator stop signal; this add-on does not bypass or patch it.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
from collections import Counter

SAFE_METHODS = frozenset(
    {
        "get_prop",
        "get_status",
        "get_consumables",
        "get_room_mapping",
        "get_multi_maps_list",
        "get_dynamic_map_diff",
        "get_dynamic_data",
    }
)
WRITE_HINTS = ("start", "stop", "pause", "resume", "dock", "clean", "schedule", "routine", "config", "set_")


class Addon:
    """Count generic read-only traffic categories without retaining payloads."""

    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()

    def request(self, flow: object) -> None:
        self.counts["requests"] += 1
        content = getattr(getattr(flow, "request", None), "content", b"")
        try:
            document = json.loads(content.decode("utf-8", "strict"))
        except Exception:
            return
        if not isinstance(document, dict):
            return
        name = document.get("method") or document.get("cmd")
        if not isinstance(name, str):
            return
        if name in SAFE_METHODS:
            self.counts["rpc_reads"] += 1
        elif any(hint in name.lower() for hint in WRITE_HINTS):
            self.counts["write_attempts"] += 1

    def response(self, flow: object) -> None:
        self.counts["responses"] += 1

    def error(self, flow: object) -> None:
        self.counts["transport_errors"] += 1

    def tls_error(self, event: object) -> None:
        self.counts["tls_errors"] += 1

    def done(self) -> None:
        for name in sorted(self.counts):
            print(f"{name}={self.counts[name]}")
        print("values_printed=false")


addons = [Addon()]


class _Request:
    def __init__(self, content: bytes) -> None:
        self.content = content


class _Flow:
    def __init__(self, content: bytes) -> None:
        self.request = _Request(content)


def self_test() -> int:
    marker = "synthetic-private-marker"
    read_flow = _Flow(json.dumps({"method": "get_prop", "params": [marker]}).encode())
    write_flow = _Flow(json.dumps({"method": "set_probe", "params": [marker]}).encode())
    addon = Addon()
    addon.request(read_flow)
    addon.request(write_flow)
    addon.response(read_flow)
    addon.error(read_flow)
    addon.tls_error(read_flow)

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        addon.done()
    output = buffer.getvalue()

    checks = [
        ("rpc_read_counted", addon.counts["rpc_reads"] == 1),
        ("write_attempt_counted", addon.counts["write_attempts"] == 1),
        ("generic_counts", addon.counts["requests"] == 2 and addon.counts["responses"] == 1),
        ("error_counts", addon.counts["transport_errors"] == 1 and addon.counts["tls_errors"] == 1),
        ("no_values_printed", marker not in output and "values_printed=false" in output),
    ]
    for name, ok in checks:
        print(f"{name}={'ok' if ok else 'FAIL'}")
    return 0 if all(ok for _, ok in checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Sanitized mitmproxy counter add-on")
    parser.add_argument("--self-test", action="store_true", help="offline counter check")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    print("load_this_file_with_mitmdump=1")
    print("values_printed=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
