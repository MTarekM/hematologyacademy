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

## 2. MRCP2-PHARM 170-265 key-position reshuffle, v2  (QUEUED behind z946)

  file     mrcp2-pharm-170-265-KEYPOS-reshuffle-v2-2026-12-19.json, 591,142 B
  manifest sha256 9f63069081429a42bbbd58e13a1b1ec6996a56b13f0aae56fcbc1d18ef63a577
  96 rows, options and distractors segments permuted together, letters re-emitted A to E,
  answer re-indexed, every other field byte-identical.
  Key positions A 16, B 21, C 24, D 18, E 17; longest same-key run 96 before, 3 after.
  Gated on n161 at v202 with zero fail rows; the gate's note-index check read the
  distractors string on all 96 and failed none.

  THE FILE HAS NOT REACHED THIS LANE YET. It is not in /downloads and not in Drive under
  either name; it lives in the MRCP2-PHARM lane's workspace. Ask for it as an attachment
  before this fold, and verify its sha256 against the manifest above on arrival.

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
