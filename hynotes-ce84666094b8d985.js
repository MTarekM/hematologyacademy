/* ha-hynotes v1 - High-yield notes inside "Guidelines and Lectures".
   Adds a "High-yield notes" card above the lectures search box (above the Clinical examination
   card when that is there). Pressing it opens a full-screen reader: exam tabs (USMLE Step 1,
   Step 2 CK, Step 3, MRCP), then subject sub-tabs, then each subject page in a frame.
   Pages and the list below are built by _dev/hynotes/build.py. */
(function () {
  if (window.__haHyNotes) return;
  window.__haHyNotes = 1;
  var EX = [{"k": "step1", "t": "USMLE Step 1", "d": "Mechanisms, pathology and pharmacology by system, mapped to the Step 1 content outline", "c": "#1D4ED8", "s": [{"k": "biochem", "t": "Biochemistry and genetics", "f": "hynotes-step1-biochem-af25caae16dbd7d3.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-step1-immuno-8397cafedc47f524.html"}, {"k": "micro", "t": "Microbiology", "f": "hynotes-step1-micro-25311bef19a40d9c.html"}, {"k": "path", "t": "General pathology", "f": "hynotes-step1-path-76df66ecac3b0c61.html"}, {"k": "pharm", "t": "General pharmacology", "f": "hynotes-step1-pharm-356612d9c10f0d43.html"}, {"k": "publichealth", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step1-publichealth-05a4eabba8e54852.html"}, {"k": "cardio", "t": "Cardiovascular", "f": "hynotes-step1-cardio-157080acb1b7655f.html"}, {"k": "endo", "t": "Endocrine", "f": "hynotes-step1-endo-def56616c51b053a.html"}, {"k": "gi", "t": "Gastrointestinal", "f": "hynotes-step1-gi-456cdb77a61b9b5e.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step1-heme-7d82d0d5d84d2311.html"}, {"k": "msk", "t": "Musculoskeletal, skin and connective tissue", "f": "hynotes-step1-msk-89e199d672221af1.html"}, {"k": "neuro", "t": "Neurology and special senses", "f": "hynotes-step1-neuro-be00953d8ec99293.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step1-psych-37737f572594f4c6.html"}, {"k": "renal", "t": "Renal", "f": "hynotes-step1-renal-8ebec53b25261903.html"}, {"k": "repro", "t": "Reproductive", "f": "hynotes-step1-repro-ec1734ace7443527.html"}, {"k": "resp", "t": "Respiratory", "f": "hynotes-step1-resp-68577e70ce317cfb.html"}]}, {"k": "step2ck", "t": "USMLE Step 2 CK", "d": "Diagnosis and next best step by subject, mapped to the Step 2 CK content outline", "c": "#0F766E", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-step2ck-cardiology-104c5a30613d5d00.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step2ck-pulm-93a9076fdffc2a97.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step2ck-gi-b60da97bf01d48cc.html"}, {"k": "renal", "t": "Nephrology and urology", "f": "hynotes-step2ck-renal-ec1df0790138a245.html"}, {"k": "endo", "t": "Endocrinology", "f": "hynotes-step2ck-endo-37c0dcb92d02b7ca.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step2ck-heme-5e04d2c5bdffc60f.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step2ck-id-16c3866609e0a735.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step2ck-rheum-f90240c5b99a5dc4.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step2ck-derm-9ca956e8864576ec.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step2ck-neuro-e800c1b4b7d1e40f.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step2ck-psych-643d23c368b2bd72.html"}, {"k": "obs", "t": "Obstetrics", "f": "hynotes-step2ck-obs-e88a06891980da87.html"}, {"k": "gyn", "t": "Gynaecology", "f": "hynotes-step2ck-gyn-f67b1b415ccddba5.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step2ck-peds-9baf27216a986e5d.html"}, {"k": "surg", "t": "Surgery and trauma", "f": "hynotes-step2ck-surg-031546436db36771.html"}, {"k": "em", "t": "Emergency medicine and toxicology", "f": "hynotes-step2ck-em-1d9a877e727a3f91.html"}, {"k": "ethics", "t": "Biostatistics, epidemiology and ethics", "f": "hynotes-step2ck-ethics-cc1e69374bd2f2e4.html"}]}, {"k": "step3", "t": "USMLE Step 3", "d": "Long-term management, screening, follow-up and CCS orders by subject", "c": "#6D28D9", "s": [{"k": "prevent", "t": "Preventive care and screening", "f": "hynotes-step3-prevent-d655ac485bbbe258.html"}, {"k": "cardio", "t": "Cardiology", "f": "hynotes-step3-cardio-20b03a64ef985843.html"}, {"k": "pulm", "t": "Pulmonology and critical care", "f": "hynotes-step3-pulm-956fc4152c6704ae.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-step3-gi-904e9c80d859e704.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-step3-renal-db74ec2f83a3a785.html"}, {"k": "endocrinology", "t": "Endocrinology", "f": "hynotes-step3-endocrinology-1ebc72eb191456f4.html"}, {"k": "heme", "t": "Haematology and oncology", "f": "hynotes-step3-heme-e2b873b6e91c16fb.html"}, {"k": "id", "t": "Infectious disease", "f": "hynotes-step3-id-60f51432ef9dbbde.html"}, {"k": "rheum", "t": "Rheumatology and musculoskeletal", "f": "hynotes-step3-rheum-633f464be4a39380.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-step3-derm-04a683a75cd1e292.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-step3-neuro-a24f6fca793c3345.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-step3-psych-e0491be86d87a56c.html"}, {"k": "obgyn", "t": "Obstetrics and gynaecology", "f": "hynotes-step3-obgyn-a6ba4f6984250b69.html"}, {"k": "peds", "t": "Paediatrics", "f": "hynotes-step3-peds-be5b63917f818f27.html"}, {"k": "em", "t": "Emergency and critical care", "f": "hynotes-step3-em-1b666bdecde90ca0.html"}, {"k": "ethics", "t": "Biostatistics, ethics and patient safety", "f": "hynotes-step3-ethics-07f91ed90404d80f.html"}, {"k": "ccs", "t": "CCS case strategy", "f": "hynotes-step3-ccs-3d8210ca5bd52b12.html"}]}, {"k": "mrcp1", "t": "MRCP Part 1", "d": "Part 1 knowledge by specialty: mechanisms, genetics, pharmacology and the facts best-of-five questions test, UK guidance", "c": "#B3141F", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp1-cardiology-5411c2459b4bb190.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp1-haematology-1ba882746b78bb48.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp1-pharm-43f1cc242eec853f.html"}, {"k": "sciences", "t": "Clinical sciences: cell biology, genetics, immunology, statistics", "f": "hynotes-mrcp1-sciences-a128c6d01d3d2c69.html"}, {"k": "genetics", "t": "Genetics and molecular medicine", "f": "hynotes-mrcp1-genetics-cf1d3d147748d2f1.html"}, {"k": "immuno", "t": "Immunology", "f": "hynotes-mrcp1-immuno-0ffa07bb2d0c5431.html"}, {"k": "stats", "t": "Statistics and epidemiology", "f": "hynotes-mrcp1-stats-6ebf49f81d0d4f6e.html"}, {"k": "metabolic", "t": "Metabolic medicine", "f": "hynotes-mrcp1-metabolic-484dc43d12fdc3bd.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp1-maternal-eb8c7c4dc4afccb9.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp1-derm-1c5cdf7619089c93.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp1-endo-69411bbe8da91bdf.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp1-gi-f413504db9bc8cc6.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp1-geri-65eab65adca1738e.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp1-id-77e2638b02b772f1.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp1-renal-ccc9c1e1d8d8f811.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp1-neuro-9b48347bd38a3888.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp1-onc-f7ce6a0b6eb3c18a.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp1-ophth-9b489f42fb80386a.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp1-psych-1e897b86657aa208.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp1-resp-447e558b670d1663.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp1-rheum-6ca9bf2dade8f40a.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp1-acute-ca107049d34a219e.html"}]}, {"k": "mrcp2", "t": "MRCP Part 2", "d": "Part 2 by specialty: data interpretation, investigation choice, next step in management and the latest UK guidance", "c": "#9D174D", "s": [{"k": "cardiology", "t": "Cardiology", "f": "hynotes-mrcp2-cardiology-ecf6a0e1d68e46d7.html"}, {"k": "haematology", "t": "Clinical haematology", "f": "hynotes-mrcp2-haematology-3378fba69e28e75e.html"}, {"k": "pharm", "t": "Clinical pharmacology and toxicology", "f": "hynotes-mrcp2-pharm-702903475f73dca2.html"}, {"k": "derm", "t": "Dermatology", "f": "hynotes-mrcp2-derm-2364624dbfa12eca.html"}, {"k": "endo", "t": "Endocrinology and metabolic medicine", "f": "hynotes-mrcp2-endo-def77cf0f84353c7.html"}, {"k": "gi", "t": "Gastroenterology and hepatology", "f": "hynotes-mrcp2-gi-02d25d3e6f2a27a1.html"}, {"k": "geri", "t": "Geriatric medicine", "f": "hynotes-mrcp2-geri-43de4cad015478fd.html"}, {"k": "id", "t": "Infectious diseases and sexual health", "f": "hynotes-mrcp2-id-25a0419004001ac6.html"}, {"k": "renal", "t": "Nephrology", "f": "hynotes-mrcp2-renal-2f7a7a7309895dda.html"}, {"k": "neuro", "t": "Neurology", "f": "hynotes-mrcp2-neuro-811a7f7eb293a0d2.html"}, {"k": "onc", "t": "Oncology and palliative care", "f": "hynotes-mrcp2-onc-d6a0be6c125aa855.html"}, {"k": "maternal", "t": "Maternal medicine", "f": "hynotes-mrcp2-maternal-a9429df614ed8f41.html"}, {"k": "ophth", "t": "Ophthalmology", "f": "hynotes-mrcp2-ophth-57b8d0887226aff9.html"}, {"k": "psych", "t": "Psychiatry", "f": "hynotes-mrcp2-psych-ebb30ac4833680dc.html"}, {"k": "resp", "t": "Respiratory medicine", "f": "hynotes-mrcp2-resp-61ae63001a6d646e.html"}, {"k": "rheum", "t": "Rheumatology", "f": "hynotes-mrcp2-rheum-37705c79d901e372.html"}, {"k": "acute", "t": "Acute medicine", "f": "hynotes-mrcp2-acute-081a514fd65540aa.html"}]}];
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
