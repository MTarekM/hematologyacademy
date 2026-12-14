# z484: the Step 2 CK bank carries the night's repairs

Deployed 14 Dec 2026 06:54 EET. Commit `c4abf79`, run 49215569062, jobs build / report-build-status /
deploy all success.

## What shipped

- `s2data-b710f7d2bc2d86b3.js`, 7,777,941 B, sha256
  `b710f7d2bc2d86b3dffa0acfae2e74622aa8655036e3db2fece564ecfe38db93`. The served Step 2 CK bank with
  504 patches over 63 batches applied on base `c59ea223`, zero conflicts.
- Growth 6,102 B over the 7,771,839 that was served. The writer lane proved the same code reproduces
  the untouched bank byte for byte, so the growth is content.
- `index.html` re-pointed from `./s2data-66cd424b.js`, which is retained as the rollback.
- Label moved in one commit: `version.json` build z484, `index.html` ha-build z484, `sw.js` BUILD z484.

## Read back from the origin after deploy

- `s2data-b710f7d2bc2d86b3.js` 200, 7,777,941 B, sha256 `b710f7d2...` exactly as delivered.
- Served bytes open with `window.__S2DATA=[` and close on the last item's `"n":202813`.
- Parsed out of the served file: 2,887 items, 14,435 options, 2,887 distinct non-empty `ak`.

## What did not move

- Entry `assets/entry-40b21eaa9d156373.js`, 74,689 B sha `40b21eaa`, still asking for
  `app-8aa95b89ffcb5f1b.js`.
- App chunk 11,081,055 B sha `8aa95b89`, `haMorphReports` 1,755 keys (ash 649, bca 298, bly 430,
  bmy 251), neither refuse key present. The morphology cardable set is byte-identical to z483.

## Rollback

`git revert --no-edit c4abf79` restores `index.html`, `sw.js` and `version.json` to z483 and leaves
the new file unreferenced.
