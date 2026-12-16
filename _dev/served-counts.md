# Served counts

Generated 2026-12-16 11:43 UTC+02:00 (2026-12-16T09:43:38Z) from https://mtarekm.github.io/hematologyacademy/ at build z734.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5720 | 5720 | step1-5997f89833f8f845.js | 19456947 | 5997f89833f8f845... |
| Step 2 CK items | 2927 | 2927 | s2data-e08978ab.js | 7926332 | e08978ab9aa69274... |
| Step 3 items | 1925 | 1925 | cbd003be3065897a.bin | 2935625 | cbd003be3065897a... |
| MRCP Part 1 items | 4706 | 4706 | 560fcc6876981001.bin | 2126075 | 4dbe83112d935396... |
| MRCP Part 2 items | 2357 | 2357 | 560fcc6876981001.bin | 2126075 | 4dbe83112d935396... |
| Total of the five counted banks | 17635 | 17635 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-5997f89833f8f845.js, 19456947 B, sha256 5997f89833f8f845cf43a1979bbfac7c9273d3f00f2e3177bb304e7e28efffb9. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-e08978ab.js, 7926332 B, sha256 e08978ab9aa692740111a47cf4e83525de2424b8f9da36864e5b589b0d2b4984. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part cbd003be3065897a.bin for c:ug-items, 2935625 B, sha256 cbd003be3065897a9ef70be572217481349780e9b281ca0c61131a6b022a201c. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part 560fcc6876981001.bin for c:mrcp-items, 2126075 B, sha256 4dbe83112d935396d19ce15cfe39461b8fc706eff6bcb52a5d8b65419d484c9a. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part 560fcc6876981001.bin for c:mrcp-items, 2126075 B, sha256 4dbe83112d935396d19ce15cfe39461b8fc706eff6bcb52a5d8b65419d484c9a. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2927, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 7063

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
