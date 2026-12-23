/* ha-conf-updates v2 - key updates, trials and essay questions per disease on the Conference Updates screen.
   One panel under the Area chips of the abstract list, in three visible levels:
   1. Field (Transplant / Malignant / Classical): a full-width segmented bar, the selected field filled.
   2. Disease: pills inside their own tinted box, the selected disease filled with a tick.
   3. Section of that disease (Highlights, Diagnosis, Classification, Prognosis, Treatment, Essays): underline tabs.
   Every item names and links the abstract it comes from. Content is read from one JSON file named in DATA_URL.
   The script only inserts its own element after the Area chip row and removes it when the screen goes. */
(function () {
  if (window.__haConfUpdates2) return;
  window.__haConfUpdates2 = 1;
  window.__haConfUpdates = 1; /* an older cached v1 script must not mount a second panel */

  var DATA_URL = './conf-updates-data-404ab893b61135ff.json';
  var DATA = null, LOADING = null, LOADERR = '';
  var PANEL = null;
  var LS = 'ha.cu2.';
  var st = { g: null, e: null, sec: 'hl', open: true, lastChip: null, ans: {}, more: {} };
  try { st.g = localStorage.getItem(LS + 'g'); st.e = localStorage.getItem(LS + 'e'); st.sec = localStorage.getItem(LS + 'sec') || 'hl'; st.open = localStorage.getItem(LS + 'open') !== '0'; } catch (e) {}
  function save() { try { localStorage.setItem(LS + 'g', st.g || ''); localStorage.setItem(LS + 'e', st.e || ''); localStorage.setItem(LS + 'sec', st.sec); localStorage.setItem(LS + 'open', st.open ? '1' : '0'); } catch (e) {} }

  var SECS = [['hl', 'Highlights'], ['diagnosis', 'Diagnosis'], ['classification', 'Classification'], ['prognosis', 'Prognosis'], ['treatment', 'Treatment: efficacy and safety'], ['essays', 'Essay questions']];
  var PAGE = 15;
  var C = {
    ink: 'var(--ds-ink,#2a1214)', ink2: 'var(--ds-ink-2,#6e4448)', teal: 'var(--ds-teal,#b3141f)',
    line: 'var(--ds-hairline,#d9dde3)', surf: 'var(--surface,#fff)', tint: 'var(--accent-soft,rgba(179,20,31,.06))'
  };
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function safeUrl(u) { u = String(u || ''); return /^https:\/\/[^\s"'<>]+$/.test(u) ? u : ''; }

  function load() {
    if (DATA || LOADING) return LOADING;
    LOADING = fetch(DATA_URL, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { DATA = j; LOADERR = ''; render(); })
      .catch(function (e) { LOADERR = 'The key updates could not be loaded right now. Reload the page to try again.'; try { console.warn('[conf-updates]', e); } catch (x) {} LOADING = null; render(); });
    return LOADING;
  }
  function areaRow() { return document.querySelector('.cf .cf-chips[aria-label="Area"]'); }
  function activeAreaChip(row) {
    if (!row) return null;
    var on = row.querySelector('button.cf-chip.on'); if (!on) return null;
    var t = '', i, n; for (i = 0; i < on.childNodes.length; i++) { n = on.childNodes[i]; if (n.nodeType === 3) t += n.nodeValue; }
    t = t.trim(); return t === 'All Areas' ? '' : t;
  }
  function groupOfEnt(id) { for (var i = 0; i < DATA.groups.length; i++) if (DATA.groups[i].areas.indexOf(id) >= 0) return DATA.groups[i]; return null; }
  function fix() {
    if (!DATA) return;
    var g = null, i;
    for (i = 0; i < DATA.groups.length; i++) if (DATA.groups[i].id === st.g) g = DATA.groups[i];
    if (st.e && DATA.ents[st.e]) { var ge = groupOfEnt(st.e); if (!g || ge !== g) g = ge; }
    if (!g) g = DATA.groups[0];
    st.g = g.id;
    if (!st.e || !DATA.ents[st.e] || g.areas.indexOf(st.e) < 0) st.e = g.areas[0];
    var ok = false; for (i = 0; i < SECS.length; i++) if (SECS[i][0] === st.sec) ok = true;
    if (!ok) st.sec = 'hl';
  }
  function count(E, sec) {
    if (sec === 'essays') return (E.essays || []).length;
    if (sec === 'hl') { var n = 0, k; for (k in (E.hl || {})) n += E.hl[k].length; return n; }
    return ((E.updates || {})[sec] || []).length;
  }
  function link(key) {
    var r = DATA.refs[key]; if (!r) return '';
    var u = safeUrl(r.u), lab = r.c + ' ' + r.id;
    return u ? '<a href="' + esc(u) + '" target="_blank" rel="noreferrer noopener" title="' + esc(r.t) + '">' + esc(lab) + '</a>' : '<span title="' + esc(r.t) + '">' + esc(lab) + '</span>';
  }
  function links(list) { var o = []; (list || []).forEach(function (k) { var h = link(k); if (h) o.push(h); }); return o.length ? '<span style="font-size:12.5px;color:' + C.ink2 + '"> (' + o.join(', ') + ')</span>' : ''; }
  function badge(t) {
    var strong = /^Phase 3|^Randomised|^Late-breaking/.test(t);
    return '<span style="display:inline-block;font:700 11px/1.5 inherit;padding:1px 8px;margin:0 6px 4px 0;border-radius:999px;'
      + (strong ? 'background:' + C.teal + ';color:#fff' : 'border:1px solid ' + C.line + ';color:' + C.ink2) + '">' + esc(t) + '</span>';
  }

  /* Level 1: segmented bar */
  function level1() {
    var h = '<div role="tablist" aria-label="Field" style="display:flex;border:2px solid ' + C.teal + ';border-radius:12px;overflow:hidden;margin:12px 0 0">';
    DATA.groups.forEach(function (g, i) {
      var on = g.id === st.g;
      h += '<button type="button" role="tab" aria-selected="' + on + '" data-cu-g="' + esc(g.id) + '" style="flex:1;min-height:46px;padding:10px 8px;border:0;'
        + (i ? 'border-left:2px solid ' + C.teal + ';' : '') + 'cursor:pointer;font:' + (on ? '800' : '600') + ' 15px/1.25 inherit;'
        + (on ? 'background:' + C.teal + ';color:#fff' : 'background:' + C.surf + ';color:' + C.teal) + '">' + (on ? '\u2713 ' : '') + esc(g.label) + '</button>';
    });
    return h + '</div>';
  }
  /* Level 2: disease pills in a tinted box hanging under the bar */
  function level2() {
    var g = groupOfEnt(st.e);
    var h = '<div style="background:' + C.tint + ';border:1.5px solid ' + C.line + ';border-top:0;border-radius:0 0 14px 14px;padding:10px 12px 12px;margin:0 6px">'
      + '<div style="font:700 11.5px/1.4 inherit;letter-spacing:.06em;text-transform:uppercase;color:' + C.ink2 + ';margin:0 0 6px">Disease \u00b7 ' + g.areas.length + ' in ' + esc(g.label) + '</div>'
      + '<div role="tablist" aria-label="Disease" style="display:flex;flex-wrap:wrap;gap:6px">';
    g.areas.forEach(function (id) {
      var E = DATA.ents[id], on = id === st.e;
      h += '<button type="button" role="tab" aria-selected="' + on + '" data-cu-e="' + esc(id) + '" style="cursor:pointer;border-radius:999px;padding:6px 11px;min-height:34px;font:' + (on ? '700' : '500') + ' 13px/1.3 inherit;'
        + (on ? 'background:' + C.teal + ';color:#fff;border:1.5px solid ' + C.teal + ';box-shadow:0 1px 4px rgba(0,0,0,.18)' : 'background:' + C.surf + ';color:' + C.ink + ';border:1.5px solid ' + C.line) + '">'
        + (on ? '\u2713 ' : '') + esc(E.title) + '</button>';
    });
    return h + '</div></div>';
  }
  /* Level 3: underline section tabs */
  function level3(E) {
    var h = '<div role="tablist" aria-label="Section" style="display:flex;flex-wrap:wrap;gap:2px 14px;border-bottom:1.5px solid ' + C.line + ';margin:14px 0 4px">';
    SECS.forEach(function (s) {
      var on = s[0] === st.sec, n = count(E, s[0]);
      h += '<button type="button" role="tab" aria-selected="' + on + '" data-cu-s="' + s[0] + '" style="background:none;border:0;cursor:pointer;padding:8px 2px 7px;margin-bottom:-1.5px;font:' + (on ? '700' : '500') + ' 14px/1.3 inherit;'
        + 'color:' + (on ? C.teal : C.ink2) + ';border-bottom:3px solid ' + (on ? C.teal : 'transparent') + '">' + esc(s[1]) + ' <span style="font-weight:600;opacity:.8">' + n + '</span></button>';
    });
    return h + '</div>';
  }
  function itemsView(E) {
    var L = (E.updates || {})[st.sec] || [];
    if (!L.length) return '<p class="cf-note">No abstract on this disease in the screened list reported a ' + st.sec + ' result, so nothing is listed here.</p>';
    var k = st.e + ':' + st.sec, lim = st.more[k] ? L.length : Math.min(L.length, PAGE), h = '';
    var trials = L.filter(function (i) { return (i.g || []).some(function (t) { return /^Phase 3|^Randomised/.test(t); }); }).length;
    h += '<p class="cf-note" style="margin:6px 0 2px">' + L.length + ' abstracts' + (trials ? ', ' + trials + ' of them phase 3 or randomised' : '') + '. Most significant first.</p>';
    for (var x = 0; x < lim; x++) {
      var i = L[x];
      h += '<div style="border-bottom:1px solid ' + C.line + ';padding:10px 0">'
        + '<div>' + (i.g || []).map(badge).join('') + '</div>'
        + '<div class="cf-take" style="font-weight:700;margin:0 0 3px">' + esc(i.t) + '</div>'
        + (i.r ? '<div class="cf-take" style="margin:0 0 3px">' + esc(i.r) + '</div>' : '')
        + '<div style="font-size:12.5px">' + link(i.ref) + '</div></div>';
    }
    if (L.length > lim) h += '<button type="button" class="qb-toggle" data-cu-more="' + esc(k) + '" style="margin-top:10px">Show all ' + L.length + '</button>';
    return h;
  }
  function hlView(E) {
    var H = E.hl || {}, h = '', any = false;
    [['diagnosis', 'Diagnosis'], ['classification', 'Classification'], ['prognosis', 'Prognosis'], ['treatment', 'Treatment: efficacy and safety']].forEach(function (c) {
      var L = H[c[0]] || []; if (!L.length) return; any = true;
      h += '<div style="font:700 12px/1.4 inherit;letter-spacing:.05em;text-transform:uppercase;color:' + C.teal + ';margin:12px 0 2px">' + c[1] + '</div><ul style="margin:4px 0 0 18px;padding:0">';
      L.forEach(function (it) { h += '<li class="cf-take" style="margin:6px 0">' + esc(it.t) + links(it.r) + '</li>'; });
      h += '</ul>';
    });
    if (!any) {
      var best = [];
      ['treatment', 'prognosis', 'diagnosis', 'classification'].forEach(function (s) { ((E.updates || {})[s] || []).slice(0, s === 'treatment' ? 3 : 1).forEach(function (i) { best.push(i); }); });
      if (!best.length) return '<p class="cf-note">No abstracts on this disease in the screened list.</p>';
      h += '<p class="cf-note" style="margin:6px 0">The leading results for this disease, from the sections that follow:</p><ul style="margin:4px 0 0 18px;padding:0">';
      best.forEach(function (i) { h += '<li class="cf-take" style="margin:6px 0"><b>' + esc(i.t) + '</b>: ' + esc(i.r) + ' <span style="font-size:12.5px">(' + link(i.ref) + ')</span></li>'; });
      h += '</ul>';
    }
    return h;
  }
  function essaysView(E) {
    var es = E.essays || [], h = '';
    if (!es.length) return '<p class="cf-note">No essay questions for this disease yet.</p>';
    es.forEach(function (e, i) {
      var key = st.e + '#' + i, open = !!st.ans[key];
      h += '<div style="border:1.5px solid ' + C.line + ';border-radius:12px;padding:10px 12px;margin:10px 0;background:' + C.surf + '">'
        + '<div class="cf-meta">' + (e.k === 'long' ? 'Long essay' : 'Short essay') + ' \u00b7 Question ' + (i + 1) + '</div>'
        + '<p class="cf-take" style="font-weight:700;margin:2px 0 6px">' + esc(e.q) + '</p>'
        + '<button type="button" class="qb-toggle" data-cu-ans="' + esc(key) + '" aria-expanded="' + open + '">' + (open ? 'Hide model answer' : 'Show model answer') + '</button>';
      if (open) {
        h += '<div class="cf-det"><b>Model answer: key points</b><ul style="margin:6px 0 0 18px;padding:0">';
        (e.a || []).forEach(function (p) { h += '<li style="margin:5px 0">' + esc(p) + '</li>'; });
        h += '</ul><div style="margin-top:6px;font-size:12.5px;color:' + C.ink2 + '">Sources:' + links(e.r) + '</div></div>';
      }
      h += '</div>';
    });
    return h;
  }
  function bodyHTML() {
    if (LOADERR) return '<p class="cf-err">' + esc(LOADERR) + '</p>';
    if (!DATA) return '<p class="cf-note">Loading the key updates\u2026</p>';
    fix();
    var E = DATA.ents[st.e];
    var h = level1() + level2();
    h += '<h3 class="cf-title" style="margin:16px 0 0">' + esc(E.title) + '</h3><div class="cf-meta">' + (E.n || 0) + ' screened abstracts on this disease</div>';
    h += level3(E);
    h += st.sec === 'hl' ? hlView(E) : st.sec === 'essays' ? essaysView(E) : itemsView(E);
    h += '<p class="cf-note" style="margin-top:14px">' + esc(DATA.source || '') + ' Abstract-level results as published, not the full papers; check the paper before changing practice.</p>';
    return h;
  }
  function render() {
    if (!PANEL) return;
    var head = '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">'
      + '<h3 class="cf-title" style="margin:0">Key updates and essay questions by disease</h3>'
      + '<button type="button" class="qb-toggle" data-cu-toggle="1" aria-expanded="' + st.open + '">' + (st.open ? 'Hide' : 'Show') + '</button></div>';
    PANEL.innerHTML = head + (st.open ? '<div data-cu-body="1">' + bodyHTML() + '</div>' : '');
  }
  function onClick(ev) {
    var t = ev.target, attrs = ['data-cu-g', 'data-cu-e', 'data-cu-s', 'data-cu-ans', 'data-cu-more', 'data-cu-toggle'], a = null, v = null;
    while (t && t !== PANEL) {
      if (t.getAttribute) for (var i = 0; i < attrs.length; i++) { var x = t.getAttribute(attrs[i]); if (x != null) { a = attrs[i]; v = x; break; } }
      if (a) break; t = t.parentNode;
    }
    if (!a) return;
    if (a === 'data-cu-toggle') { st.open = !st.open; if (st.open) load(); }
    else if (a === 'data-cu-g') { st.g = v; for (var j = 0; j < DATA.groups.length; j++) if (DATA.groups[j].id === v) st.e = DATA.groups[j].areas[0]; }
    else if (a === 'data-cu-e') { st.e = v; }
    else if (a === 'data-cu-s') { st.sec = v; }
    else if (a === 'data-cu-ans') { st.ans[v] = !st.ans[v]; }
    else if (a === 'data-cu-more') { st.more[v] = 1; }
    ev.preventDefault(); save(); render();
  }
  function tick() {
    try {
      var old = document.querySelectorAll('[data-ha-confupd]:not([data-ha-confupd="2"])');
      for (var o = 0; o < old.length; o++) if (old[o].parentNode) old[o].parentNode.removeChild(old[o]);
      var row = areaRow();
      if (!row) { if (PANEL && PANEL.parentNode) PANEL.parentNode.removeChild(PANEL); PANEL = null; st.lastChip = null; return; }
      if (!PANEL || !document.body.contains(PANEL) || PANEL.previousSibling !== row) {
        if (PANEL && PANEL.parentNode) PANEL.parentNode.removeChild(PANEL);
        PANEL = document.createElement('section');
        PANEL.className = 'cf-card';
        PANEL.setAttribute('data-ha-confupd', '2');
        PANEL.setAttribute('aria-label', 'Key updates and essay questions by disease');
        PANEL.addEventListener('click', onClick);
        row.parentNode.insertBefore(PANEL, row.nextSibling);
        if (st.open) load();
        render();
      }
      var chip = activeAreaChip(row);
      if (chip !== st.lastChip) {
        st.lastChip = chip;
        if (chip && DATA && DATA.areaMap && DATA.areaMap[chip] && DATA.ents[DATA.areaMap[chip]]) { st.e = DATA.areaMap[chip]; st.g = null; fix(); save(); render(); }
      }
    } catch (e) { try { console.warn('[conf-updates] tick', e); } catch (x) {} }
  }
  var pending = false;
  function schedule() { if (pending) return; pending = true; setTimeout(function () { pending = false; tick(); }, 120); }
  function start() {
    tick();
    try {
      new MutationObserver(function (m) {
        if (PANEL) { for (var i = 0; i < m.length; i++) if (!PANEL.contains(m[i].target)) { schedule(); return; } return; }
        schedule();
      }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    } catch (e) { setInterval(tick, 1000); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
