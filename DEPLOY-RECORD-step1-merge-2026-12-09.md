# Step 1 full merge run, 2026-12-09 14:57

Local commit only. Not pushed: GitHub Pages builds were failing at zero seconds
because the published tree is 1.7 GB against the 1 GB cap. The prune commit
comes first, then this one.

## Files merged, newest per chapter from the shared folder

| file | taken at | sha256 (first 12) | items | replaced | added |
|---|---|---|---|---|---|
| s1-git-frozen-v79.json | 14:52 | a166036ec07f | 340 | 270 | 70 |
| s1-car-items-v29.json | 14:31 | e860876f3a99 | 336 | 246 | 90 |
| s1-end-frozen-v18.json | 11:17 | 8395ab95366a | 205 | 203 | 2 |
| s1-mul-bank-v9-2026-12-09.json | given | 770e67caccb0 | 110 | 110 | 0 |
| s1-derm-items-05131c9d.json | given | 05131c9de25b | 59 | 0 | 59 |
| s1-pathology-bank-v12-2026-12-09-22a1e486.json | 12:36 | 22a1e4866e6b | 33 | 0 | 33 |

Bank 3,630 to 3,884 items: 254 added, 829 replaced, 20 chapters. Every file
carried fact_source on every item; the merge dropped it rather than copying it.

The last merge into the bank before this was z189 at 06:35. Everything the
chapter writers published between then and 14:52 was sitting in Drive.

## Licence strip (dev/strip_served.py)

quoted fragment in source 990 -> 0; Objective build notes 218 -> 0;
per cent/mould 199 -> 0; internal key writer_chapter removed from 110 items;
sidecar rows 990. Items that failed to strip cleanly: 0.

## Pack

step1-13ecd144.js, 13,043,231 bytes; registry-d2080922.js, md5 d208092242d6ab85dda85f1aaed360d6.
Packer gates all PASS: served 3,630 with 2,701 notes, pack 3,884 with 2,955 notes,
added 254, dropped 0, licence gate 0 quoted and 0 fact_source, coherence 0 failures.

## Chapter labels: the picker is not broken

The registry counts promoted labels; the item's own chapter field does not. The
promotion table lives in dev/pack_step1_v2.py (PROMOTE) and relabels Genetics,
Metabolism and Nutrition, Molecular Biology, Antimicrobial Pharmacology and four
others at pack time, plus three legacy ids from Renal to Pharmacology.

So a student sees the registry's promoted labels, and the item field disagrees
with them by design. Biochemistry, Metabolism and Nutrition reading 228 by the
item field against 412 in the registry is the two counters measuring different
things, not a counting bug. If a later change makes the merge promote these
itself, delete the PROMOTE table rather than letting the two disagree.
