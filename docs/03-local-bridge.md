# Localhost bridge

## Purpose

The bridge is a small HTTP app bound to `127.0.0.1`. It provides a privacy-first
view of the vacuum without making Home Assistant a front-end project and without
exposing a LAN service.

It is read-only by default. Device-changing commands are compiled in but
disabled unless the operator explicitly starts the bridge with an enable flag,
and each request must still carry a separate confirmation phrase.

## Safe endpoints

| Endpoint | Purpose | Notes |
| --- | --- | --- |
| `/` | Minimal HTML page | Polls health/status/rooms/map endpoints. |
| `/api/health` | Bridge mode | Reports whether commands are enabled and which names exist. |
| `/api/status` | Device status | Returns only an allow-listed set of status fields. |
| `/api/rooms` | Room labels | Private local file only; never leave this host. |
| `/api/capabilities` | Capability hints | Booleans only from the read-only init-status RPC. |
| `/api/home-layout` | Named room layout | Joins local segments and private labels; no map switching. |
| `/api/map.png` | Last saved static map | Served from a private local file. |
| `/api/map-live.png` | Live overlay | Refreshes from read-only dynamic RPCs, then falls back to last image. |
| `/api/live.json` | Safe overlay summary | Counts and fixed reason strings only. |
| `/api/command` | Device commands | Disabled by default; requires enable flag and confirmation string. |

## Status filtering

Do not return the raw RPC dictionary. Use an allow list such as battery, state,
error code, fan power, mop mode, charging/dock state, clean time, and a few
boolean flags. Raw responses can contain identifiers or unrelated fields.

## Key sources

The bridge can obtain the device key from, in order of preference:

1. a running capture proxy over the localhost Unix socket;
2. a known environment variable;
3. a local, gitignored secret file;
4. an interactive prompt that never echoes input.

No source prints, logs, or writes the key.

## Command gating

Use two independent gates:

- process-level flag, for example `--allow-commands`;
- request-level confirmation string, for example `CONFIRM DEVICE COMMAND`.

The web page should require a browser confirmation plus typing the phrase. No
destructive or motion command should be reachable from a single click.

## Why not an HA-backed dashboard

- HA already owns state and schedules; duplicating them in a second app creates
  two sources of truth.
- A loopback-only bridge reduces exposure and keeps private files off the HA
  host.
- The bridge is disposable: stopping it leaves HA and the vacuum unchanged.
