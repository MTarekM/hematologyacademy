# Exam-relevance tags (29 Dec 2026)

Every question gets, for each exam it serves: an official blueprint area and a yield tier. The add-on
`readiness-<h>.js` works these out on the member's device from fields the questions already carry, so
sealed packs are tagged without anyone reading them here, and new batches are tagged as soon as they land.

## Fields a new question must carry so it tags itself
- MRCP: `system` spelled as in the Federation blueprint (Cardiology, Clinical pharmacology, Clinical sciences,
  Dermatology, Endocrinology, Gastroenterology, Geriatric medicine, Haematology, Infectious diseases,
  Medical ophthalmology, Neurology, Oncology, Palliative medicine and end of life care, Psychiatry,
  Renal medicine, Respiratory medicine, Rheumatology; "Statistics & Evidence-Based Medicine" counts as
  Clinical sciences in Part 1) and `part` 1 or 2. A specific `topic` (one concept) and a real `ask`.
- USMLE Step 1: `chapter` from the Step 1 list (system chapters map straight to a USMLE system; discipline
  chapters such as Pathology are placed by their text). Step 2 CK: `chapter` from the Step 2 CK list.
- Optional override: `bp` = the area code below (or {"usmle1": "SOCIAL", ...} for several exams), when the text alone
  would mislead. The add-on uses it whenever it names an area of that exam's blueprint.

## Areas (weights = official midpoints)
- Step 1: HUMDEV 2, BLOOD 11, NERV_BEHAV 12, MSK 10, CV 9, RESP_RENAL 13, GI 8, REPRO_ENDO 14, MULTI 10, BIOSTAT 5, SOCIAL 7.5
- Step 2 CK: SOCIAL 12.5, RENAL_REPRO 10, CV 9, MSK 9, BEHAV 7.5, BLOOD 7.5, GI 7.5, NERV 7.5, RESP 7.5, MULTI 6, ENDO 5, PREG 5, BIOSTAT 4, HUMDEV 3
- Step 3: HUMDEV 2, BLOOD 7, BEHAV 5, NERV 9, SKIN 5, MSK 6, CV 10, RESP 9, GI 7, RENAL 5, PREG 8, ENDO 6, BIOSTAT 12, SOCIAL 8
- MRCP Part 1 and Part 2: the specialty question counts per 200.
- ABIM: Neoplastic 35, Coagulation 27, Hematopoietic 25, Cellular therapy 8, Transfusion 5 (ABIM blueprint).
- FRCPath Part 1 Paper 2: transfusion, general haematology, haematological oncology, haemostasis and thrombosis, 25 each.
- EHA: S1 non-malignant 21, S2 myeloid 20, S3 lymphoid and plasma cell 23, S4 treatment 13, S5 laboratory diagnosis 12,
  S6 thrombosis and haemostasis 10, S7 transfusion 10, S8 general skills 8 (EHA Exam Report 2025).
- EBMT: no published weights; equal shares across indications, donor/HLA/graft, conditioning, GVHD, infections,
  complications and late effects, cellular therapy.
- Haematology questions are the Exam hub pool's items in each exam's source groups (heme-groups.json, copied from the
  app's hub tracks); area from the question's text. Yield: the exam's core sources first, then how squarely the text
  hits an area. Needs window.__haPool and window.__haKey (chunk splice expose-pool.py, z1124).

## Clinical pharmacology (MRCP)
A question whose topic is about a drug itself (kinetics, interactions, toxicity, drug-induced disease,
prescribing) counts toward Clinical pharmacology, whatever system it is filed under. Vitamin toxicity does not.

## Fast track in Show questions
The bank's Show questions filter has a fourth choice, Fast track: only the fast-track questions of the exam
chosen in Exam readiness (or of any exam, when the question is outside that exam's pool) are shown.

## Yield tiers
- A: in the exam's fast-track set. The set is the highest-scoring questions per area, with each area's share
  set by its weight, one question per topic. A question scores higher when its topic and ask name terms
  from our high-yield notes for that exam (rarer terms count more).
- B: the rest of the top questions up to the recommended volume. C: the remainder.

## Fast-track and volume targets
fast / minimum / recommended: Step 1 2,000 / 3,000 / 4,000; Step 2 CK 1,800 / 2,500 / 3,000;
Step 3 1,200 / 1,500 / 1,925; MRCP 1 1,500 / 3,000 / 4,000; MRCP 2 1,200 / 2,000 / 2,500;
ABIM 1,000 / 1,500 / 2,500; FRCPath 1,000 / 1,500 / 2,500; EHA 800 / 1,000 / 1,500; EBMT 500 / 700 / 1,000.
Mock target 70% on two unseen timed mocks in a row (EBMT 75%).

## Coverage check and what to fill first (open questions, 29 Dec, build z1126)
Tags were checked against the official weights. Chapter-to-area mapping is sound; the shortfalls below are
missing questions, not mis-tags. "Need" = questions to bring the area up to its blueprint share of the pool
as it stands today. Fill in this order.
1. Step 2 CK ethics, legal, communication, patient safety (SOCIAL): 73 held, 12.4% of the exam, need about 300.
2. Step 1 ethics, communication, patient safety (SOCIAL): 35 held, 7.4%, need about 450.
3. Step 1 biostatistics and epidemiology (BIOSTAT): 116 held, 4.9%, need about 200.
4. Human development (HUMDEV): Step 1 16 held, need about 115; Step 2 CK 6 held, need about 85
   (normal growth, milestones, puberty, ageing, newborn and adolescent care).
5. MRCP clinical pharmacology: 10 Part 1 and 9 Part 2 rows count there; aim for 7.5% of each Part 1 batch and
   9% of each Part 2 batch (kinetics, interactions, toxicity, drug-induced disease, prescribing).
6. Step 1 nervous system and behaviour (NERV_BEHAV): 565 held, 11.8%, need about 200.
7. Step 2 CK blood (about 75), multisystem (about 70), endocrine (about 55), pregnancy (about 40).
8. MRCP Part 2 geriatric, renal and respiratory medicine are under their shares; Part 2 neurology (16.6% vs
   8.5%) and endocrinology are over, so lean new Part 2 batches away from them.
Misplaced: 19 open Part 2 rows are clinical sciences or statistics (imprinting, absolute risk reduction,
partial agonist, zero-order kinetics). Part 2 has no clinical sciences area, so these count for nothing
there; move them to Part 1, or tag `bp` "Clinical pharmacology" where they are about a drug.
Already over their share (no new questions needed): Step 1 blood, cardiovascular and GI; Step 2 CK neurology,
respiratory, cardiovascular, behavioural health and GI.
Not checkable here: sealed MRCP (8,277) and Step 3 (1,925); the in-app #subject-check covers them.

## Subject corrections
`subject-fixes.json` lists Step 1 rows filed under the wrong subject; `subject-fix-<h>.js` applies them at load.
A check of sealed MRCP questions runs in the app: open the Exam readiness panel with #subject-check in the address.
