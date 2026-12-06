# Deploy: Step 1 Q-Arena topic tabs, 2026-12-06 17:1x EET

Parent commit: afd10a4.

## What changed

- Undergraduate Step 1 now carries the 280 mapped items under 34 Q-Arena topics, one tab
  per topic, in Q-Arena's own order and with Q-Arena's own names (character for character).
  Tab order comes from qarena_topic_key, the 1-based position in the 709-topic list, stored
  on each item; the tab set is derived from the items, so a topic added later needs no code
  change.
- The 170 items already live stay, under one tab labelled
  "Other (not yet mapped to the topic list)".
- Contact block: "New Cairo, Egypt" -> "Cairo, Egypt" in about.html, membership.html and the
  compiled contact block in the entry chunk.

## Files that differ from afd10a4 (exact)

```
M  about.html
M  membership.html
D  assets/App-e1649492.js
A  assets/App-1e30a6a4.js
D  assets/index-b0735ad1.js
A  assets/index-440ed53e.js
M  assets/index-a07562eb.js      (now the byte-identical fallback copy)
M  assets/ashindex-wy1nQTzJ.js    (re-pointed at the new app chunk)
M  assets/imgsbaall-Bh1QOeI8.js   (re-pointed at the new app chunk)
M  index.html
M  build.json
M  entries.json
```

Rollback is `git revert <this commit>`.

## Verification

- Built locally from the pristine a4ba331 bundle with patch_ug_topics.py (39 asserted
  replacements), node --check, chunk rename to App-<md5 8>, fix_sibling_chunks.py,
  assert_chunk_imports.py, content_hash_entry.py, stamp_build.py ugx-2026-12-06d.
- Local QA at 1100px: 36 chips (All topics 450, the 34 topics in Q-Arena order, Other 170);
  clicking "Antimicrobial drugs" shows "Antimicrobial drugs: 59".
- "New Cairo" count in the built tree: 0.
