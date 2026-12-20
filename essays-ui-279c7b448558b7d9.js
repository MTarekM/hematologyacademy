/* ha-essays v2 - links Hematology Academy lecture pages to their essay pages.
   Adds a third control to the Lecture / Quick facts tab row on every lecture
   page, whether that row renders as buttons or as spans, plus an ASH-SAP entry
   on the Lectures and Guidelines hub and a Conference Updates entry.
   The essays themselves are on essays.html, a real page with its own address. */
(function () {
  if (window.__HAESSAYS2) return;
  window.__HAESSAYS2 = 1;

  var ACCENT = '#b3141f';
  var PAGE = './essays3.html';

  function lectureKey(t) {
    try {
      var L = window.__D['data/lectures'].LECTURES;
      for (var i = 0; i < L.length; i++) if (L[i].title === t) return L[i].key;
    } catch (e) {}
    return null;
  }

  function styleOnce() {
    if (document.getElementById('ha-ess2-css')) return;
    var s = document.createElement('style');
    s.id = 'ha-ess2-css';
    s.textContent = ''
      + '.ha-ess-link{font:inherit;font-size:13px;line-height:1.2;padding:5px 11px;border-radius:999px;'
      + 'border:1px solid ' + ACCENT + ';background:#fff;color:' + ACCENT + ';text-decoration:none;'
      + 'display:inline-block;white-space:nowrap}'
      + '.ha-ess-link:hover{background:#fdf1f2}';
    document.head.appendChild(s);
  }

  function link(text, href, attrs) {
    var a = document.createElement('a');
    a.className = 'ha-ess-link';
    a.href = href;
    a.textContent = text;
    if (attrs) for (var k in attrs) a.setAttribute(k, attrs[k]);
    return a;
  }

  /* The tab row: find leaf labels "Lecture" and "Quick facts", take their shared
     parent. Works whether each label is a <button>, a <span> inside a button, or
     a span on its own, which is how the search route renders it. */
  function tabRow() {
    var all = document.querySelectorAll('button,span,a,div,li');
    var parents = [], i, el, t;
    for (i = 0; i < all.length; i++) {
      el = all[i];
      if (el.children.length > 1) continue;
      t = (el.textContent || '').trim();
      if (t === 'Lecture' || t === 'Quick facts') {
        var p = el.parentElement;
        if (p && parents.indexOf(p) < 0) parents.push(p);
      }
    }
    var best = null, bestN = 0;
    for (i = 0; i < parents.length; i++) {
      var n = 0;
      for (var j = 0; j < parents[i].children.length; j++) {
        var tx = (parents[i].children[j].textContent || '').trim();
        if (tx === 'Lecture' || tx === 'Quick facts') n++;
      }
      if (n > bestN) { bestN = n; best = parents[i]; }
    }
    return bestN >= 1 ? best : null;
  }

  var prefetched = false;
  function prefetch() {
    if (prefetched) return;
    prefetched = true;
    try {
      fetch('essays-index.json', { cache: 'force-cache' }).then(function (r) {
        return r.ok ? r.json() : null;
      }).then(function (j) {
        var packs = (j && j.packs) || [];
        for (var i = 0; i < packs.length; i++) {
          try { fetch(packs[i].n, { cache: 'force-cache' }); } catch (e) {}
        }
      }).catch(function () {});
    } catch (e) {}
  }

  function addLecture() {
    if (document.querySelector('[data-ha-essay]')) return;
    var row = tabRow();
    if (!row) return;
    var title = null, key = null;
    var hs = document.querySelectorAll('h1,h2,h3,[role=heading]');
    for (var i = 0; i < hs.length; i++) {
      var t = (hs[i].textContent || '').trim();
      var k = lectureKey(t);
      if (k) { title = t; key = k; break; }
    }
    if (!key) return;
    var a = link('Essay questions', PAGE + '#' + encodeURIComponent(key), { 'data-ha-essay': '1', title: 'Short and long essay questions for this lecture' });
    if (row.style && row.style.display === 'flex') a.style.marginLeft = '2px';
    row.appendChild(a);
    prefetch();
  }

  function addSap() {
    if (document.querySelector('[data-ha-sap]')) return;
    var chip = null, all = document.querySelectorAll('button');
    for (var i = 0; i < all.length; i++) {
      if ((all[i].textContent || '').trim() === 'Adult haematology') { chip = all[i]; break; }
    }
    if (!chip) return;
    var row = chip.parentElement;
    if (!row) return;
    var a = link('ASH-SAP essay questions', PAGE + '#index-sap', { 'data-ha-sap': '1' });
    a.style.marginLeft = 'auto';
    row.appendChild(a);
    prefetch();
  }

  function addConf() {
    if (document.querySelector('[data-ha-conf]')) return;
    var h2 = null, hs = document.querySelectorAll('h2,h3');
    for (var i = 0; i < hs.length; i++) {
      if ((hs[i].textContent || '').trim() === 'Conference Updates') { h2 = hs[i]; break; }
    }
    if (!h2) return;
    var host = h2.parentElement;
    if (!host || host.querySelector('[data-ha-conf]')) return;
    var a = link('Essay questions', PAGE + '#index-conference', { 'data-ha-conf': '1' });
    a.style.marginLeft = '8px';
    host.appendChild(a);
    prefetch();
  }

  function tick() {
    try { styleOnce(); addLecture(); addSap(); addConf(); } catch (e) {}
  }

  function start() {
    tick();
    new MutationObserver(tick).observe(document.body, { childList: true, subtree: true });
    setInterval(tick, 1500);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
