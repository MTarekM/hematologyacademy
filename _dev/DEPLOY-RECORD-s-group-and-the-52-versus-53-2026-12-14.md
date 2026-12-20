# Deploy record, 14 December 2026: the s group, and the 52 versus 53

## How the s group is packed (established at z507)

`meta.json` holds three entries with `k: "s"`. Each is an independent AESGCM part with its own `iv`,
and the plaintexts concatenate into a single multi-member gzip stream: the first part begins with the
gzip magic `1f 8b`, the second and third begin mid-stream. Decrypt each part with its own iv, join the
plaintexts in meta order, then gunzip once.

Rebuilding it:

- The JSON serialisation is `json.dumps(d, ensure_ascii=False, separators=(',', ':'))` and it
  round-trips byte-identically against the served plaintext, so a change can be proved to be confined
  to the fields that were touched.
- The compressor is Node's `zlib.gzipSync(buf, {level: 9})`. It reproduces the served stream
  byte-for-byte on an unchanged document. Python's `gzip.compress(..., 9)` does not: it produced
  12,591,374 bytes against the served 12,535,929, which would have pushed the stream past the
  three-part cap of 3 x 4,194,304 and changed the part count the app loads.
- Parts are 4,194,304 bytes of the compressed stream each, the last part taking the remainder.

## The 52 versus 53 at z508

The Step 1 payload carried 53 `replace` operations on `source` and all 53 applied; 52 eight-word
prose spans were removed. Both numbers are right and they measure different things: one of the 53
rewritten fields was reduced to a citation without removing an eight-word run, because the span it
carried was shorter than eight words (a title or a short phrase). So "53 fields rewritten" is the
payload's count and "52 spans stripped" is the corpus measure, and a report that quotes either one
alone will look wrong against the other.

## The eight-word measure, and the trap in it

Counting consecutive case-folded word tokens flags URLs, titles, author lists and locators as runs:
`www ncbi nlm nih gov books nbk470382` is eight tokens and is not prose. A raw count therefore reads
higher than the prose count on the same bytes, in both directions - an early pass here reported 53 of
53 rows still carrying a run, all of them URLs. The prose measure must exclude spans containing a URL
or a path separator before it means anything, and any report of the raw figure has to say it is raw.

## Not fixed, by decision

`assets/entry-4ce9ba657d8b.js`, 72,118 B, sha256 9ef413a5dc49edeb..., name says 4ce9ba657d8b. The
name is baked into the app chunk's static import and into index.html's importmap key, so it is not
derived from the file's bytes and cannot drift-check itself. Left in place: renaming it means touching
the app chunk that carries the rec tombstone patch, and dropping it leaves a browser without importmap
support a 404 on a specifier the app imports statically. The generator is the defect.

`registry-051014f4.js` was not regenerated when the step1 chunk name changed at z508 (checklist step
8), under the standing "not today" decision. Outstanding, not forgotten.

## Headroom on the s group, measured 14 December 2026

Compressed stream 12,535,395 bytes against a three-part cap of 3 x 4,194,304 = 12,582,912, so the
headroom is 47,517 bytes, 46.4 KiB, and the group is at 99.62% of that cap. Any growth of more than
about 46 KB crosses it on the next repack.

CROSSING IT IS NOT A WALL. The entry chunk selects the group with `c.files.filter(d => d.k === "s")`
and assembles it with `Yr`, which maps every entry in the array through the per-part fetch and decrypt,
concatenates the plaintexts in meta order into one buffer and then gunzips it. There is no part-count
assumption anywhere in that path, so a fourth part costs one more request and one more manifest entry,
not a code change. What must hold instead: the parts stay in meta order, each part's `sz` and `h` are
correct so the short-read and content-hash checks pass, and the whole group is recompressed as one
stream with node's zlib at level 9.

The client cache key is derived from every entry's name, iv, group and hash, so adding a part
invalidates cached packs correctly rather than leaving a stale one behind.
