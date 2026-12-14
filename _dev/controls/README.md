# Assembler controls that carry their own fixture

`_dev/build_step1_chunk.py` refuses five ways. Two of the five controls shipped with it
(`ctl-rot`, `ctl-noreason`) pointed at a 450-row chapter file in `/downloads`, so on a box
without that file they refused on a missing input instead of reaching the branch they were
built for. A control that can silently become un-runnable because a file moved will one day
be reported as passing when it never executed.

These two controls carry a three-row chapter file of real served ids, checked in here, with
its sha256 pinned in each manifest. The branch is reachable on any box with the repo and
nothing else.

| file | sha256 |
| --- | --- |
| `step1-ctl-chapter-3rows.json` | `91074c048eaa45518d70aea1ec0bfde8f1c3abdd50b8b7d9a2156f7aed9238b4` |
| `ctl-rot.json` | `84afa26243740b68d71d41096348ba1acb47fa6239115b4cad30fa5bd9525e77` |
| `ctl-noreason.json` | `49893bcd463661189f367c0aa6266e7b70c61329005508792e051130ebab382b` |

The chapter file holds three ids that the served chunk carries: `s1-legacy-0031`,
`s1-legacy-0032`, `s1-legacy-0041`.

## Running them, from the repo root

    python3 _dev/build_step1_chunk.py --manifest _dev/controls/ctl-rot.json --write
    # exit 1, "excluded ids absent from ctl, so the exclusion has rotted: ['s1-legacy-9999']"

    python3 _dev/build_step1_chunk.py --manifest _dev/controls/ctl-noreason.json --write
    # exit 1, "ctl excludes 1 id(s) with no reason in exclude_reasons: ['s1-legacy-0031']"

Neither writes a file. Check the repo root file count before and after; a refusal that leaves
a partial write is worse than no refusal.

## They rot on purpose when the chunk moves

Each manifest records the served chunk it was cut against: `step1-5ed1cb42c3d6dad7.js`,
sha256 `5ed1cb42c3d6dad7fd87f5811bff3b0788b3a5faed30bf3037a6176988ad2923`, and the served
registry `registry-051014f4.js`. When the served chunk moves, both controls refuse on the base
check instead of reaching their branches. That refusal is the control working, not a fault:
re-record the base with `--set-base` and run again. Do not edit the base by hand.

The registry pin in these manifests is the stale one index.html serves today. A Step 1 publish
that regenerates the registry will move it, and these two manifests move with it.
