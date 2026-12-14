# z483: what the build actually carries, and a correction to its commit message

The commit message for b822692 says "report table at 525 entries". That is wrong: it was the template
sentence from the publish tool, and the table this build serves has **1,755 keys**. This file is the
correction, written after reading the served bytes rather than the file that was written.

## The served figure, stated as one line

1,755 report keys are served: **649 ash + 298 bca + 430 bly + 251 bmy + 127 preserved deck/a6/name**.
The consolidated holds 1,744 entries, and they account as 1,628 served + 115 held back for want of an app
key + 1 dropped as identifiers_present. Nothing else was added, removed or reordered.

## What is served, read from the served chunk

| family | keys | what it is |
| --- | --- | --- |
| `ash:<id>:<qn>` | 649 | ASH Image Bank reports, keyed exactly as the pool builds its rk |
| `bca:<plate>:<row_key>` | 298 | Blood Cells Atlas, every row of the pool |
| `bly:<plate>:<row_key>` | 430 | Bain lymphoid, every row of the pool |
| `bmy:<plate>:<row_key>` | 251 | Bain myeloid, every row of the pool |
| deck / a6 / name keys | 127 | the reports the cards already used, preserved byte for byte |
| **total** | **1,755** | |

The chunk is `assets/app-8aa95b89ffcb5f1b.js`, 11,081,055 B, sha256 `8aa95b89...`, served as z483 with
entry `assets/entry-40b21eaa9d156373.js`.

## What was dropped, and why

`ash:63773:799914` is in the consolidated payload and is **not** served. It is a radiology workstation
capture whose rendered machine text carries a patient name, two identification numbers and acquisition
dates. `image-key-controls.json` classes it `identifiers_present`, and a report about that frame would
carry the frame's key even if the prose were clean, so the entry is dropped rather than rewritten.
The other three controlled keys are served and recorded: `ash:61050:799857` (institution label),
`ash:17944:799382` and `ash:63250:799356` (published clinical figures showing a face).

## What was held back

115 consolidated entries are keyed `morph/deck:N`, `morph/deck2:N` and `morph/questions:N` with
`app_key: null`. No card can look those keys up, so serving them would add unreachable text and inflate
the count a student's page actually carries. They wait for the lane to supply the app key.

## What was preserved

The consolidated does not cover the 127 keys the cards use today (66 `a6<digits>` deck plates, 59 name
keys such as `deck1000` and `sickle`, and `dohle#3`/`dohle#4`). Dropping them to add unreachable deck
entries would have taken live reports off the page, so they are carried through unchanged.

## Pool membership, measured

For the three atlas pools the table keys and the pool rows agree exactly: 298 of 298, 430 of 430 and 251
of 251, with zero unmatched in either direction, comparing the pool's `(plate, row_key)` pairs. The 649
`ash:` keys use the pool's own rk shape, `ash:${o.id}:${o.qn}`, but the ash pool is built at runtime from
`window.__D`, so its rows cannot be compared from the served text and that half is **unverified** here.

## Reproduce

```
python3 _dev/fold_morph_reports.py \
  --consolidated /downloads/morphology-reports-consolidated-f7246932.json \
  --base assets/app-3807fbcad03bedbb.js --out /tmp/app-z483.js
python3 _dev/image_key_gate.py /tmp/app-z483.js
python3 _dev/pool_membership2.py
```
The fold tool prints the dropped key, the held-back count, the preserved count and the containment check
(putting the old table body back reproduces the base chunk byte for byte).
