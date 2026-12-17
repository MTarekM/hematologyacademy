# Served counts

Generated 2026-12-17 06:52 UTC+02:00 (2026-12-17T04:52:08Z) from https://mtarekm.github.io/hematologyacademy/ at build z840.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-e72f7d846b20b94b.js | 19031601 | e72f7d846b20b94b... |
| Step 2 CK items | 2971 | 2971 | s2data-19dee311967b599a.js | 8050403 | 19dee311967b599a... |
| Step 3 rows in the c:ug-items pack | 1925 of 4919 in the pack | 1925 | 2675993752aa4ebe.bin | 2969635 | 2675993752aa4ebe... |
| MRCP Part 1 rows in the c:mrcp-items pack | 5739 of 8193 in the pack | 5739 | 302cebd91da98880.bin | 2474244 | 302cebd91da98880... |
| MRCP Part 2 rows in the c:mrcp-items pack | 2454 of 8193 in the pack | 2454 | 302cebd91da98880.bin | 2474244 | 302cebd91da98880... |
| Total of the five counted banks | 18903 | 18903 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-e72f7d846b20b94b.js, 19031601 B, sha256 e72f7d846b20b94b9932d368fbbb112a36b1c8fe211dad11e9616e10b05e3fd1. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 2 CK items**: served file s2data-19dee311967b599a.js, 8050403 B, sha256 19dee311967b599a15f35d0d66d6e10cf6ee0f4f6895698364761fbf0a1c5f9b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 3 rows in the c:ug-items pack**: served pack part 2675993752aa4ebe.bin for c:ug-items, 2969635 B, sha256 2675993752aa4ebeeaa6cacd97e0ba12c648fe23bbf8404cb4563375495b8af4. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 1925 of the 4919 rows in this pack; the other 2994 are counted elsewhere or not counted
- **MRCP Part 1 rows in the c:mrcp-items pack**: served pack part 302cebd91da98880.bin for c:mrcp-items, 2474244 B, sha256 302cebd91da98880114e4315176c43e9fa2c65888c45760587a5170630701401. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 5739 of the 8193 rows in this pack; the other 2454 are counted elsewhere or not counted
- **MRCP Part 2 rows in the c:mrcp-items pack**: served pack part 302cebd91da98880.bin for c:mrcp-items, 2474244 B, sha256 302cebd91da98880114e4315176c43e9fa2c65888c45760587a5170630701401. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 2454 of the 8193 rows in this pack; the other 5739 are counted elsewhere or not counted

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 8193

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
