# z214 deploy record - the writer backlog merge

Built from 61 live payload files listed in the user's My Drive on 2026-12-10 between 03:08 and 03:09. 52 files parsed as full items and merged; 7 were refused for carrying fact_source; 2 were store or patch artefacts and are not item files.

## The merge rules, as main set them

- Dedupe by item id. Where two files carry the same id, the later upload wins. Collisions among the 52 clean files: 0.
- Refuse any file that carries fact_source. Refused files and item counts: w11-new-items-block-b11-2026-12-10.json (6), b11_end_new.json (6), w10-new-items-block-b10-2026-12-10.json (6), b10_obs_new.json (6), b8_obs_new.VERIFICATION-ONLY-carries-fact_source.json (6), b7_obs_new.VERIFICATION-ONLY-carries-fact_source.json (6), w9-new-items-block-b9-2026-12-10.json (6).
- Refuse an id that collides with a different fact under the same id, and list it rather than picking one. Refused items: 7, all from s1-rebuilds-block-12-2026-12-10.json: ugA-254, ugA-275, s1-legacy-0151, s1-legacy-0155, s1-legacy-0158, s1-legacy-0102, s1-met-100.
- The publish guard and the graph check are unchanged.

## Result

- Items: 3,948 served + 567 added, 42 replaced in place = 4485.
- Chunk: step1-41996dfd.js, 15404788 bytes, sha256 e5238afb31b41b2967388cdf7525402740877a2844c62ac8f9c2ca5873bc0d4d.
- Registry regenerated from the chunk: registry-c54f5a0e.js, items 4485, chapter table sum 4485.
- Verdict labels stripped from 473 items' option notes and 16 items' distractors before the build; the served bytes carry no "Holds:", no "Fails:" and no fact_source.
- Key-position census on the merged Step 1 lane: A 1,319, B 803, C 796, D 731, E 723. The skew is real and a bank-wide shuffle is queued, not done here.

## The re-uploaded served-form files, added before the push

Twelve ids were sent as the served-form replacements for the refused files. Ten downloaded; 1AzUW2J7me-_kStWvuRMqCfIIjWi0HSrX and 1MiEffHIgRMAJX-JHstj6Q-Vq156BzSmo return HTTP 404 from Drive, so they were not read.

Of the 278 items across the ten readable files, 140 ids were already inside the build and 30 were not. The 30 were merged in: s1-w9 items from rep_new_items_v1_shipped, rep_new_items_v5_shipped, rep_new_items_v6_shipped, block20_shipped and s1-shipped-merged-2026-12-10. None of the ten carries fact_source.

The two legacy ids main corrected were read live and their shas match what he sent: s1-shipped-merged 43 items, sha256 4731569b22c785b00ca110f46d971438033706bf64b6ec080279dba7af98fe30; s1-rebuilds-block-12 57 items, sha256 4feda226f165c6b3473dc441a434ab5c6f4e2cf8a9b072aba1e98b8fa081ba7d. All 57 block-12 ids are already in the build; the seven fact-conflict ids listed above are still refused and still held.

## Carried to the next build

The seven fact-conflict ids are not in this build and are carried forward: ugA-254, ugA-275, s1-legacy-0151, s1-legacy-0155, s1-legacy-0158, s1-legacy-0102, s1-met-100. Main has ruled that the file text is the text that should serve, because these ids sit in the legacy rebuild lane where rebuilding in place is the point; they go in once the owner confirms each one is a deliberate rebuild.

s1-w9-1056 is held out of this build as unscreened; its writer is re-gating it for a drug name and will send a replacement id. s1-w9-1057 and s1-w9-1058 are merged in a follow-up commit held for the next window (chunk step1-15aaaf43.js, 4,517 items), not in this push.

## Key position: the Dn census, and why there is no shuffle pass

The app permutes options at render (an unseeded Fisher-Yates) and remaps the key through the same permutation, so a file's answer index is not what a student sees. The only items that render in file order are those the guard Dn(q) flags: fewer than three options, or an option text matching the order-dependency patterns Tn (all/none/both/neither ... above/these/them, "of the above", "the above", "of these", "option|choice|answer A-D", a bare "above"/"below") or En (a bare "A, B", "A and B", "A or B" inside an option).

Dn-flagged items, by bank and by the letter the key sits on:
Step 1: 46 of 4,515 (1.0%) - A 14, B 8, C 9, D 8, E 7.
Step 2 CK: 10 of 2,705 (0.4%) - A 1, B 3, C 2, D 3, E 1.
Step 3: 2 of 1,764 (0.1%) - A 1, E 1.
MRCP Part 1: 8 of 3,537 (0.2%) - A 2, B 2, D 2, E 2.
MRCP Part 2: 0 of 600.
Total 66 of 13,121 (0.5%), spread across all five letters.

Step 1 flagged by chapter, worst first: Musculoskeletal, Skin and Connective Tissue 11 of 442; Endocrine 4 of 210; Gastrointestinal 4 of 350; Microbiology 4 of 488; Immunology 4 of 385; Genetics 3 of 186; Reproductive 3 of 140; Cardiovascular 2 of 410; Biochemistry, Metabolism and Nutrition 2 of 221; Psychiatry 2 of 64.

No render path skips the guard: the study run and the mock exam both build options through Dn(q) ? identity : shuffle, the app has no print, PDF, share, CSV or question-download path, and the session replay maps stored indices back through the order the student saw. The raw file-order count (A 1,319, B 803, C 796, D 731, E 723 on 4,372 answered) measures the file, not the render, and is recorded here only so it does not get read as a student-visible defect.

Ruling: no shuffle pass. 66 items at half a percent, spread across five letters, with every option path guarded, is not a defect a student can see, and served text is not being touched for tidiness.

## The retirement filter, and the two ids it caught

The 52-file merge re-introduced two retired answer-key-leak ids, s1-legacy-0043 and s1-legacy-0044, both carried by s1-rebuilds-block-12-2026-12-10.json. The z213 build had dropped them by id; the z214 merge did not apply that filter. They were found by checking the built chunk against the retirement list before the push and dropped: the push candidate is 4,513 items, not 4,515.

The retirement list is now the authority record, not the eight ids first caught: dev/retired-ids.json holds all 122 retired ids from s1-legacy-retire-122-z206.csv (header retire_id,bucket,replacement_item,chapter,n,note; buckets 120 D, 2 D_ugA), with the reason (the served form leaks the answer key), the date and the source. Those 122 ids and the 122 numbers they end in never ship again.

dev/check_retired.py enforces it at both ends, because a filter that runs only on the built chunk is a backstop and not a gate:

- `check` refuses a payload or a packed chunk that carries a retired id, and also refuses a new item whose id reuses any of the 122 retired numbers (same trailing number, different id).
- `filter` drops retired items from a payload before the merge sees them.

Measured on the actual files, 2026-12-10 03:24:

| file | retired ids | numbers reused |
| --- | --- | --- |
| step1-17ce6e2b.js (push candidate, 4,513) | 0 | 0 |
| step1-d62c1413.js (served z213 chunk) | 0 | 0 |
| s1-rebuilds-block-12b-SERVED-2026-12-10.json (56) | 0 | 0 |
| rep_new_items_v2_shipped-served-2026-12-10.json (10) | 0 | 0 |
| rep_new_items_v3_shipped-served-2026-12-10.json (10) | 0 | 0 |
| block21_placental_pathology-v2-served-2026-12-10.json (3) | 0 | 0 |
| s1-rebuilds-block-12-2026-12-10.json (59, superseded) | 3 | 0 |

The superseded 59-item block carries s1-legacy-0043, 0044 and 0113; the filter drops all three (kept 56, dropped 3), and the served replacement block 12b carries none of the 122. The push candidate carries none of the 114 ids beyond the original eight either, so nothing about the retirement list changes what pushes.

## Block 23 and block 24, and the MSD gate

Block 24 arrived twice. The first file, 1iiW0_LJbBKXPIbnzQMW0sTVI_ypeScJu (sha256 65bc90cf532402490b118443e285345a72670b615a4d646c4ea92d25742617ca, 3 items), carries s1-w9-1065 cited to the MSD Manual Professional Edition, preeclampsia page, in both `source` and `source_page`. MSD is excluded by standing rule, so that file is superseded and is not merged. The replacement, 1jBQ6EQFkRtCyKl1x6Znw0dI2xd0hmKpQ (sha256 712e2d28bf04afef70f68316a4b3b5de28f4a59bb870c09dbc8924f7168f414a, 3 items, s1-w9-1065 to 1067), cites StatPearls NBK570611, NBK539818 and NBK560675. Block 23, 1OaxkATzyrbXWbyCKXkwpSGz3Ze-V987W (sha256 ca04f3c0bb381ebb4e15275aede6ef093fb118e16b5f52c69e4a6ce91f5091a9, 3 items, s1-w9-1062 to 1064), cites StatPearls NBK470427 and NBK459355. Both carry no fact_source, no verdict labels that survive the strip, none of the 122 retired ids and none of their numbers.

Next build: 4,513 + 9 added (the six w9 items and s1-w9-1056 to 1058) = 4,522 items, 12 replaced (ugA-254, ugA-275, s1-legacy-0102, 0151, 0155, 0158, s1-met-100, s1-legacy-0053, 0063, 0066, 0067, 0096), 64 payload items identical to what is served, 85 items relabelled.

### The MSD rule had no gate behind it

Nothing in the pipeline rejected an MSD-cited item. The only MSD-aware code was dev/ug_strip.py, whose COMMERCIAL tuple drops the `evidence` text for First Aid, MSD and JAMA citations, and which runs once over a served part. It leaves the item, and it leaves the citation in `source`, `source_page` and `source_url`, which are served fields.

Measured on the live parts, 2026-12-10 03:25:

| surface | items | MSD-cited |
| --- | --- | --- |
| step1-17ce6e2b.js | 4,513 | 0 |
| c:ug-items (Step 2 CK + Step 3) | 4,469 | 127 |
| c:mrcp-items | 4,137 | 0 |

The 127 are all Step 2 CK: Psychiatry 36, Obstetrics 31, Gynecology 30, Pediatrics 30. Every one cites MSD only, none cites a StatPearls page alongside, and none carries an `evidence` field, so what is served is the question with an MSD citation and no supporting text.

dev/check_sources.py is the gate: `check` refuses a payload or packed chunk carrying an MSD-cited item, `filter` drops them from a merge input, `report` counts them by chapter. It runs on the merge input in the next build alongside the retirement filter, and it runs on the packed chunk before the push.

Removing the 127 from the served bank is a content decision for main, not a build step: it is a served-text change in a part this build does not touch.

## Page store

Store head moved to 19422157 at 03:23 (2,472 pages, sha256 19422157e468b3855d0f4678cc3abd593794471deca04bb842f5aa3c29808d62, reader 101o0eS2_69U8cgPFB5JJcdXNVngjCzqX). Neither this push nor the next build reads pages from the store: both are built from the served content parts plus the payload files, so no build is pinned to a store revision mid-rebuild and no page text is regenerated here. The head is recorded so a later page-bearing build starts from a known revision.
