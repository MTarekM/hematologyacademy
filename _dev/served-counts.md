# Served counts

Generated 2026-12-14 08:39 UTC+02:00 (2026-12-14T06:39:45Z) from https://mtarekm.github.io/hematologyacademy/ at build z486.

Every number below is counted from bytes fetched from the origin, not from the working copy.

A row counts as an item when: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it.

| bank | items | distinct ids | part | bytes | sha256 |
| --- | --- | --- | --- | --- | --- |
| Step 1 items | 5616 | 5616 | step1-8edc3281.js | 18824991 | a65fe69bb5abab87... |
| Step 2 CK items | 2887 | 2887 | s2data-b710f7d2bc2d86b3.js | 7777941 | b710f7d2bc2d86b3... |
| Step 3 items | 1925 | 1925 | a99fa003604990b9.bin | 2926019 | a99fa003604990b9... |
| MRCP Part 1 items | 4081 | 4081 | 50bb2ee600cbabe7.bin | 1579610 | 50bb2ee600cbabe7... |
| MRCP Part 2 items | 1588 | 1588 | 50bb2ee600cbabe7.bin | 1579610 | 50bb2ee600cbabe7... |
| Total of the five counted banks | 16097 | 16097 | n/a | - | - |

Sources and tests:

- **Step 1 items**: served file step1-8edc3281.js, 18824991 B, sha256 a65fe69bb5abab870a7ff75ff7e99d5c2e1a0f821ef92234f2bcddaca98d35fe. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 2 CK items**: served file s2data-b710f7d2bc2d86b3.js, 7777941 B, sha256 b710f7d2bc2d86b3dffa0acfae2e74622aa8655036e3db2fece564ecfe38db93. Test: a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **Step 3 items**: served pack part a99fa003604990b9.bin for c:ug-items, 2926019 B, sha256 a99fa003604990b9d3a3b7274cc91649454933fcdb5689f0fc2efde0fb2d8759. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 1 items**: served pack part 50bb2ee600cbabe7.bin for c:mrcp-items, 1579610 B, sha256 50bb2ee600cbabe7d116a03a71634972f4817295c43b06fae29cf8f2659f10fc. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it
- **MRCP Part 2 items**: served pack part 50bb2ee600cbabe7.bin for c:mrcp-items, 1579610 B, sha256 50bb2ee600cbabe7d116a03a71634972f4817295c43b06fae29cf8f2659f10fc. Test: decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take the row list, then a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it

Cross-checks carried in served-counts.json: Step 2 CK rows inside the same pack (cross-check only) 2887, Step 1 rows inside the same pack (cross-check only) 23, MRCP rows in the pack (all parts) 5669

Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of the previous build.
