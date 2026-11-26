# Roborock read-only bridge add-on

A Home Assistant add-on that runs the same read-only bridge as
`bridge/readonly_bridge.py` inside the Supervisor internal network.

## Security posture

- `arch: aarch64`; intended for 64-bit HA OS hosts.
- No `host_network`, no `ports`, no `ingress`, no `image` override.
- No `homeassistant_api`, no `hassio_api`, no privileged capabilities.
- No HTTP write routes, no cloud calls, no DNS/certificate work, no onboarding,
  and no Home Assistant repoint.
- Private values are supplied through add-on options and are never printed or
  written to disk by the bridge.
- Cached maps stay in the private share path; no map bytes are returned by any
  JSON endpoint.

## Options

- `device_endpoint` — local address of the vacuum.
- `device_identity` — local device identifier.
- `device_credential` — local credential with `password` schema type. Prefer a
  Home Assistant `!secret` reference.
- `bind_address` — container bind address; no host port is published.
- `port` — internal container port.
- `maps_dir` — private directory for cached map artifacts.

## Internal URL

After an approved install and start, other add-ons can reach the bridge at:

```text
http://roborock_readonly_bridge:8765
```

Home Assistant Core is still the owner of device state and automations. The
bridge is a monitoring view only; it must not become a second scheduler.

## Offline check

Run from the repository root (no network and no secrets):

```sh
python3 bridge/readonly_bridge.py --self-test
python3 scripts/check_bridge_sync.py
python3 tools/decode_map.py --self-test
python3 tools/key_handoff.py --self-test
python3 tools/mitm_addon.py --self-test
```

Expected results are `ok` for every check and `bridge_sync=ok`.

## Deployment gate

Installing, building, starting, and adding Home Assistant entities are separate
operator decisions. Nothing in this repository performs them automatically.
