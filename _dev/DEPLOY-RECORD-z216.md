# Deploy z216, 10 December 2026 03:39 UTC

Built on top of z215 (4fd9c51). Two content surfaces move: the Step 1 chunk and the c:ug-items part.

## Step 1: 4,513 to 4,522 items

| file | items | new | replaced | already identical |
| --- | --- | --- | --- | --- |
| s1-rebuilds-block-12b | 56 | 0 | 33 | 23 |
| rep_new_items_v2 | 10 | 0 | 0 | 10 |
| rep_new_items_v3 | 10 | 0 | 0 | 10 |
| block21 placental pathology v2 | 3 | 3 | 0 | 0 |
| block24 v2 | 3 | 3 | 0 | 0 |
| block23 | 3 | 3 | 0 | 0 |
| s1-imm-c39 fix v3 | 1 | 0 | 1 | 0 |

9 added, 54 replaced, 23 identical, 85 items relabelled with the served verdict-label rule.

Of the 54 replaced, 32 are the same option set in a new order with the key moved to match (checked: the key text at the old index equals the key text at the new index on all 32, 0 mismatches), 21 rewrite an option, and one is s1-imm-c39.

### s1-imm-c39

The served copy taught that inactivated vaccines need no cold chain, in the explanation and in three distractors. The replacement states the relative advantage only. Cold-chain mentions fall from 8 to 3, and the three are two distractors that name the claim in order to refute it and the stem's premise that the live vaccine needs one.

The keyed option went from 121 characters, the shortest of five, to 146, which ties the longest distractor, so the length cue is gone. Answer stays at index 4. The note at the keyed index argues for its own option; the other four refute theirs. The v7.75 note-index check fails it because that check requires the literal word Holds, which no served item has carried since f9a5382 at 02:14. The instrument is wrong, not the item.

### The distractors panel is re-derived, not carried

The served panel is one string keyed A to E in the old option order. Applying a payload that reorders or rewrites options without rebuilding the panel would leave the panel pointing at the wrong options, which would have hit 53 of the 54 replaced items. The build derives the panel from the payload's notes in the payload's option order, with the label strip and the case left as the notes have it. Proof that this is the rule that built what is live: on all 23 payload items whose options did not move, the derived panel reproduces the served panel byte for byte.

## c:ug-items: 95 of 127 MSD-cited items re-sourced

Four chapter deltas (Gynecology 21, Obstetrics 23, Pediatrics 22, Psychiatry 26) and three single-item amendments: s2ck-psy-298, s2ck-obs-61, s2ck-ped-128. Every payload declares its own `covers` list, each covers list is a subset of that chapter's list, items equal covers minus retired, and no payload covers an id another one covers. 0 retired.

Every citation verified against the page store head 3d10c0f4 (reader 1KnS0b8v9dxQjpSTfKR_006fVKsM1zrq-, 101,777,950 bytes, sha256 3d10c0f49e3eeae1444017debe17350b9ae0ba748d290487eb41155135112e3c, 2,479 pages): 92 of 92 cite an id the store holds, 0 page_sha256 mismatches, 0 missing hashes. Two cite PMC articles rather than NBK pages (s2ck-obs-86 PMC10424826, s2ck-ped-121 PMC5615271) and both are in the store under those ids.

Two items changed their keyed option, both on main's ruling as clinical corrections rather than re-sourcing:

- s2ck-obs-83: accreta spectrum delivery moved from 36 to 37 weeks to 34 0/7 to 35 6/7, the ACOG window for accreta. 36 to 37 is the previa-without-accreta window.
- s2ck-ped-139: "most stop by 4 years and nearly all by 8" replaced with "usually resolve by about age 6", which is what the cited page says.
- s2ck-ped-128: oral rehydration "5 mL every 5 minutes" corrected to "5 mL every 1 to 2 minutes", which is what the cited page states. Key position unchanged at index 2.

The part now carries 32 MSD-cited items, and they are exactly the 32 the ledger calls outstanding (dev/msd-127-ledger.json: 95 re-sourced, 32 outstanding). That set match is the gate: a remaining MSD citation on an id the ledger calls done, or an id that stops citing MSD with no payload covering it, would both be refusals.

`evidence` is added to the 92 items; the part already serves it on 449 others, and these are StatPearls and PMC citations, so the licence rule does not strip them.

## Still open, and not fixed by this push

The answer-key hole is unchanged. `answer` and `explanation` are served on every item of both surfaces, and `distractors` on 3,843 of 4,522. This push does not close it; the questions/answers split is separate work and needs an app change.
