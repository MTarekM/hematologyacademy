# Incident, 15 December 2026: z673 shipped a chunk that could not parse

## What happened
The Step 2 CK Epidemiology fold appended a closing bracket the source body already had.
s2data-9d080552498849b8.js (7,776,416 B) 200'd, index.html named it, every path resolved,
the page rendered, and window.__S2DATA was undefined: the Step 2 CK bank was dead behind the
gate for about six minutes. node --check fails on it. The no-404 check passes on a file like
that, because it asks whether a path answers, not whether the bytes are a program.

## The lesson, in the words it was reported in
"A patch that reports success without having matched its target is indistinguishable from one
that worked, and only a check on the OUTPUT tells them apart."

Measured twice in one evening:
- The fold tool printed a label and wrote a chunk without the bracket fix applied, because the
  first edit attempt did not match the source line. It reported success. The next command
  parsed the newest chunk instead of trusting the exit message, and that is the only reason the
  second broken build never reached a student.
- A dry run that says "16 addressed, 16 matched, one field changed" says nothing about whether
  the file it produced is valid JavaScript. Count comparisons are not byte comparisons.

## What now runs before a publish
- _dev/check_parses.py: node --check on every .js index.html names, on the bytes in the tree,
  exit 1 on failure, naming the file. Fired against the z673 tree it fails; against the current
  tree it passes.
- A pre-push hook in the deploy worktree runs it and refuses the push. This lane is the only
  pusher, so it blocks.
- Fold tools assert the bracket shape, round-trip the candidate through json.loads, and run
  node --check on the exact bytes they are about to publish, refusing on failure.
- .github/workflows/parse-gate.yml is written but could not be pushed: the deploy PAT has no
  workflow scope. Until it lands, the hook is the gate and CI is owed.

## Two smaller lessons from the same evening
- A size is a claim about encoding as much as content: 7,776,371 was the string length,
  7,776,416 the UTF-8 byte count. Compare the sha, not the length.
- An origin check without a cache-buster reports the previous build. version.json said z673 for
  four minutes after the rollback had landed.
