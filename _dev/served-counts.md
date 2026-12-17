# Served counts

Generated 2026-12-17 09:12 UTC+02:00 (2026-12-17T07:12:12Z) from https://mtarekm.github.io/hematologyacademy/ at build z867.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-7d6f197d86105ee1.js | 19031312 | 7d6f197d86105ee1... |
| Step 2 CK items | 2977 | 2977 | s2data-717b7242b1b31c28.js | 8073449 | 717b7242b1b31c28... |
| Step 3 rows in the c:ug-items pack | 1925 of 4919 in the pack | 1925 | 2675993752aa4ebe.bin | 2969635 | 2675993752aa4ebe... |
| MRCP Part 1 rows in the c:mrcp-items pack | 5732 of 8217 in the pack | 5732 | 8fc5e3ee86f5b168.bin | 2488553 | 8fc5e3ee86f5b168... |
| MRCP Part 2 rows in the c:mrcp-items pack | 2485 of 8217 in the pack | 2485 | 8fc5e3ee86f5b168.bin | 2488553 | 8fc5e3ee86f5b168... |
| Total of the five counted banks | 18933 | 18933 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-7d6f197d86105ee1.js, 19031312 B, sha256 7d6f197d86105ee1fa424b4e7bce83b22b708ee8b6d4a3b01e46a8661c671eec. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 2 CK items**: served file s2data-717b7242b1b31c28.js, 8073449 B, sha256 717b7242b1b31c2876911fc901478bdfc4954cb7e9f33e6eff87f786d16b5ab2. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 3 rows in the c:ug-items pack**: served pack part 2675993752aa4ebe.bin for c:ug-items, 2969635 B, sha256 2675993752aa4ebeeaa6cacd97e0ba12c648fe23bbf8404cb4563375495b8af4. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 1925 of the 4919 rows in this pack; the other 2994 are counted elsewhere or not counted
- **MRCP Part 1 rows in the c:mrcp-items pack**: served pack part 8fc5e3ee86f5b168.bin for c:mrcp-items, 2488553 B, sha256 8fc5e3ee86f5b1689a856633816dba82441dd51d56d48d92c70c658f0c01b60d. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 5732 of the 8217 rows in this pack; the other 2485 are counted elsewhere or not counted
- **MRCP Part 2 rows in the c:mrcp-items pack**: served pack part 8fc5e3ee86f5b168.bin for c:mrcp-items, 2488553 B, sha256 8fc5e3ee86f5b1689a856633816dba82441dd51d56d48d92c70c658f0c01b60d. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 2485 of the 8217 rows in this pack; the other 5732 are counted elsewhere or not counted

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 8217

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
