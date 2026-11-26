# Map capture and decode

## Why capture at all

The supported local-control libraries do not provide a reliable fully offline
full-map path for every newer vacuum. A read-only capture of the official app's
map traffic is a practical way to obtain a one-time floor-plan snapshot. That
snapshot then becomes the base for incremental live updates.

No root access and no firmware changes are needed.

> Status: this document describes the general capture/decode model. The shipped
> `tools/decode_map.py` implements the saved-frame path: it groups frames by
> generic tag and nonce, derives candidates from `ROBOROCK_LOCAL_KEY`, and uses
> zero-IV CBC on `payload[24:]`. Endpoint/nonce-derived transient keys described
> below belong to other capture paths and are not implemented in the public
> tools.

## V1 map framing

A full V1 map is a binary RRMap payload made of typed blocks. A block has a
common eight-byte header:

```text
u16 block type
u16 header length (including the eight bytes)
u32 payload length
extra type-specific header fields
payload
```

Blocks are concatenated. A type-34 block carries a table of generation nonces
for the map and its dynamic elements. Those nonces identify which base map an
incremental update belongs to.

## Map response channel

Observed map commands use the V1 map response protocol (message types 300/301).
The response payload is encrypted and gzip-compressed. The request includes
map security material with:

- an endpoint marker, conventionally derived from the account map-security key;
- a fresh random nonce generated for that request.

The transient key used to decrypt the response is tied to that nonce. Exact
key-variant handling belongs in the decoder; the important operational rule is
that request and decoder must use the **same** endpoint and nonce.

A useful reference is `KoenZomers/Roborock`, which derives the endpoint from the
RRiot key and generates a random response nonce. It also documents an important
caveat: some vacuums do not emit map responses on the direct local TCP channel
and will time out there. For those devices, the app's MQTT map channel is the
working path.

## Decryption checklist

Decryption should be done offline, on the operator's machine, with values that
never leave the private workspace:

1. Identify the RRMap response frame by protocol type (`300`/`301`) and keep the
   request and response paired. The request supplies the endpoint marker and the
   fresh nonce used for that exchange.
2. Extract the encrypted payload. For the shipped saved-frame path, derive
   candidates from the local credential and keep the request/response nonce
   pairing; other capture paths use endpoint/nonce-derived transient material.
3. Use the same endpoint and nonce in the decoder that the app used in the
   request. A mismatch usually produces gzip or header errors, not a clean
   "wrong key" message.
4. Decrypt, then decompress. Verify the result begins with a plausible RRMap
   block sequence before attempting to render it.
5. Parse block headers and lengths, then extract the floor-plan, nonce-table,
   path, and robot-position blocks that are present.
6. Render a PNG locally for visual confirmation, then keep both the binary and
   image private.
7. Record only safe counters, such as frame count, decoded-block count, and a
   fixed success reason. Never record nonces, keys, payload bytes, or frame
   dumps in shared notes.

A useful offline proof is a round trip: encrypt a synthetic map, frame it as a
map response, decrypt and decode it, then render it. That validates the pipeline
without needing a real capture. The shipped implementation is
`python3 tools/decode_map.py --self-test`; see [offline tools](12-map-tools.md).

## Common decryption failures

| Symptom | Likely cause | Safe response |
| --- | --- | --- |
| Gzip error after decrypt | endpoint, nonce, or key variant mismatch | Recheck the paired request; do not guess variations. |
| Header lengths look wrong | wrong protocol generation or corrupted frame | Stop and capture a fresh frame. |
| No nonce table | incomplete map payload | Do not attach it to a dynamic diff. |
| `stale_base_map` | diff generation does not match the saved base | Refresh the full map; do not merge. |
| Direct TCP map request times out | device does not serve maps on that channel | Use the app's MQTT map channel. |

## Capture flow (sanitized)

1. Start a read-only local capture proxy on the operator's machine.
2. Route the phone through it using a local tunnel whose endpoint is refreshed
   if the machine's LAN address changes.
3. Force-quit and reopen the official app, then open the vacuum map view and
   leave it open briefly. This makes the app re-report its session material and
   request map content.
4. Stop the proxy and print only redacted counters.
5. Decode saved encrypted frames offline and render PNGs locally.
6. Keep all generated `.bin` and `.png` files private. Never commit or attach
   them.

## Why saved maps go stale

The nonce table in the saved map identifies a specific floor-plan generation.
If the robot rebuilds its map or starts a new cleaning generation, an
incremental diff for the current generation will not apply to that base. The
safe response is `stale_base_map`, not a best-effort merge.

## Offline rendering

Offline rendering is useful because it proves the decrypt → decode → render
pipeline without touching the device. A test fixture can use a synthetic map,
but real captures must remain local and private.

## Stop conditions

- TLS pinning or client-side proxy bypass: stop; do not patch the client.
- Unexpected map format or unsupported block type: stop; do not guess.
- Any request to publish a capture or map: decline.
