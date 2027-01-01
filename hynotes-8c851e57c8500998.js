/* ha-hynotes v1 - High-yield notes inside "Guidelines and Lectures".
   Adds a "High-yield notes" card above the lectures search box (above the Clinical examination
   card when that is there). Pressing it opens a full-screen reader: exam tabs (USMLE Step 1,
   Step 2 CK, Step 3, MRCP), then subject sub-tabs, then each subject page in a frame.
   Pages and the list below are built by _dev/hynotes/build.py. */
(function () {
  if (window.__haHyNotes) return;
  window.__haHyNotes = 1;
  var EX = [{"k": "step1", "t": "USMLE Step 1", "d": "Mechanisms, pathology and pharmacology by system, mapped to the Step 1 content outline", "c": "#1D4ED8", "s": [{"k": "biochem", "t": "Biochemistry and genetics", "f": "hynotes-step1-biochem-4a120385dc6d7bcc.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-step1-immuno-bdb04c4fe015ed6b.html"}, {"k": "micro", "t": "Microbiology", "f": "hynotes-step1-micro-e91189af32ad7b59.html"}, {"k": "path", "t": "General pathology", "f": "hynotes-step1-path-60184998e04695d7.html"}, {"k": "pharm", "t": "General pharmacology", "f": "hynotes-step1-pharm-9caf04296a6a7b79.html"}, {"k": "publichealth", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step1-publichealth-3731f922a6ad4af8.html"}, {"k": "cardio", "t": "Cardiovascular", "f": "hynotes-step1-cardio-976b4690e068e01f.html"}, {"k": "endo", "t": "Endocrine", "f": "hynotes-step1-endo-0bca019f48ac6df1.html"}, {"k": "gi", "t": "Gastrointestinal", "f": "hynotes-step1-gi-f50fe7d800b1655b.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step1-heme-450bfb406b1989e8.html"}, {"k": "msk", "t": "Musculoskeletal, skin and connective tissue", "f": "hynotes-step1-msk-f68777ede5324a38.html"}, {"k": "neuro", "t": "Neurology and special senses", "f": "hynotes-step1-neuro-d0d6da89b0cf72b2.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step1-psych-e6a01602b92d5278.html"}, {"k": "renal", "t": "Renal", "f": "hynotes-step1-renal-9bd26e1b768ef8d5.html"}, {"k": "repro", "t": "Reproductive", "f": "hynotes-step1-repro-a380bad8e84348de.html"}, {"k": "resp", "t": "Respiratory", "f": "hynotes-step1-resp-996fd488234ebf64.html"}]}, {"k": "step2ck", "t": "USMLE Step 2 CK", "d": "Diagnosis and next best step by subject, mapped to the Step 2 CK content outline", "c": "#0F766E", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-step2ck-cardiology-0c072ff4447db708.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step2ck-pulm-853a2317012cc527.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step2ck-gi-9cb4a553f81b5ac2.html"}, {"k": "renal", "t": "Nephrology and urology", "f": "hynotes-step2ck-renal-8ab1184541da7d7f.html"}, {"k": "endo", "t": "Endocrinology", "f": "hynotes-step2ck-endo-3e76dfd8388b0343.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step2ck-heme-031aeda2ca90df13.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step2ck-id-30ebc25346f2b123.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step2ck-rheum-33a2c5e85633958f.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step2ck-derm-619cd6c78076bce3.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step2ck-neuro-1bbe233a30dc84a7.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step2ck-psych-b0ef6ac392baaf71.html"}, {"k": "obs", "t": "Obstetrics", "f": "hynotes-step2ck-obs-4425460580120183.html"}, {"k": "gyn", "t": "Gynaecology", "f": "hynotes-step2ck-gyn-e16f6968a75fce05.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step2ck-peds-cded68307a91e88d.html"}, {"k": "surg", "t": "Surgery and trauma", "f": "hynotes-step2ck-surg-7083aa74c78df8c0.html"}, {"k": "em", "t": "Emergency medicine and toxicology", "f": "hynotes-step2ck-em-dda39c008d840b5a.html"}, {"k": "ethics", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step2ck-ethics-95ab6565ba6a56dc.html"}]}, {"k": "step3", "t": "USMLE Step 3", "d": "Long-term management, screening, follow-up and CCS orders by subject", "c": "#6D28D9", "s": [{"k": "prevent", "t": "Preventive care and screening", "f": "hynotes-step3-prevent-9c6e1cb29c4c2076.html"}, {"k": "cardio", "t": "Cardiology", "f": "hynotes-step3-cardio-ce09a0fa2d05fa21.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step3-pulm-5c66d70fc6085bab.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step3-gi-ed4f52062e0399ea.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-step3-renal-393d395018ff5286.html"}, {"k": "endocrinology", "t": "Endocrinology", "f": "hynotes-step3-endocrinology-a094978643ab453d.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step3-heme-84e87d317e648106.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step3-id-2449cd85cd8e1339.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step3-rheum-d6ae9d94b83953a2.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step3-derm-90acc26c8586608f.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step3-neuro-5f6787307436702c.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step3-psych-d7ae6707f2b09551.html"}, {"k": "obgyn", "t": "Obstetrics and gynaecology", "f": "hynotes-step3-obgyn-19c97fab2dee4507.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step3-peds-826d80c1cddfeec2.html"}, {"k": "em", "t": "Emergency and critical care", "f": "hynotes-step3-em-bca0c685100ed063.html"}, {"k": "ethics", "t": "Biostatistics, ethics and patient safety", "f": "hynotes-step3-ethics-f3d31487dd115f8a.html"}, {"k": "ccs", "t": "CCS case strategy", "f": "hynotes-step3-ccs-6c0109e59d8c7dc2.html"}]}, {"k": "mrcp1", "t": "MRCP Part 1", "d": "Part 1 knowledge by specialty: mechanisms, genetics, pharmacology and the facts best-of-five questions test, UK guidance", "c": "#B3141F", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp1-cardiology-c109e8ea62874ec4.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp1-haematology-7d7a5046acbd2482.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp1-pharm-761cf09fb8152d5f.html"}, {"k": "sciences", "t": "Clinical sciences: cell biology, genetics, immunology, statistics", "f": "hynotes-mrcp1-sciences-5def01be308ed0c2.html"}, {"k": "genetics", "t": "Genetics and molecular medicine", "f": "hynotes-mrcp1-genetics-0215720802bee4d8.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-mrcp1-immuno-49a7df1863dea188.html"}, {"k": "stats", "t": "Statistics and epidemiology", "f": "hynotes-mrcp1-stats-721651a88dfc5a7e.html"}, {"k": "metabolic", "t": "Metabolic medicine", "f": "hynotes-mrcp1-metabolic-e6e4a46f7e3a7260.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp1-maternal-bcacc7f19a790138.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp1-derm-11c652b32cc54c38.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp1-endo-bcb19dc2c425c9c1.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp1-gi-8ccca9bee7e162a1.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp1-geri-c4bed2ddbb958e01.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp1-id-98f4fc75a630f1bd.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp1-renal-d118d0550eec36e0.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp1-neuro-42f1f9a092f0dc11.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp1-onc-d512a540d3ef8018.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp1-ophth-9bb8e29b435f5637.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp1-psych-0b451d21afa4c95b.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp1-resp-2b05dd22471dd6f7.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp1-rheum-d9a46f1719032352.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp1-acute-8a068f2e08565628.html"}]}, {"k": "mrcp2", "t": "MRCP Part 2", "d": "Part 2 by specialty: data interpretation, investigation choice, next step in management and the latest UK guidance", "c": "#9D174D", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp2-cardiology-0160231c29782b60.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp2-haematology-291985bc7e2ac12b.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp2-pharm-a14471946d642f60.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp2-derm-09e2c9c79620e483.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp2-endo-96f2ca2612edd9bb.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp2-gi-4342a0791b320d56.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp2-geri-b1f8500de2f86456.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp2-id-3b380ae4a23c1af4.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp2-renal-55cd982094f92dfd.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp2-neuro-bd1589fc15302aa0.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp2-onc-d64426d70bf687a9.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp2-maternal-2b5a580a7bccc729.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp2-ophth-090ff895c5bc88ef.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp2-psych-04c50050877c543c.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp2-resp-a3ad582eff097eab.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp2-rheum-c84d7dff1cef700f.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp2-acute-6ff6ad8d8d595b5f.html"}]}];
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
