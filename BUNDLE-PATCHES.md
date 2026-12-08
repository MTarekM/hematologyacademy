# Patches made to the served App chunk

The app source is not reachable. Every change to the running app since 6 December is a byte patch to the built chunk, recorded here at the moment it is made. This file is append-only: an entry is written when the patch is applied, never reconstructed later.

## How a patch is applied

1. Take the chunk the entry currently imports as the base. Record its md5.
2. Refuse the patch if the base md5 is not the one recorded below. A patch is not applied optimistically to a chunk that is not its base.
3. Leave the old chunk file pristine. Write the patched bytes as a new chunk named for its md5.
4. Re-point the entry's import to the new chunk name, write the entry as a new file named for its md5, and point index.html at it.
5. Append an entry here: base md5, new chunk, offsets edited, what the patch does, and what it does not touch.

The chunk name is the first eight hex of its md5, so the name and the bytes agree by construction.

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
