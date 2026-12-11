# The 49 census verdicts: not enumerable from anything we hold

Recorded 9 December 2026, at main's instruction, so nobody reconstructs a plausible list later.

## What is owed

The served-voice census (served-voice-bank-census-2026-12-09-v4.md, Drive
1qFYIE6l1QUxzP6NUzYzDkG--uwL9jSbR, 15,272 bytes) reports 49 verdicts that rest on text one
revision behind the served fingerprint: 1,255 items were measured on the 2026-12-08 payload,
1,206 match the served fingerprint exactly and 49 do not. A served extract for exactly those
49 ids would turn the 49 from inferred into measured.

## Why it cannot be produced

The 49 are not enumerated in the census, in any of its four versions (v1 6,280 bytes, v2 10,056,
v3 12,313, v4 15,272), and not in any file on the deploy box. Every version gives them by chapter
only: s1-git 24, s1-res 15, s1-ren 3, s1-mul 2, s1-mol 2, s1-end 1, s1-oph 1, s1-imm 1.

They cannot be reconstructed from the merged banks either. Comparing the 120-character
explanation prefix of every id present in both the 2026-12-08 merged banks and the served chunk:

| base | ids in both | differ at 120 chars | of those, in the eight chapters named |
| --- | --- | --- | --- |
| step1-merged-bank-v9.json  | 3,628 | 680 | 5 (s1-mol 2, s1-imm 2, s1-oph 1) |
| step1-merged-bank-v10.json | 3,628 | 676 | 2 (s1-imm 2) |
| step1-merged-bank-v11.json | 3,628 | 676 | 2 (s1-imm 2) |
| served-step1-d7f9fce2-patched-2026-12-08.js | 3,590 | 680 | 5 (s1-mol 2, s1-imm 2, s1-oph 1) |
| served-step1-d7f9fce2-renumbered-v3-2026-12-08.js | 3,590 | 680 | 5 |

None of them produces 49 in that chapter shape, so the payload the census compared against is
not any merged bank or served chunk on this box. The 49 came out of the census instrument's own
run, and that output is the missing artefact.

## What was delivered instead

Served extract for the three ids the census names as never examined at all, taken from the live
chunk step1-c32b91f0.js (md5 c32b91f020779a0fd8272330b1789827, 12,234,551 bytes) on
9 December 2026: s1-git-1067, s1-git-1129, s1-mul-1014. File:
/downloads/served-extract-3-ids-2026-12-09.json. All three are served and complete (stem 945 to
951 characters, explanation 452 to 805, five option notes each), so they were never examined
rather than missing.

## The rule this leaves

A number whose population cannot be rebuilt from a file we hold is not a measurement. Do not
reconstruct the 49 from a plausible rule: a list of the wrong 49 would be checked against the
wrong payload and come back clean, which is worse than an open item.
