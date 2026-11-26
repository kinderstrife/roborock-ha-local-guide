# Full local cloud replacement

This is the highest-impact option. It replaces the vendor HTTPS API and MQTT
broker with a LAN-hosted equivalent so the vacuum no longer needs the vendor
cloud for normal operation.

Official project docs: https://python-roborock.github.io/local_roborock_server/
Project repository: https://github.com/Python-roborock/local_roborock_server

## What it changes

- The vacuum is onboarded to an owned hostname served from the LAN.
- HTTPS and MQTT/TLS use the **same** `api-*` name.
- The phone app and Home Assistant are pointed at the local API.
- Cloud access is used once for an import, then is no longer part of routine
  operation.
- Firmware updates remain a known limitation; plan to check them manually.

## Prerequisites

- One short owned FQDN beginning with `api-`. The part after `api-` must be at
  most 32 characters including `:555/`.
- Split-horizon DNS on the LAN. The name must resolve to the local server for
  both the onboarding machine and the vacuum's IoT network/VLAN. Public DNS can
  stay unchanged.
- TLS via DNS-01 ACME, preferably ZeroSSL with a Cloudflare token scoped to one
  zone with DNS-edit permission. No public inbound port is needed.
- Host ports `555` (HTTPS API) and `8881` (MQTT/TLS) available on an always-on
  LAN machine.
- About 1 CPU and 1 GB RAM during onboarding. On small boards, RAM is the
  tighter constraint; avoid stacking other heavy add-ons at the same time.
- A full Home Assistant backup before changing any integration entry.

A single `api-*` hostname is sufficient; a separate `mqtt-*` hostname is not
needed. Keep the server reachable from the IoT network—some local resolvers
ignore routed IoT subnets.

## Staged cutover plan

### Stage 0 — Pause and record

- Keep Home Assistant on the cloud integration until the local stack verifies.
- Keep the existing schedule owner unchanged.
- Record that no DNS, certificate, onboarding, or HA changes have been made yet.

### Stage 1 — DNS and certificate preparation

- Choose the `api-*` name.
- Add a LAN-only DNS override to the local server address.
- Confirm resolution from a normal LAN client and from an IoT-network client.
- Issue the certificate with DNS-01.
- Keep the Cloudflare token and private key in the server's private data path.
  Never print, paste, or commit them.

Stop here if TLS pinning or proxy-bypass behavior appears. Do not patch around
it.

### Stage 2 — Install and verify the server

- Prefer an always-on host. In a HA OS environment this is usually a Supervisor
  add-on; otherwise use a container on a machine that stays powered and on the
  LAN.
- Confirm the installed version rather than trusting stale documentation lines;
  current releases use the `1.x` series.
- Confirm the admin UI is reachable locally and that ports `555` and `8881` are
  not exposed to the public internet.
- Back up the server data directory before onboarding.

### Stage 3 — One-time cloud import

- In the admin dashboard, enter the vendor account email, request a code, then
  fetch data.
- This imports homes, rooms, routines, and device metadata. It is the last
  intentional cloud touch; record the date privately.
- Re-save routines that use zones so zone data is stored correctly.
- Do not export or commit the imported data; it contains private room names.

### Stage 4 — Onboard the vacuum

Two supported patterns:

1. **Phone app onboarding**: use the companion local-onboarding app. Several
   retries are normal; query samples can remain at zero while public-key
   recovery proceeds.
2. **CLI/GUI from a second machine**: join the vacuum hotspot from that machine,
   run the onboarding flow, then return to the LAN and confirm the vacuum
   resolves the local hostname.

Do not start cleaning or change schedules as part of onboarding verification.

### Stage 5 — Verify locally

- The server admin page shows the vacuum inventory and connected state.
- LAN status and room list work from the local app.
- The local MQTT map channel can supply a fresh full map when needed.
- Home Assistant is still untouched and still on the cloud entry.

If verification fails, roll back DNS/onboarding before touching HA.

### Stage 6 — Repoint Home Assistant

Use one of the documented paths:

- Native `Manual` region/custom-server flow for a new setup.
- For an existing cloud entry, either remove/re-add (changes entity IDs) or
  back up HA and edit `.storage/core.config_entries` with the integration
  stopped (preserves IDs).

After repointing, trigger reauth and enter the local protocol PIN as the
verification code. Re-run the schedule-owner check immediately.

### Stage 7 — Map overlay preparation (design only)

- The local MQTT map channel is the intended source for fresh full-map captures.
- A future overlay would confirm `get_dynamic_map_diff` applies to a current base
  instead of returning `stale_base_map`.
- The public bridge has no dynamic overlay; `/api/live.json` stays `static_only`
  until an overlay is implemented and separately approved.

## Rollback

1. Restore the Home Assistant config backup or remove the custom entry.
2. Remove the LAN DNS override.
3. Re-onboard the vacuum to its original endpoints if required.
4. Confirm the single schedule owner again.
5. Keep private keys and imported room data out of any shared repository.

## Known limitations

- Firmware updates are not fully replaced by the local server.
- Server-side schedules are experimental; Home Assistant should keep owning
  them.
- Some models require several onboarding cycles.
- A low-RAM host can make onboarding slow; reduce concurrent workloads first.
