# Payload receipt ledger

Two states per payload, each naming WHO recorded it and WHEN. RECEIVED means a file with that sha is
in the handover directory. FOLDED means a read-back from the built chunk finds every one of its ids.
A publish refuses when a payload another lane recorded as gated is in neither state.

| payload sha | what | gated by | received | folded |
|---|---|---|---|---|
| 7463170f | s2ck-msk-4008/4009/4010 | writer lane, 19 Dec 10:50 | NEVER - stopped with main, never reached this directory | never |
| ba9fdf3e | s2ck-msk-4008/4009/4010, re-headed for z946 | writer lane, 19 Dec (re-gated) | main, 19 Dec 11:02; file /downloads/s2ck-msk-4008-4010-rows-v205-z946-2026-12-19-6d00be8a.json, 14,544 B, sha256 verified ba9fdf3e | FOLDED 19 Dec 11:02 by the deploy lane into s2data-e13dc97e348d2b9a.js |

## ba9fdf3e, checked on arrival 19 Dec 11:02 (deploy lane)

  bytes 14,544, sha256 ba9fdf3e (matches the sha it was announced with)
  rows 3: s2ck-msk-4008, s2ck-msk-4009, s2ck-msk-4010, chapter Musculoskeletal, step 2CK, 23 fields
  each row carries option_notes as a five-entry list
  header names served_file s2data-1dd61ca4ebfab210.js, served_sha256 1dd61ca4..., served_bytes
  8,073,387, served_rows 2,977, base_build z946, store 112295a9 - which is the chunk in force
  row shas as held: 4008 0aa157822ae9, 4009 bd627043d33d, 4010 e716374e9954
  the served chunk does not contain any of the three ids: 72 msk rows, ids s2ck-msk-1..72

EXPECTED AFTER THE FOLD: the built chunk reads Musculoskeletal 75 and the three ids are present. The
SERVED chunk will still read 72, because nothing may be pushed - the fold is local until a word comes.

## 7463170f

Superseded and must never be folded, even if it turns up. It is kept as the record of a payload that
was gated and never delivered.

## FOLDED, 19 Dec 11:02, deploy lane

  built chunk  s2data-e13dc97e348d2b9a.js, 8,085,984 B, sha256 e13dc97e348d2b9a...
  base         s2data-1dd61ca4ebfab210.js, 2,977 rows, Musculoskeletal 72
  built        2,980 rows, Musculoskeletal 75
  the three ids present: s2ck-msk-4008, -4009, -4010
  every base row preserved in its original order, the three appended at the end
  index.html NOT re-pointed: the chunk sits in the tree unreferenced, so nothing is served from it

TWO THINGS THIS BUILD NEEDS BEFORE IT CAN PUBLISH, both of which the fold deliberately did not touch:
  1. THE PACK IS NOT REPACKED. c:ug-items still holds 4,902 rows and does not contain the three, so
     the plaintext half now holds three rows the encrypted half lacks. That is the exact divergence
     todo 01M9QY13JC8EH463BXNTSXVN3R exists to end, so the pack must be rebuilt with these rows in
     the same build - not the old behaviour of writing only the plaintext.
  2. THE BANK BLOCK IS STALE. It still reads rows 2977 in front of a 2,980-row array. The writer
     refuses to regenerate it while the chunk holds ids the pack does not, which is correct: the
     block and the pack have to move together.

## THE ONE-PASS BUILD, 19 Dec 11:02, deploy lane

FOLDED, PACKED and BLOCKED now carry ONE build identity, which is the artefact-identity todo closing
in miniature - the plaintext half, the encrypted half and the annotation that names them both were
written from the same fold and agree:

  chunk   s2data-87e22ed3eecbb0b7.js   8,085,984 B   2,980 rows   Musculoskeletal 75
  pack    ad780091e88b26c3.bin         2,962,130 B   4,905 rows   (2,980 s2ck- + 1,925 S3-)
  block   {"bank":"c:ug-items","half":"plaintext","rows":2980,"id_prefix":"s2ck-",
           "sibling":{"key":"c:ug-items","bin":"ad780091e88b26c3.bin","rows":1925,
           "rows_total":4905,"id_prefix":"S3-"},"build":"z946"}
  meta    the c:ug-items entry names ad780091e88b26c3.bin with its new iv, sz and h, and carries the
          mirror block whose sibling is s2data-87e22ed3eecbb0b7.js
  store   112295a9, the cut the rows were gated against

CHECKS THAT MAKE IT CONVERGED RATHER THAN MERELY WRITTEN: the block regenerated without refusal,
which it does only when every chunk id is in the pack - and the set comparison says every one of the
2,980 is; the pack decrypts from disk to 4,905 rows with the three present; the chunk reads back from
disk at 2,980 rows with Musculoskeletal 75.

NOT PUBLISHED: index.html still names s2data-1dd61ca4ebfab210.js, so nothing here is served. The
publish step re-points the page, bumps the label and regenerates the block with the new label; until
then the block's "build":"z946" is the label in force, not the label it will ship under.

s2data-e13dc97e348d2b9a.js was the first fold of the same three rows, made before the pack moved. It
was never the pointer in any commit, so it is a dead intermediate and is deleted, on the same rule
that removed 3151af81.

## THE PACKER STRIP, 19 Dec 11:04, deploy lane

fact_source is provenance for the author and must not reach the served form. Step 1 strips it in the
packer on every build - proved by the toolchain lane: the same z946 build rewrote all 5,871 Step 1
rows in one field and Step 1 carried zero fact_source rows before and after. The Step 2 CK writer had
no strip step, so every row a writer added carried the field into the served bank.

NINE ROWS CARRIED IT, BY ID (not by count - a count is what misled main at 11:03, when the six from
the toolchain lane became nine because three MSK rows were authored and folded an hour later):
  s2ck-eth-4001, s2ck-eth-4002, s2ck-eth-4004
  s2ck-en-4005, s2ck-en-4006, s2ck-en-4007
  s2ck-msk-4008, s2ck-msk-4009, s2ck-msk-4010

WHAT A READER WILL FIND IN SERVED BYTES UNTIL A WINDOW, stated here so it is not discovered as a
failure: the served Step 2 CK form carries fact_source on SIX rows - s2ck-eth-4001, -4002, -4004 and
s2ck-en-4005, -4006, -4007. That is provenance rather than an answer, so it is not a leak and not a
correctness fault, but it is a form that is wrong, and it cannot be corrected without a push. The fix
is built and waiting in the tree (s2data-9c9e52d3b93c0b2d.js, 0 fact_source rows). Six is the served
count; the folded build holds zero. Two columns.

THE STRIP IS IN THE PACKER, NOT IN THE ROWS. A hand-strip of nine rows in the served bank is the strip
the next build undoes; the Step 1 evidence is precisely that a strip in the packer survives a rebuild
that rewrote every row. It is applied to both halves - the pack writer and the chunk writer - because
both carried the field.

  chunk  s2data-2408800a4309dd3f.js   8,084,212 B   2,980 rows   Musculoskeletal 75   fact_source 0
  pack   9ef60d5242d726e9.bin         2,961,609 B   4,905 rows   fact_source 0
  block  rows 2980, sibling 9ef60d5242d726e9.bin 1,925 S3- of 4,905 - regenerated without refusal
  rows   2,980 before and after: the strip removes a field, never a row, so the block's row count is
         unchanged and the two builds differ only in the field

Still not published: index.html names s2data-1dd61ca4ebfab210.js. s2data-87e22ed3eecbb0b7.js and
ad780091e88b26c3.bin were the pre-strip versions of this same build, never a pointer in any commit,
and are deleted as dead intermediates on the same rule as 3151af81 and e13dc97e.

## THE STRIP'S FIRST TEST: the Infectious Disease block, 19 Dec 11:05

Payload 7a630d3a, 11,526 B, rows s2ck-id-4015, -4016, -4017. Received from main 11:05, folded after the
strip by design: the three rows arrived carrying fact_source on all three, and the fold produced a
build with ZERO fact_source rows without anyone stripping them by hand. That is the pass - a fold that
adds three clean rows, not a count that stayed at nine.

  chunk  s2data-9c9e52d3b93c0b2d.js   8,093,480 B   2,983 rows   Infectious Disease 95, Musculoskeletal 75, fact_source 0
  pack   1b07641c69238f62.bin         2,964,267 B   4,908 rows   fact_source 0
  block  rows 2983, sibling 1b07641c69238f62.bin, 1,925 S3- of 4,908 - regenerated without refusal
  ids    s2ck-id-4015, -4016, -4017 present

Still not published: index.html names s2data-1dd61ca4ebfab210.js. The pre-ID build's chunk and pack
(s2data-2408800a4309dd3f.js, 9ef60d5242d726e9.bin) were never pointers in any commit and are deleted.

TWO COLUMNS, NEVER ONE: the SERVED chunk 1dd61ca4 reads Musculoskeletal 72 and Infectious Disease 92;
the FOLDED build 9c9e52d3 reads 75 and 95. A sentence that mixes them is right about its sum and wrong
about what it summed - which is what happened at 11:03 when 75 was quoted as a served count.

## THE ENDOCRINOLOGY BLOCK, 19 Dec 11:07, deploy lane

Payload fcfb8d84, 8,796 B, s2ck-en-4018 and -4019 (thyroid lymphoma, diagnostic step and treatment
choice, both from NBK544282). Folded on top of the Infectious Disease block; both rows arrived carrying
fact_source and the build came out with zero, again without a hand touching them.

  chunk  s2data-5ba1328fe2005062.js   8,099,566 B   2,985 rows
  pack   280eb5a793468b45.bin         2,966,027 B   4,910 rows
  block  rows 2985, sibling 280eb5a793468b45.bin, 1,925 S3- of 4,910, regenerated without refusal
  chapters by id prefix, FOLDED build: en 65, msk 75, id 95, eth 9 - SERVED chunk 1dd61ca4 reads
           en 63, msk 72, id 92, eth 6. Two columns.

## THE RULE THIS MORNING PRODUCED TWICE, stated once

A note that would change an artefact's identity waits for the next build that touches the artefact, and
the note goes in the ledger meanwhile. Two instances today: the id-series hazard (s2ck-msk-40 beside
s2ck-msk-4008, s2ck-id-40 beside s2ck-id-4015), which belongs in the block but would have moved the
chunk's sha for a documentation sentence; and the writer's block_notes on the re-cut Infectious Disease
payload 601c2b91, recording what the chapter deliberately does not cover. Neither went into an artefact.

SIDE NOTE FROM THE WRITER, recorded here rather than in a payload: the Infectious Disease rows were
re-cut at 601c2b91 with a top-level block_notes field; THE ROWS ARE IDENTICAL to 7a630d3a, which is
already folded and verified, so the re-cut is not to be folded. Its block_notes say what the chapter
deliberately does not cover - s2ck-id-59 is almost certainly the spinal epidural abscess item, so that
one was left alone rather than duplicated.

## CHAPTER COUNTS COME FROM THE chapter FIELD, NEVER FROM AN ID PREFIX

Recorded 19 Dec 11:07 after I made the error myself and it produced a number eight times wrong on the
chapter another lane was about to be sent into. I counted ids starting "s2ck-eth-" - 9 - and reported
Ethics as 9 when the chapter "Ethics and Legal Issues" holds 72 rows, the other 63 carrying different
id prefixes. The same error on Endocrinology: "s2ck-en-" is 65, but 12 rows are prefixed "s2ck-end-"
and are chapter Endocrinology too, so the chapter was 77 and I said 65.

An id prefix is a naming convention a writer chose. The chapter is data, it is on every row, and it is
the only thing a chapter count may read.

THE FOLDED BUILD s2data-5ba1328fe2005062.js, by the chapter field, 2,985 rows, 17 chapters:
  Psychiatry 326, Neurology 302, Gastrointestinal 288, Selected Topics in Emergency Medicine 283,
  Pulmonary 281, Cardiovascular 274, Dermatology 207, Epidemiology 153, Pediatrics 146, Obstetrics 111,
  Gynecology 107, Hematology/Oncology 103, Infectious Disease 95, Renal/Genitourinary 85,
  Endocrinology 77, Musculoskeletal 75, Ethics and Legal Issues 72

SERVED chunk 1dd61ca4, the same field: Ethics and Legal Issues 72, Endocrinology 75.
No second field carries a chapter: tag is question style (Clinical case / Mechanism), sec is usmle2 on
every row, topic is free text and effectively unique per row.

## THE GATE VERSION PER BLOCK, and the record moved mid-morning

Blocks folded before 11:07 were gated by n161 with record v205; blocks after by n162 with record v220.
Both are correct - each was gated under the record in force when it ran - and a reader seeing two gate
versions across one build should not read it as a fault. Blocks either side:
  n161 / v205   MSK 4008-4010 (ba9fdf3e), Infectious Disease 4015-4017 (7a630d3a), Endocrinology
                4018-4019 (fcfb8d84)
  n162 / v220   Ethics 4005 (586edf63) - the first block gated by the new instrument
NOTE ON THE ETHICS PAYLOAD AS IT ARRIVED: its own header still reads gate_band-v7.98n161 with gate
sha 34360f70 and record_version v205, not n162/d42e3ad8/v220 as it was announced. The rows are gated
and folded; the header line is a record defect and is reported rather than reconciled.

## THE ETHICS BLOCK, 19 Dec 11:09

s2ck-eth-4005, chapter Ethics and Legal Issues, page NBK542236 (Duty to Warn). Folded with zero
fact_source rows although the row arrived carrying it - the strip's third catch of the morning.

  chunk  s2data-8c6db2af376b5671.js   8,102,879 B   2,986 rows
  pack   859edc94c561002b.bin         2,967,086 B   4,911 rows
  block  rows 2986, sibling 859edc94c561002b.bin, 1,925 S3- of 4,911
  chapters by the chapter field, FOLDED: Ethics and Legal Issues 73, Endocrinology 77,
          Musculoskeletal 75, Infectious Disease 95
  SERVED 1dd61ca4 for the same: Ethics 72, Endocrinology 75, MSK 72, ID 92

WHY THE TWO THINNEST CHAPTERS CANNOT GROW: the writer swept all 2,451 uncited store pages for the
vocabulary of Ethics - consent, capacity, confidentiality, duty to warn, organ donation, research
ethics, IRB, minors, abuse, reporting, quarantine, allocation, futility, palliative sedation - and
found exactly one page carrying an ethics decision, which is the row just folded. Endocrinology gave
the same answer earlier: every usable endocrine page is already cited. So Ethics 72 and Endocrinology
75 are thin because the store has nothing to write them from, not because nobody wrote them, and the
next block is Hematology/Oncology (103) instead.

## s2ck-en-4011 - folded 11:10, n162

GATE VERSION PER BLOCK - the record moved at 11:07 on 19 December: n161 (gate_band-v7.98n161-fact-source-refusal-2026-12-18.py, sha 34360f70, record v205) gated every block folded before 11:07; n162 (gate_band-v7.98n162-separate-labels-2026-12-19.py, sha d42e3ad8, record v220, guard v5.10 c5236579) gated every block folded after. Both are correct; each was gated under the record in force at the time.

| block | gate | record | folded |
|---|---|---|---|
| MSK 4008-4010 | n161 34360f70 | v205 | before 11:07 |
| Infectious Disease 4015-4017 | n161 34360f70 | v205 | before 11:07 |
| Ethics 4005 | n162 d42e3ad8 (header re-cut at 36b9d9c9 from the record's pins; rows byte-identical) | v220 2f4e8685 | before 11:07 |
| Endocrinology 4011 | **n162 d42e3ad8** | **v220 2f4e8685** | 11:10, after 11:07 |
| everything from here | **n163 96c04d3d** | **v221 49f58fd3** | - |

THREE GATES IN ONE MORNING, and that is the record rather than drift: n161 gated MSK and Infectious Disease; n162 gated Ethics and Endocrinology 4011, and was retired when it was found to be wrong about itself; n163 (gate_band-v7.98n163-keynote-counter, sha 96c04d3d, record v221 49f58fd3, guard unchanged at v5.10) gates everything from 11:13. Each block was gated under the record in force at the time.

WHY n162 WAS RETIRED, both causes proved by the toolchain lane: the container check's read count was assigned to READN once per file while _ev_reset() clears READN between items, so at table time the counter did not exist and the check printed its own reading into the summary while the table asked for a counter that had been wiped; and the UNMEASURED branch printed "it fails the run through the declared-check registry" while the list feeding the verdict was computed a few lines above the table that fills it, so the sentence promised a failure the exit ladder had already stopped considering. That is how a run exits 0 with that sentence in its own log. The verdict was wrong in fact, the sentence was wrong in effect, and neither was lying about the other. n163 holds the count outside READN, reads the table's own rows back after it runs, and raises a tally fault that keeps a run off exit 0.

PHRASING FOR THE FOUR FOLDED BLOCKS, now that the verdict is resolved: "gated under n161 or n162, exit 0, content verdict stands; the coverage line on those logs is superseded by the n163 re-read." A row cannot pass or fail on a check that read nothing, so the misreport was a coverage statement and not a content one. No content verdict moves, nothing is re-folded, and the blocks stand as folded with a hole in their logs where a reading should be. The toolchain lane is re-reading Ethics and 4011 under n163; the coverage lines land in this ledger when they come back.

s2ck-en-4011, the row that was gated clean at 10:57 under n161 as payload 9f395706 and never folded. Re-gated under n162, payload c5f648cb, 5,647 B, header now reads n162 / d42e3ad8 / v220 / guard v5.10 c5236579, cut against z946 / s2data-1dd61ca4 8,073,387 B / 2,977 rows, store 112295a9. exit 0, 0 fail rows, 33 of 34 declared checks with input, the absent one guideline overlap.

THE TWO SEPARATED CHECKS ON THIS ROW, read from the row itself rather than from a check log (the payload carries no per-check output, only the header, coverage, new_ids and items): five options, five option_notes, one note per option in option order, and the answer at index 4 carries the "Holds:" label while all four wrong options carry a wrong-option note. So on the container-alignment check and the note-at-every-wrong-option check this row reads clean under n162. What n161 said about it is in the writer's log only: payload 9f395706 never reached this lane, so the lane cannot produce that reading and does not invent it.

ETHICS HEADER CLOSED 11:11 - cause is case 3 and there is no re-fold. Payload built before the record moved, served fields refreshed on the move, instrument fields not. The writer re-cut at 36b9d9c9 with the instrument fields rebuilt from the record's pins, and the rows are byte-identical to what was folded. So the ledger line "payload header says n161 / v205; announced as n162" is closed with its cause and the re-cut sha rather than left open.

VERDICT PHRASING, first set at 11:11 and SUPERSEDED at 11:13 by the resolution below (the n163 re-read replaces "verdict under review"): no block gated under n162 is to be described as verified until the toolchain lane says which of the instrument's two lines is wrong. The writer's re-run prints "UNMEASURED note container alignment ... that is not a zero, and it fails the run through the declared-check registry" and then EXIT 0, NO DECLARED CHECK FAILED, four lines apart. The phrase for this ledger is now "gated under n162, exit 0, verdict under review". Nothing is re-folded and nothing is un-folded: the rows are gated on content, the defect is a coverage hole rather than a content verdict, and the four blocks stand.

AND THE CORRECTION TO MY OWN LINE ABOVE: what I wrote as "the two separated checks read clean" on s2ck-en-4011 is MY reading of the row - five options, five notes, one per option in order, the answer's note labelled "Holds:" - and not the instrument's verdict. The container half of that split is permanently UNMEASURED on a distractor-only payload because such a payload carries no counter, and Step 2 CK payloads are distractor-only. So the honest line is: the row's notes are aligned and complete to my reading, and the container check is blind on this payload shape rather than passed.

n161-ON-ETHICS REMAINS OPEN. The Ethics payload 586edf63 carries no per-check output either, so if n162 finds on s2ck-eth-4005 a fail the fold would not have caught, it will come from the writer re-running the row, not from these bytes. A fold does not depend on it: a gate refuses or passes and never rewrites, so the rows are identical under either instrument.

FOLDED at 11:10, commit 1402287: chunk s2data-87f2ccd83235c8c5.js 8,106,730 B 2,987 rows; pack 11039a127d535fdd.bin 2,968,097 B 4,912 rows. s2ck-en-4011 present, fact_source 1 on arrival stripped to 0 in chunk and pack. Endocrinology 78 FOLDED against 75 SERVED. SERVED remains 1dd61ca4, 2,977 rows, index.html unchanged.

## s2ck-he-4001..4003 - folded 11:14, checks array present, header says n162

FOLDED: chunk s2data-29b0244cf8a51cc4.js 8,115,851 B 2,990 rows; pack 11afa46a8d4c2da4.bin 2,970,782 B 4,915 rows. Hematology/Oncology 106 FOLDED against 103 SERVED; 17 distinct chapters. fact_source 3 on arrival, 0 in chunk and pack after the strip. SERVED remains 1dd61ca4, 2,977 rows.

THE CHECKS ARRAY EXISTS, and this is the first payload that carries one. Top level `checks`: source_log gateHE3.log, declared 32, states {PASSED 23, COUNTING/NOT-GATED 1, READ (runs) 1, READ (pairs) 1, READ (option texts) 1, COVERAGE NOT MEASURED 4, UNMEASURED 1}, ran_with_input 33, fail_rows 0, and 32 entries each with name, items, read, failed, not_applicable, not_run, state and the gate's own why string. It carries 32 of the 34 declared checks; the two it misses are "guideline overlap" and "sec/step agreement", whose state strings contain parentheses the writer's parser does not yet handle. The writer named the two rather than printing 34.

THE METHOD IS RECORDED WITH ITS CAVEAT, because an array that was generated rather than observed is worse than no array: gate pass 1 on the rows alone, parse that log into the array, embed it, gate pass 2, and confirm pass 2 prints the same verdict. Both passes exited 0 with the same states, so the array describes these bytes rather than a neighbouring run. Any future array whose two passes are not compared, or whose pass 2 disagrees, is not evidence and must not be cited as a fold's justification.

THE FIVE COVERAGE LINES ON THIS BLOCK, verbatim in effect:
- id set - COVERAGE NOT MEASURED - "no --ids-before/--ids-after pair was named, so this run cannot speak about ids that disappeared between two payloads"
- drug-claim coverage - COVERAGE NOT MEASURED - "read 0 of 3 item(s) that name a drug-shaped word ... 1 NO CLAIM PRESENT"
- section name in page against the section index - COVERAGE NOT MEASURED - "no page store was resolved in this run, so no page text existed to compare against"
- explanation argues for the key - COVERAGE NOT MEASURED - "3 n/a: no sentence carries a verdict word"
- note container alignment - UNMEASURED - "this run named no note-alignment input, and the build names no counter for this check"

WHAT THAT MEANS FOR n163's TALLY FAULT, and it is the reason this block is worth a paragraph: three of those five are STRUCTURAL TO A FRESH BLOCK rather than omissions - a first payload of a chapter has no ids-before/ids-after pair to name, a run that resolves no page store cannot compare page text, and an explanation with no verdict word has nothing for the check to read. If n163 keeps a run off exit 0 for every COVERAGE NOT MEASURED, it will refuse every first block of every chapter, and the fault will be worked around rather than obeyed. The distinction the fault needs is "input was named and not read" (a real hole) versus "no input was named because this payload shape has none" (a stated blind spot). The drug-claim line is the one genuine content observation among them: one of the three items names a drug-shaped word and carries no claim, so the check could not screen it.

AND THE HEADER ON THIS PAYLOAD READS n162 d42e3ad8 / record v220, NOT n163 96c04d3d / v221. The gate of record moved at 11:13; this payload carries the retired instrument's pins. So folding it is not a live test of n163's tally fault - the array it carries was produced by the instrument under repair. Recorded as "gated under n162, exit 0, checks array present, verdict stands", and the first genuine n163 block will be the next one.

## Step 1 source_page repair, block 1 (rev2, 104 rows) - folded 11:16, its own identity

THIS IS NOT THE c:ug-items PAIR. It folds the Step 1 chunk and it gets its own row, its own chunk name and its own sha, because a single build number over a Step 2 CK chapter fold and a Step 1 citation fill reads as one of them not having happened.

BASE step1-5ba8a365a3371a02.js, 20,856,599 B, sha 5ba8a365a3371a0201f9f9d68183d4742de6e76af82fbaeb3239fb5487573de1, 5,871 rows. FOLDED step1-a50eb8bd485d4b82.js, 20,866,533 B, sha a50eb8bd485d4b82e8771191edf39c285d1286464b66c2cb94440ab170b96dcb, 5,871 rows.

Payload STEP1-SOURCEREPAIR-BLOCK1-2026-12-19-f9fb51f4.json, sha 835b7b03, revision "rev2 - ugA-58 added on parent ruling 19 Dec 11:15", count 104, op set_source_page, 7 held (the ASH SAP rows, a paywall question for the owner). Revision field checked before applying, because rev1 is 103 rows and differs by one row and 2.9 KB and nothing else would tell them apart at a glance.

VERIFIED FROM THE BUILT BYTES, not from the payload: 5,871 rows in and out; 5,767 rows byte-identical; 104 rows changed; on every one of the 104 source_page is absent before and equal to the after value now, and every other field is identical value-for-value; every added value matches ^WEB- or ^NBK; 24 distinct added values (the payload names 23 among the 103 pre-ugA-58 rows, and ugA-58 is the 24th); the window.__UGDATA wrapper, its prefix and the pinned-store footer are byte-identical.

THE PRECONDITION WAS APPLIED, NOT READ. Each item carries expected_source_contains, the URL that must still be inside the row's own source string at apply time. The fold tested it per item and would have dropped a row rather than forced it. 0 dropped. That is a precondition expressed in the payload rather than in the fold tool, and it is the shape to copy: a payload that states what must be true for it to be valid is a fold anyone can check afterwards.

REFERENCE STATE: index.html, banks.json, served-bank.json and served-counts.json all still name step1-5ba8a365a3371a02.js. The folded chunk is unreferenced and unpublished, the same state as the five Step 2 CK folds. Flipping the pointer is a publish-time act and has not happened.

THE WRITER'S OWN CATCH, recorded as the pattern because it is general: its first cut wrote a row id instead of a URL into the 51 rows whose value the bank already serves, because it reused a map that had been overwritten with id lists. The self-check caught it before the file left the lane, and it caught it because it compared the after value against its EXPECTED SHAPE rather than against the code that produced it. A check that compares output to its generator agrees with itself no matter what it generates; a check that compares output to what the world requires catches a generator gone wrong.

## RULE: an id is not a row locator in the image base (19 December)

Six of the 134 repaired ASH ids exist in TWO packs each - 60777, 60970, 62767, 1356, 18538, 66339. A read-back keyed on id alone takes the first match it finds and reports the other pack's row. On 19 December that produced "6 of 134 untouched" at three historical commits when all 134 were live at every one of them: a false negative of exactly the shape that would have justified folding a repair a second time on top of itself.

THE LOCATOR IS pack_key + id + qn. The payload's own addressing block says so and names index_in_pack as a human locator that must never be used to resolve a fold. Every read-back, set-difference and census over this base keys on all three, or states that it keyed on fewer.

## THE ASH 134: ALREADY LIVE, AND A FOLD WOULD HAVE DOUBLED THEM (19 December)

Read from the served s pack at HEAD and at three historical commits (a677b09 17 Dec 16:01, 2d16737, 576d402): all 134 ids carry their after-values at their indices, 0 carry a before-value, 0 partial. The repair entered the s pack on 17 December and has been served since; the s family last moved at 576d402 on 18 Dec 10:42 (atlas 1348 retopied), after the repair, which is why today's pack carries it.

WHY THIS NEARLY WENT WRONG, recorded because every control would have passed: a repair payload asserts before-values, and the before-values are gone from the served bytes - which reads as "not applied" to a fold that applies blindly, and reads as "already applied" only if someone looks. Nothing in the payload, the manifest or the gate would have objected to a second application. What settled it was decrypting three historical commits rather than one, and the caption lane refusing to hand over before-values it could not vouch for as current.

WHOLE-BASE DISTRACTOR SCAN, same day, read from the served rows over the 21 base packs (5,813 rows), key option excluded: 45 rows carry a panel/figure/plate/image/subfigure/trailing-number pattern inside a distractor, 58 matched strings, none of them one of the 134. By category: figure label 27, lettered subfigure 12, image number 9, panel label 4, title with trailing number 6. Files: /downloads/ash-134-served-extract-2026-12-19.json and /downloads/ash-base-distractor-scan-2026-12-19.json, both handed to the caption lane. The pattern test is mechanical; the caption lane judges what each match means, which is why the strings travel with the ids rather than a count.

ALSO WORTH KNOWING ABOUT THE ASH CARDS: native option counts are 5 for 130 of the 134 and 4 for 4. They are five-option cards. A four-option assumption misaligns nearly every row and reports differences that are index shifts.

## s2ck-he-4004..4006 - folded 11:19, Haematology/Oncology 109

FOLDED chunk s2data-e1baeb5d4662a333.js 8,124,872 B 2,993 rows; pack 2de679dbe4fab04c.bin 2,973,228 B 4,918 rows. Hematology/Oncology 109 FOLDED against 103 SERVED. fact_source 3 on arrival, 0 in chunk and pack. Gated under n162 d42e3ad8, record v220, exit 0, 0 fail rows, 33 of 34 with input, checks array present with 32 entries and the same two named parser gaps - guideline overlap and sec/step agreement - named rather than counted.

A CHAPTER-BOUNDARY JUDGEMENT, RECORDED AS A JUDGEMENT AND NOT AS AN OMISSION: the writer declined to write thrombocytopenia in pregnancy because that content belongs to the obstetric chapter, and writing it here "would put a pregnancy case in the wrong chapter to make this chapter's number move". That is the right call and it is the shape of decision this ledger exists to keep: a chapter that grows by taking another chapter's content makes the taxonomy lie, and the taxonomy is what every count in this estate is built on. Declining a row is cheaper than a miscounted chapter.

ALSO DECLINED, against named served rows: polycythemia vera (s2ck-he-16, -55), sickle cell disease and crisis (s2ck-he-14, -47), macrocytic anaemia and B12 versus folate (s2ck-he-09, -11). The pernicious anaemia item therefore asks which test confirms the cause rather than what the cause is. Same standard as the spinal epidural abscess call, and the ids are in block_notes.

## The workbench-language payload is ALREADY APPLIED - do not fold it (19 December)

step1-buildnote-repairs-z885-9316743c.json, 67,705 B, sha 6877078e, 43 changes, built against z885 chunk fdbc94f6. Read against the folded Step 1 chunk step1-a50eb8bd485d4b82.js, 5,871 rows:

- 42 of the 43 rows: the current field text EQUALS the payload's after-value exactly.
- 1 of the 43, s1-oph-05: the payload's after-value is present with a later re-emit on top - option A ("New vessels on the disc are what makes the stage proliferative...") was prepended to the distractors string by a subsequent fold, so the row is 805 B where the payload's after was 677 B. The repair landed; the row moved after it.
- 0 of the 43 rows fire any of the six patterns in the folded chunk.

SO THE SECOND DUPLICATE-FOLD NEAR MISS OF THE DAY, same shape as the ASH 134: a repair payload whose before-values are gone because the repair is live. The payload must not be folded; it is evidence that the repair happened, not a pending change.

THE POPULATION TODAY, measured on the folded chunk rather than quoted from the 18 December base: 1 row of 5,871 fires any of the six patterns - s1-hem-2211, F3 ("this item" / "this question"). The 18 December measurement was 44 live hits at z885; the bank has been rewritten since and the number is now 1.

OVERLAP WITH THE SOURCE-REPAIR BLOCK: exactly one id, ugA-237, is in both the 43 and the 104. Since the 43 are already live and the 104 just folded, ugA-237 now carries both a workbench repair and a source_page, and any future fold of the 43 would have to assert field-by-field identity on a row whose source_page has moved.

## s2ck-he-4007..4009 - folded 11:20, Haematology/Oncology 112, and the first checks array whose denominator went DOWN

FOLDED chunk s2data-ebbd286cc500e238.js 8,133,908 B 2,996 rows; pack 5d833148d9239938.bin 2,975,714 B 4,921 rows. Hematology/Oncology 112 FOLDED against 103 SERVED. fact_source 3 on arrival, 0 after the strip. Gated under n162, exit 0, 0 fail rows.

THE ARRAY NOW READS 31 OF 34, not 32, and the writer shipped it that way rather than chasing the gap: the same two parser gaps (guideline overlap, sec/step agreement) plus a third row whose state string the parser drops. RECORDED AS KNOWN AND UNFIXED, not as absent. A number that names its own shortfall can be checked; a number that hides one cannot, and a bare "34" over 31 entries is exactly the arithmetic this estate has spent the morning catching.

COVERAGE LINES ON THIS BLOCK: id set, section name, explanation-argues - three COVERAGE NOT MEASURED rather than the previous four, because drug-claim coverage measured here. Same structural shape otherwise, and still UNMEASURED on note container alignment.

THE CLOSEST CHAPTER CALL YET, and the first of its kind: the writer declined the myeloproliferative neoplasms page because it overlaps its OWN essential thrombocythemia row in the block it was writing. Declining a page because it would duplicate a row in the same block is the chapter-boundary rule applied one level down, to the block, and it is the same principle as refusing thrombocytopenia in pregnancy: content that duplicates is not growth.

ALSO DECLINED against named rows: polycythemia (s2ck-he-16), lymphoplasmacytic lymphoma (s2ck-he-38 Waldenstrom), sickle cell trait as counselling rather than a decision, Diamond-Blackfan as a paediatric diagnosis with no Step 2 CK decision, and the transfusion reaction pages (s2ck-he-17, -40, -n006 to -n010) - which is why the acute anaemia page carries the threshold question.

HEADROOM STATED AND HELD TO: 9 of 28 fresh decision-bearing pages used, about six blocks left, and the count re-runs at block five rather than six so the warning arrives before the wall.

## Image-bank distractor lift repair 2 - the two lettered cards, folded 11:20

FOLDED onto the s family rebuilt at 11:19. New parts 586fcb671fed21bd.bin, 1a662846c5926ad3.bin, d8387a04d3a26699.bin (3 x 4,194,320 B) + 6672c8692b3d92c3.bin 16,561 B. 6 writes on 2 rows (3616 options[1..3], 63952 options[2..4]), 0 dropped, 21,829 rows before and after with 21,827 identical and only those 2 changed.

AND THE KEY QUESTION ANSWERED FROM THE ROWS, because it decides which lane owns the card: 60855 AND 60856 CARRY NO ANSWER FIELD AT ALL. Both have five options, option 0 carries the card's own title ("Strongyloides Stercoralis (Image A)" and "(image B)"), and neither row has an answer index - so they are KEYLESS, not wrong-keyed. A wrong key would put the key on another option; there is no key. That is the keyless class the caption lane already counts, and it belongs to the key/render lanes rather than to the distractor repair. The ruling in the payload - leave them, the label sits on the title - stands on the bytes.

## Step 1 Haematology/Oncology batch 1 (rev3) - folded 11:22, 5,875 rows

FOLDED on top of the source-repair block: base step1-a50eb8bd485d4b82.js 5,871 rows -> step1-2071828e075da37a.js 20,882,486 B, sha 2071828e075da37a3288b36ea3fb27d5b033eb633a092d0ac58bb62988bfedca, 5,875 rows. 5,870 rows byte-identical, 1 patched (s1-hem-2211 explanation, before matched exactly), 4 added (s1-hem-9408..9411). fact_source 4 on arrival, 0 in the built chunk. Wrapper and pinned-store footer byte-identical. index.html still names step1-5ba8a365.

THE ANSWER FIELD IS ZERO-BASED, and this fold is where that would have gone wrong invisibly: the writer's first cut pointed every key one option too high, so s1-hem-9408 would have keyed a distractor as correct. Verified on the folded bytes rather than taken: every new row's answer index resolves to the option its own explanation argues for, overlap 0.46 to 0.93 on keyed-option words, and the three served rows the writer checked as convention all resolve the same way (s1-legacy-0031 answer 3 keys the fourth option, s1-legacy-0106 answer 4 keys the fifth, s1-hem-2211 answer 1 keys the second). A key that is off by one is invisible to a student and wrong, which is why it is checked against the explanation and not against the payload.

ID ALLOCATION followed the ruling: s1-hem-9408..9411 append above s1-hem-'s maximum of 9407 rather than opening a fifth slug for a chapter that already has four.

EXIT 2 IS THE CORRECT PERMANENT STATE HERE, not a defect: the check that did not run is evidence-on-the-page, which cannot run on a served-form row because fact_source is stripped by the packer. exit 2 with 0 failed is what a served-form payload should print.

## Step 1 Haematology/Oncology batch 2 - folded 11:23, 5,878 rows

FOLDED on top of batch 1: base step1-2071828e075da37a.js 5,875 rows -> step1-a77e0b393176c102.js 20,894,563 B, sha a77e0b393176c1026a2ab46d712e8e49e79f264c8d916c48179408e72be77387, 5,878 rows. 5,875 rows byte-identical, 3 added (s1-hem-9412..9414). fact_source 3 on arrival, 0 in the chunk.

ZERO-BASED KEY, on the built bytes: 9412 answer 1 at 0.71 overlap with its explanation, 9413 answer 0 at 0.94, 9414 answer 0 at 0.80. All three key the option their explanation argues for.

THREE RATHER THAN FOUR, recorded as a judgement rather than a shortfall: the DLBCL chapter in the store is an EBMT chapter whose body carries no single sentence at the level a Step 1 item needs, so the writer shipped three that pass rather than a fourth carrying a paraphrased fact_source. A block padded to four with an invented fact would have gated clean and been wrong, which is the failure mode this ruling exists to prevent.

## Step 1 Haematology/Oncology batches 3 and 4 - folded 11:24, 5,881 rows

BATCH 3 (two items, s1-hem-9415 DLBCL stage III and -9416 Hodgkin with the biopsy-pattern question): base step1-a77e0b393176c102.js 5,878 rows -> step1-724be275b9c148a7.js 20901889 B, sha 724be275b9c148a76d05f139f5b057805621abc30a7124d78214b67f1d3aea4d, 5,880 rows. 5,878 rows byte-identical, 2 added, fact_source 2 on arrival and 0 after. Zero-based key on the built bytes: 9415 answer 0 at 0.79 overlap with its explanation, 9416 answer 0 at 0.73.

BATCH 4 (one item, s1-hem-9417 acute intermittent porphyria): base step1-724be275b9c148a7.js 5,880 rows -> step1-2486ed3f95b71514.js 20905801 B, sha 2486ed3f95b715146e8eb89dce3874fe9b68a2f16293fec5c16a4244bd5f2723, 5,881 rows. 5,880 rows byte-identical, 1 added, fact_source 1 on arrival and 0 after. Key answer 0 at 0.92 overlap, and the keyed option is the FOURTH longest of five - the "key never shortest or longest" rule holds on this row.

NEW GATE RULE, recorded because it changed a verdict: THE EIGHT-WORD RULE APPLIES TO THE EXPLANATION AS WELL AS TO THE STEM AND THE SOURCE QUOTE. On batch 3, 9415 shared "cycles of r chop is the preferred treatment" with its cited page and 9416 shared "on a background of non neoplastic inflammatory cells"; both were reworded rather than trimmed and the block went exit 1 -> exit 0 on that alone. A writer reading an older manifest would believe the rule governs the quote only.

THE SOURCE, NOT THE WRITER, SET THE SIZE OF THREE BLOCKS RUNNING: batch 3 shipped two rather than four (the paraneoplastic and tumour-marker pages carry no single verbatim Step 1 sentence), batch 4 shipped one (no methemoglobinemia article among the 3,052 pages). Padding to a block size with a paraphrased fact_source would gate clean and be wrong. The lane is approaching its source ceiling at the fact_source standard, which is a fact about the store rather than about the writer, and it will read as slower blocks from here.

## Image bank: label-answer-restore-2 - folded 11:34, 30 answer writes, 210 unstored / 208 derivable / 2 computing -1

FOLDED as card data in the s group, no chunk and no pointer touched. Base served_pack_sha256 ea15a14d856eb459225e5d96f7e40581ef1d74fa9286b1f48527a9164bb90423 -> 07e879d97c166e9fd02be07c05e69de8a42e97bb59389ae260aa9a8d88b7b89c. New s parts f46740e761382e44.bin 4,194,336 B, b304c82e74bf3df7.bin 4,194,336 B, 373d2479ebb7a9df.bin 4,194,336 B, cf6206b33db4f41b.bin 16,534 B. Rows 22,303 before and after, exactly 30 rows changed, every one an answer field added, no option list touched, no row added or removed.

PROOF SHAPE: take the built tree, delete the answer field from those 30 rows again, and the payload bytes equal HEAD's byte for byte. That is stronger than a diff count, because it proves nothing else moved.

TWO PRECONDITIONS PER ROW, BOTH ASSERTED AGAINST THE BUILT BASE: no answer field present, and the option text at the guarded index equal to the payload's expected text. 30 of 30 held. The first cut of this payload had one precondition only, the option text, and would have overwritten four rows that already carried a key (2343, 64984 among them); the answer-absence precondition is what stops a no-op dressed as a repair.

THE THREE NUMBERS, now the estate's words for this class: 240 unstored before the fold, 210 after. 208 derivable by the app's caption rule before and after, because none of the 30 was in that group. 32 computing -1 before, 2 after: 63609 (imgsbaAsh11) and 62122 (imgsbaAsh3), both awaiting a plate or a caption before a key can be written.

WHAT THE TAB READ SETTLED FIRST, because the fold waited on it: the card has a branch for a keyless row and says so in words. "Answer under repair." heads the reveal, then the explanation. No option is marked right or wrong, the picked option only takes a grey highlight, and the counter stays at 0 answered through every pick. So these cards were dead ends, not wrong graders, and no student was told option 0 was correct. Screenshots in the run record at 09:30 to 09:33.

POSITION IS NOT IDENTITY ON THIS BANK. The displayed option order is shuffled per page load: three loads of 62345 gave three orders and the option carrying pack index 0 sat at A, then B, then D. Any check written as "pick option A" tests nothing, and a screenshot is not evidence of position. A write targets the pack index, never the displayed one.

BOTH PLATES RENDER. 62345 at 800 by 602, 63225's gel at 444 by 800. The gel appears a few seconds after the card, with an empty grey panel in between, so the honest statement is that both render and one is slow enough to look missing for a moment.

## Step 2 CK spelling block 2 and truncation block 1 - folded 11:38, one build, 30 rows

BOTH BLOCKS IN ONE BUILD as ordered. Base is the lane's tip, not the writer's base: s2data-ebbd286cc500e238.js 2,996 rows, sha ebbd286cc500e238b51468708269ef19789978c399f50d9b331361d6a1c41358. New chunk s2data-9295f3ab567bb10e.js 8,133,730 B, sha 9295f3ab567bb10e4e025044b5b5262f964c9387de8f7a66cdb39c1fa506a0f7, 2,996 rows. 38 patches on 30 rows, 0 dropped. Wrapper line and footer byte-identical. index.html untouched.

BOTH PAYLOADS DECLARE base_chunk s2data-1dd61ca4ebfab210.js at 2,977 rows, which is the served chunk. The lane's tip is 19 rows ahead of it, so the fold was applied to the tip and every before-value was asserted there: 38 of 38 matched exactly. A payload's base_chunk names the chunk it was derived from, not the chunk it must be applied to, and the difference is 19 rows on this lane.

FIELD PATHS INCLUDE ARRAY ELEMENTS. Three of the 38 address options[4], options[1] and options[3] rather than a whole field; a fold that treats every field name as a row key drops all three as "before mismatch" and reports three phantom guard failures. Read the path, not the name.

RESIDUE MEASURED ON THE BUILT CHUNK, not on the payload: caeruloplasmin 11, paraesthesia 10, acroparaesthesia 1, naevi 6, naevus 2, praevia 2, spirochaete 2, characterises 1, colonises 1, sterilises 1, comprize 1, pseudophae 1, venaeum 1, hemiscrota 1, paroxysmia 1, electrodessication 1 - every one 0 after the fold. The truncations ride in this build as truncation block 1, not as spellings, and pseudophae is the case that named the class: a served word with letters missing from the middle passes a spellchecker, a gate and a hash, and only a reader sees it.

## Step 1 Haematology/Oncology batch 5 - folded 11:39, 5,882 rows

FOLDED on top of batches 3 and 4: base step1-2486ed3f95b71514.js 5,881 rows, sha 2486ed3f95b715146e8eb89dce3874fe9b68a2f16293fec5c16a4244bd5f2723 -> step1-049dce646f50cf71.js 20,909,813 B, sha 049dce646f50cf7119e46dcae55bbbde4add3b5f4059f54f3981e6eca1e79029, 5,882 rows. One row added, s1-hem-9418 migratory thrombophlebitis and Trousseau. 5,881 rows byte-identical, wrapper and footer byte-identical, index.html still names step1-5ba8a365.

ZERO-BASED KEY, on the built bytes: answer 0 keys "Pancreatic adenocarcinoma, for which this migrating pattern can be the short of it", 0.62 overlap with its own explanation. Five options, index in range.

FACT_SOURCE IS STRIPPED AT BUILD, and this fold is where that would have gone unnoticed: the payload arrives with fact_source set, because the gate reads it, and no served Step 1 row carries one. Appending the item as delivered put a field into the chunk that no other row has and that the packer does not expect. Dropped at build, so the built chunk carries 0, which is what batches 1 to 4 also report.

THE PAYLOAD NAMES base_chunk step1-5ba8a365a3371a02.js at 5,871 items, which is the served chunk; the lane's tip was 2486ed3f at 5,881. Ten rows of drift, and the fold asserts against the tip. Same defect main recorded on the Step 2 CK fold an hour ago, now seen on a second lane in the same day.

# 19 December: twelve rules, consolidated

Written at the end of a day that produced twenty folded commits and four near-misses, all caught by the lane that made
them. Read this section alone and you will not repeat them. Each rule carries what it cost.

**1. A number is quoted from the line that states it, with the line's own words, or it is not reported.**
Cost: "14 of the 45" was 14 matches on 9 rows; a count was relayed as rows and a lane was told to pull 14 out. If you
cannot paste the line, you do not have the number.

**2. Every measurement names the artefact id and the fetch time it was taken against.**
Cost: a census taken on a pre-z940 pack described a defect z940 had already fixed, twice in twenty minutes on two
lanes. Receipts now carry artefact_id, fetched_at, build, rows, sha256. A number without them is a claim about an
unknown part at an unknown time.

**3. A hash is named for its object: served_pack_sha256, repair_payload_sha256, base_file_sha256. Never bare.**
Cost: one word, "payload", did two jobs and two lanes spent time reconciling hashes that were both correct.

**4. A field is read by its full path, never by a leaf-name match.**
Cost: three of 38 patches addressed options[4], options[1], options[3]; a leaf-name read dropped all three as
before-mismatch. Same shape as reading validated_by.record_sha256 when the wanted field was current_record_sha256.

**5. A payload declares derived_from, applied_to, build_strip_fields, ops, count, rows and expect.**
count and rows are different numbers; ops is what makes a mixed block expressible. applied_to is the applier's field,
filled from the tip, not the writer's prediction. Cost: base_chunk named the served chunk while the lane tip was 19
rows ahead on Step 2 CK and 10 on Step 1, from two different writers in one day.

**6. expect=absent refuses a row already in its after-state.**
Cost: a 96-row repair was re-applied on top of itself and passed every before-value guard, because the after-values
satisfy them too. It was caught only because the changed-row count came back 0 instead of 96.

**7. A summary asserts it agrees with its own detail, or refuses to be quoted.**
Cost: a block reported "31 of 34 checks" while its own array named a third gap; the summary and the detail were both
true and disagreed.

**8. WARNED, NOT COUNTED is its own state.**
Cost: adding a warned row to a fail count overstates a defect; dropping it hides one. Both are wrong. It gets its own
line and its own number.

**9. A guard that fires on a legitimate difference and a guard that fires on a real fault look identical. The safe
default is the drop.**
Cost: 64984's guard failed on a shorter wording of the same finding. Dropping it was right. A false drop is worse than
a false pass because it looks exactly like the guard working.

**10. A print window's edge is not the data's edge.**
Print len() beside the slice, and assert the last line of the slice is not the last line of the block. Cost: a page
appeared to end mid-sentence twice before the window, not the bank, was named as the cause.

**11. The end of the bank is not the end of the sentence.**
A page that ends mid-word or inside a cross-reference is a cut, and the field that would have told you its route was
never recorded. Cost: a truncated token (pseudophae for pseudohyphae) passed a spellchecker, a gate and a hash, and was
found by a reader.

**12. A shuffle can create the fault it fixes. Check direction, not length alone.**
Cost: an image-bank re-cut made 32 of 33 rewritten keys the unique longest option. The check that catches it is "no key
is the unique longest option, and the per-row length margin is unchanged" - run on the served bytes after the cut.

## Two more, learned the same day and worth the same standing

**A row leaving the bank silently is a change no check noticed.** Twelve rows left the image packs between 14 and 19
December; two of them were the only explanation writes in a payload built the day before. A repair aimed at a row that
no longer exists is a repair to nothing.

**Position is not identity on the image bank.** The displayed option order is shuffled per page load: three loads of
62340 gave three orders and the option carrying pack index 0 sat at A, then B, then D. A verification that names a
letter is not a verification. Writes key the pack index; the grader follows the text.

## MRCP2 key-position: CS, RESP, GASTRO folded 11:56

All three cut from the head image at z946 and applied to the c:mrcp-items pack in one pass. Parts: CS 190a88b2f99be53f.bin, RESP 8dbb199c605e7cb0.bin, GASTRO 377e5634749e54b2.bin, 8,277 rows throughout.

CS 76 of 78 applied, MRCP2-CS-023 and MRCP2-CS-070 HELD: both arrived already in their after-state, so the cut was not a first application on them. expect=absent refused them and that refusal is the first real one the field has produced. A before 56 -> after 18 over the 76 applied (57 -> 19 over the tranche, the held pair carrying one A each); longest same-key run 2. RESP 113/113, A 55 -> 21, run 3. GASTRO 243/243, A 69 -> 52, run 3. Closure asserted per tranche: before, minus what the cut moved off A, plus what it put back, equals after.

THE UNIQUE-LONGEST CHECK IS AN INVARIANT, NOT A THRESHOLD. A permutation moves position and cannot change an option's length, so the count is unchanged by construction: CS 0 -> 0, RESP 26 -> 26, GASTRO 87 -> 87. It is recorded on every receipt as an observation and refuses only if it MOVES, which would mean the cut altered an option text. Asserting zero treated an invariant as a fault.

A CHECK THAT READS A BANK-WIDE CONVENTION MUST FIRST ESTABLISH THAT THE CONVENTION IS BANK-WIDE. The note-letter splitter assumed "A. note"; CS, RESP and GASTRO write "A: note", so the check found one segment, compared it to a re-lettered string and failed all three as a content fault. Same defect as reading a field by its leaf name.

RESP IS ATTEMPT 5, SEED D, AND IT IS CONTENT-EQUIVALENT TO THE FOUR THAT FAILED: all four invariants hold on the file itself, 113 of 113. The only difference is the drug-claim guard's order sensitivity, which is a defect in the instrument: it pairs a drug with a property phrase inside a clause, so reordering options changes which clauses are adjacent and can manufacture a contradiction that is not in the content.

## MRCP2-CS-023 and CS-070 re-cut and folded 11:57

Two rows, ops {add_rows 0, patch 2}, repair_payload_sha256 2043b521b17d13037fd821e4def9e9e39ecf63da20420d4784afaf4b4e7c831d. CS-023 key 0 -> 3, CS-070 key 1 -> 0, four invariants held on 2 of 2, margin unchanged, unique-longest unchanged at 0. Part 73a5dc3193a82913.bin, 8,277 rows, 2 changed. CS closes at A 19 with the run broken.

THE THIRD WAY A SHUFFLE CAN FAIL TO FIX ANYTHING: THE IDENTITY PERMUTATION. A uniform draw over the 120 permutations of five slots is the identity once in 120, so 78 rows expect 0.65 identities and the CS cut drew two - about a 14 per cent chance, not an accident. Their after-state equalled their before-state, expect read them as already applied, and was right to. The method now rejects the identity per row, so every row a cut emits actually moves.

WHERE THE TWO NOTE SEPARATORS COME FROM: PHARM reads "A. " because the z940 fold re-emitted its own form, while CS, RESP and GASTRO read "A: " because those payloads are built from the served text. The bank has two forms because two appliers wrote it, not because two writers did. A fold that re-emits a separator it did not read imposes a house style nobody chose.

## Step 1 citation batches 1 to 9 - folded 12:09

Nine payloads from the citation lane applied to the Step 1 tip in one build: chunk step1-6616f3dad5cb5c35.js, 20,919,697 B, 5,882 rows, 212 rows changed, 0 missing ids, wrapper and footer identical. Fields written: source_page (109 cleared), source_book (67 + 34 + 1 + 1), source (1 + 1). No row changed outside those three fields.

THE PAYLOADS ARE FULL-ROW IMAGES BUILT ON AN OLDER HEAD, AND THAT IS THE HAZARD. Every item carries a complete row as it looked on served head z924, and every one of them lacks page_pin, a field added to the chunk after that head. Applied whole, they would have deleted page_pin from 212 rows: a provenance record silently removed by a repair that never mentioned it. So each payload was applied as a FIELD write, not a row replacement, and page_pin was never dropped.

THREE OF THE NINE WOULD NOW WRITE ONLY page_pin. LEGA-13 (13 rows), RECOVERED-2 (2) and ETHB-1 (1) differ from the tip in page_pin alone, so their source fields are already what the payload asks for; the only thing left in them is a pin the tip does not carry. STORE-ADDITIONS carries no chunk rows at all (0 items) - it is a store addition, not a fold.

PAGE_PIN NOW DISAGREES WITH source_page ON 214 ROWS: 5,657 of 5,871 pins carry the same key as the row, 214 do not, and the 109 cleared rows are among them because their pin still says key 105 while the field says null. The payloads cannot fix this - they predate the field - so it is a decision, not a fold: does page_pin follow source_page, and if so who re-pins.

PARTITION AFTER THIS FOLD, all three numbers together: 5,660 rows hold a key, 1 holds another non-key value (s1-eth-01, a WEB-hhs.gov URL), 221 hold none. 5,660 + 1 + 221 = 5,882. A check that alarms on "rows with no source_page" growing will fire on the 109 and be right about the alarm and wrong about the cause.

## page_pin follows source_page - folded 12:09

Chunk step1-ee6ffd04b4906466.js, 20,899,426 B, 5,882 rows. On the rows whose source_page is null, the pin is nulled ONLY where the pin named a page (key not null): 109 rows, which are exactly the cleared ones. The 111 rows whose pin already carried key null are honest no_page_key records and were left in place - nulling those would have deleted a true statement rather than a false one.

105 pins still disagree with source_page. They belong to the re-pin job, which recomputes against the current store head rather than carrying the build a row was written in.

RULE: a pin that names a page the row no longer cites is a false provenance claim and goes. A pin that says "no page key" is a fact and stays.

## step1-CLEAR-109bare 75760970 - NO-OP, checked 12:10

repair_payload_sha256 757609705172c0684eae267b62051b02d26cb8efbfe55a80f9e909262d963b99, 109 items, header declares fields_written ['source_page','page_pin'] and a fields_silent line. Compared row by row against the tip step1-ee6ffd04b4906466: 109 of 109 identical, zero differing fields. NOT FOLDED.

It is a no-op because 9e3afe3 already did exactly this: the 109 cleared rows have source_page null and page_pin null, which is what the rebuilt payload now carries. Two payloads, one change, and the second one moves nothing - recorded rather than re-applied, because a second application of an identical change reads as a fold in a receipt and is not one.

STANDING RULE FROM THIS LANE'S PAYLOADS: every payload from the citation lane is a WHOLE-ROW IMAGE built on z924, so it is silent about every field added after that head. Read it as a FIELD WRITE on the fields named in its header, never as a row image - and say so in the fold record. The headers now carry fields_written and fields_silent, which makes the declaration machine-readable rather than a matter of trust.
