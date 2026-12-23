/* ha-conf-updates v1 - key updates and essay questions per disease area on the Conference Updates screen.
   Adds one panel under the Area chips of the abstract list. The panel has its own disease tabs, grouped as
   Transplant, Malignant haematology and Classical haematology, and follows the Area chip the student picks.
   Every point names the abstract it comes from and links to it. Content is read from one JSON file named
   in DATA below. It touches no app state: it only inserts its own element and removes it when the screen
   goes. Styling uses the app's own cf-* classes and CSS variables. */
(function () {
  if (window.__haConfUpdates) return;
  window.__haConfUpdates = 1;

  var DATA_URL = './conf-updates-data-e0a3cc7acaf4fd28.json';
  var DATA = null, LOADING = null, LOADERR = '';
  var PANEL = null;
  var LS_AREA = 'ha.cu.area', LS_OPEN = 'ha.cu.open';
  var state = { area: null, open: true, lastChip: null, shown: {} };
  try { state.area = localStorage.getItem(LS_AREA) || null; } catch (e) {}
  try { state.open = localStorage.getItem(LS_OPEN) !== '0'; } catch (e) {}

  var CATS = [
    ['diagnosis', 'Diagnosis'],
    ['classification', 'Classification'],
    ['prognosis', 'Prognosis'],
    ['treatment', 'Treatment: efficacy and safety']
  ];
  var V = {
    ink: 'var(--ds-ink, #2a1214)',
    ink2: 'var(--ds-ink-2, #6e4448)',
    teal: 'var(--ds-teal, #b3141f)',
    line: 'var(--ds-hairline, #d9dde3)',
    surface: 'var(--surface, #fff)'
  };

  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }
  function safeUrl(u) {
    u = String(u || '');
    return /^https:\/\/[^\s"'<>]+$/.test(u) ? u : '';
  }
  function load() {
    if (DATA || LOADING) return LOADING;
    LOADING = fetch(DATA_URL, { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (j) {
      DATA = j; LOADERR = ''; render();
    }).catch(function (e) {
      LOADERR = 'The key updates could not be loaded right now. Reload the page to try again.';
      try { console.warn('[conf-updates]', e); } catch (x) {}
      LOADING = null; render();
    });
    return LOADING;
  }

  /* The Area chip row the app renders under the abstract list. */
  function areaRow() {
    return document.querySelector('.cf .cf-chips[aria-label="Area"]');
  }
  /* The label of the Area chip that is on, read from the chip's own text nodes so the count in <i> is left out. */
  function activeAreaChip(row) {
    if (!row) return null;
    var on = row.querySelector('button.cf-chip.on');
    if (!on) return null;
    var t = '', i, n;
    for (i = 0; i < on.childNodes.length; i++) { n = on.childNodes[i]; if (n.nodeType === 3) t += n.nodeValue; }
    t = t.trim();
    return t === 'All Areas' ? '' : t;
  }
  function groupOf(area) {
    if (!DATA) return null;
    for (var i = 0; i < DATA.groups.length; i++) if (DATA.groups[i].areas.indexOf(area) >= 0) return DATA.groups[i];
    return null;
  }
  function firstArea() { return DATA && DATA.groups[0] && DATA.groups[0].areas[0]; }

  function chip(label, on, attrs) {
    return '<button type="button" class="cf-chip' + (on ? ' on' : '') + '"' + attrs
      + (on ? ' aria-pressed="true" style="border-color:' + V.teal + ';color:' + V.teal + '"' : ' aria-pressed="false"') + '>' + esc(label) + '</button>';
  }
  function refLinks(list) {
    if (!list || !list.length || !DATA) return '';
    var out = [], i;
    for (i = 0; i < list.length; i++) {
      var r = DATA.refs[list[i]];
      if (!r) continue;
      var lab = r.c + ' ' + r.id, u = safeUrl(r.u);
      out.push(u ? '<a href="' + esc(u) + '" target="_blank" rel="noreferrer noopener" title="' + esc(r.t) + '">' + esc(lab) + '</a>' : '<span title="' + esc(r.t) + '">' + esc(lab) + '</span>');
    }
    return out.length ? ' <span style="font-size:12.5px;color:' + V.ink2 + ';white-space:nowrap">(' + out.join(', ') + ')</span>' : '';
  }
  function sectionHead(t) {
    return '<div style="font:700 11.5px/1.4 inherit;letter-spacing:.07em;text-transform:uppercase;color:' + V.teal + ';margin:14px 0 4px">' + esc(t) + '</div>';
  }

  function bodyHTML() {
    if (LOADERR) return '<p class="cf-err">' + esc(LOADERR) + '</p>';
    if (!DATA) return '<p class="cf-note">Loading the key updates…</p>';
    var area = state.area && DATA.areas[state.area] ? state.area : firstArea();
    state.area = area;
    var g = groupOf(area), h = '';
    h += '<div class="cf-chips" role="group" aria-label="Disease group">';
    DATA.groups.forEach(function (gr) {
      h += chip(gr.label, g && gr.id === g.id, ' data-cu-group="' + esc(gr.id) + '"');
    });
    h += '</div><div class="cf-chips" role="group" aria-label="Disease">';
    (g ? g.areas : []).forEach(function (a) {
      var A = DATA.areas[a];
      h += chip(A ? A.title : a, a === area, ' data-cu-area="' + esc(a) + '"');
    });
    h += '</div>';
    var A = DATA.areas[area];
    if (!A) return h + '<p class="cf-note">No updates are written for this area yet.</p>';
    h += '<h3 class="cf-title" style="margin-top:6px">' + esc(A.title) + '</h3>';
    CATS.forEach(function (c) {
      var items = (A.updates && A.updates[c[0]]) || [];
      h += sectionHead(c[1]);
      if (!items.length) {
        h += '<p class="cf-note" style="margin:2px 0 6px">No abstract in this area\u2019s screened list carried a ' + esc(c[1].split(':')[0].toLowerCase()) + ' update, so nothing is written here.</p>';
        return;
      }
      h += '<ul style="margin:4px 0 4px 18px;padding:0">';
      items.forEach(function (it) {
        h += '<li class="cf-take" style="margin:6px 0">' + esc(it.t) + refLinks(it.r) + '</li>';
      });
      h += '</ul>';
    });
    var es = A.essays || [];
    h += sectionHead('Essay questions (' + es.length + ')');
    es.forEach(function (e, i) {
      var key = area + '#' + i, open = !!state.shown[key];
      h += '<div style="border:1.5px solid ' + V.line + ';border-radius:12px;padding:10px 12px;margin:8px 0;background:' + V.surface + '">'
        + '<div class="cf-meta">' + (e.k === 'long' ? 'Long essay' : 'Short essay') + ' \u00b7 Question ' + (i + 1) + '</div>'
        + '<p class="cf-take" style="font-weight:600;margin:2px 0 4px">' + esc(e.q) + '</p>'
        + '<button type="button" class="cf-more" data-cu-ans="' + esc(key) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' + (open ? 'Hide model answer' : 'Show model answer') + '</button>';
      if (open) {
        h += '<div class="cf-det"><b>Model answer: key points</b><ul style="margin:6px 0 0 18px;padding:0">';
        (e.a || []).forEach(function (p) { h += '<li style="margin:5px 0">' + esc(p) + '</li>'; });
        h += '</ul><div style="margin-top:6px;font-size:12.5px;color:' + V.ink2 + '">Sources:' + refLinks(e.r) + '</div></div>';
      }
      h += '</div>';
    });
    h += '<p class="cf-note" style="margin-top:12px">' + esc(DATA.source || '') + ' These are abstract-level results as published, not the full papers; check the paper before changing practice.</p>';
    return h;
  }

  function render() {
    if (!PANEL) return;
    var head = '<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">'
      + '<h3 class="cf-title" style="margin:0">Key updates and essay questions by disease</h3>'
      + '<button type="button" class="qb-toggle" data-cu-toggle="1" aria-expanded="' + (state.open ? 'true' : 'false') + '">' + (state.open ? 'Hide' : 'Show') + '</button></div>'
      + '<p class="cf-note" style="margin:4px 0 0">The most significant 2026 updates in diagnosis, classification, prognosis and treatment for each disease, drawn from the abstracts in this tab, with essay questions to test them.</p>';
    PANEL.innerHTML = head + (state.open ? '<div data-cu-body="1">' + bodyHTML() + '</div>' : '');
  }

  function onClick(ev) {
    var t = ev.target;
    while (t && t !== PANEL && !(t.getAttribute && (t.getAttribute('data-cu-group') || t.getAttribute('data-cu-area') || t.getAttribute('data-cu-ans') || t.getAttribute('data-cu-toggle')))) t = t.parentNode;
    if (!t || t === PANEL) return;
    var v;
    if ((v = t.getAttribute('data-cu-toggle'))) {
      state.open = !state.open;
      try { localStorage.setItem(LS_OPEN, state.open ? '1' : '0'); } catch (e) {}
      if (state.open) load();
    } else if ((v = t.getAttribute('data-cu-group'))) {
      for (var i = 0; i < DATA.groups.length; i++) if (DATA.groups[i].id === v) { state.area = DATA.groups[i].areas[0]; break; }
      try { localStorage.setItem(LS_AREA, state.area); } catch (e) {}
    } else if ((v = t.getAttribute('data-cu-area'))) {
      state.area = v;
      try { localStorage.setItem(LS_AREA, state.area); } catch (e) {}
    } else if ((v = t.getAttribute('data-cu-ans'))) {
      state.shown[v] = !state.shown[v];
    }
    ev.preventDefault();
    render();
  }

  function tick() {
    try {
      var row = areaRow();
      if (!row) {
        if (PANEL && PANEL.parentNode) PANEL.parentNode.removeChild(PANEL);
        PANEL = null; state.lastChip = null;
        return;
      }
      if (!PANEL || !document.body.contains(PANEL) || PANEL.previousSibling !== row) {
        if (PANEL && PANEL.parentNode) PANEL.parentNode.removeChild(PANEL);
        PANEL = document.createElement('section');
        PANEL.className = 'cf-card';
        PANEL.setAttribute('data-ha-confupd', '1');
        PANEL.setAttribute('aria-label', 'Key updates and essay questions by disease');
        PANEL.addEventListener('click', onClick);
        row.parentNode.insertBefore(PANEL, row.nextSibling);
        if (state.open) load();
        render();
      }
      /* Follow the app's Area chip when the student picks one that has a write-up. */
      var chipNow = activeAreaChip(row);
      if (chipNow !== state.lastChip) {
        state.lastChip = chipNow;
        if (chipNow && DATA && DATA.areas[chipNow] && chipNow !== state.area) { state.area = chipNow; render(); }
        else if (chipNow && !DATA) { state.area = chipNow; }
      }
    } catch (e) {
      try { console.warn('[conf-updates] tick', e); } catch (x) {}
    }
  }

  var pending = false;
  function schedule() {
    if (pending) return;
    pending = true;
    setTimeout(function () { pending = false; tick(); }, 120);
  }
  function start() {
    tick();
    try { new MutationObserver(function (m) {
      if (PANEL) { for (var i = 0; i < m.length; i++) { if (!PANEL.contains(m[i].target)) { schedule(); return; } } return; }
      schedule();
    }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] }); } catch (e) { setInterval(tick, 1000); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
