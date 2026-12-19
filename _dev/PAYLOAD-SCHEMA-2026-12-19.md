# Payload schema v1: derived_from, applied_to, build_strip_fields

Written 19 December after two payload-schema defects reached the applier from two different writers in one day.
Both were caught by the fold, not by a review, and both will recur until they are properties of the payload.

## The three fields

- `derived_from` {chunk, rows, sha256} - the chunk the writer read when it built the payload.
- `applied_to` {chunk, rows, sha256} - the chunk the applier must find at the tip. A mismatch is a refusal.
- `build_strip_fields` [] - fields present in the payload that must NOT reach the chunk.

Plus `family`, `op` and `count`, which were already in every payload.

## Why each one exists

**applied_to.** Step 2 CK block 2 named base_chunk s2data-1dd61ca4ebfab210.js at 2,977 rows; the lane tip was
ebbd286cc500e238 at 2,996. Nineteen rows of drift. Step 1 HOC batch 5 named step1-5ba8a365 at 5,871 items; the
tip was 2486ed3f at 5,881. Ten rows. The before-values held only because they were asserted on the tip, which
was luck of ordering rather than design. A payload that names only the chunk it was derived from is one row
behind and does not know it.

**build_strip_fields.** fact_source arrives in a Step 1 payload because the gate reads it, and no served Step 1
row carries one. The strip lived in an applier, so an applier written next week by someone who has not read this
ledger puts the field into the chunk. No gate catches it: the gate reads the payload, the student reads the chunk.
The family table in the schema (usmle_step1 -> fact_source) is what makes an empty list a refusal rather than a
default.

**Path addressing, not leaf names.** Three of the 38 patches in the CK block addressed options[4], options[1] and
options[3]. An applier that reads the field name as a row key finds nothing and drops all three as before-mismatch,
which looks exactly like the guard working. The applier resolves the path.

## What the applier does, in order

1. Requires derived_from, applied_to, build_strip_fields, family, op, count. Missing any: exit 3.
2. Requires an explicit tip (--tip or ACADEMY_TIP) and refuses if applied_to names anything else. The applier does
   not guess which chunk is the tip.
3. Refuses if build_strip_fields misses a known strip field for the family.
4. Reports the derived_from -> applied_to row delta on every run, pass or fail.
5. Asserts every before-value exactly on the tip, addressed by path. A mismatch is a drop that goes back to the
   writer, not a warning.
6. Strips build_strip_fields from the incoming items and from the rows before writing.

## Files

- `_dev/payload-schema-2026-12-19-v1.json` - the schema and the family strip table. Copy also at
  /downloads/foldtools/ where the appliers live.
- `_dev/applier-2026-12-19-v1.py` - the applier. `--selftest` runs five cases: the CK payload as delivered (reports
  the 19-row delta), the same payload pointed at the served chunk (exit 3 on the tip), the Step 1 payload with an
  empty strip list (exit 3 on fact_source), the same with the strip declared (strips the field from the incoming
  item), and path addressing on options[N].
