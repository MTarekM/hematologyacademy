# The c:ug-items pack is not the Step 1 bank, and its 23 Step 1 rows are stale in two fields

Measured on the served bytes at 16:28, 2026-12-14, at build z556: pack `7346808e8e7b2663.bin` 4,835 rows,
`s2data-ae35f3c4805daa4c.js` 2,887 rows, `step1-510a9b22997e0076.js` 5,615 rows.

## What the pack holds

  * 2,887 ids that are exactly the s2data id set - every Step 2 CK item, and no others from that bank
  * 1,925 ids prefixed `S3-` (a Step 3 set that no plaintext chunk in the tree carries)
  * 15 `s1-legacy-*` and 8 `s1-pat-*` ids: 23 stray Step 1 rows
  * 4,835 total

So `assert_pack_after_values` compares Step 2 CK against its pack and that comparison is exact: 2,887
shared ids, 9 fields, 0 disagreements at z556. It has never been able to check Step 1, because there is no
Step 1 pack. Three publishes in a row moved the pack while the Step 1 chunk stayed byte-identical, and that
is the pack being repacked around banks that are not in it.

## The 23 stale Step 1 rows, left in place on purpose

They are a known stale copy, which is a fact; an unknown one is a bug. If a future comparison reports a
Step 1 mismatch between the pack and the chunk, check this list before spending an hour on it. The chunk is
what a student reads; the pack's Step 1 rows are not read by the app.

  s1-legacy-0126  step  pack=1  chunk=null
  s1-legacy-0130  step  pack=1  chunk=null
  s1-legacy-0132  step  pack=1  chunk=null
  s1-legacy-0138  step  pack=1  chunk=null
  s1-legacy-0180  step  pack=1  chunk=null
  s1-legacy-0181  step  pack=1  chunk=null
  s1-legacy-0182  step  pack=1  chunk=null
  s1-legacy-0183  step  pack=1  chunk=null
  s1-legacy-0184  step  pack=1  chunk=null
  s1-legacy-0189  step  pack=1  chunk=null
  s1-legacy-0190  step  pack=1  chunk=null
  s1-legacy-0192  step  pack=1  chunk=null
  s1-legacy-0193  step  pack=1  chunk=null
  s1-legacy-0194  step  pack=1  chunk=null
  s1-legacy-0195  step  pack=1  chunk=null
  s1-pat-4337  sec  pack=null  chunk=ug
  s1-pat-4338  sec  pack=null  chunk=ug
  s1-pat-4339  sec  pack=null  chunk=ug
  s1-pat-4340  sec  pack=null  chunk=ug
  s1-pat-4341  sec  pack=null  chunk=ug
  s1-pat-4342  sec  pack=null  chunk=ug
  s1-pat-4343  sec  pack=null  chunk=ug
  s1-pat-4344  sec  pack=null  chunk=ug

23 rows, 23 differing (id, field) pairs: 15 on `step`, 8 on `sec`. Every other field on those 23 ids agrees.

## What would change this

A Step 1 pack is a decision, not a repair: it would need its own pack entry in meta.json and a fold path
that keeps it in step with the chunk. Until then the Step 1 bank is audited by its own chunk checks and not
by a pack comparison, and no receipt should claim otherwise.
