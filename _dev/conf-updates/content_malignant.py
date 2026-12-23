M = {}

M["AML / APL"] = {
 "title": "Acute myeloid leukaemia and APL",
 "updates": {
  "diagnosis": [
   {"t": "Flow-cytometry MRD before allogeneic transplant keeps its value after venetoclax-HMA induction: 14% were MRD-positive and they relapsed more (HR 3.08). MRD-negative patients had the same relapse (12% vs 9%) and survival (81%) whether induced with venetoclax-HMA or intensive chemotherapy.", "r": ["ASH:716"]},
   {"t": "A 10-gene expression panel predicted ex vivo sensitivity to quizartinib (AUROC 0.717) and gilteritinib (0.757) in NPM1-wild-type, FLT3-ITD-negative AML, a group where FLT3 inhibitors are not usually considered.", "r": ["ASH:1672"]}
  ],
  "classification": [
   {"t": "ELN 2024 genetic risk for lower-intensity therapy separated responses to sonrotoclax plus azacitidine: CR 67%, 55% and 40% in favourable, intermediate and adverse groups. Duration of response was not ordered the same way (21.2, 6.9 and 12.8 months).", "r": ["ASH:60"]}
  ],
  "prognosis": [
   {"t": "The PRISM-AML model discriminated survival slightly better than ELN 2024 in azacitidine-venetoclax patients (C-index 0.644 vs 0.608).", "r": ["ASH:3476"]},
   {"t": "In KMT2A::MLLT3 AML, a hypermethylated genome predicted very poor outcome (5-year EFS 6.7% vs 42%, OS 8.9% vs 64.7%), confirmed in a validation set.", "r": ["ASH:500"]},
   {"t": "The differentiation-arrest state of NPM1-mutated blasts predicted response to menin inhibitors; the arrested subset (C1) had inferior EFS and OS.", "r": ["ASH:671"]}
  ],
  "treatment": [
   {"t": "Adding low-dose cytarabine to venetoclax-azacitidine in older unfit patients (randomised, n=187) raised CRc (77.4% vs 60.6%) and MRD negativity (79.2% vs 45.6%) and improved OS (median not reached vs 13.8 months, HR 0.6) and EFS (22.3 vs 11.6 months), with more grade 3 or worse leukopenia (89.2% vs 78.7%).", "r": ["EHA:S125"]},
   {"t": "A 3-day decitabine schedule with venetoclax gave more composite CR than azacitidine-venetoclax (79.4% vs 55.9%) and more MRD negativity (74.1% vs 52.6%), with longer EFS (12.4 vs 7.2 months) but more grade 3 or worse anaemia (93.1% vs 66.2%).", "r": ["ASH:1012"]},
   {"t": "Shortening venetoclax to 14 days remains unproven: OPTI-AML did not establish non-inferiority (CR after 2 cycles 43% vs 49%), with NPM1 and IDH patients doing better on 28 days, while a meta-analysis found no difference in CRc (RR 0.97) or OS.", "r": ["EHA:S126", "ASH:1650"]},
   {"t": "In fit young adults, the VHAA quadruplet (venetoclax, homoharringtonine, aclarubicin, cytarabine) beat daunorubicin-cytarabine for CR (87.5% vs 55%) and 3-year EFS (69.7% vs 47.5%, HR 0.47), without a significant OS gain.", "r": ["ASH:55"]},
   {"t": "A real-world emulation of PARADIGM found only 24% of patients met trial criteria; azacitidine-venetoclax gave similar remission but fewer transplants (18% vs 38%) and worse OS than intensive chemotherapy (HR 1.52).", "r": ["ASH:3430"]},
   {"t": "In children (AIEOP-BFM AML 2020, phase 3), CPX-351 induction was less effective than ICE/HAM at preventing relapse, with less stomatitis.", "r": ["ASH:63"]},
   {"t": "Menin inhibitors: CRc 26.9% as monotherapy, 57.8% in relapsed combinations and 81.4% in frontline combinations; prior venetoclax lowered CRc (24% vs 70%), and MEN1 mutations appeared in 39% of relapses after revumenib. Strong azole CYP3A4 inhibitors (voriconazole, posaconazole, itraconazole) about doubled revumenib exposure; fluconazole and isavuconazole did not.", "r": ["ASH:3411", "EHA:PF564"]},
   {"t": "High-risk APL (APOLLO, 133 randomised): ATRA plus arsenic trioxide gave 5-year EFS 83% vs 64% with ATRA-chemotherapy, with better physical functioning at the end of consolidation. Ruxolitinib plus dexamethasone lowered differentiation syndrome versus historical controls (14.9% vs 26.3%), and NRAS mutation raised the risk (OR 5.14).", "r": ["EHA:PS1587", "EHA:S132", "EHA:PS1597"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "A 74-year-old with newly diagnosed AML is unfit for intensive chemotherapy. Discuss what the 2026 conference abstracts add on modifying the venetoclax-hypomethylating agent backbone, and how you would counsel the patient.",
   "a": ["Triplet with low-dose cytarabine (randomised, n=187): higher CRc (77.4% vs 60.6%) and MRD negativity, longer OS (HR 0.6) and EFS, at the price of more grade 3 or worse leukopenia (EHA S125).",
         "Decitabine 3-day schedule with venetoclax: more composite CR (79.4% vs 55.9%) and MRD negativity, longer EFS, but much more grade 3 or worse anaemia (ASH 1012).",
         "Venetoclax duration: OPTI-AML did not prove 14 days non-inferior to 28 days, and NPM1/IDH patients did better on 28 days; a meta-analysis found no CRc or OS difference, so 28 days stays the default for genotypes most sensitive to venetoclax (EHA S126, ASH 1650).",
         "Risk tools: ELN 2024 for lower-intensity therapy and PRISM-AML both stratify response and survival on venetoclax backbones (ASH 60, ASH 3476).",
         "Counselling: these are abstract-level data, often single-country; weigh extra marrow toxicity and infection risk against deeper response, and consider transplant candidacy and MRD."],
   "r": ["EHA:S125", "ASH:1012", "EHA:S126", "ASH:1650", "ASH:60", "ASH:3476"]},
  {"k": "short", "q": "Summarise the APOLLO trial and related 2026 abstracts in high-risk acute promyelocytic leukaemia.",
   "a": ["APOLLO randomised 133 high-risk APL patients to ATRA-ATO or ATRA-chemotherapy; 5-year EFS 83% vs 64%, early death 7.4% vs 9.2% (EHA PS1587).",
         "Quality of life favoured ATRA-ATO at the end of consolidation (physical functioning, fatigue) (EHA S132).",
         "Differentiation syndrome prophylaxis with ruxolitinib plus dexamethasone: 14.9% vs 26.3% historical; NRAS mutation predicted the syndrome (OR 5.14) (EHA PS1597)."],
   "r": ["EHA:PS1587", "EHA:S132", "EHA:PS1597"]},
  {"k": "short", "q": "Outline the efficacy, resistance and drug-interaction issues of menin inhibitors reported at the 2026 conferences.",
   "a": ["Response rises with combination and earlier use: CRc 26.9% monotherapy, 57.8% relapsed combinations, 81.4% frontline combinations (ASH 3411).",
         "Prior venetoclax lowers response (CRc 24% vs 70%); MEN1 mutations are found in 39% of relapses after revumenib (ASH 3411).",
         "The differentiation-arrest state of NPM1-mutated blasts predicts sensitivity (ASH 671).",
         "Strong CYP3A4 azoles (voriconazole, posaconazole, itraconazole) about double revumenib exposure; fluconazole and isavuconazole do not, which matters for antifungal prophylaxis (EHA PF564)."],
   "r": ["ASH:3411", "ASH:671", "EHA:PF564"]},
  {"k": "short", "q": "How do the 2026 abstracts inform MRD and molecular risk assessment in AML?",
   "a": ["Pre-transplant flow MRD after venetoclax-HMA predicts relapse (HR 3.08), and MRD-negative patients do as well as those induced with intensive chemotherapy (ASH 716).",
         "Genome-wide methylation splits KMT2A::MLLT3 AML into hypermethylated (5-year EFS 6.7%) and hypomethylated (42%) groups (ASH 500).",
         "PRISM-AML slightly outperforms ELN 2024 in azacitidine-venetoclax patients (C-index 0.644 vs 0.608) (ASH 3476)."],
   "r": ["ASH:716", "ASH:500", "ASH:3476"]}
 ]
}

M["ALL"] = {
 "title": "Acute lymphoblastic leukaemia",
 "updates": {
  "diagnosis": [
   {"t": "Nanopore whole-genome sequencing with adaptive sampling in children with ALL assigned lineage in 98%, subtype in 81% and fusions in 97% of cases, in 3 days versus 5 for FISH and 17 for karyotype.", "r": ["ASH:1562"]},
   {"t": "In BCR::ABL1-negative B-ALL, NGS MRD at 1 in a million found 58% MRD-negative; blinatumomab still cut relapse or death in that group (9.4% vs 26.5%; RFS HR 0.33, OS HR 0.31).", "r": ["ASH:1000"]}
  ],
  "classification": [
   {"t": "Splicing profiling refined risk within genomic subtypes of paediatric B-ALL, especially PAX5alt and Ph/Ph-like, where 8 of 11 relapses were classed high risk.", "r": ["ASH:3329"]},
   {"t": "In paediatric T-ALL, adding transcriptomic subtype to MRD raised the C-index from 0.734 to 0.814; MRD above 0.1% at time point 2 was the only independent factor (HR 7.42).", "r": ["ASH:3337"]},
   {"t": "CML-like Ph+ ALL is best identified by quantitative BCR::ABL1 PCR together with clonal IG/TR monitoring; transcriptome clusters misassign these cases.", "r": ["ASH:54"]}
  ],
  "prognosis": [
   {"t": "In high-risk adult T-ALL, persistent MRD after consolidation predicted relapse (HR 2.92); nelarabine improved DFS only in non-very-high-risk and non-ETP patients.", "r": ["ASH:1002"]},
   {"t": "In adult Ph+ ALL (GMALL 08/2013), 5-year OS was 72% and IKZF1 status was the only prognostic factor.", "r": ["ASH:1520"]}
  ],
  "treatment": [
   {"t": "FORUM final analysis: total body irradiation conditioning beat chemotherapy conditioning in children (5-year OS 88% vs 69%, EFS 78% vs 56%, relapse 15% vs 32%, NRM 4% vs 11%).", "r": ["ASH:445"]},
   {"t": "Blinatumomab versus chemotherapy at first relapse in children and young adults (pooled analysis of 3 studies, 574 patients): EFS HR 0.63, 60-month EFS 56.6% vs 38.6%.", "r": ["SOHO:ALL-1597"]},
   {"t": "Low-dose inotuzumab ozogamicin added to hyper-CVAD and blinatumomab in adult Ph-negative B-ALL: 5-year OS 100% vs 79% without it.", "r": ["ASH:3310"]},
   {"t": "Ph+ ALL: blinatumomab plus TKI gave 24-month RFS 82% versus 66% with intensive chemotherapy plus TKI and 58% with low-intensity chemotherapy plus TKI. In children, reduced-intensity chemotherapy with imatinib did not meet non-inferiority, although treatment-related mortality was lower (1.3% vs 7.8%).", "r": ["ASH:5062", "ASH:997"]},
   {"t": "Safety: ciprofloxacin prophylaxis during paediatric induction cut sterile-site bacteraemia (15.9% vs 26.3%, CiproPAL phase 3); blinatumomab caused more low IgG and more IVIG use without more sepsis; low asparaginase activity at day 32 predicted hypersensitivity (HR 2.6).", "r": ["ASH:5043", "ASH:890", "ASH:53"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss how immunotherapy is changing frontline and first-relapse treatment of B-ALL according to the 2026 conference abstracts, including its safety costs.",
   "a": ["Frontline adults: low-dose inotuzumab added to hyper-CVAD plus blinatumomab, 5-year OS 100% vs 79% (ASH 3310).",
         "Deep MRD: blinatumomab benefits even NGS-MRD-negative (10^-6) BCR::ABL1-negative patients, OS HR 0.31 (ASH 1000).",
         "Ph+ ALL: blinatumomab plus TKI, 24-month RFS 82% vs 66% (intensive) and 58% (low intensity) (ASH 5062).",
         "First relapse in children/AYA: blinatumomab EFS HR 0.63 versus chemotherapy (SOHO ALL-1597).",
         "Costs: hypogammaglobulinaemia and IVIG use rise with blinatumomab without more sepsis (ASH 890)."],
   "r": ["ASH:3310", "ASH:1000", "ASH:5062", "SOHO:ALL-1597", "ASH:890"]},
  {"k": "short", "q": "What did the FORUM final analysis show, and how does it fit with subtype-specific transplant data?",
   "a": ["TBI-based conditioning: 5-year OS 88% vs 69%, EFS 78% vs 56%, relapse 15% vs 32%, NRM 4% vs 11%; MRD below 10^-4 before transplant also lowered relapse (ASH 445).",
         "In adults with Ph-negative ALL, full-dose TBI improved OS (74% vs 61%) and the benefit was largest in hyperdiploid disease (relapse 5% vs 49%) (ASH 4197)."],
   "r": ["ASH:445", "ASH:4197"]},
  {"k": "short", "q": "Describe new diagnostic and risk-stratification tools for ALL presented in 2026.",
   "a": ["Nanopore whole-genome sequencing: subtype and fusion calls in 3 days (ASH 1562).",
         "Splicing profiles refine risk within PAX5alt and Ph/Ph-like B-ALL (ASH 3329).",
         "T-ALL transcriptomic subtype plus MRD: C-index 0.814; MRD >0.1% at time point 2 HR 7.42 (ASH 3337).",
         "CML-like Ph+ ALL: identify with BCR::ABL1 PCR plus IG/TR, not transcriptome clusters (ASH 54)."],
   "r": ["ASH:1562", "ASH:3329", "ASH:3337", "ASH:54"]}
 ]
}

M["CML"] = {
 "title": "Chronic myeloid leukaemia",
 "updates": {
  "diagnosis": [],
  "classification": [],
  "prognosis": [
   {"t": "Treatment-free remission was 70% at 24 months in two discontinuation studies; intermediate or high Sokal score raised relapse (HR 3.1), longer MMR lowered it, and loss of MR4.5 during dose de-escalation predicted relapse (37% vs 9%).", "r": ["ASH:3751"]},
   {"t": "With first-line asciminib, Sokal score was the only predictor of MR4 (low risk in 71% of responders vs 32% of non-responders); NGS findings and dose changes were not predictive.", "r": ["ASH:3750"]}
  ],
  "treatment": [
   {"t": "ASC4FIRST at week 144 reported continued superior efficacy and favourable safety of first-line asciminib over investigator-selected TKIs.", "r": ["SOHO:CML-1050"]},
   {"t": "Asciminib 80 mg once daily with response-based escalation (ASC2ESCALATE): first-line MMR 54.1% and MR4 35.1% at week 96; grade 3 or worse hypertension 16.8%. Once-daily and twice-daily schedules gave similar MMR at week 144 in pretreated patients (47.6% vs 51.8%).", "r": ["ASH:5507", "ASH:1986"]},
   {"t": "Vamotinib beat high-dose imatinib in imatinib-resistant chronic phase: 24-month MMR 56% vs 22%, MR4 45% vs 14%, with skin toxicity in half of patients.", "r": ["ASH:1988"]},
   {"t": "Genomic risk-adapted asciminib plus dasatinib gave MMR 88% by 12 months, and none of 17 patients with additional genomic abnormalities developed BCR::ABL1 mutations.", "r": ["ASH:799"]},
   {"t": "Flumatinib 600 mg versus 400 mg (phase 4, double blind): similar 24-month MMR (72.8% vs 68.9%) with more grade 3 liver-enzyme rises on 600 mg.", "r": ["ASH:5508"]},
   {"t": "Short-course pomalidomide to maintain treatment-free remission missed its target (12-month molecular relapse-free survival 47.4% vs 60%); 56 of 57 regained MMR when the TKI was restarted.", "r": ["ASH:1995"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss the role of asciminib across lines of therapy in chronic-phase CML in light of the 2026 abstracts.",
   "a": ["First line: ASC4FIRST week 144 shows continued superiority over investigator-selected TKIs (SOHO CML-1050).",
         "Dosing: 80 mg once daily with escalation gives first-line MMR 54.1% at week 96 (ASH 5507); once-daily and twice-daily schedules are similar in pretreated patients (ASH 1986).",
         "Combination: asciminib plus dasatinib in genomic high-risk disease, MMR 88% at 12 months without new BCR::ABL1 mutations (ASH 799).",
         "Predictors: Sokal score is the only baseline predictor of MR4 on first-line asciminib (ASH 3750).",
         "Safety: hypertension (grade 3 or worse 16.8%) needs monitoring (ASH 5507)."],
   "r": ["SOHO:CML-1050", "ASH:5507", "ASH:1986", "ASH:799", "ASH:3750"]},
  {"k": "short", "q": "Which factors predicted successful treatment-free remission in the 2026 abstracts, and what failed to help?",
   "a": ["TFR 70% at 24 months; intermediate or high Sokal HR 3.1; longer MMR duration protective; loss of MR4.5 during de-escalation predicted relapse (ASH 3751).",
         "The TFR prediction score failed to discriminate in EDI-PIO (ASH 3751).",
         "Pomalidomide maintenance after stopping TKI missed its target; almost all relapses regained MMR on TKI (ASH 1995)."],
   "r": ["ASH:3751", "ASH:1995"]}
 ]
}

M["MDS / MPN"] = {
 "title": "Myelodysplastic and myeloproliferative neoplasms",
 "updates": {
  "diagnosis": [
   {"t": "Rising circRUNX1(6-8) levels during ruxolitinib preceded loss of spleen response by 12 to 24 months in a small series of 8 patients with myelofibrosis; a lead to validate, not yet a test.", "r": ["ASH:1973"]}
  ],
  "classification": [
   {"t": "A new prognostic score for MDS with SF3B1 mutation (IPSS-SF3B1, using age, Hb, transfusion need, cytopenias, SRSF2, DNMT3A and albumin) outperformed IPSS-M (C-index 0.72 vs 0.636).", "r": ["ASH:5622"]}
  ],
  "prognosis": [
   {"t": "R-PSS, a score for myelofibrosis on ruxolitinib built on age 68 or more, grade 3 fibrosis, anaemia, platelets below 150 and blasts, beat DIPSS and RR6 (C-index 0.800 vs 0.739 vs 0.705; external validation 0.718).", "r": ["ASH:246", "EHA:PB3427"]},
   {"t": "The R-NAT score (NLR above 3.53, age above 60, prior thrombosis) predicted thrombosis on ruxolitinib: 5-year thrombosis-free survival 96.6%, 88.5% and 79.7% by risk group.", "r": ["ASH:2052"]},
   {"t": "Lower-risk MDS patients who do not respond to luspatercept have shorter survival (median 27 vs 61 months; HR 1.86, independent of mutation burden).", "r": ["ASH:3860"]}
  ],
  "treatment": [
   {"t": "Luspatercept response is best early: HI-E 68%, 42% and 22% in first, second and third line; SF3B1 mutation (OR 3.88) and EPO 200 U/L or less (OR 12.3) predicted response. In one series HI-E was 75.5% with luspatercept vs 27% with ESAs.", "r": ["ASH:5616", "ASH:2076"]},
   {"t": "In non-transfusion-dependent lower-risk MDS, early epoetin did not delay transfusion dependence or improve survival (EPO-PRETAR phase 3), while luspatercept gave HI-E in 15 of 18 patients without a QoL gain (LENNON).", "r": ["EHA:S171", "ASH:3854"]},
   {"t": "Myelofibrosis add-on trials: selinexor plus ruxolitinib (SENTRY) SVR35 36.6% vs 24.1%; pelabresib plus ruxolitinib SVR35 36.9% vs 24.1% at week 144 without an OS difference (HR 0.98); navtemadlin (BOREAS) did not significantly prolong PFS (HR 0.685, p=0.23).", "r": ["ASH:526", "ASH:525", "ASH:3815"]},
   {"t": "A patient-preference-controlled comparison of allogeneic transplant with best available therapy in myelofibrosis showed similar 18-month OS (82% vs 87%).", "r": ["ASH:414"]},
   {"t": "Polycythaemia vera and MPN: hydroxyurea and interferon gave similar 10-year thrombosis in an emulated trial; interferon raised autoimmune disease risk (sHR 5.82) and ruxolitinib lowered it (sHR 0.20).", "r": ["ASH:5528", "ASH:5539"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss the management of anaemia in lower-risk MDS using the 2026 conference evidence.",
   "a": ["Early epoetin in non-transfusion-dependent patients does not delay transfusion dependence or improve survival (EHA S171).",
         "Luspatercept response falls by line (68%, 42%, 22%); SF3B1 mutation and EPO 200 U/L or less predict response (ASH 5616); it outperformed ESAs in one series (HI-E 75.5% vs 27%) (ASH 2076).",
         "In non-transfusion-dependent disease, luspatercept gave HI-E in 15 of 18 without QoL gain (ASH 3854).",
         "Non-responders to luspatercept have shorter survival (27 vs 61 months), so failure should prompt reassessment (ASH 3860).",
         "Prognosis in MDS-SF3B1 is better captured by IPSS-SF3B1 than IPSS-M (ASH 5622)."],
   "r": ["EHA:S171", "ASH:5616", "ASH:2076", "ASH:3854", "ASH:3860", "ASH:5622"]},
  {"k": "short", "q": "Summarise the 2026 data on prognostic scores and add-on therapies in myelofibrosis treated with ruxolitinib.",
   "a": ["R-PSS predicts survival better than DIPSS and RR6 (C-index 0.800) (ASH 246, EHA PB3427).",
         "R-NAT predicts thrombosis using NLR, age and prior thrombosis (ASH 2052).",
         "Selinexor and pelabresib add-ons improve SVR35 (36.6% and 36.9% vs 24.1%); pelabresib shows no OS gain yet; navtemadlin did not significantly prolong PFS (ASH 526, ASH 525, ASH 3815)."],
   "r": ["ASH:246", "EHA:PB3427", "ASH:2052", "ASH:526", "ASH:525", "ASH:3815"]}
 ]
}

M["Lymphoma / CLL"] = {
 "title": "Non-Hodgkin lymphoma and CLL",
 "updates": {
  "diagnosis": [
   {"t": "End-of-treatment ctDNA in previously untreated DLBCL (frontMIND) predicted progression (PFS HR 5.67) and complemented PET: 2-year PFS 70.2% when ctDNA-negative but PET-positive, 58.7% when ctDNA-positive but PET-negative.", "r": ["ASH:5254"]},
   {"t": "Prospective frailty screening in older DLBCL (SWOG S1918) identified a superfrail group with 1-year PFS 47% against about 71% for others.", "r": ["ASH:3656"]}
  ],
  "classification": [
   {"t": "IGLV3-21R110 is prognostic in IGHV-mutated CLL treated with chemoimmunotherapy (PFS HR 1.72) but not with venetoclax-based regimens.", "r": ["ASH:3907"]},
   {"t": "A new DLBCL risk score beat the IPI (C-index 0.653 vs 0.603 for PFS), and age predicted non-relapse death rather than lymphoma progression, questioning age in IPI-based trial selection.", "r": ["ASH:916", "ASH:518"]}
  ],
  "prognosis": [
   {"t": "In young high-risk large B-cell lymphoma, 10-year PFS was 78.8% to 81.2% when interim PET at cycle 4 was negative but 59.1% when positive.", "r": ["ASH:1889"]}
  ],
  "treatment": [
   {"t": "FLAIR: MRD-guided ibrutinib plus venetoclax gave 7-year PFS 91.7% vs 45.3% with FCR (HR 0.16) and improved OS (HR 0.26) in untreated CLL.", "r": ["ASH:535"]},
   {"t": "Alliance A041702 (older untreated CLL): response-guided ibrutinib-venetoclax-obinutuzumab did not beat continuous ibrutinib-obinutuzumab (4-year PFS 69% vs 72%, HR 0.89).", "r": ["ASH:816"]},
   {"t": "Acalabrutinib-venetoclax versus venetoclax-obinutuzumab in untreated CLL: similar ORR (91.2% vs 90.7%) but far less undetectable MRD at 1 year (23.5% vs 83.1%).", "r": ["ASH:540"]},
   {"t": "Untreated mantle cell lymphoma: zanubrutinib plus rituximab beat bendamustine-rituximab (PFS HR 0.57; 4-year PFS 62.4% vs 46.2%) with similar grade 3 toxicity.", "r": ["ASH:6"]},
   {"t": "Supportive care in CLL: primary IVIG prophylaxis for hypogammaglobulinaemia halved major infections (11.3% vs 22.0%, Pro-SID); next-generation BTK inhibitors cut atrial fibrillation versus ibrutinib (RR 0.41, 3 phase 3 trials).", "r": ["ASH:108", "SOHO:CLL-1449"]},
   {"t": "Follicular lymphoma: 4 years of rituximab maintenance after BR added nothing over 2 years; fixed-duration mosunetuzumab plus polatuzumab gave CR 88.2% in untreated high-tumour-burden disease.", "r": ["ASH:1809", "ASH:168"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Compare fixed-duration and continuous targeted strategies for untreated CLL using the 2026 randomised data.",
   "a": ["FLAIR: MRD-guided ibrutinib-venetoclax beat FCR (7-year PFS 91.7% vs 45.3%, OS HR 0.26) (ASH 535).",
         "Older patients: adding venetoclax with response-guided stopping did not beat continuous ibrutinib-obinutuzumab (PFS HR 0.89) (ASH 816).",
         "Acalabrutinib-venetoclax gave much less undetectable MRD at 1 year than venetoclax-obinutuzumab (23.5% vs 83.1%) despite similar ORR (ASH 540).",
         "Toxicity choices: next-generation BTK inhibitors lower atrial fibrillation (RR 0.41) (SOHO CLL-1449); IVIG prophylaxis halves major infections in hypogammaglobulinaemia (ASH 108).",
         "Markers: IGLV3-21R110 loses its adverse effect with venetoclax-based therapy (ASH 3907)."],
   "r": ["ASH:535", "ASH:816", "ASH:540", "SOHO:CLL-1449", "ASH:108", "ASH:3907"]},
  {"k": "short", "q": "How can ctDNA, PET and frailty assessment refine management of DLBCL according to the 2026 abstracts?",
   "a": ["End-of-treatment ctDNA predicts PFS (HR 5.67) and adds to PET (ASH 5254).",
         "Interim PET4 positivity identifies 10-year PFS of 59% vs about 80% (ASH 1889).",
         "Superfrail older patients have 1-year PFS of 47%; age drives non-relapse death, not progression (ASH 3656, ASH 518)."],
   "r": ["ASH:5254", "ASH:1889", "ASH:3656", "ASH:518"]},
  {"k": "short", "q": "What changed for untreated mantle cell lymphoma at the 2026 conferences?",
   "a": ["Zanubrutinib-rituximab beat BR (PFS HR 0.57; 4-year PFS 62.4% vs 46.2%) (ASH 6).",
         "A meta-analysis confirmed frontline BTK-inhibitor regimens improve PFS over chemoimmunotherapy (HR 0.70) (ASH 5334)."],
   "r": ["ASH:6", "ASH:5334"]}
 ]
}

M["Hodgkin lymphoma"] = {
 "title": "Hodgkin lymphoma",
 "updates": {
  "diagnosis": [
   {"t": "HIV-associated Hodgkin lymphoma showed a distinct inflammatory profile, with very high TARC (1,320 pg/mL), soluble IL-2 receptor and ferritin.", "r": ["ASH:1773"]}
  ],
  "classification": [
   {"t": "A reproducible genomic axis divides classic Hodgkin lymphoma into mutation-dominant (CST 39%, STB 23%) and copy-number-dominant (CN913 15%, CN2P 5%) subtypes; the copy-number subtypes had worse PFS.", "r": ["ASH:1743"]},
   {"t": "PRAME was expressed in 69% of cases; PRAME-negative disease had inferior OS (HR 2.36 and 9.25 in two cohorts).", "r": ["ASH:401"]}
  ],
  "prognosis": [
   {"t": "In paediatric high-risk disease, failure to reach a major molecular response on ctDNA predicted relapse (HR 6.35); baseline ctDNA was not prognostic once metabolic tumour volume was known.", "r": ["ASH:1022"]},
   {"t": "FIL HD0801 at 15 years: OS 86% (93% under 40 vs 73% at 40 or over), second malignancy 13%; interim PET did not predict OS.", "r": ["ASH:1819"]}
  ],
  "treatment": [
   {"t": "Individual patient comparison of HD21 and S1826: BrECADD gave higher 3-year PFS than nivolumab-AVD (94.9% vs 90.6%, HR 0.58) with no OS difference and much more treatment-related morbidity (44% vs 11%); the PFS gap was confined to IPS 3 to 7.", "r": ["ASH:1021"]},
   {"t": "Radiotherapy can be omitted more often: RAFTING showed 90% disease-free at 37 months after ABVD without radiotherapy in early favourable disease, and routine consolidative RT did not reduce later salvage transplant.", "r": ["ASH:1023", "ASH:3589"]},
   {"t": "PD-1 safety: any immune-related adverse event in 45.7% and grade 3 or worse in 8.2% of patients across prospective trials.", "r": ["ASH:1827"]},
   {"t": "PD-1-based salvage before autologous transplant gave complete metabolic response 73% and transplant access 82%; prior brentuximab lowered response.", "r": ["ASH:1823"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Compare BrECADD and nivolumab-AVD for advanced-stage classic Hodgkin lymphoma, using the 2026 joint analysis and supporting data.",
   "a": ["3-year PFS 94.9% vs 90.6% (HR 0.58), no OS difference (ASH 1021).",
         "Treatment-related morbidity 44% vs 11% with BrECADD (ASH 1021).",
         "PFS benefit concentrated in IPS 3 to 7, so risk should guide choice (ASH 1021).",
         "Long-term costs of intensive therapy include second cancers (13% at 15 years in HD0801) (ASH 1819).",
         "PD-1 toxicity: irAEs in 45.7%, grade 3 or worse 8.2% (ASH 1827)."],
   "r": ["ASH:1021", "ASH:1819", "ASH:1827"]},
  {"k": "short", "q": "Describe the new molecular classification and biomarkers of classic Hodgkin lymphoma reported in 2026.",
   "a": ["Mutation- versus copy-number-dominant subtypes; copy-number subtypes have worse PFS (ASH 1743).",
         "PRAME-negative disease has inferior survival (ASH 401).",
         "ctDNA molecular response predicts relapse in paediatric high-risk disease (ASH 1022)."],
   "r": ["ASH:1743", "ASH:401", "ASH:1022"]}
 ]
}

M["Myeloma / plasma cell"] = {
 "title": "Myeloma and plasma cell disorders",
 "updates": {
  "diagnosis": [
   {"t": "Whole-body MRI was more sensitive than FDG PET-CT for staging (93.5% vs 74.8%), while PET-CT was more specific for response assessment (84.8% vs 62.5%).", "r": ["SOHO:MM-690"]},
   {"t": "124I-evuzamitide PET detected AL cardiac amyloidosis with 95% sensitivity, and splenic uptake separated AL (69%) from ATTR (0%).", "r": ["ASH:4496"]}
  ],
  "classification": [
   {"t": "A FISH-adapted IMS/IMWG 2025 genomic high-risk definition applied to 17.7% of patients, predicted OS (HR 1.54) and moved 20.3% of FISH high-risk patients to standard risk; isolated 1q gain still predicted OS (HR 1.45).", "r": ["ASH:2239"]},
   {"t": "A subtype-specific MGUS progression model beat the Mayo 2018 model for myeloma progression (C-index 0.77 vs 0.65).", "r": ["ASH:5714"]}
  ],
  "prognosis": [
   {"t": "Low tumour burden at cilta-cel infusion predicted better 30-month PFS (83.7% vs 58.4%) and much less CRS (52% vs 92%) and NRM.", "r": ["ASH:2272"]},
   {"t": "Each infection during BCMA bispecific therapy worsened PFS (HR 1.24 per infection, 1.43 per high-grade infection).", "r": ["ASH:2276"]}
  ],
  "treatment": [
   {"t": "MagnetisMM-5: elranatamab monotherapy beat daratumumab-pomalidomide-dexamethasone in relapsed myeloma (PFS HR 0.56; 36-month PFS 63.5% vs 41.1%).", "r": ["ASH:424"]},
   {"t": "Maintenance: daratumumab-lenalidomide improved 5-year PFS over observation in fit transplant-ineligible patients (68% vs 50%, HR 0.67, GEM2017FIT); 73% of D-VRd patients stopped daratumumab after sustained MRD negativity and only 4.2% progressed after stopping.", "r": ["ASH:5790", "ASH:111"]},
   {"t": "Mezigdomide-carfilzomib-dexamethasone dose optimisation: median PFS 18.0, 14.1 and 11.2 months by dose versus 7.4 with Kd, with more neutropenia at higher doses.", "r": ["ASH:5775"]},
   {"t": "Bispecific safety: prophylactic tocilizumab cut CRS (3% vs 42%; 21% vs 77% in aggressive relapse); early subcutaneous immunoglobulin lowered infections (IRR 0.40); stopping a bispecific for ongoing response did not shorten PFS.", "r": ["ASH:972", "ASH:2219", "ASH:3985", "ASH:845"]},
   {"t": "Lymphocyte-count-triggered pre-emptive steroids lowered parkinsonism after cilta-cel to 1.6%.", "r": ["ASH:272"]},
   {"t": "AL amyloidosis: in the CARES phase 3 trial anselamimab reduced all-cause mortality by 62% in kappa light-chain disease.", "r": ["SOHO:MM-218"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss the efficacy and safety of BCMA-directed bispecific antibodies in myeloma using the 2026 conference abstracts.",
   "a": ["Efficacy: elranatamab beat DPd (PFS HR 0.56; 36-month PFS 63.5% vs 41.1%) (ASH 424).",
         "CRS: prophylactic tocilizumab reduces CRS (3% vs 42%), including in aggressive relapse (ASH 972, ASH 2219).",
         "Infections: each infection worsens PFS (ASH 2276); early subcutaneous immunoglobulin lowers infection rate (IRR 0.40) (ASH 3985).",
         "Duration: stopping for ongoing response is feasible without PFS loss (ASH 845)."],
   "r": ["ASH:424", "ASH:972", "ASH:2219", "ASH:2276", "ASH:3985", "ASH:845"]},
  {"k": "short", "q": "What do the 2026 abstracts add to genomic risk classification and imaging in myeloma?",
   "a": ["FISH-adapted IMS/IMWG 2025 high risk predicts OS (HR 1.54) and reclassifies 20% of FISH high-risk patients (ASH 2239).",
         "WB-MRI is more sensitive for staging; PET-CT is more specific for response (SOHO MM-690).",
         "MGUS subtype-specific model outperforms Mayo 2018 (ASH 5714)."],
   "r": ["ASH:2239", "SOHO:MM-690", "ASH:5714"]},
  {"k": "short", "q": "How should MRD guide maintenance in myeloma according to 2026 data?",
   "a": ["DR maintenance improves 5-year PFS (68% vs 50%), most clearly in MRD-negative patients (77% vs 56%) (ASH 5790).",
         "Sustained MRD negativity allowed 73% to stop daratumumab, with 4.2% progressing afterwards (ASH 111)."],
   "r": ["ASH:5790", "ASH:111"]}
 ]
}
