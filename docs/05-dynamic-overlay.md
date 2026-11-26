# Dynamic map overlay

> Status: design document only. The shipped bridge in
> `bridge/readonly_bridge.py` returns a fixed `static_only` summary and serves
> the cached PNG. Nothing below is implemented in the public repo.

## Goal

Show a fresh robot position and cleaning path without repeatedly downloading a
full map and without cloud traffic. The overlay uses only read-only RPCs that
the official app already issues without security material.

## Commands

| RPC | Purpose |
| --- | --- |
| `get_dynamic_map_diff` | Announce changed elements and often include an inline page plus robot-only blocks. |
| `get_dynamic_data` | Fetch subsequent pages for one element generation. |

Both are GET-style reads. No cleaning, docking, scheduling, or settings command
is involved.

## Upstream building blocks

The `python-roborock` project provides wire models, block framing, and page/merge
planning helpers:

- `DynamicMapDiffResponse`, `DynamicDataResponse`, `DynamicMapResult`;
- `split_map_file`, `find_block`, `decode_nonce_table`;
- `ElementState`, `DynamicPage`, `reconcile_announcement`, `plan_page_merge`.

Those helpers deliberately stop before whole-map orchestration and byte
merging. A local overlay layer must supply that part.

## Merge model

1. Read the newest saved static map that is not itself a derived live map.
2. Decode its nonce table and initialize path state from the existing path
   block count.
3. Call `get_dynamic_map_diff` with the base map nonce.
4. If the response is not for that map nonce, return `stale_base_map` and leave
   all output files untouched.
5. Merge robot-only blocks for pose/angle updates.
6. For the path element:
   - validate page content before advancing a cursor;
   - append or replace path points and parallel mop flags together;
   - refetch announced unread pages with `get_dynamic_data`;
   - cap the number of pages per refresh.
7. Render a derived map to private files only.

## Safety rules

- A rejected page must not advance a logical offset.
- A generation reset with a replacement path larger than one page should return
  `full_map_required`; do not try to rebuild it from many speculative pages.
- Floor-plan, nonce-table, and digest blocks are preserved.
- Failures leave the last rendered image in place.
- The public-facing summary contains only counts and fixed reasons, never
  nonces, bytes, keys, addresses, or IDs.

## Safe summary fields

```json
{
  "ok": true,
  "reason": "updated",
  "robot_updated": true,
  "path_points_added": 12,
  "pages_fetched": 1,
  "skipped_elements": []
}
```

## Fresh base requirement

The overlay cannot repair a stale base by itself. When every cached map returns
`stale_base_map`, a fresh full map is required from the MQTT map channel. After
a `local_roborock_server` cutover that channel is local, so fresh base maps
become cloud-free. Before cutover, use the read-only capture flow in
[map capture](04-map-capture-and-decode.md).
