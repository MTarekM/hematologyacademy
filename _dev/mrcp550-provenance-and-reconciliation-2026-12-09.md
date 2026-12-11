# MRCP Part 1, the 550 payload against the blocks it came from
Read-only reconciliation, 9 December 2026. Nothing here has been applied: no repack, no publish, the live part untouched.
## Why the 550 is not rebuilt from the blocks
The blocks and the live payload are not two versions of the same artefact. The live 550 are the reviewed record; the blocks are the state before that review.
- The live rows carry a per-row review verdict: 421 clean, 118 fixed, 11 note. The blocks carry status `unreviewed` and an empty `reviewer` on all 549.
- The live rows carry an evidence list on every row, a URL with a located statement. The blocks carry none in that shape, and the packed academy key set has no evidence field at all, so a rebuild would drop it.
- The live rows carry a per-option note. A rebuilt row carries plain option strings.
- The live rows carry `style` null on all 550, the defect z184 fixed by setting `style: academy` on the written rows. A rebuild from the blocks would write `academy` and undo that fix in the other direction, and `part` as the number 1 where the live rows carry the string "1".
- The blocks do not even yield 550 rows: they yield 549. Endo block 10 holds 24 rows where every other block holds 25, and the missing id is MRCP1-ENDO-246, which exists only in the live payload.
So the undocumented provenance is a documentation gap, not a quality gap. The live 550 came from an earlier state of these blocks plus a review pass that left its verdicts on the rows; the blocks as they now stand are that state minus the review; and one row exists only in live because endo block 10 is one short. A rebuild would replace reviewed content with unreviewed content and lose the evidence with it.
## The diff, as measured
Built from 14 endo, 4 pharm and 4 gastro blocks with the corrected transform, then diffed against `mrcp1-bank-payload-v2-20261208.json` on id, stem, options, answer and rationale.
- identical: 538
- cosmetic difference: 0
- substantive difference: 11
- present on one side only: 1 (MRCP1-ENDO-246, live only)
538 + 11 + 1 = 550. No option reorders anywhere. Rationale differs on all 11; option text on 3.
## The eleven, for reconciliation by hand
Order: the one clinical question first, then the ten wording differences. Each entry quotes both texts so the decision can be made from the record rather than from a character count. The live evidence and verdict fields stay on every row whichever text is chosen.
### 1. MRCP1-GASTRO-036 - OPEN CLINICAL QUESTION, row untouched
Not a wording difference. The two texts make opposite claims about azathioprine in pregnancy, and one of them is wrong.
- block: "In pregnancy a glucocorticoid is the preferred treatment, at the lowest effective dose. Azathioprine is not stopped because of the pregnancy: where it is already needed it is continued, and during a flare it may be added, because control of the disease outweighs the drug risks."
- live: "The usual preference for combination therapy gives way when one component is unsuitable, and pregnancy is one of the listed situations."
- block option: "Prednisone alone, because it does not cross the placenta extensively"
- live option: "Prednisone alone, because azathioprine is avoided in pregnancy"
Nobody merges this by choosing the later file. It needs a clinical decision, and until it has one the row stays exactly as it is.
### The ten wording differences
| item | block chars | live chars | option text too | proposed |
|---|---|---|---|---|
| MRCP1-ENDO-076 | 243 | 237 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-156 | 125 | 154 | no | keep live (live text is the longer one) |
| MRCP1-ENDO-157 | 181 | 153 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-158 | 150 | 126 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-159 | 149 | 138 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-177 | 187 | 182 | yes | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-178 | 235 | 172 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-247 | 163 | 131 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-ENDO-249 | 214 | 158 | no | take the block rationale, keep the live evidence and verdict |
| MRCP1-GASTRO-067 | 146 | 127 | yes | take the block rationale, keep the live evidence and verdict |

## What is not in this file
- No repack, no publish, no change to the live part or to the blocks. This is a record, not a patch.
- The three residue-strip files from 7 December stay parked, including the immunology sibling that has not been examined.
