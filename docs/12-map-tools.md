# Offline map and credential tools

This document describes the optional tools in `tools/`. They are local-only
helpers for material that an operator already owns. They do not capture traffic,
do not change device state, and do not create or modify Home Assistant entities.

## Privacy rules

- Keep all input and output outside this repository, in a mode-`700` directory.
- Never put captured frames, decrypted bytes, rendered maps, or credentials in
  Git, chat, issue reports, or documentation.
- The tools print counts and fixed reason strings only. They never print
  credentials, nonces, endpoints, map bytes, room labels, or file paths.
- No tool writes an audit log. Apart from the private handoff socket and private
  directories, the only persistent files written are rendered PNGs in the private
  output directory, with mode `600`.

## Map decoder

`tools/decode_map.py` implements the V1 map flow offline:

1. discover saved frame files in a private directory;
2. group them by generic tag and nonce so exchanges cannot be mixed;
3. treat response code `300` as a partial announcement and skip it;
4. decrypt `301` frames with the V1 zero-IV CBC layout;
5. inflate with gzip or zlib;
6. render with `python-roborock`'s map parser;
7. write `map-N.png` into the private output directory.

Frame names use this generic shape:

```text
<TAG>-<RESPONSE_CODE>-<NONCE>-<INDEX>.bin
```

Use a generic tag such as `map`. Never use a real hostname, device identity,
email, or room label in a filename.

Run:

```sh
export ROBOROCK_LOCAL_KEY='<DEVICE_KEY>'
python3 tools/decode_map.py \
  --frames-dir ~/.roborock-readonly/frames \
  --output-dir ~/.roborock-readonly/maps
```

The credential may also be entered with `getpass`. It is never accepted as a
command-line argument, never printed, and never written to disk.

### Offline round-trip proof

```sh
python3 tools/decode_map.py --self-test
```

The self-test builds a synthetic map in a temporary directory, encrypts it,
wraps it in V1 framing, then decrypts, decompresses, renders, and verifies that
one PNG was produced. No real map, key, or network traffic is involved. Expected
result is `synthetic_roundtrip=ok` with one partial frame skipped.

## Credential handoff

`tools/key_handoff.py` provides the in-memory Unix-socket handoff described in
[runbooks](08-runbooks.md). The operator supplies the credential through the
environment or an interactive prompt. The tool creates a mode-`0600` socket,
serves one client, then unlinks it.

```sh
export ROBOROCK_KEY_SOCKET='/tmp/roborock-readonly-key.sock'
python3 tools/key_handoff.py
```

In another terminal, start the bridge with the same socket value in
`ROBOROCK_KEY_SOCKET`. The bridge refuses sockets that are not mode `0600` and
never prints the value. If no socket is configured, the bridge uses
`ROBOROCK_LOCAL_KEY` or `getpass`.

The public bridge does not extract credentials from proxy traffic. Any capture
proxy remains a separate, operator-controlled trust boundary.

## Sanitized proxy add-on

`tools/mitm_addon.py` can be loaded into an operator-managed mitmproxy instance.
It increments only generic counters: requests, responses, read RPCs, write-like
method attempts, transport errors, and TLS errors. It writes no files, captures
no payloads, and prints no values.

It does not install certificates, disable verification, or bypass pinning. A
certificate or pinning failure is still a hard stop for the operator.

```sh
python3 tools/mitm_addon.py --self-test
```

## Bridge bind guard

The standalone bridge refuses a non-loopback bind unless `ROBOROCK_ALLOW_LAN=1`
or `--allow-lan` is supplied. This is an explicit acknowledgement, not an
authentication mechanism: the bridge has no login and no authorization layer.
Keep standalone use on loopback. The add-on sets the acknowledgement internally
because it binds only inside the Home Assistant Supervisor network and publishes
no host port.

## Compatibility

See [compatibility matrix](13-compatibility.md) for the pinned library version
and the current verification status of each component.
