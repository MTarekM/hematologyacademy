/* ha-hynotes v1 - High-yield notes inside "Guidelines and Lectures".
   Adds a "High-yield notes" card above the lectures search box (above the Clinical examination
   card when that is there). Pressing it opens a full-screen reader: exam tabs (USMLE Step 1,
   Step 2 CK, Step 3, MRCP), then subject sub-tabs, then each subject page in a frame.
   Pages and the list below are built by _dev/hynotes/build.py. */
(function () {
  if (window.__haHyNotes) return;
  window.__haHyNotes = 1;
  var EX = __EXAMS__;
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
    var t = document.createElement('b'); t.textContent = 'High-yield notes: USMLE and MRCP'; t.style.cssText = 'display:block;color:#1D4ED8;font-size:15px';
    var s = document.createElement('span'); s.textContent = 'Step 1, Step 2 CK, Step 3 and MRCP, subject by subject: core tables, what examiners test, traps and a self-check';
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
