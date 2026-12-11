# The 8 December staged diff, censused against the served bank

9 December 2026. Asked before applying the diff: is it already in the served bank.

## The two inputs, recomputed rather than trusted

source: `mrcp1-bank-payload-v2-20261208.json`, 550 items, written 12:01:21 on 8 Dec, Drive `1vI4nQ2spklQ0CW5xkFPyPSMkXGLsH6Yd`.
target: `mrcp1-bank-payload-20261208-549.json`, 549 items, written 14:17:43 on 8 Dec, Drive `1vbIf_Ns0rB-xs9RRR4bsxQKJ6bC3-9sr`.
served: `c:mrcp-items` -> `0440e45073c921e2.bin`, 4,059 items, read 9 Dec 17:54.

Recomputed from the two files: 72 ids changed, **96 field changes**, not the 106 the record states. By field: evidence 72, source 9, rationale 11, options 3, ask 1. One id retired in the target: `MRCP1-ENDO-246`.

## The census

| result | ids |
|---|---|
| already at the target | 0 |
| still at the source | 14 |
| mixed, at neither | 1 |
| evidence-only, unobservable in served bytes | 57 |

So the diff is **not** already applied. 15 ids carry a change the served schema can hold, 14 of them still at source and 1 at neither.

The other 57 changed on `evidence` alone. `evidence` has no home in the served schema, so those 57 changes cannot reach a student whatever is done with them; they matter to the bank and the manifest, not to the site.

## The 15 ids that need a decision

| id | state | fields |
|---|---|---|
| `MRCP1-ENDO-076` | AT SOURCE | rationale |
| `MRCP1-ENDO-121` | AT SOURCE | source |
| `MRCP1-ENDO-156` | AT SOURCE | source,rationale |
| `MRCP1-ENDO-157` | AT SOURCE | source,rationale |
| `MRCP1-ENDO-158` | AT SOURCE | rationale |
| `MRCP1-ENDO-159` | AT SOURCE | rationale |
| `MRCP1-ENDO-177` | MIXED | rationale,options |
| `MRCP1-ENDO-178` | AT SOURCE | source,rationale |
| `MRCP1-ENDO-213` | AT SOURCE | source |
| `MRCP1-ENDO-247` | AT SOURCE | source,rationale |
| `MRCP1-ENDO-249` | AT SOURCE | rationale,ask |
| `MRCP1-GASTRO-036` | AT SOURCE | source,rationale,options |
| `MRCP1-GASTRO-050` | AT SOURCE | source |
| `MRCP1-GASTRO-067` | AT SOURCE | rationale,options |
| `MRCP1-PHARM-024` | AT SOURCE | source |

`MRCP1-GASTRO-036` is in the list and stays parked on the standing order. `MRCP1-ENDO-177` is the one mixed row: the served explanation is a third text, neither source nor target, with units restated differently, and the served options match neither file, so it takes a decision and not a patch.

## The held field, checked

No item in either payload carries a `held` field: 0 of 550 and 0 of 549. `MRCP1-ENDO-250` and `MRCP1-GASTRO-039`, the two the record calls held, carry none in either file, and all 549 target items carry `review` instead. The premise is right and stronger than stated: the payload does not carry the held field at all, so a held item is indistinguishable from any other to anyone reading the payload.

## What to apply

A filtered patch of the 15 ids, not a replay of the 72. The 57 evidence-only ids would change nothing a student reads, and replaying them would create the appearance of a deploy without a change. Apply the 14 at source, decide ENDO-177, leave GASTRO-036 parked.

## One count that matched by coincidence

Earlier the same evening I found 72 of the 900 imported items differing from the served bank on option order and answer, all pure permutations with the correct text identical on 72 of 72. That is a different 72: those are `pst-`/`onex-`/`pm-` ids whose options were reordered after the 7 Dec map, and none of them is in this diff. The shared number is a coincidence, which is why the census was run per id against the diff's own target instead of inferred from a count.
