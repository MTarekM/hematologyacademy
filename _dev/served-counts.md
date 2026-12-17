# Served counts

Generated 2026-12-17 07:56 UTC+02:00 (2026-12-17T05:56:21Z) from https://mtarekm.github.io/hematologyacademy/ at build z849.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5814 | 5814 | step1-e72f7d846b20b94b.js | 19031601 | e72f7d846b20b94b... |
| Step 2 CK items | 2971 | 2971 | s2data-19dee311967b599a.js | 8050403 | 19dee311967b599a... |
| Step 3 rows in the c:ug-items pack | 1925 of 4919 in the pack | 1925 | 2675993752aa4ebe.bin | 2969635 | 2675993752aa4ebe... |
| MRCP Part 1 rows in the c:mrcp-items pack | 5732 of 8208 in the pack | 5732 | 7ea8fbe0b7504975.bin | 2484504 | 7ea8fbe0b7504975... |
| MRCP Part 2 rows in the c:mrcp-items pack | 2476 of 8208 in the pack | 2476 | 7ea8fbe0b7504975.bin | 2484504 | 7ea8fbe0b7504975... |
| Total of the five counted banks | 18918 | 18918 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-e72f7d846b20b94b.js, 19031601 B, sha256 e72f7d846b20b94b9932d368fbbb112a36b1c8fe211dad11e9616e10b05e3fd1. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 2 CK items**: served file s2data-19dee311967b599a.js, 8050403 B, sha256 19dee311967b599a15f35d0d66d6e10cf6ee0f4f6895698364761fbf0a1c5f9b. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: the whole file
- **Step 3 rows in the c:ug-items pack**: served pack part 2675993752aa4ebe.bin for c:ug-items, 2969635 B, sha256 2675993752aa4ebeeaa6cacd97e0ba12c648fe23bbf8404cb4563375495b8af4. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 1925 of the 4919 rows in this pack; the other 2994 are counted elsewhere or not counted
- **MRCP Part 1 rows in the c:mrcp-items pack**: served pack part 7ea8fbe0b7504975.bin for c:mrcp-items, 2484504 B, sha256 7ea8fbe0b7504975ff6a40c2ca12ffad9f47442e4231e3445976a11d989e6b02. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 5732 of the 8208 rows in this pack; the other 2476 are counted elsewhere or not counted
- **MRCP Part 2 rows in the c:mrcp-items pack**: served pack part 7ea8fbe0b7504975.bin for c:mrcp-items, 2484504 B, sha256 7ea8fbe0b7504975ff6a40c2ca12ffad9f47442e4231e3445976a11d989e6b02. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it. Coverage: 2476 of the 8208 rows in this pack; the other 5732 are counted elsewhere or not counted

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2971, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 8208

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
