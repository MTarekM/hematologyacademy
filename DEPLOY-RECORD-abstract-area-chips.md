# Deploy record: the Conference Updates area row shows every topic

Parent commit: 4f35b76
This commit: build id ugx-2026-12-06m, stamped 2026-12-06T20:15:36Z

## What changed
The area chip row on Conference Updates was capped at the ten most populated
topics. The cap was one call in the app chunk, in the `re` memo of that view:

  [...e.entries()].sort((e,t)=>t[1]-e[1]).slice(0,10)

The `.slice(0,10)` is removed, so the row renders every area label present in
the abstract data. No other code changed.

Data is unchanged: 16 area labels over 12,654 abstracts. The cap was hiding six
of those labels, which carry 1,641 abstracts.

## Chunk graph
- assets/App-adca9c87.js (new app chunk) imports ./index-001eae42.js (the new
  current entry), not the fallback copy, so there is one module instance.
- assets/index-001eae42.js (new current entry) imports ./App-adca9c87.js.
- assets/index-ba0d6eca.js is a byte-identical fallback copy of the new entry.
- assets/ashindex-wy1nQTzJ.js and assets/imgsbaall-Bh1QOeI8.js re-export from
  the new app chunk name.
- deleted assets/App-a0ab0abf.js and assets/index-71bd9f88.js.
- entries.json, index.html (entry reference and build stamp), build.json.

No payload chunk changed.

## Note on ugx-2026-12-06l
Build l (commit 3c57b4b) named the new app chunk but left its import pointing at
the previous entry name, which loaded a second copy of the entry module. It is
superseded by this build. Rollback target is 4f35b76, not l.

## Rollback
Revert this commit.
