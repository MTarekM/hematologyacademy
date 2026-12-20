# Fold record: the 25-row Haematology/Oncology anchor repair

Written by the deploy lane on 17 December 2026 from the bytes, because no record of this fold existed in
this workspace and the writer lane's note had nowhere to be appended. Every number below is measured by
diffing the two served Step 2 CK chunks; nothing here is reconstructed from memory or from a summary.

## What the fold was, and where it went

- Rows: 25, all in the Haematology/Oncology family, ids `s2ck-he-61` to `s2ck-he-85`.
- Field changed: `distractors` on every one of them, and nothing else. No row added or removed: 2,977 rows
  before and after, id sets equal.
- Deploy that carried it: **z867**, commit `9d344f2`, whose message names "the merged H&O 25-row anchor file"
  among the 33 rows that build changed.
- Chunk it went into: `s2data-717b7242b1b31c28.js`, 8073449 B, sha256 `717b7242b1b31c2876911fc901478bdfc4954cb7e9f33e6eff87f786d16b5ab2`.
- Chunk it was folded from: `s2data-fcab206043ad7267.js`, 8073562 B, sha256 `fcab206043ad72670d8f34b4322dfdc1e82f2281dc883010e935cd7dfbb3a8c6`, the served chunk at z866, which
  stayed served as that build's rollback.
- That build changed 33 rows in all: these 25 in `distractors`, plus the six Cardiovascular anchors, the
  `s2ck-de-24` explanation move and `s2ck-neuro-07`, which are other folds and are not part of this record.

## What changed in each row

The fragments are cut around the first and last differing characters; the byte counts are the whole
`distractors` field, which is where a strip that swaps one word for another of equal length shows no size
change at all - the reason a size check would have called this row untouched.

| row | field | bytes before -> after | before -> after |
|---|---|---|---|
| s2ck-he-61 | distractors | 1033 -> 1027 | `d toxicity for no reason.:. Give a platelet transfusion before she starts work, to cover t` -> `d toxicity for no reason. Give a platelet transfusion before she starts work, to cover the` |
| s2ck-he-62 | distractors | 1163 -> 1157 | `r bleeding, not for this.:. Stop the heparin and start warfarin at 10 mg tonight: Warfarin` -> `r bleeding, not for this. Stop the heparin and start warfarin at 10 mg tonight: Warfarin a` |
| s2ck-he-63 | distractors | 1158 -> 1152 | `count may make pointless.:. Start a thrombopoietin receptor agonist and recheck the count ` -> `count may make pointless. Start a thrombopoietin receptor agonist and recheck the count in` |
| s2ck-he-64 | distractors | 1228 -> 1222 | `ets are also short-lived.:. Cancel the operation until the count is above 150,000 per micr` -> `ets are also short-lived. Cancel the operation until the count is above 150,000 per microl` |
| s2ck-he-65 | distractors | 1109 -> 1103 | `o a patient with ascites.:. Consumption in microthrombi, so start plasma exchange: Plasma ` -> `o a patient with ascites. Consumption in microthrombi, so start plasma exchange: Plasma ex` |
| s2ck-he-66 | distractors | 1097 -> 1091 | `rather than destruction.:. Splenic sequestration, so no change to her treatment is needed ` -> `rather than destruction. Splenic sequestration, so no change to her treatment is needed at` |
| s2ck-he-67 | distractors | 1116 -> 1110 | `t cure a receptor defect.:. A von Willebrand factor multimer panel, with desmopressin as t` -> `t cure a receptor defect. A von Willebrand factor multimer panel, with desmopressin as the` |
| s2ck-he-68 | distractors | 1029 -> 1023 | `ss the fall that matters.:. She had neonatal alloimmune thrombocytopenia: Neonatal alloimm` -> `ss the fall that matters. She had neonatal alloimmune thrombocytopenia: Neonatal alloimmun` |
| s2ck-he-69 | distractors | 1077 -> 1071 | `nd a receptor to work on.:. Aplastic anemia, so repeat the marrow biopsy in six months: Ap` -> `nd a receptor to work on. Aplastic anemia, so repeat the marrow biopsy in six months: Apla` |
| s2ck-he-70 | distractors | 899 -> 896 | `tor here, not the marrow.: HOXA11, and it differs: HOXA11 variation causes amegakaryocytic` -> `tor here, not the marrow. HOXA11, and it differs: HOXA11 variation causes amegakaryocytic ` |
| s2ck-he-71 | distractors | 1171 -> 1165 | `dy that is destroying it.:. A lupus anticoagulant, so she needs anticoagulation rather tha` -> `dy that is destroying it. A lupus anticoagulant, so she needs anticoagulation rather than ` |
| s2ck-he-72 | distractors | 947 -> 941 | `sult is not an exclusion.:. It is falsely normal: The clot solubility test is a real test ` -> `sult is not an exclusion. It is falsely normal: The clot solubility test is a real test wi` |
| s2ck-he-73 | distractors | 1031 -> 1025 | `nlikely place to find it.:. A lupus anticoagulant, so the operation should be postponed fo` -> `nlikely place to find it. A lupus anticoagulant, so the operation should be postponed for ` |
| s2ck-he-74 | distractors | 844 -> 838 | `bstrate for both enzymes.:. Fibrin degradation products, so D-dimers should be measured: F` -> `bstrate for both enzymes. Fibrin degradation products, so D-dimers should be measured: Fib` |
| s2ck-he-75 | distractors | 628 -> 622 | `ut the patient in type 2.:. Type 2B: Low-dose ristocetin is the test that identifies 2B, b` -> `ut the patient in type 2. Type 2B: Low-dose ristocetin is the test that identifies 2B, but` |
| s2ck-he-76 | distractors | 943 -> 937 | `ent the trap costs blood.:. It excludes a relevant level only if the prothrombin time is a` -> `ent the trap costs blood. It excludes a relevant level only if the prothrombin time is als` |
| s2ck-he-77 | distractors | 803 -> 797 | `rmal size and count here.:. A platelet storage pool disorder: A storage pool defect reduce` -> `rmal size and count here. A platelet storage pool disorder: A storage pool defect reduces ` |
| s2ck-he-78 | distractors | 648 -> 645 | `ned by the drug he takes.: A storage pool disorder: A storage pool defect prolongs both ca` -> `ned by the drug he takes. A storage pool disorder: A storage pool defect prolongs both car` |
| s2ck-he-79 | distractors | 691 -> 686 | `rmal rather than smaller.:. May-Hegglin anomaly: May-Hegglin carries giant platelets and D` -> `rmal rather than smaller. May-Hegglin anomaly: May-Hegglin carries giant platelets and Doh` |
| s2ck-he-80 | distractors | 785 -> 779 | `omboplastin time as well.:. Liver disease: The liver results are normal and he has no stig` -> `omboplastin time as well. Liver disease: The liver results are normal and he has no stigma` |
| s2ck-he-81 | distractors | 943 -> 937 | `XIII activity was normal.:. von Willebrand disease, because mucocutaneous bleeding is its ` -> `XIII activity was normal. von Willebrand disease, because mucocutaneous bleeding is its us` |
| s2ck-he-82 | distractors | 833 -> 827 | `ume overload for no gain.:. Heparin contamination from the line, so anti-Xa should be meas` -> `ume overload for no gain. Heparin contamination from the line, so anti-Xa should be measur` |
| s2ck-he-83 | distractors | 702 -> 696 | `shorter still on heparin.:. The result is falsely long: Factor decay over hours is not the` -> `shorter still on heparin. The result is falsely long: Factor decay over hours is not the m` |
| s2ck-he-84 | distractors | 999 -> 1023 | `nt at the dense granules.: Both granule types together, so the platelets cannot adhere to ` -> `nt at the dense granules. Both granule types together, so the platelets cannot adhere to c` |
| s2ck-he-85 | distractors | 1080 -> 1074 | `make those tests useless.:. Because a negative clotting test overrides the immunoassay, so` -> `make those tests useless. Because a negative clotting test overrides the immunoassay, so t` |

## Fields this record does not carry, and who holds them

- The payload file and its sha256: the writer lane's own artefact, not in this workspace. The note below
  cites gate `n123` sha256 `a435bfec` and record `v170` sha256 `cf88bd79`, which are the gate's identity,
  not the payload's.
- The gate verdict is in the note, as printed: `NOT CLEAN - 7 fail row(s)`, exit 1, `[RESOLUTION FRESH]`.

## The writer lane's note, appended unedited

# Note to append to the fold record for the 25-row Haematology/Oncology anchor repair

Dated 17 December 2026, 09:41 EET. Written by the Haematology-Oncology writer lane, which built the repair and ran the gate on it. To be appended to the fold record by whoever holds it, unedited except for the append itself. Nothing in the original run record is changed, and the fail count printed there stands as printed.

## What the run said

Gate n123 sha256 a435bfec, record v170 sha256 cf88bd79, store head 43611f5e (3,017 pages, 118,659,625 B, sha 43611f5e), head file 5a3d08f4, fetch receipt 0 minutes old. Served chunk s2data-6dd0fd6a0f2f09d8.js, 8,073,347 B, sha256 6dd0fd6a0f2f09d8ecec55123c147d49a9d2865aa35db3993abe2b8eb1671b1c, 2,977 rows. Family `usmle_step2ck`, scope 25 items.

Verdict line as printed: `NOT CLEAN - 7 fail row(s)`, exit 1, `[RESOLUTION FRESH]`. 27 of 30 declared checks ran with input and failed none; 3 were not applicable by the form of these rows. All 7 fail rows came from one check, key-length margin, on the ratio band.

## Why the seven are not defects

The check prints its own rule before it applies anything: `FAIL at 11 or more on an item this build changed; the ratio band 0.70-1.40 is NOT this check`, and then reports `0 at margin 11 or more -> FAIL`. It nevertheless failed seven rows on the ratio band, which it had just said is not its instrument. On 17 December the low side of that band was ruled counted-not-gated, because a key below the mean length of its distractors is not identifiable by length: a candidate cannot find the answer by picking the long option when the key is the short one.

The seven, with key length, the four distractor lengths, the ratio the check printed, the margin against the longest distractor, and whether the key is the longest option at all:

| row | key | distractors | ratio | margin | key is the longest option |
|---|---|---|---|---|---|
| s2ck-he-61 | 34 | 16, 75, 62, 54 | 0.66 | -41 | no |
| s2ck-he-73 | 24 | 72, 78, 21, 75 | 0.39 | -54 | no |
| s2ck-he-77 | 24 | 32, 24, 85, 22 | 0.59 | -61 | no |
| s2ck-he-82 | 12 | 79, 86, 100, 21 | 0.17 | -88 | no |
| s2ck-he-70 | 21 | 78, 22, 20, 21 | 0.60 | -57 | no |
| s2ck-he-83 | 46 | 7, 26, 19, 62 | 1.61 | -16 | no |
| s2ck-he-78 | 87 | 83, 23, 24, 24 | 2.26 | +4 | yes, by 4 characters |

Five of the seven are below the mean of their distractors and fall under the ruling as stated. The two above the mean are not covered by that sentence and are still not identifiable by length, for a different reason each: s2ck-he-83's key is not the longest option at all, being shorter than the 62-character distractor in its own list, and s2ck-he-78's key is the longest by 4 characters, which is under the check's own threshold of 11. So the statement that holds for all seven is the check's own: none reaches a margin of 11, and none is findable by length.

No row was changed as a result of this note. The 25-row repair stands exactly as folded and served, which was verified against the served bytes: all 25 rows match the strings submitted, and no row in the chunk retains a stray separator.

## What a reader should take from this

The run record is true: the gate said NOT CLEAN on 7 rows. The seven are not defects in the rows, and the count is left where it is rather than reduced. A future audit that finds this fold marked NOT CLEAN has the explanation here and does not need to redo the analysis. A future audit that wants the band itself settled should take it to the gate owner with section 3 of the note of the same date, which is where the contradiction between the printed rule and the applied band is set out in full.

