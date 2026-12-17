# Served counts

Generated 2026-12-17 07:41 UTC+02:00 (2026-12-17T05:41:56Z) from https://mtarekm.github.io/hematologyacademy/ at build z846.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-e72f7d846b20b94b.js | 19031601 | e72f7d846b20b94b... |
| Step 2 CK items | 2971 | 2971 | s2data-19dee311967b599a.js | 8050403 | 19dee311967b599a... |
| Step 3 rows in the c:ug-items pack | 1925 of 4919 in the pack | 1925 | 2675993752aa4ebe.bin | 2969635 | 2675993752aa4ebe... |
| MRCP Part 1 rows in the c:mrcp-items pack | 5739 of 8214 in the pack | 5739 | 7d2586d6e4eec47b.bin | 2485299 | 7d2586d6e4eec47b... |
| MRCP Part 2 rows in the c:mrcp-items pack | 2475 of 8214 in the pack | 2475 | 7d2586d6e4eec47b.bin | 2485299 | 7d2586d6e4eec47b... |
| Total of the five counted banks | 18924 | 18924 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-e72f7d846b20b94b.js, 19031601 B, sha256 e72f7d846b20b94b9932d368fbbb112a36b1c8fe211dad11e9616e10b05e3fd1. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 2 CK items**: served file s2data-19dee311967b599a.js, 8050403 B, sha256 19dee311967b599a15f35d0d66d6e10cf6ee0f4f6895698364761fbf0a1c5f9b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 3 rows in the c:ug-items pack**: served pack part 2675993752aa4ebe.bin for c:ug-items, 2969635 B, sha256 2675993752aa4ebeeaa6cacd97e0ba12c648fe23bbf8404cb4563375495b8af4. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 1925 of the 4919 rows in this pack; the other 2994 are counted elsewhere or not counted
- **MRCP Part 1 rows in the c:mrcp-items pack**: served pack part 7d2586d6e4eec47b.bin for c:mrcp-items, 2485299 B, sha256 7d2586d6e4eec47b709298e603b3628b136d88fac03da2f17f47317e8e903f5d. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 5739 of the 8214 rows in this pack; the other 2475 are counted elsewhere or not counted
- **MRCP Part 2 rows in the c:mrcp-items pack**: served pack part 7d2586d6e4eec47b.bin for c:mrcp-items, 2485299 B, sha256 7d2586d6e4eec47b709298e603b3628b136d88fac03da2f17f47317e8e903f5d. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 2475 of the 8214 rows in this pack; the other 5739 are counted elsewhere or not counted

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 8214

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
