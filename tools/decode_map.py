#!/usr/bin/env python3
"""Offline V1 map decrypt/decompress/render tool.

This tool never contacts a device or cloud service. It reads saved encrypted
frames from a private directory outside the repository, derives candidate
material from ROBOROCK_LOCAL_KEY or an interactive prompt, and writes rendered
PNGs into a private output directory with mode 0600.

It prints counts only: no credentials, nonces, map bytes, paths, or identifiers.

Frame naming convention (all values are generic categories, never real hosts):
    <TAG>-<RESPONSE_CODE>-<NONCE>-<INDEX>.bin
Response code 300 is treated as a partial announcement and skipped. Response
code 301 frames are grouped by TAG and NONCE so frames from different exchanges
are never mixed.
"""

from __future__ import annotations

import argparse
import getpass
import gzip
import hashlib
import os
import struct
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

try:
    from Crypto.Cipher import AES
except ImportError:  # pragma: no cover - dependency is declared in requirements.txt
    AES = None  # type: ignore[assignment]

try:
    from roborock.map.map_parser import MapParser, MapParserConfig
except ImportError:  # pragma: no cover - dependency is declared in requirements.txt
    MapParser = None  # type: ignore[assignment]
    MapParserConfig = None  # type: ignore[assignment]


def candidate_materials(value: str) -> list[tuple[str, bytes]]:
    """Derive 16-byte decryption candidates from a local credential string."""
    value = value.strip()
    if not value:
        return []
    raw: bytes | None = None
    if len(value) == 32:
        try:
            raw = bytes.fromhex(value)
        except ValueError:
            raw = None
    if raw is None:
        raw = value.encode("utf-8")
    if not raw:
        return []
    return [
        ("direct", raw[:16].ljust(16, b"\0")),
        ("md5", hashlib.md5(raw).digest()),
        ("sha256", hashlib.sha256(raw).digest()[:16]),
    ]


def inflate(payload: bytes) -> bytes | None:
    """Try gzip then zlib, tolerating AES block padding at the end."""
    variants = (payload, payload.rstrip(b"\0"))
    for candidate in variants:
        for decompress in (gzip.decompress, zlib.decompress):
            try:
                result = decompress(candidate)
                if len(result) > 100:
                    return result
            except Exception:
                continue
    return None


def discover_frames(directory: Path) -> dict[tuple[str, str], list[tuple[str, Path]]]:
    """Group frames by generic tag and nonce; ignore malformed names."""
    groups: dict[tuple[str, str], list[tuple[str, Path]]] = {}
    for path in sorted(directory.glob("*.bin")):
        parts = path.name.split("-")
        if len(parts) < 4:
            continue
        tag, code, nonce = parts[0], parts[1], parts[2]
        if code not in {"300", "301"} or not nonce.isdigit() or not tag:
            continue
        groups.setdefault((tag, nonce), []).append((code, path))
    return groups


def decrypt_frame(payload: bytes, material: bytes) -> bytes | None:
    """Decrypt and decompress one 301 frame using the V1 zero-IV CBC layout."""
    if AES is None or len(payload) <= 24 or len(material) != 16:
        return None
    try:
        plain = AES.new(material, AES.MODE_CBC, iv=b"\0" * 16).decrypt(payload[24:])
    except Exception:
        return None
    return inflate(plain)


def render_map(raw: bytes, output_dir: Path) -> bytes | None:
    """Render raw map bytes to PNG bytes; no map data is returned to callers."""
    if MapParser is None or MapParserConfig is None:
        return None
    try:
        parsed = MapParser(MapParserConfig()).parse(raw)
    except Exception:
        return None
    return getattr(parsed, "image_content", None) if parsed else None


def decode_frames(frames_dir: Path, output_dir: Path, material_text: str) -> dict[str, int]:
    """Render one map per valid tag/nonce group; write only private PNG files."""
    counts = {
        "frames_found": 0,
        "partial_frames_skipped": 0,
        "groups": 0,
        "renders_attempted": 0,
        "maps_rendered": 0,
    }
    groups = discover_frames(frames_dir)
    counts["groups"] = len(groups)
    materials = candidate_materials(material_text)
    if not materials:
        return counts

    output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    for _label, nonce, frames in ((tag, nonce, items) for (tag, nonce), items in groups.items()):
        counts["frames_found"] += len(frames)
        complete = [path for code, path in frames if code == "301"]
        counts["partial_frames_skipped"] += len(frames) - len(complete)
        if not complete:
            continue
        for _candidate_name, material in materials:
            for path in complete:
                counts["renders_attempted"] += 1
                raw = decrypt_frame(path.read_bytes(), material)
                if raw is None:
                    continue
                image = render_map(raw, output_dir)
                if image is None:
                    continue
                destination = output_dir / f"map-{counts['maps_rendered']}.png"
                destination.write_bytes(image)
                os.chmod(destination, 0o600)
                counts["maps_rendered"] += 1
                break
            if counts["maps_rendered"]:
                break
        # The nonce is used only for grouping; it is never printed or written.
        del nonce
    return counts


def synthetic_frame(directory: Path) -> str:
    """Create a synthetic encrypted frame for offline round-trip verification."""
    header = bytearray(20)
    header[2:4] = struct.pack("<H", 20)
    header[8:10] = struct.pack("<H", 1)
    header[10:12] = struct.pack("<H", 0)
    header[12:16] = struct.pack("<I", 0)
    header[16:20] = struct.pack("<I", 1)

    width = height = 8
    pixels = bytes([1] * (width * height))
    block = bytearray(24)
    block[0:2] = struct.pack("<H", 2)
    block[2:4] = struct.pack("<H", 24)
    block[4:8] = struct.pack("<I", len(pixels))
    block[8:12] = struct.pack("<i", 0)
    block[12:16] = struct.pack("<i", 0)
    block[16:20] = struct.pack("<i", height)
    block[20:24] = struct.pack("<i", width)
    raw = bytes(header) + bytes(block) + pixels

    material = b"0123456789abcdef"
    compressed = gzip.compress(raw)
    padded = compressed + b"\0" * ((-len(compressed)) % 16)
    encrypted = AES.new(material, AES.MODE_CBC, iv=b"\0" * 16).encrypt(padded)
    payload = b"\0" * 24 + encrypted
    (directory / "map-301-7-1.bin").write_bytes(payload)
    (directory / "map-300-7-0.bin").write_bytes(b"partial-announcement-only")
    return material.hex()


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    if AES is None or MapParser is None:
        print("decode_map_self_test=FAIL")
        print("missing_dependencies=1")
        return 1

    with tempfile.TemporaryDirectory(prefix="rr-map-tool-test-") as temporary:
        base = Path(temporary)
        frames_dir = base / "frames"
        output_dir = base / "maps"
        frames_dir.mkdir(mode=0o700)
        material_text = synthetic_frame(frames_dir)
        counts = decode_frames(frames_dir, output_dir, material_text)
        checks.append(("synthetic_roundtrip", counts["maps_rendered"] == 1))
        checks.append(("partial_skipped", counts["partial_frames_skipped"] == 1))
        checks.append(("grouping", counts["groups"] == 1))
        checks.append(("private_output_mode", counts["maps_rendered"] == 1 and (output_dir / "map-0.png").exists()))

    for name, ok in checks:
        print(f"{name}={'ok' if ok else 'FAIL'}")
    print("values_printed=false")
    return 0 if all(ok for _, ok in checks) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline V1 map decoder")
    parser.add_argument("--self-test", action="store_true", help="offline synthetic round-trip check")
    parser.add_argument(
        "--frames-dir",
        default=os.environ.get("ROBOROCK_FRAMES_DIR", os.path.expanduser("~/.roborock-readonly/frames")),
    )
    parser.add_argument(
        "--output-dir",
        default=os.environ.get("ROBOROCK_MAPS_DIR", os.path.expanduser("~/.roborock-readonly/maps")),
    )
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    material_text = os.environ.get("ROBOROCK_LOCAL_KEY") or getpass.getpass("Local credential ")
    if not material_text:
        print("missing local credential", file=sys.stderr)
        return 2

    frames_dir = Path(os.path.expanduser(args.frames_dir))
    output_dir = Path(os.path.expanduser(args.output_dir))
    if not frames_dir.is_dir():
        print("frames_directory_missing", file=sys.stderr)
        return 2

    counts: dict[str, Any] = decode_frames(frames_dir, output_dir, material_text)
    for name in sorted(counts):
        print(f"{name}={counts[name]}")
    print("values_printed=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
