# Troubleshooting

> The shipped bridge has no dynamic overlay. Overlay sections below describe the
> design in [dynamic overlay](05-dynamic-overlay.md); the API always reports
> `static_only`.

## `stale_base_map`

Meaning: the incremental diff nonce does not match the saved static map.

Actions:

- Do not merge the diff.
- Refresh a full map through the app's MQTT map channel (manual operator step).
- Retry the overlay only when an overlay is implemented; the shipped bridge
  always reports `static_only`.
- After a local-server cutover, the local MQTT channel would be the intended
  source.

Do not try to repair a stale map by guessing block offsets.

## Direct local TCP `get_map_v1` times out

Some vacuums do not emit protocol-301 map payloads on the direct LAN TCP
channel. This is documented by `KoenZomers/Roborock` and is not a key problem.

Actions:

- Use the MQTT map channel instead.
- Confirm the key is correct only through status RPCs, not repeated map guesses.
- Keep all attempts read-only.

## No map image

Check, in order:

1. Was a 301 map frame decrypted?
2. Did the parser produce `image_content`?
3. Is the private map directory readable by the bridge process?
4. Does `/api/map.png` return a PNG magic header?
5. Does `/api/map-live.png` fall back safely to the last image?

Never publish the image to diagnose it.

## Overlay returns no path points

Design-only: the shipped bridge reports `static_only` and has no path points.

Possible causes:

- The announcement was for a different element generation.
- A page was rejected by validation.
- The robot-only update arrived without a path update.
- The base map is stale.

The safe behavior is a small zero count with a fixed reason, not a fabricated
path.

## Bridge refuses to start

- Confirm only loopback binding is configured; a non-loopback bind requires
  `ROBOROCK_ALLOW_LAN=1` and is unsupported in standalone mode.
- Confirm the local credential is supplied by the environment, an interactive
  prompt, or the configured in-memory socket. The bridge reads no secret file.
- Confirm binding port is free.
- Confirm health reports `write_routes=0`.
- Confirm no secret value appears in startup output.

## A write request is accepted

That should not happen with the shipped bridge. Stop it, confirm you are running
the code in this repository rather than an older private variant, and check that
`POST`, `PUT`, `PATCH`, and `DELETE` return `405`. Do not add an enable flag or
confirmation phrase to restore the old gated-command design.

## `live.json` reports `static_only`

Expected with the shipped bridge. No dynamic overlay is implemented; see
[dynamic overlay](05-dynamic-overlay.md) for the design. `/api/map-live.png`
serves the cached PNG.

## HA REST Supervisor endpoints return 401

Some Home Assistant tokens can call the Core REST API but not the Supervisor
REST proxy. Use the HA WebSocket API `supervisor/api` command for read-only
Supervisor data, or the UI. Do not escalate permissions just for a status check.

## No camera entity for the map

The Roborock integration may expose the map as an `image` entity, not a
`camera` entity. Check Developer Tools → States locally. Do not assume a camera
entity is required.

## Low-RAM board struggles during onboarding

- Pause other heavy add-ons.
- Use an always-on host with at least about 1 GB RAM if possible.
- Expect several onboarding cycles.
- Do not interpret zero query samples as failure while key recovery runs.

## Onboarding sees TLS pinning or proxy bypass

Stop. Do not patch or bypass the client. Reassess the certificate/DNS path with
the operator.

## DNS resolves locally but not from the vacuum

- Verify the IoT VLAN uses the intended resolver.
- Some local resolvers ignore routed IoT subnets; add a conditional rule.
- Do not change shared/router DNS without approval.

## HA entity IDs changed after repoint

Restore the HA backup and use the config-entry edit path. Do not rewrite
automations by hand unless the operator approves it.

## Capability summary is unavailable

Some devices do not answer `app_get_init_status`. Treat capabilities as
unknown/false, keep the endpoint read-only, and do not infer features from model
names. Do not retry with write commands.

## Two schedule triggers fire

Immediately disable one path. Home Assistant must remain the single owner of
the configured routine. Voice front ends must be thin and must not schedule.

## Safety scanner fails

Do not share the repository. Review counts by category only; the script
intentionally does not print matched text. Fix the file, rerun the scanner, and
repeat the manual review in [CONTRIBUTING.md](../CONTRIBUTING.md).
