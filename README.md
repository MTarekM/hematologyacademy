# hematologyacademy

Static build served at https://mtarekm.github.io/hematologyacademy/ by GitHub Pages from `main`.

There is no source tree here. `assets/` holds the built React bundle, `index.html` loads the current
entry, and the numbered `.bin` parts hold the encrypted banks that `meta.json` names. A data change
means repacking a part and pointing `meta.json` at it; a code change means editing the built chunk.

## Changing app code

Editing the live chunk in place does not work. `deploy.py` refuses with "does not hold the bytes its
name claims", because its first invariant is that a content-addressed file still holds the bytes its
name is made from.

The sequence that works:

1. Leave the old chunk pristine.
2. Write the edited bytes as a new file already named for its own md5: `assets/App-<first 8 hex>.js`.
3. Re-point the current entry's import at the new chunk. Do not rename the entry.
4. Run `python3 deploy.py --build ugx-YYYY-MM-DDzNN`. It copies the entry to a new name of its own,
   re-points `index.html`, registers the old entry as a fallback in `entries.json`, and stamps
   `build.json`. It exits 0 only when every invariant holds.
5. Commit the new chunk, the entry copy, `entries.json`, `index.html`, `.chunkkeep.json` and
   `build.json`. Push to `main` by full URL.
6. Read the result back from the served bytes rather than from the build output: fetch `index.html`,
   follow it to the entry, follow the entry to the app chunk, and confirm the chunk's md5 matches its
   name before checking anything else.

Both the old chunk and the old entry stay on disk, so a page cached against the previous entry still
loads a working bundle.

GitHub Pages takes about 80 seconds to publish a data part and up to four or five minutes for a code
build. A label-only commit (`build.json`, `version.json`) needs its own wait after the commit it
labels.
