# gate-fixtures/lettered-run

Drop-in directory for `_dev/gate-fixtures/lettered-run/`. Three data files, one runner, one expected verdict.

| file | what it is |
|---|---|
| `clean-50-step1.json` | 50 real served Step 1 rows, unmodified, from step1-9f3d7d37fdf35cb1.js rows 0-49 |
| `planted-50-step1.json` | the same 50, with the note at option A deleted from s1-legacy-0031's lettered distractors string and nothing else changed |
| `expected.json` | the shas of both, the expected verdict for each, and why both directions are required |
| `run.sh` | the runner: `run.sh <gate.py> <fetch-receipt.json>`, exit 0 when the reader behaves, 1 when it does not |

Expected: clean reads 50 and fails 0; planted reads 50 and fails 1 on s1-legacy-0031 option A.

## Why this exists

The marker reader behind NOTE AT EVERY WRONG OPTION decides which distractors strings are lettered containers. On 2026-12-21 it was wrong twice in one hour, and this pair caught both:

1. Replacing the free scan with `split_notes()` alone made every Step 2 CK row look lettered, because `split_notes` accepts a marker after any whitespace - it found "vitamin A:" in "treated with supportive care and vitamin A:" and failed 749 of 749 rows in a quarter.
2. Requiring the string to BEGIN with an A marker fixed Step 2 CK and let the planted row retire by form, because a container whose first note is deleted begins at B and `split_notes` cannot read a container that does not start at A.

The rule that survives both: **a single stray "vitamin A:" is not a container, while a container that lost its first note still is.** That is what `lettered_run()` implements, and what this fixture protects.
