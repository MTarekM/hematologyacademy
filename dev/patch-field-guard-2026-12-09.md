# The patch field guard, and the MRCP schema maps derived from the served side

9 December 2026. Written after the `ak` question: would a field on an item survive
the MRCP pack path end to end. It does not, and the reason is general, so the guard
below is general too.

## What was measured

The served MRCP part is `c:mrcp-items` -> `0440e45073c921e2.bin`, 940,083 B, 4,059
items, 16 fields each: answer, ask, chapter, difficulty, explanation, id, member,
options, origin, part, source, stem, step, style, system, topic.

**The envelope keeps everything.** I took that part, gave exactly one item an `ak`,
rebuilt the part through the same envelope (gzip mtime 0, fresh 12-byte iv, AES-GCM,
name = md5(ciphertext)[:16]) and decrypted it back: 1 item carries `ak`, every other
field on all 4,059 items is byte-identical to the served bytes, ids and order
preserved. So the part build, the meta row and the decryption lose nothing.

**The transform drops what it does not name.** `dev/mrcp-bank-payload-v1.json` holds
900 items and all 900 are also served items. `option_texts` is on 900 of 900 payload
items and on 0 of 900 served items, because it becomes `options`. `options` in the
payload (a list of `{text, correct, reason}`) is on 900 of 900 in and 0 of 900 out.
`rationale` becomes `explanation` on 900 of 900. So the served schema is a named-field
map, and a field the map does not name is dropped with no error.

Consequence for the twelve: they ship without `ak`, which is the decision of 17:51.
A field the transform drops is worse than a field never offered, because the patch
would look like it carried the reset.

## The maps

`dev/mrcp-schema-map.json` and `dev/mrcp-block-schema-map.json`, both reconstructed
from the served side rather than from a script, because no script that writes
`c:mrcp-items` exists in this repo: `git log --all -S'c:mrcp-items'` returns three
commits and none of them is a builder (a preview fix, `key_spread.py`, and the
superseded-chunk keep), `git ls-files | grep mrcp` returns two files (`dev/mrcp-panel.js`
and the provenance doc), and the provenance doc names no script.

Payload profile, 900 items: id, part, style, system, topic, difficulty, stem, ask,
source, origin copy straight across; `option_texts` -> `options` (828 equal, the other
72 differ only in order); `answer` equal on 828 and moves with the order; `rationale` ->
`explanation` (900). `step` is the constant 'MRCP', `chapter` is the source label
(pastest / onexamination / passmedicine), `member` is the constant 'mrcp', all on 900
of 900.

Block profile, 25 items of `mrcp1_gastro_block3.json` (MRCP1-GASTRO-051..075): the
served part keeps the writer's id namespace, so the join is by id. `key` is a letter
'A'..'E' and served `answer` is a 0-based index, so it is a conversion and not a copy.
Block `options` are `[{label,text,reason}]` and served `options` are the text strings,
so the per-option reason is dropped. `exam` 'MRCP Part 1' becomes `step` 'MRCP'.
`branch` 'Gastroenterology and hepatology' against served `system` 'Gastroenterology'
needs a rename table. Six fields the served schema does not name at all: `evidence`,
`status`, `reviewer`, and the three that map by renaming. `evidence` is the writer's
verification trail, the url it opened, the located statement and whether the statement
was found in the opened text. Losing it means the only record that the citation was
checked is gone. `status` and `reviewer` going means an unreviewed item is
indistinguishable from a reviewed one.

## The guard

`dev/patch_field_guard.py --input FILE --map FILE [--label TEXT]`. It reads every item
in the patch, prints coverage (items read, distinct fields, how many the map names, how
many it does not, map entries the input never uses, and for each field the map drops by
decision, how many items carry it), and refuses the pack on any field the map does not
name, printing the field, the count and the map it checked against. Empty population is
a refusal, not a pass.

Five runs, all on 9 December:

| run | input | map | result |
|---|---|---|---|
| 1 | the 900-item payload the map was derived from | payload map | PASS, 14 of 14 fields named, exit 0 |
| 2 | the same payload with `ak` on 1 item | payload map | REFUSED, `ak` carried by 1 of 900, exit 1 |
| 3 | `mrcp1_gastro_block3.json` | payload map | REFUSED, 6 fields unnamed, exit 1 |
| 4 | `mrcp1_gastro_block3.json` | block map | PASS, 12 of 12 named, 3 dropped by decision, exit 0 |
| 5 | the block with `ak` on 1 item | block map | REFUSED, `ak` carried by 1 of 25, exit 1 |

Run 3 is the one that matters for the merge: a patch built from the writer's chapter
blocks carries six fields the payload map does not name, so the merge cannot pack
until each one has a home or a decision.

## Two findings that came out of the same measurement

**The served bank already carries an options reorder on exactly 72 items.** The payload
and the served bank disagree on `options` and `answer` for 72 of the 900, and all 72
are permutations: the same texts in a different order, with the correct TEXT identical
before and after on 72 of 72. 72 is the size of the 8 December staged diff (72 items,
106 field changes, computed by diffing the 12:01 payload against the 14:22 rebuild), so
before that diff is applied to a served bank someone has to establish whether it is
already in it. Applying a diff that is already carried is the cheap way to undo the
`held` decision, because the packer strips `held` and the ids would look changed.

**The `c:mrcp-items` meta row cannot verify its own part.** The row's `h` is
`390b949f8bce854b...`, which is not sha256 of the ciphertext (`0440e45073c921e2...`,
which is also the part name), not sha256 of the gzip bytes (`0cf84446...`) and not
sha256 of the JSON (`b6fd2c09...`). `c:ug-items` behaves: its row's `h` equals sha256 of
its ciphertext, which is how the ug strip was verified. So for this part, count in the
decrypted bytes and treat the row as unverified.

## What rebuilding the transform would cost

The map is derived and gated, which was the hard half. What is left is a packer that
takes the payload plus the chapter blocks to the served schema, reusing the envelope
code already proven in `dev/ug_strip_objective.py` and `dev/ug_delta.py`, and a
whole-bank re-derivation compared field by field against the served bytes. The
re-derivation cannot be done from this box for the whole bank: the block files here are
endo 1-14, gastro 1-4 and pharm 4, which is the 550 items the provenance doc calls the
MRCP 550, against 3,159 served academy items. The other 2,609 need eleven more chapter
block sets from the writer. So the cost is one day of writing and one census, gated by
eleven files that are not here.
