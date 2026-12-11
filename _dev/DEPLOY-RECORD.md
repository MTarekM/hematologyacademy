# Deploy record

One entry per push that reaches the site, newest first. Every field is filled
from a measurement taken after the push, not from intent.

Fields: when (EET), commit, the entry the page loads, the other files the page
loads, the input the content was packed from and that input's sha256, items in
and out, ids added / changed / removed, the sha of what was served measured
after the push, who ran it, and the outcome.

Rule on record: a deploy that cannot say which ids it changed does not run.

## Licence wins over verbatim, and neither of them is the whole gate

The removal decision for the 484 rows z203 removed was re-run against the rule "the quotation must appear
verbatim on the page the item's own citation names", over the canonical page store
pages_canonical_0f02f928.json.xz, 2,338 pages, sha256 0f02f928c4923ae7... Of the 483 still out (gyn-06 was
restored in z204): 475 could not be decided at all because the cited page is not in the store, 7 are verbatim
on the cited page, and 1 is not on its cited page.

The 7 that are verbatim are all MSD Manual Professional: s2ck-obs-27, s2ck-obs-28, s2ck-obs-29, s2ck-obs-66,
s2ck-obs-70, s2ck-ped-123, s2ck-ped-130. They pass provenance and fail the licence ruling of 9 December. The
ruling: licence wins. Verbatim provenance asks whether we can trust the sentence; the licence ruling asks
whether we may serve it, and provenance cannot grant permission. So they stay out.

They do not stay out for good. The answer to an item whose only support is a commercial manual is to give the
item a citation we can serve, so those seven are the MSD re-source worklist: find an open page that states the
same fact, cite it, take the evidence from that page. If no open page states it, the item keeps its key and its
own explanation and carries no quotation, which is what 475 of the 483 already do.

Reach of the verbatim rule, stated so it is not read as covering the bank: 1,678 of 4,388 served items
(38.2%) have a cited page in the store, and 281 of 286 evidence rows resolve. The other 62% can only be judged
by the host fallback. Unresolved by host: First Aid Step 3 1,679 items, First Aid Step 2 CK 980, MSD 35,
StatPearls 10, CDC 1, StatPearls 2026 1.

The gate names the store it reads by file and sha, never by the pointer inside the item.

## A pointer inside a served citation that resolves to nothing

Nine served items carry a store pointer inside the `source` field, which is the citation a student reads:
"Store reference: /downloads/w3m/verify/pages_union.json sha256 428c8668..., page id NBK448098". They name
three distinct paths, and none of the three exists on this machine:

  /downloads/w3m/verify/pages_union.json                     7 items   does not exist
  /downloads/w3m/verify/page_NBK430960.json                  1 item    does not exist
  /downloads/w3m/verify/pages_overlay_2026-12-09.json        1 item    does not exist

The nine: s2ck-gyn-26, s2ck-gyn-44, s2ck-ped-13, s2ck-ped-46, s2ck-ped-48, s2ck-ped-87, s2ck-ped-97,
s2ck-psy-10, s2ck-psy-42. This is the instrument-fault family: a reference that reads as evidence and resolves
to nothing, in the one field a reader would use to check us. It also puts our file layout in a student's
citation, the same exposure the 346 source_file paths had before z203.

Fix, not a note: the served citation either carries a pointer that resolves on the machine that serves it, or
carries no pointer at all. Nine items, three dead paths, a separate window after z204.


## 2026-12-10 02:55 - z204, four quotations carried back and one over-removal reversed

Content push, c:ug-items only. Part ae9231fd4e4798cb.bin -> 8c1a8dcfb3a884c3.bin, 2,462,593 B.
6 rows changed of 4,388, order preserved, every named field read back from the built part before the
push (dev/ug_merge.py VERDICT PASS, self-test caught a reverted field).

- s2ck-gyn-06: evidence restored (241 characters, the cancer.gov fact-sheet sentence) and source_book set to
  null, because the served source is an NCI fact sheet while source_book still read First Aid 7th edition.
  This is the one row of the 484 that z203 removed and should not have: the strip's open-source test
  recognises only NCBI NBK ids, and this item's open source is cancer.gov.
- s2ck-neuro-61, 63, 150, 219: evidence added from the reev bank (41ee58e1) and source_page NBK499997, the
  only verbatim support these four items have. Source lines untouched: the served bank already carried the
  NBK499997 lines, and it is the writer generation 4d28bf95 that carries the wrong ones.
- s2ck-ped-58: drug_coverage reason "20 to 30 per cent" -> "percent", the residue of the z203 spelling pass.
- Not merged: s2ck-neuro-115 (out of scope, the writer is re-aiming it), and no explanation or option lift.

Reclassification of the 484 rows z203 removed, by the source line each item serves: 483 commercial
(First Aid Step 3 259, First Aid Step 2 CK 214, MSD Manual 10), 1 open (gyn-06, restored here). Three rows
that survived are on items citing First Aid and an NCBI page in the same citation, which the strip keeps by
design.

## 2026-12-10 01:54 - z203, the c:ug orthography and provenance pass

Content push, c:ug-items only. Part e934688e57efde35.bin -> ae9231fd4e4798cb.bin, 2,462,276 B
(-18,727), sha256 c2de2b52... Served by 23:56:01Z, 70 s after the push. No version.json bump, no app chunk
change, and only the c:ug entry in meta.json differed.

Measured on the served part: source_file 346 -> 0; evidence 765 -> 281 rows, of which 484 removed;
"per cent"/"mould" 103 -> 0 on the covered fields; Objective note 0 -> 0; 4,388 items, same ids, same order,
and the served array identical to the gate's own after-state.

87 stems were respelled, which moves their review keys. The 87 old keys went into
revkey-migration-map-2026-12-10.json before the push (26 -> 112 entries, sha256 42247407...), so the ak
migration carries those records. Verified after the push: all 112 old keys are absent from the served key
set.

The pass covered five fields by name and drug_coverage was the sixth, which is where the residue came from.
Residue named rather than rounded: s2ck-ped-58, fixed in z204.

## The merge inventory: what the merge adds, drops and rewrites

The "Objective:" sentence in the served banks is not written by the merge. The writers' generator adds it
(2,683 of 2,686 items in the Step 2 CK writer file); our strips remove it (dev/ug_strip_objective.py,
dev/ug_strip.py, dev/strip_served.py). Served: 0 of 4,057 MRCP, 0 of 4,388 c:ug, 0 of 3,838 Step 1.

The near miss of 2026-12-10 was serving a writer file directly. That file carries an Objective note on 2,683
of its 2,686 items, a /tmp/src path on many of them, and stale source lines on five neurology items. It is a
source for lifting named fields, never a whole-bank replacement: lift through dev/ug_merge.py, which changes
only the fields the patch names and proves the round trip.

Two strip passes existed, gated clean and never applied, while the live site served 346 internal build paths
and 484 evidence rows. A pass that has only ever returned PASS is untested; applying one is the test.

## fact_source stays branch-only, and a merge says what it widened

The quotation field is evidence in the served bank and fact_source in the licence ruling and the reev bank.
fact_source is kept out of served items: 0 of 4,388 served rows carry it. dev/ug_merge.py refuses to carry it
whatever a patch names, and dev/ug_strip.py pops it into the sidecar if it ever appears. Do not try to carry
it into the bank under its own name; carry the text into evidence.

The merge can add a field a row does not carry, but only when the field is named on the command line with
--allow-add FIELD, and it prints on every run how many rows it widened and with which fields, so a widening
is never silent. In z204 that was evidence and source_page on four neurology rows and evidence on gyn-06.

## A strip pass enumerates the fields it covers from the data, not from a list

The z203 orthography pass covered stem, explanation, options, distractors and source. drug_coverage was the
sixth field, and s2ck-ped-58 is the reason this rule exists.

The handbook already requires half of it: a pass that edits an item in place declares its fields and refuses
to write outside them. That half was satisfied and the residue survived, because the declaration was a
remembered list. The missing half: derive the declaration from the data, and after the pass walk every field
of every item with a word-boundary pattern, printing each occurrence with its id and field name rather than
counting a known set. That walk is what turned "103 -> 0" into "103 -> 0 on the covered fields, and here is
the one string that survived".

## A commercial test reads the citation the item serves, not a book field that may lag it

z203 classified 484 evidence rows by joining source, source_book, source_url, source_file and source_page,
and its open-source test recognises only NCBI NBK ids. Two consequences, both measured:

- s2ck-gyn-06 cites an NCI cancer.gov fact sheet and was removed, because source_book still read First Aid.
  One row of 484, restored in z204. The open test needs the open publishers the bank actually cites, not one
  pattern.
- Three rows survived on items citing First Aid and an NCBI page together (s2ck-en-38 NBK513253, s2ck-en-39
  NBK278938, s2ck-ped-13 NBK470330). That is the strip's documented rule, not a defect: an item cited to a
  commercial book and to something open keeps its evidence.

## One field, two names, and a third name that belongs to a different field

The quotation behind an item is evidence in the served bank and fact_source in the licence ruling and in the
reev bank. One field, two names. Measured on the served part 8c1a8dcfb3a884c3: evidence holds the quoted
sentence; 0 of 4,388 served items carry fact_source, because it is kept out of served items.

source is a different field and holds the citation line. The writer generation 4d28bf95 reads the same way:
2,686 of 2,686 source values are citation lines and evidence carries the quoted sentence on 360 items.

## When two readings of a field disagree, name the file and its sha, not the field name

The reading can differ by generation; the field name is the only thing that does not move. Settle it by
printing the values from a named file at a named sha, side by side. The five neurology source lines are the
case in point: the served bank already carried the NBK499997 lines and the writer generation carried the
NBK560510 ones, so a lift naming source from that writer file would have undone the correct page.

## Finding, 2026-12-09 17:50 - review state is keyed to the item's text, not to its id

Not a push. Recorded because it changes what a content edit means.

Review state lives in localStorage under `tabank.profiles.v1`, one entry per profile, and a record is `recs[key] = {c, ok, w, s, t, f, b}` (seen count, correct, wrong, streak, last seen, flag, bookmark). The key comes from `Qt(item)`: if the item carries an `ak` field the app returns that string and never computes anything else; otherwise it returns `jt(stem, ask)`, which is "q" + djb2 of `stem + "|" + ask` in base36 + the length in base36. 0 of 8,226 served items carry `ak` (0 of 4,388 in the ug store, 0 of 3,838 in the Step 1 chunk), so today every record is keyed on the item's text.

Two opposite silent behaviours follow, and both have been running all evening:
 - Rewriting an item's stem or ask changes the hash, so the item returns to the student as unseen and their bookmark and flag on it are orphaned.
 - Changing the correct answer letter does not touch the key at all, so a record saying the student got it right sits against an item whose correct answer has moved.

Measured on the served Step 2 CK bank between the 06:05 capture and the 17:44 push: 1,182 of 2,686 stems changed, 11 answer indices changed, and of those 11, nine are pure permutations of the options with the correct option's text byte-identical, so nothing about the student's record is wrong; the other two (s2ck-psy-109 and s2ck-ped-80) were rewritten into vignettes (stems 159 -> 932 and 446 -> 816) and their correct text changed with the rewrite. So on tonight's evidence the harmful direction has not landed on a served item yet: every served answer change so far is either a permutation or part of a rewrite that makes the item materially new.

### The designed migration, if it is ever taken
Set `ak` to the exact string `jt(stem, ask)` produces today for that item. Every existing record then keeps matching under the new field, and from that moment the item's identity stops depending on its text, so a stem rewrite no longer re-keys it.
Two cautions, both of which decide whether it is safe:
 1. The hash runs over UTF-16 code units (JS `charCodeAt`), so any implementation outside the browser must not use `ord()` on non-BMP characters or it will compute a different string.
 2. `ak` would then have to survive every pack, merge, delta and rewrite. A field that silently drops on the next regeneration resets the whole bank in one go - the objective-note failure in a worse direction, because that one was visible and this one would be silent.

## 2026-12-09 17:44:56 - content push, the ug store loses its 1,303 "Objective:" build notes
- commit: 8f107b8
- entry: unchanged (assets/index-c90254ab.js, loads assets/App-108b08ab.js); no build id change, no chunk rename, version.json stays z212
- content: the ug store part c:ug-items, cb2c174b3cbb32f1.bin (2,492,456 B) -> 232ca89d9a75bf96.bin (2,480,597 B, -11,859), sha256 5eae76ad305d6c48e29a2d6bdffcfd630c051173d03b44351c71f3526b200e6c. Same content key, new IV, new part name; the old part stays in .packkeep.json and still returns 200.
- input: the served part itself, decrypted, plaintext reproduced byte for byte from the parse before anything was stripped
- items in / out: 4,388 / 4,388; ids added / changed / removed: 0 / 1,303 / 0, all on explanation only
- what changed: 1,303 items carried a writer's "Objective: ..." line inside the explanation a student reads (Step 3 1,060 of 1,702, Step 2 CK 243 of 2,686). Stripped with the Step 1 packer's own anchored pattern and repeat-until-none loop (strip_served.OBJ / strip_note), imported rather than re-implemented. Tool: dev/ug_strip_objective.py.
- gate: ids, order and count unchanged; the only field that moved is explanation and only on the 1,303 ids that carried a note; zero notes survive on any text field per surface; no explanation emptied; none grew. GATE PASS before the write, and the script exits non-zero on any of those rather than warning.
- served sha measured after (measured 17:48:18 from the served bytes): meta.json names c:ug-items -> 232ca89d9a75bf96.bin at 2,480,597 B with a matching sha256; decrypted and gunzipped, 4,388 items, "objective:" case-insensitive over stem/ask/explanation/distractors/topic/evidence/options/option_notes = 0 of 2,686 Step 2 CK and 0 of 1,702 Step 3; the replaced part cb2c174b3cbb32f1.bin still 200 at 2,492,456 B; version.json still z212
- timing note: the Pages build reported "built" at 15:47:55Z but the CDN served the previous meta.json for about 100 seconds after that, so a poll inside the first two minutes reads the old part. Measure the part name, not the build status.
- rollback rehearsed by name before the push: git revert 8f107b8 returns meta.json to c:ug-items -> cb2c174b3cbb32f1.bin, which is still on disk; the tree was reset to 8f107b8 afterwards.
- who: task agent "Academy deploy 2" (agent-01M96ERGAFTKRZXH256H79ZHCG)
- why: a student was reading writer instructions on Step 2 CK and Step 3. Note for the record: the Step 1 zero is not a clean bank, it is a working packer. Step 1 carries zero objective notes because its packer strips them and prints the count on every build; the ug store carried 1,303 because its build had no such pass. Zero on one surface is not zero everywhere, and the difference between the surfaces was the packer, not the writers.

## 2026-12-09 17:37:10 - z212, window.__PACKS capped with revokeObjectURL on eviction
- commit: e6b3a06 (pushed 17:39)
- entry: assets/index-c90254ab.js (285,457 B, sha256 fb84e7408124ee5fbbf6880a821dc20405ac6be09e108db5deedc2450f3e20b8), which loads assets/App-108b08ab.js (10,833,176 B, sha256 55de203fba5eaa1f534c2716d3d1e8c89a6b8d353dba4d111e4510026458e5e8)
- other files the page loads: registry-4c95be08.js, step1-5f9cf08b.js, admin-config.js, presence.js
- content: none. The bank did not change in this push; step1-5f9cf08b.js still md5 5f9cf08b7b2d607d0a7a994094ee67e8.
- input: none (structural push)
- items in / out: 3,838 / 3,838 (unchanged); ids added / changed / removed: 0 / 0 / 0
- change: the entry keeps every image part it fetches as a blob URL in window.__PACKS and released none. A FIFO cap of 4 part URLs now revokes the blob URL and deletes the map entry on eviction, so a later request re-creates it through __getLazyPack. The app chunk's decoded LRU drops from 3 to 2. No fetch-path change, no data change.
- served sha measured after (measured 17:42:04 from the served bytes): version.json build z212 entry assets/index-c90254ab.js at 2026-12-09T15:37:10Z; the entry 200 at 285,457 B, sha256 fb84e7408124ee5fbbf6880a821dc20405ac6be09e108db5deedc2450f3e20b8, carrying _pcap=4, URL.revokeObjectURL(f[k]) and _pk.push(e); the app 200 at 10,833,176 B, sha256 55de203fba5eaa1f534c2716d3d1e8c89a6b8d353dba4d111e4510026458e5e8, carrying var Mn=new Map,Nn=2 with Nn=3 absent, footer "Build z212", importing ./index-c90254ab.js and nothing else; served-graph check PASS, 12 files from index-c90254ab.js, 0 failed
- rollback rehearsed before the push by name: git revert e6b3a06 restores index.html to ./assets/index-9c4b1e07.js with version.json back at z211, and restores assets/App-9c4b1e07.js (10,833,176 B) carrying Nn=3; the tree was then reset to e6b3a06. The revert is one step and needs no reconstruction.
- who: task agent "Academy deploy 2" (agent-01M96ERGAFTKRZXH256H79ZHCG)
- why: the user reported morphology images that do not load or take time to load, and that report has two causes which this push separates rather than fixes together. This push caps memory retention: the un-evicted blob map plus the 3-pack decoded LRU is what leaves about 190 MB of blobs and 25 MB decoded after a page-through, and that is what kills the tab.
- what this push does NOT fix, and must not be read as fixing: the image packs are unchanged. One image is still 16.8 KB inside an 8.4 MB part encrypted whole, so a student still waits on 8.4 MB to draw one picture. That ratio moves only with the pack re-cut at 24 images per part (8.4 MB to about 0.44 MB), which is a separate build and not yet started.

### The guard was reading a different artifact from the one under test
deploy.py took the entry from entries.json, not from index.html. After the z211 retarget entries.json still said index-9820abd5.js while index.html loaded index-9c4b1e07.js, so the guard compared the pair it was about to publish against a stale pointer: it failed on "index.html does not reference the current entry", then pruned assets/App-a1bbe36b.js - the app chunk the patched entry imported - while the tree was still consistent on disk. It failed safe by luck, not by design.
Two fixes owed, neither in this push: the guard must read the entry from index.html, because index.html is what the browser loads, and entries.json must be derived from index.html at build time rather than carried forward. In this push entries.json was set to match index.html by hand.

## 2026-12-09 17:17:10 - z211, the entry and the app chunk named as a pair
- commit: bedd0b8
- entry: assets/index-9c4b1e07.js (285,269 B, sha256 3594e0d5... see below), which loads assets/App-9c4b1e07.js (10,833,176 B)
- other files the page loads: registry-4c95be08.js, step1-5f9cf08b.js, admin-config.js, presence.js
- content: none. The bank did not change in this push.
- input: none (structural push)
- items in / out: 3,838 / 3,838 (unchanged)
- ids added / changed / removed: 0 / 0 / 0
- served sha measured after (measured 17:27:14, from the served bytes, not from build status): version.json build z211 entry assets/index-9c4b1e07.js; index.html names ./assets/index-9c4b1e07.js; the entry 200 at 285,269 B, sha256 801155652a44e4f504dea25f59b4011d45386930d5a047df7affbfcefea15228, importing App-9c4b1e07.js; that app 200 at 10,833,176 B, sha256 9621d326b5934a2a83a1548c22f073559a319e55b0a2518f658899bf1a45d39a, importing ./index-9c4b1e07.js and nothing else; served-graph check PASS, 12 files from index-9c4b1e07.js, 0 failed; the bank unchanged at md5 5f9cf08b7b2d607d0a7a994094ee67e8
- note on the build status: the builds API showed both this commit and 972e9ad as "Page build failed." while the site was already serving z211. The served bytes are the authority; build status disagreed with them here.
- who: task agent "Academy deploy 2" (agent-01M96ERGAFTKRZXH256H79ZHCG)
- why: the z210 failure below. The app chunk names the entry and the entry names the app chunk, so both are now named as a pair (index-9c4b1e07 / App-9c4b1e07) instead of each by its own content hash. Local served-graph check PASS before the push: 12 files from index-9c4b1e07.js, 0 failed, and App-9c4b1e07.js imports ./index-9c4b1e07.js, the entry the page loads. Rollback rehearsed before the push by running git revert bedd0b8, which restored index.html to ./assets/index-9820abd5.js and version.json to z209; the tree was then reset to bedd0b8.

## 2026-12-09 17:14:11 - revert of z210 (z209 restored)
- commit: edccf28 (revert of 0de8d8f)
- entry: assets/index-9820abd5.js (unchanged), which loads assets/App-9448e6a2.js
- content: none
- items in / out: 3,838 / 3,838 (unchanged)
- ids added / changed / removed: 0 / 0 / 0
- served sha measured after: version.json build z209 entry assets/index-9820abd5.js; index.html names ./assets/index-9820abd5.js; served-graph check PASS, 12 files from index-9820abd5.js, 0 failed
- who: task agent "Academy deploy 2"
- outcome: restored. The notes patch was not live from 17:14:11 until z211.

## 2026-12-09 17:11:46 - z210, the entry swap (FAILED, reverted 17:14:11)
- commits: 9740c85 at 17:08:23 (added assets/App-eb1f302f.js, unreferenced) and 0de8d8f at 17:11:46 (entry and version.json)
- entry: assets/index-711438e0.js (new, 285,269 B), which loads assets/App-eb1f302f.js (10,833,176 B, sha256 5de59086f4412f2fa2cd6e8b01f8700408f18ad624fd5da130d8bb7cb779deb1)
- content: none. The bank did not change.
- items in / out: 3,838 / 3,838; ids added / changed / removed: 0 / 0 / 0
- served sha measured after: version.json build z210 entry assets/index-711438e0.js; entry 200 at 285,269 B; App-eb1f302f.js 200 at 10,833,176 B, sha256 5de59086...
- failed check: App-eb1f302f.js imports ./index-9820abd5.js, the OLD entry, while the page loads index-711438e0.js. A student would have loaded the entry module twice and run two React instances: #321 on the first hook call.
- cause: the app chunk names the entry and the entry names the app chunk. The entry was renamed to its content hash and the app chunk's import of the old entry name was left in place. deploy.py re-points the importers of the app chunk, not the importers of the entry, and its invariant 2 passes because the old entry file still exists on the origin.
- who: task agent "Academy deploy 2"
- outcome: rolled back first, per the standing instruction, and diagnosed second.

## 2026-12-09 16:52 - z209, v17 content deploy
- commit: 324c3a5 at 16:50:33
- entry: assets/index-9820abd5.js (unchanged); the page loads registry-4c95be08.js and step1-5f9cf08b.js
- input: step1-merged-bank-v17-pagemap-cleared-2026-12-09-PACK-INPUT-39c6ee80.json, 13,806,995 B, sha256 39c6ee801a56d12a2a83c15e6cd1094fad042526a0292ebbb7e335e4980502b9. No Drive id: the file was built in the deploy agent's workspace and is not published anywhere else.
- items in / out: 3,838 / 3,838
- ids added / changed / removed: 0 / 183 / 0. Every one of the 183 changes is on source_page only: 183 store-name values cleared (174 press, 5 springerH, 4 springerA), replaced with an empty string.
- served sha measured after: step1-5f9cf08b.js at the site root, 13,252,408 B, md5 5f9cf08b7b2d607d0a7a994094ee67e8; registry-4c95be08.js, 1,061 B; served dump of the chunk 3,838 items, sha256 03e09cf8..., id-set sha 7d52e139; version.json build z209 at 2026-12-09T13:46:29Z
- who: task agent "Academy deploy 2"
- what the census does and does not say: it is a served-against-input comparison, per id. It says nothing else moved. It does not say the 183 changes are the ones intended: a census that is silent about intent reads like one that proves it.

## The app chunk and its entry import each other, so neither can be renamed by hand (2026-12-10)

Measured on z212, from the served files:
- `assets/index-c90254ab.js` names `App-108b08ab.js` twice.
- `assets/App-108b08ab.js` names `index-c90254ab.js` once.
The cycle means renaming either file changes the content of the other, so a content-addressed rename is a fixed-point problem, not a one-line edit.
The naming conventions also differ: the app chunk's name is exactly its md5 (`md5(App-108b08ab.js)` starts `108b08ab`), while the entry's name is neither its md5 (`3213b933`) nor its sha256 (`fb84e740`), so the entry name comes from the build tool and cannot be reproduced by hand.
A hand-built candidate (`App-6ac90ab4.js` + `index-774a12f6.js`) was caught by `dev/served_graph_check.py` on the local tree before any push, with the exact #321 message: the renamed app chunk still imported the old entry name.
Rule: ship app-chunk changes through the project's own build so both names come out of the tool that owns them, then run the graph check, then push. A leaf chunk named by a hash you can compute (e.g. `step1-<md5>.js`, referenced by one line in `index.html`) can still be renamed by hand, and that was done successfully at 00:41.

## When items disappear between two builds, check for a supersedes field before calling it a loss (2026-12-10)

z248 `step1-e255beb1.js` to z256 `step1-548c2030.js` shows 47 removals and 23 additions. Read as arithmetic that is a net minus 24 and a vanished block; read at id level it is not:
- 40 Public Health Sciences items (s1-phsb-001..030, s1-phsb-1039..1048) were re-issued under new ids s1-phsb-2001..2040, each successor naming its predecessor in a `supersedes` field, and all 40 successors were already served in z248 - so the old ids were duplicates of items still in the bank, removed at z251 (10 ids, with replacements named in `dev/retired-ids.json`) and z252 (30 ids, by the supersedes rule).
- the other 7 are named duplicates with survivors recorded in `dev/retired-ids.json`: 4 legacy EXACT (s1-legacy-0050, 0051, 0100, 0107 -> s1-gen-1155, 1156, 1159, 1161) and 3 Immunology re-issues (s1-imm-c700216, c700218, c700219 -> s1-imm-c1128, c1071, c1083).
- the 23 additions are unrelated (the S3-16 and MRCP1-PHARM strays restored at z255).
Rule: before treating a disappearing id as lost content, look for the successor that names it. Quote additions and removals separately, never as a net figure, and say how many of the removals have a named survivor.

## Spelling follows the exam, not the site (2026-12-10, decided by the user)

Rule: a bank is spelled in the form the exam it prepares for uses. Step 1 and Step 2 CK are USMLE banks and take American spelling. MRCP Part 1 and Part 2 stay British because that is the exam. Guideline pages stay British because their sources are BSH, NICE and UKHCDO. The site is not inconsistent when tabs differ; it is inconsistent only when a bank differs from its own exam.

Measured state at the time of the rule, on the served bytes:
- Step 1, step1-548c2030.js, 5,086 items: "percent" 2,787 occurrences in 1,169 items. "per cent" 42 occurrences in 27 items, all in fields the app does not render - option_notes 34, objective 7, topic 1. American in everything a student reads, residue in unread fields.
- Step 2 CK, s2data-dafc03f9.js, 2,801 items: "per cent" 1,769 occurrences in 714 items, in rendered fields - stem 831, distractors 404, explanation 270, options 259, objective 3, ask 1, topic 1. "percent" 102 occurrences in 48 items. British in rendered text, wrong by this rule, and left as it is.
- The same pass also respelled mould to mold and that half is unfinished in both banks: Step 1 34 occurrences in 19 items, Step 2 CK 6 in 5.
- 26 Step 1 items and 21 Step 2 CK items carry both forms inside one item.

How to apply it: no dedicated respelling pass on either bank. 714 items is a lot of churn on served content for a cosmetic gain, and every build is a chance to introduce a defect. Write new content to the rule from now on, and respell an item when it is being rewritten for a real reason anyway. The Step 1 residue folds into the next Step 1 build without a pass of its own.

One number to keep with this: z256's commit message says 31 "per cent" left; the served bytes say 42. A commit message is not a measurement.

## The Step 2 CK tab borrows Step 1's chapter list, and that is a latent bug rather than a curiosity (2026-12-10)

In the served app chunk, the chapter grouping picks its canonical array with `step === 1 ? [Step 1's 17 chapters] : [Step 3's 17 chapters]`, and the tab label is hard-coded to "Step 2 CK" in that same `step === 1` branch. So the Step 2 CK bank is grouped and labelled through the Step 1 branch, and its chapter list is Step 1's.

It works today only because the 17 Step 2 CK chapter strings are exactly the 17 Step 1 strings: measured on the served s2data-dafc03f9.js, 17 distinct chapters, every one present in that array, so nothing lands in the fallback "extra" bucket. If the two sets ever diverge, every Step 2 CK item lands in "extra" and the tab's "17 of 17 chapters" line changes shape silently instead of erroring. That is the same class as the stale entries.json: a fallback that succeeds quietly and reports a number that looks fine.

The fix, not applied tonight: look the canonical chapter array up by tab (usmle2, usmle3) instead of borrowing it from the `step === 1` branch, and make the fallback loud - if any chapter falls outside a tab's canonical list, print the count and the names rather than folding them into an extra bucket.

## The pack re-keys per build, so every content push costs every active client about 24 MB (2026-12-10)

The client cache key is one hash over every part's name, IV and label, and a pack build generates fresh IVs and fresh part names by construction. So the key changes on every build and the client's cached copy of the data store is discarded. That is correct: rewriting a part in place under its old name and IV is how a client ends up serving stale bytes from its own cache. The cost lands on the client, which is why nothing in the build reports it.

Measured on the served meta.json and the app's loader tonight, not estimated:
- whole pack: 131 parts, 280,295,581 bytes
- data store (`d`), which every content push rewrites: 3 parts, 18,064,635 bytes gzipped on the wire, 57.8 MB plaintext after decompression
- extension store (`x`), cached under the same key: 2 parts, 6,316,784 bytes
So one content push costs every active client about 24.4 MB on next open, not 280 MB: the `c:` banks (14 parts, ~11.9 MB) and the image parts (21 parts, ~230 MB) are fetched by name, their names do not change in a data-only build, and the browser's HTTP cache still serves them.

What is still worth changing, not tonight: the key is per build rather than per part, so a six-page lecture edit and a one-line guideline edit cost the same 24 MB. A per-part key would need the pack to stop being one gzip stream: per-page parts with their own keys, and a loader that fetches the parts a page needs instead of the whole store. That is a change to the pack format and the loader, not a build flag. Until then the rule is to batch: verify as many changes in one build as the proofs allow, because the second build costs every client the same as the first.

## The entry name is stable and the cache is ten minutes, so do not prune the App chunk it names (2026-12-10)

Measured from the live site with HEAD requests: html, `assets/index-5541d270.js`, the App chunk and meta.json all return `cache-control: max-age=600` with a strong content-derived ETag and last-modified. There is no no-cache and no must-revalidate, and GitHub Pages does not let us add one.

What that means in practice:
- a browser holding the entry from before a rewrite keeps using it for up to ten minutes without revalidating, then revalidates against the ETag and always sees the change, because the ETag moves with the bytes;
- the entry's name is not a content hash (it is the build tool's module-graph name), so a stale entry keeps naming the App chunk it was built against: served index-5541d270.js at 285,868 bytes, sha256 2ebf7b4f..., loading App-0b0ccd93.js;
- therefore a client can run the previous app for up to ten minutes after a splice lands, which is harmless only while the previous chunk is still served.

Rule: when a build supersedes an App chunk, leave the previous chunk on the site at least until the entry's max-age has passed. Removing it while an entry that names it can still be cached turns ten minutes of staleness into ten minutes of a page that does not start.

The pack is not exposed to this: the loader fetches meta.json with `cache: no-cache` and a cache-buster, and every part name is a sha256 of its own ciphertext, so a data push reaches a client on its next load.

Why the entry has no content hash, and what one would take (design note, not work):
- the entry name comes from Vite's module-graph hash, which is not a hash of the file's own bytes and is not reproducible from them: served index-5541d270.js is 285,868 bytes with sha256 2ebf7b4f..., and neither its md5 nor its sha256 begins 5541d270;
- so the name stayed while the bytes moved, which is what makes a stale entry possible at all;
- a reproducible entry name would need the build to emit a name derived from the built bytes (or the entry to be inlined into index.html, which is already revalidated on every load), and because the entry and the App chunk import each other, both names have to come out of the same build in one pass - a fixed-point problem, not a rename.
Until then the ten-minute max-age plus ETag is the mechanism, and the no-pruning rule is what keeps it safe.
