# Map capture and decode

## Why capture at all

The supported local-control libraries do not provide a reliable fully offline
full-map path for every newer vacuum. A read-only capture of the official app's
map traffic is a practical way to obtain a one-time floor-plan snapshot. That
snapshot then becomes the base for incremental live updates.

No root access and no firmware changes are needed.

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
