# The MRCP transform, derived from the served side, and how far it reproduces the bank

9 December 2026. Main's order: rebuild the transform against the 550 items the blocks
cover, and prove it faithful the only way that counts, by reproducing the served
`c:mrcp-items` field for field, before any field is added to it.

## The transform, derived

Nine of the sixteen served fields are constant or mechanical, and they reproduce on
every item tested:

| served field | rule |
|---|---|
| step | the constant `MRCP`, from `exam` `MRCP Part 1` |
| style | the constant `academy` (the payload carries null) |
| chapter | the constant `academy` (one payload carries the empty string) |
| member | the constant `mrcp` |
| part | `int(part)`: the payload carries the string `"1"`, the served item the integer `1` |
| origin | copied |
| topic, difficulty | copied, null on both sides |
| system | a three-entry rename table, measured on all 549 ids |

The `system` table, measured rather than guessed: `Endocrinology, diabetes and metabolic
medicine` becomes `Endocrinology` on 349 ids, `Clinical pharmacology and therapeutics`
becomes `Clinical pharmacology` on 100, and `Gastroenterology and hepatology` becomes
`Gastroenterology` on 100. That is the whole of it: the served bank carries short system
names and the payload carries the full specialty names.

The remaining fields copy across with two renames already established: `option_texts`
to `options`, `rationale` to `explanation`, `answer` copied, `key` (a letter) to `answer`
(an index) when the input is a writer block rather than a payload.

## How far it reproduces the served bank

| input | ids | reproduced on all 15 fields | share |
|---|---|---|---|
| `mrcp1-bank-payload-v2-20261208.json`, 12:01 on 8 Dec | 550 | 491 | 89.3% |
| `mrcp1-bank-payload-20261208-549.json`, 14:17 on 8 Dec | 549 | 476 | 86.7% |

Field by field, 12:01 payload: stem 538/550, ask 539/550, options 496/550, answer
514/550, explanation 534/550, source 544/550, and the nine mechanical fields 550/550.

## The residual is not a transform error, and it is not a later edit either

I assumed at first that the residual ids were items the writer had edited after the
payload was built. That is false, and the check that shows it is worth keeping: for
every residual id, the writer's block file **agrees with the payload** on the fields in
question, while the served item differs from both. 1 of 59 fits the later-edit story;
58 do not.

So the served bank cannot be reproduced from any payload on this box, and the missing
piece is the source the z174 import actually read. The served part name has not changed
since that import: `0440e45073c921e2.bin` first appears at `068fa94` (z174, 02:42 on
9 Dec, "MRCP Part 1 import, 2,008 academy items across six systems") and every later
commit that touches `meta.json` leaves the row alone. One write, at 02:42, from a source
that is not here.

`MRCP1-ENDO-177`, the one item main reserved for a decision, is in this class: its served
explanation is neither the 12:01 nor the 14:17 text, and its served options match neither
file. Its origin is the unnamed source, not the staged diff.

## The 107 option reorders, which nothing we have explains

Two sets of items have their options in an order that matches no artifact on this box,
with the correct option text identical and the answer index moved with it:

- 72 of the 900 imported items (`pst-`, `onex-`, `pm-`), against the 7 Dec payload and
  the 7 Dec mapped output;
- 35 of the writer's 550, against the 8 Dec payload and against the writer's own blocks.

107 in total, in a bank of 1,449. What the bytes establish:

- the order matches no local file: not the payload, not the mapped output, not the block;
- it is not a rotation of the payload order (7 of 107);
- it is not a seeded ordering by djb2 or md5 over `id+text`, over `text`, or over position
  (0 to 2 of 107 reproduced by each);
- the payloads are perfectly balanced at 180 answers per position across the 900, and the
  served bank is not: 182, 181, 163, 182, 192. So whatever reordered them did not do it
  to balance the keys, it broke an exact balance.

The house does run passes of this shape: `35ce36e` (z89) swapped options in place on 388
Step 2 CK and Step 3 items with the answer index following the correct text, and
`e8dde60` permuted the ugA answer index on 246 items seeded per item id. Neither names
MRCP, and the z174 import commit says nothing about a permutation.

So the honest answer to "what wrote those options" is that it is unnamed. It wrote at
02:42 with the import, it touched 107 items across both halves of the bank, and no
student is harmed because the correct text never moved. That is the same class of hole
as the eleven answer changes: a change to the served bank that can only be bracketed
between captures.

One thing that would close it without guessing: the writer's own blocks disagree with
the served order on 35 of its own items, so if the writer ran a permutation pass before
the import it will know, and that is a question for the writer rather than for the bytes.
