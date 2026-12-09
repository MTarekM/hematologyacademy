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
