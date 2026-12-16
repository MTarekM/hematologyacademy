# Served counts

Generated 2026-12-16 22:13 UTC+02:00 (2026-12-16T20:13:21Z) from https://mtarekm.github.io/hematologyacademy/ at build z783.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-d7702aec469a325b.js | 19030787 | d7702aec469a325b... |
| Step 2 CK items | 2971 | 2971 | s2data-19dee311967b599a.js | 8050403 | 19dee311967b599a... |
| Step 3 items | 1925 | 1925 | 0a2b77725a715e86.bin | 2973495 | 0a2b77725a715e86... |
| MRCP Part 1 items | 4773 | 4773 | 9df014e74301d1f1.bin | 2153936 | 9df014e74301d1f1... |
| MRCP Part 2 items | 2404 | 2404 | 9df014e74301d1f1.bin | 2153936 | 9df014e74301d1f1... |
| Total of the five counted banks | 17887 | 17887 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-d7702aec469a325b.js, 19030787 B, sha256 d7702aec469a325b660209f74e6258fdc93f19e2cbf0fc3cadc0aece2872452b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-19dee311967b599a.js, 8050403 B, sha256 19dee311967b599a15f35d0d66d6e10cf6ee0f4f6895698364761fbf0a1c5f9b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 0a2b77725a715e86.bin for c:ug-items, 2973495 B, sha256 0a2b77725a715e8611fa707e47251e7bb2ced59ce0c8b40ed5b4aec7f78b37bd. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part 9df014e74301d1f1.bin for c:mrcp-items, 2153936 B, sha256 9df014e74301d1f19a703db608eaeb9a7a99cb3d9b04cf106919823891ca4138. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part 9df014e74301d1f1.bin for c:mrcp-items, 2153936 B, sha256 9df014e74301d1f19a703db608eaeb9a7a99cb3d9b04cf106919823891ca4138. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 7177

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
