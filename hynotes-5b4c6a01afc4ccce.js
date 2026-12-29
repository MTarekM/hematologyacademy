/* ha-hynotes v1 - High-yield notes inside "Guidelines and Lectures".
   Adds a "High-yield notes" card above the lectures search box (above the Clinical examination
   card when that is there). Pressing it opens a full-screen reader: exam tabs (USMLE Step 1,
   Step 2 CK, Step 3, MRCP), then subject sub-tabs, then each subject page in a frame.
   Pages and the list below are built by _dev/hynotes/build.py. */
(function () {
  if (window.__haHyNotes) return;
  window.__haHyNotes = 1;
  var EX = [{"k": "step1", "t": "USMLE Step 1", "d": "Mechanisms, pathology and pharmacology by system, mapped to the Step 1 content outline", "c": "#1D4ED8", "s": [{"k": "biochem", "t": "Biochemistry and genetics", "f": "hynotes-step1-biochem-e8db9c09ce950b25.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-step1-immuno-87e544bfd5b0b7ed.html"}, {"k": "micro", "t": "Microbiology", "f": "hynotes-step1-micro-9c2cc3627e641087.html"}, {"k": "path", "t": "General pathology", "f": "hynotes-step1-path-f015fe0ea9a1d6c1.html"}, {"k": "pharm", "t": "General pharmacology", "f": "hynotes-step1-pharm-37b91af7bb3389b7.html"}, {"k": "publichealth", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step1-publichealth-b5cdae45959af458.html"}, {"k": "cardio", "t": "Cardiovascular", "f": "hynotes-step1-cardio-c03d9c1207439faf.html"}, {"k": "endo", "t": "Endocrine", "f": "hynotes-step1-endo-6a304e0d28737842.html"}, {"k": "gi", "t": "Gastrointestinal", "f": "hynotes-step1-gi-441724176e3d3189.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step1-heme-fc770ec8469a0075.html"}, {"k": "msk", "t": "Musculoskeletal, skin and connective tissue", "f": "hynotes-step1-msk-8115b80678809c22.html"}, {"k": "neuro", "t": "Neurology and special senses", "f": "hynotes-step1-neuro-21e9ffdff590a64b.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step1-psych-15c4480bf1e5323e.html"}, {"k": "renal", "t": "Renal", "f": "hynotes-step1-renal-32ded06cdabfe96f.html"}, {"k": "repro", "t": "Reproductive", "f": "hynotes-step1-repro-fe5b4355060a8540.html"}, {"k": "resp", "t": "Respiratory", "f": "hynotes-step1-resp-ede8db9177f2a701.html"}]}, {"k": "step2ck", "t": "USMLE Step 2 CK", "d": "Diagnosis and next best step by subject, mapped to the Step 2 CK content outline", "c": "#0F766E", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-step2ck-cardiology-02bc10d70eeb59c6.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step2ck-pulm-ff1582daf135dbd6.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step2ck-gi-ed408e56652c2a0e.html"}, {"k": "renal", "t": "Nephrology and urology", "f": "hynotes-step2ck-renal-62ab23c48b614026.html"}, {"k": "endo", "t": "Endocrinology", "f": "hynotes-step2ck-endo-a867dd8b8a778fda.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step2ck-heme-ac4a0294d16bb392.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step2ck-id-bc0e4bfb02fc0b24.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step2ck-rheum-6ea82e56905014bb.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step2ck-derm-251469047c061210.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step2ck-neuro-ecd6adddea173481.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step2ck-psych-e8afeb6b6cc61c7c.html"}, {"k": "obs", "t": "Obstetrics", "f": "hynotes-step2ck-obs-d008a3a952505e04.html"}, {"k": "gyn", "t": "Gynaecology", "f": "hynotes-step2ck-gyn-e9c17cdef829fe09.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step2ck-peds-b934c1dece3706c7.html"}, {"k": "surg", "t": "Surgery and trauma", "f": "hynotes-step2ck-surg-ce5cb27bc2613ed7.html"}, {"k": "em", "t": "Emergency medicine and toxicology", "f": "hynotes-step2ck-em-0a16e60d89e5b799.html"}, {"k": "ethics", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step2ck-ethics-72e75fa05f94009a.html"}]}, {"k": "step3", "t": "USMLE Step 3", "d": "Long-term management, screening, follow-up and CCS orders by subject", "c": "#6D28D9", "s": [{"k": "prevent", "t": "Preventive care and screening", "f": "hynotes-step3-prevent-6070874de83752e1.html"}, {"k": "cardio", "t": "Cardiology", "f": "hynotes-step3-cardio-ba6cebc9230754b1.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step3-pulm-2046f3fc8dd661ca.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step3-gi-94a9bd0910d9eedc.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-step3-renal-a39600f8e250050b.html"}, {"k": "endocrinology", "t": "Endocrinology", "f": "hynotes-step3-endocrinology-1ba34ed0d9698ee0.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step3-heme-0ab8a645019f8156.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step3-id-899d750eb951a2f3.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step3-rheum-0903c3231abf248f.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step3-derm-f95a1c68c19986f1.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step3-neuro-3e01137da419ca0a.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step3-psych-5c5273e06b478ddb.html"}, {"k": "obgyn", "t": "Obstetrics and gynaecology", "f": "hynotes-step3-obgyn-25ba4a4cdad30772.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step3-peds-7b07871e1521c186.html"}, {"k": "em", "t": "Emergency and critical care", "f": "hynotes-step3-em-6e779c9842897bc6.html"}, {"k": "ethics", "t": "Biostatistics, ethics and patient safety", "f": "hynotes-step3-ethics-40e2ad14cefd783c.html"}, {"k": "ccs", "t": "CCS case strategy", "f": "hynotes-step3-ccs-562220b230e52f4b.html"}]}, {"k": "mrcp1", "t": "MRCP Part 1", "d": "Part 1 knowledge by specialty: mechanisms, genetics, pharmacology and the facts best-of-five questions test, UK guidance", "c": "#B3141F", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp1-cardiology-4d64bebe1c5d327a.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp1-haematology-4955d6ec1588f65d.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp1-pharm-7d0857e8e6c123d9.html"}, {"k": "sciences", "t": "Clinical sciences: cell biology, genetics, immunology, statistics", "f": "hynotes-mrcp1-sciences-5b3c5567909ff030.html"}, {"k": "genetics", "t": "Genetics and molecular medicine", "f": "hynotes-mrcp1-genetics-506f5ba64ece3125.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-mrcp1-immuno-8a72232231d6e72b.html"}, {"k": "stats", "t": "Statistics and epidemiology", "f": "hynotes-mrcp1-stats-90479d20e6819603.html"}, {"k": "metabolic", "t": "Metabolic medicine", "f": "hynotes-mrcp1-metabolic-4fe4098e8446659f.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp1-maternal-d7b3060230b7c794.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp1-derm-6691d2c3d739f563.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp1-endo-1433b2fbde652957.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp1-gi-c916b0eee7f06b4d.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp1-geri-85937a8d3d448546.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp1-id-0d088d18c0daddee.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp1-renal-44fdb0e97d7b5432.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp1-neuro-d5cf9021a3512025.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp1-onc-61897a8489dcaa8d.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp1-ophth-e47c3f2e7c3dc010.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp1-psych-917d0ef8b97a2e2a.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp1-resp-951e04e0c33c4e64.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp1-rheum-9200daf956f30a1a.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp1-acute-b0982e2dd65a38ad.html"}]}, {"k": "mrcp2", "t": "MRCP Part 2", "d": "Part 2 by specialty: data interpretation, investigation choice, next step in management and the latest UK guidance", "c": "#9D174D", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp2-cardiology-0a0ab36740eba0b9.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp2-haematology-7309d85ad2d067f7.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp2-pharm-9cc7d9ac70aa2c05.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp2-derm-a78dabbc85e58339.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp2-endo-910818c18e5989f9.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp2-gi-0e4b4c74797d0424.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp2-geri-e857acc70b49d70c.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp2-id-49ee09af1f75ea4d.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp2-renal-726629b7e29502d8.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp2-neuro-3254c050f39dd207.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp2-onc-5e8e96ec60329d09.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp2-maternal-394586b6cdfb081b.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp2-ophth-09af9e8874a1f9bd.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp2-psych-de8ad9c203bcfcb9.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp2-resp-64718696212b40db.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp2-rheum-19e2b67d71644532.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp2-acute-fe7f0e03291aa0ba.html"}]}];
  var KE = 'ha.hy.exam', KS = 'ha.hy.last';
  var OV, BAR, TABS, LIST, FR, TITLE, BACK, cur = null;
  function el(t, css, txt) { var e = document.createElement(t); if (css) e.style.cssText = css; if (txt != null) e.textContent = txt; return e; }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function exam(k) { for (var i = 0; i < EX.length; i++) if (EX[i].k === k) return EX[i]; return EX[0]; }

  function build() {
    OV = el('div', 'position:fixed;inset:0;z-index:2147483000;background:var(--surface,#fff);color:var(--ink,#1B2430);display:none;flex-direction:column');
    OV.setAttribute('role', 'dialog'); OV.setAttribute('aria-label', 'High-yield notes');
    BAR = el('div', 'display:flex;align-items:center;gap:8px;padding:10px 12px;color:#fff');
    BACK = el('button', 'display:none;border:1px solid rgba(255,255,255,.6);background:transparent;color:#fff;border-radius:8px;padding:6px 10px;font:inherit;font-size:14px;cursor:pointer', '‹ Subjects');
    BACK.type = 'button'; BACK.onclick = showList;
    TITLE = el('b', 'flex:1;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis', 'High-yield notes');
    var x = el('button', 'border:0;background:transparent;color:#fff;font-size:26px;line-height:1;padding:2px 8px;cursor:pointer', '×');
    x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.onclick = close;
    BAR.appendChild(BACK); BAR.appendChild(TITLE); BAR.appendChild(x);
    TABS = el('div', 'display:flex;gap:6px;overflow-x:auto;white-space:nowrap;padding:10px 12px;border-bottom:1px solid var(--ds-hairline,#DFE5EC)');
    TABS.setAttribute('role', 'tablist');
    LIST = el('div', 'flex:1;overflow:auto;padding:14px 16px 30px;max-width:860px;width:100%;margin:0 auto;box-sizing:border-box');
    FR = el('iframe', 'flex:1;width:100%;border:0;display:none;background:#fff');
    FR.title = 'High-yield notes subject';
    OV.appendChild(BAR); OV.appendChild(TABS); OV.appendChild(LIST); OV.appendChild(FR);
    document.body.appendChild(OV);
  }
  function drawTabs() {
    TABS.innerHTML = '';
    EX.forEach(function (e) {
      var on = cur && cur.k === e.k;
      var b = el('button', 'flex:none;border-radius:999px;padding:7px 14px;font:inherit;font-size:14px;font-weight:700;cursor:pointer;border:1px solid ' + e.c + ';background:' + (on ? e.c : 'transparent') + ';color:' + (on ? '#fff' : e.c), e.t);
      b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.onclick = function () { setExam(e.k); };
      TABS.appendChild(b);
    });
  }
  function setExam(k) {
    cur = exam(k); store(KE, cur.k);
    BAR.style.background = cur.c; drawTabs(); drawList();
  }
  function drawList() {
    LIST.innerHTML = '';
    var ready = cur.s.filter(function (s) { return s.f; }).length;
    LIST.appendChild(el('p', 'margin:0 0 6px;color:var(--ds-muted,#5B6470);font-size:14.5px;line-height:1.5', cur.d + '.'));
    LIST.appendChild(el('p', 'margin:0 0 14px;font-size:13px;font-weight:700;color:' + cur.c, ready + ' of ' + cur.s.length + ' subjects ready'));
    var last = read(KS);
    var grid = el('div', 'display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px');
    cur.s.forEach(function (s) {
      var b = el('button', 'text-align:left;padding:12px 14px;border-radius:12px;border:1px solid ' + (s.f ? cur.c : 'var(--ds-hairline,#DFE5EC)') + ';background:var(--surface,#fff);color:inherit;font:inherit;cursor:' + (s.f ? 'pointer' : 'default') + ';opacity:' + (s.f ? '1' : '.55'));
      b.type = 'button';
      b.appendChild(el('b', 'display:block;font-size:15px;color:' + (s.f ? cur.c : 'inherit'), s.t));
      b.appendChild(el('span', 'display:block;font-size:12.5px;margin-top:3px;color:var(--ds-muted,#5B6470)', s.f ? (last === s.f ? 'Last opened' : 'Open notes') : 'Coming soon'));
      if (s.f) b.onclick = function () { openSubject(s); }; else b.disabled = true;
      grid.appendChild(b);
    });
    LIST.appendChild(grid);
  }
  function open() { if (!OV) build(); OV.style.display = 'flex'; setExam(read(KE) || EX[0].k); showList(); }
  function close() { if (OV) { OV.style.display = 'none'; FR.src = 'about:blank'; } }
  function showList() { FR.style.display = 'none'; FR.src = 'about:blank'; LIST.style.display = 'block'; TABS.style.display = 'flex'; BACK.style.display = 'none'; TITLE.textContent = 'High-yield notes'; }
  function openSubject(s) { store(KS, s.f); FR.src = (window.__base || './') + s.f; FR.style.display = 'block'; LIST.style.display = 'none'; TABS.style.display = 'none'; BACK.style.display = 'inline-block'; TITLE.textContent = cur.t + ' · ' + s.t; }
  window.__haHyNotesOpen = open;

  function card() {
    var b = document.createElement('button');
    b.type = 'button'; b.setAttribute('data-ha-hy', '1'); b.className = 'qb-toggle home-card';
    b.style.cssText = 'display:block;width:100%;max-width:520px;text-align:left;margin:4px 0 8px;padding:10px 14px;border-radius:12px;border:1px solid #1D4ED8;background:#1d4ed80f;color:inherit;font:inherit;cursor:pointer';
    var t = document.createElement('b'); t.textContent = "High-yield notes: USMLE and MRCP"; t.style.cssText = 'display:block;color:#1D4ED8;font-size:15px';
    var s = document.createElement('span'); s.textContent = "Step 1, Step 2 CK, Step 3, MRCP Part 1 and Part 2, subject by subject: core tables, what examiners test, traps and a self-check";
    s.style.cssText = 'display:block;font-size:12.5px;opacity:.85;margin-top:2px';
    b.appendChild(t); b.appendChild(s); b.onclick = open;
    return b;
  }
  function place() {
    var inp = document.querySelector('input[aria-label="Search lectures and guidelines"]');
    if (!inp || !inp.parentNode) return;
    var anchor = inp.parentNode.querySelector('[data-ha-ce]') || inp;
    var prev = anchor.previousElementSibling;
    if (prev && prev.getAttribute && prev.getAttribute('data-ha-hy')) return;
    var stray = inp.parentNode.querySelector('[data-ha-hy]');
    if (stray) stray.remove();
    inp.parentNode.insertBefore(card(), anchor);
  }
  var pending = false;
  function tick() { if (pending) return; pending = true; requestAnimationFrame(function () { pending = false; try { place(); } catch (e) {} }); }
  function start() { new MutationObserver(tick).observe(document.body, { childList: true, subtree: true }); tick(); }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
