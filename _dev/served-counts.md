# Served counts

Generated 2026-12-14 16:28 UTC+02:00 (2026-12-14T14:28:04Z) from https://mtarekm.github.io/hematologyacademy/ at build z556.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5615 | 5615 | step1-510a9b22997e0076.js | 18850139 | 510a9b22997e0076... |
| Step 2 CK items | 2887 | 2887 | s2data-ae35f3c4805daa4c.js | 7768766 | ae35f3c4805daa4c... |
| Step 3 items | 1925 | 1925 | 7346808e8e7b2663.bin | 2885714 | 7346808e8e7b2663... |
| MRCP Part 1 items | 4658 | 4658 | 45e126adddf4cdf9.bin | 1795824 | 45e126adddf4cdf9... |
| MRCP Part 2 items | 1654 | 1654 | 45e126adddf4cdf9.bin | 1795824 | 45e126adddf4cdf9... |
| Total of the five counted banks | 16739 | 16739 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-510a9b22997e0076.js, 18850139 B, sha256 510a9b22997e0076058ed53be2ac731c9526a8b40fd8b42db5b2dfd37f54b683. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-ae35f3c4805daa4c.js, 7768766 B, sha256 ae35f3c4805daa4cf988b9e4e223184a0f8280a71dac0120443f80788c77be2e. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part 7346808e8e7b2663.bin for c:ug-items, 2885714 B, sha256 7346808e8e7b26634508f4a47b9ef33a537221948b849f6a737574f017030f4e. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part 45e126adddf4cdf9.bin for c:mrcp-items, 1795824 B, sha256 45e126adddf4cdf9f45f0e147abf114239ac3e98337217f40bb7cc35707ee821. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part 45e126adddf4cdf9.bin for c:mrcp-items, 1795824 B, sha256 45e126adddf4cdf9f45f0e147abf114239ac3e98337217f40bb7cc35707ee821. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6312

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
