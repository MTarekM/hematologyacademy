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

## v1.1: changes and rows are two fields

One change, from the writer lane that had to populate the field for the first time. `count` was one name for two
quantities: the Step 2 CK blocks are 31 field-level changes over 24 rows, the Step 1 blocks are 1 over 1. So on one
family `count` meant patches and on the other it meant rows, and a payload that declared 31 would have been read as
31 rows on a family where the two differ.

v1.1 replaces it with `changes` (field-level changes) and `rows` (distinct rows touched), both required, and the
applier asserts each against the body independently: applied changes against declared changes, distinct ids against
declared rows. Plus the check that would have caught the original confusion in one line: **changes < rows cannot be
true**, so it is exit 3 with both numbers named.

Selftest, eight cases, from the committed file: the CK payload as delivered (delta +19, 31 changes over 24 rows),
applied_to pointed at the served chunk (exit 3 on the tip), Step 1 with an empty strip list (exit 3 on fact_source),
the same with the strip declared (strips the field from the incoming item), path addressing on options[N],
applied_to null at authoring (filled from the tip, delta +10), changes < rows (exit 3), and changes one short of the
body (FAULT, exit 1).

The lesson is the one this schema exists for, found inside the schema: a field whose name does not say which
quantity it holds will be filled two ways by two lanes, and both will look right.

## v1.2: ops, then the totals

`ops {add_rows, patch}` per-operation counts, `count` the total field-level changes (must equal add_rows + patch),
`rows` the total distinct rows touched. Block 1 is {add_rows: 4, patch: 1}, count 5, rows 5: a block that mixes an
add with a patch cannot say what it does in one total.

The applier checks the payload's own arithmetic FIRST, before it opens a chunk: ops must sum to count, and count must
be at least rows. Then it applies, and then checks the body against the declaration: applied adds against ops.add_rows,
applied patches against ops.patch, their sum against count, distinct ids against rows. A payload that disagrees with
itself fails on arithmetic, which is the cheapest failure there is and the only one that costs nothing to catch.

Ten selftest cases now, all from the committed file: the CK payload as delivered (delta +19, 31 patches over 24 rows),
applied_to at the served chunk (exit 3), Step 1 with an empty strip list (exit 3), the same with the strip declared,
path addressing on options[N], applied_to null at authoring (filled from the tip), count < rows (exit 3), count one
short of the body (FAULT), ops.patch one short of the body (FAULT), and an add_rows block.

The wrapper is done at v1.2. The lane stays empty until a push.

## v1.3: expect, and two additions that are not fields

`expect` is required and is `absent` or `applied`.

- `absent`: the repair has not been applied; every patched field must still differ from its after-value. If any row is
  already in its after-state the applier exits 3 naming the rows. That is a second application of an applied repair,
  and it passes every before-value guard because the after-values satisfy them too.
- `applied`: the repair is in place and the run is a verification. Rows not in their after-state are exit 3. Nothing
  is written.

This exists because it happened twice in twenty minutes on two lanes: a 96-row key-position payload re-applied on top
of itself, and an MRCP lane about to re-cut three tranches z941 had already fixed. The first was caught only because
the changed-row count came back 0 instead of 96.

### Receipt shape (schema field `receipt_shape`)

Every measurement records `artefact_id`, `fetched_at`, `build`, `rows`, `sha256` - the part it was taken against and
when. A census without them is a claim about an unknown part at an unknown time, which is how a pre-z940 part was
measured this morning while the lane's own log held the fix.

### folded-query.py

`python3 _dev/folded-query.py <keyword> [--since '3 days ago']` answers "what has this lane folded for this family" from
the git log, matching all tokens of the keyword. Run against `pharm-170` it returns d4232a0 ("z940: MRCP2-PHARM 170-265
re-keyed") and today's no-fold record. That one line is the query that would have prevented both near-misses.

### Selftest

Thirteen cases now, from the committed file. 11: `expect=absent` on a row already in its after-state, exit 3 naming
the row. 12: `expect=applied` on the same row, verified, nothing written. 13: `expect` missing, exit 3.
