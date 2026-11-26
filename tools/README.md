# Offline tools

These tools are optional and operate only on local files or on traffic an
operator already routes through a proxy. The scripts make no outbound requests,
never print private values, and never write into this repository.

| Tool | Purpose |
| --- | --- |
| `decode_map.py` | Decrypt, decompress, and render saved V1 map frames into private PNG files. |
| `key_handoff.py` | Serve a local credential once over a mode-`0600` Unix socket, in memory only. |
| `mitm_addon.py` | Sanitized mitmproxy add-on that reports counters only, with no captures or values. |

Install dependencies in a private virtual environment:

```sh
python3 -m pip install -r tools/requirements.txt
```

Run all offline checks:

```sh
python3 tools/decode_map.py --self-test
python3 tools/key_handoff.py --self-test
python3 tools/mitm_addon.py --self-test
```

See [map tools](../docs/12-map-tools.md) for frame layout, privacy rules, and the
offline round-trip proof.
