## z1104 (2026-12-27): Videos tab carries every ASH-SAP chapter

- videos-09e058b8904be7ab.js replaces videos-060d84782cd1b4eb.js (kept for rollback). videos-data-caafa6aea27fbeaa.json lists 49 chapters (ASH-SAP 9th edition chapters 1-49, chapters 8 and 9 in one set, plus 8th edition chapter 1 molecular), 287 videos: each chapter's parts and shorts. Full lectures are left out (over jsDelivr's 20 MB file limit).
- The video files and poster frames live on branch video-files (orphan history, tip 6991879), remuxed with faststart so playback starts at once, and are played from https://cdn.jsdelivr.net/gh/MTarekM/hematologyacademy@6991879af0bd8ea3707e10a3b6d7e63651aa6c6b/v/<key>/<file> in a plain video element (progress, resume, auto next part). YouTube ids still play through the old embed path.
- Chapters start collapsed when there are more than three; the lecture-page strip now shows for every chapter key (sap9-1..49, sap9-9 alias of sap9-8, sap8-1).
- Data built by /home/user/vstage/make_data.py from the rendered files (titles from the video scripts). Touches no App chunk byte, no data, no other add-on.

## z1077 (2026-12-24): lecture builder reads any answer format; status line on paper pages

- essays-end-4edf5b8dc43e0400.js -> essays-end-02e7b61e85f593b9.js. The on-device lecture and essay builder takes the answer as a number, a digit, a letter or the option text (and a top-level question list), so papers whose questions are stored another way still get their lecture.
- A paper page with no lecture now says, in one small line, the build the phone runs and how many of the paper's questions it read, so a screenshot shows whether the phone is current and whether the questions are there.

## z1076 (2026-12-24): ASH Education lectures found for every paper

- The app names ASH 2024 and 2025 papers ash24-01, ash25-02 (no slug); the lectures and gap-pack essays are filed as ash24-01-aml-mrd. Name matching (canon) now treats an ASH paper as year + number, in essays-end (essays-end-4edf5b8dc43e0400.js) and essays-panel (essays-panel-491fd0c32dad03e8.js), so 2024/2025 papers find their lecture, and duplicate cards from the gap pack collapse into one.
- The panel's set lookup falls back to the same name rule when the essay map has no entry for a page, so ASH and ASH-SAP pages the map misses still get their essays and lecture.

## z1074 (2026-12-24): lectures beside essays, and tab topics that find their lecture by name

- essays-panel-460b1303efb8c459.js -> essays-panel-c76a97f5621f25e3.js: the essay panel on chapter and lecture pages shows the lecture first (collapsible) where one exists, and takes the sets the essays tab builds on the device.
- essays-end-0ab6e9dbe16a5b1c.js -> essays-end-b7b72bf8684ca850.js: builds again when window.__D grows after the bank first opened; exposes __haEssaysEndLoad, __haLectureHTML, __haLectureByTitle.
- new lecture-finder-efbeea66bb786bf0.js: a tab topic with no lecture link (window.__haLecPH = {label}, "The lecture for this topic has not been written yet.") is looked up by name in data/lectures LECTURES (same name, or the one clearly closest) and opened through the app's own ha-open-tab event; the saved home record is restored straight after. If only an essays-tab lecture matches, it is shown in the card. Section buttons in lectures shown outside the essays tab scroll to their section.

## z1073 (2026-12-23): sealed gap pack v2 (ASH 2026 papers 51-88)

- essays-1c5914b1b8676d8a.bin (829,284 bytes, sha256 matches name) appended last in essays-index.json. Sealed by Mo in Admin from essay-gaps-pack-v2.json.gz (data/fillOnly): 283 essay sets (ash24 103, ash25 68, sap8 25, sap9 49, ash26 51-88 38) and 38 lectures (ash26 51-88), built from the app's own items. Fills gaps only; existing sets and lectures stay.

# Patches made to the served App chunk

The app source is not reachable. Every change to the running app since 6 December is a byte patch to the built chunk, recorded here at the moment it is made. This file is append-only: an entry is written when the patch is applied, never reconstructed later.

## How a patch is applied

1. Take the chunk the entry currently imports as the base. Record its md5.
2. Refuse the patch if the base md5 is not the one recorded below. A patch is not applied optimistically to a chunk that is not its base.
3. Leave the old chunk file pristine. Write the patched bytes as a new chunk named for its md5.
4. Re-point the entry's import to the new chunk name, write the entry as a new file named for its md5, and point index.html at it.
5. Append an entry here: base md5, new chunk, offsets edited, what the patch does, and what it does not touch.

The live rule, as served: the chunk name is the first 16 hex of its own sha256 and the entry is named the same way, so the name and the bytes agree by construction. The earlier md5-based rule described above belongs to the retired deploy.py pipeline and is kept only as history; state which hash you mean whenever you compare a name against bytes.

## Entries

### 0001 - section labels (staged, not yet deployed)

- Base: App-687b7118.js, md5 687b711868d98007361ef8f0e45bddc1
- New chunk: App-279d2f15.js, md5 279d2f157f4fc9be29135cc8f8835fd5, 8,830,485 bytes (+104)
- Offsets edited: the two occurrences of the chain `sec===`tx`?`Transplant material`:sec===`ug`?`USMLE Step 1`:`Clinical hematology``, at 5,989,330 and 5,990,080 in the base. Both replaced with a call to a helper `__secLabel` prepended to the file.
- Effect: every section gets its own label (ch, ug, tx, mrcp1, mrcp2, usmle2, usmle3); anything unrecognised gets "Question bank". Before this, only tx and ug had labels and every other section displayed "Clinical hematology".
- Untouched: no data, no item, no count, no other string. Syntax checked with node --check.
- Not covered: the breadcrumb at offset 8,810,216 has its own map and already shows MRCP correctly.

### Earlier patches (before this log)

Recorded in the repository history rather than here, because they were made as commits: see `git log --oneline`. The entries that touched the served chunk are the ones whose message names a new App-<md5>.js or index-<md5>.js pair. This log takes over from 8 December 2026; it does not restate those commits, and nothing here should be read as a claim about what they did beyond what their commit messages say.

### 0002 - audio control, citation href, exam render, labels (shipped as z121)

Applied on top of 0001 in one build, because the four ship together or not at all.

- Base: App-687b7118.js, md5 687b711868d98007361ef8f0e45bddc1
- Written chunk: App-77c30f86.js, md5 77c30f860246e537e28f82940401d350, 8,831,791 bytes (+1,410)
- Final served chunk after deploy.py re-pointed the entry import: App-51b554eb.js, md5 51b554eba8494589321863b41dbad6ae
- Entry: index-a10235c2.js re-pointed to the new chunk, deployed as index-5781fc28.js
- Edits, all by exact-string substitution with the count asserted before writing:
  1. section labels, two sites (see 0001) - replaced by `__secLabel`
  2. after the ask paragraph in the study card: `__Audio` rendered with `src` from the item's `audio` field, or null
  3. the source line in the answer block: `__Source` renders the first http URL in the string as an anchor, verbatim, and the rest as text; no URL means plain text
  4. after the `Mock exam` heading: a read of `window.__exErr` that renders the message with a Try again button, and names the USMLE or MRCP part when the failure is a missing deck
- The helpers are three functions prepended to the chunk. They reference `w` and `L` at call time, not at load time.
- Untouched: no item data, no count, no other string, no CSS.
- Verified before push: node --check on the final chunk, all four strings present in the served chunk, entry imports the served chunk, index.html loads the new entry.
- NOT yet verified: that a card renders. This is the failure mode a JSX insertion produces, and it is checked on the live site after push, not before.

#### Evidence: shell render, 2026-12-08 10:58

The live site was rendered in a headless browser at 10:58 on 2026-12-08, over the network from https://mtarekm.github.io/hematologyacademy/, at a 430 by 3,000 viewport, and captured as one screenshot.

What the screenshot shows: the sign-in gate in full. The Hematology Academy heading with its logo, the subtitle "Question Bank - Transplant and Clinical Hematology", the Google sign-in card with its instructions and Request access button, the personal code field with its explanation, the Open the question bank button greyed out beneath it, the "Keep it on your home screen" install card with Install app and Not now, the Support the project button, and the footer with About, Membership and prices, Contact +201100724183, Cairo, Egypt.

What that establishes: index.html loads index-5781fc28.js, which imports App-51b554eb.js, the chunk carrying patches 0001 and 0002; the shell mounts, React renders, no error boundary and no missing chunk. So the bundle is not broken at load time.

What it does not establish: anything at card level. The section label on a real item, the audio control, the citation anchor and the exam error state were not seen, because the gate needs a signed-in session that was not available. This is stated here rather than glossed: the four patches are unverified in a rendered card as of this entry.

Rollback rule that follows: z121 is not rolled back because a card could not be rendered. It is rolled back only if a render produces a card that is wrong.

### 0003 - browse rows from the registry (z124)

- Base: App-51b554eb.js, md5 51b554eba8494589321863b41dbad6ae
- Written chunk: App-6f92de90.js, md5 6f92de905667c4b43bbbd322aceb3e5e, 8,832,141 bytes (+1,526)
- Served with: registry-1f36825d.js (866 bytes, md5 1f36825da0246097bede45c7f8f7bb1a) and step1-2af7af28.js (11,849,701 bytes, md5 2af7af2812ab416adf111ad0734458d4, the v4 bank at 3,315 items). One deploy, one entry chunk, three hashed files.
- Edits:
  1. the counts table's section list becomes all seven ids from `__secLabel` instead of three literals (tx, ch, ug)
  2. a section with no items shows "no items loaded" instead of a bare 0
  3. rows group on `ch` with a fallback to `grp`, so a row is a chapter rather than a source book
  4. modules the registry knows about but the pool has not loaded are appended at zero, so the row exists before its data arrives
- Why 3 and 4 together: the served payload carried neither sec nor ch before this morning's swap, so the screen could only group on the source book, which is why "by module" showed one book and a scattering of titles.
- Verified: node --check; all four served files fetched back and hashed; registry parses to ug, 17 modules, 3,315 items.
- NOT verified: that a card renders, and that the counts table renders in a signed-in view. The registry script is read at render time, not fetched, so it cannot fail to load.

### 0004 - the pages bundle, nine entries rebuilt (z127)

- Base: App-6f92de90.js, md5 6f92de905667c4b43bbbd322aceb3e5e, 8,832,141 bytes
- Written chunk: App-938d60dc.js, md5 938d60dc00c7786f9d3747e2f6999866, 8,855,442 bytes (+23,301)
- New entry: index-2d5b89e6.js. The old pair index-2359dd9d.js + App-6f92de90.js stays on disk, so a cached page still loads one React.
- Source: a rebased pages bundle supplied to the deploy agent, built on the served z126 chunk rather than on z120. Bundle b4 (7ded9a12) is withdrawn: it was built on z120 and would have reverted z121 to z126.
- Entries rebuilt, each now carrying a dated "Last checked 8 December 2026" marker: cll, cml, aml, dlbcl, fl, all, myelofibrosis, thalassemia, sickle.
- Verified here, not taken from the author: the two chunks split into 66 page entries each, in the same order, and exactly nine differ, being those nine. Every other entry, the text outside the entries and the prefix before the first entry are byte-identical. At file level one line of 145 differs.
- Also verified: node --check passes as .mjs; patches 0001 and 0002 survive at unchanged counts (__secLabel 3, __Audio 2, __Source 2, __exErr 5); the thalassemia entry keeps its six sections and its alpha/beta, HbH and hydrops text; deploy.py's name, reachability and registry-against-bank guards pass.
- Markers in the served chunk: "Last checked" 14 -> 21 (12 dated 7 December, 9 dated 8 December); source markers whose label carries no year 87 -> 74; pages 67 in both, pages with no dated last-checked marker 49 -> 42.
- NOT verified: the author's counts of 39 -> 16 undated markers and 19 -> 10 thin pages do not reproduce under any definition tried here. Card level is still unseen: the cloud browser would not start today, so no rendered page has been checked since the shell render of 10:58.

### 0005 - Step 2 CK payload, the 782 fix then W3's four chapters (z128, z129)

Two payload builds, each its own build and its own report, both on the same App chunk (App-938d60dc.js) so the pages work is untouched.

- z128: the 782 no-patient fix. Payload part 52a5b4f78222757e.bin, 1,859,372 bytes, sha256 5dfaf328195f389308113b9e7bb12925b2f1d584ac239c319ba477d8a10ba62b. 2,686 s2ck items, 752 differing from the bank before it, 0 ids lost or added.
- z129: W3's four chapters, 431 ids as whole-item merges. Payload part 39aeccaaec052ca5.bin, 1,863,853 bytes, sha256 c9596f108c448f6c7e46f18a12f360e464bbabe4c2fbacf7449b2c86211afb01. 431 differing from z128, 0 ids lost or added, 34 short-stem items in both.
- The z129 commit message quotes a part name from the dry run (d8963353c44da4b5.bin) that no build wrote, because the IV is random per run. The part actually shipped is the one named in meta.json and repeated above.
- Held at z129: 206 Psychiatry ids that the 782 fix changed, obs-66 and psy-285 (open_ratio), and W1's eleven-id repair patch, whose downloaded bytes did not match the hash main gave.

## 0006 - the z141 window, and the rule it adds

Build z141 carried GI combined v2 and was live from 12:27 to 12:29 on
2026-12-08, about two minutes, before z142 replaced it with v3. v2's sex fix
replaced "men" with "women" without word boundaries and produced text inside
other words. The ids that carried a broken token while z141 was live:

s2ck-gi-154, 160, 161, 191, 195, 212, 213, 216, 223, 245, 247, 263.

If a report of a strange word in a GI item ever arrives, check whether the
reader was on z141 rather than guess.

The rule this adds: a merge is not done when the ids, fields and lengths
match. Scan the changed items' text for tokens that the bank does not use
elsewhere. /tmp/scan_words.py does that: it builds a vocabulary from the
pre-merge payload and prints every token in the changed items that is not in
it, plus any word with women or woment fused onto the end of another word.
A transform that rewrites inside words keeps every structural check green;
only the vocabulary check and a human eye catch it.

## 0007 - payload part rule, restated with the count

Before any build that replaces rather than patches, compare the file's id set
against the live id set and report the ids that would be lost. MRCP v2 would
have deleted 1,501 of 2,051 live ids. If the answer is not zero, the build is
an overlay or it does not run.

## Deploy rule: the served chunk is the only base

Any Step 1 cut is the served chunk patched in place. The patch reads the chunk `index.html` currently names, records its sha256 as the base, and refuses to run if the served chunk is not that base. A cut never starts from a snapshot file, and a snapshot file may only be used when the run names its sha and shows that the source it reflects has not moved.

This is what keeps unrelated repairs current by construction rather than by anyone remembering: on 9 December the served chunk carried 83 pathology items (s1-pat-1173 through s1-pat-1255) whose stems and explanations had been rewritten after 8 December, and a build from an 8 December snapshot would have reverted all 83 without any error.

## Non-deployable files

Three snapshot builds in the working files are marked `DO-NOT-WIRE-` and must not be wired, because each carries 6 distinct `s1-rep-*` ids where the served chunk carries 36, so wiring one would silently drop 30 live items (s1-rep-07 through s1-rep-36):

- `DO-NOT-WIRE-served-step1-d7f9fce2-patched-2026-12-08.js` (13,036,760 bytes)
- `DO-NOT-WIRE-served-step1-d7f9fce2-patched-v2-2026-12-08.js` (13,027,076 bytes)
- `DO-NOT-WIRE-served-step1-renumbered-v3-2026-12-08.js` (13,022,370 bytes)

They were renamed rather than deleted so their bytes stay available for the id-set diff. Whether the 30 are renumbered elsewhere in those files or genuinely absent is not settled, and the diff has to say which before any of them is read again for a cut.

## 9 December 2026, 03:32-03:49Z: three cuts, none of them seen rendering

The cloud browser was unavailable for the whole of this window (three acquire attempts, two daemon timeouts and one non-JSON response), so every cut below was verified from served bytes only. Nothing here was ever seen rendering. Recording that plainly so no later reader believes these were checked in a browser.

- z182 (21c01cb): corrected page bundle wired as a self-consistent entry and chunk pair, entry index-7698ae80.js, chunk App-167a2d0f.js md5 167a2d0f92cdcde29e8c2a749d881c11. Verified down the import chain from the served index.html and by per-object comparison: 146 objects, exactly hemophilia, itp and scd-stroke changed, haemophilia-wfh byte-identical to its z179 object.
- z183 (5d2a968): immunology chapter of record applied to the served Step 1 chunk and the two legacy items retired. 105 of 302 chapter ids changed (49 stems, 53 sources, 44 fact_source, 8 option sets, 3 explanations), 3,630 items, chunk step1-b682bda3.js. Key check on the 49 stems: 47 kept the identical keyed option text, and the 2 that moved (s1-imm-c4, s1-imm-c41) moved because their option sets were rewritten, with the key following the rewrite. That is 49 stems and 44 fact_source values live without anyone seeing them render.
- z184 (eefd59f): style set to "academy" on the 2,008 written MRCP Part 1 rows that carried null, so the Academy chip lists them. New part 0440e45073c921e2.bin, 940,083 bytes, sha1 390b949f8bce854b583ea03f88e508a9ff67fad3; the previous part 8b251804a6964604.bin is untouched for rollback. Proven to be a one-field change: every field of every row compared before and after, and only style differs. Served part counts: Part 1 academy 3,159 / pastest 100 / onexamination 100 / passmedicine 100, total 3,459; Part 2 600; whole part 4,059.

## MRCP Part 1 payload: the 550 against its blocks, 9 December 2026

Recorded in `dev/mrcp550-provenance-and-reconciliation-2026-12-09.md`. The live 550 are the reviewed artefact and the blocks are that state before review: the live rows carry a review verdict, an evidence list and a per-option note, and the blocks carry none of the three. Rebuilding from the blocks would replace reviewed content with unreviewed content, so the payload is not rebuilt. The diff is 538 identical, 0 cosmetic, 11 substantive, 1 present on one side only (MRCP1-ENDO-246, which exists only in live because endo block 10 holds 24 rows where every other block holds 25). The eleven are recorded for reconciliation by hand, with MRCP1-GASTRO-036 named as an open clinical question because its two texts make opposite claims about azathioprine in pregnancy. Nothing was repacked.

## 0010 - classical pages: figures on eleven pages, and the build number (z198)

Written by the lecture writer as BUNDLE-PATCHES-0010.txt, applied here with the build number in the same chunk.

- Base: App-167a2d0f.js, md5 167a2d0f92cdcde29e8c2a749d881c11, 10,515,046 bytes. The base md5 was asserted by the applier before it wrote anything, and hashed again by the deploy agent on download.
- Writer's chunk: App-a303abf8.js, md5 a303abf8d2bc3122985b776ee5562582, 10,691,233 bytes (+175,911). Hashed independently on download: match.
- Rebuild: the same bytes were reproduced from the base and the spec with patch_bundle.py, md5 a303abf8d2bc3122985b776ee5562582, byte for byte. Two independent routes to one file.
- New chunk: App-88e77878.js, md5 88e77878a37d83120fedfb9740f5084b, 10,691,323 bytes (+90 over the writer's chunk). The 90 bytes are the build number only.
- Entry: index-7dfd895a.js; index.html and version.json stamped z198.

What the patch does:

- Twenty-two SVG strings inserted at the head of __GLFIGX: 162 registry ids to 184.
- Eleven classical page objects gain figs[2] and a figsNote: thalassemia, ironoverload, vte, transfusion, sickle, hemophilia, ttp, cold-agglutinin, b12-folate, itp-children, scd-transfusion. Anchors per page are the writer's, listed in BUNDLE-PATCHES-0010.txt.
- Six provenance lines rewritten in the same edit, from a claim that the page carried no drawing to a sentence naming the two it carries (five pages) and ttp's own wording.
- 65 pages carry figures after the patch: 54 Guidelines, 11 classical. The classical page count is unchanged at 32.

What it does not touch: no item, no count, no question text, no other page text, no other page's figures.

Checks: removing the insertions reproduces the base byte for byte. node --check passes on both chunks. The registry parses to 184 ids, every new id present and every figure anchor resolving to a key on its page.

Reproduce from the base with: python3 patch_bundle.py App-167a2d0f.js figs-11pages.json

The build number: the string "Build z198 - 9 Dec 2026" is a literal in the same chunk, inserted in the footer component (function Bn(), offset 5,914,572 in the base), rendered small and at 0.55 opacity beside the copyright line, so it is visible on the start screen without competing with it. Same string here, in the commit message, and in build.json's id.

## Patch 1 - Guidelines and Lectures split (hand-applied to the built output, 2026-12-09)

Why: the guidelines tab split on a single field, grp, which carried a type label ('Guidelines') on 54 objects and a discipline label on the other 92, so no object could be both a classical page and a guideline. Evans syndrome was in malignant guidelines because that was the only guideline bucket that existed.

What changed, three edits, exact strings, each unique in the file:
1. Inserted `var SIXCELL={...}` (146 entries, key -> {k:"g"|"l", g:<discipline label>}) plus `LLSEC` and `LlG`/`LlL` immediately before `var Ll=[`. LLSEC builds the discipline tree from SIXCELL per section; Ll is untouched for other readers.
2. `x&&x.grp===`Guidelines`?`Guidelines`:`Lectures`` became `x&&(SIXCELL[x.key]?SIXCELL[x.key].k===`g`:x.grp===`Guidelines`)?`Guidelines`:`Lectures``
3. `a===`Guidelines`?Ll.filter(y=>y.grp===`Guidelines`):Ll.filter(y=>y.grp!==`Guidelines`)` became `a===`Guidelines`?LlG:LlL`

Chunk produced: assets/App-cd242c55.js (10,698,575 bytes, +7,252). Previous chunk assets/App-88e77878.js (md5 88e77878a37d83120fedfb9740f5084b) left in the tree as the fallback. Entry chunk re-emitted as assets/index-eb7f30f1.js and index.html switched to it; assets/index-7dfd895a.js left in place.

Verification: node --check passed on both new chunks. The data logic was checked in node without React: guidelines 5 transplant / 6 classical / 74 malignant, lectures 2 / 45 / 7 plus 7 basic science lectures in their own group, 85 + 61 = 146. All 146 keys exist as literal keys in the chunk. No render was seen before serving: the cloud browser daemon was timing out, so the first render is the user's.

Revert: point index.html back at assets/index-7dfd895a.js (or its own name if it was re-emitted), one line.

## Patch 2 - nav label "Guidelines" becomes "Guidelines and Lectures" (2026-12-09)

Why: the user asked for the tab to be named for what it now holds. The nav row is the only place the label is shown.

What changed, one exact string, anchored so the ten other `Guidelines` strings in the chunk are untouched:
before: t(`MRCP`,e.onMr),t(`Guidelines`,e.onGuide),t(`Membership`,e.onMember)
after:  t(`MRCP`,e.onMr),t(`Guidelines and Lectures`,e.onGuide),t(`Membership`,e.onMember)

Chunk produced: assets/App-728835ab.js (+13 bytes). Previous chunk assets/App-cd242c55.js (md5 cd242c55b23cd9b82b65df6933b53c4b) left in the tree as the fallback. Entry re-emitted as assets/index-c8fa17e0.js, index.html switched to it; assets/index-eb7f30f1.js left in place.

Verification: node --check on both new chunks. No render seen (cloud browser daemon timing out); the string change is one label in an existing nav element.

Revert: point index.html back at assets/index-eb7f30f1.js.

## Patch 1 REVERTED - React error 321 on startup (2026-12-09 09:18-09:21)

The user saw a blank page with "Startup error: Uncaught Error: Minified React error #321" pointing at assets/index-eb7f30f1.js:9. Reverted at 09:21:56 by pointing index.html back at index-7dfd895a.js (commit b0a442c). Served entry confirmed index-7dfd895a.js, that chunk 200 and importing App-88e77878.js, App-88e77878.js 200.

Diagnosis so far, in a real browser (puppeteer-core + /usr/bin/google-chrome), swapping each candidate chunk in by request interception against the live site: the prepatch chunk, the map-only chunk, the initialiser-only chunk and the full patched chunk all render the signed-out landing page with zero pageerror and zero console errors. So neither edit throws at module evaluation or at landing, and the module-level block (SIXCELL, LLSEC, LlG, LlL) cannot be the cause. The failing path is behind sign-in.

Leading hypothesis: LlL now includes the "Basic science lectures" group, so seven lecture entries that had no group and never rendered now render; if one of those paths calls a hook conditionally, the first signed-in user to reach it throws an invalid hook call, and the stack frame lands in the entry chunk because that is where React's dispatcher lives.

Rule adopted: served bytes being the patched bytes says nothing about whether the app runs. A patch is not live until the page has loaded in a real browser and the tab it changes has been seen working.

## Patch 2 (standalone) - nav label only, applied to the pre-patch chunk (2026-12-09)

Rebuilt from assets/App-88e77878.js, not from the reverted patch 1 chunk, so the label change stands alone.
before: t(`MRCP`,e.onMr),t(`Guidelines`,e.onGuide),t(`Membership`,e.onMember)
after:  t(`MRCP`,e.onMr),t(`Guidelines and Lectures`,e.onGuide),t(`Membership`,e.onMember)
Chunks: new App chunk and new entry chunk, old ones left served; index.html points at the new entry. Smoke test: puppeteer-core + google-chrome against the live site with the new App chunk swapped in by request interception, landing page renders, 0 pageerror, 0 console errors.

### 0006 - entry stub: the app chunk's React provider re-pointed to the served entry (live, 2026-12-09)

- File replaced in place: assets/index-7dfd895a.js
- Base md5 c6e7cc38b12a1b559c2d7ac0f3d16dea, 285,119 bytes. That file was a whole second copy of the entry (byte-identical to assets/index-bfc89344.js except the app name inside __vite__mapDeps), so loading it evaluated a second entry: a second React instance, a second createRoot() on #root.
- New bytes, 37: `export * from "./index-bfc89344.js";`
- New md5 ffddfc30a1fd297a69b6ea50811a3ead.
- Why: App-bf3fca69.js imports its React bindings from ./index-7dfd895a.js as a named-only import. The entry the page loads is ./index-bfc89344.js. Because the two are different module URLs, the app chunk got a second React while being rendered by the first root: React error #321 (invalid hook call), then #root emptied to 0 bytes and two removeChild NotFoundErrors. Reproduced on the served bytes at 10:25:40 EET before the change.
- Effect: the app chunk's import resolves to the entry the page already loaded, so there is one React. The file name is unchanged, so nothing else needs re-pointing.
- Does not touch: the entry index-bfc89344.js, the app chunk App-bf3fca69.js, the bank chunk step1-6c123399.js, the CSS, index.html.
- A 37-byte file here is deliberate. It is a stub, not a build artefact. Do not regenerate it from a build.

### 0007 - entry stub for the preview copy (2026-12-09)

- File replaced in place: preview/assets/index-7dfd895a.js
- Base md5 c6e7cc38b12a1b559c2d7ac0f3d16dea, 285119 bytes. A second copy of the preview entry: byte-identical to preview/assets/index-eb7f30f1.js except the app name inside __vite__mapDeps.
- New bytes, 37: `export * from "./index-eb7f30f1.js";`
- New md5 1af2e5839855872a8cb7d4e39da5bcd1.
- Why: same fault as 0006, one generation earlier. App-cd242c55.js imports its React bindings from ./index-7dfd895a.js while the page loads ./index-eb7f30f1.js, so the app chunk got a second React: error #321, #root emptied. Reproduced on the preview at 08:20 and again at 08:22 EET with the payload fully decrypted.
- Effect: one React in the preview. App-cd242c55.js is kept, so the preview still tests the split.
- Does not touch: preview/assets/index-eb7f30f1.js, App-cd242c55.js, step1-6c123399.js, the CSS, preview/index.html.
- A 37-byte file here is deliberate. It is a stub, not a build artefact.

### 0008 - guidelines split: the two mislabelled chips removed, Rl renders its own toggle (live, 2026-12-09)

- Base: assets/App-bf3fca69.js, md5 bf3fca695e747682412d0e2141ed0cb1, 10,691,336 bytes (read back from the live URL before patching).
- New chunk: assets/App-0c47a961.js, md5 0c47a961fdf2cbc0bf6b510bcdc46a7e, 10,691,125 bytes (-211). Name is the first eight hex of its own md5.
- One replacement at offset 10,179,018, unique in the file: removed `children:[jsxs(div,{...children:[o(`Classical Hematology`,...),o(`Guidelines`,...)]}),jsx(Rl,{onBack:e,groups:r})]})}`, now `children:[jsx(Rl,{onBack:e})]})}`.
- Why: the chip label function returns `Classical` for the Classical Hematology group and `Malignant` for every other value, and it was called with `Guidelines`. So the 54 guideline pages, including Evans syndrome in adults, sat behind a chip labelled "Malignant", and the groups prop suppressed Rl's own Lectures/Guidelines toggle (Rl renders it only when groups is absent). Deleting the chips and the prop turns the split on.
- Entry: assets/index-5377c836.js, md5 5377c83675e76172f9ea9c1c803eb203, 285,111 bytes, written from index-bfc89344.js with both app-chunk references switched to App-0c47a961.js. index.html points at it.
- Stub: assets/index-7dfd895a.js now re-exports ./index-5377c836.js, 37 bytes, so the app chunk's import resolves to the entry index.html loads. Same stub shape as 0006, retargeted in the same commit, because the entry name changed.
- Does not touch: the bank chunk step1-6c123399.js, App-CpGxaIjD.css, the payload, preview/.

### 0009 - membership pane address fix, on top of 0008 (live, 2026-12-09)

- Base: assets/App-0c47a961.js, md5 0c47a961fdf2cbc0bf6b510bcdc46a7e, 10,691,125 bytes (the 0008 chunk, unmodified).
- New chunk: assets/App-11486be1.js, md5 11486be1708b6195ff8c936a1235ddd1, 10,691,143 bytes (+18).
- Edit: one occurrence of `n=document.baseURI` replaced with `n=new URL(".",document.baseURI).href`. Nothing else changed; the 0008 guidelines replacement at offset 10,179,018 is carried in this chunk unchanged.
- Why: the membership pane built its own file addresses by gluing a filename onto document.baseURI, which includes the query string. The app is loaded with a version tag, so the request went to /?v=z200%2Bpatch2paywall-ui.js, which resolves to index.html with a 200, and the browser parsed HTML as JavaScript: "Unexpected token '<'". The stylesheet failed the same way, which is why the pane was also unstyled. Reproduced on the QA path at 10:43:55 on the served build.
- Entry: assets/index-00af5136.js written from index-5377c836.js with both app-chunk references switched to App-11486be1.js; index.html points at it.
- Stub: assets/index-7dfd895a.js re-exports the new entry module (37 bytes). The entry name changed, so the stub had to follow it; without that the app chunk would resolve to the previous entry module and produce two React instances again.
- Does not touch: the bank chunk step1-6c123399.js, App-CpGxaIjD.css, the payload, preview/.

### 0010 - six classical pages and four figure registries on top of 0009 (live, 2026-12-09)

- Base: assets/App-11486be1.js, md5 11486be1708b6195ff8c936a1235ddd1, 10,691,143 bytes (the 0009 chunk, unmodified).
- New chunk: assets/App-f8f32603.js, md5 f8f32603b1bd45567f238a9391e3b8c6, 10,829,894 bytes (+138,751). Name is the first eight hex of its own md5.
- Pages: two added, four replaced in place, all grp `Classical Hematology`. Added: `g6pd` (Glucose-6-phosphate dehydrogenase deficiency), `pnh` (Paroxysmal nocturnal haemoglobinuria), appended with the file's own `ms=ms.concat([...])` idiom. Replaced, same key, newer file: `itp` 13,028 -> 13,570 bytes, `ttp` 7,645 -> 14,674, `scd-pain` 8,993 -> 11,730, `haemophilia-wfh` 13,924 -> 18,244. The four already shipped; the files are their v2 revisions and a second object with the same key is what breaks the app, so they replace rather than append.
- Registries: `__GLFIGX` gains 11 drawings (hw-pro, hw-at, hw-card, itp-dx, itp-tx, itp-algo, spn-hour, spn-silent, spn-chron, ttp-acute, ttp-hus) and one is replaced: `ttp-dx` already existed and now carries the drawing from ttp4-svg-registry-005e671d.json, which is the registry for the page that references it. `ttp-tx` is left in place and is now referenced by no page.
- Figures resolve: 165 ids in `__GLFIGX`, 194 references from pages, 30 unresolved, and the same 30 unresolved before this build (cml/aml/apl/bpdcn/all/cll/richter/dlbcl/mm/evans -dx/-tx/-alg on the gl-* guideline pages). This build adds none. Those 30 are a pre-existing hole and are still empty boxes.
- Entry: assets/index-d879bc61.js, md5 4a5002016daa38bad264eed070ab42ac, 285,119 bytes, written from index-00af5136.js with both app-chunk references switched to App-f8f32603.js; index.html points at it.
- Stub: assets/index-7dfd895a.js re-exports ./index-d879bc61.js (37 bytes), retargeted in the same commit, and the new chunk imports that entry name directly. Without it a cached older app chunk resolves to a previous entry module and the page runs two copies of React.
- Build: `python3 deploy.py --build z200+patch3` returned RESULT OK. build.json, the ha-build meta in index.html and version.json are all stamped z200+patch3 by that run.
- entries.json: `current` read `index-7dfd895a.js`, the stub, which names no App chunk. That is why the dedupe gate printed "no output" and deploy.py stopped with RESULT FAILED on every run today: tests/draw-dedupe.test.mjs resolves the live chunk from entries.json, threw "entry names no app chunk", and printed its error to stderr. `current` now names the entry; the previous entry was added to fallbacks. The gate is no longer skipped.
- Does not touch: the bank chunk step1-6c123399.js, registry-33696f3e.js, App-CpGxaIjD.css, the payload, preview/.

### 0011 - browse by source and browse by module as top tabs, cards untouched (live, 2026-12-09)

- Base: assets/App-f8f32603.js, md5 f8f32603b1bd45567f238a9391e3b8c6, 10,829,894 bytes (the 0010 chunk, unmodified).
- New chunk: assets/App-b5ed35eb.js, md5 b5ed35eb440a937599389136513b78d9, 10,830,181 bytes (+287).
- Six edits, each anchor unique in the chunk:
  1. shell p2 state: `[E,D]=useState(!0),` gains `[__qbMode,__setQbMode]=useState(null),`
  2. the zu render gains `mode:__qbMode`.
  3. the rs (nav) props gain `onQbSource:()=>{setGlOn(!1),__setQbMode("src"),D(!0)}` and `onQbModule:()=>{setGlOn(!1),__setQbMode(null),D(!1)}`.
  4. rs gains two pills after My Progress: `Browse by Source` and `Browse by Module`, each guarded on its handler being present.
  5. zu's signature gains `mode:__qm`.
  6. zu's home-mode state becomes `useState(__qm||"menu")` instead of `useState("menu")`.
- Why: the two views existed only as home cards, whose handlers set a state inside zu that the shell could not reach. The tab hands a requested mode in on mount; the cards keep their own handlers unchanged, so both routes call the same state. Nothing was moved, duplicated or renamed, and browse randomly is untouched.
- E is the shell's `[E,D]=useState(!0)`: true shows the card menu (zu), false shows the other branch. The by-source pill sets E true and hands "src"; the by-module pill does what the module card already does, `D(!1)`.
- Entry: assets/index-7359f5ef.js, md5 44b176e7a45cdb4d3936bcef09c0e8e1, written from index-d879bc61.js with both app-chunk references switched to App-b5ed35eb.js; index.html points at it.
- Stub: assets/index-7dfd895a.js re-exports ./index-7359f5ef.js (37 bytes), retargeted in the same commit.
- Build: `python3 deploy.py --build z200+patch4` returned RESULT OK, and the five marker lines print 1/0/1/0/0, so the membership fix and the guidelines split are both still in the chunk that now carries the tabs.
- Does not touch: the bank chunk step1-6c123399.js, registry-33696f3e.js, the CSS, the payload, preview/, the three home cards.

### 0012 - the two tabs actually change the view: key on zu, mode cleared on Home (live, 2026-12-09)

- Base: assets/App-b5ed35eb.js (the 0011 chunk), then App-564e95ba.js after the first of the two edits below.
- Final chunk: assets/App-f6bc641d.js, md5 f6bc641dc256c24a96b2c64d10986a52, 10,830,208 bytes. Entry assets/index-6fb2bce9.js, stub retargeted, index.html points at it.
- Two edits, both found by testing 0011 in a browser rather than by reading it:
  1. `(0,L.jsx)(zu,{...,mode:__qbMode})` gains a third argument `__qbMode`, i.e. React's key. Without it zu stays mounted and its `useState(mode||"menu")` initialiser never runs again, so tapping Browse by Source while the cards were already showing changed nothing: measured on 0011 at 11:10, the by-source pill left the card menu on screen.
  2. `onHome` gains `__setQbMode(null)`, so Home returns to the cards after a tab has set a mode. Without it the key stays "src" and Home re-renders the source view.
- Why a key rather than an effect: the mode is a request to show a view once. A key remounts the screen and applies it; an effect would need the request cleared afterwards and would fire on the next render that had the same value, which is the same bug one step later.
- Proven locally at 11:13 on a local server before the push: Browse by Module lands on "Browse Transplant material / SECTION / Transplant material / Clinical hematology / USMLE Step 1", Browse by Source lands on "Back to start / Browse by source / Books (each with its chapters)", Home returns to the cards, and the Browse Randomly card opens the question view at "Page 1 of 350". 0 page errors.
- Not yet proven: the By Source card and Home pressed from inside the random question view (the run's last two steps did not land on the card menu). Next run settles both.
- Does not touch: the bank chunk, the registry, the CSS, the payload, preview/, the cards' own handlers.

### 0013 - lecture download links resolve both payload name families (z260)

- Base entry: assets/index-a983a2bb.js, md5 20015657231ae2824307037a10ad2f16, 285,868 bytes (the entry index.html loaded at z259).
- New entry: assets/index-0d81f346.js, 286,066 bytes (+198). Named by the module-graph hash (entry bytes with the app name placeholdered, plus the app hash), the scheme 0010 used.
- New app chunk: assets/App-f9c5d7b6.js, 10,991,919 bytes. Byte-identical to App-be052312.js except that its single import of the entry names the new entry; the 7 differing bytes are that name.
- One replacement in the entry, at offset 223,188, unique in the file: `__hasDl` and `__getDl` gain `__dlN`, which resolves a download name by trying it as given, then with an `md-` prefix added, then with one stripped. An exact match still wins, so nothing that resolved before resolves differently.
- Why: the payload registers downloads under two naming families. 16 lecture sets are `<key>.pdf` / `<key>.pptx` and 29 are `md-<key>.pdf` / `md-<key>.pptx`, which is the 90 `dl:` entries as 45 pairs. The three call sites that render the download block disagree: `Il` passes the record key unchanged, `t1` and `Sy` prepend `md-`. So each family resolved at some sites and not at others. Hairy cell leukaemia is keyed `hcl` with files `dl:md-hcl.pdf` and `dl:md-hcl.pptx` and renders through `Il`, so its block returned null and neither button appeared.
- Verified in node against the served meta.json, running the served bytes of the resolver itself: hcl, mpn, aps and pnh go false to true; aml, ttp, sickle, vte, aa, iron, mcl, fl, dlbcl, transfusion, gsource, cgvhd, conditioning, cord, agvhd, md-amyloidosis, md-apoptosis and md-cell-cycle stay true; gl-aml and a name with no file stay false. `getDl("hcl.pdf")` resolves to the part `dl:md-hcl.pdf`, and `getDl("md-ttp.pdf")` to `dl:ttp.pdf`.
- node --check passes on both new files. The new app chunk imports the new entry, index.html loads it, version.json names it, entries.json current is it with the old entry as first fallback, and build.json, version.json and the ha-build meta all read z260. The old pair (index-a983a2bb.js with App-be052312.js) is left untouched and still self-consistent, so a cached page still loads one React.
- Does not touch: meta.json, any .bin part, config.json, admin-config.js, the bank and registry chunks, the CSS, the payload pipeline.
- Does not fix: the 59 guideline pages carry no download files at all. No `dl:` entry in meta.json begins `gl-`, and none of the 59 page keys matches a file under either name. That is missing content rather than a broken join, and it needs the guideline PDFs and PPTs built into the payload, which this patch neither does nor can do.
- Revert: point index.html and version.json back at assets/index-a983a2bb.js.

### 0014 - the coverage count rebuilds when the late banks land (z963)

- Base: assets/app-7d2fdf6baa9705c9.js, the z962 chunk, 7,675,557 bytes, sha256 7d2fdf6baa9705c9...
- New chunk: assets/app-a3e73a085a44bbe9.js, 7,675,606 bytes (+49), sha256 a3e73a085a44bbe9... Named by its own sha256, as the live rule requires.
- New entry: assets/index-5c1f56b6908b9e54.js, 82,682 bytes, the z962 entry with its three references to the app chunk switched to the new one.
- One edit, one site, count asserted before writing: `f=(0,p.useMemo)(()=>[...a(),...window.__poolExtra?.()||[]],[a]);` gains the live extra-pool length in its dependency list.
- Why: the home screen's pool is `[...Ma(), ...__poolExtra()]` memoised on a stable function reference, and the coverage counter, the home hero number and the Coverage panel all read that pool. The defer loader in index.html already clears `window.__poolCache` and dispatches `qb-packs` when the two USMLE banks settle, so the app does re-render; the memo's dependency never changed, so the pool was not rebuilt and the count kept the pre-bank snapshot for the life of the page. Measured on z962 before the patch: pool 25,508 + 7,422 = 32,930 shown; after the banks settle the extra pool is 16,300, so the whole bank is 41,808 and the screen still read 32,930.
- Does not touch: any item, any bank, any other count, any label, the sections, the scoring, the CSS, the payload.
- Not covered: the pool is still whatever the app has loaded when the count is first drawn, so a cold load shows the short number for the seconds before the banks settle and then corrects itself.

### z1057 - ASH-SAP and ASH Education tabs show their questions, in the Review design (23 Dec 2026)

- Scope: the end script only. New file essays-end-76180aeabda7b80a.js replaces essays-end-1dfa0904653ded30.js in index.html; the old file is left in place untouched. No App chunk, no entry, no pack, no index, no data changed.
- Fault 1 (questions never showed): in z1056 the chapter and paper buttons in the two tabs had no click listener (the file's only listener is bound to the lecture end-section), so pressing one did nothing. The tab body now owns its listener.
- Fault 2 (wrong design, list on top of the app's own list): the body was inserted inside the row's header line and the app's search, subtabs and topic list stayed visible under it, inside a white system-font box. The body now sits after the header in the screen's column, the app's body is hidden while an ASH tab is on and restored when an app tab is pressed (the app tab's own selected style is restored too, so pressing the tab that was already selected works), and it is drawn with the app's own qb-toggle, qb-stem and qb-card classes: year subtabs for ASH Education, topic-card buttons, and the lecture layout for a set.
- Also: an ASH-SAP set with no surface field but a sap<edition>-<chapter> key now lists (z1056 needed surface "sap").
- Untouched: the lecture end-section (mount, identity, render, question markup), the essays panel script, the stored-tab repair, Back to start.
- Verified before push: node --check; a harness with fixture data only (commit afa7841, _dev/essays-tabs-harness, removed before merge) reproduced both faults on the z1056 script and showed both fixed on this one: list, set, Show answer, year subtabs, ASH-SAP list, and return to Adult haematology and to Guidelines with their own lists back.
- Not verified: the signed-in live app with the real 338-set pack, because that needs a member session.

### z1063 - a Lecture tab before each set's essay questions (23 Dec 2026)

- Scope: the end script only. New file essays-end-a5ff9d14227aa679.js replaces essays-end-76180aeabda7b80a.js in index.html; the old file stays for rollback. No App chunk, entry, pack, index or data changed.
- The essay loader now also merges a `data/essayLectures` key from any pack (a later pack wins per set key). Opening a chapter or paper in the ASH-SAP or ASH Education tab shows two tabs, Lecture first, then Essay questions, in the lecture screen's own Lecture / Quick facts style. A chapter or paper that has a lecture but no essay set yet is listed too, marked "essay questions not written yet". ASH-SAP gets 9th / 8th edition subtabs when both are present.
- Until a pack carrying `data/essayLectures` is added to essays-index.json, nothing changes for a member: no lecture exists, so the set opens straight on its essay questions as in z1057.
- The lectures and the 2025 essay sets themselves are kept locked: built in the private source repository (branch essay-lectures-2026-12-23, tools/essay-lectures), to be encrypted with the content key and added as a pack.
- The essays panel's own Essay questions pill is hidden inside the tab body only, where it duplicated the new tab.
- Verified before push: node --check; a fixture-only harness (commit 80450b5, removed again in the next commit): lists with lecture-only entries, Lecture and Essay questions tabs, edition subtabs, year subtabs.

### z1064 - pack sealer on the owner console (23 Dec 2026)

- Scope: admin.html gains a "Seal a content pack" section, run by pack-sealer-b4fbf74bd03c3201.js. Nothing in the app, entry, packs, index or data changes.
- What it does: in the owner's own browser, it reads the question bank's stored sign-in on this site, fetches the content key from the content-key function with that sign-in, locks a chosen .json.gz pack with AES-GCM and a fresh iv, checks it decrypts back byte for byte, and downloads one file, sealed-pack.json: { n: essays-<first 16 hex of the ciphertext sha256>.bin, iv, sha256, bytes, contains, data: base64 ciphertext }. The key is used in memory only: never shown, stored, logged or sent anywhere else, and not in the output file.
- Deploying a sealed pack: write data to n as bytes, append { n, iv } as the last entry of essays-index.json, bump stamps.
- Verified before push: node --check; a fixture-only harness (commit ff637e9, removed in the next commit) sealed a made-up pack, and the output decrypted with the fixture key, its name matched its hash, and the key did not appear in the file.

### z1065 - pack sealer on the in-app Admin screen (23 Dec 2026)

- Scope: one new add-on script, admin-sealer-cd34249aa85fee07.js, wired at the end of index.html. No App chunk, entry, pack, index or data changed; admin.html and pack-sealer-b4fbf74bd03c3201.js are untouched.
- What it does: whenever the owner's Admin screen is open (it finds the "Recent activity" section), it adds one "Seal a content pack" section after it, styled like its neighbours. The sealing is the same as z1064's: own stored sign-in, key in memory only, one sealed-pack.json download.
- Members never see it: the Admin screen exists only for the owner, and the script does nothing anywhere else.
- Verified before push: node --check; a fixture-only harness (commit 90c7a84, removed in the next commit, no network): no section while Admin is closed, one section after Recent activity in the same box style, back again after leaving and reopening Admin, and a made-up pack sealed, decrypted back byte for byte, name matched its hash, key not in the file.
- Not verified: the live Admin screen with the owner's real sign-in.

### z1066 - Save to Drive on the in-app sealer (23 Dec 2026)

- Scope: admin-sealer-06f0a4a2e9c0c0d8.js replaces admin-sealer-cd34249aa85fee07.js in index.html (old file kept for rollback). Nothing else changes; admin.html keeps its own sealer.
- After sealing, a Save to Drive button puts the same sealed-pack.json text into a "Hematology Academy sealed packs" folder in the owner's own Google Drive, named sealed-pack-YYYY-MM-DD-HHMM.json. It asks Google, on the button press, for the drive.file permission only (the site can see only files it made), with the app's own client id from window.__CFG and the owner's email as the hint. The download still happens as before. The content key is never in the upload.
- Verified before push: node --check; a fixture-only harness (commits a97e706 to a889837, removed in the next commit; fake Google sign-in and fake Drive, no network) passed 13 checks: button off until sealed, drive.file only, client id and hint, folder made once and reused, file in that folder with the dated name, Drive copy identical to the download, Drive token sent only to Google, key absent, success and refusal messages.
- Not verified: real Google consent and Drive upload with the owner's account.

### z1067 - ASH Education 2025 essays and the essay lectures, as a locked pack (23 Dec 2026)

- Scope: one new encrypted pack, essays-df37bd4c3b6d5c65.bin, appended as the last entry of essays-index.json. No script, App chunk or entry changes.
- What it holds: 68 ASH Education 2025 essay sets and 245 lectures (keyed by set; ASH 2024, ASH 2025, ASH-SAP 8th and 9th), built in the private source repository (branch essay-lectures-2026-12-23). The z1063 tab code shows each lecture in the Lecture tab before its set's essay questions.
- Sealed by the owner on the in-app Admin screen with the site's content key and saved to his Drive; the key never left his browser. The pack is AES-GCM ciphertext only; no plaintext content is in this repository.
- Merging: sets, index, map and lectures merge per key, a later pack winning per key, so the existing 338 sets stay as they are.
- Verified before push: the sealed file's sha256 matches its name and its "sha256" field; its length is the plain pack's length plus the 16-byte tag (824,717 + 16 = 824,733), and the sealer reported 68 essay sets and 245 lectures. Not verified: decrypting it here (no key here) or a signed-in member's view.

### z1068 - lectures and essays meet across name forms; gap-only packs (23 Dec 2026)

- Scope: essays-end-9b757721232333b7.js replaces essays-end-a5ff9d14227aa679.js, and essays-panel-bf9c62309fb06031.js replaces essays-panel-718f17c1c6ca1819.js, in index.html (old files kept for rollback). No pack, entry or App chunk changes.
- Name forms: a lecture and an essay set now count as the same chapter or paper when one is filed as data/ash24-01-x and the other as ash24-01-x, or as sap8-01 and sap8-1. Before, the list showed them as two cards, one with only the lecture and one with only the essays.
- Gap-only packs: a pack carrying "data/fillOnly": true is merged after every other pack, and each of its sets and lectures is used only where no other pack has one for that chapter or paper (by the same name rule). Nothing already written is replaced. The panel script follows the same rule for sets.
- Verified before push: node --check; a fixture-only harness (commit da057b3, removed in the next commit; two made-up packs, the second gap-only): ASH-SAP 8th listed chapter 1 with its real two essays and its lecture, and chapter 2 with the lecture and the filled three essays; ASH Education 2024 showed Paper X as one card with its lecture and its real essay (the gap pack's copy not used) and Paper Y filled.

### z1069 - members can open the app and its content offline (23 Dec 2026)

- Scope: sw.js rewritten; new entry assets/index-d32d5acb8928fc7e.js (the z1068 entry index-eeb71cc21b44390d.js with a helper prepended and two one-line splices; old entry kept for rollback and mapped to the new one in the import map); essays-panel-460b1303efb8c459.js and essays-end-04518f5e12a41e2e.js replace essays-panel-bf9c62309fb06031.js and essays-end-9b757721232333b7.js (one fallback each); new offline-a2eb2c64b5cf47c7.js and offline-files.json. No App chunk, pack, index or data changed. Sources and the build script: _dev/offline (build.py writes every file above).
- sw.js: pages and files that keep their name (index.html, version.json, meta.json, config.json, essays-index.json, ...) are network first, so online nothing changes and an old page is never served while the network answers; the last good copy is used only when the network does not answer. Files named by their hash (*.bin, assets/, atlas/, *-<16 hex>.js/json) are cache first; a "reload" request (the app's retry after a bad hash) goes to the network. Other sites (sign-in, content key, Google, ASH Image Bank) are never touched. Stores: ha-off-shell-v1 and ha-off-files-v1; older ha-* stores are dropped on activate as before. The ?v= root redirect is unchanged.
- Entry helper (ha-offline-grant): after the server hands the key during an online open, the key is kept on the device encrypted with a non-extractable AES-GCM key in IndexedDB ha-offline. When the sign-in service cannot be reached at all, session(), registerDevice() and contentKey() fall back to that grant for up to 30 days after the last online open. Signing out, or a 403 (no access) or 503 (not active) from the key function, removes it. Online behaviour is unchanged. Splices: `let C=await tt(_);n(C);` and `_=await tt(window.__CFG||{})` wrap the adapter with window.__haOffWrap.
- Essays scripts: fetchKey uses window.__haOfflineKey() only when its request could not reach the server; a 401/403 answer behaves as before.
- offline-*.js: once the bank opens online, saves the core in the background (app, question bank parts, conference packs, essays packs; skipped when the browser asks to save data), and adds an "Offline use" section after "Your devices" on the profile: offline-until date, what is saved, storage, Save everything (lecture pictures, downloads, atlas) with progress and Stop, and Remove pictures and downloads. Saved files are checked against meta.json size and sha256 before they are stored. A brief "Offline" note shows when the app opened without network.
- Sizes at z1069: core about 97 MB (app and shell 48, bank and conference parts 45, essays packs 4); lecture pictures 131 MB; lecture and guideline downloads 138 MB; atlas 58 MB; all about 424 MB. ASH Image Bank pictures load from ASH's site and are not saved.
- Rebuild offline-files.json (python3 -I _dev/offline/build.py --manifest) whenever the page, entry or app chunk names new files; meta.json and essays-index.json packs are read live.
- Verified before push: node --check on every new file; the entry minus the helper and splices equals the z1068 entry byte for byte; a fixture-only harness (_dev/offline-harness, removed in the next commit; fake server, Cache Storage, IndexedDB and DOM, no network) passed 81 checks across the worker, the grant, the essays fallback, saving and the section. tests/keep-list.test.mjs --local and tests/draw-dedupe.test.mjs fail the same way on z1068 before this change (a missing step1 rollback file; the dedupe call-site check).
- Not verified: a real browser (none can run here) and a signed-in member's device going offline.

### z1070 - the offline copy keeps itself current (23 Dec 2026)

- Scope: offline-a10c0898c5c82c60.js replaces offline-a2eb2c64b5cf47c7.js in index.html (old file kept for rollback); offline-files.json rebuilt; build stamps. No worker logic, entry, essays script, pack or data changed.
- A member who pressed Save everything is remembered (localStorage ha-off-all); on each online open, and when the app comes back to the screen at most every 30 minutes, every group is checked against the live meta.json and essays-index.json and anything new (packs, lecture pictures, downloads, atlas) is saved by itself. Remove pictures and downloads ends that.
- The section says "New since your last save: ..." with an "Update saved copy (size)" button when something is not saved yet, and that new content is saved by itself.
- Still a manual step for future builds: when a build names a new file outside meta.json and essays-index.json (a new add-on script or lazy chunk), run python3 -I _dev/offline/build.py --manifest so offline-files.json lists it. Script tags and import-map entries on the page are picked up at run time without it.
- Verified before push: node --check; the fixture harness (_dev/offline-harness, removed in the next commit) passed 87 checks, including a lecture pack and an essays pack added after the first save being saved by themselves on the next online open.

### z1072 (2026-12-23): lectures and essays for ASH Education papers built on the member's device

- essays-end-04518f5e12a41e2e.js replaced by essays-end-0ab6e9dbe16a5b1c.js (index.html, offline-files.json).
- After the essay packs merge, every ASH Education paper whose questions the app holds in window.__D but that no pack covers gets a lecture and an essay set built in the browser from those questions only, with the same rules as _tools essay-lectures build.py / build_fill.py (checked: identical output on 38 papers). Today this is ASH 2026 papers 1-50. A pack's own set or lecture always wins (by canon key). Nothing is stored or sent; no content is in this repo, only the code and the 50 paper titles.
- Waits up to 6 s for window.__waitD before building, so lazily loaded data is included.
- ASH 2026 papers 51-88 keep their questions in the app chunk, not window.__D; their lectures and essays ship in the sealed gap pack (essay-gaps-pack-v2) instead.

## z1071 - Admin: code and grant days capped at 10 years; a code's Days and expiry date move together (23 Dec 2026)

- Scope: one new add-on script, admin-days-cf8a4f359eed3762.js, wired after admin-sealer-06f0a4a2e9c0c0d8.js in index.html; offline-files.json rebuilt so the offline copy lists it; build stamps. No App chunk, entry, worker logic, pack or data changed.
- Why: a code made with a Days value in the millions made the database's redeem_code step fail with "timestamp out of range", so that code could not open the bank (seen 23 Dec 19:34 UTC with the owner's code in a fresh browser). Inferred from the error and the Admin form; the database function itself is not in any repository.
- What it does, on the owner's Admin screen only: "Days the code gives" and "Days of access" cannot go above 3650; "Code expiry date" and "New expiry date" cannot go past 10 years from today. In the Create a code row, typing Days fills the expiry date (today plus that many days), and picking an expiry date fills Days, the second box filled just after the app takes the first.
- Existing codes are untouched: a code that already carries a huge Days value still fails; make a new code for that person.
- Verified before push: node --check; a fixture-only harness with React 18 controlled inputs under the app's own labels (commits 2f72b01 to 49b8a72, removed in the next commit) passed 9 checks: the note, days to date, date to days, huge days capped, far date capped, grant days capped and normal grant kept, existing-code new expiry capped and normal kept.

### z1075 - the service worker is actually registered; offline opening no longer waits 30 s (24 Dec 2026)

- Fault (reported by the owner: offline the phone showed the browser's own "No internet" page after saving): the only registration of sw.js was in the entry, on window "load". The entry starts after DOMContentLoaded (index.html's boot script) and normally runs after "load" has fired, so the listener never ran and many phones had no service worker at all. Saved files were in Cache Storage but nothing served them.
- Fix: offline-6277447538434e15.js (replaces offline-a10c0898c5c82c60.js) registers sw.js as soon as it runs (a deferred classic script runs before "load"). Its Offline use section now opens with a readiness line: "Ready: this device will open the app with no internet" only when the worker is active, the member has an offline grant and the core is saved; otherwise it says what is missing.
- Entry assets/index-c3899aab6dc3820a.js (replaces index-d32d5acb8928fc7e.js, which the import map now maps to it; the body after the helper is unchanged): helper v2 answers session, device check and key from the grant at once when navigator.onLine is false, and after 8 s (session) or 10 s (key) when the network is silent, instead of waiting for the sign-in library's ~30 s token-refresh retries.
- sw.js: cache lookups also ignore Vary. Build stamps z1075 (merged after z1074, the lecture fix). New tool: _dev/offline/bump.py <build> re-stamps after editing entry-helper.js or offline.js.
- Verified before push: node --check; fixture harness (_dev/offline-harness, removed in the next commit) 92 checks, including registration before load, the readiness line, and the offline answers without waiting.
- Not verified: a real phone. A phone that never had the worker needs one online open of this build (the worker registers), then the bank opened once so the core is saved and the section says Ready.

### z1079 (2026-12-24): Videos main tab and videos on the lecture page

- videos-060d84782cd1b4eb.js (new add-on, wired in index.html before offline-*.js) adds a "Videos" pill after "Conference Updates" in the main nav bar. It opens a full-screen Videos screen with two sections, "Video lectures" (each chapter's parts and full lecture) and "Shorts". Videos play as YouTube embeds (youtube-nocookie.com, autoplay on the press, connections warmed when the pill or strip is touched). Watched videos and resume points are kept on the device (localStorage ha.vid.*); "Next: Part n" after a part.
- On a lecture page whose window.__haLecPH.id is a chapter's key or alias (canon: lower case, no data/ prefix, no leading zero in the chapter number), and whose LECTURE title card heading equals the lecture's title, a "Watch this chapter" strip is placed right under the title card; a press opens the player.
- videos-data-f2f2d1d4b9522170.json lists the videos: TTP (ASH-SAP 9, chapter 25, key sap9-25), 6 parts and 4 shorts on the Hematology Academy YouTube channel. A video with an empty id is hidden (the full lecture, not uploaded). Rebuild with python3 -I _dev/videos/build.py after editing _dev/videos/videos-data.json, then python3 -I _dev/offline/bump.py <next build>.
- Touches no App chunk byte, no data, no other add-on.

## z1078 - sign in offline (24 Dec 2026)

- Owner's ask: members should be able to log in even when offline.
- Entry assets/index-7f42b559ceca5cfa.js (helper v3; body after the helper unchanged; the old entry is mapped to it in the import map): Sign out no longer deletes the device's offline grant; it only stops the grant being used by itself. New window.__haOfflineSignIn(): with no network, for the account that last opened the bank online on this device within 30 days, it clears the signed-out mark and reloads so the gate opens the saved copy. Refused when the network answers. Access ended (403) or not active (503) still deletes the grant.
- offline-63c46b629e2b7cf7.js: on the sign-in page with no network and the Google button showing, a "You're offline" step at the top of the form offers "Sign in offline as <email>" (until-date shown), or says that the first sign-in on a device needs internet. Removed again when the network is back. The profile's Offline use section gains "Remove offline sign-in from this device" (asks twice) for shared devices.
- A first-ever sign-in on a device still needs internet: Google and the membership check run on the server.
- Verified before push: node --check; fixture harness (_dev/offline-harness, removed in the next commit) 104 checks, including Sign out keeping the grant, offline sign-in clearing the mark and opening the bank, refusal when online, removal, and the sign-in page step online/offline/with and without a kept account.

### z1080 - offline opening no longer stalls; the saved copy stops asking to be fetched again (26 Dec 2026)

- Owner's report (Dec 25): offline the app loads but does not open; after saving the data it soon asks to download again.
- Stall: after the key step, the gate's open step called the sign-in service three more times through the shared client (owner check is_owner, admin questions, my_protect). With no network and a sign-in token older than an hour, the sign-in library first retries the token refresh for about 30 s under a lock, so each call waited and the bank sat on the loading screen for a minute or more. Entry assets/index-38a29271ee0410e1.js (helper v4 + splices in _dev/offline/entry-splices.json, applied by bump.py): in offline mode these three return at once with their safe defaults (not owner, protect on, no admin questions); the helper also starts in offline mode when the phone reports no network.
- "Download again": (1) the decrypted bank kept in IndexedDB was dropped on every new build, because its namespace included the build stamp, so after each update the bank was processed again with a progress bar; the build stamp is now left out (the record is still tied to the exact data parts by its hash, and to the entry file name). (2) the Offline use section counted any new file of a later build as missing and said "Not ready yet"; Ready now depends only on what is needed to start and open the bank (page, config, meta, version, entry, assets/, question-bank parts d/s/l/x). Other new files show as "New content ... is being added in the background". (3) the background save now asks the browser to keep the site's storage (navigator.storage.persist, no prompt in Chrome); the section says whether the copy is kept or could be cleared under storage pressure.
- offline-4239d9bc2e32641e.js replaces offline-63c46b629e2b7cf7.js. Build z1080.
- Verified before push: node --check; fixture harness (_dev/offline-harness, removed in the next commit) 110 checks, including the splices applied once and reversible to the z1068 entry, the owner and admin-question lookups returning at once offline against a sign-in client that never answers, Ready staying Ready when a later build adds a file, and not-ready when a bank part is missing.
- Not verified: a real phone.

## z1081 - Back to the tab, essay pop-up, full tab question lists (PR #25, rebuilt on z1080)
- tab-back-ad13f5f41209ddc2.js (new): a lecture or review topic opened from a tab (MD1, MD2, own tabs) gets "Back to <tab>" before the app's Back buttons; it reopens the tab through ha-open-tab with a home record that is put back straight after.
- essay-pointer-712be1653015f944.js (v2, replaces 8b009fee5e4b8afb): the lecture's Essay questions button opens the essays in a pop-up (the end section, or the essays tab's panel), Close / Escape / tap outside.
- essays-end-03bd8161036b1300.js (replaces 02e7b61e85f593b9): the app cut an opened tab's qids to 400 (`qids:q.slice(0,400)` in the tab pills), so the card's "N questions across" line and Practice all saw part of big tabs; the open tab gets its full qids back from its own shared_tabs row (id match) or, for own tabs, from the profile. Leaves the section alone while it sits in the pop-up.

## z1082 - Exam hub mocks in the real exam format; MRCP in the Quick test (26 Dec 2026)

- Owner's ask (26 Dec): the Progress test does not offer MRCP; the Exam hub mocks do not look, time or behave like the real FRCPath, MRCP Part 1, MRCP Part 2 and other exams.
- App chunk: assets/app-ec79cca4ea5e48f3.js replaces assets/app-799d2b697dcfa4c1.js (base kept for rollback). Twelve exact-string splices, each found once, written by _dev/exam-sim/build.py; replacing each new string with its old one gives the base chunk byte for byte (checked). +817 bytes.
  1. V6 (Exam hub): the selected track passes through window.__haExamTrack, which gives the official paper or block structure, the facts and the sources; the mock line and "Read on" date come from it; the mock definition carries track:h.sim.
  2. K6 (Progress Test runner): when a mock with a track is built (same banded selection as before), window.__haExamSim(E, items, save) opens it in the exam simulator and the runner stays on its setup screen; the result is saved with the app's own l.addTest.
  3. Quick test: Material gains "MRCP Part 1 only" and "MRCP Part 2 only"; the MRCP deck is loaded with window.__haLoadDeck (built exactly as the hub builds window.__deckCache) and joins the pool only when an MRCP part is picked; "Both" keeps its old meaning (MRCP and USMLE 2 CK/3 deck items are left out of it). A "Loading the MRCP questions..." note shows while the deck arrives.
  4. History labels: a saved test with a title shows it (for example "MRCP(UK) Part 1 mock (2 of 2 papers)"); Quick tests on MRCP show "MRCP Part 1" / "MRCP Part 2" instead of "Both" / "Mixed".
- Entry: assets/index-f2468ff4f6d6069e.js, the z1081 entry with its three references to the app chunk re-pointed (pairs added to _dev/offline/entry-splices.json, applied by bump.py); nothing else differs.
- New add-on exam-sim-20f814e69dc5eb1b.js (source _dev/exam-sim/exam-sim.js), wired before videos-*.js. Full-screen simulator, our own design, styled after each delivery platform's layout:
  - FRCPath Haematology Part 1, Paper 2: 125 best-from-five, 3 h, Risr-style (question list, flag, strike-out x, basic calculator, background colour, warning on unanswered/flagged before submit). RCPath haematology page; RCPath Part 1 FAQs Autumn 2026.
  - MRCP(UK) Part 1 and Part 2: two papers of 100 best-of-five, 3 h each, Surpass-style, no calculator; untimed break between papers. Federation Part 1 / Part 2 format pages, Part 1 preparation page.
  - USMLE Step 1 (14 x 20 items, 30 min), Step 2 CK (16 blocks of 19-20, 30 min), Step 3 Day 1 (12 blocks of 19-20, 30 min): NBME-style bands, Mark, review within the block only, End Block, 55 min break pool (overrun taken from the next block), Lab Values (this bank's reference ranges, not the official sheet), Notes, Calculator, text size to 2.2x, image contrast, highlight and strike-out. USMLE 2027 Bulletin; May 2026 and Step 3 2026 software notices; USMLE common questions.
  - ABIM Hematology: 4 sessions of up to 60, 2 h each, 100 min break pool, flag, strike-through, highlight, review screen, calculator. ABIM hematology exam page and exam-day page.
  - EHA (100 in 2.5 h) and EBMT (100 in 150 min, four options: one wrong option dropped at random from five-option items): plain online-platform style. EHA and EBMT exam pages.
  - Clock keeps running if the member leaves; the attempt is kept on the device (localStorage ha-exam-sim-v1) and a "Back to your ... mock" button resumes it; a result finished without the app's save callback waits in ha-exam-pending-v1 and is handed to addTest at the next mock. Review after the exam: score per paper/block, by source, every question with the key, explanation, option explanations re-lettered to the shuffled order, filter for incorrect or flagged.
  - Images: items with a figure render the app's own image element in a separate React root (vendor module found from the page's loaded resources); if that fails the question says the image could not be shown.
- Verified before push: node --check on the chunk, entry and add-on; tests/exam-sim.test.mjs (114 checks on formats, layout of parts, option shuffling with the key kept, EBMT four options, timing and break deduction, scoring, records, rendering per platform, escaping, calculator, hub override); _dev/exam-sim/harness.mjs (36 checks on the browser glue against a small fake DOM: open, start, answer by click and key, flag, Mark checkbox, review counts, submit confirm, between papers, save through the callback, leave and resume, resume after reload with the pending result handed over, calculator, labs, notes).
- Not verified: a real browser (none runs here) and a signed-in member's device; the image rendering path and the look on a phone.

## z1096 - Quick test: USMLE Step 2 CK and Step 3 (27 Dec 2026)

- Owner's report (27 Dec, with a screenshot): the Progress Test Quick test offers MRCP Part 1 and Part 2 but not USMLE Step 2 CK or Step 3.
- App chunk: assets/app-cde41a60b0a2a5f7.js replaces assets/app-4f7f802f656d7904.js (base kept). Nine exact-string splices, each found once, written by _dev/quick-usmle/build.py; undoing them gives the base byte for byte (checked).
  1. Material gains "USMLE Step 2 CK only" and "USMLE Step 3 only" after MRCP Part 2; the deck (window.__haLoadDeck) loads for them too, with "Loading these questions..." meanwhile.
  2. A deck section joins the Quick test pool, and the Exam hub pool, only when the bank pool has no section of that name: Step 2 CK already comes from the bank (window.__S2DATA, sec usmle2), so it is not doubled; Step 3 comes from the deck. This also stops the hub counting deck items twice once the Quick test has added them (possible since z1082).
  3. "Both" is again the bank pool plus mock items (as before z1082, when it included the bank's Step 2 CK); z1082 had narrowed it by section.
  4. Saved-test labels (history table, My Progress) name USMLE Step 2 CK and USMLE Step 3.
- Entry assets/index-3dc9ef2dc37e0a21.js: the z1095 entry with its three app-chunk references re-pointed (entry-splices 4f7f -> cde4); nothing else differs (checked).
- Verified before push: node --check on chunk and entry; _dev/quick-usmle/check.mjs runs the spliced pool, filter, hub-pool and label code cut from the served chunk on made-up items (14 checks: Step 3 only 7 deck items, Step 2 CK only the pool's own items, MRCP Part 1 deck plus mock, Both = pool plus mock, hub pool without doubles, labels, chips); tests/exam-sim.test.mjs and _dev/exam-sim/harness.mjs still pass.
- Not verified: a real browser or a signed-in device.

## z1115 — offline help and calmer saving (Dec 28)
- sw.js: when a page request gets no network answer and nothing is stored for it, the worker answers with its own help page (what is missing, the three steps that fix it, Try again, reloads itself when the internet is back) instead of the browser's bare "You're offline" screen. Built inside sw.js, loads nothing.
- offline-3d7621cf07f8faf2.js (source _dev/offline/offline.js): the page no longer saves index.html itself (z1114's worker stores it only with its start-up files); Ready = worker active + offline sign-in + stored start page + bank parts, and stays Ready while a newer build's files arrive ("An update is being saved in the background"); after Save everything, new content is saved by itself with no button asking again, and a Retry saving button shows only after a save that could not finish; offline, a help line appears under "Could not open the bank" saying which part is missing and how to fix it; persistent storage is asked for soon after an online open with offline sign-in.
- Fixture harness _dev/offline-harness: 122 of 122.

## z1120 — keep the offline copy (Dec 29)
- Finding: nothing in the app deletes the saved copy as a whole, and a question batch (z1116-z1118) changes about 1 MB (bank-add files). A copy that disappears whole is the browser clearing the site's storage, which Chrome does under storage pressure when the site's storage is not persistent.
- offline-30b007937c752a5d.js (source _dev/offline/offline.js): asks for persistent storage on every online open (no prompt; the browser decides); a short log in localStorage (counts, sizes, build, yes/no flags, nothing personal) shows when a full copy was last seen and marks when the phone cleared it; the Offline use section says so plainly, says whether storage is protected, offers an Install the app button when Chrome offers installing (or says how from Chrome's menu), and has Copy offline report for the member to send the owner.
- Fixture harness: 135 of 135.

## z1128 - Essays only on the lecture on screen; readiness pill off the Admin screen
- essays-panel-440be72844d24ad8.js (replaces f146e30c467ba281): window.__haLecPH is set by the lecture component and never cleared, so after a lecture the Admin screen still named it and the Essay questions button and an open panel (Iron Overload) were placed there. windowKey() now takes __haLecPH.id only while that lecture is on screen (its LECTURE line or a heading with its title, outside the essay panels); a button placed for it is removed, and its panel closed, once the lecture leaves.
- readiness-b663a41ca93e7d2b.js (replaces 91660fec463a06fb): the pill is hidden while the Admin Console heading is on screen, is narrower (max 340px, clear of the AI button), and the page gets 64px bottom padding while it shows.

## z1129 - USMLE Exam mode opens the real-format mock, no startup error (30 Dec 2026)

- Owner's report (29 Dec, screenshot): pressing Exam mode under the USMLE module blanks the app with "Startup error: Uncaught TypeError: _a is not a function", and does not lead to the Exam hub.
- Cause: the USMLE block view (lh, opened by "Exam mode" in the Step 1 section and by "Exam mode · N questions" in the Step 2 CK / Step 3 tab) called `_a()`, which at module scope is a style object; the profile hook it meant is `ra()`. The same call is already in the z1081 chunk (app-799d2b697dcfa4c1.js), so the block view has been unusable for some time. No other module has an Exam mode button (the chunk has three "Exam mode" strings, all USMLE).
- App chunk: assets/app-d36417115562f36f.js replaces assets/app-3de6a9d358d515be.js (the z1127 Fast track chunk) (base kept). One splice, found once, by _dev/usmle-exam-route/build.py: `F=_a()` becomes `F=ra()`, and on opening the view hands a shuffled, real-length set of that step's questions (Step 1 280, Step 2 CK 316, Step 3 232, or all there are) to window.__haExamSim, the Exam hub's real-format mock (blocks of 18-20 in 30 minutes, review within the block, break pool), then closes; the result is saved with the profile's addTest. A block exam already in progress on the device keeps the old view, as does any case where the simulator is missing or refuses. +630 bytes.
- Entry assets/index-1a686b8f1e0939d5.js: the z1128 entry with its three chunk references re-pointed; nothing else differs.
- Verified before push: node --check; _dev/usmle-exam-route/check.mjs runs lh cut from the served chunk with a fake React (11 checks: renders without throwing, Step 1 280 unique to the simulator, result saved, view closes, Step 2 CK raw rows 316 with numeric answers, Step 3 all available, in-progress block keeps old view, no simulator or a refusal keeps old view, signed out renders); the same harness on the base chunk throws "_a is not a function". Earlier exam-sim and Quick test checks still pass; built on z1128 (essays fix), Fast track kept.
- Not verified: a real browser or a signed-in device.

## z1132 — stay signed in; open the saved copy when a sign-in ends (Dec 30)
- Finding: essays-end-03bd8161036b1300.js and admin-sealer-06f0a4a2e9c0c0d8.js each posted their own refresh_token grant to Supabase with the stored refresh token (essays-end on every app start with a token near expiry, retried every 15 s while the pack had not loaded) and wrote the answer into the stored session, behind the app's own sign-in client. Supabase rotates refresh tokens and ends a sign-in whose old token is used again after its short reuse window, so members were signed out. essays-panel stopped doing this in z1090.
- essays-end-bcd949a879cc6d05.js and admin-sealer-68cda1d61e6cdabf.js (made by _dev/auth/no-token-refresh.py, plus one hand edit in essays-end): only pick up the newer token the app's client stores, waiting up to 6 s; essays-end also uses the kept key when the app opened the saved copy with no stored sign-in.
- Entry assets/index-7795abd98818d7b5.js = the z1129 entry with helper v5: when the network answers but the sign-in ended by itself (not Sign out, Remember this device on, bank opened here before), a member with a grant from the last 30 days goes straight into the saved copy. Same 30-day reach as with no network.
- offline-03acfe9ad1de692f.js: bar "Your sign-in on this device ended, so the app opened your saved copy" with Sign in again and Later.
- Fixture harness: 149 of 149 (history d439064).

## z1136 (Dec 30; built as z1133): a second copy of the offline core in IndexedDB
- A member's offline report (Android 10, installed, storage protected) showed Cache Storage emptied at almost every fresh start while localStorage and often IndexedDB stayed.
- sw.js: every file the worker stores (start page and start-up files at install, files it keeps on use) is also written to IndexedDB "ha-off-mirror" (store "f", key = stored key, value {b,t,s,at}). Lecture pictures (meta L*), downloads (dl:*), atlas and image/media files are not mirrored. When neither Cache Storage store has a file, fromStore answers from the mirror and puts the file back into Cache Storage. A start-up file present only in the mirror counts as present at install.
- offline.js (offline-910481694e07fd8d.js): saveOne mirrors core items; storedKeys counts mirror keys (so the section stays Ready); prune also removes .bin parts meta.json no longer names from the mirror; the log and report gain "mirror" (mi = number of mirrored files); the cleared-copy note says the app still opens when the mirror holds the core.
- Harness (history only) section F: 15 checks; 164/164.

## z1138 - Exam mode for the MRCP Part 1 and Part 2 question banks (30 Dec 2026)

- Owner's ask (30 Dec): "Add exam modes for both mrcp qbank modules", like the USMLE Exam mode buttons.
- App chunk: assets/app-18f759f9e6310f85.js replaces assets/app-d36417115562f36f.js (base kept). One splice, found once, by _dev/mrcp-exam-mode/build.py, in the MRCP module (Q4): above the Blitz button, Part 1 and Part 2 show "Exam mode · N questions" (N = 200, or all the part has). Pressing it hands a shuffled set of that part's questions (all systems, after the module's own source/yield filters) to window.__haExamSim with track mrcp1 or mrcp2, the Exam hub's real-format MRCP mock: two papers of 100 best-of-five questions in 3 hours each, Surpass layout, flag for review. Results are grouped by system and saved with the profile's addTest. Hidden on PACES and when the simulator is missing. +568 bytes.
- Entry assets/index-afcd852caa85ce08.js: the z1137 entry with its three chunk references re-pointed.
- Verified before push: node --check; _dev/mrcp-exam-mode/check.mjs runs Q4 cut from the served chunk with a fake React (13 checks: button on Part 1 and Part 2, 200 Part 1 items to mrcp1, only that part's items and none twice, five options and numeric answers, Part 2 sends all 120 when fewer than 200, result saved, no button on PACES or without the simulator, signed out opens and saving does nothing, Blitz kept). USMLE route 11, exam-sim 114, harness 36, Quick test 14 still pass.
- Not verified: a real browser or a signed-in device.

## z1141 (Dec 30): the second copy keeps everything a member saved
- Mo asked for clinical examination, lectures, guidelines and all their content offline. Clinical examination chapters, high-yield notes, essays packs and the bank were already in the core and its mirror; lecture pictures (meta L*), downloads and guidelines (dl:*, incl. dl:gl-*) and atlas pictures were saved to Cache Storage only.
- sw.js: mirrorable() now mirrors every stored file except audio/video (mp4, webm, mp3, m4a, ogg); the meta-based extras() exclusion is gone.
- offline.js: saveOne mirrors every group; removeExtras removes lecture pictures, downloads and atlas from the mirror too; cleared-copy note wording.
- Harness (history only): F updated (lecture pictures, downloads, atlas mirrored and served after a Cache Storage wipe; Remove clears them from the mirror); 168/168.

## z1147 (Dec 31; built as z1142): sign-in hand-off for the Android app; offline section aware of the app
- The Android app (source android/ on branch claude/android-app) is a web view that keeps the site in its own storage. Google blocks its sign-in inside web views, so the app opens app-signin.html in the phone's browser, which checks the Supabase authorize link (our project, provider google, redirect_to the site root), sets localStorage ha-app-signin and starts it.
- index.html head loads app-return-6daa64bf3a014497.js first: only when the address carries access_token, the visitor is not in the app (no HAApp/ in the user agent) and ha-app-signin is under 15 minutes old, it removes the tokens from the address before the site's sign-in code reads them and moves to app-return.html, which hands them to the app (intent to org.hematologyacademy.app) and clears its own address. Every other visit is untouched.
- offline.js (offline-add6c2771f78122e.js): inside the app the Offline section says the copy is in the app's own storage and shows no install or protection hints.
- Checks: harness 168/168; app-return logic 5/5 (fixture).

## z1155 (Dec 31; built as z1154): "Get the Android app" download
- app/Hematology-Academy.apk: the Android app (source android/ on branch claude/android-app, workflow "Android app" builds it unsigned). It is signed outside GitHub with the app's permanent key (kept in the project's private files, never in the repo or Actions), certificate SHA-256 1845c5ada9db5c0594af58a4dee0826d1092ba0cfef6c1a9c39713a6fcea6746. Every later APK must be signed with the same key.
- offline.js: on Android browsers (not inside the app) the Offline section shows a "Get the Android app" button and one line of install steps.

## z1161 (Dec 31; built as z1157): app sign-in fixes
- Mo: in the signed app, nothing happened after choosing his Google account (the browser side was checked in the cloud browser with stand-in tokens and works on desktop Chrome; on the phone the page was likely taken over by the installed website).
- Android app (build from claude/android-app, same permanent key, run 6): sign-in opens in Chrome itself; the return address stays the site root (the custom-scheme return was dropped again, since Supabase may not allow it). The app also reads tokens from hematologyacademy://auth#... if ever used.
- app-signin.html also accepts redirect_to=hematologyacademy://auth. app/Hematology-Academy.apk replaced (installs over the earlier one).
- Mo then saw the app come back signed out: loading the site with the tokens in its address did not sign in (page already open). The app now saves the returned sign-in under sb-oupmgywuothwjnfjgvut-auth-token (session from the token, user from its claims) and reloads.

## z1175 (Dec 31; built as z1166): app bar and in-app updates
- offline.js: bottom bar on Android browsers offering the app (Download, hidden 7 days by its close button); inside the app, an Update bar when app/app-version.json names a newer app code than HAApp.version() (link opens the app file in Chrome).
- app/Hematology-Academy.apk: run 7 (version code 7, reports its real version code; app-file links open in Chrome), same signing key.
- app/app-version.json: {"code": 7}. Raise it with each new app file.

## z1186 (Jan 1): app takes new builds by itself
- offline.js: inside the Android app, a newer build (version.json ahead of the page, server already serving it) is loaded by itself on open and on return after 5 minutes away; the site's "newer version, Reload" bar is removed in the app.
- app-signin.html: DIRECT switch (off) to send the sign-in straight back to the app once hematologyacademy://auth is an allowed return address.

## z1189 (Jan 1): app sign-in comes straight back; no false "sign-in ended" bar
- app-signin.html: DIRECT on. hematologyacademy://auth added to Supabase Redirect URLs (Jan 1, Mo's "You do Supabase"), so Supabase returns straight to the app.
- offline.js: the "Your sign-in on this device ended" bar is shown only when no sign-in with a renewal token is stored (a just-woken phone's failed renewal no longer asks for Google).
- Supabase Sessions checked Jan 1: single session off, time-box 0, inactivity 0, access token 3600 s, refresh-token reuse detection on (10 s).

## z1196 (Jan 1; built as z1194): the app for every member
- offline.js: Android browser bar with one-line install steps; in-app Update bar with steps (run 8, app-version 8); iPhone Safari bar "Share, then Add to Home Screen"; computer bar with Install (when the browser offers it). None shows once installed.
- offline.js: new builds load by themselves in any installed copy (iPhone Home Screen, installed computer or Android web app), not only the Android app.

## z1212 (Jan 2): start page stored for offline opening
- offline.js ensurePage(): once every other core file of this build is stored, the page stores its own start page (same build as the server's) in Cache Storage and the IndexedDB mirror. Mo's Android report showed page 0 on every open: the worker's own copy never landed in the app's web view, so an offline open had no start page.

## z1213: Reconnect Google Drive comes back to the Android app
- In the app, "Reconnect Google Drive" opened Google's window, which left the app for the browser and never returned.
- Entry splice in Ke(): inside the app (window.HAApp) a tap opens app-drive.html, which the app opens in Chrome; silent reconnects no longer try Google's window inside the app.
- app-drive.html gets the Drive token with Google's own sign-in in Chrome and hands it back as hematologyacademy://drive; the app (claude/android-app, run 9+) saves it where the site keeps it and reloads.

## z1214: Drive reconnect page ends on one big "Back to the app" button
- Mo (Jan 2): after picking his account, it stayed in Chrome. Chrome opens the app only from a tap, so app-drive.html now ends on a full-width Back to the app button.
- If the page opens inside an app older than update 10, it says to update first, with the update link.

## z1215: the Drive reconnect change now reaches the Reconnect button
- The app chunk imports its Drive code from the second entry copy assets/index-Bz-b-Tc6.js, not the served entry, so the z1213 splice never ran there (Mo: no "Almost done" page).
- New copy assets/index-6528d0c50a67f99f.js = that file with the same Ke() splice; the import map sends ./assets/index-Bz-b-Tc6.js to it.
