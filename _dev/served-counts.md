# Served counts

Generated 2026-12-14 14:47 UTC+02:00 (2026-12-14T12:47:35Z) from https://mtarekm.github.io/hematologyacademy/ at build z543.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5615 | 5615 | step1-1fd9d01472ccb1ec.js | 18788312 | 1fd9d01472ccb1ec... |
| Step 2 CK items | 2887 | 2887 | s2data-9aedd0a4d6e07d33.js | 7782409 | 9aedd0a4d6e07d33... |
| Step 3 items | 1925 | 1925 | 8d97e555c7b73e96.bin | 2897106 | 8d97e555c7b73e96... |
| MRCP Part 1 items | 4658 | 4658 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| MRCP Part 2 items | 1631 | 1631 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| Total of the five counted banks | 16716 | 16716 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-1fd9d01472ccb1ec.js, 18788312 B, sha256 1fd9d01472ccb1ecfd91f58e5870c2f8e18bf4a69a1f612f7b4ee1f16666b64a. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-9aedd0a4d6e07d33.js, 7782409 B, sha256 9aedd0a4d6e07d337001a1337c4fd7d3b2e6a31c423e4bb62a0cd3b40e759ec6. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 8d97e555c7b73e96.bin for c:ug-items, 2897106 B, sha256 8d97e555c7b73e96ddc5a07a17e027525060d9295bf492e1d584bc8a103304aa. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6289

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
