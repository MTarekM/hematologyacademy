# Deploy record: letters and ordinals payload swap

Parent commit: 4ec35d5
This commit: build id ugx-2026-12-06e, stamped 2026-12-06T15:21:21Z

## What changed
The encrypted payload chunks were rebuilt from the corrected payload, so every file that differs from the parent is either a payload chunk, the chunk index, or the build stamp.

Files deleted (the parent's four payload chunks, replaced by fresh names and IVs):
- 1243d5ed40829f7c.bin
- 4c8595665d51a399.bin
- 8fbcfe0367fae414.bin
- fe61a34f6d28d840.bin

Files added (the replacement chunks, same split: three data chunks plus the single module chunk):
- 04696985fb82265c.bin
- 3cec0b6ec462eac1.bin
- 3d698a06627f1678.bin
- e9dd1bc1f12ee4cf.bin

Files modified:
- meta.json (chunk names and IVs for the four payload chunks)
- build.json (build id and timestamp)
- index.html (build-check stamp only; the entry reference is unchanged)

No application chunk, no entry chunk, no HTML page other than index.html's stamp, and no CSS changed.

## Payload source
Drive file 1A1Kwau71Na57J3KAkbJVP79vtLQVYioB, local copy academy-payload-a4ba331-letters-ordinals-fixed-2026-12-06.json.gz, 22,865,814 bytes. Built with tools/rebuild_payload.py (AES-256-GCM, 6,291,456-byte chunks, key from the vault item "hap-academy-content-key-v2 rotated content key b64").

## What the payload diff is, measured
Comparing the payload this commit serves against the payload the parent commit served (both decrypted with the same key and compared leaf by leaf):
- 636 modules before, 636 after; no module added, removed or renamed
- 375 changed string leaves, spread over 44 modules
- by field: 313 rationale, 57 distractors, 5 explanation

Round-trip check: decrypting the rebuilt chunks yields a payload identical to the source .json.gz with keys sorted, so nothing was lost or reordered in the build.

## Rollback
Revert this commit. It restores the parent's four chunk files and its meta.json, build.json and index.html.
