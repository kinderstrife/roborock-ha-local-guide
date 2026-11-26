# Compatibility matrix

This page records only what has been verified offline or packaged in this
repository. It deliberately contains no device identities, private model
serials, firmware build numbers, network addresses, or room names.

## Software

| Component | Pinned version | Status | Notes |
| --- | --- | --- | --- |
| `python-roborock` | `7.37.0` | Verified offline | Bridge self-test and map round-trip pass with this release. |
| `pycryptodome` | `3.23.0` | Verified offline | Used only by `tools/decode_map.py`. |
| Python | `3.13` | Verified offline | CI runs self-tests on this version. |
| Home Assistant OS add-on | aarch64 only | Packaged, not installed | No port, ingress, or API privilege. Install/start requires operator approval. |
| x86/x86_64 add-on | Not packaged | Unsupported | Use the standalone form on loopback instead. |

## Device coverage

| Item | Value |
| --- | --- |
| Device model | `<DEVICE_MODEL>` |
| Firmware version | `<FIRMWARE_VERSION>` |
| Verification status | Unverified in this public repo |

The placeholders above are intentional. Private field results are not published.
To add a row, report only generic model family, a sanitized version label, and
which offline checks passed. Never include a serial, identity, key, address, or
captured payload.

## Feature status

| Feature | Status |
| --- | --- |
| Read-only status/capability/room endpoints | Shipped |
| Cached map PNG | Shipped |
| Dynamic map overlay | Design document only |
| Device-changing commands | Not implemented |
| Offline V1 decrypt/decompress/render | Shipped in `tools/decode_map.py` |
| In-memory credential handoff | Shipped in `tools/key_handoff.py` |
| Full local-server cutover | Manual runbook only; not executed by this repo |
