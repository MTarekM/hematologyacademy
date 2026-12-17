# Served counts

Generated 2026-12-17 04:24 UTC+02:00 (2026-12-17T02:24:37Z) from https://mtarekm.github.io/hematologyacademy/ at build z829.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-5c72bc579e103840.js | 19030297 | 5c72bc579e103840... |
| Step 2 CK items | 2971 | 2971 | s2data-19dee311967b599a.js | 8050403 | 19dee311967b599a... |
| Step 3 rows in the c:ug-items pack | 1925 of 4919 in the pack | 1925 | 2675993752aa4ebe.bin | 2969635 | 2675993752aa4ebe... |
| MRCP Part 1 rows in the c:mrcp-items pack | 4773 of 7177 in the pack | 4773 | 9df014e74301d1f1.bin | 2153936 | 9df014e74301d1f1... |
| MRCP Part 2 rows in the c:mrcp-items pack | 2404 of 7177 in the pack | 2404 | 9df014e74301d1f1.bin | 2153936 | 9df014e74301d1f1... |
| Total of the five counted banks | 17887 | 17887 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-5c72bc579e103840.js, 19030297 B, sha256 5c72bc579e1038409c7a20de60e1142bff6144dc700dd00d446c15ce741a8473. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 2 CK items**: served file s2data-19dee311967b599a.js, 8050403 B, sha256 19dee311967b599a15f35d0d66d6e10cf6ee0f4f6895698364761fbf0a1c5f9b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 3 rows in the c:ug-items pack**: served pack part 2675993752aa4ebe.bin for c:ug-items, 2969635 B, sha256 2675993752aa4ebeeaa6cacd97e0ba12c648fe23bbf8404cb4563375495b8af4. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 1925 of the 4919 rows in this pack; the other 2994 are counted elsewhere or not counted
- **MRCP Part 1 rows in the c:mrcp-items pack**: served pack part 9df014e74301d1f1.bin for c:mrcp-items, 2153936 B, sha256 9df014e74301d1f19a703db608eaeb9a7a99cb3d9b04cf106919823891ca4138. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 4773 of the 7177 rows in this pack; the other 2404 are counted elsewhere or not counted
- **MRCP Part 2 rows in the c:mrcp-items pack**: served pack part 9df014e74301d1f1.bin for c:mrcp-items, 2153936 B, sha256 9df014e74301d1f19a703db608eaeb9a7a99cb3d9b04cf106919823891ca4138. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 2404 of the 7177 rows in this pack; the other 4773 are counted elsewhere or not counted

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 7177

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
