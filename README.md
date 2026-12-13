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
2. Write the edited bytes as a new file named for its own sha256: `assets/app-<first 16 hex of sha256>.js`.
   The live lane names entries the same way, `assets/entry-<first 16 hex of sha256>.js`. `deploy.py` below is
   retired and describes the earlier md5-based pipeline; it refuses to run.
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

## Facts that look like keys but are not

Anyone writing a tool that sets answer keys from these banks meets three traps. None of them is
discoverable from the field names.

- In `data/atlassba` (453 rows, one deck) the field `k` is the integer `15` on every row. It is not an
  answer index, and a tool that reads it as one keys all 453 atlas items to option 15. Those items key
  option 0 by construction: the explanation names `options[0]` verbatim on 434 of the 453.
- In the ASH image-bank decks `data/imgsbaAsh1` to `data/imgsbaAsh14` (5,813 rows) `qn` is `null` on
  every row. The image number is in `id`. Their explanation names `options[0]` verbatim on all 5,813.
- In `data/imgsba1` to `data/imgsba38` (189 rows, `qn` 700001 to 700205, marked `conf: "caption"`)
  there is an `options` array and no answer field of any kind. These are real vignettes, not caption
  items, so option 0 is not reliably correct for them and their keys have to be set by hand.

## Address map for writing into the haematology bank

The bank in the `d` group is not a set of chapter packs. It is one JSON object of 635 deck keys, and
the text items live inside each deck value, under an inner list, not at a path per chapter. A writer
that looks for a `src` path per item finds nothing to match, and an applier that guesses writes into
the wrong deck.

- An item is addressed `<deck key>#<n>`, for example `data/acestems1#9101`, where `n` is the item's own
  integer `n` field. `data/acestems1` holds 20 items numbered 9101 to 9120.
- No key inside the payload contains `#`. The address is how a writer names an item; the deck key plus
  that item's `n` is how it resolves.
- 627 of the 635 keys are `data/<deck>`. The other eight are `ebmtdata`, `sapchapters` and six under
  `morph/`, so do not assume the `data/` prefix.
- 30,194 of the 37,452 items carry an integer `n`. The rest, mostly the image items, have no `n` and
  can only be addressed by `id`.

## Known gaps

- No whole-module Blitz button for M4. Every M4 chapter carries its own Blitz through the deck strip
  that all deck lists share, but the module itself has no single-button entry, because its chapter
  list is assembled from the EBMT Handbook chapters and its pool was never defined as a module-level
  target. Adding one means deciding what belongs to M4 first, not adding a button.

## No agent can look at a signed-in screen

The app gates every page behind a Google identity (Supabase auth) plus a per-account bank key that is
derived from that account. A build agent has neither, so any check that needs the app's own pages
after sign-in lands on one of two places and nowhere else:

- the cloud browser daemon, which has the user's saved session, or
- the user, looking at it on his phone.

Do not spend an hour trying to render a signed-in screen locally. What a local headless Chrome
reaches is the access gate, not the page behind it. Two specific traps:

- `config.json` ships without the `qa` field, so the local-test flag that skips the gate is not in
  the served config and cannot be turned on from a build.
- `admin-config.js` points at the Supabase project, but the session it would need comes from the
  user's Google account, not from anything in the repo.

What a build agent can still verify: the served bytes. Fetch the chunk from the live URL and search
it, compare md5s, count entries. That is evidence about what shipped. It is not evidence about how a
screen looks, and it should never be reported as such.
