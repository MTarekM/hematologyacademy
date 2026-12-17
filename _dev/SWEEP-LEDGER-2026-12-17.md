# MRCP sweep ledger, 2026-12-17

The record for anyone reading the deploy history later. Every number here was measured on the served
origin, not estimated. Where a number was published wrongly, both figures are shown side by side.

## Publishes

| build | commit | rows folded | pack rows | MRCP1-PHARM | MRCP2-PHARM | part |
|---|---|---|---|---|---|---|
| z834 (before the sweep) | 1d4bec2 | - | 7,177 | 617 | 310 | 9df014e74301d1f1.bin, 2,153,936 B |
| z835 | 336e894 | 232 | 7,409 | 849 | 310 | 9b5b6c0c394b9d2f.bin, 2,231,994 B |
| z836 | 1695c5d | 240 | 7,649 | 1,025 | 374 | 8656b7ce5e585f81.bin, 2,313,814 B |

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
