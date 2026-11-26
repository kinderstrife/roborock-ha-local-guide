# Privacy and secret handling

## Never put these in a shareable repository

- Device key / local key.
- RRiot `k` or other map-security material.
- Cloud tokens, verification codes, Home Assistant tokens, API keys.
- Device IDs, serials, IP addresses, MAC addresses, real hostnames.
- Account emails or human names.
- Room names or labels.
- Map images, map bytes, packet captures, decrypted protocol payloads.
- Logs that contain any of the above.
- Private project names or internal directory names.

Use placeholders such as `<DEVICE_ID>`, `<FQDN>`, `<SECRET>`, and
`<PRIVATE_DIR>` in documentation.

## Secret storage pattern

A safe pattern is:

1. Keep a local secret file **outside** the repository and gitignored.
2. Load only known variable names into memory at process startup.
3. Never print secret values to stdout/stderr or logs.
4. Prefer an in-memory handoff from a capture process over writing a freshly
   captured key anywhere.
5. Set restrictive file permissions on any local secret file (for example
   mode `600`).

Example placeholder file:

```dotenv
# Public-safe template only. Never commit real values.
ROBOROCK_LOCAL_KEY=<DEVICE_KEY>
ROBOROCK_HOST=<DEVICE_LAN_ADDRESS>
ROBOROCK_DUID=<DEVICE_ID>
ROBOROCK_MAP_KEY=<MAP_SECURITY_KEY_OPTIONAL>
HA_URL=<HA_BASE_URL>
HA_TOKEN=<HA_TOKEN>
```

## In-memory handoff

A capture proxy can observe the device key in decrypted app traffic. Instead of
writing it to disk, it can expose it briefly over a localhost-only Unix socket:

- socket mode `600`;
- bound to loopback filesystem only;
- served once, then closed;
- consumed by the bridge process with a timeout;
- no value printed or logged.

This avoids an intermediate file and avoids asking a human to paste a key into
chat.

The same pattern can hold a short-lived authenticated cloud-client state in
memory behind a mode `600` local socket. Use a strict read-only allowlist, never
persist the token or verification code, and treat app-side logout or revocation
as the end of that session.

## What may be shared safely

- Public upstream repository links.
- Generic command names and RPC method names.
- Counts and fixed reason strings such as `stale_base_map`.
- Diagram boxes like “vacuum”, “HA”, “local server” with no real identifiers.

## Dummy-data examples

The `examples/` directory contains schema-only templates for the private files
used in a read-only flow. They use placeholders exclusively and are safe to
share:

- [Room label map](../examples/rooms.example.json) — the flat id-to-label shape
  used by the bridge, with no real labels or identifiers.
- [Read-only RPC inventory](../examples/device-inventory.example.json) — command
  names, response types, key names, and counts, with no raw values.
- [Redacted cloud report](../examples/cloud-report.example.json) — counts,
  statuses, and summary objects, with no account or device data.

Each file carries a `_template_notice` explaining that it is a template. Copy a
file outside the repository, replace every placeholder with private values, and
give the resulting file restrictive permissions. Never copy the populated file
back into a shareable tree. Publishing a filled-in example is treated the same
as publishing the real artifact.

## Publishing checklist

See [CONTRIBUTING.md](../CONTRIBUTING.md). Run the included safety scanner and
confirm the repository has no remote configured until publication is intended.
