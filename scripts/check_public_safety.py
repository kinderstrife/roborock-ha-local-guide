#!/usr/bin/env python3
"""Fail-closed public-safety scan for this repository.

Prints counts only. It never prints matched text, file contents, keys, tokens,
addresses, or identifiers.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
}

DENY_EXTENSIONS = {
    ".bin",
    ".pcap",
    ".pcapng",
    ".key",
    ".pem",
    ".crt",
    ".cer",
    ".csr",
    ".p12",
    ".pfx",
    ".log",
    ".jsonl",
    ".gz",
    ".zip",
    ".tar",
    ".conf",
}

# Patterns are deliberately generic. A match is a stop signal, not a verdict.
PATTERNS: dict[str, re.Pattern[str]] = {
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "email_address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "ipv4_address": re.compile(
        r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}"
        r"(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"
    ),
    "mac_address": re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"),
    "uuid": re.compile(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
    ),
    "long_hex": re.compile(r"\b[0-9a-fA-F]{24,}\b"),
    "long_base64ish": re.compile(r"\b[A-Za-z0-9+/]{32,}={0,2}\b"),
    "private_hostname": re.compile(
        r"\b(?:[A-Za-z0-9-]+\.)+(?:local|lan|internal|home(?!-assistant))\b",
        re.IGNORECASE,
    ),
    "named_api_host": re.compile(
        r"\bapi-[A-Za-z0-9-]+\.[A-Za-z0-9-]+\.[A-Za-z]{2,}\b", re.IGNORECASE
    ),
    "secret_assignment": re.compile(
        r"(?i)\b(?:key|token|secret|password|passwd|duid|device_id|email|host|url)"
        r"\s*[:=]\s*(?!<)[^\s,;]+"
    ),
}

ALLOW_VALUES = {
    "127.0.0.1",
    "0.0.0.0",
    "localhost",
    "example.com",
    "example.invalid",
    "home-assistant.io",
    "python-roborock.github.io",
    "contributors.home-assistant.io",
    "github.com",
    "raw.githubusercontent.com",
    "zerossl.com",
    "cloudflare.com",
}

ALLOW_PATTERNS = {
    "url": re.compile(r"^https?://"),
    "placeholder": re.compile(r"^<[^>]+>$"),
    "public_doc_path": re.compile(r"^(?:\./|\.\./|/)[A-Za-z0-9_./-]+$"),
    "api_wildcard": re.compile(r"^api-\*$", re.IGNORECASE),
    "public_home_assistant_docs": re.compile(
        r"^(?:www\.)?home-assistant(?:[./]|$)", re.IGNORECASE
    ),
}


def allowed(value: str) -> bool:
    stripped = value.strip().strip("\"'`.,;:()[]{}")
    if stripped in ALLOW_VALUES:
        return True
    if any(pattern.match(stripped) for pattern in ALLOW_PATTERNS.values()):
        return True
    return False


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return sorted(files)


def scan_text(text: str) -> set[str]:
    found: set[str] = set()
    for category, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            value = match.group(0)
            if allowed(value):
                continue
            found.add(category)
            break
    return found


def main() -> int:
    categories: Counter[str] = Counter()
    files_scanned = 0
    binary_skipped = 0

    for path in iter_files():
        if path.suffix.lower() in DENY_EXTENSIONS:
            categories["denied_file_type"] += 1
            continue

        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            binary_skipped += 1
            categories["binary_file"] += 1
            continue
        except OSError:
            categories["unreadable_file"] += 1
            continue

        files_scanned += 1
        for category in scan_text(text):
            categories[category] += 1

    issues = sum(categories.values())
    print(f"public_safety_check: {'pass' if issues == 0 else 'fail'}")
    print(f"files_scanned={files_scanned}")
    print(f"binary_files_skipped={binary_skipped}")
    print(f"issues={issues}")
    if categories:
        for category in sorted(categories):
            print(f"{category}={categories[category]}")
    print("matched_values_printed=false")
    return 0 if issues == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
