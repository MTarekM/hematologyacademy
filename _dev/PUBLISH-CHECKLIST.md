# Publish checklist

Every publish that touches a bank runs this in order. Steps 4 and 5 are the two that catch the faults
this programme has actually had, so they are not optional and their output goes in the report.

1. **Before anything**: the tip Pages run is `completed`, not `in_progress` and not `queued`. A push
   during a build cancels the run.
2. **Build the artefact from served bytes, not from a working copy.** State the plaintext sha you
   packed from and the artefact sha you produced. A pack whose provenance is unstated is not packed.
3. **New content-addressed names only.** Never overwrite a served chunk, part or stylesheet. The old
   file stays as the rollback.
4. **Pack divergence, before publish.** For every id the pack and the plaintext both carry, compare
   stem, ask, options, answer, explanation, chapter, topic and source. The number that differ must be
   0. This is the check that would have caught the stale Step 2 CK pack that served 834 of 2,887
   items from the pre-repair text: `_dev/pack_vs_plaintext_2ck.py` for the comparison,
   `_dev/repack_ug_items.py` for the repack.
5. **Pack divergence, after publish, against the SERVED pack.** Same comparison, run against the
   bytes the origin returns, not the file just written: `_dev/assert_pack_z487.py` is the shape of it.
   Print the served part name and hash, the plaintext sha packed from, the row count, and a per-id
   result for the canary set.
6. **Label in the same commit as the assets**: `version.json` build, `sw.js` BUILD and the
   `index.html` ha-build meta tag move together. No bump for a docs-only push.
7. **Read the served counts back**: `_dev/refresh_served_counts.py` regenerates `served-counts.json`
   and `_dev/served-counts.md` from the origin and commits only if the block changed. A block naming
   an older build than the one served is a defect.
8. **Report what the commit touched, file by file with before and after.** Never "nothing else moved"
   unless the whole site was compared.

Banks without a plaintext cannot be checked this way and must be named as unverified in the report:
Step 3 has 1,925 rows that exist only inside the `c:ug-items` pack.
