# Deploy record: leading difficulty words stripped from question stems

Parent commit: 17c3a01
This commit: build id ugx-2026-12-06n, stamped (see build.json)

## What changed
245 question stems began with "Easy", "Medium" or "Hard" followed by
whitespace. The leading token and the whitespace after it are removed from the
stem string only, using ^(Easy|Medium|Hard)\s+ anchored at the start of the
stem. Nothing else in the record changed: no option, answer, explanation,
topic, difficulty field or label.

Counts: 37,493 stems before and after; 245 stems changed (164 Medium, 63 Hard,
18 Easy); 0 stems still begin with one of the three words.

No stem began with one of those words in another form (no "Easy:", no
lowercase, no "Harder"), so nothing was left alone.

Files that differ from the parent:
- three payload chunks swapped (k=d): the new names are in meta.json
- meta.json (three file names and IVs; the client's cache key is derived from it)
- index.html (build stamp), build.json
No app chunk, entry chunk or sibling chunk changed.

## Method
Decrypted the three k=d chunks with the content key (AES-256-GCM, gzip inside),
edited the stems in the parsed JSON, re-serialised, gzipped, split at the same
6 MiB boundaries, re-encrypted with fresh IVs, wrote new chunk names.
Local check: a structural diff of the whole payload against the previous one
reports exactly 245 leaf differences, all of them stem strings, and zero other
differences.

## Rollback
Revert this commit.
