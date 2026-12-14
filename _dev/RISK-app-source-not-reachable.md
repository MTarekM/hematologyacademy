# Risk: the app source is not reachable

Recorded 14 Dec 2026 at the parent's request, so that the next run reads this as a risk and not as a
fact of life.

## What is true

- `BUNDLE-PATCHES.md`, first paragraph: "The app source is not reachable. Every change to the running
  app since 6 December is a byte patch to the built chunk, recorded here at the moment it is made."
- `_dev/DEPLOY-RECORD-how-the-step1-chunk-is-built-2026-12-09.md`: the served `assets/App-*.js` is an
  artifact, the app source is not in this repo, and `dev/patch_app.py` is the only thing here that
  edits it.
- The served chunk carries no sourcemap (zero occurrences of `sourceMappingURL`), and no build config
  in this repo names an app source. `build.json` holds a label and an entry name and nothing else.

## Why it is a risk

It is fine while the patches are small, and every patch to date has been small. It stops being fine
the moment anyone wants a change that is not a patch, because a patch lives in the bytes of one chunk
and is lost the moment a new chunk arrives from outside: nothing regenerates it.

The first change on record that is a rebuild rather than a patch is the morphology catalog gap (see
`_dev/catalog-regeneration-queue.md`): replacing the `io` array is 2,441,457 characters, about a
fifth of the chunk, and the regenerated array would exist only in the bytes of that one chunk.

The same applies to the image-key control. `_dev/image-key-controls.json` refuses keys at the gate,
but the gate is ours; a chunk built outside this lane would not carry it.

## What would stop it being a risk

The app source in a repo this lane can read, and a build that produces the chunk from it, so that a
change is a commit rather than an offset edit. Nothing in this lane can produce that on its own.

Until then: keep patches small, prove them from served bytes, and treat every new chunk from outside
as a chunk that may have dropped earlier patches.
