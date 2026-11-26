# CLAUDE.md

Follow [AGENTS.md](AGENTS.md) for this repository. The short version:

- This is a sanitized guide with a read-only bridge implementation and installer,
  never a credential store.
- Keep all device, account, network, room, and map data out of the repository.
- The bridge has no write routes; keep the standalone bind on loopback and never
  publish an add-on port to the LAN.
- Explaining local decryption and decoding is in scope; publishing captures,
  payloads, keys, or private maps is not.
- Do not command the vacuum, change schedules, trigger routines, start OTA,
  switch maps, repoint Home Assistant, or change DNS/certificates.
- Stop on certificate, pinning, TLS-bypass, remote-view, or upload signals.
- Before any commit or push, run the safety scan, bridge sync check, bridge
  `--self-test`, all `tools/* --self-test` checks, and `git diff --check`;
  report counts only and wait for operator approval.
