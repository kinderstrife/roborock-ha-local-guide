# Roborock → Home Assistant, locally

A sanitized, public-ready field guide for understanding how a Roborock vacuum
talks to Home Assistant, how to monitor it with minimal cloud dependence, and
how to move it to a full local cloud replacement.

This repository is intentionally **private for now** and has no remote. It is
written so that it can later be published without redaction: no device keys,
tokens, account details, IP addresses, MAC addresses, real hostnames, room
names, map captures, or private project names are included.

## What this guide covers

- The moving parts: vacuum, Roborock cloud, Home Assistant integration, phone
  app, a localhost bridge, and an optional local cloud emulator.
- A privacy-first local bridge for status, rooms, saved maps, and a live map
  overlay.
- How V1 map capture and decoding works, and why incremental map updates need a
  current static base map.
- A staged plan for `local_roborock_server`, including DNS, certificates,
  onboarding, Home Assistant repointing, and rollback.
- Troubleshooting and safety stop conditions.

## What this guide deliberately does not cover

- Rooting the vacuum or installing third-party firmware such as Valetudo.
- Publishing captures, decrypted maps, or protocol traces.
- Storing credentials in this repository.
- Starting, stopping, scheduling, or otherwise changing the vacuum without
  explicit operator approval.

## Core principles

1. **Read-only by default.** Status and map endpoints are safe. Device-changing
   commands are disabled unless explicitly enabled and separately confirmed.
2. **Secrets stay out of files that can be shared.** Credentials live only in a
   local, gitignored secret store or in memory.
3. **Home Assistant owns schedules and state.** Any local browser or voice front
   end is thin and must not double-trigger automations.
4. **Never patch around TLS pinning or proxy bypass.** If a client refuses the
   configured certificate path, stop and reassess.
5. **No root/no Valetudo.** Everything here works with stock firmware.

## Documents

- [Architecture](docs/01-architecture.md)
- [Privacy and secret handling](docs/02-privacy.md)
- [Localhost bridge](docs/03-local-bridge.md)
- [Map capture and decode](docs/04-map-capture-and-decode.md)
- [Dynamic map overlay](docs/05-dynamic-overlay.md)
- [Home Assistant integration](docs/06-home-assistant.md)
- [Full local cloud replacement](docs/07-local-server.md)
- [Sanitized runbooks](docs/08-runbooks.md)
- [Troubleshooting](docs/09-troubleshooting.md)
- [Public-review checklist](CONTRIBUTING.md)

## Upstream references

- `python-roborock`: https://github.com/Python-roborock/python-roborock
- `local_roborock_server`: https://github.com/Python-roborock/local_roborock_server
- `KoenZomers/Roborock`: https://github.com/KoenZomers/Roborock
- Home Assistant Roborock integration: https://www.home-assistant.io/integrations/roborock/

## Status

Draft for private review. No remote is configured. Run
`python3 scripts/check_public_safety.py` before sharing or publishing.
