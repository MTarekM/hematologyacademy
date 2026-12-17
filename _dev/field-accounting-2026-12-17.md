# Field accounting, measured on the served build z892

Every figure here was read from the origin at build z892, not from a snapshot: step1-fdbc94f658e4a637.js
(19,031,485 B, sha256 fdbc94f6...b964, 5,814 rows), the MRCP pack e13e9d0e32f05fee.bin (8,224 rows), the d pack
(417 keys: 97 data/m4-* decks 3,843 items, 41 data/ch-* decks 3,324 items, 103 conference decks 1,402 items), and
the served app and entry chunks (assets/app-0446b21d.js 15,206,672 B, assets/index-a0d9bfda.js 80,957 B).

## Reading rule

A check may read the origin, or a local artefact whose build stamp equals the origin's version.json. An artefact
with no stamp is not readable. If the origin cannot be fetched the check reports UNVERIFIED, never PASS.

This rule exists because on 2026-12-17 four checks reported clean against a 14 December snapshot held in /tmp
(served-step1-z542.js, 5,615 rows) while the page served 5,814 rows. The snapshots are deleted; do not recreate them.

## Fields present on every item, per family

- Transplant (data/m4-*, 97 decks, 3,843 items): answer, ask, distractors, n, options, origin, rationale, source, stem, topic
- Haematology (data/ch-*, 41 decks, 3,324 items): the same ten (partial extras: derived 233, verified_against/at/by 24 each, hold 1)
- Conference (103 decks, 1,402 items): the same ten
- MRCP (8,224 rows): answer, ask, chapter, difficulty, explanation, id, member, options, origin, part, source, stem, style, system, topic
  (partial: step 7,889; source_page 3,546; option_notes 3,543; ak 2,949; item_axis 2,455; fact_source 1,275; source_rec 988; source_url 988; added 653; citation_only 183; evidence 123; item_form 83; distractors 78)
- USMLE Step 1 (5,814 rows): 34 distinct fields, 12 on every row (ak, answer, ask, ch, chapter, distractors, explanation, id, options, sec, stem, topic), 22 partial (faC/faH/faS 5,813, source 5,813, faL 5,627, source_page 5,542, n 4,636, source_book 3,723, grp 3,331, step 3,293, tag 3,225, faK 2,379, status 742, source_url 672, objective 632, qaKey 614, reviewer 560, teaching_point 40, source_second 12, page 11, part 5, unverified 1)

## Controls and the field that drives each

- Audio: component Wl reads item.src. src is on 0 items in all five families, so the control renders disabled
  ("Audio: no recording for this item") everywhere. Absent bank-wide, not a MRCP defect.
- Flag: not a content field. Calls rpc("flag_question", {p_item_key: <key derived from the item>}); every family has an id.
- Reasoning: the card reads a.rationale (31 field accesses in the app chunk) and a.explanation (20).
- Per-option notes: the card reads a.distractors (21 accesses). Present on every m4/ch/conference/USMLE item and on
  78 of 8,224 MRCP rows (0.9%). The MRCP pack holds its per-option notes under option_notes on 3,543 rows (43%), and
  the string option_notes appears 0 times in the app chunk and 0 times in the entry chunk: nothing reads it.

## The two names absent bank-wide

rationale (0 of 5,814 served Step 1 rows) and src (0 of 5,814). Record them this way, not as missing fields:

- rationale is the field the card reads for reasoning, and the shipped fallback to explanation is the only thing
  making reasoning render on Step 1 at all. If that fallback ever regresses the bank shows "Correct: B." and nothing
  under it. MRCP is the same shape: explanation only, 0 rows with rationale.
- src is the audio control's field, absent everywhere, so the control is uniformly disabled rather than broken.

## Style tag

5,576 of 5,814 served rows (95.9%) carry no usable style tag, where usable means the card's own vocabulary
(tag = "Clinical case", 238 rows; "Short stem", 0 rows). The tag field that does exist mostly carries chapter names
(Musculoskeletal 264, Pharmacology 207, Pathology 204, Gastrointestinal 202, Respiratory 195). Stable across builds:
the 14 December snapshot gave 5,377 of 5,615, 95.8%. This is a finding about the format field, not a defect in a
check. Do not touch style.
