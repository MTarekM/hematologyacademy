# Id spelling, and what the published-vs-bank census found on 9 December 2026

Recorded so the next person does not read a spelling difference as a merge fault, and does not
re-merge text that is older than what is served.

## The rule for id spelling

Where an artefact and the served bank disagree on how an id is spelled, the served side wins.
The served string is what a student's progress and a shared link resolve against, so it is what
the id means. An artefact gets re-keyed to it, never the other way round.

Live case: `s1-rep-01` through `s1-rep-36` is the served spelling. One artefact,
`usmle-step1-reproductive-v1-before-drop-2026-12-09.json`, spells 30 of them with zero padding
(`s1-rep-007`). Both spellings name the same items; the padded one appears in no other file.

Hazard, worth knowing before writing another comparison: an exact-string join between an
artefact and the bank counts those 30 as missing forever. That is how it surfaced, as a
plumbing fault of 30 ids, and it took a person reading the ids to see it was not one. Any
census that joins on the id string should normalise the padding, or state which spelling it
compares on.

The re-keyed copy is `usmle-step1-reproductive-v1-2026-12-09-rekeyed.json`; the original file
is untouched at 110,873 bytes. The bank was not touched.

## The same artefact carries older text than what is served

"before-drop" means the text is the state before a later drop, so it is not a merge input for
content either. After re-keying, 14 of its 30 items differ from the served bank in 15 fields:
`stem` on s1-rep-12, 13, 23 and 31; `options` on s1-rep-17; `explanation` on s1-rep-27 through
s1-rep-36 (s1-rep-31 differs in both stem and explanation). Merging this file's text would
regress all 15 fields to the older wording. It was used only to prove those 30 ids exist.

## The census on 9 December 2026

Run against `step1-merged-bank-v14.json` (3,926 items) and every artefact in /downloads written
that day (610 files harvested):

| measure | count |
| --- | --- |
| distinct s1 ids published across the day's artefacts | 3,736 |
| of those, present in the bank | 3,592 |
| not in the bank | 144 |
| of the 144, retired on purpose in 4bb3b79 (in drops-114.txt) | 114 |
| of the 144, the padded `s1-rep-0NN` spelling above | 30 |

So the plumbing fault was 108 ids, all published with a sha and in no merge input, all merged
in 336eb04: 83 `s1-pat-1256` .. `s1-pat-1339` (s1-pat-items-r1-2026-12-09-0d5b5317.json),
23 `s1-imm-c1179` .. `s1-imm-c1202` (usmle-step1-immunology-v1-2026-12-09-patch9.json), and
`s1-legacy-0335` with `s1-legacy-0336`
(usmle-step1-legacy-items-450-2026-12-09-voice-v2.json).

Scope of that statement: it covers one day's artefacts, 9 December 2026. No census run has yet
reported an id that exists in no artefact at all. The last writing gap on record was
`s1-legacy-0335` and `s1-legacy-0336`, the two cytokines missing from every artefact of the
450-item legacy set, which was found by comparing the served set against the 450-item list
rather than by this census. Both are merged now, so that gap is closed.

## The usmle1 station's pool line, now derived at pack time

The station definition in the App bundle carried three hand-typed numbers:
`mock:{count:150,minutes:225}` and `Pool: the undergraduate items already in the bank, 450 of
them.` All three were sized when the undergraduate set was 450 items. The station picks
`e.sec===`ug``, the packer writes `"sec":"ug"` on every packed item, so the set the station
actually draws from is the whole packed bank: 3,926 items on bank v14, not 450 and not the 336
`s1-legacy-*` rows or the 3,651 `sec`-field count in the bank file. A student entering the
station sees the packed bank, so that is the number the sentence has to state.

`dev/patch_app.py` now derives all three from the packed chunk, beside the footer build label:
pool = the chunk's items with `sec` ug, mock.count = a third of the pool capped at 160,
mock.minutes = 90 seconds a question rounded up to the minute. The cap and the 90 seconds are
read from the bundle's own prose, so if that prose changes the derivation follows it instead of
drifting. On bank v14 that is 3,926, 160 and 240, and the sentence "a third of the pool capped
at 160, at 90 seconds a question" stays true. Below 480 items the cap stops binding and the
numbers fall with the pool.

The script refuses rather than guesses: it stops if the pool is empty, if the station needle is
not exactly one match, if the bundle states more than one cap/second rule, or if the rewritten
bytes do not carry the new text exactly once.

## The post-push readback now gates the two numbers a student reads

`dev/served_readback.py` used to stop at the files index.html references by name. The App chunk
is imported from the entry, so the footer build label and the station's pool sentence were never
read back from the site, only from a local build. Both are build-time values, so both were
assumed rather than checked.

It now resolves the App chunk the served entry imports and checks:

- the footer build label names the build `version.json` names;
- the usmle1 pool sentence equals the number of items the served data chunk actually holds;
- `mock.count` is a third of that count capped at 160 and `mock.minutes` is 90 seconds a
  question rounded up, both read from the rule the bundle itself states.

It prints `RESULT: PASS` or `RESULT: FAIL` and exits 1 on any disagreement. Run against the site
on 9 December 2026, before the fix ships, it fails the station check as it should: the served
build z206 says 450 of them while the served chunk holds 3,630 items, and carries 150 questions
in 225 minutes where the stated rule gives 160 in 240. That is the defect, measured from the
site rather than argued from the code.

## What the drug-name screen found across the bank on 9 December 2026

Run over all 3,838 bank items, option text, explanation and stem, for paracetamol, salbutamol,
adrenaline, noradrenaline, hydroxycarbamide, rifampicin and cyclosporin, counting only hits
outside a quoted span.

| term | bare hits |
| --- | --- |
| paracetamol, salbutamol, adrenaline, noradrenaline, rifampicin | 0 |
| cyclosporin | 0 real: the 2 hits are the substring inside "cyclosporine", the correct US spelling |
| hydroxycarbamide | 1, in `s1-legacy-0178`, which reads "hydroxyurea (hydroxycarbamide)" |

So the conversion ran in the right direction. The one remaining British form is a parenthetical
gloss beside the US name, and it is the only one.

The direction question came from `s1-legacy-0171`, retired in this same commit. The served z206
build has "give paracetamol"; the bank's later copy has "give acetaminophen". The pass ran
forward and the served build predates it. An earlier report of mine described that comparison
backwards.

## Two process points, recorded so they are not relearned

1. A retirement list is a claim about content, so it is checked against content, always. The 122
   list was applied on id existence alone and two of its ids had moved since the build the list
   was measured against. The 88 list was checked on stem, options, answer and explanation
   against the served chunk before anything was removed, and all 88 came out identical.
2. A patch script's needle has to be correct against the file that ships. `dev/patch_app.py`'s
   PkQ needle expected the `it`-variable mapper and the committed bundle carries the
   `e`-variable one, so the assertion had never guarded a deploy. It now asserts the exact
   patched text when it is present, applies it when it is absent, and refuses on any other
   shape. `source` is rendered: the served item mapper carries `source:e.source` and the card
   prints it under `qb-source` as "Source: ...", so the citation does reach the student.
