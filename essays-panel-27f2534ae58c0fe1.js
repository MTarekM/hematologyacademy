/* ha-essays-panel v1 - essay questions rendered inside the app page, no second document.
   Loads the same encrypted pack the site serves, decrypts with the site's content key,
   and renders short and long essays for the lecture, ASH-SAP chapter or conference entry
   that is currently on screen. Styling uses the app's own CSS variables only. */
(function () {
  if (window.__haEssaysPanel) return;
  window.__haEssaysPanel = 1;

  var INDEX = 'essays-index.json';
  var DATA = null;          /* {sets, index} once loaded */
  var LOADING = null;
  var PANEL = null;         /* the panel element currently mounted */
  var OPEN = false;
  var CURRENT = null;       /* the key the panel was opened for */
  /* Load-step record, filled as load() runs and printed by the diagnostic card. */
  var DIAGLOG = { ckStatus: null, ckErr: null, keyLen: null, decrypt: null, index: null, loadError: null };

  function b64(s) {
    var b = atob(s), u = new Uint8Array(b.length);
    for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    return u;
  }
  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }
  function key() {
    var admin = window.ACADEMY_ADMIN || {};
    var raw = null;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { raw = localStorage.getItem(k); break; }
      }
    } catch (e) {}
    if (!admin.url || !raw) return Promise.reject(new Error('nosession'));
    var tok = null;
    try { tok = JSON.parse(raw).access_token; } catch (e) {}
    if (!tok) return Promise.reject(new Error('nosession'));
    return fetch(admin.url + '/functions/v1/content-key', { headers: { Authorization: 'Bearer ' + tok, apikey: admin.anonKey } })
      .then(function (r) {
        DIAGLOG.ckStatus = r.status;
        if (!r.ok) throw new Error('key');
        return r.json();
      }, function (e) {
        DIAGLOG.ckErr = String((e && e.message) || e).slice(0, 90);
        throw new Error('key');
      })
      .then(function (j) {
        var v = j && (j.key || j.contentKey || j.content_key);
        if (!v) throw new Error('key');
        try { DIAGLOG.keyLen = b64(String(v)).length; } catch (e) {}
        return crypto.subtle.importKey('raw', b64(String(v)), 'AES-GCM', false, ['decrypt']);
      });
  }
  /* Packs are content-addressed, so a cached copy can never be the wrong bytes. */
  function loadPack(ck, p) {
    return fetch(p.n, { cache: 'force-cache' }).then(function (r) {
      if (!r.ok) throw new Error('pack ' + r.status);
      return r.arrayBuffer();
    }).then(function (buf) {
      return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(p.iv) }, ck, buf).then(function (plain) {
        DIAGLOG.decrypt = 'ok';
        return plain;
      }, function (e) {
        DIAGLOG.decrypt = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 90);
        throw e;
      });
    }).then(function (plain) {
      return new Response(new Blob([plain]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    }).then(function (t) { return JSON.parse(t); });
  }
  /* The index is not content-addressed, so it revalidates: Pages answers 304 in about 100ms
     when nothing changed, and the cached copy is used if the network is unavailable. */
  function loadIndex() {
    return fetch(INDEX, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error('index'); return r.json(); })
      .catch(function () {
        return fetch(INDEX, { cache: 'force-cache' }).then(function (r) {
          if (!r.ok) throw new Error('index');
          return r.json();
        });
      });
  }
  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (LOADING) return LOADING;
    LOADING = Promise.all([key(), loadIndex()]).then(function (out) {
      var ck = out[0], idx = out[1], packs = (idx && idx.packs) || [];
      DIAGLOG.index = packs.length + ' packs, first=' + (packs[0] && packs[0].n ? packs[0].n : 'none');
      if (!packs.length) throw new Error('nopacks');
      return Promise.all(packs.map(function (p) { return loadPack(ck, p); })).then(function (objs) {
        var sets = {}, list = null, map = null;
        objs.forEach(function (o) {
          var s = o['data/essays'] || {};
          Object.keys(s).forEach(function (k) { sets[k] = s[k]; });
          if (o['data/essaysIndex']) list = o['data/essaysIndex'];
          if (o['data/essaysMap']) map = o['data/essaysMap'];
        });
        DATA = { sets: sets, index: list || {}, map: map || {} };
        return DATA;
      });
    }).catch(function (e) {
      DIAGLOG.loadError = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 140);
      LOADING = null;
      throw e;
    });
    return LOADING;
  }

  var V = {
    ink: 'var(--ds-ink, #17222b)',
    teal: 'var(--ds-teal, #0f6f6c)',
    line: 'var(--ds-hairline, rgba(0,0,0,.14))',
    surface: 'var(--surface, #fff)',
    soft: 'var(--accent-soft, rgba(15,111,108,.07))'
  };

  function block(label, html) {
    return '<div style="margin:10px 0 0"><div style="font:600 11px/1.4 inherit;letter-spacing:.08em;text-transform:uppercase;color:' + V.teal + '">' + esc(label) + '</div>' + html + '</div>';
  }
  function list(items) {
    if (!items || !items.length) return '';
    return '<ul style="margin:6px 0 0 18px;padding:0">' + items.map(function (x) {
      return '<li style="margin:4px 0">' + esc(x) + '</li>';
    }).join('') + '</ul>';
  }
  function refs(items) {
    if (!items || !items.length) return '';
    return '<ol style="margin:6px 0 0 18px;padding:0">' + items.map(function (r) {
      return '<li style="margin:4px 0"><span style="color:' + V.teal + ';font-weight:600">' + esc(r.kind || 'Source') + '.</span> '
        + esc(r.cite) + (r.claim ? ': ' + esc(r.claim) : '') + '</li>';
    }).join('') + '</ol>';
  }
  function question(q, kind) {
    var out = '<article style="margin:0 0 22px;padding:14px 16px;border:1px solid ' + V.line + ';border-radius:10px;background:' + V.surface + '">';
    out += '<h4 style="margin:0 0 8px;font:600 15px/1.35 inherit">' + (kind === 'long' ? 'Long essay' : 'Short essay') + ' ' + q.n
      + '<span style="float:right;font:500 12px/1.6 inherit;color:' + V.teal + '">' + (q.marks ? q.marks + ' marks' : '')
      + (q.minutes ? ' · ' + q.minutes + ' min' : '') + '</span></h4>';
    if (q.stem) out += '<p style="margin:8px 0">' + esc(q.stem) + '</p>';
    out += '<p style="margin:8px 0;font-weight:600">' + esc(q.ask) + '</p>';
    if (q.model) {
      out += block('Model answer', '<div style="margin:4px 0 0">' + String(q.model).split(/\n\n+/).map(function (p) {
        return '<p style="margin:6px 0">' + esc(p) + '</p>';
      }).join('') + '</div>');
    }
    if (q.must) out += block('Mark scheme: a good answer must contain', list(q.must));
    if (q.credit) out += block('Credit for', list(q.credit));
    if (q.avoid) out += block('Lose marks for', list(q.avoid));
    if (q.refs) out += block('References', refs(q.refs));
    return out + '</article>';
  }
  function renderSet(set) {
    var sN = (set.short || []).length, lN = (set.long || []).length;
    var h = '<div style="font:600 11px/1.4 inherit;letter-spacing:.08em;text-transform:uppercase;color:' + V.teal + '">Lecture</div>';
    h += '<h3 style="margin:2px 0 6px;font:600 20px/1.3 inherit">' + esc(set.title) + '</h3>';
    h += '<p style="margin:0 0 14px;color:' + V.ink + ';opacity:.75">' + sN + ' short essay' + (sN === 1 ? '' : 's') + ' and '
      + lN + ' long essay' + (lN === 1 ? '' : 's') + '. Each carries a model answer, a mark scheme and the references the answer rests on.</p>';
    if (sN) h += (set.short || []).map(function (q) { return question(q, 'short'); }).join('');
    if (lN) h += (set.long || []).map(function (q) { return question(q, 'long'); }).join('');
    return h;
  }
  function message(html) {
    return '<p style="margin:0;padding:10px 0">' + html + '</p>';
  }

  function panelEl() {
    if (PANEL && PANEL.parentNode) return PANEL;
    var p = document.createElement('section');
    p.setAttribute('data-ha-essay-panel', '1');
    p.style.cssText = 'margin:18px 0 8px;padding:16px 18px;border:1px solid ' + V.line + ';border-radius:12px;background:' + V.soft + ';color:' + V.ink + ';font:15px/1.6 inherit';
    return p;
  }

  function mount(anchor, key) {
    var p = panelEl();
    CURRENT = key;
    if (anchor && anchor.parentNode) {
      if (p.parentNode !== anchor.parentNode || p.previousElementSibling !== anchor) {
        anchor.parentNode.insertBefore(p, anchor.nextSibling);
      }
    } else if (!p.parentNode) {
      var host = document.querySelector('main') || document.getElementById('root') || document.body;
      host.appendChild(p);
    }
    p.innerHTML = message('Loading essay questions...');
    load().then(function (D) {
      var set = D.sets[key];
      if (!set) {
        p.innerHTML = message('No essay set is written for this page yet. The bank is built one item at a time.');
        return;
      }
      p.innerHTML = renderSet(set);
    }).catch(function (e) {
      var msg = String((e && e.message) || '');
      p.innerHTML = message(msg === 'nosession' || msg === 'key'
        ? 'Sign in on the site first, then open this again. The essays are served to signed-in members only.'
        : 'The essay bank could not be opened just now. Try again in a moment.');
    });
    return p;
  }

  function close() {
    if (PANEL && PANEL.parentNode) PANEL.parentNode.removeChild(PANEL);
    OPEN = false;
  }

  function button(label, key, anchor, attrs) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.setAttribute(attrs, '1');
    b.style.cssText = 'font:600 13px/1 inherit;color:' + V.teal + ';background:' + V.surface + ';border:1px solid ' + V.line
      + ';border-radius:999px;padding:8px 14px;cursor:pointer;margin-left:8px';
    b.addEventListener('click', function (ev) {
      ev.preventDefault();
      if (OPEN && CURRENT === key) { close(); b.textContent = label; return; }
      mount(anchor(), key);
      OPEN = true;
      b.textContent = label.replace(/^Show /, 'Hide ');
      var p = PANEL;
      if (p && p.scrollIntoView) { try { p.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (e) {} }
    });
    return b;
  }

  /* The lecture identity comes from the app's own data, never from text on the page.
     Walk the React props chain from the tab row up to the component that holds the
     lecture object, and take its authored `key`. Any failure returns null. */
  /* The Lecture / Quick facts tab row: find leaf labels and take their shared parent. */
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

  function findLectureKey(props) {
    /* Returns {k, lab}: the identity to look up, and the label carried by the same object.
       The map may hold either form, so the caller tries the id and then the label. */
    if (!props || typeof props !== 'object') return null;
    var cands = [props.lecture, props.lec, props.item, props.data, props.children, props.topic, props.quiz, props.bank, props.sub];
    var i, c, d;
    /* lecture identity always wins */
    for (i = 0; i < cands.length; i++) {
      c = cands[i];
      if (c && typeof c === 'object' && !Array.isArray(c) && typeof c.key === 'string'
          && (typeof c.title === 'string' || typeof c.name === 'string')
          && (c.sections || c.props || c.objectives || c.srcs)) {
        return { k: c.key, lab: (typeof c.label === 'string' ? c.label : null) };
      }
    }
    /* topic identity only if no lecture identity was found */
    for (i = 0; i < cands.length; i++) {
      d = cands[i];
      if (d && typeof d === 'object' && !Array.isArray(d) && typeof d.id === 'string'
          && (/^md[12]-[0-9]+$/.test(d.id)
              || (typeof d.label === 'string' && DATA && DATA.map && DATA.map[d.label]))) {
        return { k: d.id, lab: (typeof d.label === 'string' ? d.label : null) };
      }
    }
    return null;
  }
  function lectureKeyFromProps(start) {
    try {
      var el = start, hops = 0;
      while (el && hops < 40) {
        var fib = null;
        for (var k in el) {
          if (k.indexOf('__reactFiber$') === 0 || k.indexOf('__reactInternalInstance$') === 0) { fib = el[k]; break; }
        }
        if (fib) {
          var f = fib, n = 0;
          while (f && n < 80) {
            var kk = findLectureKey(f.memoizedProps || f.pendingProps);
            if (kk) return kk;
            f = f.return; n++;
          }
        }
        el = el.parentElement; hops++;
      }
    } catch (e) {}
    return null;
  }
  function setForLecture(lectureKey, quiet) {
    if (!lectureKey || !DATA || !DATA.map) return null;
    var setKey = DATA.map[lectureKey];
    if (!setKey) {
      /* A label miss is expected: only the MD topics carry label keys. Leave a breadcrumb
         in the console so a typo in a label is visible in the field, but never a warning. */
      if (quiet && !noted[lectureKey]) { noted[lectureKey] = 1; try { console.info('ha-essays: no set for label "' + lectureKey + '"'); } catch (e) {} }
      return null;
    }
    if (!DATA.sets[setKey]) {                       /* map and pack have drifted: real fault */
      if (!quiet && !warned[lectureKey]) { warned[lectureKey] = 1; try { console.warn('ha-essays: map entry for "' + lectureKey + '" names set "' + setKey + '", which the pack does not hold'); } catch (e) {} }
      return null;
    }
    return setKey;
  }
  var warned = {}, noted = {};
  var scanN = -1, scanAt = 0;

  function anchorFor(el) {
    /* The lecture body is the highest ancestor of the title that does not contain the whole app. */
    var node = el, best = el;
    while (node && node.parentElement && node.parentElement.id !== 'root' && node.parentElement.tagName !== 'BODY') {
      node = node.parentElement;
      best = node;
    }
    return best;
  }

  /* The app publishes its own current view on window. This is the app's own state,
     so it is read first, before any fiber walk. The topic's questions view sets
       window.__haSub = {label: TT.label || TT.id, qids: qq}
     with no id, which is why the map carries a label key for every MD topic. */
  var acceptedSub = null, acceptedSubHash = null, acceptedPH = null, acceptedPHHash = null;

  function windowKey() {
    try {
      var S = window.__haSub, h = String(location.hash || '');
      if (S && typeof S === 'object' && (S !== acceptedSub || h === acceptedSubHash)) {
        if (typeof S.id === 'string' && S.id) { acceptedSub = S; acceptedSubHash = h; return { key: S.id, quiet: false, src: '__haSub.id' }; }
        if (typeof S.label === 'string' && S.label) { acceptedSub = S; acceptedSubHash = h; return { key: S.label, quiet: true, src: '__haSub.label' }; }
      }
      var P = window.__haLecPH, h2 = h;
      if (P && typeof P === 'object' && (P !== acceptedPH || h2 === acceptedPHHash)) {
        if (typeof P.id === 'string' && P.id) { acceptedPH = P; acceptedPHHash = h2; return { key: P.id, quiet: false, src: '__haLecPH.id' }; }
        if (typeof P.label === 'string' && P.label) { acceptedPH = P; acceptedPHHash = h2; return { key: P.label, quiet: true, src: '__haLecPH.label' }; }
      }
    } catch (e) {}
    return null;
  }

  function topAnchor() {
    var el = document.querySelector('#root h1') || document.querySelector('#root h2')
      || document.querySelector('main h1') || document.querySelector('main h2')
      || document.querySelector('h1') || document.querySelector('h2');
    if (el) return el;
    var root = document.getElementById('root') || document.body;
    return (root && root.firstElementChild) || root;
  }

  /* Diagnostic. Off unless the URL carries ?diag=1, which no student link ever has.
     It only reads and reports; it changes no resolution behaviour. */
  var DIAG = false;
  try { DIAG = /(^|[?&])diag=1(&|$)/.test(String(location.search || '')); } catch (e) {}
  var lastPath = 'nothing placed', TICKS = 0, diagBusy = false, diagText = '', diagLast = 0;

  function diagPreflight() {
    var out = { admin: 'error', session: 'error', token: 'error' };
    try {
      var admin = window.ACADEMY_ADMIN || null;
      if (!admin) out.admin = 'absent';
      else out.admin = 'present url=' + (typeof admin.url === 'string' ? 'string' : 'not-a-string')
        + ' anonKey=' + (typeof admin.anonKey === 'string' ? 'string' : 'not-a-string')
        + ' ' + (typeof admin.url === 'string' ? admin.url : '');
    } catch (e) {}
    try {
      var n = 0, first = null;
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { n++; if (!first) first = k; }
      }
      out.session = 'keys=' + n + ' first=' + (first || 'none');
      var raw = first ? localStorage.getItem(first) : null;
      var tok = null;
      try { tok = raw ? JSON.parse(raw).access_token : null; } catch (e) {}
      out.token = tok ? ('parsed parts=' + String(tok).split('.').length + ' len=' + String(tok).length) : 'none';
    } catch (e) {}
    return out;
  }

  function descObj(o) {
    if (!o || typeof o !== 'object') return 'absent';
    var ks = [];
    for (var k in o) ks.push(k);
    var s = 'present keys=' + (ks.length ? ks.join(',') : 'none');
    s += ' id=' + (typeof o.id === 'string' ? o.id : '-');
    s += ' label=' + (typeof o.label === 'string' ? o.label : '-');
    s += ' qids=' + (o.qids && typeof o.qids.length === 'number' ? o.qids.length : '-');
    return s;
  }
  function diagIdentity(el) {
    if (!el) return 'none';
    try {
      var id = lectureKeyFromProps(el);
      if (!id) return 'none';
      return 'k=' + id.k + ' lab=' + (id.lab === null || id.lab === undefined ? 'none' : id.lab);
    } catch (e) { return 'error'; }
  }
  function diagSet(el) {
    if (!el) return 'none';
    try {
      var id = lectureKeyFromProps(el);
      if (!id) return 'none';
      var a = setForLecture(id.k, true);
      var b = id.lab ? setForLecture(id.lab, true) : null;
      return 'id=' + (a || 'none') + ' label=' + (b || 'none');
    } catch (e) { return 'error'; }
  }
  function diagScanBest() {
    try {
      var cand = document.querySelectorAll('h1,h2,h3,h4,div,section');
      var lim = Math.min(cand.length, 400);
      for (var i = 0; i < lim; i++) {
        var id = lectureKeyFromProps(cand[i]);
        if (id && (/^md[12]-[0-9]+$/.test(id.k) || (id.lab && DATA && DATA.map && DATA.map[id.lab]))) return cand[i];
      }
    } catch (e) {}
    return null;
  }
  function renderDiag() {
    if (!DIAG) return;
    var nowMs = Date.now();
    if (nowMs - diagLast < 800) return;
    diagLast = nowMs;
    try {
      var L = ['ha-essays diagnostic'];
      L.push('hash: ' + String(location.hash || '(none)'));
      L.push('__haSub: ' + descObj(window.__haSub));
      L.push('__haLecPH: ' + descObj(window.__haLecPH));
      var T = window.__haTab;
      L.push('__haTab: ' + (T && typeof T === 'object' ? 'present name=' + (T.name === undefined || T.name === null ? '-' : String(T.name)) : 'absent'));
      if (DATA && DATA.sets && DATA.map) {
        var n = 0, md = 0, total = 0;
        for (var kk in DATA.sets) n++;
        for (var k2 in DATA.map) { total++; if (/^md[12]-/.test(k2)) md++; }
        L.push('pack: present sets=' + n + ' map=' + total + ' mdkeys=' + md);
      } else {
        L.push('pack: ' + (DATA ? 'present but empty' : 'absent'));
      }
      var pre = diagPreflight();
      L.push('admin: ' + pre.admin);
      L.push('session: ' + pre.session);
      L.push('token: ' + pre.token);
      L.push('content-key: ' + (DIAGLOG.ckStatus !== null ? 'HTTP ' + DIAGLOG.ckStatus : (DIAGLOG.ckErr ? 'error ' + DIAGLOG.ckErr : 'not reached')));
      L.push('key: ' + (DIAGLOG.keyLen !== null ? 'yes, ' + DIAGLOG.keyLen + ' bytes' : 'not reached'));
      L.push('decrypt: ' + (DIAGLOG.decrypt || 'not reached'));
      L.push('index: ' + (DIAGLOG.index || 'not reached'));
      L.push('load error: ' + (DIAGLOG.loadError || 'none'));
      var has = function (key) {
        try { return (DATA && DATA.map && Object.prototype.hasOwnProperty.call(DATA.map, key)) ? 'yes -> ' + DATA.map[key] : 'no'; } catch (e) { return 'error'; }
      };
      L.push('map["md2-01"]: ' + has('md2-01'));
      L.push('map["MD2 \u00b7 01 Hemophilia A"]: ' + has('MD2 \u00b7 01 Hemophilia A'));
      var row = null;
      try { row = tabRow(); } catch (e) {}
      if (row) {
        var kids = [];
        for (var i2 = 0; i2 < row.children.length; i2++) kids.push(String((row.children[i2].textContent || '').trim()).slice(0, 40));
        L.push('tabRow: row, children=[' + kids.join(' | ') + ']');
      } else {
        L.push('tabRow: null');
      }
      L.push('identity at tabRow: ' + diagIdentity(row));
      L.push('setForLecture at tabRow: ' + diagSet(row));
      var best = diagScanBest();
      L.push('identity at scan best: ' + (best ? diagIdentity(best) : 'none'));
      L.push('setForLecture at scan best: ' + (best ? diagSet(best) : 'none'));
      var btns = document.querySelectorAll('[data-ha-essay]');
      L.push('button: ' + (btns.length ? 'present' : 'absent') + ' nodes=' + btns.length);
      L.push('placed by: ' + lastPath);
      L.push('ticks: ' + TICKS);
      var text = L.join('\n');
      var stable = text.split('\n').slice(0, -1).join('\n');
      if (stable === diagText) return;
      diagText = stable;
      diagBusy = true;
      var box = document.getElementById('ha-diag');
      if (!box) {
        box = document.createElement('div');
        box.id = 'ha-diag';
        box.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:2147483647;background:#fff;color:#000;border-bottom:1px solid #000;font:11px/1.45 ui-monospace,SFMono-Regular,Menlo,monospace;padding:8px 10px;white-space:pre-wrap;max-height:60vh;overflow:auto;text-align:left';
        var host = document.body || document.documentElement;
        host.insertBefore(box, host.firstChild);
      }
      box.textContent = text;
      diagBusy = false;
    } catch (e) { diagBusy = false; }
  }

  function tick() {
    if (diagBusy) return;
    TICKS++;
    try {
      /* lecture pages: the identity comes from the app's data, not from headings */
      if (!document.querySelector('[data-ha-essay]')) {
        /* The tab row and the scan are not alternatives. tabRow() matches text, so on a
           page with no tabs it can return a false positive; that must not suppress the
           scan. Try the row first, then scan if nothing was placed. */
        var placed = false;
        var wk = windowKey();
        if (wk) {
          var wset = setForLecture(wk.key, wk.quiet);
          if (wset) {
            var at = topAnchor();
            var bw = button('Essay questions', wset, (function (h) { return function () { return h; }; })(at), 'data-ha-essay');
            bw.style.marginLeft = '0';
            if (at && at.parentNode) at.parentNode.insertBefore(bw, at);
            placed = true;
            lastPath = 'window:' + wk.src;
          }
        }
        var row = placed ? null : tabRow();
        if (row) {
          var lk = lectureKeyFromProps(row);
          var setKey = lk ? (setForLecture(lk.k, false) || (lk.lab ? setForLecture(lk.lab, true) : null)) : null;
          if (setKey) {
            var b = button('Essay questions', setKey, function () { return anchorFor(row); }, 'data-ha-essay');
            row.appendChild(b);
            placed = true;
            lastPath = 'tabRow';
          }
        }
        if (!placed) {
          /* Topic pages carry no usable tab strip, so fall back to the fiber alone:
             scan a bounded set of elements and take the first whose props chain holds
             an md[12]- id. No text is read. */
          var cand = document.querySelectorAll('h1,h2,h3,h4,div,section');
          var stamp = Date.now();
          if (DATA && DATA.map && (cand.length !== scanN || stamp - scanAt > 3000)) {
            scanN = cand.length; scanAt = stamp;
            var lim = Math.min(cand.length, 400);
            for (var s2 = 0; s2 < lim; s2++) {
              var k2 = lectureKeyFromProps(cand[s2]);
              if (k2 && (/^md[12]-[0-9]+$/.test(k2.k)
                  || (k2.lab && DATA && DATA.map && DATA.map[k2.lab]))) {
                var sk2 = setForLecture(k2.k, false) || (k2.lab ? setForLecture(k2.lab, true) : null);
                if (sk2) {
                  var host = anchorFor(cand[s2]);
                  var b2 = button('Essay questions', sk2, (function (h) { return function () { return h; }; })(host), 'data-ha-essay');
                  b2.style.marginLeft = '0';
                  if (host && host.parentNode) host.parentNode.insertBefore(b2, host);
                  else if (host) host.insertBefore(b2, host.firstChild);
                  placed = true;
                  lastPath = 'scan';
                }
                break;
              }
            }
          }
        }
      }
      /* ASH-SAP index and conference index */
      if (!document.querySelector('[data-ha-sap]')) {
        var chips = document.querySelectorAll('button');
        for (var a = 0; a < chips.length; a++) {
          if ((chips[a].textContent || '').trim() === 'Adult haematology') {
            var row = chips[a].parentElement;
            if (row && !row.querySelector('[data-ha-sap]')) {
              row.appendChild(button('Show ASH-SAP essays', 'index-sap', function () { return anchorFor(row); }, 'data-ha-sap'));
            }
            break;
          }
        }
      }
      if (DIAG) renderDiag();
    } catch (e) {}
  }

  function start() {
    try { load().catch(function () {}); } catch (e) {}
    tick();
    new MutationObserver(function (muts) {
      if (diagBusy) return;
      var box = document.getElementById('ha-diag');
      if (box && muts && muts.length) {
        var only = true;
        for (var i = 0; i < muts.length; i++) {
          var t = muts[i].target;
          if (t !== box && !(box.contains && box.contains(t))) { only = false; break; }
        }
        if (only) return;
      }
      tick();
    }).observe(document.body, { childList: true, subtree: true });
    setInterval(tick, 1500);
    window.addEventListener('hashchange', function () {
      close(); DATA = null; LOADING = null;
      var bs = document.querySelectorAll('[data-ha-essay],[data-ha-sap]');
      for (var i = 0; i < bs.length; i++) bs[i].parentNode.removeChild(bs[i]);
      tick();
    });
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') { DATA = null; LOADING = null; }
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
