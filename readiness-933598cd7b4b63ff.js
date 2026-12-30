/* Hematology Academy: exam readiness bar and exam-relevance tags.
   Source: _dev/readiness (build.py writes readiness-<h>.js and readiness-terms-<h>.json).
   What it does, all on the member's own device:
   - tags each loaded question by exam, official blueprint area and yield (A, B, C);
   - picks each exam's fast-track set: the highest-yield questions, spread across the blueprint by weight,
     one per topic;
   - shows a small "Exam readiness" button on the bank screens and a panel with progress toward the
     fast-track, minimum and recommended volumes, percent correct, mock scores against the target and
     the hours left.
   The figures are estimates from each exam's official blueprint, published pass rates and studies of
   question-bank use. They are not a pass guarantee, and the panel says so. Reads the app's own profile
   store (tabank.profiles.v1) and never writes to it. */
(function () {
  if (window.__haReadyLoaded) return; window.__haReadyLoaded = 1;
  var TERMS_URL = "./readiness-terms-363720a8536ab935.json";
  var PER_Q_MIN = 3.5;

  // Official blueprint weights (midpoints of the published ranges, or question counts out of 200).
  var BP = {
    usmle1: { HUMDEV: 2, BLOOD: 11, NERV_BEHAV: 12, MSK: 10, CV: 9, RESP_RENAL: 13, GI: 8, REPRO_ENDO: 14, MULTI: 10, BIOSTAT: 5, SOCIAL: 7.5 },
    usmle2: { SOCIAL: 12.5, RENAL_REPRO: 10, CV: 9, MSK: 9, BEHAV: 7.5, BLOOD: 7.5, GI: 7.5, NERV: 7.5, RESP: 7.5, MULTI: 6, ENDO: 5, PREG: 5, BIOSTAT: 4, HUMDEV: 3 },
    usmle3: { HUMDEV: 2, BLOOD: 7, BEHAV: 5, NERV: 9, SKIN: 5, MSK: 6, CV: 10, RESP: 9, GI: 7, RENAL: 5, PREG: 8, ENDO: 6, BIOSTAT: 12, SOCIAL: 8 },
    mrcp1: { 'Cardiology': 14, 'Clinical pharmacology': 15, 'Clinical sciences': 25, 'Dermatology': 8, 'Endocrinology': 14, 'Gastroenterology': 14, 'Geriatric medicine': 8, 'Haematology': 10, 'Infectious diseases': 14, 'Neurology': 14, 'Oncology': 5, 'Medical ophthalmology': 4, 'Palliative medicine': 4, 'Psychiatry': 9, 'Renal medicine': 14, 'Respiratory medicine': 14, 'Rheumatology': 14 },
    mrcp2: { 'Cardiology': 19, 'Clinical pharmacology': 18, 'Dermatology': 9, 'Endocrinology': 19, 'Gastroenterology': 19, 'Geriatric medicine': 9, 'Haematology': 9, 'Infectious diseases': 19, 'Medical ophthalmology': 3, 'Neurology': 17, 'Oncology': 6, 'Palliative medicine': 3, 'Psychiatry': 3, 'Renal medicine': 19, 'Respiratory medicine': 19, 'Rheumatology': 9 },
    abh: { 'Neoplastic disorders': 35, 'Coagulation': 27, 'Hematopoietic system': 25, 'Cellular therapy': 8, 'Transfusion medicine': 5 },
    frcpath: { 'Blood transfusion': 25, 'General haematology': 25, 'Haematological oncology': 25, 'Haemostasis and thrombosis': 25 },
    eha: { 'Non-malignant haematology': 21, 'Myeloid malignancies': 20, 'Lymphoid and plasma cell disorders': 23, 'Treatment': 13, 'Laboratory diagnosis': 12, 'Thrombosis and haemostasis': 10, 'Transfusion medicine': 10, 'General skills': 8 },
    // EBMT publishes no weights: equal shares across the transplant syllabus areas.
    ebmt: { 'Indications': 1, 'Donor, HLA and graft': 1, 'Conditioning': 1, 'GVHD': 1, 'Infections': 1, 'Complications and late effects': 1, 'Cellular therapy': 1 }
  };
  // Haematology exams draw on these source groups in the Exam hub; 'own' groups are the exam's core sources.
  var HG = {"frcpath":{"groups":["ASH Image Bank (written)","Bain lymphoid atlas (book 10)","Bain myeloid atlas (book 11)","Morphology","CH · LearnHaem: FRCPath morphology","HaemBase full conversion","HaemBase topic pages","CH · HaemBase FRCPath Part 1 MCQ/EMQ (supplied)","CH · HaemBase essay questions as MCQ (derived)","CH · LearnHaem: FRCPath transfusion","CH · LearnHaem: Anaemia","CH · LearnHaem: haematopoiesis and coagulation tests","CH · Hematomorph FRCPath Part 1 questions","ACE stems (my answers)","ACE blueprint","CH · Postgraduate Review MCQs in Hematology (supplied)"],"own":["HaemBase full conversion","HaemBase topic pages","CH · HaemBase FRCPath Part 1 MCQ/EMQ (supplied)","CH · HaemBase essay questions as MCQ (derived)","CH · LearnHaem: FRCPath transfusion","CH · LearnHaem: Anaemia","CH · LearnHaem: haematopoiesis and coagulation tests","CH · Hematomorph FRCPath Part 1 questions"]},"eha":{"groups":["ASH Image Bank (written)","Morphology","CH · LearnHaem: FRCPath morphology","CH · EHA deck cases","CH · EHA quiz (user deck)","CH · EHA Learning Mondays","EHA transplant","CH · Hematomorph FRCPath Part 1 questions","ASH Education Books 2024-2026","SAP 9 full conversion","ACE stems (my answers)","CH · SAP 9 original SBAs","HaemBase full conversion","BHS course 2026","CH · 12 SAP 9th edition Q&A (supplied)","HaemBase topic pages","BHS 2026 full conversion","CH · LearnHaem: FRCPath transfusion","SAP chapters","CH · HaemBase FRCPath Part 1 MCQ/EMQ (supplied)","CH · Sickle cell course","Thin topics (SAP and review series)","ACE blueprint","CH · HaemBase essay questions as MCQ (derived)","CH · Additional sources (BHS 2024 decks)","CH · Thalassaemia course","CH · LearnHaem: Anaemia","CH · LearnHaem: haematopoiesis and coagulation tests"],"own":["CH · EHA deck cases","CH · EHA quiz (user deck)","CH · EHA Learning Mondays","EHA transplant"]},"ebmt":{"groups":["M4 EBMT Handbook","M3 Chimera course","M1 ASTCT Fundamentals","CAR-T Handbook","M2 EBMT exam prep","M5 EBMT papers","ASH transplant","EHA transplant","Course transplant"],"own":["M4 EBMT Handbook","M3 Chimera course","M1 ASTCT Fundamentals","CAR-T Handbook","M2 EBMT exam prep","M5 EBMT papers"]},"abh":{"groups":["ASH Education Books 2024-2026","SAP 9 full conversion","CH · SAP 9 original SBAs","CH · 12 SAP 9th edition Q&A (supplied)","SAP chapters","CH · 04 Thrombosis and hemostasis","CH · 03 Anemia and iron disorders","CH · 01 Laboratory hematology and cellular therapy","CH · 07 Coagulation testing","CH · 02 Consultative hematology I","Thin topics (SAP and review series)"],"own":["ASH Education Books 2024-2026","SAP 9 full conversion","CH · SAP 9 original SBAs","CH · 12 SAP 9th edition Q&A (supplied)","SAP chapters"]}};
  var HLEX = {
    neo: /leuka?emi|lymphom|myeloma|myelodysplas|\bmds\b|myeloprolif|polycyth[a]?emia vera|essential thrombocyth|myelofibros|\bcml\b|\bcll\b|\baml\b|\ball\b|blast|amyloid|waldenstr|hodgkin|histiocyt|mastocyt|plasma cell|mgus|t-cell|b-cell|neoplas/g,
    myeloid: /\baml\b|myeloid|myelodysplas|\bmds\b|myeloprolif|\bcml\b|myelofibros|polycyth[a]?emia vera|essential thrombocyth|mastocyt|eosinophilic|cmml|apl\b|promyelocyt/g,
    lymphoid: /lymphom|\bcll\b|\ball\b|lymphoblast|myeloma|plasma cell|amyloid|waldenstr|hodgkin|mgus|t-cell|b-cell/g,
    coag: /coagul|bleed|ha?emophil|von willebrand|thrombos|thrombo-?embol|anticoag|heparin|warfarin|doac|apixaban|rivaroxaban|\bdic\b|platelet function|factor (?:v|vii|viii|ix|x|xi|xiii)\b|antiphospholipid|\bvte\b|embol|fibrinogen/g,
    hemato: /ana?emi|iron|ferritin|b12|folate|ha?emoly|sickle|thalass|g6pd|spherocyt|aplastic|neutropen|thrombocytopen|\bitp\b|\bttp\b|\bpnh\b|porphyri|ha?emochromat|marrow failure|red cell|eosinophil|leukocyt|reticulocyt/g,
    cell: /transplant|\bhsct\b|stem cell|car[- ]?t\b|\bgvhd\b|graft|conditioning|donor|engraft|chimer|\bdli\b/g,
    transf: /transfus|blood product|plasma exchange|alloimmun|crossmatch|ha?emovigil|refractor|\btrali\b|\btaco\b|rh\s?d|\babo\b|red cell antibod|irradiat/g,
    lab: /flow cytometr|immunophenotyp|cytogenet|karyotyp|\bfish\b|\bpcr\b|sequencing|\bngs\b|mutation|morpholog|blood film|smear|aspirate|trephine|stain|assay/g,
    treat: /chemotherap|regimen|dose|drug|inhibitor|antibody therap|bispecific|maintenance|first-line|second-line|response to/g,
    skills: /ethic|consent|communicat|clinical trial|statistic|guideline|quality|audit|palliat/g,
    tx_ind: /indication|\baml\b|\ball\b|\bmds\b|myeloma|lymphom|aplastic|thalass|sickle|immunodefic|autoimmun/g,
    tx_donor: /\bhla\b|donor|haplo|cord blood|graft source|mobili[sz]|apheres|cd34|matched|mismatch|registry/g,
    tx_cond: /conditioning|myeloablat|reduced.intensity|busulf|melphalan|\btbi\b|total body|fludarab|treosulf|cyclophosph|atg\b/g,
    tx_gvhd: /\bgvhd\b|graft.versus.host|ptcy|ruxolit|steroid.refract|immunosuppress|tacrolimus|ciclosporin|cyclosporin|methotrexate/g,
    tx_inf: /cmv|ebv|aspergill|fung|viral|infection|prophylax|vaccin|letermovir|neutropenic fever|adenovir/g,
    tx_comp: /\bvod\b|\bsos\b|veno.occlusive|\btma\b|engraftment|graft failure|relapse|late effect|fertility|second(?:ary)? malign|chimerism/g,
    tx_cell: /car[- ]?t\b|\bcrs\b|cytokine release|icans|\bdli\b|nk cell|cellular therap|t.cell therap/g
  };
  var HAREA = {
    abh: { neo: 'Neoplastic disorders', coag: 'Coagulation', hemato: 'Hematopoietic system', cell: 'Cellular therapy', transf: 'Transfusion medicine' },
    frcpath: { neo: 'Haematological oncology', cell: 'Haematological oncology', coag: 'Haemostasis and thrombosis', hemato: 'General haematology', lab: 'General haematology', transf: 'Blood transfusion' },
    eha: { hemato: 'Non-malignant haematology', myeloid: 'Myeloid malignancies', lymphoid: 'Lymphoid and plasma cell disorders', cell: 'Treatment', treat: 'Treatment', lab: 'Laboratory diagnosis', coag: 'Thrombosis and haemostasis', transf: 'Transfusion medicine', skills: 'General skills' },
    ebmt: { tx_ind: 'Indications', tx_donor: 'Donor, HLA and graft', tx_cond: 'Conditioning', tx_gvhd: 'GVHD', tx_inf: 'Infections', tx_comp: 'Complications and late effects', tx_cell: 'Cellular therapy' }
  };
  // A question that asks which test or finding settles it counts toward laboratory diagnosis where the exam has that area.
  var ASK_LAB = /\b(which|what) (test|investigation|finding|stain|assay)|confirm|diagnostic|flow cytometr|karyotyp|blood film|marrow (aspirate|biopsy|trephine)/i;
  function hArea(ex, q) { var map = HAREA[ex], t = textOf(q), b = null, v = 0, lab = map.lab && ASK_LAB.test(String(q.ask || '')) ? 2 : 0; for (var k in map) { var m = t.match(HLEX[k]); var n = (m ? m.length : 0) + (k === 'lab' ? lab : 0); if (n > v) { v = n; b = k; } } return b ? { a: map[b], hits: v } : null; }
  var AREA_NAME = { HUMDEV: 'Human development', BLOOD: 'Blood and immune', NERV_BEHAV: 'Nervous system and behaviour', MSK: 'Musculoskeletal and skin', CV: 'Cardiovascular', RESP_RENAL: 'Respiratory and renal', GI: 'Gastrointestinal', REPRO_ENDO: 'Reproductive and endocrine', MULTI: 'Multisystem', BIOSTAT: 'Biostatistics and epidemiology', SOCIAL: 'Ethics, communication, patient safety', RENAL_REPRO: 'Renal and reproductive', BEHAV: 'Behavioural health', NERV: 'Nervous system', RESP: 'Respiratory', ENDO: 'Endocrine', PREG: 'Pregnancy', SKIN: 'Skin', RENAL: 'Renal and male reproductive' };

  // Per exam: fast-track set (the shortest path), minimum and recommended volumes, mock target.
  var EX = [
    { id: 'usmle1', name: 'USMLE Step 1', fast: 2000, min: 3000, rec: 4000, target: 70, mockH: 8, terms: 'step1' },
    { id: 'usmle2', name: 'USMLE Step 2 CK', fast: 1800, min: 2500, rec: 3000, target: 70, mockH: 9, terms: 'step2ck' },
    { id: 'usmle3', name: 'USMLE Step 3', fast: 1200, min: 1500, rec: 1925, target: 70, mockH: 7, terms: 'step3', note: 'Case simulations (Day 2) are not in this app yet.' },
    { id: 'mrcp1', name: 'MRCP Part 1', fast: 1500, min: 3000, rec: 4000, target: 70, mockH: 6, terms: 'mrcp1' },
    { id: 'mrcp2', name: 'MRCP Part 2', fast: 1200, min: 2000, rec: 2500, target: 70, mockH: 6, terms: 'mrcp2' },
    { id: 'abh', name: 'ABIM Hematology', fast: 1000, min: 1500, rec: 2500, target: 70, mockH: 10, heme: 'ch' },
    { id: 'frcpath', name: 'FRCPath Haematology Part 1', fast: 1000, min: 1500, rec: 2500, target: 70, mockH: 3, heme: 'ch', note: 'Paper 2 only. Paper 1 is four essays.' },
    { id: 'eha', name: 'EHA European Hematology Exam', fast: 800, min: 1000, rec: 1500, target: 70, mockH: 2.5, heme: 'ch' },
    { id: 'ebmt', name: 'EBMT Physicians Exam', fast: 500, min: 700, rec: 1000, target: 75, mockH: 2.5, heme: 'tx' }
  ];
  var BY = {}; EX.forEach(function (e) { BY[e.id] = e; });

  // ---------- subject areas ----------
  var LEX = {
    cardio: /heart|cardi|coronar|myocard|angina|arrhythm|atrial|ventric|valv|mitral|aortic|murmur|pericard|endocard|ecg|hypertens|blood pressure|statin|infarct|tachycard|bradycard|troponin|aneurysm|atheroscl|digoxin|syncope|claudication/g,
    resp: /lung|pulmon|asthma|copd|bronch|pneumon|pleur|respirat|airway|alveol|spirometr|sarcoid|emphysema|cystic fibrosis|ventilat|hypox|pneumothorax|apnoea|apnea|trache|cough|dyspn/g,
    renal: /kidney|renal|nephr|glomerul|urin|bladder|ureter|dialys|creatinine|proteinuria|haematuria|hematuria|hyperkal|hyponatr|hypernatr|acidosis|alkalosis|diuretic|prostat/g,
    gi: /liver|hepat|biliar|gallbladder|cholecyst|pancrea|bowel|colon|colitis|crohn|coelia|celiac|oesoph|esophag|stomach|gastr|duoden|ileum|rectal|appendic|cirrhosis|jaundice|ascites|dysphagia|diarrh|constipat|hernia|peptic|pylori|diverticul/g,
    endo: /thyroid|diabet|insulin|glucose|hba1c|adrenal|cortisol|cushing|addison|pituitar|prolactin|acromegal|growth hormone|parathyroid|hypercalc|hypocalc|vitamin d|ph[a]?eochromo|aldoster|hypoglyc|ketoacid|obesity|lipid|cholesterol|osteopor/g,
    repro: /pregnan|obstet|gestation|placent|labou?r\b|eclamp|postpartum|fetal|foetal|uter|ovar|cervi|menstru|amenorr|contracep|infertil|endometri|vagin|vulv|breast|testic|scrot|erectile|ectopic|miscarr|antenatal/g,
    preg: /pregnan|obstet|gestation|placent|labou?r\b|eclamp|postpartum|fetal|foetal|ectopic|miscarr|antenatal|trimester/g,
    neuro: /neuro|brain|stroke|cerebr|seizure|epilep|migraine|headache|dementia|alzheimer|parkinson|multiple sclerosis|myasthen|guillain|spinal cord|cranial nerve|meningit|encephal|aphasia|ataxia|tremor|subarachnoid|intracranial|retina|vision|visual|\beye|ocular|glaucoma|cataract|uveitis|hearing|vertigo|tinnitus|nystagmus/g,
    psych: /depress|anxiety|schizo|psychos|bipolar|mania|suicid|panic|obsessive|ptsd|personality disorder|eating disorder|anorexia nervosa|bulimia|substance|withdrawal|delirium|antipsychotic|antidepress|ssri|lithium|adhd|autism|insomnia|somat/g,
    msk: /arthrit|joint|rheumat|gout|lupus|scleroderma|sj[oö]gren|ankylosing|spondyl|polymyalg|myositis|fibromyalg|fracture|tendon|ligament|skeletal|back pain|carpal tunnel/g,
    skin: /skin|derma|rash|eczema|psoria|melanoma|acne|urticaria|pemphig|blister|alopecia|naevus|nevus|cellulitis|hyperhidrosis/g,
    heme: /anaemi|anemi|haem|platelet|thrombocyt|coagul|bleeding|thromb|anticoag|warfarin|heparin|leuka?emi|lymphom|myeloma|myelodysplas|neutropen|sickle|thalass|ferritin|transfus|marrow|splen|polycyth|immunodefic|immunoglobulin|complement|hypersensitiv|allerg|anaphyla|vaccin|autoimmun/g,
    multi: /infect|bacter|viral|virus|fung|parasit|malaria|hiv|sepsis|antibiot|antimicrob|tubercul|cancer|carcinoma|tumou?r|malignan|metasta|chemotherap|nutrition|vitamin|toxicity|poisoning|overdose/g,
    stats: /sensitivity|specificity|predictive value|likelihood ratio|odds ratio|relative risk|confidence interval|p.value|number needed|incidence|prevalence|bias|confound|randomi[sz]ed|cohort|case.control|study design|screening|statistic|epidemiolog/g,
    social: /consent|capacity|confidential|ethic|autonomy|disclos|advance directive|attorney|malpractice|negligen|candou?r|professional|medical error|patient safety|interpreter|surrogate|end.of.life|resuscitat|communicat|bad news/g,
    humdev: /embryo|developmental milestone|milestone|puberty|adolescen|ageing|aging|newborn|neonat|infant/g
  };
  function lexScores(t) { var s = {}; for (var k in LEX) { var m = t.match(LEX[k]); s[k] = m ? m.length : 0; } return s; }
  function best(s, keys) { var b = null, v = 0; keys.forEach(function (k) { if ((s[k] || 0) > v) { v = s[k]; b = k; } }); return b; }
  function textOf(q) { return (String(q.topic || '') + ' ' + String(q.ask || '') + ' ' + String(q.stem || '').slice(0, 600)).toLowerCase(); }

  var S1_CH = { 'Cardiovascular': 'CV', 'Gastrointestinal': 'GI', 'Hematology and Oncology': 'BLOOD', 'Immunology': 'BLOOD', 'Endocrine': 'REPRO_ENDO', 'Reproductive': 'REPRO_ENDO', 'Renal': 'RESP_RENAL', 'Respiratory': 'RESP_RENAL', 'Psychiatry': 'NERV_BEHAV', 'Neurology and Special Senses': 'NERV_BEHAV', 'Musculoskeletal, Skin and Connective Tissue': 'MSK', 'Multisystem processes and disorders': 'MULTI' };
  var S1_LEX = { cardio: 'CV', resp: 'RESP_RENAL', renal: 'RESP_RENAL', gi: 'GI', endo: 'REPRO_ENDO', repro: 'REPRO_ENDO', neuro: 'NERV_BEHAV', psych: 'NERV_BEHAV', msk: 'MSK', skin: 'MSK', heme: 'BLOOD', multi: 'MULTI', stats: 'BIOSTAT', social: 'SOCIAL', humdev: 'HUMDEV' };
  var S2_CH = { 'Cardiovascular': 'CV', 'Pulmonary': 'RESP', 'Gastrointestinal': 'GI', 'Neurology': 'NERV', 'Psychiatry': 'BEHAV', 'Dermatology': 'MSK', 'Musculoskeletal': 'MSK', 'Hematology/Oncology': 'BLOOD', 'Infectious Disease': 'MULTI', 'Renal/Genitourinary': 'RENAL_REPRO', 'Gynecology': 'RENAL_REPRO', 'Obstetrics': 'PREG', 'Endocrinology': 'ENDO', 'Epidemiology': 'BIOSTAT', 'Ethics and Legal Issues': 'SOCIAL' };
  var S2_LEX = { cardio: 'CV', resp: 'RESP', renal: 'RENAL_REPRO', repro: 'RENAL_REPRO', preg: 'PREG', gi: 'GI', endo: 'ENDO', neuro: 'NERV', psych: 'BEHAV', msk: 'MSK', skin: 'MSK', heme: 'BLOOD', multi: 'MULTI', stats: 'BIOSTAT', social: 'SOCIAL', humdev: 'HUMDEV' };
  var S3_LEX = { cardio: 'CV', resp: 'RESP', renal: 'RENAL', repro: 'PREG', preg: 'PREG', gi: 'GI', endo: 'ENDO', neuro: 'NERV', psych: 'BEHAV', msk: 'MSK', skin: 'SKIN', heme: 'BLOOD', multi: 'BLOOD', stats: 'BIOSTAT', social: 'SOCIAL', humdev: 'HUMDEV' };
  var MR_SYS = { 'Cardiology': 'Cardiology', 'Clinical pharmacology': 'Clinical pharmacology', 'Clinical Pharmacology and Therapeutics': 'Clinical pharmacology', 'Clinical sciences': 'Clinical sciences', 'Statistics & Evidence-Based Medicine': 'Clinical sciences', 'Dermatology': 'Dermatology', 'Endocrinology': 'Endocrinology', 'Gastroenterology': 'Gastroenterology', 'Geriatric medicine': 'Geriatric medicine', 'Haematology': 'Haematology', 'Infectious diseases': 'Infectious diseases', 'Neurology': 'Neurology', 'Oncology': 'Oncology', 'Medical ophthalmology': 'Medical ophthalmology', 'Palliative medicine and end of life care': 'Palliative medicine', 'Psychiatry': 'Psychiatry', 'Renal medicine': 'Renal medicine', 'Respiratory medicine': 'Respiratory medicine', 'Rheumatology': 'Rheumatology' };
  var MR_LEX = { cardio: 'Cardiology', resp: 'Respiratory medicine', renal: 'Renal medicine', gi: 'Gastroenterology', endo: 'Endocrinology', neuro: 'Neurology', psych: 'Psychiatry', msk: 'Rheumatology', skin: 'Dermatology', heme: 'Haematology', multi: 'Infectious diseases', stats: 'Clinical sciences' };

  // A question about a drug itself (kinetics, interactions, toxicity, drug-induced disease) counts toward
  // Clinical pharmacology in both MRCP blueprints, whatever system it sits under.
  var MR_PHARM = /\b(first-pass|interactions?\b|pharmacokinet|pharmacodynam|half-life|clearance of drug|drug clearance|cyp ?\d|cytochrome p450|zero-order|first-order kinetic|bioavailab|volume of distribution|therapeutic drug monitoring|drug interaction|enzyme induc|enzyme inhibit|antidote|overdose|poisoning|toxicity|partial agonist|adverse drug|drug-induced|teratogen|prescribing in)/i;
  function mrSys(q) {
    var s = q.system || q.ch || q.chapter || '';
    var tp = String(q.topic || '');
    if (MR_PHARM.test(tp) && !/vitamin/i.test(tp)) return 'Clinical pharmacology';
    for (var k in MR_SYS) if (s.toLowerCase().indexOf(k.toLowerCase()) === 0) return MR_SYS[k];
    if (/pharm/i.test(s)) return 'Clinical pharmacology';
    if (/endo|diabet/i.test(s)) return 'Endocrinology';
    if (/gastro|hepat/i.test(s)) return 'Gastroenterology';
    if (/respir/i.test(s)) return 'Respiratory medicine';
    if (/renal|nephr/i.test(s)) return 'Renal medicine';
    if (/infect/i.test(s)) return 'Infectious diseases';
    if (/ophth/i.test(s)) return 'Medical ophthalmology';
    if (/palliat/i.test(s)) return 'Palliative medicine';
    if (/geriat/i.test(s)) return 'Geriatric medicine';
    if (/stat|science/i.test(s)) return 'Clinical sciences';
    var b = best(lexScores(textOf(q)), Object.keys(MR_LEX)); return b ? MR_LEX[b] : null;
  }
  // area(exam, q): the official blueprint area this question counts toward.
  function area(ex, q) {
    // A question's own blueprint tag wins: `bp` is an area code, or {exam: code} for several exams.
    var bp = q.bp, bv = bp && (typeof bp === 'object' ? bp[ex] : bp);
    if (bv && BP[ex] && BP[ex][bv] != null) return bv;
    var ch = q.chapter || q.ch || '';
    if (ex === 'usmle1') {
      if (S1_CH[ch]) return S1_CH[ch];
      var s = lexScores(textOf(q));
      if (ch === 'Public Health Sciences') return s.stats >= s.social ? 'BIOSTAT' : 'SOCIAL';
      var b = best(s, Object.keys(S1_LEX)); return b ? S1_LEX[b] : 'MULTI';
    }
    if (ex === 'usmle2') {
      if (S2_CH[ch]) return S2_CH[ch];
      var b2 = best(lexScores(textOf(q)), Object.keys(S2_LEX)); return b2 ? S2_LEX[b2] : 'MULTI';
    }
    if (ex === 'usmle3') { var b3 = best(lexScores(textOf(q)), Object.keys(S3_LEX)); return b3 ? S3_LEX[b3] : 'BLOOD'; }
    if (ex === 'mrcp1' || ex === 'mrcp2') { var m = mrSys(q); if (ex === 'mrcp2' && m === 'Clinical sciences') return null; return m; }
    if (HAREA[ex]) { var h = hArea(ex, q); return h ? h.a : null; }
    return null;
  }

  // ---------- pools and keys ----------
  // The app's own key for a question (what its progress records use).
  function rawKey(q) { if (!q) return ''; if (window.__haKey) { try { return String(window.__haKey(q) || ''); } catch (e) {} } return q.ak || q.id ? String(q.ak || q.id) : ''; }
  // One key per question across every copy of it: the hub's deck items carry no ak, while the bank shows
  // a copy that does, so the add-on keys by stem and ask (the app's own content hash) and maps the app's
  // keys onto it through ALIAS.
  var ALIAS = {};
  function ck(q) { var t = String(q.stem || '') + '|' + String(q.ask || ''), o = 5381; for (var n = 0; n < t.length; n++) o = (o << 5) + o + t.charCodeAt(n) | 0; return 'q' + (o >>> 0).toString(36) + t.length.toString(36); }
  function key(q) {
    if (!q || !(q.stem || q.ask)) return rawKey(q);
    var c = ck(q), r = rawKey(q); if (r && r !== c) ALIAS[r] = c;
    if (q.ak) ALIAS[String(q.ak)] = c;
    if (q.n != null && q.n !== '') { ALIAS[String(q.n)] = c; ALIAS['aq' + q.n] = c; }
    if (q.id != null && q.id !== '') { ALIAS[String(q.id)] = c; ALIAS['aq' + q.id] = c; }
    return c;
  }
  function canon(k) { return ALIAS[k] || k; }
  var deck = null, deckAsked = false;
  function pools() {
    var P = { usmle1: [], usmle2: [], usmle3: [], mrcp1: [], mrcp2: [], abh: [], frcpath: [], eha: [], ebmt: [] };
    var hp = hemePool(); for (var hx in HG) P[hx] = hp[hx] || [];
    if (Array.isArray(window.__UGDATA)) P.usmle1 = window.__UGDATA;
    if (Array.isArray(window.__S2DATA)) P.usmle2 = window.__S2DATA;
    var d = deck || window.__deckCache;
    if (Array.isArray(d)) d.forEach(function (it) { var q = it && (it.q || it); var s = it && it.sec; if (q && P[s] && s !== 'usmle1' && s !== 'usmle2') P[s].push(q); });
    // The raw rows carry the system and chapter; the hub's deck copies do not, so prefer them for tags.
    if (RAW) { ['usmle3', 'mrcp1', 'mrcp2'].forEach(function (x) { if (RAW[x].length) P[x] = RAW[x]; }); if (!P.usmle2.length && RAW.usmle2.length) P.usmle2 = RAW.usmle2; }
    var mm = window.__bankMemo && window.__bankMemo.mrcp;
    if (Array.isArray(mm) && !P.mrcp1.length && !P.mrcp2.length) mm.forEach(function (q) { var p = String(q.part || q.sec || '') ; if (/2/.test(p)) P.mrcp2.push(q); else P.mrcp1.push(q); });
    return P;
  }
  var HP = null, HPn = -1, HK = {};
  function hemePool() {
    var all = [];
    try { if (window.__haPool) all = all.concat(window.__haPool() || []); } catch (e) {}
    try { if (window.__poolExtra) all = all.concat(window.__poolExtra() || []); } catch (e) {}
    if (all.length === HPn && HP) return HP;
    var out = {}, seen = {};
    for (var ex in HG) { out[ex] = []; seen[ex] = {}; }
    all.forEach(function (it) { var q = it && it.q, g = it && (it.grp || it.ch); if (!q || !g) return; for (var ex in HG) if (HG[ex].groups.indexOf(g) >= 0) { var k = key(q); if (k && !seen[ex][k]) { seen[ex][k] = 1; q.__haGrp = g; out[ex].push(q); } } });
    HK = {}; for (var ex2 in out) { var ks = {}; out[ex2].forEach(function (q) { var kk = key(q); if (kk) ks[kk] = 1; }); HK[ex2] = ks; }
    HP = out; HPn = all.length; FS.abh = FS.frcpath = FS.eha = FS.ebmt = null; return out;
  }
  var RAW = null, rawT = 0;
  function askRaw() {
    if (RAW || Date.now() - rawT < 30000 || typeof window.__getConf !== 'function') return; rawT = Date.now();
    try {
      Promise.all([window.__getConf('ug-items'), window.__getConf('mrcp-items')]).then(function (r) {
        var ug = Array.isArray(r[0]) ? r[0] : [], mr = Array.isArray(r[1]) ? r[1] : [];
        if (!ug.length && !mr.length) return;
        RAW = { usmle2: ug.filter(function (x) { return x && x.step === '2CK'; }), usmle3: ug.filter(function (x) { return x && x.step === '3'; }),
          mrcp1: mr.filter(function (x) { return x && Number(x.part) === 1; }), mrcp2: mr.filter(function (x) { return x && Number(x.part) === 2; }) };
        FS = {}; if (FU) fastUnion(true); render();
      }, function () {});
    } catch (e) {}
  }
  function askDeck() {
    askRaw();
    if (deckAsked || deck) return; deckAsked = true;
    try { if (window.__haLoadDeck) window.__haLoadDeck().then(function (d) { if (Array.isArray(d) && d.length) { deck = d; FS = {}; if (FU) fastUnion(true); render(); } }, function () {}); } catch (e) {}
  }

  // ---------- yield and the fast-track set ----------
  var TERMS = null, termsAsked = false, FS = {};
  function askTerms() {
    if (termsAsked) return; termsAsked = true;
    try { fetch(TERMS_URL).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) { TERMS = {}; for (var x in j) { var o = {}; (j[x] || []).forEach(function (w) { o[w] = 1; }); TERMS[x] = o; } FS = {}; if (FU) fastUnion(true); render(); } }, function () {}); } catch (e) {}
  }
  function words(t) { return t.match(/[a-z][a-z0-9'-]{3,}/g) || []; }
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  // Returns {keys:Set of fast-track keys, tag: map key -> {a: area, y: 'A'|'B'|'C'}}.
  function fastSet(ex) {
    if (FS[ex]) return FS[ex];
    var e = BY[ex], rows = pools()[ex] || [];
    if (!rows.length || !BP[ex]) return null;
    var T = TERMS && TERMS[e.terms], df = {}, N = rows.length, items = [];
    rows.forEach(function (q) { var w = {}; words(String(q.topic || '') + ' ' + String(q.ask || '')).forEach(function (x) { w[x] = 1; }); items.push({ q: q, w: w }); for (var x in w) df[x] = (df[x] || 0) + 1; });
    items.forEach(function (it) {
      var sc = 0; for (var x in it.w) if (!T || T[x]) sc += Math.log(N / (1 + df[x]));
      it.k = key(it.q); it.a = area(ex, it.q); it.s = T ? sc : 0;
      if (HG[ex]) { var hh = hArea(ex, it.q); it.s = (HG[ex].own.indexOf(it.q.__haGrp) >= 0 ? 10 : 0) + Math.min(5, hh ? hh.hits : 0) + (it.q.topic ? 1 : 0); }
      it.t = String(it.q.topic || it.k).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().slice(0, 48);
    });
    var W = BP[ex], tot = 0, a; for (a in W) tot += W[a];
    var by = {}; items.forEach(function (it) { if (it.a && W[it.a]) (by[it.a] = by[it.a] || []).push(it); });
    var keys = new Set(), tag = {}, short = 0, thin = [];
    for (a in W) {
      var want = Math.round(e.fast * W[a] / tot), list = (by[a] || []).sort(function (x, y) { return (y.s - x.s) || (hash(x.k) - hash(y.k)); });
      var seen = {}, got = 0;
      for (var i = 0; i < list.length && got < want; i++) { var it = list[i]; if (seen[it.t]) continue; seen[it.t] = 1; keys.add(it.k); got++; }
      short += Math.max(0, want - got);
      if (want >= 10 && got < 0.6 * want) thin.push([AREA_NAME[a] || a, got, want]);
    }
    // Top up from the remaining highest-yield questions if an area is short.
    if (short) items.slice().sort(function (x, y) { return y.s - x.s; }).some(function (it) { if (!keys.has(it.k) && it.a && W[it.a]) { keys.add(it.k); short--; } return short <= 0; });
    var ranked = items.slice().sort(function (x, y) { return y.s - x.s; }), cut = Math.min(ranked.length, e.rec);
    ranked.forEach(function (it, i) { tag[it.k] = { a: it.a, y: keys.has(it.k) ? 'A' : (i < cut ? 'B' : 'C') }; });
    var cover = {}; for (a in W) cover[a] = (by[a] || []).length;
    return (FS[ex] = { keys: keys, tag: tag, cover: cover, size: N, thin: thin });
  }
  window.__haExamTag = function (ex, q) { var f = fastSet(ex); var k = key(q); return f && f.tag[k] ? { exam: ex, area: f.tag[k].a, yieldTier: f.tag[k].y, fast: f.keys.has(k) } : { exam: ex, area: area(ex, q), yieldTier: null, fast: false }; };
  window.__haFastTrack = function (ex) { var f = fastSet(ex); return f ? Array.from(f.keys) : []; };

  // ---------- "Fast track" choice in the bank's Show questions filter ----------
  // FU.mem[key] = exams whose pool holds the question; FU.fast[key] = exams whose fast track holds it.
  var FU = null, FUs = '', FUt = 0;
  function fuStamp() {
    hemePool();
    var u = window.__UGDATA, s2 = window.__S2DATA, d = deck || window.__deckCache;
    return [TERMS ? 1 : 0, RAW ? RAW.mrcp1.length + RAW.mrcp2.length + RAW.usmle3.length : 0, Array.isArray(d) ? d.length : 0, HPn, Array.isArray(u) ? u.length : 0, Array.isArray(s2) ? s2.length : 0].join(':');
  }
  function fastUnion(force) {
    var now = Date.now();
    if (FU && !force && now - FUt < 3000) return FU;
    FUt = now; var st = fuStamp();
    if (FU && st === FUs) return FU;
    var had = !!FU, U = { mem: {}, fast: {} };
    EX.forEach(function (e) {
      var f = fastSet(e.id); if (!f) return;
      for (var k in f.tag) (U.mem[k] = U.mem[k] || []).push(e.id);
      f.keys.forEach(function (k) { (U.fast[k] = U.fast[k] || []).push(e.id); });
    });
    FU = U; FUs = st;
    if (had) refreshFast();
    return FU;
  }
  var rbT = 0;
  function soonRebuild() { if (rbT) return; rbT = setTimeout(function () { rbT = 0; if (Date.now() - FUt > 1000) fastUnion(true); }, 1200); }
  function fastOn() { try { return !!(window.__haOrigin && window.__haOrigin.get() === 'fast'); } catch (e) { return false; } }
  function refreshFast() {
    if (!fastOn()) return;
    try { window.__filtUg = null; window.__filtMrcp = null; } catch (e) {}
    setTimeout(function () { try { window.__haOrigin.ping(); } catch (e) {} }, 0);
  }
  window.__haFastHas = function (q) {
    var k = key(q); if (!k) return false;
    if (!TERMS) askTerms(); askDeck();
    var U = fastUnion(), cur = pick(), m = U.mem[k], f = U.fast[k];
    if (!m) soonRebuild();
    if (!f) return false;
    if (cur && m && m.indexOf(cur) >= 0) return f.indexOf(cur) >= 0;
    return true;
  };

  // ---------- the member's progress (read only) ----------
  var SEC_EX = { ug: 'usmle1', usmle2: 'usmle2', usmle3: 'usmle3', mrcp1: 'mrcp1', mrcp2: 'mrcp2', ch: 'heme-ch', tx: 'heme-tx' };
  function profile() { try { var P = JSON.parse(localStorage.getItem('tabank.profiles.v1') || 'null'); return P && P.profiles && P.profiles[P.cur]; } catch (e) { return null; } }
  function progress() {
    var pr = profile(); if (!pr) return null;
    var P = pools(), own = {};
    for (var ex in P) if (!HG[ex]) P[ex].forEach(function (q) { var k = key(q); if (k) own[k] = ex; });
    var out = {}, last = { t: 0, ex: null };
    function bump(ex, k, r) { var o = out[ex] || (out[ex] = { done: 0, ok: 0, keys: {} }); o.done++; if (r.ok) o.ok++; o.keys[k] = 1; if ((r.t || 0) > last.t) last = { t: r.t || 0, ex: ex }; }
    var recs = pr.recs || {};
    for (var k0 in recs) { var r = recs[k0], k = canon(k0); if (!r || !(r.c >= 0)) continue; var ex2 = own[k] || SEC_EX[r.s]; if (ex2) bump(ex2, k, r); }
    for (var hx in HG) if (P[hx].length) {
      var set = HK[hx] || {}, o2 = { done: 0, ok: 0, keys: {} };
      for (var k30 in recs) { var r3 = recs[k30], k3 = canon(k30); if (set[k3] && r3 && r3.c >= 0) { o2.done++; if (r3.ok) o2.ok++; o2.keys[k3] = 1; } }
      out[hx] = o2;
    }
    var tests = (pr.tests || []).filter(function (t) { return t && BY[t.scope] && t.total; });
    return { by: out, tests: tests, last: last.ex };
  }


  // ---------- subject check for sealed questions (opened with #subject-check in the address) ----------
  var MR_FIT = { 'Cardiology': ['cardio'], 'Respiratory medicine': ['resp'], 'Renal medicine': ['renal'], 'Gastroenterology': ['gi'], 'Endocrinology': ['endo'], 'Neurology': ['neuro'], 'Psychiatry': ['psych'], 'Rheumatology': ['msk', 'skin'], 'Dermatology': ['skin', 'msk'], 'Haematology': ['heme'], 'Infectious diseases': ['multi'], 'Oncology': ['multi'], 'Medical ophthalmology': ['neuro'] };
  function subjectCheck() {
    var P = pools(), out = [], n = 0;
    ['mrcp1', 'mrcp2'].forEach(function (ex) {
      P[ex].forEach(function (q) {
        var filed = mrSys(q), fit = MR_FIT[filed]; if (!fit) return; n++;
        var s = lexScores(textOf(q)), have = 0; fit.forEach(function (k) { have = Math.max(have, s[k]); });
        var b = best(s, Object.keys(MR_LEX)); if (!have && b && s[b] >= 3 && MR_LEX[b] !== filed) out.push([q.n || q.id || rawKey(q), q.system || '', MR_LEX[b], String(q.topic || '').slice(0, 70)]);
      });
    });
    return { checked: n, suspects: out };
  }
  window.__haSubjectCheck = subjectCheck;
  // #fast-check in the address: a report of every exam's fast track on this device's real questions,
  // for the exams whose questions are sealed and cannot be checked outside the app.
  function fastReport() {
    var P = pools(), U = fastUnion(true), out = [];
    EX.forEach(function (e) {
      var rows = P[e.id] || [], f = fastSet(e.id);
      if (!rows.length || !f) { out.push(e.name + ': no questions loaded on this device yet'); return; }
      var inMod = 0; rows.forEach(function (q) { var k = key(q); if (U.fast[k] && U.fast[k].indexOf(e.id) >= 0) inMod++; });
      var W = BP[e.id], tot = 0, a, got = {}; for (a in W) tot += W[a];
      f.keys.forEach(function (k) { var t = f.tag[k]; if (t && t.a) got[t.a] = (got[t.a] || 0) + 1; });
      out.push(e.name + ': ' + fmt(rows.length) + ' questions, fast track ' + fmt(f.keys.size) + ' (target ' + fmt(e.fast) + '), ' + fmt(inMod) + ' reachable under Fast track');
      for (a in W) out.push('  ' + (AREA_NAME[a] || a) + ': ' + (got[a] || 0) + ' of ' + Math.round(e.fast * W[a] / tot) + (f.cover[a] != null ? ' (pool ' + f.cover[a] + ')' : ''));
    });
    var seen = {}, all = [];
    try { if (window.__haPool) all = all.concat(window.__haPool() || []); } catch (e2) {}
    try { if (window.__poolExtra) all = all.concat(window.__poolExtra() || []); } catch (e3) {}
    all.forEach(function (it) { var g = it && (it.grp || it.ch); if (!g) return; var m = false; for (var x in HG) if (HG[x].groups.indexOf(g) >= 0) m = true; if (!m) seen[g] = (seen[g] || 0) + 1; });
    var un = Object.keys(seen).sort(function (x, y) { return seen[y] - seen[x]; });
    out.push('Haematology groups in no exam\u2019s pool: ' + (un.length ? un.map(function (g) { return g + ' (' + seen[g] + ')'; }).join('; ') : 'none'));
    return out.join('\n');
  }
  window.__haFastReport = fastReport;
  function fastCheckHTML() {
    if (!/fast-check/.test(location.hash || '')) return '';
    askTerms(); askDeck();
    return '<details open><summary>Fast track check on this device</summary><textarea readonly style="width:100%;height:220px;font:11px monospace">' + esc(fastReport()) + '</textarea></details>';
  }
  function checkHTML() {
    if (!/subject-check/.test(location.hash || '')) return '';
    if (!deck && !RAW) { askDeck(); return '<div class="hrd-small">Subject check: loading the MRCP questions\u2026</div>'; }
    var r = subjectCheck(), txt = r.suspects.map(function (x) { return x.join(' | '); }).join('\n');
    return '<details open><summary>Subject check: ' + r.suspects.length + ' of ' + fmt(r.checked) + ' MRCP questions may be filed under the wrong subject</summary><textarea readonly style="width:100%;height:140px;font:11px monospace">' + esc(txt) + '</textarea></details>';
  }

  // ---------- view ----------
  var host = null, open = false, cur = null;
  function pick() { try { var s = localStorage.getItem('ha.ready.exam'); if (s && BY[s]) return s; } catch (e) {} return null; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function fmt(n) { return Math.round(n).toLocaleString('en-GB'); }
  function bar(label, have, of, tone) {
    var p = of ? Math.min(100, Math.round(100 * have / of)) : 0;
    return '<div class="hrd-row"><div class="hrd-l">' + esc(label) + '<span>' + fmt(Math.min(have, of)) + ' of ' + fmt(of) + '</span></div><div class="hrd-t"><div class="hrd-f ' + tone + '" style="width:' + p + '%"></div></div></div>';
  }
  function state(ex, pg) {
    var e = BY[ex], own = pg && pg.by[ex], heme = e.heme && !own ? 'heme-' + e.heme : null;
    var o = own || (pg && heme && pg.by[heme]) || { done: 0, ok: 0, keys: {} };
    var f = fastSet(ex), fastDone = 0;
    if (f) for (var k in o.keys) if (f.keys.has(k)) fastDone++;
    var mocks = (pg ? pg.tests : []).filter(function (t) { return t.scope === ex; }).sort(function (a, b) { return (a.t || 0) - (b.t || 0); });
    var lastTwo = mocks.slice(-2).map(function (t) { return Math.round(100 * (t.right || 0) / t.total); });
    var pct = o.done ? Math.round(100 * o.ok / o.done) : null;
    var fastLeft = Math.max(0, e.fast - (f ? fastDone : o.done)), recLeft = Math.max(0, e.rec - o.done), mocksLeft = Math.max(0, 2 - mocks.length);
    var hFast = fastLeft * PER_Q_MIN / 60 + mocksLeft * e.mockH * 1.5, hRec = recLeft * PER_Q_MIN / 60 + Math.max(0, 3 - mocks.length) * e.mockH * 1.5;
    var mockOk = lastTwo.length === 2 && lastTwo[0] >= e.target && lastTwo[1] >= e.target;
    var volOk = (f ? fastDone >= e.fast : o.done >= e.min);
    var st = mockOk && volOk ? 'ready' : (volOk || (lastTwo.length && lastTwo[lastTwo.length - 1] >= e.target)) ? 'track' : 'build';
    return { e: e, o: o, f: f, fastDone: fastDone, mocks: mocks, lastTwo: lastTwo, pct: pct, hFast: hFast, hRec: hRec, st: st, heme: heme };
  }
  var CSS = '.hrd-pill{position:fixed;left:12px;bottom:12px;z-index:2147483000;border:0;border-radius:18px;padding:7px 13px;font:600 13px/1.2 system-ui,-apple-system,sans-serif;background:#0f766e;color:#fff;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer;max-width:calc(100vw - 24px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
    '.hrd-pill.ready{background:#15803d}.hrd-pill.build{background:#0f766e}' +
    '.hrd-pan{position:fixed;left:12px;bottom:56px;z-index:2147483000;width:min(380px,calc(100vw - 24px));max-height:calc(100vh - 80px);overflow:auto;background:var(--surface,#fff);color:var(--text,#1f2328);border:1px solid rgba(0,0,0,.12);border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,.25);font:14px/1.45 system-ui,-apple-system,sans-serif;padding:14px}' +
    '.hrd-pan h3{margin:0 0 2px;font-size:16px}.hrd-pan select{width:100%;margin:8px 0;padding:6px;border-radius:8px;border:1px solid rgba(0,0,0,.2);font:inherit;background:inherit;color:inherit}' +
    '.hrd-lead{margin:6px 0 10px;font-weight:600}.hrd-row{margin:8px 0}.hrd-l{display:flex;justify-content:space-between;font-size:13px}.hrd-l span{opacity:.75}' +
    '.hrd-t{height:8px;border-radius:4px;background:rgba(0,0,0,.08);margin-top:3px}.hrd-f{height:100%;border-radius:4px;background:#0f766e}.hrd-f.b{background:#64748b}.hrd-f.c{background:#94a3b8}' +
    '.hrd-k{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}.hrd-k div{background:rgba(0,0,0,.04);border-radius:8px;padding:7px 9px}.hrd-k b{display:block;font-size:17px}' +
    '.hrd-small{font-size:12px;opacity:.8;margin:8px 0 0}.hrd-go{margin-left:6px;padding:3px 10px;border-radius:12px;border:1px solid #0f6b52;background:#0f6b52;color:#fff;font:inherit;font-size:12px;cursor:pointer}.hrd-x{float:right;border:0;background:none;font-size:20px;line-height:1;cursor:pointer;color:inherit}.hrd-pan details{margin-top:8px;font-size:12px}';
  function ensure() {
    if (host) return;
    var st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    host = document.createElement('div'); host.id = 'ha-readiness'; document.body.appendChild(host);
    host.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t.closest('.hrd-pill')) { open = !open; if (open) { askTerms(); askDeck(); } render(); }
      else if (t.closest('.hrd-x')) { open = false; render(); }
      else if (t.closest('.hrd-go')) { try { localStorage.setItem('ha.ready.exam', cur); } catch (e) {} try { if (window.__haOrigin) window.__haOrigin.set('fast'); } catch (e) {} open = false; render(); refreshFast(); }
    });
    host.addEventListener('change', function (ev) { if (ev.target.matches('select')) { cur = ev.target.value; try { localStorage.setItem('ha.ready.exam', cur); } catch (e) {} render(); refreshFast(); } });
  }
  function hidden() {
    if (document.getElementById('ha-exam-sim') || document.querySelector('.hxs-body')) return true; // inside the exam simulator: the real exam has no such aid
    if (/admin/i.test(location.hash || '')) return true;
    return false;
  }
  function render() {
    if (!document.body) return;
    var pg = progress();
    if (!pg || hidden()) { if (host) host.innerHTML = ''; return; }
    ensure();
    var ex = cur || pick() || pg.last || 'mrcp1'; cur = ex;
    var s = state(ex, pg), e = s.e;
    var pillTxt = s.st === 'ready' ? 'Ready by our estimate: ' + e.name :
      'Exam readiness: ' + e.name + ' \u00b7 ' + (s.f ? Math.min(100, Math.round(100 * s.fastDone / e.fast)) + '% of the fast track' : fmt(s.o.done) + ' done');
    var h = '<button type="button" class="hrd-pill ' + s.st + '" aria-expanded="' + open + '">' + esc(pillTxt) + '</button>';
    if (open) {
      h += '<div class="hrd-pan" role="dialog" aria-label="Exam readiness"><button type="button" class="hrd-x" aria-label="Close">\u00d7</button><h3>Exam readiness</h3>';
      h += '<select aria-label="Exam">' + EX.map(function (x) { return '<option value="' + x.id + '"' + (x.id === ex ? ' selected' : '') + '>' + esc(x.name) + '</option>'; }).join('') + '</select>';
      var lead = s.st === 'ready' ? 'You have done the high-yield set and scored ' + s.lastTwo.join('% and ') + '% on your last two timed mocks. On our estimate you are ready to sit ' + e.name + '.'
        : 'Shortest path on Hematology Academy: ' + fmt(e.fast) + ' high-yield questions and 2 timed mocks, about ' + fmt(Math.max(1, s.hFast)) + ' hours from where you are now.';
      h += '<div class="hrd-lead">' + esc(lead) + '</div>';
      if (s.f) h += bar('Fast track (high-yield set)', s.fastDone, e.fast, '');
      if (s.f) h += '<div class="hrd-small">To solve only these, choose <b>Fast track</b> under Show questions in the bank. ' + (window.__haOrigin ? '<button type="button" class="hrd-go">' + (fastOn() ? 'Fast track is on' : 'Turn on Fast track') + '</button>' : '') + '</div>';
      else h += '<div class="hrd-small">' + (s.heme ? 'Open the question bank once so this exam\u2019s fast track can be worked out. Until then the counts below are your ' + (s.heme === 'heme-tx' ? 'transplant' : 'haematology') + ' questions, shared with the other haematology exams.' : 'Open this exam\u2019s questions once so the fast track can be worked out.') + '</div>';
      if (s.f && s.f.thin.length) h += '<div class="hrd-small">Still being written for this exam: ' + esc(s.f.thin.map(function (t) { return t[0] + ' (' + t[1] + ' of ' + t[2] + ')'; }).join(', ')) + '. Until then the fast track fills these places from the next highest-yield questions.</div>';
      h += bar('Minimum', s.o.done, e.min, 'b') + bar('Recommended', s.o.done, e.rec, 'c');
      var mockTxt = s.lastTwo.length ? s.lastTwo.join('%, ') + '%' : 'none yet';
      h += '<div class="hrd-k"><div>Correct so far<b>' + (s.pct == null ? '\u2013' : s.pct + '%') + '</b></div><div>Last timed mocks<b>' + esc(mockTxt) + '</b></div><div>Mock target<b>' + e.target + '% or more</b></div><div>Hours to recommended<b>about ' + fmt(s.hRec) + '</b></div></div>';
      h += '<div class="hrd-small">Sit full timed mocks in the Exam hub on questions you have not seen. Two in a row at ' + e.target + '% or more, after the fast track, is our sign that you are ready.' + (e.note ? ' ' + esc(e.note) : '') + '</div>';
      h += checkHTML();
      h += fastCheckHTML();
      h += '<details><summary>How this is worked out</summary><p>The fast-track set takes the questions that best match our high-yield notes (for the haematology exams, the exam\u2019s own core sources first), spread across the official exam blueprint by weight, one per topic. Minimum and recommended volumes come from studies of question-bank use and published pass rates; hours assume about 3.5 minutes a question with its explanation, and each mock with time to review it.</p><p>This is an estimate, not a pass guarantee. Your scores on unseen, timed mocks are the best guide we have until members\u2019 real results let us measure it.</p></details></div>';
    }
    host.innerHTML = h;
  }
  var tmr = null;
  function soon() { clearTimeout(tmr); tmr = setTimeout(render, 400); }
  function start() {
    render();
    window.addEventListener('storage', soon);
    // The app writes the profile store as members answer; refresh the button gently.
    setInterval(function () { if (!document.hidden) { render(); if (FU && fastOn()) fastUnion(true); } }, 5000);
    try { new MutationObserver(function () { if (hidden() && host && host.innerHTML) host.innerHTML = ''; }).observe(document.body, { childList: true, subtree: false }); } catch (e) {}
    var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 4000); };
    idle(function () { askTerms(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.__haReadiness = { state: function (ex) { return state(ex, progress()); }, render: render, specs: EX, blueprint: BP };
})();
