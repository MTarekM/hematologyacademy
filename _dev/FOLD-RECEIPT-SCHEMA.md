# Fold receipt schema: guards and a gate are two different words

A GUARD is a structural check: the fold applied exactly what the payload said and nothing else moved.
A GATE is a content instrument with its own sha, record, exit code and verdict, run over rows.
A receipt says which one ran, by name. Using "gate" for a guard is how a byte-level pass was read as a
content verdict on 17 December, and it is the same fault as reading FOLDED-EXACT as approval.

The structural checks live under `guards`, and every receipt carries them:

    "guards": {
      "before_values_held": "PASS",
      "reversal_reproduces_served_chunk": "PASS",
      "row_count_and_id_order_unchanged": "PASS",
      "read_back_from_built_chunk": true
    }

Nothing in `guards` is a statement about content quality, and a receipt whose guards all pass may carry a
failing gate below it.

Written 17 December 2026, after the deploy lane was asked whether a fold records the gate verdict for
its payload. It does - sometimes, in three different key names, as free prose, and nothing has ever read
the set back as a series. This makes the verdict a fixed object so that it can be counted.


The content verdict lives under `gate`, when one ran, with these keys and no others:

    "gate": {
      "name":        "n149",                     // the instrument, as the lane names it
      "sha256":      "5623b591...",              // full 64 characters, the gate's own hash
      "record":      "v190 a5423068",            // the record revision the run used
      "exit_code":   0,
      "verdict":     "PASSED ON FORM",           // the gate's own words, verbatim, never paraphrased
      "fail_rows":   0,
      "not_claimed": "any comparison against the served bank - --served was not named",
      "ran_on":      "payload | folded rows | served rows | none"
    }

When no gate ran on the folded rows, the receipt carries the same object with `ran_on: "none"` and the
sentence that must appear in prose as well:

    "quality not established by a gate on the folded rows"

That sentence exists because `FOLDED-EXACT` was true about bytes and was read as approval. On 17 December
seven rows the pipeline lane had folded failed n149 when re-gated, while the same rows as served passed,
because another lane had repaired them afterwards; nothing in the fold record said so.

## What the historical receipts hold, as of 17 December 2026

Eleven receipts exist, z902 to z912. Five folds before them (z897 to z901) have no receipt at all.
Of the eleven: four carry a verdict of some kind (z905, z906, z907 as prose under `gate_record`; z911 as
a `gate_verdict` object), two record the gate's identity and not its verdict (z909, z910), one says no
gate ran (z912), and four say nothing about a gate (z902, z903, z904, z908). Of the four verdicts, none
is CLEAN: a gate fault outstanding, exit 1 with two pre-existing fail rows, three fail rows remaining
after the fold, and PASSED ON FORM. Two further verdicts live outside the receipts, in
`FOLD-RECORD-25row-anchor-repair-2026-12-17.md` (NOT CLEAN - 7 fail rows) and
`FOLD-RECORD-s1-rheum-04-2026-12-17.md` (PARTIAL, 0 fail rows).

Read that way, the history says every fold that recorded a quality verdict recorded a qualified one, and
the folds that recorded nothing are indistinguishable from the ones that were clean.
