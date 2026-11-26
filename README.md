# Roborock → Home Assistant, locally

A field guide for understanding how a Roborock vacuum
talks to Home Assistant, how to monitor it with minimal cloud dependence, and
how to move it to a full local cloud replacement.

## What this guide covers

- The moving parts: vacuum, Roborock cloud, Home Assistant integration, phone
  app, a localhost bridge, and an optional local cloud emulator.
- A privacy-first local bridge for status, rooms, saved maps, and a cached map
  view. The shipped bridge has no device commands and no dynamic overlay;
  [dynamic overlay](docs/05-dynamic-overlay.md) is a design document.
- How V1 map capture, decryption, and decoding work, and why incremental map
  updates need a current static base map.
- A small, auditable read-only bridge implementation with a standalone
  installer and Home Assistant add-on packaging.
- Sanitized cloud/app metadata and upstream capability findings that are safe
  to mirror locally.
- A staged plan for `local_roborock_server`, including DNS, certificates,
  onboarding, Home Assistant repointing, and rollback.
- Troubleshooting and safety stop conditions.

## What this guide deliberately does not cover

- Publishing captures or protocol traces.
- Storing credentials in this repository.
- Starting, stopping, scheduling, or otherwise changing the vacuum without
  explicit operator approval.

## Core principles

1. **Read-only, not gated.** Status and map endpoints are safe. The shipped
   bridge has no device-changing commands at all; there is no enable flag or
   confirmation phrase.
2. **Secrets stay out of files that can be shared.** Credentials live only in a
   local, gitignored secret store or in memory.
3. **Home Assistant owns schedules and state.** Any local browser or voice front
   end is thin and must not double-trigger automations.
4. **Never patch around TLS pinning or proxy bypass.** If a client refuses the
   configured certificate path, stop and reassess.
5. **No root.** Everything here works with stock firmware.

## Documents

- [Architecture](docs/01-architecture.md)
- [Privacy and secret handling](docs/02-privacy.md)
- [Localhost bridge](docs/03-local-bridge.md)
- [Map capture and decode](docs/04-map-capture-and-decode.md)
- [Dynamic map overlay](docs/05-dynamic-overlay.md)
- [Home Assistant integration](docs/06-home-assistant.md)
- [Bridge deployment](docs/11-bridge-deployment.md)
- [Read-only cloud/app metadata](docs/10-readonly-metadata.md)
- [Full local cloud replacement](docs/07-local-server.md)
- [Sanitized runbooks](docs/08-runbooks.md)
- [Troubleshooting](docs/09-troubleshooting.md)
- [Offline map and credential tools](docs/12-map-tools.md)
- [Compatibility matrix](docs/13-compatibility.md)
- [Public-review checklist](CONTRIBUTING.md)
- [AI contributor notes](AGENTS.md)

## Examples

Dummy-data templates that show the shape of private local files without
containing any real values. Copy them outside the repository and replace every
placeholder before use.

- [Room label map](examples/rooms.example.json)
- [Read-only RPC inventory](examples/device-inventory.example.json)
- [Redacted cloud report](examples/cloud-report.example.json)

## Operational code

- [Read-only bridge](bridge/README.md) — one-file implementation, loopback-only
  by default, no write routes, no credential storage.
- [Home Assistant add-on](ha-addon/roborock_readonly_bridge/README.md) — custom
  repository packaging with no published port and no API privileges.
- [Offline tools](tools/README.md) — map decoder, in-memory credential handoff,
  and a sanitized proxy counter add-on.

Replace the placeholder addresses in `ha-addon/repository.yaml` and
`.github/ISSUE_TEMPLATE/config.yml` with your fork's address before publishing.
Installing, building, starting, and adding Home Assistant entities remain
explicit operator decisions; nothing here performs them automatically.

## Upstream references

- `python-roborock`: https://github.com/Python-roborock/python-roborock
- `local_roborock_server`: https://github.com/Python-roborock/local_roborock_server
- `KoenZomers/Roborock`: https://github.com/KoenZomers/Roborock
- Home Assistant Roborock integration: https://www.home-assistant.io/integrations/roborock/

## Status

Run all checks before sharing or publishing:

```sh
python3 scripts/check_public_safety.py
python3 scripts/check_bridge_sync.py
python3 bridge/readonly_bridge.py --self-test
python3 tools/decode_map.py --self-test
python3 tools/key_handoff.py --self-test
python3 tools/mitm_addon.py --self-test
```
