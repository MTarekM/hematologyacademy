# NICE-cited rows: census, sample read, attribution, other families

Written 14 December 2026 by the deploy lane. Read-only work: no row was changed, no fold was run.
Sources: the served pack `c:mrcp-items` 1145443b0474ad36.bin (5,849 rows, sha256 1145443b...cc3ac9,
read from the origin with the content key) and, for the licence questions, each body's own page.

## 1. Population, corrected

An earlier count of 707 used a token test for "nice" and missed rows that spell the body out as
"National Institute for Health and Care Excellence". With both forms counted:

| | rows |
|---|---|
| NICE-cited rows in the pack | **797** (569 Part 2, 228 Part 1) |
| academy | 310 |
| onexamination | 182 |
| passmedicine | 184 |
| pastest | 121 |

Of the 797, **360 name at least one non-NICE body in the same `source` field** and **437 name NICE
only**: academy 8 / 310, onexamination 139 / 182, passmedicine 134 / 184, pastest 79 / 121.
The 296 distinct non-NICE citations include BSG, BSH, BAD, BSR, BTS, NOGG, KDIGO, Endocrine Society,
ESC, ESMO, EASL, EAU, WHO, RCO, APM and the DVLA.

An earlier figure of "695 name no source other than NICE" was wrong: the keyword list behind it did
not contain the names of the bodies above. 437 is the measured number.

## 2. Sample of 40 rows, read

Ten per chapter, random seed 1412, drawn from the 797. Judgement is about the served item's own
statement (stem, explanation), not about the removed quote.

**The kind only NICE would say - 10 of 40, all academy:** the statement reproduces the
recommendation's own thresholds, eligibility or numbered list, so it would not survive on a
textbook citation.

| id | why |
|---|---|
| MRCP2-RENAL-017 | 140/90 target with the 70 mg/mmol ACR split and the 120-139 range: NG203 1.6.1's own thresholds |
| MRCP2-ID-048 | HIV test before BCG for the occupational-health / contact-tracing / new-entrant groups: NG33 1.1.3.3's own list |
| MRCP2-ID-200 | interferon test paired with hepatitis B, C and HIV in drug services: NG33 1.2.3.6's own bundle |
| MRCP2-RENAL-173 | refer plus ACE inhibitor or ARB once ACR passes 70 mg/mmol: NG203 1.6.8's own rule |
| MRCP2-ID-181 | interferon test offered to the under-65 under-served group: NG33 1.2.3.3's own eligibility |
| MRCP2-ID-195 | the routine set for a lymph node aspirate with NAAT if it changes management: NG33 1.3.5.10 and table 4 |
| MRCP2-RENAL-020 | check at one to two weeks and after each dose increase: NG203 1.6.14's own interval |
| MRCP1-ENDO-180 | reports what the committee found about type 2 diabetes and the target: the recommendation's rationale |
| MRCP1-CARD-109 | hydralazine with a nitrate for African or Caribbean ethnicity, class III-IV, reduced EF: NG106 1.4.9-1.4.10 |
| MRCP1-CARD-072 | the stage 1 treatment triggers including ten-year risk of 10% or more: NG136's own list |

**The kind that exists in a dozen places - 30 of 40:** onexamination 10, passmedicine 10, pastest 10.
Topics, in id order, each a standard clinical fact with a mechanism or rationale in our own words:
onex-02-264 scabies treatment, -062 FIT to colonoscopy, -072 Sjogren sicca, -231 bisphosphonate
reassessment, -293 psoriasis topicals, -296 GAD first line, -244 bile acid malabsorption, -297
acamprosate, -214 allergic rhinitis, -071 glucocorticoid bone protection; pm-02-135 acromegaly OGTT,
-141 Barrett ablation, -145 AKI, -048 IgA vasculitis, -068 aspiration pneumonia, -094 eczema, -118
latent TB regimens, -192 anticipatory prescribing, -130 Cushing, -014 LMWH in pregnancy; pst-02-170
reactive arthritis, -127 claudication, -185 benzodiazepine taper, -194 basal cell carcinoma, -147
rhabdomyolysis, -124 MND ventilation, -137 paracetamol liver injury, -174 Paget, -036
osteoporosis, -089 hypercalcaemia.

So in this sample the recommendation-specific rows are the academy family, and the three imported
families read as general clinical knowledge.

## 3. Attribution, clause 9

**0 of 797** NICE-cited rows carry the "© NICE [YEAR] TITLE ... All rights reserved. Subject to
notice of rights" statement or the disclaimer, and **0 rows in the whole pack of 5,849** contain
"© NICE" or "All rights reserved" anywhere.

Fields searched on every row: id, stem, ask, options, option_notes, answer, explanation, source,
source_url, source_page, source_rec, citation_only, evidence, fact_source, chapter, topic, system,
part, style, member, origin, added, step, difficulty.
Markers searched: "© NICE", "All rights reserved", "Available from https://www.nice.org.uk",
"NICE guidance is prepared for the National Health Service", "Subject to notice of rights".

Recorded, not fixed: the correct statement differs by source and several cited bodies are not NICE.

## 4. Territorial language in the other families we cite

Checked 14 December 2026, each from the body's own page.

| body | territorial limit? | what the terms say | URL |
|---|---|---|---|
| NICE | **yes, UK only** | UK-only licence; does not cover making the information or anything derived from it available to users outside the UK | https://www.nice.org.uk/reusing-our-content/nice-uk-open-content-licence |
| British Society for Haematology | no | copyright in the guidelines and their text, tables, images is owned by Wiley; must not reproduce any part without prior permission from Wiley | https://b-s-h.org.uk/guidelines/about-our-guidelines |
| Passmedicine | no | content shall not be reproduced or stored in any form; personal non-commercial home use only, unchanged; no derivative work without consent | https://www.passmedicine.com/help/termsandconditions.php |
| Pastest | no | one-off fixed-term personal, non-exclusive, non-transferable licence for your own educational purposes; content IP retained | https://www.pastest.com/policies/terms-of-service |
| BMJ OnExamination | no | subscription use only; no derivative works of the BMJ Materials, no systematic download or print; English law | https://www.onexamination.com/terms-and-conditions |
| WHO | no | CC BY-NC-SA 3.0 IGO, worldwide, non-commercial | https://www.who.int/about/policies/publishing/copyright |
| NCBI host (StatPearls host) | none found | US Government disclaimers, third-party rights warnings | https://www.ncbi.nlm.nih.gov/home/about/policies/ |

Reading: NICE is the only family whose licence is limited by territory. The others are not more
permissive, they are differently strict - they forbid reproduction or limit use to personal study,
which bears on quoting their wording rather than on serving our own statements that cite them.
StatPearls article-level licensing was not checked separately.
