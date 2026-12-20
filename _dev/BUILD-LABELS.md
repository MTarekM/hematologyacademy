# Build labels: one writer, and version.json is an output

The site carries its build label in four places. They are one value or they are a lie.

| where | key | written by |
| --- | --- | --- |
| `index.html` | `<meta name="ha-build" content="zNNN">` | `_dev/version_write.py` |
| `index.html` | `<meta name="ha-entry" content="./assets/...">` | not written; it is the entry's source of truth |
| `sw.js` | `const BUILD = 'zNNN';` | `_dev/version_write.py` |
| `version.json` | `{"build","entry"}` | `_dev/version_write.py` (OUTPUT) |
| `build.json` | `{"build","entry","at"}` | `_dev/version_write.py` (OUTPUT) |

## The rule

1. **`version.json` and `build.json` are outputs.** They are never hand-edited, never bumped by a
   one-line commit, never typed. A commit that changes only `version.json` is the defect, not the fix.
2. **`_dev/version_write.py` is the only writer.** One call does all of it:

   ```python
   import sys; sys.path.insert(0, '_dev')
   import version_write as vw
   build = vw.next_build('.')        # reads version.json, returns z(N+1)
   vw.bump_label('.', build)         # index.html ha-build + sw.js BUILD, each read back off disk
   vw.write_version('.', build, at)  # version.json + build.json, entry DERIVED from index.html
   ```

   `write_version` derives `entry` from `index.html`'s `ha-entry` meta and refuses to write if the
   meta is missing. Nothing about the entry is carried by hand.
3. **A served file change bumps the label in the same commit.** Bytes that ship under an unchanged
   label cannot be explained later.
4. **`_dev/stamp_build_meta.py` is gone (2026-12-20) and does not come back.** It wrote the labels
   in the opposite direction (version.json -> index.html/sw.js) and hard-coded a foreign root. Two
   writers with opposite sources of truth are what made a hand-bump of `version.json` alone look
   legitimate: on 2026-12-20 `version.json` went z965 -> z966 -> z967 -> z968 by hand while
   `index.html`, `sw.js` and `build.json` stayed at z965, so every visitor was told a newer version
   was available for a build that did not exist.
5. **The guard runs before every push.** `node tests/labels-agree.test.mjs` must print `RESULT OK`.
   It is installed as the repository's pre-push hook (`_dev/hooks/pre-push`, installed at
   `.git/hooks/pre-push`), so a push that disagrees with itself is refused at the source. It checks
   that the four labels agree, that `version.json` and `build.json` name the same entry as
   `index.html`, and that the entry and everything it imports exist on disk.
6. **A prune must never delete the file `ha-entry` names.** The entry is read out of the served page,
   never out of the repo tree or a record file.
7. **A publish is verified by loading the page, not by fetching its files.**
   `node _dev/post-publish-check.mjs` opens the live page in a browser, confirms it renders with its
   stylesheet applied, and fails if a linked stylesheet, icon or manifest answers 4xx, if the served
   entry is not 200, or if the page's label disagrees with the origin's `version.json`.

## Why the checks, and not just the rule

Both failures of 2026-12-20 were invisible to the checks that existed. The page booted from a cache
while the entry 404'd for a fresh visitor, and a deleted stylesheet left the site rendering unstyled
while every file the entry imports answered 200. A check that can only say yes is not a check, so
both guards assert the disagreeing case as loudly as the agreeing one.
