# Deploy record: Step 1 as a two-level First Aid tree

Parent commit: ade5742
This commit: build id ugx-2026-12-06f, stamped 2026-12-06T15:57:38Z

## What changed
Step 1 now nests First Aid sections -> chapters -> Q-Arena topics. The grouping is built from numbers carried on each item (faS section order, faC chapter order, faK topic order) plus the labels faL and faH, all stamped from data/step1-firstaid-chapters.json, so nothing in the bundle hardcodes the tree.

Files that differ from the parent:
- added assets/App-ca69423a.js (the rebuilt app chunk; parent had assets/App-1e30a6a4.js)
- deleted assets/App-1e30a6a4.js
- added assets/index-8347003a.js (new entry chunk, content-hashed)
- modified assets/index-440ed53e.js (now the byte-identical fallback copy of the new entry; it was the current entry)
- deleted assets/index-a07562eb.js (stale entry copy, no longer in entries.json)
- modified assets/ashindex-wy1nQTzJ.js and assets/imgsbaall-Bh1QOeI8.js (re-export from App-ca69423a.js; aliases unchanged)
- modified entries.json (current index-8347003a.js, fallback index-440ed53e.js)
- modified build.json and index.html (build id and build-check stamp)

No CSS, no HTML page other than index.html's stamp, no payload chunk changed.

## The mapping
data/step1-firstaid-chapters.json holds the section and chapter list and the topic assignment with a reason per topic. Source of the names: publisher and university library catalogue records for First Aid for the USMLE Step 1, 2025, 35th edition (print ISBN 9781266346460), cross-checked against Google Books. Not read from the user's own PDF, which cannot be opened.

Distribution of the 280 mapped items: SECTION II 218 (Immunology 34, Microbiology 176, Pathology 8); SECTION III 62 (Cardiovascular 11, Hematology and Oncology 33, Musculoskeletal 10, Skin and Connective Tissue 5, Neurology and Special Senses 3). 9 chapters have no items: Biochemistry, Pharmacology, Public Health Sciences, Endocrine, Gastrointestinal, Psychiatry, Renal, Reproductive, Respiratory. The 170 items with no Q-Arena topic stay under Other.

## Rollback
Revert this commit. It restores the parent's App chunk, entry, fallback, sibling chunks, entries.json, build.json and index.html.
