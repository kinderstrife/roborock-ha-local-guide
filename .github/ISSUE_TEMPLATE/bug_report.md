---
name: Bug report
about: Report a reproducible, sanitized issue
title: ""
labels: bug
assignees: ""
---

## What happened

Describe the behavior in general terms. Do not include credentials, captures,
map bytes, identifiers, addresses, room names, or private file paths.

## Expected behavior

What did you expect instead?

## Offline checks run

- `python3 scripts/check_public_safety.py`
- `python3 scripts/check_bridge_sync.py`
- `python3 bridge/readonly_bridge.py --self-test`

## Sanitized environment

- Generic model family: `<DEVICE_MODEL>`
- Sanitized version label: `<FIRMWARE_VERSION>`
- Component and pinned version:

## Repro steps

Use placeholders only. Never paste real payloads or logs.
