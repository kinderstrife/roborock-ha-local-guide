# Public-review checklist

Before sharing this repository, verify all of the following.

## Content checks

- No real device key, RRiot `k`, cloud token, Home Assistant token, or password.
- No device ID, serial, IP address, MAC address, real hostname, or email address.
- No real room names, map images, map bytes, packet captures, or protocol logs.
- No private project names, internal paths, or identifiable account names.
- Placeholders use angle brackets, for example `<DEVICE_ID>`, `<FQDN>`,
  `<SECRET>`.
- Upstream links point only to public official/project sources.

## Safety checks

Run:

```sh
python3 scripts/check_public_safety.py
python3 scripts/check_bridge_sync.py
python3 bridge/readonly_bridge.py --self-test
```

The script only prints counts and a pass/fail result. It does not print matched
text, so it is safe to use while reviewing.

## Git checks

```sh
git status --short
git remote -v
```

Expect no remote until publication is approved. If this repository was ever
used with real files before being sanitized, rewrite history before publishing;
removing a secret in a new commit is not enough.

## Agent assistance

If an AI assistant is used, it should follow [AGENTS.md](AGENTS.md) and
[CLAUDE.md](CLAUDE.md) in addition to this checklist.

## Review intent

This repository is meant for a trusted collaborator to review architecture and
safety choices. The bridge code is included so it can be audited, but all
installation, startup, and entity changes remain explicit operator decisions.
It contains no operational credentials.
