# Standalone read-only bridge

This directory contains the operational bridge described in the guide. It is
intentionally small and auditable: one file, no persistent secrets, no cloud
calls, and no device-changing routes.

## What it does

- Binds to `127.0.0.1` by default (`ROBOROCK_BIND` can override for add-on use).
- Reads local V1 status, capability, room-mapping, map-list, consumable,
  cleaning-summary, timer, and dock RPCs.
- Returns allow-listed fields, counts, and booleans only.
- Serves a cached floor plan from the private base directory.
- Reads private values from environment variables, an interactive prompt, or a
  one-shot mode-`0600` socket and never prints, logs, or writes them.
- Rejects `POST`, `PUT`, `PATCH`, and `DELETE` with `405`. There is no
  `--allow-commands` flag, no confirmation phrase, and no command route.

It does **not** execute routines, start OTA, switch maps, download plugins,
change schedules, change DNS or certificates, or repoint Home Assistant.

## Install

```sh
bash bridge/install.sh
```

The installer creates a private base directory (default `~/.roborock-readonly`)
with mode `700`, installs dependencies into a virtual environment there, and
prints next steps. It never asks for or stores a credential.

## Run

Supply the private values through the environment, a prompt, or the socket, then
start the bridge:

```sh
export ROBOROCK_HOST='<DEVICE_LAN_ADDRESS>'
export ROBOROCK_DUID='<DEVICE_ID>'
export ROBOROCK_LOCAL_KEY='<DEVICE_KEY>'
~/.roborock-readonly/venv/bin/python bridge/readonly_bridge.py
```

If the local credential is not in the environment, the bridge prompts for it
with `getpass`, or reads it once from `ROBOROCK_KEY_SOCKET`. Values are held in
memory only. A non-loopback bind is refused unless `ROBOROCK_ALLOW_LAN=1` or
`--allow-lan` is supplied; the bridge has no authentication layer.

Optional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `ROBOROCK_BIND` | `127.0.0.1` | Listen address. Keep loopback for standalone use. |
| `ROBOROCK_PORT` | `8765` | Listen port. |
| `ROBOROCK_BASE` | `~/.roborock-readonly` | Private directory for `rooms.json` and `maps/floorplan.png`. |
| `ROBOROCK_ALLOW_LAN` | unset | Explicit acknowledgement for a non-loopback bind. |
| `ROBOROCK_KEY_SOCKET` | unset | Mode-`0600` Unix socket for one-shot credential handoff. |

## Endpoints

| Endpoint | Result |
| --- | --- |
| `/api/health` | Fixed read-only capability counts. |
| `/api/status` | Allow-listed status fields plus a state name. |
| `/api/capabilities` | Booleans-only feature hints. |
| `/api/home-layout` | Segment-to-label join plus map/furniture counts. |
| `/api/rooms` | Private labels from `rooms.json`; standalone loopback or HA internal network. |
| `/api/furniture` | Furniture count and type/subtype counts. |
| `/api/consumables` | Numeric consumable fields. |
| `/api/clean-summary` | Numeric cleaning totals. |
| `/api/timers` | Timer counts and safe flags. |
| `/api/dock` | Key count only. |
| `/api/fw-features` | Response length count only. |
| `/api/live.json` | Fixed reason `static_only`. |
| `/api/map.png` | Cached PNG, or `404`. |
| `/api/map-live.png` | Same cached PNG, or `404`. |

## Offline self-test

```sh
python3 bridge/readonly_bridge.py --self-test
```

It uses synthetic data, performs no network I/O, and prints only `ok`/`FAIL`
per check. See [deployment](../docs/11-bridge-deployment.md) for the Home
Assistant add-on packaging under `ha-addon/`.
