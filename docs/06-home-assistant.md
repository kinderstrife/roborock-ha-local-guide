# Home Assistant integration

Official documentation: https://www.home-assistant.io/integrations/roborock/

## Role of Home Assistant

Home Assistant is the authority for:

- device state and entity attributes;
- automations and the daily schedule;
- history and dashboards;
- user-facing control.

A local browser bridge or voice front end should read from or call HA, or read
the vacuum directly for map display, but must not become a second scheduler.

## Expected entities

A typical Roborock integration exposes:

- one `vacuum` entity with supported features and fan speeds;
- one `image` entity for the map (not necessarily a `camera` entity);
- `select` entities for cleaning mode, mop mode, mop intensity, dock behavior,
  and selected map;
- `switch` entities for options such as child lock or status indicators;
- `time`, `number`, `button`, `binary_sensor`, and `sensor` entities for timers,
  volume, consumables, and status details.

Entity names may differ. Use the HA UI or the REST API to discover them. Do not
paste full diagnostic dumps into shared documentation.

## Safe discovery pattern

- Use Developer Tools → States to view entity IDs and attributes locally.
- If using the REST API, fetch entities with a token that stays in memory.
- Filter attributes to an allow list before displaying them anywhere.
- Never publish diagnostics containing device IDs, room names, or network data.

## Scheduling rule

Keep one owner for the configured routine. If a separate voice assistant can also
start the same routine, disable one trigger path. Do not rely on “it probably
won’t fire twice”.

## Repointing to a local server

The integration supports a `Manual` region/custom server flow for new setups.
For an existing cloud-backed entry, HA does not expose region changes in the
options flow. The documented choices are:

1. **Remove and re-add**: easiest, but entity IDs and dashboard/history links
   can change.
2. **Edit `.storage/core.config_entries`**: preserves entity IDs, dashboards,
   and history, but requires stopping HA, taking a full backup, and careful
   editing of endpoint fields.

Prefer the file-edit route when preserving automations matters. If safe file
access is unavailable, pause the HA step rather than accepting a clean-slate
re-add.

## Repoint fields

The local server docs describe updating:

- base URL;
- API URL fields under the entry data;
- MQTT URL to the local TLS endpoint;
- username to the local protocol login;
- reauthentication PIN to the local protocol PIN.

Do not store any of these real values in this repository.

## Rollback

- Restore the HA config backup.
- Restore DNS records.
- Re-onboard the vacuum to the original endpoints if required.
- Verify the schedule owner again after rollback.
