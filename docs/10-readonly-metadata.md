# Read-only cloud/app metadata and upstream comparison

This document records the safe, reusable findings from comparing the local
read-only flow with the Roborock app/cloud and the upstream
`Python-roborock/python-roborock` project. It stays at the level of schemas,
counts, and safe booleans. No tokens, codes, identifiers, room labels, map
bytes, or captured values belong here.

## Cloud/app findings

The app/cloud side exposes useful account metadata, but not detailed home
geometry:

- Home data, room labels, product metadata, cloud schedules, and routines are
  available as separate API groups.
- Cloud home data did **not** expose furniture, carpet material, floor material,
  matrix/mesh, or 3D fields. Furniture still comes from the local
  `get_multi_maps_list` RPC.
- Maintenance and history are device RPC reads in the app, not separate cloud
  REST endpoints. The local inventories remain their source.
- Cloud schedules may be empty even when an automation exists in Home Assistant.
  Home Assistant stays the single owner of automation state; the local flow does
  not create, update, or delete schedules.
- Routines can be listed as metadata, but routine execution is a write path and
  is excluded from the local bridge.
- The product catalog is useful for interpreting status, mode, and error codes.
  Plugin downloads and pairing endpoints are excluded.
- Firmware/OTA information can be read as metadata: current version, available
  version, updatable flag, release date, and a force-update flag. Starting an
  update is excluded.

An authenticated read-only helper is a private/design pattern, not shipped in
this repo. It may keep client state in memory behind a mode `600` local socket
with a narrow allowlist.

## Upstream comparison

The locally vendored client was close to upstream. Most upstream differences
were for mower, Dyad, or A01 devices and were irrelevant to the V1 vacuum path.
The relevant takeaway was richer capability-bit parsing, not new control paths.

Safe to reuse:

- capability bit definitions for read-only feature hints;
- product schema metadata for interpreting local RPC fields;
- the idea of joining map segments with room names into a named layout view.

Do not reuse:

- camera/live-video traits;
- obstacle-photo or remote-viewing paths;
- routine execution;
- job creation or update;
- OTA start or silent-OTA switches;
- map switching or whole-home discovery while the vacuum is cleaning;
- A01 wet/dry history protocol IDs on a V1 device.

Capability flags should be parsed conservatively. Expose a small booleans-only
subset that is actually observed on the device; do not blindly publish every
upstream enum.

## Safe local additions

| Addition | Source | Safe boundary |
| --- | --- | --- |
| `/api/capabilities` | `app_get_init_status` | Booleans only; no raw flag values; no camera or live-video flags. |
| `/api/home-layout` | `get_room_mapping` + `get_multi_maps_list` + private room labels | Joins known segments to names; never switches maps. |
| Firmware metadata | Cloud OTA read endpoint | Versions and updatable flags only; no update trigger. |
| Routine metadata | Cloud routine list | Names/counts only; no execute path. |
| Product schema summary | Product catalog | Schema/capability shape only; no IDs, URLs, or plugin downloads. |
| Maintenance/history summaries | Local RPC inventories | Existing read-only allowlists; no detail-map or photo fetch. |

Dummy shapes for the redacted report and the local inventories are available in
[examples/cloud-report.example.json](../examples/cloud-report.example.json) and
[examples/device-inventory.example.json](../examples/device-inventory.example.json).

## Hard stops

Keep the approved stop conditions even when a lookup is tempting:

- certificate verification failure, pinning, bad certificate, or unknown CA;
- TLS bypass or proxy-avoidance behavior;
- remote-view or camera activation;
- spatial/map-content upload;
- a new, unexpected vendor endpoint appearing during a read-only check.

Generic QUIC/TLS counter noise can be ignored. Privacy-relevant signals remain
hard stops.

## Dynamic overlay status

Private analysis can decode a live map-diff response, but no dynamic overlay is
implemented in the public repo. A future overlay is not considered proven until
it succeeds against a current static base map. A stale base must return a fixed
reason and leave the last rendered image untouched. See
[dynamic overlay](05-dynamic-overlay.md).
