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
  var TERMS_URL = "./readiness-terms-23f4983beba75b07.json";
  var PER_Q_MIN = 3.5;

  // Official blueprint weights (midpoints of the published ranges, or question counts out of 200).
  var BP = {
    usmle1: { HUMDEV: 2, BLOOD: 11, NERV_BEHAV: 12, MSK: 10, CV: 9, RESP_RENAL: 13, GI: 8, REPRO_ENDO: 14, MULTI: 10, BIOSTAT: 5, SOCIAL: 7.5 },
    usmle2: { SOCIAL: 12.5, RENAL_REPRO: 10, CV: 9, MSK: 9, BEHAV: 7.5, BLOOD: 7.5, GI: 7.5, NERV: 7.5, RESP: 7.5, MULTI: 6, ENDO: 5, PREG: 5, BIOSTAT: 4, HUMDEV: 3 },
    usmle3: { HUMDEV: 2, BLOOD: 7, BEHAV: 5, NERV: 9, SKIN: 5, MSK: 6, CV: 10, RESP: 9, GI: 7, RENAL: 5, PREG: 8, ENDO: 6, BIOSTAT: 12, SOCIAL: 8 },
    mrcp1: { 'Cardiology': 14, 'Clinical pharmacology': 15, 'Clinical sciences': 25, 'Dermatology': 8, 'Endocrinology': 14, 'Gastroenterology': 14, 'Geriatric medicine': 8, 'Haematology': 10, 'Infectious diseases': 14, 'Neurology': 14, 'Oncology': 5, 'Medical ophthalmology': 4, 'Palliative medicine': 4, 'Psychiatry': 9, 'Renal medicine': 14, 'Respiratory medicine': 14, 'Rheumatology': 14 },
    mrcp2: { 'Cardiology': 19, 'Clinical pharmacology': 18, 'Dermatology': 9, 'Endocrinology': 19, 'Gastroenterology': 19, 'Geriatric medicine': 9, 'Haematology': 9, 'Infectious diseases': 19, 'Medical ophthalmology': 3, 'Neurology': 17, 'Oncology': 6, 'Palliative medicine': 3, 'Psychiatry': 3, 'Renal medicine': 19, 'Respiratory medicine': 19, 'Rheumatology': 9 },
    abh: { 'Neoplastic disorders': 35, 'Coagulation': 27, 'Hematopoietic system': 25, 'Cellular therapy': 8, 'Transfusion medicine': 5 },
    frcpath: { 'Blood transfusion': 25, 'General haematology': 25, 'Haematological oncology': 25, 'Haemostasis and thrombosis': 25 }
  };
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

  function mrSys(q) {
    var s = q.system || q.ch || q.chapter || '';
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
    return null;
  }

  // ---------- pools and keys ----------
  function key(q) { return q && (q.ak || q.id) ? String(q.ak || q.id) : ''; }
  var deck = null, deckAsked = false;
  function pools() {
    var P = { usmle1: [], usmle2: [], usmle3: [], mrcp1: [], mrcp2: [] };
    if (Array.isArray(window.__UGDATA)) P.usmle1 = window.__UGDATA;
    if (Array.isArray(window.__S2DATA)) P.usmle2 = window.__S2DATA;
    var d = deck || window.__deckCache;
    if (Array.isArray(d)) d.forEach(function (it) { var q = it && (it.q || it); var s = it && it.sec; if (q && P[s] && s !== 'usmle1' && s !== 'usmle2') P[s].push(q); });
    var mm = window.__bankMemo && window.__bankMemo.mrcp;
    if (Array.isArray(mm) && !P.mrcp1.length && !P.mrcp2.length) mm.forEach(function (q) { var p = String(q.part || q.sec || '') ; if (/2/.test(p)) P.mrcp2.push(q); else P.mrcp1.push(q); });
    return P;
  }
  function askDeck() {
    if (deckAsked || deck) return; deckAsked = true;
    try { if (window.__haLoadDeck) window.__haLoadDeck().then(function (d) { if (Array.isArray(d) && d.length) { deck = d; FS = {}; render(); } }, function () {}); } catch (e) {}
  }

  // ---------- yield and the fast-track set ----------
  var TERMS = null, termsAsked = false, FS = {};
  function askTerms() {
    if (termsAsked) return; termsAsked = true;
    try { fetch(TERMS_URL).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) { TERMS = {}; for (var x in j) { var o = {}; (j[x] || []).forEach(function (w) { o[w] = 1; }); TERMS[x] = o; } FS = {}; render(); } }, function () {}); } catch (e) {}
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
      it.s = T ? sc : 0; it.k = key(it.q); it.a = area(ex, it.q);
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

  // ---------- the member's progress (read only) ----------
  var SEC_EX = { ug: 'usmle1', usmle2: 'usmle2', usmle3: 'usmle3', mrcp1: 'mrcp1', mrcp2: 'mrcp2', ch: 'heme-ch', tx: 'heme-tx' };
  function profile() { try { var P = JSON.parse(localStorage.getItem('tabank.profiles.v1') || 'null'); return P && P.profiles && P.profiles[P.cur]; } catch (e) { return null; } }
  function progress() {
    var pr = profile(); if (!pr) return null;
    var P = pools(), own = {};
    for (var ex in P) P[ex].forEach(function (q) { var k = key(q); if (k) own[k] = ex; });
    var out = {}, last = { t: 0, ex: null };
    function bump(ex, k, r) { var o = out[ex] || (out[ex] = { done: 0, ok: 0, keys: {} }); o.done++; if (r.ok) o.ok++; o.keys[k] = 1; if ((r.t || 0) > last.t) last = { t: r.t || 0, ex: ex }; }
    var recs = pr.recs || {};
    for (var k in recs) { var r = recs[k]; if (!r || !(r.c >= 0)) continue; var ex2 = own[k] || SEC_EX[r.s]; if (ex2) bump(ex2, k, r); }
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
        var b = best(s, Object.keys(MR_LEX)); if (!have && b && s[b] >= 3 && MR_LEX[b] !== filed) out.push([key(q), q.system || '', MR_LEX[b], String(q.topic || '').slice(0, 70)]);
      });
    });
    return { checked: n, suspects: out };
  }
  window.__haSubjectCheck = subjectCheck;
  function checkHTML() {
    if (!/subject-check/.test(location.hash || '')) return '';
    if (!deck) { askDeck(); return '<div class="hrd-small">Subject check: loading the MRCP questions\u2026</div>'; }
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
    var e = BY[ex], heme = e.heme ? 'heme-' + e.heme : null;
    var o = (pg && pg.by[heme || ex]) || { done: 0, ok: 0, keys: {} };
    var f = heme ? null : fastSet(ex), fastDone = 0;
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
    '.hrd-small{font-size:12px;opacity:.8;margin:8px 0 0}.hrd-x{float:right;border:0;background:none;font-size:20px;line-height:1;cursor:pointer;color:inherit}.hrd-pan details{margin-top:8px;font-size:12px}';
  function ensure() {
    if (host) return;
    var st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    host = document.createElement('div'); host.id = 'ha-readiness'; document.body.appendChild(host);
    host.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t.closest('.hrd-pill')) { open = !open; if (open) { askTerms(); askDeck(); } render(); }
      else if (t.closest('.hrd-x')) { open = false; render(); }
    });
    host.addEventListener('change', function (ev) { if (ev.target.matches('select')) { cur = ev.target.value; try { localStorage.setItem('ha.ready.exam', cur); } catch (e) {} render(); } });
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
      else h += '<div class="hrd-small">' + (s.heme ? 'The fast track for this exam arrives with the haematology tags. The counts below are your ' + (s.heme === 'heme-tx' ? 'transplant' : 'haematology') + ' questions, shared with the other haematology exams.' : 'Open this exam\u2019s questions once so the fast track can be worked out.') + '</div>';
      if (s.f && s.f.thin.length) h += '<div class="hrd-small">Still being written for this exam: ' + esc(s.f.thin.map(function (t) { return t[0] + ' (' + t[1] + ' of ' + t[2] + ')'; }).join(', ')) + '. Until then the fast track fills these places from the next highest-yield questions.</div>';
      h += bar('Minimum', s.o.done, e.min, 'b') + bar('Recommended', s.o.done, e.rec, 'c');
      var mockTxt = s.lastTwo.length ? s.lastTwo.join('%, ') + '%' : 'none yet';
      h += '<div class="hrd-k"><div>Correct so far<b>' + (s.pct == null ? '\u2013' : s.pct + '%') + '</b></div><div>Last timed mocks<b>' + esc(mockTxt) + '</b></div><div>Mock target<b>' + e.target + '% or more</b></div><div>Hours to recommended<b>about ' + fmt(s.hRec) + '</b></div></div>';
      h += '<div class="hrd-small">Sit full timed mocks in the Exam hub on questions you have not seen. Two in a row at ' + e.target + '% or more, after the fast track, is our sign that you are ready.' + (e.note ? ' ' + esc(e.note) : '') + '</div>';
      h += checkHTML();
      h += '<details><summary>How this is worked out</summary><p>The fast-track set takes the questions that best match our high-yield notes, spread across the official exam blueprint by weight, one per topic. Minimum and recommended volumes come from studies of question-bank use and published pass rates; hours assume about 3.5 minutes a question with its explanation, and each mock with time to review it.</p><p>This is an estimate, not a pass guarantee. Your scores on unseen, timed mocks are the best guide we have until members\u2019 real results let us measure it.</p></details></div>';
    }
    host.innerHTML = h;
  }
  var tmr = null;
  function soon() { clearTimeout(tmr); tmr = setTimeout(render, 400); }
  function start() {
    render();
    window.addEventListener('storage', soon);
    // The app writes the profile store as members answer; refresh the button gently.
    setInterval(function () { if (!document.hidden) render(); }, 5000);
    try { new MutationObserver(function () { if (hidden() && host && host.innerHTML) host.innerHTML = ''; }).observe(document.body, { childList: true, subtree: false }); } catch (e) {}
    var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 4000); };
    idle(function () { askTerms(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.__haReadiness = { state: function (ex) { return state(ex, progress()); }, render: render, specs: EX, blueprint: BP };
})();
