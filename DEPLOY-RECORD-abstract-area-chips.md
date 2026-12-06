# Deploy record: the Conference Updates area row shows every topic

Parent commit: 4f35b76
This commit: build id ugx-2026-12-06l, stamped 2026-12-06T20:09:46Z

## What changed
The area chip row on Conference Updates was capped at the ten most populated
topics. The cap was one call in the app chunk:

  [...e.entries()].sort((e,t)=>t[1]-e[1]).slice(0,10)

in the `re` memo of the Conference Updates view. The `.slice(0,10)` is removed,
so the row renders every area label present in the abstract data.

No other code changed. The area data is unchanged: 16 labels over 12,654
abstracts, 1,641 of them in the six labels the cap was hiding.

Files that differ from the parent:
- added assets/App-adca9c87.js (app chunk, cap removed)
- deleted assets/App-a0ab0abf.js
- added assets/index-001eae42.js (entry chunk, new App name)
- modified assets/index-ba0d6eca.js (fallback copy of the same entry bytes)
- deleted assets/index-71bd9f88.js (previous fallback)
- modified assets/ashindex-wy1nQTzJ.js, assets/imgsbaall-Bh1QOeI8.js (re-export the new App name)
- modified entries.json, index.html (entry reference and build stamp), build.json

No payload chunk changed.

## Proof
See the report to the owner: area chips before and after on the live page, and
the label list.

## Rollback
Revert this commit.
