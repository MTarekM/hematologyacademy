/* ha-exam-sim v1 (z1082): real-exam style mocks for the Exam hub, and the MRCP deck for the Quick test.
   Hooks called from the App chunk (splices recorded in BUNDLE-PATCHES.md, z1082):
     window.__haExamTrack(track)  -> the hub's track with the official format, facts and sources
     window.__haExamSim(E, items, save) -> true when this script runs the mock (E.track known)
     window.__haLoadDeck()        -> Promise of the MRCP/USMLE deck items (same shape as the hub's)
   Formats come from the exam bodies' own pages (sources listed per exam). Design is our own. */
(function (root) {
  'use strict';
  var isNode = typeof module !== 'undefined' && module.exports;
  var W = isNode ? {} : root;
  if (!isNode && W.__haExamSimLoaded) return;
  W.__haExamSimLoaded = 1;

  var READ_ON = '. Read on 26 Dec 2026.';
  var SRC = {
    rcpath: { label: 'RCPath Haematology exams page', url: 'https://www.rcpath.org/trainees/examinations/examinations-by-specialty/haematology.html' },
    rcfaq: { label: 'RCPath FRCPath Part 1 FAQs, Autumn 2026 (PDF)', url: 'https://www.rcpath.org/static/f2f46bbb-2e88-4417-b94ef4d6f3141f1c/da77b7c6-8e9c-467a-82aaf62bcda95f77/Part-1-FAQs-Autumn-2026.pdf' },
    p1fmt: { label: 'MRCP(UK) Part 1 format', url: 'https://www.thefederation.uk/examinations/part-1/format' },
    p1: { label: 'MRCP(UK) Part 1', url: 'https://www.thefederation.uk/examinations/part-1' },
    p1prep: { label: 'MRCP(UK) Part 1 preparation', url: 'https://www.thefederation.uk/examinations/part-1/preparation' },
    p2fmt: { label: 'MRCP(UK) Part 2 format', url: 'https://www.thefederation.uk/examinations/part-2/format' },
    boi: { label: 'USMLE 2027 Bulletin of Information (PDF)', url: 'https://www.usmle.org/sites/default/files/2026-08/2027Bulletin.pdf' },
    usw: { label: 'USMLE software updates for Step 1 and Step 2 CK (May 2026)', url: 'https://www.usmle.org/test-delivery-software-updates-step-2-ck-and-step-1-coming-may-2026' },
    usw3: { label: 'USMLE software updates 2026 (Step 3)', url: 'https://www.usmle.org/usmle-test-delivery-software-updates-coming-2026' },
    usq: { label: 'USMLE common questions', url: 'https://www.usmle.org/common-questions' },
    abim: { label: 'ABIM Hematology certification exam', url: 'https://www.abim.org/certification/becoming-certified-in-a-subspecialty/register-prepare-for-and-take-your-exam/hematology/' },
    abimday: { label: 'ABIM exam day: what to expect', url: 'https://www.abim.org/about/abim-exams/exam-day-what-to-expect/' },
    abimbp: { label: 'ABIM Hematology blueprint (PDF)', url: 'https://www.abim.org/media/334luvh1/hematology-cert.pdf' },
    eha: { label: 'EHA Exam page', url: 'https://ehaweb.org/education-training/test-and-tools/eha-exam' },
    ebmt: { label: 'EBMT Exam for physicians', url: 'https://www.ebmt.org/ebmt-exam-physicians' }
  };

  function blocks(sizes, min, label) { return sizes.map(function (n) { return { label: label, n: n, min: min }; }); }
  function rep(n, k) { var a = []; for (var i = 0; i < k; i++) a.push(n); return a; }

  // Every format line below is taken from the page named in src; see BUNDLE-PATCHES.md z1082.
  var SPECS = {
    frcpath: {
      platform: 'risr', exam: 'FRCPath Haematology Part 1', paperName: 'Paper 2 (MCQ/EMQ)',
      parts: [{ label: 'Paper 2', n: 125, min: 180 }], unit: 'Paper', breakMin: 0,
      tools: { flag: 1, strike: 1, calc: 1, bg: 1, zoom: 1 },
      facts: [
        'Paper 2 (MCQ/EMQ): 125 questions in 3 hours: 50 "best from five" and 75 extended matching. No marks are deducted for an incorrect answer.',
        'About 25% each: blood transfusion, general haematology, haematological oncology, haemostasis and thrombosis.',
        'Sat on the Risr platform in British Council test centres. You can move forwards and backwards, flag questions to revisit, strike out answers with the x beside them, use a basic on-screen calculator, enlarge images, and change the background colour (not the layout). Before submitting, the platform warns about unanswered or flagged questions.',
        'Part 1 also has Paper 1: four compulsory essays in 3 hours. This mock covers Paper 2 only.'
      ],
      notes: [
        'This bank has almost no extended-matching items, so all 125 are best-from-five.',
        'The 25% area split is not enforced: questions are not tagged by those four areas.'
      ],
      src: ['rcpath', 'rcfaq']
    },
    mrcp1: {
      platform: 'surpass', exam: 'MRCP(UK) Part 1', unit: 'Paper', breakMin: 0, opts: 5,
      parts: [{ label: 'Paper 1', n: 100, min: 180 }, { label: 'Paper 2', n: 100, min: 180 }],
      tools: { flag: 1 },
      facts: [
        'One-day exam: two papers, each 100 best-of-five questions in 3 hours (200 in all). Five options: one correct answer and four alternatives. One mark each, no negative marking.',
        'No images in Part 1. Computer-based, administered by Surpass at a test centre.',
        'Calculators are not permitted; pen and paper are provided for notes.'
      ],
      notes: [
        'The break between the two papers is not timed here: Paper 2 starts when you press Start.',
        'The specialty blueprint (for example 10 haematology, 25 clinical science) is not enforced: items are drawn at random from the Part 1 pool.'
      ],
      src: ['p1fmt', 'p1', 'p1prep']
    },
    mrcp2: {
      platform: 'surpass', exam: 'MRCP(UK) Part 2 Written', unit: 'Paper', breakMin: 0, opts: 5,
      parts: [{ label: 'Paper 1', n: 100, min: 180 }, { label: 'Paper 2', n: 100, min: 180 }],
      tools: { flag: 1 },
      facts: [
        'Two papers, each 100 best-of-five questions in 3 hours (200 in all). Five options; the distractors are close to the preferred answer. One mark each, no negative marking.',
        'Questions test diagnosis, investigation, management and prognosis, and may include clinical photographs, pathology slides, ECGs, X-rays, CT and MR scans and echocardiograms.',
        'Computer-based, administered by Surpass at test centres in the UK and internationally.'
      ],
      notes: [
        'The break between the two papers is not timed here.',
        'The specialty blueprint (19 cardiology, 9 haematology and so on) is not enforced.'
      ],
      src: ['p2fmt']
    },
    usmle1: {
      platform: 'nbme', exam: 'USMLE Step 1', unit: 'Block', breakMin: 55,
      parts: blocks(rep(20, 14), 30, 'Block'),
      tools: { mark: 1, labs: 1, notes: 1, calc: 1, settings: 1, hl: 1, strike: 1 },
      facts: [
        'About 280 questions in fourteen 30-minute blocks of 20 (since May 2026); a one-day exam of about 8 hours.',
        'You can review items only within the current block; once a block is closed you cannot go back to it.',
        '55 minutes of break time in total; time over the allowance is taken from testing time.',
        'The exam software has note taking, a standard calculator, enlarged text up to 2.2x, a settings menu and image contrast.'
      ],
      notes: [
        'Highlighting and strike-out are offered as in the USMLE tutorial; they are not described on the usmle.org pages read.',
        'Lab Values shows the reference ranges used in this bank, not the official USMLE sheet.'
      ],
      src: ['boi', 'usw', 'usq']
    },
    usmle2: {
      platform: 'nbme', exam: 'USMLE Step 2 CK', unit: 'Block', breakMin: 55,
      parts: blocks(rep(20, 12).concat(rep(19, 4)), 30, 'Block'),
      tools: { mark: 1, labs: 1, notes: 1, calc: 1, settings: 1, hl: 1, strike: 1 },
      facts: [
        'About 316 questions in sixteen 30-minute blocks of 18 to 20 (since May 2026); a one-day exam of about 9 hours.',
        'Review is possible only within the current block.',
        '55 minutes of break time in total; time over the allowance is taken from testing time.',
        'Note taking, a standard calculator and enlarged text up to 2.2x are built in.'
      ],
      notes: ['Highlighting and strike-out follow the USMLE tutorial, not a usmle.org page.', 'Lab Values shows this bank\'s reference ranges, not the official sheet.'],
      src: ['boi', 'usw', 'usq']
    },
    usmle3: {
      platform: 'nbme', exam: 'USMLE Step 3, Day 1 (FIP)', unit: 'Block', breakMin: 55,
      parts: blocks(rep(20, 4).concat(rep(19, 8)), 30, 'Block'),
      tools: { mark: 1, labs: 1, notes: 1, calc: 1, settings: 1, hl: 1, strike: 1 },
      facts: [
        'Day 1 (Foundations of Independent Practice): about 232 questions in twelve 30-minute blocks of 18 to 20, about 7 hours (from March 2026).',
        'Day 2 (Advanced Clinical Medicine): about 180 questions in nine 30-minute blocks plus 13 to 14 case simulations. This mock is Day 1.',
        'Review is possible only within the current block.'
      ],
      notes: ['Case simulations (CCS) are not in this bank.', 'Lab Values shows this bank\'s reference ranges, not the official sheet.'],
      src: ['boi', 'usw3']
    },
    abh: {
      platform: 'pearson', exam: 'ABIM Hematology Certification', unit: 'Session', breakMin: 100,
      parts: blocks(rep(60, 4), 120, 'Session'),
      tools: { flag: 1, strike: 1, hl: 1, calc: 1 },
      facts: [
        'About 10 hours in four sessions, each up to 60 single-best-answer questions in up to 2 hours (up to 240 in all, about 40 unscored pilot items).',
        '100 minutes of break time to divide between three breaks; coming back late takes time from the next session. You cannot return to a session after submitting it.',
        'At Pearson VUE test centres. The software lets you flag questions for review, strike through answer choices, highlight text, use a review screen before submitting, and use a calculator.'
      ],
      notes: ['Blueprint weights (neoplastic 35%, coagulation 27%, hematopoietic 25%, cellular therapy 8%, transfusion 5%) are shown for reference only: this bank is not tagged by those categories.'],
      src: ['abim', 'abimday', 'abimbp']
    },
    eha: {
      platform: 'web', exam: 'EHA European Hematology Exam', unit: 'Exam', breakMin: 0,
      parts: [{ label: 'Exam', n: 100, min: 150 }],
      tools: { flag: 1 },
      facts: [
        '100 multiple-choice questions in English in 2.5 hours, across the 8 sections of the European Hematology Curriculum.',
        'Sat at the EHA Congress, at a local proctored centre, or at home with online proctoring (ProctorU, Guardian browser). The passing score is set by Cito.'
      ],
      notes: ['The number of options per question and the navigation rules are not described on the EHA page; this mock lets you move back and forth and flag.', 'Section balance is not enforced.'],
      src: ['eha']
    },
    ebmt: {
      platform: 'web', exam: 'EBMT Physicians Exam', unit: 'Exam', breakMin: 0, opts: 4,
      parts: [{ label: 'Exam', n: 100, min: 150 }],
      tools: { flag: 1 },
      facts: [
        '100 multiple-choice questions, each with four options and one correct answer, in 150 minutes. One attempt only.',
        'Taken electronically on a laptop through the EBMT e-learning platform (on site in Rotterdam or online). The passing threshold is set after the exam, within 70% to 75%.'
      ],
      notes: ['Most items in this bank have five options; one wrong option is dropped at random so each question shows four.'],
      src: ['ebmt']
    }
  };

  // ---------- pure helpers ----------
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function shuffle(a, rnd) { a = a.slice(); rnd = rnd || Math.random; for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  var FIXED = /\b(all|none|both|neither) of (the )?(above|these|them)\b|^(both|neither)\b|^\s*[A-F]\s*(and|&)\s*[A-F]\s*$/i;
  function fixedOrder(opts) { return opts.length < 3 || opts.some(function (o) { return FIXED.test(String(o || '').trim()); }); }
  function secLabel(a) { return a === 'tx' ? 'Transplant material' : a === 'ch' ? 'Clinical hematology' : a === 'ug' ? 'USMLE Step 1' : a === 'mrcp1' ? 'MRCP Part 1' : a === 'mrcp2' ? 'MRCP Part 2' : a === 'usmle2' ? 'USMLE Step 2 CK' : a === 'usmle3' ? 'USMLE Step 3' : 'Question bank'; }
  function fmtClock(ms) { ms = Math.max(0, ms); var s = Math.floor(ms / 1000), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + String(m).padStart(2, '0') : String(m).padStart(2, '0')) + ':' + String(x).padStart(2, '0'); }
  function hoursText(min) { if (min % 60 === 0) { var h = min / 60; return h + (h === 1 ? ' hour' : ' hours'); } return min + ' minutes'; }

  // Lay the official structure over the items actually available. A part that is only
  // partly filled gets time in proportion (stated on the intro screen).
  function layParts(spec, n) {
    var out = [], from = 0;
    for (var i = 0; i < spec.parts.length && from < n; i++) {
      var p = spec.parts[i], k = Math.min(p.n, n - from);
      var min = k === p.n ? p.min : Math.max(1, Math.ceil(p.min * k / p.n));
      var same = spec.parts.filter(function (x) { return x.label === p.label; }).length > 1;
      out.push({ label: same ? p.label + ' ' + (i + 1) : p.label, n: k, min: min, full: k === p.n, from: from, to: from + k });
      from += k;
    }
    return out;
  }
  function totalOf(spec) { return spec.parts.reduce(function (a, p) { return a + p.n; }, 0); }
  function minutesOf(spec) { return spec.parts.reduce(function (a, p) { return a + p.min; }, 0); }

  function shapeLine(spec) {
    var ps = spec.parts, n = ps.length, t = totalOf(spec);
    if (spec.unit === 'Paper' && n > 1) return 'Real format: ' + n + ' papers of ' + ps[0].n + ' questions, ' + hoursText(ps[0].min) + ' each. Move back and forth within a paper and flag questions; no feedback until the end. Result is saved to your profile history.';
    if (spec.unit === 'Block') return 'Real format: ' + t + ' questions in ' + n + ' blocks of ' + ps[ps.length - 1].n + ' to ' + ps[0].n + ', ' + ps[0].min + ' minutes each, ' + spec.breakMin + ' minutes of break time. Review within the current block only; no feedback until the end. Result is saved to your profile history.';
    if (spec.unit === 'Session') return 'Real format: ' + n + ' sessions of up to ' + ps[0].n + ' questions, up to ' + hoursText(ps[0].min) + ' each, ' + spec.breakMin + ' minutes of break time. No return to a submitted session; no feedback until the end. Result is saved to your profile history.';
    return 'Real format: ' + t + ' questions in ' + hoursText(ps[0].min) + (spec.opts ? ', ' + spec.opts + ' options each' : '') + '. Move back and forth and flag questions; no feedback until the end. Result is saved to your profile history.';
  }

  var trackCache = {};
  function trackOverride(h) {
    try {
      if (!h || !SPECS[h.id]) return h;
      var c = trackCache[h.id];
      if (c && c.base === h) return c.out;
      var spec = SPECS[h.id];
      var pool = (h.verified || []).filter(function (x) { return typeof x === 'function'; });
      var out = Object.assign({}, h, {
        mock: Object.assign({}, h.mock, { count: totalOf(spec), minutes: minutesOf(spec) }),
        verified: pool.concat(spec.facts),
        unverified: spec.notes.slice(),
        src: spec.src.map(function (k) { return SRC[k]; }),
        simLine: '. ' + shapeLine(spec),
        readOn: READ_ON,
        sim: h.id
      });
      trackCache[h.id] = { base: h, out: out };
      return out;
    } catch (e) { return h; }
  }

  // Items from the app arrive as pool entries {q, sec, grp, morph, extra}.
  function buildItems(spec, entries, rnd) {
    return entries.map(function (en, i) {
      var q = en.q || en, opts = (q.options || []).map(String), ans = Number(q.answer);
      var idx = opts.map(function (_, k) { return k; });
      if (spec.opts && idx.length > spec.opts) {
        var wrong = shuffle(idx.filter(function (k) { return k !== ans; }), rnd).slice(0, spec.opts - 1);
        idx = idx.filter(function (k) { return k === ans || wrong.indexOf(k) >= 0; });
      }
      if (!fixedOrder(opts)) idx = shuffle(idx, rnd);
      return {
        k: i, sec: en.sec || '', grp: en.grp || '', img: !!en.extra,
        stem: String(q.stem || ''), ask: String(q.ask || ''), topic: String(q.topic || ''),
        opts: idx.map(function (k) { return opts[k]; }), key: idx.indexOf(ans), orig: opts, map: idx,
        rationale: String(q.rationale || q.explanation || ''), distractors: String(q.distractors || ''), source: String(q.source || '')
      };
    });
  }

  function newRun(E, entries, now, rnd) {
    var spec = SPECS[E.track];
    var items = buildItems(spec, entries, rnd);
    return {
      v: 1, track: E.track, title: spec.exam, items: items, parts: layParts(spec, items.length),
      part: 0, idx: 0, phase: 'intro', ans: {}, flag: {}, strike: {}, hl: {}, notes: {},
      deadline: 0, breakLeft: (spec.breakMin || 0) * 60000, breakAt: 0, sat: [], closedBy: {},
      ui: { panel: '', bg: 'white', zoom: 1, contrast: 1, filter: 'all', nav: false },
      startedAt: now, savedAt: now
    };
  }

  function partOf(st, i) { for (var p = 0; p < st.parts.length; p++) if (i >= st.parts[p].from && i < st.parts[p].to) return p; return -1; }
  function startPart(st, now) {
    var p = st.parts[st.part], over = 0;
    if (st.breakAt && SPECS[st.track].breakMin) { var used = now - st.breakAt; st.breakLeft -= used; if (st.breakLeft < 0) { over = -st.breakLeft; st.breakLeft = 0; } st.breakAt = 0; }
    st.breakAt = 0;
    st.deadline = now + Math.max(60000, p.min * 60000 - over);
    st.idx = p.from; st.phase = 'run'; st.ui.panel = '';
    if (st.sat.indexOf(st.part) < 0) st.sat.push(st.part);
    return st;
  }
  function endPart(st, now, why) {
    st.closedBy[st.part] = why || 'submit';
    st.ui.panel = '';
    if (st.part + 1 < st.parts.length) { st.part++; st.phase = 'break'; st.breakAt = now; }
    else { st.phase = 'done'; st.finishedAt = now; }
    return st;
  }
  function endExam(st, now) { st.phase = 'done'; st.finishedAt = now; st.breakAt = 0; return st; }

  function score(st) {
    var parts = st.sat.slice().sort(function (a, b) { return a - b; });
    var res = { right: 0, total: 0, sec: {}, by: {}, parts: [] };
    parts.forEach(function (p) {
      var P = st.parts[p], r = 0;
      for (var i = P.from; i < P.to; i++) {
        var it = st.items[i], ok = st.ans[i] === it.key ? 1 : 0;
        r += ok; res.right += ok; res.total++;
        var a = res.sec[it.sec] || [0, 0]; a[0] += ok; a[1]++; res.sec[it.sec] = a;
        var b = res.by[it.grp || secLabel(it.sec)] || [0, 0]; b[0] += ok; b[1]++; res.by[it.grp || secLabel(it.sec)] = b;
      }
      res.parts.push({ label: P.label, right: r, total: P.n, closedBy: st.closedBy[p] || '' });
    });
    return res;
  }
  function record(st, now) {
    var s = score(st), spec = SPECS[st.track];
    var sat = s.parts.length, of = st.parts.length;
    return { t: now, scope: st.track, title: spec.exam + ' mock' + (of > 1 ? ' (' + sat + ' of ' + of + ' ' + spec.unit.toLowerCase() + 's)' : ''), count: s.total, orig: 'both', morph: true, right: s.right, total: s.total, sec: s.sec, by: s.by };
  }

  // ---------- rendering (HTML strings; the browser glue below attaches events) ----------
  var BTN = function (act, label, extra, dis) { return '<button type="button" class="hxs-b" data-act="' + act + '"' + (extra || '') + (dis ? ' disabled' : '') + '>' + label + '</button>'; };

  function stemHTML(text, ranges) {
    if (!ranges || !ranges.length) return esc(text);
    var out = '', at = 0;
    ranges.slice().sort(function (a, b) { return a[0] - b[0]; }).forEach(function (r) {
      if (r[0] < at) return;
      out += esc(text.slice(at, r[0])) + '<mark class="hxs-hl">' + esc(text.slice(r[0], r[1])) + '</mark>'; at = r[1];
    });
    return out + esc(text.slice(at));
  }
  function addRange(list, s, e) {
    if (e <= s) return list || [];
    var all = (list || []).concat([[s, e]]).sort(function (a, b) { return a[0] - b[0]; }), out = [];
    all.forEach(function (r) { var l = out[out.length - 1]; if (l && r[0] <= l[1]) l[1] = Math.max(l[1], r[1]); else out.push([r[0], r[1]]); });
    return out;
  }

  function navHTML(st, spec) {
    var P = st.parts[st.part], h = '';
    for (var i = P.from; i < P.to; i++) {
      var c = 'hxs-nv' + (i === st.idx ? ' cur' : '') + (st.ans[i] != null ? ' ans' : '') + (st.flag[i] ? ' flg' : '');
      h += '<button type="button" class="' + c + '" data-act="go" data-i="' + i + '" aria-label="Question ' + (i - P.from + 1) + (st.ans[i] != null ? ', answered' : ', not answered') + (st.flag[i] ? ', flagged' : '') + '">' + (i - P.from + 1) + (st.flag[i] ? '<i class="hxs-fi"></i>' : '') + '</button>';
    }
    return h;
  }

  function questionHTML(st, spec) {
    var i = st.idx, it = st.items[i], P = st.parts[st.part], t = spec.tools, sk = st.strike[i] || {};
    var h = '<div class="hxs-q" style="font-size:' + (st.ui.zoom * 100) + '%">';
    if (it.img) h += '<div class="hxs-img" data-img="' + i + '"><span class="hxs-imgwait">Loading the image…</span></div>';
    h += '<div class="hxs-stem" data-hl="1">' + stemHTML(it.stem, st.hl[i]) + '</div>';
    if (it.ask) h += '<div class="hxs-ask">' + esc(it.ask) + '</div>';
    h += '<div class="hxs-opts" role="radiogroup">';
    it.opts.forEach(function (o, k) {
      var on = st.ans[i] === k;
      h += '<div class="hxs-opt' + (on ? ' on' : '') + (sk[k] ? ' struck' : '') + '">' +
        '<button type="button" class="hxs-ob" role="radio" aria-checked="' + on + '" data-act="pick" data-k="' + k + '"><span class="hxs-rad"></span><span class="hxs-let">' + String.fromCharCode(65 + k) + '</span><span class="hxs-ot">' + esc(o) + '</span></button>' +
        (t.strike ? '<button type="button" class="hxs-x" data-act="strike" data-k="' + k + '" aria-label="' + (sk[k] ? 'Undo strike-out' : 'Strike out') + ' option ' + String.fromCharCode(65 + k) + '" title="Strike out">' + (spec.platform === 'risr' ? '&times;' : '<s>abc</s>') + '</button>' : '') +
        '</div>';
    });
    h += '</div></div>';
    return h;
  }

  function panelHTML(st, spec) {
    var p = st.ui.panel, i = st.idx;
    if (p === 'calc') return '<div class="hxs-pan hxs-calc" role="dialog" aria-label="Calculator"><div class="hxs-ph">Calculator ' + BTN('panel', 'Close', ' data-p=""') + '</div><div class="hxs-cd" data-calc-display>' + esc(calcState.d) + '</div><div class="hxs-ck">' +
      ['7', '8', '9', '/', '4', '5', '6', '*', '1', '2', '3', '-', '0', '.', '=', '+', 'C', '±', '√', '%'].map(function (k) { return '<button type="button" data-act="calc" data-k="' + esc(k) + '">' + ({ '/': '÷', '*': '×', '-': '−' }[k] || esc(k)) + '</button>'; }).join('') + '</div></div>';
    if (p === 'labs') return '<div class="hxs-pan hxs-labs" role="dialog" aria-label="Lab values"><div class="hxs-ph">Lab Values ' + BTN('panel', 'Close', ' data-p=""') + '</div><p class="hxs-small">Reference ranges used in this bank (not the official USMLE sheet).</p>' + LABS.map(function (g) { return '<h4>' + esc(g[0]) + '</h4><table>' + g[1].map(function (r) { return '<tr><td>' + esc(r[0]) + '</td><td>' + esc(r[1]) + '</td></tr>'; }).join('') + '</table>'; }).join('') + '</div>';
    if (p === 'notes') return '<div class="hxs-pan hxs-notes" role="dialog" aria-label="Notes"><div class="hxs-ph">Notes for this item ' + BTN('panel', 'Close', ' data-p=""') + '</div><textarea data-notes="' + i + '" rows="8">' + esc(st.notes[i] || '') + '</textarea></div>';
    if (p === 'settings') return '<div class="hxs-pan" role="dialog" aria-label="Settings"><div class="hxs-ph">Settings ' + BTN('panel', 'Close', ' data-p=""') + '</div><p>Text size</p><div>' + [1, 1.3, 1.6, 2.2].map(function (z) { return BTN('zoom', z + 'x', ' data-z="' + z + '"' + (st.ui.zoom === z ? ' aria-pressed="true"' : '')); }).join('') + '</div><p>Image contrast</p><div>' + [0.8, 1, 1.3, 1.6].map(function (z) { return BTN('contrast', Math.round(z * 100) + '%', ' data-z="' + z + '"' + (st.ui.contrast === z ? ' aria-pressed="true"' : '')); }).join('') + '</div></div>';
    if (p === 'bg') return '<div class="hxs-pan" role="dialog" aria-label="Background colour"><div class="hxs-ph">Background colour ' + BTN('panel', 'Close', ' data-p=""') + '</div><div>' + [['white', 'White'], ['cream', 'Cream'], ['blue', 'Pale blue'], ['grey', 'Grey'], ['dark', 'Dark']].map(function (b) { return BTN('bg', b[1], ' data-bg="' + b[0] + '"' + (st.ui.bg === b[0] ? ' aria-pressed="true"' : '')); }).join('') + '</div></div>';
    return '';
  }

  function headerHTML(st, spec) {
    var P = st.parts[st.part], n = st.idx - P.from + 1, t = spec.tools, i = st.idx;
    var clock = '<span class="hxs-clock" data-clock aria-label="Time remaining">' + fmtClock(st.deadline - Date.now()) + '</span>';
    var navT = '<button type="button" class="hxs-b hxs-navt" data-act="navtoggle" aria-label="Question list">&#9776;</button>';
    if (spec.platform === 'nbme') {
      return '<div class="hxs-top">' + navT + '<div class="hxs-tl"><b>Item ' + n + ' of ' + P.n + '</b><small>Block ' + (st.part + 1) + ' of ' + st.parts.length + '</small></div>' +
        '<label class="hxs-mark"><input type="checkbox" data-act="flag"' + (st.flag[i] ? ' checked' : '') + '> Mark</label>' +
        '<div class="hxs-arrows">' + BTN('prev', '&#9664; Previous', '', st.idx <= P.from) + BTN('next', 'Next &#9654;', '', st.idx >= P.to - 1) + '</div>' +
        '<div class="hxs-tools">' + (t.hl ? BTN('hlmode', 'Highlight', st.ui.hlOn ? ' aria-pressed="true"' : '') : '') + BTN('panel', 'Lab Values', ' data-p="labs"') + BTN('panel', 'Notes', ' data-p="notes"') + BTN('panel', 'Calculator', ' data-p="calc"') + BTN('panel', 'Settings', ' data-p="settings"') + '</div></div>';
    }
    if (spec.platform === 'risr') {
      return '<div class="hxs-top">' + navT + '<div class="hxs-tl"><b>' + esc(spec.exam) + '</b><small>' + esc(spec.paperName) + '</small></div><div class="hxs-tc">Question ' + n + ' of ' + P.n + '</div>' +
        '<div class="hxs-tools">' + BTN('panel', 'Calculator', ' data-p="calc"') + BTN('panel', 'Background', ' data-p="bg"') + '</div>' + clock + '</div>';
    }
    if (spec.platform === 'pearson') {
      return '<div class="hxs-top">' + navT + '<div class="hxs-tl"><b>' + esc(spec.exam) + '</b><small>Session ' + (st.part + 1) + ' of ' + st.parts.length + '</small></div><div class="hxs-tc">Question ' + n + ' of ' + P.n + '</div>' +
        '<div class="hxs-tools">' + BTN('hlmode', 'Highlight', st.ui.hlOn ? ' aria-pressed="true"' : '') + BTN('clearhl', 'Clear highlights') + BTN('panel', 'Calculator', ' data-p="calc"') + '</div>' + clock + '</div>';
    }
    if (spec.platform === 'surpass') {
      return '<div class="hxs-top">' + navT + '<div class="hxs-tl"><b>' + esc(spec.exam) + '</b><small>' + esc(P.label) + ' of ' + st.parts.length + '</small></div><div class="hxs-tc">Question ' + n + ' of ' + P.n + '</div>' + clock + '</div>';
    }
    return '<div class="hxs-top">' + navT + '<div class="hxs-tl"><b>' + esc(spec.exam) + '</b><small>Question ' + n + ' of ' + P.n + '</small></div>' + clock + '</div>';
  }

  function footerHTML(st, spec) {
    var P = st.parts[st.part], i = st.idx, fl = st.flag[i];
    if (spec.platform === 'nbme') return '<div class="hxs-bot"><span>Block Time Remaining: <b class="hxs-clock" data-clock>' + fmtClock(st.deadline - Date.now()) + '</b></span>' + BTN('review', 'Review') + BTN('endpart', 'End Block', ' class="hxs-b hxs-end"') + '</div>';
    var flagB = BTN('flag', fl ? 'Unflag' : (spec.platform === 'pearson' ? 'Flag for Review' : 'Flag'), fl ? ' aria-pressed="true"' : '');
    var endL = spec.platform === 'pearson' ? 'Review Screen' : spec.platform === 'risr' ? 'Submit paper' : spec.platform === 'surpass' ? 'Review and finish' : 'Review and submit';
    return '<div class="hxs-bot">' + BTN('prev', 'Previous', '', i <= P.from) + flagB + BTN('next', 'Next', '', i >= P.to - 1) + BTN('review', endL, ' class="hxs-b hxs-end"') + '</div>';
  }

  function introHTML(st, spec) {
    var P = st.parts[st.part], first = st.sat.length === 0, more = st.parts.length > 1;
    var h = '<div class="hxs-page"><h2>' + esc(spec.exam) + (spec.paperName ? ': ' + esc(spec.paperName) : '') + '</h2>';
    if (first) {
      h += '<p><b>' + st.items.length + ' questions' + (more ? ' in ' + st.parts.length + ' ' + spec.unit.toLowerCase() + 's' : '') + '.</b> ' + esc(spec.facts[0]) + '</p><ul>' + spec.facts.slice(1).map(function (f) { return '<li>' + esc(f) + '</li>'; }).join('') + '</ul>';
      var short = st.parts.filter(function (p) { return !p.full; });
      if (st.items.length < totalOf(spec)) h += '<p class="hxs-warn">The real exam has ' + totalOf(spec) + ' questions; this bank has ' + st.items.length + ' for it, so ' + (short.length ? 'the last ' + spec.unit.toLowerCase() + ' is shorter and its time is cut in proportion.' : 'fewer ' + spec.unit.toLowerCase() + 's are sat.') + '</p>';
      h += '<p class="hxs-small">The clock keeps running if you leave; the mock is kept on this device so you can come back to it.</p>';
    }
    h += '<div class="hxs-card"><b>' + esc(P.label) + (more ? ' of ' + st.parts.length : '') + '</b>: ' + P.n + ' questions, ' + hoursText(P.min) + '.</div>';
    h += '<div class="hxs-row">' + BTN('start', first ? 'Start ' + esc(P.label) : 'Start ' + esc(P.label), ' class="hxs-b hxs-go"') + BTN('quit', 'Leave without starting') + '</div></div>';
    return h;
  }

  function breakHTML(st, spec) {
    var P = st.parts[st.part], prev = st.parts[st.part - 1], done = st.sat.length;
    var h = '<div class="hxs-page"><h2>' + esc(prev.label) + ' ' + (st.closedBy[st.part - 1] === 'time' ? 'ended: time ran out' : 'submitted') + '</h2>';
    if (spec.breakMin) h += '<p class="hxs-brk">Break time remaining: <b data-break>' + fmtClock(st.breakLeft - (Date.now() - st.breakAt)) + '</b></p><p class="hxs-small">' + (spec.platform === 'nbme' ? 'Break time over the ' + spec.breakMin + '-minute allowance is taken from the next block.' : 'Coming back late takes the extra time from the next session.') + '</p>';
    else h += '<p>Take a break if you need one. ' + esc(P.label) + ' starts when you press Start.</p>';
    h += '<div class="hxs-card"><b>Next: ' + esc(P.label) + ' of ' + st.parts.length + '</b>, ' + P.n + ' questions, ' + hoursText(P.min) + '.</div>';
    h += '<div class="hxs-row">' + BTN('start', 'Start ' + esc(P.label), ' class="hxs-b hxs-go"') + BTN('endexam', 'End the exam here and see my score (' + done + ' of ' + st.parts.length + ' ' + spec.unit.toLowerCase() + 's sat)') + '</div></div>';
    return h;
  }

  function reviewHTML(st, spec) {
    var P = st.parts[st.part], un = 0, fl = 0, h = '';
    for (var i = P.from; i < P.to; i++) { if (st.ans[i] == null) un++; if (st.flag[i]) fl++; }
    var endWord = spec.platform === 'nbme' ? 'End Block' : spec.unit === 'Session' ? 'Submit session' : spec.unit === 'Paper' ? 'Submit ' + P.label : 'Submit the exam';
    h += '<div class="hxs-page"><h2>Review: ' + esc(P.label) + '</h2>';
    h += '<p>' + (P.n - un) + ' answered, <b>' + un + ' unanswered</b>, <b>' + fl + ' flagged</b>. ' + (un ? 'Unanswered questions score nothing. ' : '') + (st.part + 1 < st.parts.length || spec.unit !== 'Exam' ? 'Once submitted you cannot come back to this ' + spec.unit.toLowerCase() + '.' : 'Once submitted the exam is marked.') + '</p>';
    h += '<div class="hxs-grid">';
    for (var j = P.from; j < P.to; j++) h += '<button type="button" data-act="go" data-i="' + j + '" class="hxs-rv' + (st.ans[j] != null ? ' ans' : '') + (st.flag[j] ? ' flg' : '') + '"><b>' + (j - P.from + 1) + '</b><span>' + (st.ans[j] != null ? String.fromCharCode(65 + st.ans[j]) : 'Unanswered') + (st.flag[j] ? ' · Flagged' : '') + '</span></button>';
    h += '</div><div class="hxs-row">' + BTN('back', 'Return to the questions') + (fl ? BTN('goflag', 'Review flagged') : '') + (un ? BTN('gounans', 'Review unanswered') : '') + BTN('submit', endWord, ' class="hxs-b hxs-end"') + '</div><p class="hxs-small">' + BTN('quit', 'Leave for now') + ' The mock stays saved on this device and the clock keeps running.</p></div>';
    return h;
  }

  function distHTML(it) {
    var d = it.distractors; if (!d) return '';
    var g = d.split(/(?:^|\s)([A-F])\s*:\s*/); if (g.length && g[0].trim() === '') g = g.slice(1);
    var pairs = []; for (var f = 0; f + 1 < g.length; f += 2) pairs.push([g[f], g[f + 1]]);
    if (!pairs.length || pairs.length !== it.orig.length) return '<div class="hxs-dist">' + esc(d) + '</div>';
    return '<div class="hxs-dist">' + pairs.map(function (p) { var o = 'ABCDEF'.indexOf(p[0]), di = it.map.indexOf(o); return di < 0 ? '' : '<p><b>' + String.fromCharCode(65 + di) + '.</b> ' + esc(p[1].trim()) + '</p>'; }).join('') + '</div>';
  }

  function resultHTML(st, spec) {
    var s = score(st), pc = s.total ? Math.round(100 * s.right / s.total) : 0, h = '<div class="hxs-page hxs-res">';
    h += '<h2>' + esc(spec.exam) + ' mock: ' + s.right + ' of ' + s.total + ' (' + pc + '%)</h2>';
    if (s.parts.length > 1 || st.parts.length > 1) h += '<table class="hxs-t">' + s.parts.map(function (p) { return '<tr><td>' + esc(p.label) + (p.closedBy === 'time' ? ' (time ran out)' : '') + '</td><td>' + p.right + ' of ' + p.total + '</td><td>' + Math.round(100 * p.right / p.total) + '%</td></tr>'; }).join('') + '</table>';
    var by = Object.keys(s.by).map(function (k) { return [k, s.by[k]]; }).sort(function (a, b) { return b[1][1] - a[1][1]; });
    h += '<details><summary>By source</summary><table class="hxs-t">' + by.map(function (r) { return '<tr><td>' + esc(r[0]) + '</td><td>' + r[1][0] + ' of ' + r[1][1] + '</td><td>' + Math.round(100 * r[1][0] / r[1][1]) + '%</td></tr>'; }).join('') + '</table></details>';
    var f = st.ui.filter || 'all';
    h += '<div class="hxs-row">' + [['all', 'All'], ['wrong', 'Incorrect and unanswered'], ['flag', 'Flagged']].map(function (x) { return BTN('filter', x[1], ' data-f="' + x[0] + '"' + (f === x[0] ? ' aria-pressed="true"' : '')); }).join('') + BTN('quit', 'Back to the bank', ' class="hxs-b hxs-go"') + '</div>';
    var sat = {}; st.sat.forEach(function (p) { sat[p] = 1; });
    st.items.forEach(function (it, i) {
      var p = partOf(st, i); if (!sat[p]) return;
      var ok = st.ans[i] === it.key;
      if (f === 'wrong' && ok) return; if (f === 'flag' && !st.flag[i]) return;
      h += '<div class="hxs-ri ' + (ok ? 'ok' : 'no') + '"><div class="hxs-rh">' + esc(st.parts[p].label) + ', question ' + (i - st.parts[p].from + 1) + ': ' + (ok ? 'correct' : st.ans[i] == null ? 'not answered' : 'incorrect') + (st.flag[i] ? ' · flagged' : '') + '</div>';
      if (it.img) h += '<div class="hxs-img" data-img="' + i + '"></div>';
      h += '<div class="hxs-stem">' + esc(it.stem) + '</div>' + (it.ask ? '<div class="hxs-ask">' + esc(it.ask) + '</div>' : '') + '<ol class="hxs-ro" type="A">' + it.opts.map(function (o, k) { return '<li class="' + (k === it.key ? 'key' : '') + (st.ans[i] === k && k !== it.key ? ' bad' : '') + '">' + esc(o) + (k === it.key ? ' <em>(correct)</em>' : st.ans[i] === k ? ' <em>(your answer)</em>' : '') + '</li>'; }).join('') + '</ol>';
      if (it.rationale) h += '<div class="hxs-rat">' + esc(it.rationale) + '</div>';
      h += distHTML(it) + (it.source ? '<div class="hxs-src">Source: ' + esc(it.source) + '</div>' : '') + '</div>';
    });
    return h + '</div>';
  }

  function renderHTML(st) {
    var spec = SPECS[st.track];
    var cls = 'hxs-shell hxs-' + spec.platform + ' hxs-bg-' + (st.ui.bg || 'white') + (st.ui.nav ? ' hxs-navopen' : '') + (st.ui.hlOn ? ' hxs-hlon' : '');
    if (st.phase === 'intro') return '<div class="' + cls + '">' + introHTML(st, spec) + '</div>';
    if (st.phase === 'break') return '<div class="' + cls + '">' + breakHTML(st, spec) + '</div>';
    if (st.phase === 'done') return '<div class="' + cls + '">' + resultHTML(st, spec) + '</div>';
    if (st.phase === 'review') return '<div class="' + cls + '">' + headerHTML(st, spec) + reviewHTML(st, spec) + '</div>';
    return '<div class="' + cls + '">' + headerHTML(st, spec) + '<div class="hxs-body"><nav class="hxs-nav" aria-label="Questions in this ' + spec.unit.toLowerCase() + '">' + navHTML(st, spec) + '</nav><main class="hxs-main">' + questionHTML(st, spec) + '</main>' + panelHTML(st, spec) + '</div>' + footerHTML(st, spec) + '</div>';
  }

  // ---------- actions (pure on state, apart from Date) ----------
  var calcState = { d: '0', acc: null, op: null, fresh: true };
  function calcKey(k) {
    var c = calcState, cur = parseFloat(c.d) || 0;
    function apply(a, b, op) { return op === '+' ? a + b : op === '-' ? a - b : op === '*' ? a * b : op === '/' ? (b === 0 ? NaN : a / b) : b; }
    function show(v) { if (!isFinite(v)) return 'Error'; var s = String(Math.round(v * 1e10) / 1e10); return s.length > 14 ? v.toPrecision(10) : s; }
    if (/^[0-9]$/.test(k)) { c.d = c.fresh || c.d === '0' ? k : (c.d.length < 14 ? c.d + k : c.d); c.fresh = false; }
    else if (k === '.') { if (c.fresh) { c.d = '0.'; c.fresh = false; } else if (c.d.indexOf('.') < 0) c.d += '.'; }
    else if (k === 'C') { c.d = '0'; c.acc = null; c.op = null; c.fresh = true; }
    else if (k === '±') { c.d = show(-cur); }
    else if (k === '√') { c.d = show(Math.sqrt(cur)); c.fresh = true; }
    else if (k === '%') { c.d = show(c.acc != null ? c.acc * cur / 100 : cur / 100); c.fresh = true; }
    else if (k === '=') { if (c.op != null && c.acc != null) { c.d = show(apply(c.acc, cur, c.op)); c.acc = null; c.op = null; } c.fresh = true; }
    else { if (c.op != null && c.acc != null && !c.fresh) { var v = apply(c.acc, cur, c.op); c.d = show(v); c.acc = v; } else c.acc = cur; c.op = k; c.fresh = true; }
    return c.d;
  }

  function act(st, a, data, now) {
    var P = st.parts[st.part], spec = SPECS[st.track];
    switch (a) {
      case 'start': return startPart(st, now);
      case 'pick': if (st.phase !== 'run') return st; st.ans[st.idx] = +data.k; return st;
      case 'strike': var s = st.strike[st.idx] = st.strike[st.idx] || {}; s[data.k] = !s[data.k]; if (!s[data.k]) delete s[data.k]; return st;
      case 'flag': if (st.flag[st.idx]) delete st.flag[st.idx]; else st.flag[st.idx] = 1; return st;
      case 'prev': if (st.idx > P.from) st.idx--; return st;
      case 'next': if (st.idx < P.to - 1) st.idx++; return st;
      case 'go': var i = +data.i; if (i >= P.from && i < P.to) { st.idx = i; st.phase = 'run'; st.ui.nav = false; } return st;
      case 'review': st.phase = 'review'; st.ui.panel = ''; return st;
      case 'endpart': st.phase = 'review'; return st;
      case 'back': st.phase = 'run'; return st;
      case 'goflag': case 'gounans':
        for (var j = P.from; j < P.to; j++) if (a === 'goflag' ? st.flag[j] : st.ans[j] == null) { st.idx = j; break; }
        st.phase = 'run'; return st;
      case 'submit': return endPart(st, now, 'submit');
      case 'timeup': return endPart(st, now, 'time');
      case 'endexam': return endExam(st, now);
      case 'panel': st.ui.panel = st.ui.panel === data.p ? '' : (data.p || ''); return st;
      case 'navtoggle': st.ui.nav = !st.ui.nav; return st;
      case 'zoom': st.ui.zoom = +data.z || 1; return st;
      case 'contrast': st.ui.contrast = +data.z || 1; return st;
      case 'bg': st.ui.bg = data.bg || 'white'; return st;
      case 'hlmode': st.ui.hlOn = !st.ui.hlOn; return st;
      case 'clearhl': delete st.hl[st.idx]; return st;
      case 'hl': st.hl[st.idx] = addRange(st.hl[st.idx], +data.s, +data.e); return st;
      case 'notes': if (data.text) st.notes[st.idx] = data.text; else delete st.notes[st.idx]; return st;
      case 'filter': st.ui.filter = data.f || 'all'; return st;
    }
    return st;
  }

  // Lab reference ranges (conventional units) shown in the USMLE-style mock.
  var LABS = [
    ['Hematologic', [['Hemoglobin', 'Male 13.5–17.5 g/dL; female 12.0–16.0 g/dL'], ['Hematocrit', 'Male 41–53%; female 36–46%'], ['MCV', '80–100 fL'], ['MCH', '25–35 pg/cell'], ['MCHC', '31–36% Hb/cell'], ['Reticulocyte count', '0.5–1.5%'], ['Leukocyte count', '4,500–11,000/mm³'], ['Platelet count', '150,000–400,000/mm³'], ['Segmented neutrophils', '54–62%'], ['Lymphocytes', '25–33%'], ['Monocytes', '3–7%'], ['Eosinophils', '1–3%'], ['ESR (Westergren)', 'Male 0–15 mm/h; female 0–20 mm/h'], ['Prothrombin time', '11–15 seconds'], ['Partial thromboplastin time (activated)', '25–40 seconds'], ['Fibrinogen', '200–400 mg/dL']]],
    ['Serum', [['Sodium', '136–146 mEq/L'], ['Potassium', '3.5–5.0 mEq/L'], ['Chloride', '95–105 mEq/L'], ['Bicarbonate', '22–28 mEq/L'], ['Urea nitrogen', '7–18 mg/dL'], ['Creatinine', '0.6–1.2 mg/dL'], ['Glucose, fasting', '70–100 mg/dL'], ['Calcium', '8.4–10.2 mg/dL'], ['Magnesium', '1.5–2.0 mg/dL'], ['Phosphorus', '3.0–4.5 mg/dL'], ['Albumin', '3.5–5.5 g/dL'], ['Total protein', '6.0–7.8 g/dL'], ['Bilirubin, total', '0.1–1.0 mg/dL'], ['Bilirubin, direct', '0.0–0.3 mg/dL'], ['ALT', '10–40 U/L'], ['AST', '12–38 U/L'], ['Alkaline phosphatase', '25–100 U/L'], ['Lactate dehydrogenase', '45–200 U/L'], ['Iron', '50–170 µg/dL'], ['Total iron-binding capacity', '250–400 µg/dL'], ['Ferritin', 'Male 20–250 ng/mL; female 10–120 ng/mL'], ['Uric acid', '3.0–8.2 mg/dL'], ['TSH', '0.4–4.0 µU/mL']]],
    ['Arterial blood gas (room air)', [['pH', '7.35–7.45'], ['PCO₂', '33–45 mm Hg'], ['PO₂', '75–105 mm Hg']]]
  ];

  var core = { SPECS: SPECS, SRC: SRC, layParts: layParts, buildItems: buildItems, newRun: newRun, act: act, score: score, record: record, renderHTML: renderHTML, trackOverride: trackOverride, shapeLine: shapeLine, totalOf: totalOf, minutesOf: minutesOf, addRange: addRange, stemHTML: stemHTML, calcKey: calcKey, calcState: calcState, fixedOrder: fixedOrder, fmtClock: fmtClock };
  if (isNode) { module.exports = core; return; }

  // ---------- browser glue ----------
  var KEY = 'ha-exam-sim-v1', PEND = 'ha-exam-pending-v1';
  var st = null, saveFn = null, host = null, extras = {}, imgNodes = {}, tick = 0, vendorP = null, prevOverflow = '';

  function persist() { try { if (st && st.phase !== 'done') { st.savedAt = Date.now(); localStorage.setItem(KEY, JSON.stringify(st)); } else localStorage.removeItem(KEY); } catch (e) { } }
  function pending(rec) { try { var a = JSON.parse(localStorage.getItem(PEND) || '[]'); if (rec) { a.push(rec); localStorage.setItem(PEND, JSON.stringify(a)); } return a; } catch (e) { return []; } }
  function flushPending(save) { if (typeof save !== 'function') return; var a = pending(); if (!a.length) return; try { a.forEach(function (r) { save(r); }); localStorage.removeItem(PEND); } catch (e) { } }
  function saveResult() {
    var rec = record(st, st.finishedAt || Date.now());
    if (!rec.total) return;
    if (typeof saveFn === 'function') { try { saveFn(rec); return; } catch (e) { } }
    pending(rec);
  }

  function vendor() {
    if (vendorP) return vendorP;
    var url = null;
    try { (performance.getEntriesByType('resource') || []).forEach(function (e) { if (/\/assets\/vendor-[\w-]+\.js(\?|$)/.test(e.name)) url = e.name; }); } catch (e) { }
    if (!url) try { var l = document.querySelector('link[rel="modulepreload"][href*="vendor-"]'); if (l) url = new URL(l.getAttribute('href'), location.href).href; } catch (e) { }
    vendorP = url ? import(url).then(function (m) { for (var k in m) if (m[k] && typeof m[k].createRoot === 'function') return m[k]; throw new Error('no createRoot'); }) : Promise.reject(new Error('vendor not found'));
    vendorP.catch(function () { });
    return vendorP;
  }
  function mountImages() {
    if (!host) return;
    var slots = host.querySelectorAll('[data-img]');
    for (var s = 0; s < slots.length; s++) (function (slot) {
      var i = +slot.getAttribute('data-img');
      if (imgNodes[i]) { slot.innerHTML = ''; slot.appendChild(imgNodes[i]); slot.style.filter = 'contrast(' + (st.ui.contrast || 1) + ')'; return; }
      if (!extras[i]) { slot.innerHTML = '<span class="hxs-imgwait">The image for this question could not be shown here' + (st.items[i] && st.items[i].img ? ' after the app was reopened' : '') + '.</span>'; return; }
      vendor().then(function (RD) {
        var div = document.createElement('div'); div.className = 'hxs-imgin';
        RD.createRoot(div).render(extras[i]); imgNodes[i] = div;
        var again = host && host.querySelector('[data-img="' + i + '"]'); if (again) { again.innerHTML = ''; again.appendChild(div); }
      }).catch(function () { slot.innerHTML = '<span class="hxs-imgwait">The image could not be shown in exam view.</span>'; });
    })(slots[s]);
  }

  function draw() {
    if (!host) return;
    var keepScroll = host.querySelector('.hxs-main, .hxs-page'), top = keepScroll ? keepScroll.scrollTop : 0, sameQ = host.getAttribute('data-q') === st.phase + ':' + st.idx;
    host.innerHTML = renderHTML(st);
    host.setAttribute('data-q', st.phase + ':' + st.idx);
    var sc = host.querySelector('.hxs-main, .hxs-page'); if (sc && sameQ) sc.scrollTop = top;
    mountImages();
    persist();
  }
  function doAct(a, data) {
    var before = st.phase;
    act(st, a, data || {}, Date.now());
    if (st.phase === 'done' && before !== 'done') saveResult();
    draw();
  }

  function onTick() {
    if (!st || !host) return;
    var now = Date.now();
    if ((st.phase === 'run' || st.phase === 'review') && now >= st.deadline) { doAct('timeup'); return; }
    var c = host.querySelectorAll('[data-clock]');
    for (var i = 0; i < c.length; i++) { c[i].textContent = fmtClock(st.deadline - now); c[i].classList.toggle('low', st.deadline - now < 5 * 60000); }
    var b = host.querySelector('[data-break]'); if (b) { var left = st.breakLeft - (now - st.breakAt); b.textContent = (left < 0 ? 'over by ' : '') + fmtClock(Math.abs(left)); }
  }

  function textOffset(rootEl, node, off) {
    var w = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT), n, at = 0;
    while ((n = w.nextNode())) { if (n === node) return at + off; at += n.nodeValue.length; }
    return -1;
  }
  function onMouseUp() {
    if (!st || !st.ui.hlOn || st.phase !== 'run') return;
    var sel = window.getSelection && window.getSelection(); if (!sel || sel.isCollapsed || !sel.rangeCount) return;
    var r = sel.getRangeAt(0), stem = host.querySelector('.hxs-stem[data-hl]'); if (!stem || !stem.contains(r.startContainer) || !stem.contains(r.endContainer)) return;
    var s = textOffset(stem, r.startContainer, r.startOffset), e = textOffset(stem, r.endContainer, r.endOffset);
    sel.removeAllRanges();
    if (s >= 0 && e > s) doAct('hl', { s: s, e: e });
  }

  function onClick(ev) {
    var b = ev.target.closest && ev.target.closest('[data-act]'); if (!b || !host.contains(b) || b.disabled) return;
    var a = b.getAttribute('data-act'), d = {};
    ['k', 'i', 'p', 'z', 'bg', 'f'].forEach(function (x) { if (b.hasAttribute('data-' + x)) d[x] = b.getAttribute('data-' + x); });
    if (a === 'calc') { calcKey(d.k); var disp = host.querySelector('[data-calc-display]'); if (disp) disp.textContent = calcState.d; return; }
    if (a === 'quit') { close(); return; }
    if (a === 'endexam' && !window.confirm('End the exam now? Only the ' + st.sat.length + ' ' + SPECS[st.track].unit.toLowerCase() + '(s) you have sat are scored.')) return;
    if (a === 'submit') {
      var P = st.parts[st.part], un = 0; for (var i = P.from; i < P.to; i++) if (st.ans[i] == null) un++;
      if (!window.confirm((un ? un + ' question(s) are unanswered. ' : '') + 'Submit ' + P.label + '? You cannot come back to it.')) return;
    }
    ev.preventDefault();
    doAct(a, d);
  }
  function onKey(ev) {
    if (!st || st.phase !== 'run' || /^(TEXTAREA|INPUT)$/.test((ev.target && ev.target.tagName) || '')) return;
    var k = ev.key;
    if (k === 'ArrowRight') { doAct('next'); ev.preventDefault(); }
    else if (k === 'ArrowLeft') { doAct('prev'); ev.preventDefault(); }
    else if (/^[a-fA-F]$/.test(k) && !ev.ctrlKey && !ev.metaKey && !ev.altKey) { var n = k.toUpperCase().charCodeAt(0) - 65; if (n < st.items[st.idx].opts.length) doAct('pick', { k: n }); }
  }
  function onInput(ev) { var t = ev.target; if (t && t.hasAttribute && t.hasAttribute('data-notes')) { st.notes[+t.getAttribute('data-notes')] = t.value; persist(); } if (t && t.getAttribute && t.getAttribute('data-act') === 'flag' && t.type === 'checkbox') { doAct('flag'); } }

  function open() {
    if (!host) {
      host = document.createElement('div'); host.id = 'ha-exam-sim'; host.setAttribute('role', 'application'); host.setAttribute('aria-label', 'Mock exam');
      document.body.appendChild(host);
      host.addEventListener('click', function (ev) { if (ev.target && ev.target.type === 'checkbox') return; onClick(ev); });
      host.addEventListener('change', onInput); host.addEventListener('input', onInput);
      host.addEventListener('mouseup', onMouseUp); host.addEventListener('touchend', function () { setTimeout(onMouseUp, 30); });
      document.addEventListener('keydown', onKey);
      prevOverflow = document.documentElement.style.overflow; document.documentElement.style.overflow = 'hidden';
    }
    clearInterval(tick); tick = setInterval(onTick, 1000);
    hideResume(); draw();
  }
  function close() {
    if (st && st.phase !== 'done' && st.phase !== 'intro' && !window.confirm('Leave the mock? It stays saved on this device and the clock keeps running; you can come back to it.')) return;
    if (st && st.phase === 'intro' && st.sat.length === 0) { st = null; try { localStorage.removeItem(KEY); } catch (e) { } }
    clearInterval(tick);
    if (host) { document.removeEventListener('keydown', onKey); host.remove(); host = null; document.documentElement.style.overflow = prevOverflow; }
    if (st && st.phase === 'done') { st = null; try { localStorage.removeItem(KEY); } catch (e) { } }
    imgNodes = {};
    showResume();
  }

  W.__haExamTrack = trackOverride;
  W.__haExamSim = function (E, entries, save) {
    try {
      if (!E || !E.track || !SPECS[E.track] || !entries || !entries.length) return false;
      flushPending(save);
      saveFn = save; extras = {}; imgNodes = {};
      entries.forEach(function (en, i) { if (en && en.extra) extras[i] = en.extra; });
      st = newRun(E, entries, Date.now());
      calcState.d = '0'; calcState.acc = null; calcState.op = null;
      open();
      return true;
    } catch (e) { try { console.warn('exam-sim', e); } catch (x) { } return false; }
  };

  // The MRCP / USMLE deck, built exactly as the Exam hub builds it (window.__deckCache).
  function parseOpts(v) {
    if (Array.isArray(v)) return v.map(String).filter(function (x) { return String(x).trim().length; });
    var s = String(v == null ? '' : v).trim(); if (!s) return []; if (s.charAt(0) !== '[') return [s];
    var out = [], cur = '', inq = false, escd = false;
    for (var i = 1; i < s.length; i++) { var c = s.charAt(i); if (escd) { cur += c; escd = false; continue; } if (c === '\\') { escd = true; continue; } if (inq) { if (c === "'") inq = false; else cur += c; continue; } if (c === "'") { inq = true; continue; } if (c === ',' || c === ']') { var t = cur.trim(); if (t.length) out.push(t); cur = ''; continue; } cur += c; }
    var e = cur.trim(); if (e.length) out.push(e); return out;
  }
  function deckItem(x, sec, grp) {
    var o = parseOpts(x && x.options); if (o.length < 2) return null;
    var a = Number(x && x.answer); if (!isFinite(a) || a < 0 || a >= o.length) return null;
    return { q: { n: String(x && x.id || ''), topic: x && x.topic || '', stem: x && x.stem || '', ask: x && x.ask || '', options: o, answer: a, rationale: x && x.explanation || '', distractors: x && x.distractors || '', source: x && x.source || '', origin: x && x.origin || 'original', tag: x && x.tag || x && x.style || '' }, sec: sec, grp: grp, morph: false, extra: null };
  }
  var deckP = null;
  W.__haLoadDeck = function () {
    if (W.__deckCache) return Promise.resolve(W.__deckCache);
    if (deckP) return deckP;
    if (typeof W.__getConf !== 'function') return Promise.resolve([]);
    deckP = Promise.all([W.__getConf('ug-items'), W.__getConf('mrcp-items')]).then(function (r) {
      if (W.__deckCache) return W.__deckCache;
      var ug = Array.isArray(r[0]) ? r[0] : [], mr = Array.isArray(r[1]) ? r[1] : [], out = [];
      function add(list, pred, sec, grp) { list.forEach(function (x) { if (!pred(x)) return; var it = deckItem(x, sec, grp); if (it) out.push(it); }); }
      add(ug, function (x) { return x && x.step === '2CK'; }, 'usmle2', 'USMLE Step 2 CK');
      add(ug, function (x) { return x && x.step === '3'; }, 'usmle3', 'USMLE Step 3');
      add(mr, function (x) { return x && Number(x.part) === 1; }, 'mrcp1', 'MRCP Part 1');
      add(mr, function (x) { return x && Number(x.part) === 2; }, 'mrcp2', 'MRCP Part 2');
      if (ug.length && mr.length) W.__deckCache = out;
      deckP = null;
      return out;
    }).catch(function () { deckP = null; return []; });
    return deckP;
  };

  // A mock left open (closed tab, app update) can be picked up again.
  var pill = null;
  function hideResume() { if (pill) { pill.remove(); pill = null; } }
  function showResume() {
    hideResume();
    var s = st;
    if (!s) try { s = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { s = null; }
    if (!s || !s.v || !SPECS[s.track] || s.phase === 'done' || (s.phase === 'intro' && !s.sat.length)) return;
    pill = document.createElement('button'); pill.type = 'button'; pill.className = 'hxs-pill';
    pill.textContent = 'Back to your ' + SPECS[s.track].exam + ' mock';
    pill.addEventListener('click', function () { st = s; saveFn = saveFn || null; open(); });
    var x = document.createElement('span'); x.className = 'hxs-pillx'; x.textContent = '×'; x.setAttribute('role', 'button'); x.setAttribute('aria-label', 'Hide');
    x.addEventListener('click', function (ev) { ev.stopPropagation(); hideResume(); });
    pill.appendChild(x);
    document.body.appendChild(pill);
  }

  var css = document.createElement('style');
  css.textContent = [
    '#ha-exam-sim{position:fixed;inset:0;z-index:2147483000;background:#fff;color:#1a1d21;font:15px/1.5 -apple-system,"Segoe UI",Roboto,Arial,sans-serif;-webkit-text-size-adjust:100%}',
    '#ha-exam-sim *{box-sizing:border-box}',
    '.hxs-shell{display:flex;flex-direction:column;height:100%;background:#fff}',
    '.hxs-top,.hxs-bot{display:flex;align-items:center;gap:8px;padding:8px 12px;flex-wrap:wrap;flex:0 0 auto}',
    '.hxs-tl{display:flex;flex-direction:column;line-height:1.2;min-width:0;margin-right:auto}.hxs-tl small{opacity:.8;font-size:12px}',
    '.hxs-tc{font-weight:600}.hxs-tools{display:flex;gap:6px;flex-wrap:wrap}',
    '.hxs-clock{font-variant-numeric:tabular-nums;font-weight:700;padding:3px 8px;border-radius:4px}.hxs-clock.low{background:#b42318;color:#fff}',
    '.hxs-b{font:inherit;font-size:14px;padding:7px 12px;border-radius:4px;border:1px solid #9aa3ad;background:#f4f6f8;color:#1a1d21;cursor:pointer}.hxs-b:disabled{opacity:.45;cursor:default}.hxs-b[aria-pressed=true]{background:#1d4ed8;color:#fff;border-color:#1d4ed8}',
    '.hxs-go{background:#1d4ed8;color:#fff;border-color:#1d4ed8}.hxs-end{margin-left:auto}',
    '.hxs-body{flex:1 1 auto;display:flex;min-height:0;position:relative}',
    '.hxs-nav{flex:0 0 auto;width:86px;overflow:auto;padding:6px;border-right:1px solid #d5dae0;display:grid;grid-template-columns:1fr 1fr;align-content:start;gap:4px;background:#f6f7f9}',
    '.hxs-nv{position:relative;font:inherit;font-size:13px;padding:5px 0;border:1px solid #c4cbd3;background:#fff;border-radius:3px;cursor:pointer}.hxs-nv.ans{background:#dbe7f7}.hxs-nv.cur{outline:2px solid #1d4ed8;outline-offset:-1px;font-weight:700}.hxs-nv .hxs-fi{position:absolute;top:1px;right:2px;width:0;height:0;border-left:7px solid transparent;border-top:7px solid #d97706}',
    '.hxs-main{flex:1 1 auto;overflow:auto;padding:16px 20px 40px}',
    '.hxs-q{max-width:860px}.hxs-stem{white-space:pre-wrap;margin:0 0 12px}.hxs-ask{font-weight:600;margin:0 0 12px;white-space:pre-wrap}.hxs-hl{background:#fde047;color:inherit}',
    '.hxs-opt{display:flex;align-items:stretch;gap:6px;margin:6px 0}.hxs-ob{flex:1;display:flex;align-items:flex-start;gap:10px;text-align:left;font:inherit;padding:9px 12px;border:1px solid #c4cbd3;border-radius:4px;background:#fff;color:inherit;cursor:pointer}',
    '.hxs-opt.on .hxs-ob{border-color:#1d4ed8;background:#eef3fd}.hxs-rad{flex:0 0 16px;height:16px;margin-top:3px;border:2px solid #6b7480;border-radius:50%}.hxs-opt.on .hxs-rad{border-color:#1d4ed8;box-shadow:inset 0 0 0 3px #fff;background:#1d4ed8}',
    '.hxs-let{font-weight:700;min-width:1.1em}.hxs-opt.struck .hxs-ot{text-decoration:line-through;opacity:.5}.hxs-x{font:inherit;border:1px solid #c4cbd3;background:#fff;border-radius:4px;width:40px;cursor:pointer;color:#6b7480}.hxs-opt.struck .hxs-x{background:#fee2e2;color:#b42318}',
    '.hxs-img{margin:0 0 12px;max-width:100%;overflow:auto}.hxs-img img{max-width:100%;height:auto;cursor:zoom-in}.hxs-imgwait{font-size:13px;color:#6b7480}',
    '.hxs-pan{position:absolute;right:10px;top:10px;width:min(360px,92vw);max-height:calc(100% - 20px);overflow:auto;background:#fff;border:1px solid #9aa3ad;border-radius:6px;box-shadow:0 8px 28px rgba(0,0,0,.2);padding:10px;z-index:3}.hxs-ph{display:flex;justify-content:space-between;align-items:center;font-weight:700;margin-bottom:6px}',
    '.hxs-labs table{width:100%;border-collapse:collapse;font-size:13px}.hxs-labs td{border-bottom:1px solid #e5e8ec;padding:3px 4px;vertical-align:top}.hxs-labs h4{margin:10px 0 4px}',
    '.hxs-cd{font:600 22px/1.2 ui-monospace,Menlo,monospace;text-align:right;background:#f4f6f8;border:1px solid #c4cbd3;padding:8px;border-radius:4px;margin-bottom:6px}.hxs-ck{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}.hxs-ck button{font:inherit;padding:10px 0;border:1px solid #c4cbd3;background:#fff;border-radius:4px;cursor:pointer}',
    '.hxs-notes textarea{width:100%;font:inherit}',
    '.hxs-page{flex:1 1 auto;overflow:auto;padding:20px;max-width:900px;margin:0 auto;width:100%}.hxs-page h2{margin:0 0 10px;font-size:20px}.hxs-card{border:1px solid #c4cbd3;border-radius:6px;padding:12px;margin:12px 0;background:#f6f7f9}.hxs-row{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}.hxs-small{font-size:13px;color:#5b6470}.hxs-warn{background:#fff7e6;border:1px solid #f5c26b;padding:8px 10px;border-radius:4px}',
    '.hxs-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:6px}.hxs-rv{font:inherit;text-align:left;padding:6px 8px;border:1px solid #c4cbd3;border-radius:4px;background:#fff;cursor:pointer;display:flex;flex-direction:column}.hxs-rv span{font-size:12px;color:#5b6470}.hxs-rv.ans{background:#eef3fd}.hxs-rv.flg{border-color:#d97706;box-shadow:inset 3px 0 0 #d97706}',
    '.hxs-t{border-collapse:collapse;margin:8px 0}.hxs-t td{padding:3px 10px 3px 0}',
    '.hxs-ri{border:1px solid #d5dae0;border-left:4px solid #b42318;border-radius:4px;padding:10px 12px;margin:10px 0}.hxs-ri.ok{border-left-color:#15803d}.hxs-rh{font-size:12px;font-weight:700;color:#5b6470;margin-bottom:6px}.hxs-ro li.key{color:#15803d;font-weight:600}.hxs-ro li.bad{color:#b42318}.hxs-rat{margin:8px 0;white-space:pre-wrap}.hxs-dist{font-size:14px;color:#3b434c}.hxs-dist p{margin:4px 0}.hxs-src{font-size:12px;color:#5b6470;margin-top:6px}',
    '.hxs-navt{display:none}.hxs-mark{display:flex;gap:4px;align-items:center;font-weight:600}.hxs-arrows{display:flex;gap:6px}',
    /* Risr-style (FRCPath): navy band, question list on the left */
    '.hxs-risr .hxs-top{background:#1f2a44;color:#fff}.hxs-risr .hxs-top .hxs-b{background:#2e3d61;color:#fff;border-color:#4a5b85}.hxs-risr .hxs-bot{background:#eef1f6;border-top:1px solid #c9d1de}',
    '.hxs-bg-cream .hxs-main,.hxs-bg-cream .hxs-ob{background:#fbf6e6}.hxs-bg-blue .hxs-main,.hxs-bg-blue .hxs-ob{background:#e8f1fb}.hxs-bg-grey .hxs-main,.hxs-bg-grey .hxs-ob{background:#eceff1}.hxs-bg-dark .hxs-main,.hxs-bg-dark .hxs-ob{background:#1f2328;color:#e6e8eb}',
    /* Surpass-style (MRCP): plain white page, grey bands */
    '.hxs-surpass .hxs-top{background:#f2f4f6;border-bottom:2px solid #0b6e6e}.hxs-surpass .hxs-bot{background:#f2f4f6;border-top:1px solid #d5dae0}.hxs-surpass .hxs-go,.hxs-surpass .hxs-end{background:#0b6e6e;border-color:#0b6e6e;color:#fff}',
    /* NBME-style (USMLE): blue bands top and bottom */
    '.hxs-nbme .hxs-top,.hxs-nbme .hxs-bot{background:#1d3c6e;color:#fff}.hxs-nbme .hxs-top .hxs-b,.hxs-nbme .hxs-bot .hxs-b{background:#2c5190;color:#fff;border-color:#4a6fb0}.hxs-nbme .hxs-nav{background:#eef2f8}.hxs-nbme .hxs-bot{justify-content:flex-end}.hxs-nbme .hxs-bot .hxs-clock{background:transparent;color:#fff}.hxs-nbme .hxs-bot .hxs-clock.low{background:#b42318}',
    /* Pearson VUE-style (ABIM): dark grey band */
    '.hxs-pearson .hxs-top{background:#33363b;color:#fff}.hxs-pearson .hxs-top .hxs-b{background:#4a4e55;color:#fff;border-color:#62666e}.hxs-pearson .hxs-bot{background:#e9eaec;border-top:1px solid #c8cacd}',
    /* plain online platform (EHA, EBMT) */
    '.hxs-web .hxs-top{background:#fff;border-bottom:1px solid #d5dae0}.hxs-web .hxs-bot{border-top:1px solid #d5dae0}',
    '.hxs-hlon .hxs-stem{cursor:text;outline:2px dashed #fde047;outline-offset:4px}',
    '@media (max-width:720px){.hxs-navt{display:inline-block}.hxs-nav{position:absolute;left:0;top:0;bottom:0;z-index:4;width:120px;transform:translateX(-100%);transition:transform .15s}.hxs-navopen .hxs-nav{transform:none;box-shadow:4px 0 16px rgba(0,0,0,.2)}.hxs-main{padding:12px 12px 40px}.hxs-tools .hxs-b,.hxs-arrows .hxs-b{padding:6px 8px;font-size:13px}.hxs-end{margin-left:0}}',
    '.hxs-pill{position:fixed;right:12px;bottom:12px;z-index:2147482000;font:600 14px/1.2 -apple-system,"Segoe UI",Roboto,Arial,sans-serif;padding:10px 34px 10px 14px;border-radius:22px;border:0;background:#1d3c6e;color:#fff;box-shadow:0 6px 18px rgba(0,0,0,.25);cursor:pointer}.hxs-pillx{position:absolute;right:10px;top:50%;transform:translateY(-50%);font-size:18px;opacity:.8}'
  ].join('\n');
  function boot() { document.head.appendChild(css); showResume(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})(typeof window !== 'undefined' ? window : this);
