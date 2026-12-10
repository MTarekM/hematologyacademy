# App chunk edits are byte splices, never rebuilds

Recorded 2026-12-10. Read this before any edit to the App chunk (`App-<name>.js`).

## The rule

Every edit to an entry literal inside the App chunk is a **byte splice**: locate the
literal in the served chunk, replace exactly those bytes with the new literal, write the
chunk. Never parse the chunk, change an object, and re-serialise the whole file.

## Why

The served chunk was not produced by the serialiser we use. Measured on the served
`gl-chl` entry (App-0b0ccd93.js, sha256 70b32ee6...):

- served literal length: **26,895 characters**
- compact serialisation of the same parsed object: **26,878 characters**
- field order: served bytes carry `figsNote` **before** `figs`; our builds carry `figs`
  before `figsNote`

So the difference is 17 characters beyond the field order, and it cannot be recovered
from the object. A rebuild-from-object silently rewrites those 17 characters, and every
check that reads the parsed object still passes, because the object is unchanged. The
page text is not.

## The proof that a splice is correct

Splice the new literal into the served chunk and compare the whole patched chunk's
sha256 and byte length against an independent build of the same entry. For gl-chl on
2026-12-10 that was 10,990,165 bytes, sha256
dfb35dfd7c1c9d0c3c2075d5df0f88086e77b89c1c50cf8bbed6851b9e8bd5ac, matched exactly by
both the patch pipeline and an independent build.

A patched chunk that only matches on parsed objects has proved nothing about bytes.

## The reverse test, correctly stated

Restoring the edit means putting the **original literal bytes** back. That returns the
served chunk byte for byte (10,987,075 bytes, sha256 70b32ee6...). Re-serialising the
served object does not reproduce the served chunk, so a rebuild-based "restore" leaves
the file changed in 17 characters and reports success.

## Open question (not a task)

If any earlier in-place push rebuilt an object rather than splicing a literal, it
changed characters nobody has looked at. One known in-place push (24186dd) re-keyed
correctly; whether it spliced or rebuilt has not been checked. Worth one pass at some
point, with the byte comparison above as the test.
