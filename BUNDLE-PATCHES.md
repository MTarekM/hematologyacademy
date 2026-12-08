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
