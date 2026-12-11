# The answer-key labels: what was stripped, what was left, and the rule (2026-12-10)

## The rule, because the next person will ask

A verdict word that **leads a segment** is a label and goes. A family word **inside prose stays**.

A label is a family word in label shape at the start of a note or of a `:`/`;`/`.`-separated
segment of the distractors string:

- `Holds:`, `Fails:`, `Correct.`, `Incorrect:`, `Answer:`, `Keyed:`, `Verdict:`, `Distractor:`
  (family word followed by punctuation), and
- `Fails because` (a phrase that is never prose at a segment start), and
- a bare `Holds` or `Fails` that is a whole segment.

Prose is everything else, even when it starts with a word on the list:

- `Right axis deviation from a left posterior fascicular block, and the R wave in V1 ...`
- `Correct the sodium to 140 mmol/L within 6 hours to prevent another seizure:`
- `true convulsion with hypoxia`
- `the sinus node fails and the P waves vanish`
- `This is pericarditis four days after an infarct ...`

`Note` and `This is` are never stripped.

The lesson of the night: a count taken over "does this text contain a verdict word" is not a
count of labels. The same family words are ordinary English. Measure the shape, not the word.

## What the served bytes held, measured before the strip

| surface | rows | rows with option_notes | rows whose distractors carried a label |
|---|---|---|---|
| step1-e3c478e9.js | 3,838 | 3,109 (5 notes each) | 3,109 (the same five notes concatenated, `A: Holds: ... B: Fails because ...`) |
| c:ug-items (Step 2 CK 2,686 + Step 3 1,702) | 4,388 | 83, all Step 3 | 83 |
| c:mrcp-items | 4,057 | 0 | 0 |

On the step1 bank the `Holds:` note index equalled the answer index on **3,109 of 3,109** items.
On the 83 Step 3 rows it equalled the answer index on **83 of 83**. That is the leak: the label is
the answer key, and the payload is public.

The renderer reads `option_notes` nowhere (0 occurrences in App-108b08ab.js). It does draw
`distractors`, after the answer, in the `qb-distractors` panel under "Why the others fail:".

## What was published

| file | change | bytes | sha256 |
|---|---|---|---|
| step1-85a5f89d.js | `distractors` removed on 3,109 items; 15,545 notes relabelled | 11,120,690 | 2ea752effdd54975... |
| c:ug part 5607b2e3efbc205c.bin | 83 Step 3 rows relabelled in the notes and in their own distractors text; three production-note fields dropped | 2,461,999 | (see meta.json `h`) |

Gates: id order and item count unchanged, five notes on every item that had them, none empty,
none leading a verdict word, no field changed other than the named ones, byte-identical JSON round
trip before the edit, and a proof re-read from the written files (`dev/proof_key_labels.py`).
The step1 chunk also loads under node with 3,838 items, 0 carrying `distractors`, and 0 literal
`Holds:` or `Fails because`.

The qb-distractors panel is still populated on all 4,388 c:ug rows (shortest text 141 chars).
The field was kept there because on 4,305 of those rows it is the only per-option reasoning served.

## The 29 rows left alone, and why

29 rows lead a distractors segment with a family word that is prose, not a label: 22 in Step 2 CK,
7 in Step 3. They are listed with their leading text in `dev/prose-lead-rows-2026-12-10.json` so a
human can read them once rather than a script rewriting them forever.

## Production notes out of served fields

`extraction_note` from S3-03-204, `patch_note` from S3-03-208 and S3-03-211, texts recorded in
`dev/step3-production-notes-2026-12-10.json`.

## Still owed

The strip at publish cleans tonight's bytes. Every writer file that lands with the label puts it
back, so the payload builder gets the same cleaner on the way out (`dev/patch_app_note_guard.py`),
and the gate owner carries the build-side rule.
