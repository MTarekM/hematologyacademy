/* ha-tab-back (z1080) - a lecture or review topic opened from one of his tabs (MD1, MD2 or any
   other) gets a "Back to <tab>" button beside the app's own Back buttons, and it reopens that tab.
   The app keeps no history for this: its Back to start goes to the tab list and Back to review
   topics goes to the review index. Where the tab is: read from what is on screen, as essays-end
   does - the tab card (window.__haTab and its "questions across" line). The tab is remembered
   until Home or the tab list is shown, or the tab is reopened. Touches no data. */
(function () {
  if (window.__haTabBack) return;
  window.__haTabBack = 1;
  var TAB = null;                     /* the tab the person came from */
  var KEY = 'tabank.profiles.v1';
  var BACKS = { 'Back to start': 1, 'Back to review topics': 1, 'Back to search results': 1 };

  function txt(el) { return String(el && el.textContent != null ? el.textContent : '').trim(); }
  function bodyHas(t) { try { return String(document.body.innerText || '').indexOf(t) >= 0; } catch (e) { return false; } }
  function tabCard() { return !!(window.__haTab && window.__haTab.name) && bodyHas('questions across'); }
  function homeOrList() {
    var hs = document.querySelectorAll('h1,h2,h3'), i, t;
    for (i = 0; i < hs.length; i++) { t = txt(hs[i]); if (t === 'Start Here' || t === 'My Tabs') return true; }
    return false;
  }
  function hasOwnBackToTab() {
    var bs = document.querySelectorAll('button'), i;
    for (i = 0; i < bs.length; i++) if (txt(bs[i]) === 'Back to the tab' && !bs[i].hasAttribute('data-ha-tabback')) return true;
    return false;
  }
  function copyTab(t) {
    var o = {}, k;
    for (k in t) if (Object.prototype.hasOwnProperty.call(t, k)) o[k] = t[k];
    return o;
  }
  /* The app opens a tab when it hears ha-open-tab with a fresh home record naming it. The record
     the person had is put back straight after, as lecture-finder does for lectures. */
  function openTab(tab) {
    var raw, P, C, prev;
    try { raw = localStorage.getItem(KEY); P = JSON.parse(raw || 'null'); } catch (e) { return false; }
    C = P && P.profiles && P.cur != null ? P.profiles[P.cur] : null;
    if (!C) return false;
    prev = Object.prototype.hasOwnProperty.call(C, 'home') ? C.home : undefined;
    C.home = { view: 'tab', tab: tab, at: Date.now() };
    window.__haLecPH = null; window.__haSub = null; window.__haLecs = null; window.__haLecMsg = '';
    try {
      localStorage.setItem(KEY, JSON.stringify(P));
      window.dispatchEvent(new CustomEvent('ha-open-tab'));
    } catch (e) {}
    try {
      var P2 = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (P2 && P2.profiles && P2.profiles[P2.cur]) {
        if (prev === undefined) delete P2.profiles[P2.cur].home; else P2.profiles[P2.cur].home = prev;
        localStorage.setItem(KEY, JSON.stringify(P2));
      } else if (raw != null) localStorage.setItem(KEY, raw);
    } catch (e) { try { if (raw != null) localStorage.setItem(KEY, raw); } catch (e2) {} }
    try { window.scrollTo(0, 0); } catch (e) {}
    return true;
  }
  function makeBtn(model) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = model && model.className ? model.className : 'qb-toggle';
    b.setAttribute('data-ha-tabback', '1');
    b.textContent = 'Back to ' + String(TAB.name || 'the tab');
    b.addEventListener('click', function (ev) {
      ev.preventDefault(); ev.stopPropagation();
      if (TAB) openTab(TAB);
    });
    return b;
  }
  function clearBtns() {
    var xs = document.querySelectorAll('[data-ha-tabback]'), i;
    for (i = 0; i < xs.length; i++) if (xs[i].parentNode) xs[i].parentNode.removeChild(xs[i]);
  }
  function tick() {
    try {
      if (tabCard()) { TAB = copyTab(window.__haTab); clearBtns(); return; }
      if (homeOrList()) { TAB = null; clearBtns(); return; }
      if (!TAB || hasOwnBackToTab()) { clearBtns(); return; }
      var bs = document.querySelectorAll('button'), i, b, row, done = [];
      for (i = 0; i < bs.length; i++) {
        b = bs[i];
        if (b.hasAttribute('data-ha-tabback') || !BACKS[txt(b)]) continue;
        row = b.parentElement;
        if (!row || done.indexOf(row) >= 0) continue;
        done.push(row);
        var first = row.querySelector('[data-ha-tabback]');
        var label = 'Back to ' + String(TAB.name || 'the tab');
        if (first) { if (txt(first) !== label) first.textContent = label; continue; }
        var firstBack = null, kids = row.children, j;
        for (j = 0; j < kids.length; j++) if (BACKS[txt(kids[j])]) { firstBack = kids[j]; break; }
        row.insertBefore(makeBtn(b), firstBack || row.firstChild);
      }
    } catch (e) {}
  }
  setInterval(tick, 400);
  if (document.readyState !== 'loading') tick(); else document.addEventListener('DOMContentLoaded', tick);
})();
