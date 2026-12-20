# How the served Step 1 chunk is built, 9 December 2026

Written because the served bank turned out not to be rebuilt from the chapter
files, and nothing in the repo said so.

## The chain, top to bottom

1. `index.html` names one Step 1 chunk, `step1-<md5[:8]>.js`. That file is
   committed and is the served bank: a single `window.__UGDATA=[...]`.
2. The chunk is written by `dev/pack_step1_v2.py <bank.json>`, which also writes
   `registry-<md5>.js`. Its gates are the guard (previous chunk, drops file),
   the licence gate and the coherence check.
3. `deploy.py --build zNNN` then writes `version.json`, the entry copy and the
   app chunk, and prunes stale build output.
4. The bank JSON the packer consumes is the bank of record. Until today it lived
   only in `/tmp/merge/`; it is now kept on the branch `bank-of-record` at
   `dev/step1-merged-bank-v16.json`, not on main, because Pages publishes main
   and dev/ with it (13,358,282 bytes, sha256
   `9fb75b05cb2f0e03abfc7167fcdafbf1e45c61fcc3f85653708c951b6b19ba24`,
   3,838 items) and copied to Drive as `step1-merged-bank-v16-2026-12-09.json`,
   id `1JyDM2_cSQfCKUepdSMvQJp_pypTRHtmV`.

## How the bank was made, in order

The order below is reconstructed from file mtimes and from id-level diffs
between the saved bank versions. No manifest records the sequence: the merge
manifests list which chapter files were in scope, not the order the passes ran.

| bank file | items | what happened | source |
|---|---|---|---|
| s1-bank-merged.json | 3,884 | six chapter frozen files merged | git v79, car v29, end v18, mul v9, derm, pathology v12; see `DEPLOY-RECORD-step1-merge-2026-12-09.md` |
| s1-bank-final8.json | 3,932 | +48 s1-gen-1120..1167, then the grammar and voice passes | `/downloads/s1-gen-frozen-v35.json`; `gen3..gen6.py`, `merge_gen.py`, `merge_missing.py` (per cent to percent, Objective clauses stripped, quoted source fragments cut, `fact_source` dropped) |
| step1-merged-bank-v13.json | 3,818 | 114 legacy ids retired | `drops-114.txt`, `retirements-2026-12-09.txt` |
| step1-merged-bank-v13-88.json | 3,730 | 88 ugA ids retired | `drops-88.txt` |
| step1-merged-bank-v14.json | 3,926 | v13 plus the 108; superseded, built before the ugA retirement | as below |
| step1-merged-bank-v15.json | 3,838 | v13-88 plus the 108 published-but-unmerged rows | pathology r1 +83, immunology patch9 +23, legacy voice v2 +2; `census-merge-report.json` |
| step1-merged-bank-v16.json | 3,838 | v15 with the ugA answer-index shuffle (246 items, seeded per item id, key text moved with its text) | this run |

Chunks produced from this lineage: `step1-1d7dee81.js` (build z208) from v15,
`step1-45f8cc7d.js` (build z209) from v16.

## Two facts worth keeping

- `dev/build_step1_chunk.py` exists, has never produced a served chunk, refuses
  to run once the served chunk has moved from `step1-b682bda3.js`, and its
  manifest lists three chapters (Immunology applied, Legacy items
  pending-build, ugA pinned-owner-file). Microbiology is absent from it.
- The packer rebuilds the notes string from `option_notes` at pack time and
  never carries a source `distractors` field through, so bank-level staleness in
  that field cannot reach a student.

## The notes patch is string surgery on a built bundle

The card's two notes render sites were patched in the built chunk by
`dev/patch_notes_letters.py`, because the app source is not in this repo: the
served `assets/App-*.js` is an artifact and `dev/patch_app.py` is the only thing
here that edits it.

What the patch changes: the served notes string is built by the packer in bank
order, the card permutes the option display order per session and numbers the
letters by display position, and the string used to be printed verbatim. The
patch prints one line per note under the display letter of the option that note
describes, and prints the paragraph unchanged when the string does not parse
into one note per option.

A rebuild of the app from its real source will silently undo this unless the
same change is made there. The defect returns with the rebuild, and nothing in
the build will report it.
