# Bridge deployment

This document covers running the operational bridge shipped in this
repository. It is split into a standalone form and a Home Assistant add-on form.
Neither form changes device state, schedules, DNS, certificates, or Home
Assistant configuration.

## Safety gates

- The standalone form binds to `127.0.0.1` unless an operator explicitly
  changes `ROBOROCK_BIND`.
- The add-on form publishes no host port and requests no Home Assistant or
  Supervisor API access.
- All write routes are rejected with `405`; no device-changing RPC is
  implemented anywhere in the codebase.
- Private values are read from the environment, prompted for interactively, or
  supplied once through `ROBOROCK_KEY_SOCKET`. They are never printed, logged, or
  written by the bridge or the installer.
- Stop on certificate verification failure, pinning, bad certificate, unknown
  CA, TLS bypass, remote-view activation, or spatial upload. Generic QUIC/TLS
  counter noise is not a stop signal.

## Standalone form

### Install

```sh
bash bridge/install.sh
```

The script creates a private base directory with mode `700`, installs
dependencies into a virtual environment there, and prints next steps. It never
asks for a credential.

### Run

```sh
export ROBOROCK_HOST='<DEVICE_LAN_ADDRESS>'
export ROBOROCK_DUID='<DEVICE_ID>'
export ROBOROCK_LOCAL_KEY='<DEVICE_KEY>'
~/.roborock-readonly/venv/bin/python bridge/readonly_bridge.py
```

If the local credential is not present in the environment, the bridge prompts
for it with `getpass` or reads it once from `ROBOROCK_KEY_SOCKET`. Optional
variables are `ROBOROCK_BIND`, `ROBOROCK_PORT`, `ROBOROCK_BASE`,
`ROBOROCK_ALLOW_LAN`, and `ROBOROCK_KEY_SOCKET`. A non-loopback standalone bind
is refused unless explicitly acknowledged; see [offline tools](12-map-tools.md).

The private base directory holds `rooms.json` (an id-to-label map) and
`maps/floorplan.png`. Populate both outside the repository and keep the
directory mode `700`. See [the dummy examples](../examples/rooms.example.json)
for the expected shape.

### Check

```sh
python3 bridge/readonly_bridge.py --self-test
python3 scripts/check_bridge_sync.py
python3 tools/decode_map.py --self-test
python3 tools/key_handoff.py --self-test
python3 tools/mitm_addon.py --self-test
```

All checks are offline and print counts only.

## Home Assistant add-on form

The add-on is packaged as a custom repository under `ha-addon/`. Before
pointing Home Assistant at it, replace the placeholder address in
`ha-addon/repository.yaml` with the address of your own fork.

### Install and start

These are operator actions, not steps performed by this repository:

1. Add the custom repository in Home Assistant.
2. Install the **Roborock Read-Only Bridge** add-on.
3. Enter the three private options, using a Home Assistant `!secret` reference
   for the credential where possible.
4. Start the add-on manually.
5. Confirm the read-only endpoints respond and no write route is available.

Other add-ons can then reach the internal service at:

```text
http://roborock_readonly_bridge:8765
```

Home Assistant remains the single owner of state and automations. Adding REST
sensors or a floor-plan camera is a separate, explicitly approved change and is
not performed by the installer.

## Endpoint reference

| Endpoint | Result |
| --- | --- |
| `/api/health` | Fixed read-only capability counts. |
| `/api/status` | Allow-listed status fields. |
| `/api/capabilities` | Booleans-only feature hints. |
| `/api/home-layout` | Segment-to-label join and map counts. |
| `/api/rooms` | Private labels from the local file. |
| `/api/furniture` | Counts only. |
| `/api/consumables` | Numeric consumable fields. |
| `/api/clean-summary` | Numeric cleaning totals. |
| `/api/timers` | Timer counts and safe flags. |
| `/api/dock` | Key count only. |
| `/api/fw-features` | Response length count only. |
| `/api/live.json` | Fixed reason `static_only`. |
| `/api/map.png` | Cached PNG or `404`. |
| `/api/map-live.png` | Same cached PNG or `404`. |

Errors return only an exception type name. No payload, identifier, or raw
response is ever included in an error body.

## Code layout

| Path | Purpose |
| --- | --- |
| `bridge/readonly_bridge.py` | Operational bridge implementation. |
| `bridge/install.sh` | Standalone installer; no secrets handled. |
| `bridge/requirements.txt` | Python dependencies. |
| `ha-addon/` | Custom repository and add-on packaging. |
| `tools/` | Offline map decoder, credential handoff, and sanitized proxy counter add-on. |
| `scripts/check_bridge_sync.py` | Verifies the two bridge copies match. |

The standalone file and the add-on's bundled copy must stay identical. Run the
sync check before committing any bridge change.
