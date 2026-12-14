# Served counts

Generated 2026-12-14 13:50 UTC+02:00 (2026-12-14T11:50:21Z) from https://mtarekm.github.io/hematologyacademy/ at build z540.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5615 | 5615 | step1-26d792cd2c326b31.js | 18785164 | 26d792cd2c326b31... |
| Step 2 CK items | 2887 | 2887 | s2data-9d21192bc45433fd.js | 7777729 | 9d21192bc45433fd... |
| Step 3 items | 1925 | 1925 | d60d18b5f51f236f.bin | 2897141 | d60d18b5f51f236f... |
| MRCP Part 1 items | 4658 | 4658 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| MRCP Part 2 items | 1631 | 1631 | bdb712db335f3af3.bin | 1790917 | bdb712db335f3af3... |
| Total of the five counted banks | 16716 | 16716 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-26d792cd2c326b31.js, 18785164 B, sha256 26d792cd2c326b3101b65335d96486dd8b6d586eb682cedb08d24282f5d96298. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-9d21192bc45433fd.js, 7777729 B, sha256 9d21192bc45433fd3ee72a1026dc01c1bf2d28a7285876a2527b901b6ff20b5f. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part d60d18b5f51f236f.bin for c:ug-items, 2897141 B, sha256 d60d18b5f51f236f7312d200f553c4b1a967f186953f580e73b4778959decc7f. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part bdb712db335f3af3.bin for c:mrcp-items, 1790917 B, sha256 bdb712db335f3af35f6a6b7feec4ae6add37efd0f26bccdddc63ee7f845a96bb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6289

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
