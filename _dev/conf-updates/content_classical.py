C = {}

C["Sickle cell / hemoglobinopathy"] = {
 "title": "Sickle cell disease, thalassaemia and haemolytic anaemias",
 "updates": {
  "diagnosis": [
   {"t": "A rule-based algorithm for haemoglobin fractionation classified about 93% of samples correctly, with NPV 99% for sickle cell disease; most errors were HbS-beta+ misclassification.", "r": ["ASH:4701"]},
   {"t": "A point-of-care device (Gazelle) agreed moderately with HPLC for HbF monitoring (concordance 0.76, mean bias +5.3%) at a fraction of the cost.", "r": ["ASH:16"]},
   {"t": "Neurofilament light chain was higher with larger silent infarcts and with progression, a candidate blood marker of brain injury in sickle cell disease.", "r": ["ASH:180"]}
  ],
  "classification": [
   {"t": "Outpatient creatinine surveillance in children using KDIGO criteria found acute kidney injury in 16.5%, recurrent in 44.6%, and 74% outside known complication windows.", "r": ["ASH:6201"]}
  ],
  "prognosis": [
   {"t": "Hydroxyurea for at least a year slowed eGFR decline (+0.45 per year), while low Hb, low ferritin and hypertension predicted faster decline.", "r": ["ASH:13"]},
   {"t": "A practical integer score for residual life expectancy (Hb, WBC, admissions, ACS, stroke, CKD, pulmonary hypertension and treatment history) was validated; residual life expectancy was 28.8 years in HbSC vs 19.0 years in HbSS/HbSbeta0.", "r": ["ASH:2675"]},
   {"t": "Loss of hydroxyurea-induced HbF over time (35% of responders) was associated with more severe disease.", "r": ["ASH:4669"]}
  ],
  "treatment": [
   {"t": "Osivelotor raised Hb by 2.58 to 3.35 g/dL, and larger Hb rises were associated with fewer vaso-occlusive crises (rate ratio 0.64), easing concerns that a higher Hb raises viscosity-driven crises.", "r": ["ASH:4693", "ASH:1193"]},
   {"t": "Oral decitabine-tetrahydrouridine twice weekly raised Hb (+0.97 g/dL vs 0) and HbF versus placebo in a randomised phase 2 trial.", "r": ["EHA:S295"]},
   {"t": "Arginine in acute chest syndrome (START phase 3 subgroup) improved crisis resolution at 72 hours (48% vs 20%).", "r": ["ASH:2917"]},
   {"t": "Weekly dihydroartemisinin-piperaquine halved malaria admissions in African children with sickle cell anaemia compared with monthly sulfadoxine-pyrimethamine (104 vs 221 events).", "r": ["ASH:466"]},
   {"t": "Gene therapy with lovo-cel gave fewer severe vaso-occlusive events than allogeneic transplant (13% vs 27%) and reduced opioid use (76% to 36%).", "r": ["EBMT:P296"]},
   {"t": "Thalassaemia: low-dose hydroxyurea with thalidomide raised Hb by 1.6 g/dL, with major response more likely when XmnI was present (92.6% vs 66.7%); luspatercept responses were lower in beta0/beta0 genotypes. A national transplant programme in India reported 2-year OS 91%.", "r": ["ASH:2895", "ASH:1085", "ASH:305"]},
   {"t": "Complement and autoimmune haemolysis: self-administered crovalimab kept haemolysis controlled in PNH over 3 years; rituximab in warm AIHA gave 5-year treatment-free durable response 58.2%; delayed sutimlimab doses in cold agglutinin disease led to haemoglobin falls in half of patients.", "r": ["ASH:3177", "ASH:4784", "ASH:2875"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss disease-modifying therapy in sickle cell disease in light of the 2026 conference abstracts, including hydroxyurea, new agents and curative options.",
   "a": ["Hydroxyurea protects kidneys (slower eGFR decline) and lowers endocrinopathy; loss of HbF response over time marks more severe disease (ASH 13, ASH 4669).",
         "Osivelotor raises Hb by about 3 g/dL and higher Hb went with fewer crises (ASH 4693, ASH 1193).",
         "Oral decitabine-THU raises HbF and Hb versus placebo (EHA S295).",
         "Gene therapy (lovo-cel) gives fewer severe vaso-occlusive events than allogeneic transplant (EBMT P296).",
         "In Africa, weekly dihydroartemisinin-piperaquine prophylaxis halves malaria admissions (ASH 466)."],
   "r": ["ASH:13", "ASH:4669", "ASH:4693", "ASH:1193", "EHA:S295", "EBMT:P296", "ASH:466"]},
  {"k": "short", "q": "Outline new diagnostic and monitoring tools for sickle cell disease reported in 2026.",
   "a": ["Haemoglobin fractionation algorithm: about 93% correct, NPV 99% (ASH 4701).",
         "Point-of-care HbF device: moderate agreement with HPLC at lower cost (ASH 16).",
         "Neurofilament light chain tracks silent infarct burden and progression (ASH 180).",
         "KDIGO-based outpatient creatinine surveillance uncovers frequent, recurrent AKI in children (ASH 6201)."],
   "r": ["ASH:4701", "ASH:16", "ASH:180", "ASH:6201"]},
  {"k": "short", "q": "Summarise 2026 updates in complement-mediated and autoimmune haemolytic anaemias.",
   "a": ["Crovalimab self-administration keeps haemolysis control in PNH at 3 years (ASH 3177).",
         "Rituximab in warm AIHA: 58.2% treatment-free durable response at 5 years; re-treatment works in most relapses (ASH 4784).",
         "Sutimlimab dose delays cause haemoglobin falls and complement reactivation in cold agglutinin disease (ASH 2875)."],
   "r": ["ASH:3177", "ASH:4784", "ASH:2875"]}
 ]
}

C["Platelets / ITP / bleeding"] = {
 "title": "Immune thrombocytopenia, TTP and bleeding disorders",
 "updates": {
  "diagnosis": [
   {"t": "One-stage and chromogenic FVIII assays disagreed by more than 25% in 62.7% of people with haemophilia A; 15.7% had a normal one-stage but low chromogenic result, and 3 of 16 carriers were reclassified.", "r": ["ASH:4806"]},
   {"t": "Estimated pulse wave velocity predicted death in TTP (AUC 0.856; NPV 96.7% at 9.9 m/s) but not relapse.", "r": ["ASH:1313"]}
  ],
  "classification": [],
  "prognosis": [
   {"t": "In immune TTP, untreated ADAMTS13 relapse during remission led to clinical relapse in 77%, and longer time below 20% correlated with relapse.", "r": ["ASH:1317"]},
   {"t": "Caplacizumab exacerbations occurred in 11.1%, three quarters after stopping without ADAMTS13 guidance.", "r": ["ASH:182"]}
  ],
  "treatment": [
   {"t": "First-line ITP with moderate to severe bleeding: IVIG plus high-dose dexamethasone was inferior to IVIG plus prednisone (day-28 response 43.4% vs 63.7%, rescue 30.1% vs 5.2%).", "r": ["ASH:25"]},
   {"t": "Hetrombopag plus high-dose dexamethasone raised 26-week sustained response in newly diagnosed ITP (50.0% vs 18.8%).", "r": ["ASH:876"]},
   {"t": "Terbutaline, a cheap beta2-agonist, doubled response in a randomised phase 2 ITP trial (50.9% vs 25.9%; sustained 40.7% vs 14.8%).", "r": ["ASH:1239"]},
   {"t": "Rilzabrutinib: 66% kept a platelet response after stopping; across BTK inhibitors in ITP the pooled ORR was 39.3%.", "r": ["ASH:1241", "SOHO:CT-1462"]},
   {"t": "Immune TTP: early rituximab was linked to lower mortality (HR 0.53); early caplacizumab gave faster response and shorter stay but more bleeding.", "r": ["ASH:1088", "ASH:1087"]},
   {"t": "Haemophilia: lifetime inhibitor incidence was 43.1% with emicizumab-only prophylaxis in a model, lower with timed factor exposure (29.3%); emicizumab during low-dose immune tolerance gave median ABR 0.43; fitusiran at the antithrombin-based dose gave median ABR 3.7.", "r": ["ASH:1074", "ASH:1286", "ASH:3041"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss first-line and subsequent therapy for immune thrombocytopenia using the 2026 conference abstracts.",
   "a": ["Bleeding patients: IVIG plus prednisone beat IVIG plus high-dose dexamethasone for day-28 response (63.7% vs 43.4%) (ASH 25).",
         "Adding hetrombopag to high-dose dexamethasone raises sustained response (50.0% vs 18.8%) (ASH 876).",
         "Low-cost option: terbutaline doubled response in a phase 2 trial (ASH 1239).",
         "BTK inhibition: rilzabrutinib responses often persist after stopping (66%); pooled BTK-inhibitor ORR 39.3% (ASH 1241, SOHO CT-1462)."],
   "r": ["ASH:25", "ASH:876", "ASH:1239", "ASH:1241", "SOHO:CT-1462"]},
  {"k": "short", "q": "What do the 2026 abstracts teach about ADAMTS13 monitoring and treatment choices in immune TTP?",
   "a": ["Untreated ADAMTS13 relapse leads to clinical relapse in 77% (ASH 1317).",
         "Stopping caplacizumab without ADAMTS13 guidance caused most exacerbations (ASH 182).",
         "Early rituximab is linked to lower mortality (HR 0.53); early caplacizumab speeds response but adds bleeding (ASH 1088, ASH 1087)."],
   "r": ["ASH:1317", "ASH:182", "ASH:1088", "ASH:1087"]},
  {"k": "short", "q": "Why does the choice of FVIII assay matter in haemophilia A and carriers?",
   "a": ["Discrepancy over 25% in 62.7%; one-stage usually higher than chromogenic (ASH 4806).",
         "15.7% normal by one-stage but low by chromogenic, and 3 of 16 carriers reclassified, which changes bleeding-risk counselling (ASH 4806)."],
   "r": ["ASH:4806"]}
 ]
}

C["Aplastic anemia / marrow failure"] = {
 "title": "Aplastic anaemia and bone marrow failure",
 "updates": {
  "diagnosis": [
   {"t": "AI models for severe aplastic anaemia diagnosis reported high accuracy (morphology CNN AUC 0.99; CBC-based machine learning AUC 0.92 to 0.936) in a systematic review, still mostly retrospective.", "r": ["SOHO:MDS-098"]},
   {"t": "A statewide multidisciplinary marrow-failure service reclassified 15% of referred adults.", "r": ["ASH:6137"]}
  ],
  "classification": [],
  "prognosis": [
   {"t": "Clone size, PIGA mosaicism and disease severity predicted progression to PNH in aplastic anaemia (C-index about 0.87 to 0.88).", "r": ["ASH:1390"]},
   {"t": "RACE at 5 years: adding eltrombopag to ATG and ciclosporin did not change OS (80% vs 76%); age over 40 predicted death (HR 8.05) and relapse.", "r": ["ASH:350"]}
  ],
  "treatment": [
   {"t": "Moderate aplastic anaemia (EMAA phase 3, placebo controlled): eltrombopag plus ciclosporin doubled trilineage response at week 24 (71.4% vs 42.5%).", "r": ["EHA:S184"]},
   {"t": "Sirolimus after response to immunosuppression did not significantly reduce relapse (17% vs 26%).", "r": ["ASH:349"]},
   {"t": "Hetrombopag added to IST did not improve 6-month CR in children with severe aplastic anaemia (59.3% vs 62.9%).", "r": ["EHA:PF708"]},
   {"t": "Romiplostim plus ciclosporin in non-severe disease with severe thrombocytopenia gave ORR 73.2% at week 12, with most responses kept after stopping.", "r": ["ASH:1396"]},
   {"t": "Telomere biology disorders: low-dose danazol gave haematological response in about half at 6 months, with frequent relapse; routine marrow surveillance had a very low yield (0.9%).", "r": ["ASH:3184", "ASH:3185"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss the role of thrombopoietin receptor agonists in aplastic anaemia according to the 2026 abstracts.",
   "a": ["Severe AA: RACE 5-year data show no OS gain from eltrombopag added to hATG-ciclosporin; age over 40 dominates outcome (ASH 350).",
         "Moderate AA: eltrombopag plus ciclosporin doubles week-24 trilineage response (EHA S184).",
         "Children with severe AA: hetrombopag did not improve 6-month CR (EHA PF708).",
         "Non-severe AA: romiplostim plus ciclosporin ORR 73.2%, durable off drug (ASH 1396).",
         "Clonal follow-up: PNH progression predicted by clone size and PIGA mosaicism (ASH 1390)."],
   "r": ["ASH:350", "EHA:S184", "EHA:PF708", "ASH:1396", "ASH:1390"]},
  {"k": "short", "q": "What did 2026 abstracts report about telomere biology disorders?",
   "a": ["Low-dose danazol: about 50% response at 6 months, relapse common (ASH 3184).",
         "Routine marrow surveillance yield 0.9%; 5-year myeloid neoplasm incidence 2.3% (ASH 3185)."],
   "r": ["ASH:3184", "ASH:3185"]}
 ]
}

C["Anemia / iron / red cell"] = {
 "title": "Anaemia, iron and red cell disorders",
 "updates": {
  "diagnosis": [
   {"t": "Physiologically derived ferritin thresholds for iron deficiency were about 26 to 30 ug/L in women under 50 and higher (about 46 to 65) in women 50 or older.", "r": ["ASH:4644"]},
   {"t": "Screening reproductive-age women at ferritin below 50 rather than 30 ug/L was cost-effective in 99.5% of model iterations.", "r": ["ASH:2611"]},
   {"t": "Only 11.4% of patients with cancer-associated anaemia were evaluated for iron deficiency.", "r": ["ASH:4652"]}
  ],
  "classification": [],
  "prognosis": [
   {"t": "In a 597-patient AIHA registry, age 60 or over (HR 3.04), steroid resistance (HR 2.45), opportunistic infection and Hb below 6 g/dL predicted death.", "r": ["EHA:PF1291"]},
   {"t": "Transfusion burden was the main modifiable driver of clinically significant alloimmunisation in haemolytic anaemias.", "r": ["EHA:PF1336"]}
  ],
  "treatment": [
   {"t": "IV ferumoxytol in pregnancy (EASI-A, randomised) gave larger Hb gains at 30 to 90 days and more anaemia resolution at 90 days (79.4% vs 46.9%) than oral iron.", "r": ["ASH:858"]},
   {"t": "IV iron in heart failure did not raise infection (RR 1.01) and cut 12-month heart-failure admissions (RR 0.69); before cardiac surgery it reduced transfusion (OR 0.79).", "r": ["ASH:2890", "ASH:2891"]},
   {"t": "Nipocalimab in warm AIHA (ENERGY phase 2/3) gave durable Hb response in 24% vs 8% with placebo.", "r": ["EHA:S300"]},
   {"t": "Treating iron deficiency in cancer-associated anaemia improved response (65.3% vs 38.1%, adjusted RR 1.45).", "r": ["ASH:4652"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss the diagnosis and treatment of iron deficiency in women and pregnancy using the 2026 abstracts.",
   "a": ["Ferritin thresholds: physiological cut-offs about 26 to 30 ug/L in women under 50 (ASH 4644); screening at below 50 ug/L is cost-effective (ASH 2611).",
         "Pregnancy: IV ferumoxytol resolves anaemia more often by 90 days than oral iron (79.4% vs 46.9%) (ASH 858).",
         "Early-pregnancy IV iron: infusion reactions 7%, Hb +1.2 g/dL, no miscarriages reported (ASH 6224).",
         "Late-pregnancy IV iron was associated with more caesarean section and postpartum haemorrhage in a real-world cohort, so timing deserves study (ASH 6225)."],
   "r": ["ASH:4644", "ASH:2611", "ASH:858", "ASH:6224", "ASH:6225"]},
  {"k": "short", "q": "Summarise 2026 updates on warm autoimmune haemolytic anaemia.",
   "a": ["Nipocalimab: durable Hb response 24% vs 8% placebo (EHA S300).",
         "Registry predictors of death: age 60 or more, steroid resistance, opportunistic infection, Hb below 6 g/dL (EHA PF1291).",
         "Rituximab gives 58.2% durable treatment-free response at 5 years (ASH 4784)."],
   "r": ["EHA:S300", "EHA:PF1291", "ASH:4784"]}
 ]
}

C["Thrombosis / anticoagulation"] = {
 "title": "Thrombosis and anticoagulation",
 "updates": {
  "diagnosis": [
   {"t": "Real-time AI screening of health records flagged undiagnosed thrombotic microangiopathy; after language-model review 6 primary TMAs were confirmed (PPV 21.4%).", "r": ["ASH:3080"]},
   {"t": "22.4% of inherited thrombophilia tests were done at biologically unreliable times, and some led to unnecessary lifelong anticoagulation.", "r": ["EHA:PS2483"]}
  ],
  "classification": [
   {"t": "Mandatory electronic VTE risk assessment, sustained for 6 years, reduced the share of medical inpatients classed high risk (90% to 38%) and pharmacological prophylaxis (77% to 47%).", "r": ["ASH:1070"]}
  ],
  "prognosis": [
   {"t": "After stopping anticoagulation for cancer-associated thrombosis in remission, recurrent VTE was 3.34 per 100 patient-years (4.8% at 12 months).", "r": ["ASH:1334"]},
   {"t": "Breakthrough VTE on anticoagulation carries high risk: second VTE 33.3, major bleeding 27.8 and death 77.0 per 100 patient-years.", "r": ["ASH:3091"]}
  ],
  "treatment": [
   {"t": "Cancer-associated VTE: DOACs reduced recurrence versus LMWH (RR 0.67) with more clinically relevant non-major bleeding (RR 1.60); in upper GI cancers DOACs caused more bleeding without clear recurrence benefit.", "r": ["ASH:3096", "ASH:4855"]},
   {"t": "Primary apixaban prophylaxis in haematological malignancy (post hoc subgroup) did not show benefit and had more bleeding and deaths numerically.", "r": ["ASH:479"]},
   {"t": "Antiphospholipid syndrome: rivaroxaban remained inferior to warfarin in triple-positive disease.", "r": ["ASH:1322"]},
   {"t": "Paediatric VTE: rivaroxaban showed less recurrence than enoxaparin in real-world use (1.5% vs 9.4%, not significant) with similar bleeding.", "r": ["ASH:3088"]},
   {"t": "IVC filters in malignancy-associated VTE lowered PE (OR 0.65) but raised DVT (OR 2.08) without survival benefit.", "r": ["ASH:1327"]}
  ]
 },
 "essays": [
  {"k": "long", "q": "Discuss anticoagulant choice and duration for cancer-associated thrombosis using the 2026 abstracts.",
   "a": ["DOACs lower recurrence versus LMWH (RR 0.67) at the cost of more non-major bleeding (RR 1.60) (ASH 3096).",
         "Upper GI cancers: DOACs cause more bleeding without clear recurrence benefit, so LMWH may be preferred (ASH 4855).",
         "Stopping in remission: recurrence 3.34 per 100 patient-years (ASH 1334).",
         "Breakthrough VTE has high mortality, and escalating intensity has no proven benefit (ASH 3091).",
         "IVC filters reduce PE but increase DVT, with no survival gain (ASH 1327)."],
   "r": ["ASH:3096", "ASH:4855", "ASH:1334", "ASH:3091", "ASH:1327"]},
  {"k": "short", "q": "What pitfalls in thrombophilia testing and VTE risk assessment were reported in 2026?",
   "a": ["22.4% of inherited thrombophilia tests were done at unreliable times, leading to inappropriate lifelong anticoagulation in some (EHA PS2483).",
         "Mandatory electronic risk assessment reduced overuse of prophylaxis over 6 years (ASH 1070)."],
   "r": ["EHA:PS2483", "ASH:1070"]}
 ]
}
