# Served counts

Generated 2026-12-14 13:26 UTC+02:00 (2026-12-14T11:26:11Z) from https://mtarekm.github.io/hematologyacademy/ at build z535.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5616 | 5616 | step1-68585053def8f33a.js | 18787844 | 68585053def8f33a... |
| Step 2 CK items | 2887 | 2887 | s2data-9d21192bc45433fd.js | 7777729 | 9d21192bc45433fd... |
| Step 3 items | 1925 | 1925 | d60d18b5f51f236f.bin | 2897141 | d60d18b5f51f236f... |
| MRCP Part 1 items | 4658 | 4658 | cccd2d9df9a6942b.bin | 1790791 | cccd2d9df9a6942b... |
| MRCP Part 2 items | 1631 | 1631 | cccd2d9df9a6942b.bin | 1790791 | cccd2d9df9a6942b... |
| Total of the five counted banks | 16717 | 16717 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-68585053def8f33a.js, 18787844 B, sha256 68585053def8f33ac0c9f1656e37937bfc6969dba5fc56f092cf894266f8789e. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-9d21192bc45433fd.js, 7777729 B, sha256 9d21192bc45433fd3ee72a1026dc01c1bf2d28a7285876a2527b901b6ff20b5f. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part d60d18b5f51f236f.bin for c:ug-items, 2897141 B, sha256 d60d18b5f51f236f7312d200f553c4b1a967f186953f580e73b4778959decc7f. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part cccd2d9df9a6942b.bin for c:mrcp-items, 1790791 B, sha256 cccd2d9df9a6942b1125ef506651c151e52bb1cfa7e41ea6cfb020d0d08c6aeb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part cccd2d9df9a6942b.bin for c:mrcp-items, 1790791 B, sha256 cccd2d9df9a6942b1125ef506651c151e52bb1cfa7e41ea6cfb020d0d08c6aeb. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 6289

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
