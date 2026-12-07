# Deploy: content-addressed chunk name + real build.json, 2026-12-07 10:28 EET

No functional change. This deploy makes the site cache-honest so every later
deploy can be identified from outside.

## What was wrong

`assets/App-82935b93.js` kept that name through a build whose md5 was
`444ae1c7...`. A browser or CDN edge holding the old bytes kept serving them
under a URL that now also meant the new bytes, and `App-82935b93.js at md5
82935b93` no longer identified one file, so a rollback by URL was ambiguous.
`build.json` read `z19` through every deploy of the day, so the served chunk
and the recorded build id could disagree with nothing to show it.

## The guard

`deploy.py` enforces three invariants and exits non-zero if any fails:

1. The app chunk's filename is the first 8 hex of its own md5. If not, the
   chunk is copied to the right name (the old file stays, so a client holding
   a cached entry that still points at the old name is not 404ed) and every
   file naming it is re-pointed: the entry's `__vite__mapDeps` list and its
   dynamic `import()`, plus the `ashindex` stub, and `.chunkkeep.json`.
2. Every asset reachable from `index.html` exists: the entry, the app chunk,
   the stub modules and the stylesheet. Unreachable orphan stubs are warnings,
   not failures.
3. `build.json` carries the build id given with `--build` and a UTC stamp.

The entry chunk is deliberately never renamed: the app chunk imports the entry,
so a new entry name would load a second copy of the runtime.

## Verified before push

- Against a scratch tree holding the `444ae1c7` chunk: copied to
  `App-444ae1c7.js`, re-pointed 1 reference in `ashindex-7193ae56.js` and 2 in
  `index-z8f1174127.js`, second run idempotent, RESULT OK.
- Against the live tree: app chunk already content-addressed
  (`App-82935b93.js`, md5 `82935b93e6bcef54c819db05001d4992`), 9 files
  reachable from `index.html`, all present, RESULT OK.
- Known orphan, untouched: `ashindex-1683aabf.js` re-exports from
  `App-ef023970.js`, which is not in the tree. Nothing reachable loads it.

Rollback is `git revert <this commit>`.

## The entry file name never changes, so a browser can keep running the old app

GitHub Pages serves assets with a ten minute cache. The app chunk is
content-addressed and the previous chunk is kept, so a stale entry never 404s;
it simply keeps pointing at the chunk it was built against.

What that means for a student: anyone who loaded the site before a deploy keeps
running the previous app until their cache expires, and the build id shown on
the page can disagree with the code their browser is running. That is a known
cost of not renaming the entry, not a fault to chase.

What that means for verification: a live check that did not force the entry
fetch is not done. Fetch the entry with `cache: 'reload'`, confirm the page's
own resource list names the expected App chunk, and only then read the page.
build.json alone proves the origin published the build, never that the browser
loaded it.

Renaming the entry is not an option. The app chunk imports its own entry, so a
second entry name loads a second copy of React and the page dies on error #321.

Promotion rule that follows from the same lesson: a chunk built by the smoke
harness rewrites the app chunk's self-import to the harness entry. Before
content-addressing, rewrite that import back to the entry name in
`entries.json`, then grep the promoted file for the string `smoke-entry` and
require zero hits. The string itself, not the step that produced it.
