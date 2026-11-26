# Security policy for this guide

## If sensitive data is found

If a key, token, identifier, capture, or map ever appears in this repository:

1. Do not share the repository link further.
2. Treat the material as exposed and rotate/replace it at the source.
3. Rewrite Git history or recreate the repository from clean commits.
4. Re-run all checks before sharing again:

   ```sh
   python3 scripts/check_public_safety.py
   python3 scripts/check_bridge_sync.py
   python3 bridge/readonly_bridge.py --self-test
   python3 tools/decode_map.py --self-test
   python3 tools/key_handoff.py --self-test
   python3 tools/mitm_addon.py --self-test
   ```

## What belongs here

Only sanitized documentation, placeholders, and generic reference code.

## What does not belong here

- Real credentials of any kind.
- Real device, account, network, or room identifiers.
- Decrypted maps, map bytes, packet captures, or logs.
- Any file that could identify a private home network or the people in it.
