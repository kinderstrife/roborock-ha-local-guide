# CLAUDE.md

Follow [AGENTS.md](AGENTS.md) for this repository. The short version:

- This is a sanitized documentation repo, not an installer or credential store.
- Keep all device, account, network, room, and map data out of the repository.
- Explaining local decryption and decoding is in scope; publishing captures,
  payloads, keys, or private maps is not.
- Do not command the vacuum, change schedules, trigger routines, start OTA,
  switch maps, repoint Home Assistant, or change DNS/certificates.
- Stop on certificate, pinning, TLS-bypass, remote-view, or upload signals.
- Before any commit or push, run `scripts/check_public_safety.py` and
  `git diff --check`, report counts only, and wait for operator approval.
