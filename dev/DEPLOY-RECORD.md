# Deploy record

One entry per push that reaches the site, newest first. Every field is filled
from a measurement taken after the push, not from intent.

Fields: when (EET), commit, the entry the page loads, the other files the page
loads, the input the content was packed from and that input's sha256, items in
and out, ids added / changed / removed, the sha of what was served measured
after the push, who ran it, and the outcome.

Rule on record: a deploy that cannot say which ids it changed does not run.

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
