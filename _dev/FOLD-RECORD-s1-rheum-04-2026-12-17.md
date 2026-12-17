# Fold record: s1-rheum-04 distractor count restored (Step 1)

Dated 17 December 2026. Payload `/downloads/s1-rheum-04-count-restored-9029a5ba-d1688497.json`, 6,297 B,
routed by the parent from the haem-oncology lane with the gate's verdict attached: PARTIAL, 0 fail rows,
27 of 30 checks ran and passed on form, 3 not applicable because the row carries no `source_page`.

## What changed

- Row: `s1-rheum-04`, chapter Musculoskeletal, Skin and Connective Tissue.
- Field: `distractors`, and nothing else.
- `misses the other contraindications` -> `misses two other contraindications`.
- Both strings are the same length (the field is 834 bytes before and after), so the strip that removed the
  count left no byte delta. **A size check would have called this row untouched**; only a field comparison
  finds it. That is the reason this repair exists at all.

## The chunks either side

- Before: `step1-7d6f197d86105ee1.js`, 19,031,312 B, sha256 `7d6f197d86105ee1fa424b4e7bce83b22b708ee8b6d4a3b01e46a8661c671eec`, 5,814 rows.
- After: `step1-6b380b4f53602858.js`, 19,031,312 B, sha256 `6b380b4f53602858…`, 5,814 rows.
- Diff of the two arrays: id sets equal, exactly one row differs, and the differing field set is
  `{distractors}` on `s1-rheum-04`.
- The before chunk stays in the tree and stays served: it is the previous build's chunk and its rollback
  target.

## The pack, rebuilt in the same build

The c:ug-items pack was rebuilt from the new chunk in the same build, as the rule requires. Result: 0 of
2,977 Step 2 CK rows changed, 4,925 rows byte-identical, so the new part (`b2b35fb1c06f0f80.bin`,
2,976,490 B) carries identical plaintext under a new name, because the ciphertext is re-encrypted with a
fresh IV. The Step 1 rows inside the pack are 23 legacy duplicates and are not affected by this fold.

## Served readback, after the build

Read from the origin, not from the worktree:

- `step1-6b380b4f53602858.js` answers at 19,031,312 B, sha256 `6b380b4f53602858…`, 5,814 rows.
- Its `s1-rheum-04` row carries `misses two other contraindications, and a raised alkaline ph…` in the
  `distractors` field a student reads.
- Comparing the served chunk against the previous served chunk: id sets equal, one row differing, field
  set `{distractors}`.

## The deploy that carried it

z876, commit `40327ba`, pushed 09:51:56 EET and built at 09:53. The same commit created this record and
`_dev/FOLD-RECORD-25row-anchor-repair-2026-12-17.md`.

## Fields this record does not carry

The payload's own sha256. The file name carries a fragment (`9029a5ba`) but that is the routing name, not
a hash this lane measured; the payload's bytes were applied through `_dev/ug_serve_2026-12-17.py --update`,
which refuses a payload id the bundle does not carry and reports the changed fields, and the result was
verified against the served chunk as above.
