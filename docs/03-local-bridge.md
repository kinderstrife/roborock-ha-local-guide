# Localhost bridge

## Purpose

The bridge is a small HTTP app bound to `127.0.0.1`. It provides a privacy-first
view of the vacuum without making Home Assistant a front-end project and without
exposing a LAN service.

The shipped implementation is strictly read-only: there is no command route, no
enable flag, and no confirmation phrase to supply. Earlier drafts described a
gated `/api/command` path; that design was removed rather than merely disabled.
All mutating HTTP methods return `405`.

## Safe endpoints

| Endpoint | Purpose | Notes |
| --- | --- | --- |
| `/` | Minimal HTML page | Polls health/status/rooms/map endpoints. |
| `/api/health` | Bridge mode | Fixed read-only counts; reports `write_routes=0`. |
| `/api/status` | Device status | Returns only an allow-listed set of status fields. |
| `/api/rooms` | Room labels | From a private local file. Standalone stays on loopback; add-on form is reachable on HA's internal network with no LAN port published. |
| `/api/capabilities` | Capability hints | Booleans only from the read-only init-status RPC. |
| `/api/home-layout` | Named room layout | Joins local segments and private labels; no map switching. |
| `/api/furniture` | Furniture counts | Counts and type/subtype counts only. |
| `/api/consumables` | Consumable values | Numeric fields only. |
| `/api/clean-summary` | Cleaning totals | Numeric totals only. |
| `/api/timers` | Timer summary | Counts and safe flags only. |
| `/api/dock` | Dock summary | Key count only. |
| `/api/fw-features` | Feature summary | Response length count only. |
| `/api/map.png` | Last saved static map | Served from a private local file. |
| `/api/map-live.png` | Cached image | Same cached PNG; no dynamic overlay is implemented. |
| `/api/live.json` | Fixed status | `available=false`, `reason=static_only`. |

## Status filtering

Do not return the raw RPC dictionary. Use an allow list such as battery, state,
error code, fan power, mop mode, charging/dock state, clean time, and a few
boolean flags. Raw responses can contain identifiers or unrelated fields.

## Key sources

The shipped bridge accepts the local credential from a known environment
variable, an interactive prompt that never echoes input, or a mode-`0600` Unix
socket named by `ROBOROCK_KEY_SOCKET`. It never reads a credential file in this
repository and does not extract credentials from proxy traffic. No source
prints, logs, or writes the credential.

## Why there are no commands

The bridge exposes no way to start, stop, pause, dock, schedule, or execute a
routine. Removing the write path entirely avoids maintaining two gates and makes
the trust boundary easy to audit. Home Assistant remains the only control
surface, and this bridge is a monitoring view only.

## Why not an HA-backed dashboard

- HA already owns state and schedules; duplicating them in a second app creates
  two sources of truth.
- The standalone loopback bridge keeps private files off the HA host. The
  add-on form moves those files onto the HA host but publishes no LAN port and
  grants no API privileges.
- The bridge is disposable: stopping it leaves HA and the vacuum unchanged.
