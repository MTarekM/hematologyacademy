# The ACE render key: a real 54, about a list the app never renders

2026-12-16. Recorded because the publish it almost caused was a chunk, an entry, an index, a
manifest and a label move, and because the thing that stopped it is reusable.

## What was claimed

A live render bug: the app chunk carries `__A26R`, 663 items in 38 groups, `n` restarts at 1 inside
every group, the list renders grouped by topic and a topic spans many groups, the React key is
`ace-${r.n}`, and 5 topics hold a duplicate key with 54 items sharing one. Measured on
`app-712e3b3fc3.js`.

## What is true

- **The served chunk is `app-f4a1658d85.js`, not `app-712e3b3fc3.js`.** The second is the base the
  served chunk was spliced from. Both carry the same single `ace-${r.n}` line, so the line is the
  same line; the number that describes the estate is the one measured on what the origin serves.
- **The line renders 62 items, not 663.** `ace-${r.n}` appears exactly once in 13,507,085 bytes,
  inside the component that flattens `window.__D["data/aceblueprint".."aceblueprint5"]` and groups
  those by topic. Unpacking the `s` pack (4 parts, 32,230,169 B of plaintext, every part checked
  against its meta `h`) gives those five arrays: **62 items across 15 topics**. Run the shipped key
  rule over them, grouped the way that component groups them: **0 topic lists with a duplicate key,
  0 redundant occurrences.**
- **`__A26R` never reaches that render.** Its 38 usages are all `questions:(__A26R["<session>"]||[])`,
  which build the ASH session objects, and those render one session at a time keyed by `x.n`. Inside
  every one of the 38 groups `n` is unique - each group runs 1..k - so that render has no duplicate
  keys either.
- **The 5 and the 54 are correct about the data and wrong about the app.** Flatten `__A26R` and group
  it by topic and the numbers reproduce exactly (Introduction 44 items, 38 redundant, `n`=1 twenty
  times). No render in the served chunk performs that grouping.

## How it was caught

By unpacking the artefact instead of reasoning about it: decrypt the pack, concatenate the parts of
one key, gunzip once, find the five arrays the render names, and count what the render actually
reads. This is the same move that verified the 71 lecture parts an hour earlier, and the second time
in one night that unpacking the real bytes settled a question a summary could not.

## The rule this leaves

A collision count is a statement about the app only if it is computed on the list the app renders.
Before a duplicate-key count becomes a defect, name the component and the data path that feeds it.
And measure the chunk the origin serves, not the base it was cut from - a base can carry the same
line and still not be the artefact under discussion.

## What happened to the patch

The chunk patch was held: `s.map(r=>jsx(_e,{q:r},`ace-${r.n}`))` becomes
`s.map((r,i)=>jsx(_e,{q:r},`ace-${r.n}-${i}`))`, a 32-to-41 byte span that makes the key unique by
construction. It fixes nothing live, so it does not justify a chunk sha of its own. It rides the next
publish that cuts the app chunk for another reason, and its commit says it is hardening rather than a
fix, so no one later reads it as evidence that there was a defect.

`_dev/check_ace_keys.mjs` is kept: it reads the items out of any chunk, reports both key rules, and
fails if two items in one rendered list share a key or if the item count moves.
