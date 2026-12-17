# MRCP sweep ledger, 2026-12-17

The record for anyone reading the deploy history later. Every number here was measured on the served
origin, not estimated. Where a number was published wrongly, both figures are shown side by side.

## Publishes

| build | commit | rows folded | pack rows | MRCP1-PHARM | MRCP2-PHARM | part |
|---|---|---|---|---|---|---|
| z834 (before the sweep) | 1d4bec2 | - | 7,177 | 617 | 310 | 9df014e74301d1f1.bin, 2,153,936 B |
| z835 | 336e894 | 232 | 7,409 | 849 | 310 | 9b5b6c0c394b9d2f.bin, 2,231,994 B |
| z836 | 1695c5d | 240 | 7,649 | 1,025 | 374 | 8656b7ce5e585f81.bin, 2,313,814 B |
| z837 | a2735f5 | 240 | 7,889 | 1,265 | 374 | 05ca8c7e427e1940.bin, 2,385,450 B |
| z838 | 98314bd | 240 | 8,129 | 1,505 | 374 | ed26fba23dac7277.bin, 2,459,470 B |
| z839 | aafdf08 | 78 | 8,207 | 1,583 | 374 | bba9a719519ea0bd.bin, 2,480,837 B |
| z840 (withdraw) | 5195f1e | -14 | 8,193 | 1,583 | 360 | 302cebd91da98880.bin, 2,474,244 B |
| z841 | 59deb0e | 3 | 8,196 | 1,583 | 363 | 5b69068864624db1.bin, 2,475,756 B |
| z842 | 9b58330 | 12 | 8,208 | 1,583 | 375 | 9aae58d4b5a69fa8.bin, 2,482,395 B |
| z843 (withdraw) | 45c709f | -2 | 8,206 | 1,583 | 373 | 0dfef36d12e6f3ff.bin, 2,481,395 B |

## Correction carried in the z836 commit message

The z836 commit message says "MRCP1-PHARM 849 -> 1,103" and "MRCP2-PHARM 310 -> 410". Both are wrong.
They were estimates written before the served part was read back.

| figure | what the commit message says | what the served part measures |
|---|---|---|
| MRCP1-PHARM after z836 | 1,103 | **1,025** |
| MRCP2-PHARM after z836 | 410 | **374** |
| pack rows after z836 | 7,649 | 7,649 (correct) |

Do not quote 1,103 or 410. The served part 8656b7ce5e585f81.bin holds 7,649 rows: 1,025 MRCP1-PHARM,
374 MRCP2-PHARM.

## What was refused, and why

Fourteen pharmacology blocks (BS, CE, CF, CG, CH, CI, CJ, CK, CL, CM, CN, CO, CP, CQ) were fetched from
a Drive folder and refused because their sha256 is not the manifest's payload_sha8: pre-repair revisions
from a folder last uploaded before the 2026-12-14 13:28 source repair. Never folded. The lane's own
copies, delivered later, match the manifest and fold in the next batch.

Eighteen blocks (EB to ES, 216 rows, ids 1572 to 1787) are named by the manifest and were not held by
this lane at all. Not folded, listed as not on disk rather than skipped in silence.

## The pattern the sweep exists to fix

Each lane's served rows were the prefix of what it delivered, and folds stopped without being resumed.
Before this sweep the served MRCP1-PHARM runs were 1-100, 301-307, 311-632, 805-932, 1452-1499 and
1560-1571, and MRCP2-PHARM was 1-307 plus a three-row fragment at 401-403. A fold is a manual,
resumable step and nobody resumed it. Three lanes showed the same shape.

## The sweep's end state, measured on the served part at z839

Pack 8,207 rows. MRCP1-PHARM 1,583 served, ids 1 to 1787, with two holes: 101 to 300 and 675. Both are
ids no payload covers - the pharmacology lane's own chunk declares 675 as a hole. MRCP2-PHARM 374 served,
highest id 472; the absent ids 405, 413, 416, 465 and 469 have no delivered row.

Every id either lane wrote and delivered is served. 111 payloads verified against their manifests on
sha256, byte count and row count; 0 refused in the last three publishes.

## Removal: what the toolchain does today

The fold tool only appends. Removal in this pack is a separate operation with a precedent:
`_dev/withdraw_rheum187_2026-12-12.py` withdrew MRCP1-RHEUM-187 from c:mrcp-items by publishing a new
part built from the served part minus that id, named from its ciphertext sha256, with every other record
proven byte-identical by id and the previous part left served as the rollback.

What that tool does not do: no referential check (nothing verifies another row does not point at the
dropped id), no inverse-patch proof, single id only with DROP as a constant, no measured_build or
measured_at stamp, and it runs neither the meta guard nor the full part pass.

A defect found in the sweep fold's own guard on the same night: its containment check compared rows with
zip(), which stops at the shorter list, so it was exact about changes and silent about length. Fixed in
_dev/fold_mrcp_sweep_2026-12-17.py by comparing by id with an explicit row-count check. The fold never
removes, so no publish is affected.

## The withdraw, z840

Fourteen served duplicates removed from c:mrcp-items, each with its surviving sibling printed by the
tool and checked on the served pack afterwards: 277->410, 411->292, 412->289, 415->304, 417->301,
425->296, 426->402, 429->276, 442->MRCP2-ENDO-065, 451->292, 454->432, 455->414, 456->289,
267->201.

267 was added on the parent's instruction after the withdrawal ledger marked it served_today = no when
the pack serves it (ask "Which of his drugs does haemodialysis meaningfully remove?"). Nineteen of the
ledger's twenty served cells matched the pack; 267 was the one that did not. 278 was left alone: the
ledger's prose flagged it as another lane's row that the duplicate list would have deleted wrongly.

NO ALIAS-MAP ENTRIES were written for any of the fourteen. The parent's decision and its reason: an
alias asserts that a student who answered the dropped row has answered the survivor, which is not
established, and crediting a student with an answer to a question they never saw makes their own review
statistics wrong in a way they cannot detect. Two of the pairs (411 and 451 to 292, 412 and 456 to 289)
would also collide in a map, which keeps the first mapping and silently drops the second.

Measured after the build: pack 8,207 -> 8,193, MRCP2-PHARM 374 -> 360, MRCP1-PHARM unchanged at 1,583,
every dropped id absent, every survivor present, 278 present, previous part still served as rollback.

## After the withdraw: absence has two meanings

A fold rule that reads "absent from the pack" as "fold it" was correct until a row could legitimately be
absent. The z840 withdraw made absence ambiguous - never delivered, or deliberately removed - and the
first dry run after it offered fifteen rows, twelve of them ids that had just been withdrawn. The fold
now takes `--exclude-ledger` (the fourteen z840 ids plus 473) and never folds one, and an extra payload
is named by path and must match its declared sha256.

The list was tested rather than assumed: a payload identical to the 475 row but carrying id 473 offered
zero candidates.

The same shape appeared four times in one night - a screen scoring a row against itself, this fold rule,
the withdrawal ledger that could not tell a withdrawn id from one never delivered, and the coverage
manifest's verdict column. Each compared a thing to a property that can coincide instead of to an
identity, and each was found by a lane reading its own output rather than by a check firing.

## z843: the third withdrawal named had nothing to remove

MRCP2-PHARM-312 is not served, at z841 or z842, so the 312 -> 204 withdrawal was not run: the tool
refuses a drop of an id that is not served, and its survivor 204 is served. 403 -> 294 and 232 -> 295
both ran. Pack 8,208 -> 8,206.
