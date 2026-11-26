#!/usr/bin/env python3
"""Verify that the standalone bridge and the add-on copy are identical.

Prints counts only; never prints file contents or matched values.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDALONE = ROOT / "bridge" / "readonly_bridge.py"
ADDON = ROOT / "ha-addon" / "roborock_readonly_bridge" / "rootfs" / "app" / "readonly_bridge.py"


def main() -> int:
    if not STANDALONE.is_file() or not ADDON.is_file():
        print("bridge_sync=fail")
        print("missing_files=1")
        return 1
    same = STANDALONE.read_bytes() == ADDON.read_bytes()
    print(f"bridge_sync={'ok' if same else 'fail'}")
    print(f"files_compared=2")
    print(f"differences={0 if same else 1}")
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
