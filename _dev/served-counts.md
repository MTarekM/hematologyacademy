# Served counts

Generated 2026-12-14 13:01 UTC+02:00 (2026-12-14T11:01:59Z) from https://mtarekm.github.io/hematologyacademy/ at build z528.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5616 | 5616 | step1-2c125cc7278e231a.js | 18789675 | 2c125cc7278e231a... |
| Step 2 CK items | 2887 | 2887 | s2data-7deff63bf8aaf79a.js | 7778014 | 7deff63bf8aaf79a... |
| Step 3 items | 1925 | 1925 | 418b5648e382a6db.bin | 2897208 | 418b5648e382a6db... |
| MRCP Part 1 items | 4658 | 4658 | d948be098cbcc094.bin | 1790663 | d948be098cbcc094... |
| MRCP Part 2 items | 1631 | 1631 | d948be098cbcc094.bin | 1790663 | d948be098cbcc094... |
| Total of the five counted banks | 16717 | 16717 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-2c125cc7278e231a.js, 18789675 B, sha256 2c125cc7278e231ae28f18078f4412cb100840e5cd7f3237165671ead7621bec. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-7deff63bf8aaf79a.js, 7778014 B, sha256 7deff63bf8aaf79a64a043f5cfeb3c7b533b903e750fe724b5cb7bd5143cfc16. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 418b5648e382a6db.bin for c:ug-items, 2897208 B, sha256 418b5648e382a6dbbf4801b9b2bb2a3fb4aeced5e01ba68e0da86d887824317b. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part d948be098cbcc094.bin for c:mrcp-items, 1790663 B, sha256 d948be098cbcc094aee1d3be22dc8d27184f275a520e683d48f4bdddd73037e3. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part d948be098cbcc094.bin for c:mrcp-items, 1790663 B, sha256 d948be098cbcc094aee1d3be22dc8d27184f275a520e683d48f4bdddd73037e3. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6289

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
