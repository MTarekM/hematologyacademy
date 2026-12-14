# Served counts

Generated 2026-12-14 15:22 UTC+02:00 (2026-12-14T13:22:23Z) from https://mtarekm.github.io/hematologyacademy/ at build z549.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5615 | 5615 | step1-d3d4fea0e8c35563.js | 18787885 | d3d4fea0e8c35563... |
| Step 2 CK items | 2887 | 2887 | s2data-46a5fa5ff9fc00ae.js | 7781787 | 46a5fa5ff9fc00ae... |
| Step 3 items | 1925 | 1925 | 9a6f4dac5f49098f.bin | 2896994 | 9a6f4dac5f49098f... |
| MRCP Part 1 items | 4658 | 4658 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| MRCP Part 2 items | 1631 | 1631 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| Total of the five counted banks | 16716 | 16716 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-d3d4fea0e8c35563.js, 18787885 B, sha256 d3d4fea0e8c35563062550979e47954257f6d43e8d8cf84bb093fbfe5a637f27. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-46a5fa5ff9fc00ae.js, 7781787 B, sha256 46a5fa5ff9fc00ae581dcf9ee8cae66ceee88ee49de19e90946bbcd2687e1fb7. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 9a6f4dac5f49098f.bin for c:ug-items, 2896994 B, sha256 9a6f4dac5f49098fd3945214d7875d850f0107191b463f9b56e864b49a827f75. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6289

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
