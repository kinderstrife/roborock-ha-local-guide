# Contributor guidance for coding agents

This repository is a sanitized architecture and safety guide with a small,
auditable read-only bridge implementation and installer. It never contains
operational credentials or private identifiers.

## Scope

- Documentation, review snippets, the read-only bridge under `bridge/` and
  `ha-addon/`, and the offline tools under `tools/`.
- No device keys, cloud tokens, verification codes, account emails, device IDs,
  serials, IP addresses, MAC addresses, room labels, map images, map bytes,
  packet captures, or logs.
- No private workspace paths or private project names.

## Read-only default

- Do not start, stop, pause, schedule, dock, or otherwise command a vacuum as
  part of repository work.
- Do not change DNS, certificates, router configuration, Home Assistant entries,
  or device onboarding.
- Do not execute routines, trigger OTA, download plugins, switch maps, or run map
  editing commands.
- Treat Home Assistant as the single owner of automation state and device state.

## Safety stop conditions

Stop and ask rather than working around:

- certificate verification failure, pinning, bad certificate, or unknown CA;
- TLS bypass or proxy-avoidance behavior;
- remote-view or camera activation;
- spatial upload or map-content upload;
- an unexpected vendor endpoint during a read-only check.

Generic QUIC/TLS counter noise can be ignored. Privacy-relevant signals are hard
stops.

## Documentation rules

- Use placeholders such as `<DEVICE_ID>`, `<FQDN>`, and `<SECRET>`.
- Link only to public upstream or official documentation.
- Describing decryption is fine; publishing captured frames, keys, decrypted
  payloads, or rendered private maps is not.
- Keep map decryption, decoding, and rendering as local/private operations.
- Prefer counts, fixed reason strings, and booleans over raw values.

## Code rules

- The bridge must remain read-only: no write routes and no device-changing RPCs.
- Keep the standalone bind default at loopback; add-on ports are never published
  to the LAN.
- Never read credentials from files in this repository. Environment variables,
  an interactive prompt, or the mode-`0600` handoff socket only; never print or
  log their values.
- Keep `bridge/readonly_bridge.py` and the add-on copy identical; run the sync
  check after any bridge edit.
- Offline tools must never capture traffic, print private values, or write maps
  or credentials into this repository.
- Do not install, build, start, or configure the add-on on a real system without
  separate explicit operator approval.

## Verification before publishing

Run all of these and report counts only:

```sh
python3 scripts/check_public_safety.py
python3 scripts/check_bridge_sync.py
python3 bridge/readonly_bridge.py --self-test
python3 tools/decode_map.py --self-test
python3 tools/key_handoff.py --self-test
python3 tools/mitm_addon.py --self-test
git diff --check
git status --short
```

Do not print matched secret-like text. If the safety scanner fails, fix the
documentation and rerun it. Do not commit or push until the scan passes and the
operator has approved publication.
