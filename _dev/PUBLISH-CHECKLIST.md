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
6. **Every file the entry preloads must return 200 before a build is called good.** The entry names
   a Vite preload map, and a dynamic import rejects if any name in it is missing, which is how a
   deleted stylesheet turned into "Could not open the bank just now" for every signed-in student on
   14 Dec. Fetch each name relative to the entry's own directory, not the site root, and require
   200 with the right content type. The names are relative to `assets/`.
7. **Label in the same commit as the assets**: `version.json` build, `sw.js` BUILD and the
   `index.html` ha-build meta tag move together. No bump for a docs-only push. This is not
   bookkeeping: the in-page `check()` fetches `version.json` on every load and compares its `build`
   against the page's own `ha-build`, and when the served build is higher it HEADs the entry and does
   `location.replace('?v=' + build)`. A mismatch between those two is therefore not cosmetic, it is a
   forced reload for every visitor, and a `build` that lags the assets pins visitors on the old shell.
8. **Regenerate the registry when the step1 chunk name changes.** `registry-<hash>.js` carries
   `banks.ug.bank`, and a fold that swaps the chunk name must rewrite it to the file the site loads.
   Nothing reads that field today: the only reader of `window.__REGISTRY` in the app takes
   `sections[].modules[]` for the chapter list and never touches `bank`. That is exactly why it goes
   stale unnoticed, and a served file that names the wrong bank is a trap for the next lane. Both the
   z490 and z492 folds missed this and the pointer named step1-8edc3281.js while the site loaded
   step1-4a77068bb4bda573.js and then step1-b90ac41847935431.js. Removing the field is the end state;
   until then it is kept true by hand.
9. **Read the served counts back, on every deploy, in the same run.** `_dev/served_records_2026-12-17.py --write`
   regenerates meta.json, banks.json, served-bank.json and served-counts.json in one pass over the origin
   with one stamp, `_dev/assert_records_agree_2026-12-17.py` fails naming any disagreement with the served
   page, and the commit happens only if the
   block changed. Run it after every deploy, not only when a counted part changed, because the block
   also names the build it was generated from and that label goes stale on a deploy that touches no
   bank. The counts cannot honestly ride in the label-bump commit: they are read from the origin, and
   the origin only serves the new build after the push lands. So the sequence is push, let Pages
   finish, regenerate, push the block, and only then report. If a run is interrupted before the block
   lands, the report must say the block lags and which build it names. A block that names an older
   build than the one served, with nobody saying so, is a defect.
10. **Report what the commit touched, file by file with before and after.** Never "nothing else moved"
   unless the whole site was compared.
11. **Compare the key sets, not only the fields.** `_dev/guard_new_keys.py` takes the served rows and the
   built rows and fails if any id gained or lost a key. A field-level before-guard cannot catch this,
   because it iterates the fields the old row already had: on 14 December a provenance edit carried a
   `note` field no row had, the guard had been widened to treat an absent field as empty, and a line of
   our own bookkeeping about the roster was served inside a Step 1 item. Run it on every fold that
   writes whole rows or fields from a delivered file, before the push.
12. **Before restoring a field on a row, list the row's keys and ask what is standing in the field's
   place.** On 14 December a 169-row `fact_source` restore was applied to `c:mrcp-items` (z503) and
   reverted within the hour (z504): every one of those rows carried a `citation_only` object exactly
   where the quote had been, because a deliberate licence strip had put it there. The restore's own
   pairing check compared the value against evidence fields and never asked what occupied the slot.
13. **The rec-tombstone assertion runs on every publish, against the chunk the served entry names.**
   `node _dev/patch_rec_tombstone.mjs --verify https://mtarekm.github.io/hematologyacademy/assets/<chunk>.js`
   must exit 0. The app chunk is rebuilt on every publish, so the patch has to be re-applied each time,
   and a publish that forgets it does not error: deletions quietly go back to resurrecting. Resolve the
   chunk name from the served entry (or `version.json` plus the entry's import) rather than typing a
   filename, or the assertion can pass on a file nothing loads.
14. **A content-hashed asset goes where the entry resolves it.** `assets/entry-<hash>.js` imports
   `./app-<hash>.js`, which resolves under `assets/`. On 14 December the new app chunk was committed at
   the repo root and served 404 for two minutes while the entry that imported it was already live
   (z505, fixed in z506). After any rename, request the new URL before calling the publish done.


Banks without a plaintext cannot be checked this way and must be named as unverified in the report:
Step 3 has 1,925 rows that exist only inside the `c:ug-items` pack.
15. **The citation-shape guard runs against head on every publish, and a non-zero exit is a stop.**
   `python3 _dev/check_citation_shape-v1-2026-12-14.py --entry https://mtarekm.github.io/hematologyacademy/index.html`
   resolves the Step 1 chunk and the Step 2 feed from the entry (it refuses rather than guessing if the
   entry names none or several), reads all six fields a citation can ride - source, source_page, page,
   source_book, tag, topic - and runs four prefix rules plus three shape rules: a newline in the value, a
   run of two or more navigation tokens, or more than 800 characters with no URL. Exit 0 clean, 1 dirty
   with the offending id, field and value, 2 instrument fault, 3 entry fault. It prints both banks and the
   file and sha it measured on every run, which is what makes a clean line mean something. Added after a
   574-row repair had to be cut for citations minted from the first line of a stored page; the rule is in
   `_dev/citation-rule-2026-12-14.md` and this step is its check.
16. **A chunk is named from its own content sha256, never from a transfer or blob identifier.**
   When a file arrives as an attachment, the transport reports a blob hash and the file has its own
   sha256, and the two look alike. On 14 December the z537 chunk was named `app-aea02203.js` from the
   transfer blob hash while its content sha256 began `b5cf87d0`; nothing was corrupted and the build
   worked, but every lane that trusts a chunk's name to identify its bytes was trusting something
   false, and a guard that refuses a chunk whose name does not match its content could not run against
   it. Fixed at z539 by serving the same bytes as `app-b5cf87d0.js` and repointing the entry. Before
   naming any content-addressed asset, compute sha256 of the bytes on disk and take the first 16 hex.
17. **The authoritative entry is version.json's `entry` field.** `index.html` names an entry twice: the
   importmap KEY `./assets/entry-4ce9ba657d8b.js`, which is stable on purpose and is deliberately not
   the built file, and the importmap VALUE, which is. A check that greps `index.html` for the first
   `entry-*.js` can pick the key and report a 404 on a healthy build - it happened while verifying z540.
   Read the entry from `version.json`, fetch that path, then fetch the chunk the entry itself names.
18. **Every field on the served items is either used by to() or deliberately dropped with a reason.**
   `node _dev/audit_to_fields.mjs --chunk <served chunk> --bank <items file> [--bank <items file> ...]`,
   exit 1 on any unaccounted field. The chunk supplies its own allow-list: it extracts the field names
   to() reads or writes, and everything else must appear in an INTENTIONAL map with a reason string.
   That is the point of the check - it derives its expectations from the artefact under test, so it does
   not need maintaining when to() changes; only a field someone deliberately drops needs a new entry.
   It exists because this site has paid for the same fault twice: 35 payloads whose option_notes never
   reached a student, and the audio control that was in the code, correct, and did nothing because to()
   built a fresh object naming only the fields it knew. A transform that silently drops what it does not
   recognise is the recurring fault here, and this is the check that makes its silence loud.
   The map currently records three rulings, not defaults: faK (the field-to-page mapping key, not
   content), objective (it states what the item tests and names the discriminator the answer turns on,
   so printing it above the stem would be a hint), and option_notes (a duplicate container: the field
   appears zero times in the chunk, and all 866 items carrying it also carry a non-empty distractors
   string that already contains the note text). The rest are mechanical: internal keys, section and
   chapter codes, provenance and print-layout fields. The 310 null-and-empty tag items are recorded as a
   known population that is not work.
   Run it over the served banks at every publish, and over the encrypted packs as well, since MRCP,
   transplant and conference are unmeasured by the app lane. **A pack that reports an unaccounted field
   is not ruled on by the deploy lane** - it goes to the app lane, because that map is where a decision
   gets recorded rather than assumed. File `_dev/audit_to_fields.mjs`, sha256
   905d8e10fec1d492ff9b6da98f393c0fe695f8c45e45a64877675af83c2afde1, 3,954 B, added at z541.
20. **Every file the served page names returns 200, and the check says what it cannot see.**
   `python3 _dev/check_preloads.py` - reads version.json for the entry, the entry for every asset path
   it preloads, and index.html for every src/href and every importmap value; fetches each from the origin
   with no session; fails (exit 1) on any non-200, any HTML body where a script or stylesheet was named,
   or a size the entry contradicts. The importmap KEY is printed as a key and not fetched - it is a stable
   name, not a file, and fetching it is the trap in step 17.
   Why it exists: on 14 December the repository shrink deleted assets/app-DnmnapCJ.css, which the entry
   preloads before it will import the app chunk, and every signed-in student got "Could not open the bank
   just now" for four hours. Nothing a signed-out check could see showed it, because the deploy verified
   the files it thought mattered rather than the files the page names.
   **A signed-out load proves only the shell.** The run prints that sentence every time, and it is the
   second half of the rule: where a check cannot sign in, it must say so rather than call the open
   verified, and the site's own startup report is the evidence of record for anything past the auth gate.
   Proven in both directions at z542: 9 files, all 200, exit 0; with one planted missing path, exit 1.

21. **A value that describes a moving thing is derived at build time or printed beside the live value,
   never typed once and reused.**
   Four faults in one day, all one fault: `deliver.py`'s store fields, the Step 1 writer's pinned
   extract, the record's own store pin, and the hashed filename in a hand-made index patch. Each was
   true when it was written and false by the time it ran, and none of them errored.
   **Corollary on checks: a size comparison is not an identity check.** At z544 the s2data swap kept
   `index.html` at exactly 13,920 bytes and moved only its sha; `meta.json` and `version.json` both
   moved at constant size earlier the same afternoon. Any gate that compares byte size rather than
   sha256 reports a changed file as untouched. Compare the sha, and where a size is printed, print it
   beside the sha rather than instead of it.

18. **The import map's value must equal the ha-entry meta, compared name to name, before any publish.**
   `python3 _dev/check_bootmap.py` (and the same assertion inside `_dev/check_preloads.py`, which now
   refuses before fetching a single file). On 15 December z695 repointed the ha-entry meta at
   `assets/entry-810fe957.js` and left the import map's stable key pointing at `./assets/entry-4a2529d0.js`.
   Both files were served, both were 75,004 bytes, both hashed to their own names, and the site did not
   boot: the boot guard resolves the app through the map, so a signed-out browser sat on "Still loading"
   having fetched one resource, the stylesheet. Every byte check passed because every file the page
   named was there. The lesson is not about the import map: a byte check answers "are the files there",
   a smoke test answers "does it run", and only the second is the question a student asks. A deploy check
   that cannot observe the app start cannot see a deploy fail.

19. **A generated page is re-cut in the same run that publishes it, never carried over.**
   The deferred-loader page goes stale the moment the bank or the index moves, and on 16 December it
   went stale twice inside an hour: the s2data feed changed at z704 and again at z706. So a page that
   was cut an hour ago names a bank the site no longer serves, and nothing in it says so.
   **Before any publish that includes it: re-cut it against the index about to be served, with the app
   lane's own command - `recut_loader.mjs --in <served index> --out <file>` - which measures the banks
   itself, so nothing is carried by hand and nothing is remembered. If the re-cut does not verify, the
   publish does not include the page, and the lane says so rather than shipping the previous cut.**
   The same rule applies to any artefact derived from the index or the bank set: the derivation runs in
   the publishing run, because a derivation that is a file on disk is a measurement of an older site.

20. **Old builds are pruned on purpose, so a previous build cannot be read back from the origin.**
   A publish does not delete, but a pruning pass does: commit 85a7c01 deleted 448 files, the published
   set is about 0.66 GB, and a previous build's chunk or pack part returns the app shell or 404 at the
   origin. `meta.json` names the current set only (974 parts at z834), so the origin cannot answer "what
   changed since the build I compared against". Any lane that needs an id-level diff across builds keeps
   its own copy of the previous build - the plaintext it folded from, or the part it read - before the
   next pruning pass. The deploy lane states this in the `pruning_note` of `served-counts.json`; this is
   the rule that note points to. The cost of skipping it is not hypothetical: on 17 December a lane ran a
   signed-in browser scan of the live packs against a two-build-old export whose part had already been
   pruned, and spent the scan looking for a bank that was never in the families it read.

## The build gate (added 16 December 2026, after the owner could not open the site at 21:43)

NEVER push while the Pages API reports a run in progress. Two overlapping deploys are how a
tab ends up holding an index.html that names a chunk the edge has not got yet; the owner saw
`TypeError: Failed to fetch dynamically imported module` and the module was fine.

    T=$(cat /home/sandbox/.vault/github-pat-39b78a/password)
    until curl -s -H "Authorization: token $T" \
        https://api.github.com/repos/MTarekM/hematologyacademy/pages/builds/latest \
        | grep -q '"status": "built"'; do sleep 10; done

Also: a publish never deletes the previous chunk, entry or pack part. Old files are the rollback.

## The live tab checks, run at the gate before any publish

Two checks that a static read cannot make, both against the release gate (local serve, QA backend, real packs, key read at request time) and not against the origin. They sit here because both concern what a person sees when a stored preference meets new data, and both are cheap:

1. THE DOWNLOAD SWEEP. Every lecture and guideline row's Download control opens a file: 985 of 985 on the served build (19 December). A sweep that reports a count, not a sample.
2. THE STORED-FILTER EMPTY TAB. Load the gate with a stored style filter that hides everything - set `qb-style-filter` to `short` (or `qb-origin-filter` to `supplied`) where no row matches - and confirm the question bank says `0 shown: N hidden by Question style` and offers "Show all styles this session", that the button restores the view in one click, that it writes nothing to storage, and that a reload brings the stored filter back. Then confirm the same notice does NOT appear while the bank is still loading, and does not appear on a filter that merely narrows.

Why the second is a check rather than a proof: the served bytes are proven read-only on this (`_dev/SERVED-STYLE-FILTER-PROOF-2026-12-19.md`, four parts, byte offsets, app-DJAKIyx-.js sha 96290d3e) - one read per key at module evaluation, closed-set validation, one write per key inside the explicit setter, recovery session-only, notice gated on a non-empty list with zero shown. What the bytes cannot prove is that the buttons are visible on every screen that calls the renderer, and that is what the tab shows.

## The three pre-push checks, and what they are not

Before every publish, run `python3 _dev/pre_push_checks.py` (exit 1 refuses the push). It runs:

1. `_dev/check_preloads.py` — every file the entry preloads answers 200 at its committed byte count.
2. `_dev/check_imports_2026-12-17.py` — every static import in the served entry and app chunk resolves 200, each
   specifier resolved against the URL of the file that imports it. (A probe that resolved against the origin root
   reported two false 404s on 17 December for files that serve fine under assets/.)
3. `_dev/inventory_hashed_2026-12-17.py --compare ... --origin` — no content-hashed name the served page or its
   rollback target references has gone missing or non-200. A name leaving the tree is information; a referenced one
   is a failure.

THE SAME SCRIPT IS INSTALLED AS A GIT PRE-PUSH HOOK, and this clone has `core.hooksPath=/dev/null`, which disables
hooks. To let it fire, push with the hooks path named:

    git -c core.hooksPath=/downloads/wt-s3/.git/hooks -c credential.helper=... push origin HEAD:main

WHAT THAT IS, STATED SO NOBODY LATER READS IT AS MORE: a wrapper is discipline, not a control. A push from another
clone, or any invocation that forgets the flag, skips the hook entirely. Binding every publish needs a token that can
write a workflow file, which is the owner's decision and has not been granted. Until then, "hook installed" does not
mean "cannot be bypassed".

### A name this push introduces is not a missing name

`inventory_hashed_2026-12-17.py --origin` compares the names the served page references against the origin. Mid-push
the origin still serves the PREVIOUS build, so a name the new page introduces answers 404 by definition. The correct
predicate is whether its bytes are committed at HEAD: if they are, it is reported as NEW and is not a failure; if they
are not, it is NOT SERVED and refuses the push. This bit z888 on 17 December and cost one push attempt. A check that
fails for the right reason in the wrong direction is still a check that lies about the state.

## The record is written last, from the built page

A record that is regenerated AFTER the publish lands in its own build, so during that build the origin
still serves the previous records - which is how served-bank.json came to name z906 while z908 was
served. So the records are written in the SAME commit as the fold, before the push, with

    _dev/served_records_2026-12-17.py --source local --build <the build the push will create> --write

--source local reads the built tree on disk, not the origin, because at that moment the origin is still
the previous build. The tool then asserts, after writing, that the record equals the page on disk on
name, size, sha and the counts record, and exits 1 without the caller committing if it does not.

## meta.json ships with the records

meta.json is rewritten by every records pass and MUST be staged with them. It was left unstaged in the
z909 and z910 commits, so the served meta.json carried a z908 build stamp while the worktree copy said
z910 - the parts list was right in both, which is exactly why it went unnoticed for two publishes. The
fold writer refuses to run when the worktree meta.json is not the served one, so the next fold would
have caught it anyway; stage it and the refusal never fires.

## A distractor is a wrong clinical belief, not a note about the item

The test, settled on s1-psy-10 on 2026-12-17: would the sentence still make sense spoken by a clinician to a
colleague about the patient? "The MAOI raises all three" passes. "Invites the muddle" does not - it is a
sentence about the question, not about the medicine. Same class of fault as a build note in a served
field: text about the item rather than about the case. Reasoning about why a class does what it does
belongs in the explanation, not in an option.

s1-psy-10 itself is FROZEN in the step1 writer: a payload naming it is refused before any before-value is
read unless it carries main's decision in a top-level main_decision or decision string.

## The hook runs on a plain `git push` from the worktree

17 December 2026. core.hooksPath in /downloads/z299 is set to /downloads/wt-s3/.git/hooks, so the
worktree's own configuration names the hook. It was /dev/null before, and the checks ran only when
the push carried `-c core.hooksPath=...`, which is a hook the next person in a hurry skips.

One thing still overrides it here, and it is not ours: this environment injects
GIT_CONFIG_PARAMETERS with core.hookspath=/dev/null on every command, and a command-line setting
beats the config file. So in this sandbox the hook runs on a push written as

    env -u GIT_CONFIG_PARAMETERS git push origin deploy-lane:main

(or with `-c core.hooksPath=/downloads/wt-s3/.git/hooks`, which beats the injected value). A push
written as a bare `git push` still skips it here, and nothing in the repository can change that. On
a machine without that override the config alone is enough.

The honest limit is unchanged and belongs beside it: this binds pushes made from this worktree. A
push from another clone skips it, and binding every publish regardless of who pushes needs a token
that can write a workflow file, which is the owner's decision.

Proof the control bites, 17 December: a scratch commit whose index.html named
assets/missing-probe-<id>.js, a file in neither the tree nor HEAD, was refused - exit 1, the missing
file named, no ref updated. The scratch commit was then dropped; nothing reached main.

## Two rules added 18 December 2026, after the app-chunk import outage

### The entry is published at a stable name and the chunk imports that name

The app chunk statically imports the entry, and the entry loads the chunk through Vite's
`__vite__mapDeps` array. Each named the other, and each name was the other's content hash, so renaming
either dangled the other. z926 shipped two dangling static imports and the app did not boot for a
signed-in student; z929 repaired one literal and its own rename reintroduced the other.

The fix, in force from z932: the entry is published at **assets/index-live.js**, the chunk imports
`./index-live.js`, and index.html loads that same URL. One URL per module, imported once.

- `index-live.js` IS A NAMED EXCEPTION to the hash-in-name check, in the same list as
  `step1-subtopics-*`. Its name does not describe its bytes and that is correct.
- `_dev/check_local_imports.py` enforces the graph from the tree, not from the origin: it follows
  index.html -> entry -> chunk and reads both static import statements and the mapDeps array. The
  origin-reading check can only see an origin that is not yet broken.

### The app chunk is pruned two builds back, never the one just superseded

The origin sets `max-age=600` on the entry and the page, and sw.js activates late, so a returning
student's first load after a deploy can be served from a cache holding the previous entry. If the
previous chunk was deleted in the same commit, that cached entry imports a file that no longer exists -
the same outage, one build later, for exactly the people who visited before.

So: when publishing a new app chunk, delete the chunk two builds back and keep the one just superseded.
It costs a file that is already served, closes both windows, and gives the app the same rollback chunk
the rest of the estate keeps.

The service worker's one-load gap is INHERENT to sw.js activating late. Retaining the chunk makes it
HARMLESS, not absent. Do not record it as fixed.

### A superseded app chunk is pruned by AGE, not by count (18 December 2026, evening)

GitHub Pages does not let us set headers, so index-live.js is served with `max-age=600` and cannot be
made `no-cache`. That makes the retention window the only lever we have: while a student's browser may
still hold an entry from the last ten minutes, every chunk that entry can import must still exist.

So the rule is not "keep one old chunk" but "keep every chunk younger than a day":

- When publishing a new app chunk, delete only chunks whose replacement is more than 24 hours old.
- Never delete the chunk the currently cached entry imports - which, for ten minutes after a publish,
  is the previous one.
- The entry name is stable (index-live.js), so the browser's cached entry is always the previous
  build's entry; that entry imports the previous build's chunk, and that chunk is what must survive.

This costs a few megabytes of already-served files and removes the whole class: a cached pointer to a
chunk that no longer exists. Recorded with the same caveat as the service worker gap - retention makes
the stale-entry window harmless, it does not remove the window.

### Publish the source lane's own filenames. Never rename a handover file.

18 December, the last hour of the outage: this lane renamed the source lane's `vendor-Q3MMG5jO.js` to
`vendor-BSIaP5qf.js` because a file of that name was already served and the sizes matched to the byte.
They were not the same file. Both are 223,639 B; ten characters differ, all of them in the final export
list. The served one exports a,c,h,j,r; the entry imports b,c,j and the app chunk imports b,r,y. So the
page could not link - no chunk request, no console error, no service worker - for two hours, and every
size check in the estate passed because the size was right.

THE RULE: publish what the lane hands over, under the name it hands it over with. If a stable entry name
is wanted, add a wrapper that re-exports it; do not rename, do not substitute, do not "alias because the
bytes match". A content-hashed name is a claim about the bytes; a renamed file is a claim this lane
cannot keep.
