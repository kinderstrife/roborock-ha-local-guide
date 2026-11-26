# Sanitized runbooks

These are read-first procedures. Anything that moves the vacuum, changes a
schedule, changes network configuration, or repoints Home Assistant requires
explicit approval.

## Non-negotiable safety gates

- The bridge implements no device commands and no command route.
- All mutating HTTP methods return `405`; health reports `write_routes=0`.
- No cleaning, docking, spot-clean, pause, resume, or routine trigger appears in
  automated tests.
- No DNS, certificate, onboarding, router, or HA config change is made during a
  status check.
- TLS pinning or proxy bypass means **stop**, not workaround.

## Runbook A — Refresh a static base map

Use when the overlay reports `stale_base_map`.

1. Start the read-only capture proxy.
2. On the phone, enable the local tunnel, force-quit and reopen the official
   app, and open the vacuum map view for about a minute.
3. Stop the proxy and read only the redacted counters:
   `mqtt_map_response`, `map_frame_decoded`, `map_image_rendered`.
4. Decode saved encrypted map frames offline and render PNGs locally.
5. Restart the loopback bridge and request `/api/live.json`.
6. Expected shipped result: `available=false`, `reason=static_only`. The
   dynamic merge model in [dynamic overlay](05-dynamic-overlay.md) is a design
   document and is not implemented in this repo.
7. Keep all map bytes and images private. Never attach them to a review.

## Runbook B — Hand off a device key without writing it

Use when a capture proxy is running and the bridge needs a key.

1. The proxy captures the key in memory from decrypted app traffic.
2. It exposes it once over a `0600` Unix socket on the loopback filesystem.
3. The bridge starts with a key-from-proxy option and a short timeout.
4. The socket closes after one successful read.
5. No value is printed to stdout, stderr, logs, or files.

If the handoff fails, stop and use an approved local secret store; never paste
the key into chat or documentation.

## Runbook C — Inspect status safely

1. Start the shipped bridge; there is no command flag.
2. Request `/api/health`, `/api/status`, and `/api/rooms` from loopback only.
3. Confirm health reports `write_routes=0`.
4. Use only allow-listed status fields.
5. Stop the bridge; no device state has changed.

## Runbook D — Stage a full local server

1. Confirm HA backup exists.
2. Choose one short `api-*` FQDN on an owned domain.
3. Add LAN-only DNS; verify from both LAN and IoT clients.
4. Issue a DNS-01 certificate; keep the key private.
5. Install the server on an always-on host with adequate RAM.
6. Do the one-time cloud import and privately record that it happened.
7. Onboard the vacuum using the chosen flow; expect several retries.
8. Verify local inventory, status, and room list. No cleaning commands.
9. Only then consider the HA repoint step, with explicit approval.

## Runbook E — Repoint Home Assistant

1. Take a full HA backup.
2. Audit automations for entity IDs referenced by dashboards and schedules.
3. Choose the native Manual flow for a fresh entry, or the config-entry file
   edit to preserve IDs.
4. Stop HA before editing any storage file.
5. Update URL/MQTT/user fields and trigger reauth with the local PIN.
6. Confirm one schedule owner and no duplicate triggers.
7. Roll back from backup if entity IDs or state look wrong.

## Runbook F — Prepare a repository for review

1. Run `python3 scripts/check_public_safety.py`.
2. Confirm `files_scanned` and `issues=0`.
3. Confirm `git remote -v` matches the intended publication target.
4. Manually verify no room names, private project names, or internal paths.
5. Share only after a second reviewer repeats the checklist.

## Runbook G — Inspect read-only metadata

1. Start the bridge in its normal read-only mode.
2. Request `/api/capabilities`, `/api/home-layout`, and `/api/rooms` from
   loopback only.
3. Confirm capabilities are booleans and layout output contains only known
   segment mappings and private labels.
4. If a separate authenticated cloud helper is active, request only the
   allow-listed firmware, product-schema, and routine metadata commands.
5. Do not execute routines, start OTA, download plugins, or switch maps.
6. Stop the helper; no device state has changed.
