# Deploy queue, newest decision first

The queue is ordered. A fold happens only from the head of it, only in a window main
authorises, and only with the pre-push check run on the exact candidate.

## 1. z946 - page_pin fold and the boot-map correction  (CANDIDATE, committed bbab53c, NOT PUSHED)

Two changes in one build:
  step1-5ba8a365a3371a02.js, 5,871 rows each carrying page_pin against store head 112295a9
    (5,545 pinned, 216 no page key, 110 bare page number), 20,856,599 B
  index.html's import map, both alias values now naming ./assets/index-Bz-b-Tc6.js, the entry
    the page loads, instead of index-live.js
  plus the regenerated records and the page's byte figure recomputed from the two chunks.

Pre-push check on this exact candidate: BOOTMAP OK, 11 files named, 11 fetched, 0 failing,
11 of 11 at committed byte count, VERDICT PASS, scope signed-out only.

## 1b. Bank block on both halves of the USMLE bank  (RIDES WITH THE NEXT PUBLISH, committed 29d1766, NOT PUSHED)

Changes no student-visible content, so it does not take a slot of its own: it rides with
whatever publishes next. Built on main's instruction of 19 Dec 10:41.

The bank is served twice in two encryption shapes and neither artefact said the other
existed, so audits ran over the plaintext half and reported on a bank that is 60.7 per cent
of what is served. Each half now names the other, in the artefact itself.

  s2data-3151af8126c91c65.js  window.__S2DATA_BANK={"bank":"c:ug-items","half":"plaintext",
    "rows":2977,"id_prefix":"s2ck-","sibling":{"key":"c:ug-items","bin":"5f5827254d2c3ab8.bin",
    "rows":1925,"rows_total":4902,"id_prefix":"S3-"},"build":"z944"};  then the unchanged
    window.__S2DATA=[...].  Rows byte-identical to the served chunk; one assignment added.

  meta.json, on the c:ug-items entry: "bank":"c:ug-items","half":"encrypted","rows":4902,
    "id_prefixes":["S3-","s2ck-"],"sibling":{"key":"s2data",
    "bin":"s2data-3151af8126c91c65.js","rows":0,"rows_total":2977}

READING THE BLOCK: rows is the artefact's own row count. sibling.rows is the rows the sibling
holds that this artefact does not carry - 1,925 on the chunk (the step-3 half), 0 on the pack
(the plaintext chunk is a strict subset). sibling.rows_total is the sibling's own count.

EVERY NUMBER IS DERIVED AT FOLD TIME, NONE TYPED: the pack is decrypted and counted in the
writer (_dev/bank_block_2026-12-19.py), the chunk read and counted, and the writer refuses if
any id in the chunk is absent from the pack. A block that says 2,977 while the chunk holds
another number cannot be produced by it.

VERIFIED: node evaluates the new chunk, window.__S2DATA identical to the served array; meta.json
parses with 985 entries of which exactly one changed and stays on one line; index.html names the
new chunk once, old chunk retained; release gate PASS on this tree, the bank rendered. Label not
bumped - the publish step owns that.

WHEN THIS PUBLISHES: re-run the pre-push check on the new tip, because the candidate is no longer
the tree bbab53c was checked on.

## 1c. Records that name a build: one build per file  (RIDES WITH THE NEXT PUBLISH, not built)

served-bank.json and banks.json each carry TWO build fields that use the same word for different
things. The writer's own stamp is {'build': ship_build, 'measured_from_build': build}: "build" is
the label being shipped, "measured_from_build" is the build that was measured at the origin. Two
fields carrying the same word is exactly how a file comes to say z944 over z946 bytes, and it is
the reason for the rename rather than just the rename itself.

THE LIVE FILE IS KNOWN WRONG from z946 until this ships. Served 19 Dec: "build":"z944",
"measured_from_build":"z944", "bank":"step1-5ba8a365a3371a02.js" at 20,856,599 B - which is the
z946 chunk; at z944 the origin served step1-3d7838090e74991e.js (checked in e13f2c5's index.html).
Its banks.s2ck still names s2data sha aed005fb, the z944 chunk, and its derived_from says "one pass
over the origin at build z944 ... measured from the fetched bytes", which cannot be true of a chunk
the origin was not serving then. It was last written in bbab53c, the candidate commit, before the
label moved. A lane reading it before this fix ships should distrust the top-level build and read
the chunk name and sha instead.

FIX: drop "build"; keep "measured_from_build" as the only build; add
"describes":{"chunk":...,"sha256":...,"bytes":...,"rows":...} so the record names the bytes it
measured; regenerate at publish from the origin AFTER the build lands, never before; and put both
files on the publish checklist beside version.json so they cannot drift again.


### 1c additions, 19 Dec 11:01

  a. DELETE s2data-3151af8126c91c65.js. It is a dead intermediate of mine: written at 10:45 with the
     block stamped build z944, regenerated at 10:47 as 1dd61ca4 once the label moved, committed in
     29d1766 and superseded by 6f7e01c before the push. It was never the pointer in any pushed
     commit, so it was never the served chunk - but it is fetchable, and it differs from the live
     chunk by one byte at offset 214, the build string, which is a trap for any lane that reads a
     chunk name. aed005fb STAYS: that one was served at z944 and is the one-step rollback - it is
     NOT a dead intermediate and must not be deleted by the same reasoning. The distinction to keep:
     a file that was once the served pointer is rollback and is retained; a file that was never the
     pointer in a pushed commit is a dead intermediate and goes.
  b. served-bank.json and banks.json are the two files that need 1c. meta.json needs nothing: at the
     origin it carries 0 occurrences of aed005fb and 1 of 1dd61ca4, so the old name is not in it.
     The disagreement is across three files, not inside one.
  c. THE HASH SWEEP GOES ON THE PUBLISH CHECKLIST. Re-run at z946 on 19 Dec: 985 files fetched and
     hashed, 985 clean, zero sha mismatches, zero size mismatches, 0.32 GB in 13 seconds at 12
     concurrent fetches. The 34 mismatches of 16 Dec were all dl: and are gone because that family
     was rewritten and meta regenerated with it - closed by being rebuilt, not by being fixed, which
     means the class reopens on the next rewrite of that family. 13 seconds is not a cost argument.


### 1d. Fold preconditions: a verdict belongs to the bytes it was made on  (RIDES WITH THE NEXT PUBLISH)

Two preconditions the fold does not currently check, both of which shipped a defect class this week:

  1. ROW SHA. Each row in a payload carries, or is accompanied by, the sha of the row as gated. The
     fold compares it against the row it is about to write and stops on a difference. The writer lane
     withdrew a payload for exactly this - a note field added inside a row after the gate ran, so the
     verdict described bytes that no longer existed. The general form costs the same as the narrow
     key-ratio form and covers it as one instance.
  2. RECEIPT LEDGER. A payload is RECEIVED only when a file with its sha is in the handover directory,
     and FOLDED only when a read-back from the built chunk finds every one of its ids. A publish
     refuses when a payload another lane recorded as gated is in neither state. This is the check the
     MSK block needed: it was gated at sha 7463170f and never reached this lane at all, and nothing
     between the gate and the publish was in a position to notice. The MSK payload stopped with main,
     who read it as delivered and never handed it on - so the ledger's job is to make a payload that
     sits in neither state visible at the publish rather than at another lane's measurement.
     EACH STATE NAMES WHO RECORDED IT AND WHEN. "Gated by another lane" with no name is exactly how
     a payload sits in neither state while two lanes each believe the other has it; main's own would
     have read "gated by the writer lane 19 Dec 10:50, received never".

## 2. MRCP2-PHARM 170-265 key-position reshuffle, v2  (QUEUED behind z946)

  file     mrcp2-pharm-170-265-KEYPOS-reshuffle-v2-2026-12-19.json, 591,142 B
  manifest sha256 9f63069081429a42bbbd58e13a1b1ec6996a56b13f0aae56fcbc1d18ef63a577
  96 rows, options and distractors segments permuted together, letters re-emitted A to E,
  answer re-indexed, every other field byte-identical.
  Key positions A 16, B 21, C 24, D 18, E 17; longest same-key run 96 before, 3 after.
  Gated on n161 at v202 with zero fail rows; the gate's note-index check read the
  distractors string on all 96 and failed none.

  ARRIVED 19 Dec 10:15 as attachments and verified on arrival, not by name:
    mrcp2-pharm-170-265-KEYPOS-reshuffle-v2-2026-12-19.json  591,292 B
      sha256 f5c70c6500ad2436a895af79ebf34324238edd1adb49eb11e1bd111d7fc31fd0
    mrcp2-pharm-170-265-KEYPOS-manifest-v2-2026-12-19.csv    68,509 B
      sha256 9f63069081429a42bbbd58e13a1b1ec6996a56b13f0aae56fcbc1d18ef63a577
  Checked against the served image myself: 96 items, all 96 present in the served MRCP pack,
  none missing, and zero fields differ outside options, answer and distractors - so "every
  other field byte-identical" holds. Distractors carry A to E in order on all 96 rows,
  matching the option count. Answer index distribution 0:16 1:21 2:24 3:18 4:17, longest
  same-answer run 3 in file order.
  The payload also carries row_diffs for the 3,596-row served base it was built on; that is
  context, not a second fold - the fold is the 96 items.

### SUPERSEDED - MUST NOT BE FOLDED

  mrcp2-pharm-170-265-KEYPOS-reshuffle-v1 and its manifest: WRONG SHAPE, superseded 19 Dec.
  v1 moved the options but not the lettered notes. The served row carries no option_notes
  field - it carries one lettered distractors string built from the notes at z917 - so
  folding v1 as instructed would have left the letters pointing at the wrong options.
  Caught before anything folded. If v1 appears in any queue, handover or script, it is
  dead: do not fold it, do not repair it in place, use v2.

## 3. Browse-by-Source warning removal  (PARKED, not queued)

Prepared and gated offline (chunk edit plus an entry rename), then parked when the user
asked for Task 2 to take priority. Not part of any release until main says so.
