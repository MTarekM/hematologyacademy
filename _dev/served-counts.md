# Served counts

Generated 2026-12-14 11:56 UTC+02:00 (2026-12-14T09:56:14Z) from https://mtarekm.github.io/hematologyacademy/ at build z507.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5616 | 5616 | step1-b391f23fccb6367a.js | 18824676 | b391f23fccb6367a... |
| Step 2 CK items | 2887 | 2887 | s2data-7deff63bf8aaf79a.js | 7778014 | 7deff63bf8aaf79a... |
| Step 3 items | 1925 | 1925 | 9bf0a7178ccf9f3a.bin | 2897032 | 9bf0a7178ccf9f3a... |
| MRCP Part 1 items | 4218 | 4218 | 1145443b0474ad36.bin | 1641490 | 1145443b0474ad36... |
| MRCP Part 2 items | 1631 | 1631 | 1145443b0474ad36.bin | 1641490 | 1145443b0474ad36... |
| Total of the five counted banks | 16277 | 16277 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-b391f23fccb6367a.js, 18824676 B, sha256 b391f23fccb6367a213f5a2b5dd088a8457965973fec67e6dfe2cb4a2434a249. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-7deff63bf8aaf79a.js, 7778014 B, sha256 7deff63bf8aaf79a64a043f5cfeb3c7b533b903e750fe724b5cb7bd5143cfc16. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 9bf0a7178ccf9f3a.bin for c:ug-items, 2897032 B, sha256 9bf0a7178ccf9f3a67b28c5e186e32b3bd7561058b5ae36664faece0bc44c43f. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part 1145443b0474ad36.bin for c:mrcp-items, 1641490 B, sha256 1145443b0474ad366bbd6c796f52b11520a0631ade88c9a89b44baa546cc3ac9. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part 1145443b0474ad36.bin for c:mrcp-items, 1641490 B, sha256 1145443b0474ad366bbd6c796f52b11520a0631ade88c9a89b44baa546cc3ac9. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 5849

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
