# Deploy z215, 10 December 2026 03:32 UTC

## What this push is

The item merge that was prepared as z214, plus one field removal on every served surface: `option_notes`.

The merge itself is unchanged from the z214 candidate: 4,513 Step 1 items, the 56-item rebuild block, the three w9 blocks and the block 21 additions, with the 122-id retirement filter applied at the merge input and on the built chunk, and no MSD-cited item in it.

## What this push is not

**This push does not close the answer-key leak, and nothing in it should be described as doing so.**

The served Step 1 chunk is loaded by a plain synchronous script tag in index.html, before a question is drawn, and every item in it carries:

- `answer`, the index of the key, on 3,948 of 3,948 items in the served z213 chunk and 4,513 of 4,513 in this one
- `explanation`, the rationale, which names the correct option, on every item
- `distractors`, five notes aligned one for one to the options, where the note at the keyed index affirms and the other four refute, on 3,248 items in z213 and 3,737 in this build

A student who opens the developer console on any page reads the key from any of those three fields. Stripping verdict words never touched that, because a note that affirms its own option identifies the key without using a verdict word.

## What the removal does

`option_notes` was a second copy of the five aligned notes, and the UI never read it: zero references in the 10.8MB UI bundle at assets/App-108b08ab.js and zero in the shell bundle at assets/index-c90254ab.js. It is removed from:

| surface | items | items carrying option_notes before | after |
| --- | --- | --- | --- |
| step1-0e47f28d.js (Step 1 chunk) | 4,513 | 3,737 | 0 |
| c:ug-items (Step 2 CK + Step 3) | 4,469 | 83 | 0 |
| c:mrcp-items (MRCP Part 1 + Part 2) | 4,137 | 0 | 0 |

Every other field on every item is byte-identical: the ids and their order are unchanged, and a field-level comparison shows zero items differing by more than the removal on both the chunk and the part. Nothing visible changes, because nothing rendered the field.

## The split, approved as its own piece of work

The fix is a questions/answers split: the served item keeps `id, n, stem, ask, options, topic, tag, chapter/section/group, source`, and `answer`, `explanation` and `distractors` move to an answers surface the app fetches when the student submits. The app stops reading them off the item.

Written down here because it is the honest scope of the claim: **the split means the key is not present before an answer, and reading it takes a deliberate extra request. It does not make the bank cheat-proof.** The app grades in the browser, so a student who answers one question can fetch the answers surface and read it. Grading on the server is the only thing that closes it, and that is not what is being built now.

## Files

- chunk `step1-0e47f28d.js`, 13,374,890 bytes, sha256 `b3d17e2a5433642768fbb3765892c464d8c303524f590a04174def527a2a7a1b`, 4,513 items
- registry `registry-893a277f.js`, 4,513 items
- index.html: ha-build z215, names both files above
- version.json, build.json: z215
- part `c:ug-items` → `c3000d89e32edecd.bin`, 2,535,655 bytes ciphertext, sha256 `c3000d89e32edecd068d8c263cd41141f1bb4680ce20da6182bdc17cccb26c3c`, plaintext sha256 `42eaf3540cc55492fa18e6e7875c5c2103edf0931c4b95fba993e17c3756168e`, 4,469 items
- meta.json carries the new part row

Gates on the packed chunk before the push: `dev/check_retired.py check` clean (0 retired ids, 0 reused retired numbers), `dev/check_sources.py check` clean (0 MSD-cited).
