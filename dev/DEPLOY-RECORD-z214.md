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

The filter now runs on every build: s1-legacy-0043, 0044, 0101, 0113, 0139, 0221, 0226, 0337 never ship. The 59-item legacy block that arrived later carries three of them (0043, 0044, 0113) and they are excluded from the next build too.
