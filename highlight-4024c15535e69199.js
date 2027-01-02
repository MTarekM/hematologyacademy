/* ha-highlight v1 (Jan 2027) - Highlight while you read.
   A highlighter pen button (bottom right, signed-in members). With the pen on:
   - tap a word to highlight it in the chosen colour;
   - hold and drag (phone) or drag with the mouse (computer) to highlight a phrase;
   - tap a highlight to remove it. Highlighting over a highlight replaces it.
   Works on question stems and answer options, lectures, guidelines, essays, and inside the
   High-yield notes and Clinical examination pages (same-site frames). Not inside Exam mode,
   which keeps its own exam-style highlighter.
   No text selection is used, so the copy protection stays on. Painting uses the browser's
   highlight layer (CSS Custom Highlight API), so the app's own page is never changed.
   Each highlight is anchored to the text of the element that holds it (hash of that text +
   offset + the quoted words; short texts such as options also keep a hash of the text just
   before them), so it comes back wherever that text is shown again.
   Saved on the device per account (localStorage) and synced to the member's profile through
   the database function hl_sync (table member_highlights), when online. Kept until removed. */
(function () {
  if (window.__haHL) return; window.__haHL = 1;
  var cfg = window.ACADEMY_ADMIN || {};
  var COL = [['Yellow', '#ffd600', 'rgba(255,214,0,.48)'], ['Green', '#2fd06f', 'rgba(47,208,111,.38)'],
    ['Blue', '#3d9bff', 'rgba(61,155,255,.36)'], ['Pink', '#ff5cb8', 'rgba(255,92,184,.34)'],
    ['Orange', '#ff9a1f', 'rgba(255,154,31,.42)'], ['Purple', '#9b6bff', 'rgba(155,107,255,.36)'],
    ['Red', '#ff4d4d', 'rgba(255,77,77,.32)'], ['Grey', '#9aa3ad', 'rgba(140,150,160,.40)']];
  var MAXQ = 600, MAXN = 20000;
  function now() { return Date.now(); }
  function gj(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function pj(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  function rid() { var s = ''; for (var i = 0; i < 12; i++) s += 'abcdefghijklmnopqrstuvwxyz0123456789'.charAt(Math.random() * 36 | 0); return s; }
  function norm(t) { return String(t || '').replace(/\s+/g, ' ').trim(); }
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36) + '.' + s.length.toString(36); }
  function session() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i) || '';
        if (k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) {
          var raw = JSON.parse(localStorage.getItem(k)); var s = raw && (raw.currentSession || raw);
          if (s && s.access_token && s.user && s.user.id) return { token: s.access_token, exp: +s.expires_at || 0, uid: String(s.user.id) };
        }
      }
    } catch (e) {}
    return null;
  }

  /* ---------- store (per account) ---------- */
  var S = { uid: null, key: '', r: {}, d: {}, since: null }, BY = {}, COUNT = 0;
  var col = +(gj('ha-hl-col') || 0) % COL.length;
  function load(uid) {
    S = { uid: uid, key: uid ? 'ha-hl.v1.' + uid : '', r: {}, d: {}, since: null };
    var x = uid ? gj(S.key) : null;
    if (x && x.r) { S.r = x.r; S.d = x.d || {}; S.since = x.since || null; }
    index();
  }
  function save() { if (S.key) pj(S.key, { r: S.r, d: S.d, since: S.since }); }
  function index() {
    BY = {}; COUNT = 0;
    for (var id in S.r) { var r = S.r[id]; if (!r || r.z || !r.s || !r.q) continue; (BY[r.s] = BY[r.s] || []).push(r); COUNT++; }
  }
  function changed() { save(); index(); allApply(); later(sync, 1500); }
  function addRec(r) { S.r[r.i] = r; S.d[r.i] = r.t; }
  function delRec(id) { var t = now(); S.r[id] = { i: id, z: 1, t: t }; S.d[id] = t; }

  /* ---------- text helpers ---------- */
  var INL = /^(B|I|STRONG|EM|U|SUP|SUB|MARK|SMALL|CODE|ABBR|S|DEL|INS|FONT|Q|CITE|DFN|VAR|KBD|SAMP|TIME|BIG|TT)$/;
  var SKIPT = /^(SCRIPT|STYLE|NOSCRIPT|TEXTAREA|INPUT|SELECT|OPTION|svg|SVG|CANVAS|IFRAME|TEMPLATE)$/;
  function skipEl(e) {
    if (SKIPT.test(e.tagName)) return true;
    var c = e.classList;
    if (c && (c.contains('ha-hl-ui') || c.contains('hxs-q') || c.contains('qb-wm'))) return true;
    if (e.isContentEditable) return true;
    return false;
  }
  function walker(doc, root) {
    return doc.createTreeWalker(root, 5 /* element + text */, {
      acceptNode: function (n) { return n.nodeType === 1 ? (skipEl(n) ? 2 : 3) : 1; } });
  }
  function contOf(n) {
    var e = n.parentElement, b = n.ownerDocument.body;
    while (e && e !== b && INL.test(e.tagName) && e.parentElement && e.parentElement !== b) e = e.parentElement;
    return e;
  }
  function baseOf(c, n) { /* offset of text node n inside c.textContent */
    var w = c.ownerDocument.createTreeWalker(c, 4), x, o = 0;
    while ((x = w.nextNode())) { if (x === n) return o; o += x.data.length; }
    return -1;
  }
  function ctxOf(c) { /* short texts: hash of the 120 characters just before, skipping the list they sit in */
    if (norm(c.textContent).length >= 40) return '';
    var doc = c.ownerDocument, skip = c.closest('ol,ul,[role=radiogroup],[role=listbox]');
    var w = doc.createTreeWalker(doc.body, 4), n, t = '', k = 0;
    w.currentNode = c;
    while ((n = w.previousNode()) && k++ < 400 && t.length < 160) {
      if (skip && skip.contains(n)) continue;
      var p = n.parentElement, bad = false;
      while (p && p !== doc.body) { if (skipEl(p)) { bad = true; break; } p = p.parentElement; }
      if (bad) continue;
      t = n.data + ' ' + t;
    }
    t = norm(t); if (!t) return '';
    return hash(t.slice(-120));
  }
  function find(raw, q, o) {
    if (raw.substr(o, q.length) === q) return o;
    var best = -1, i = raw.indexOf(q);
    while (i >= 0) { if (best < 0 || Math.abs(i - o) < Math.abs(best - o)) best = i; i = raw.indexOf(q, i + 1); }
    return best;
  }
  function mkRange(doc, c, a, b) {
    var w = doc.createTreeWalker(c, 4), n, o = 0, r = doc.createRange(), st = false;
    while ((n = w.nextNode())) {
      var L = n.data.length;
      if (!st && a < o + L) { r.setStart(n, a - o); st = true; }
      if (st && b <= o + L) { r.setEnd(n, b - o); return r; }
      o += L;
    }
    return null;
  }
  var WCH = /[\p{L}\p{N}\p{M}'’\-+%⁺⁻]/u;
  function isW(d, i) {
    var ch = d.charAt(i);
    if (WCH.test(ch)) return true;
    return (ch === '.' || ch === ',') && /\d/.test(d.charAt(i - 1)) && /\d/.test(d.charAt(i + 1));
  }
  function wordAt(p) { /* {n,o} -> {n,a,b} or null */
    var d = p.n.data, i = p.o;
    if (i >= d.length || !isW(d, i)) { if (i > 0 && isW(d, i - 1)) i--; else return null; }
    var a = i, b = i + 1;
    while (a > 0 && isW(d, a - 1)) a--;
    while (b < d.length && isW(d, b)) b++;
    while (b > a && /['’\-]/.test(d.charAt(b - 1))) b--;
    while (a < b && /['’\-]/.test(d.charAt(a))) a++;
    return b > a ? { n: p.n, a: a, b: b } : null;
  }
  function inRect(r, x, y, pad) { return x >= r.left - pad && x <= r.right + pad && y >= r.top - pad && y <= r.bottom + pad; }
  function charAt(doc, n, x, y) {
    var r = doc.createRange(), lo = 0, hi = n.data.length - 1;
    while (lo < hi) {
      var m = (lo + hi) >> 1; r.setStart(n, m); r.setEnd(n, m + 1);
      var b = r.getBoundingClientRect();
      if (!b.width && !b.height) { lo = m + 1; continue; }
      if (b.bottom <= y) lo = m + 1;
      else if (y < b.top) hi = m;
      else if (b.right <= x) lo = m + 1;
      else hi = m;
    }
    r.setStart(n, lo); r.setEnd(n, Math.min(lo + 1, n.data.length));
    return inRect(r.getBoundingClientRect(), x, y, 3) ? lo : -1;
  }
  function textAt(doc, x, y) {
    var el = doc.elementFromPoint(x, y);
    if (!el) return null;
    for (var e = el; e && e !== doc.body; e = e.parentElement) if (skipEl(e)) return null;
    var w = doc.createTreeWalker(el, 4), n, r = doc.createRange(), k = 0;
    while ((n = w.nextNode()) && k++ < 800) {
      if (!/\S/.test(n.data)) continue;
      r.selectNodeContents(n);
      var rs = r.getClientRects();
      for (var j = 0; j < rs.length; j++) if (inRect(rs[j], x, y, 1)) {
        var o = charAt(doc, n, x, y);
        if (o >= 0) return { n: n, o: o };
      }
    }
    return null;
  }
  function passEl(t) { /* taps that must keep working normally with the pen on */
    try { return !!(t && t.closest && t.closest('button,a[href],summary,input,select,textarea,label,[role=tab],[role=switch],[contenteditable=true],.ha-hl-ui,video,audio')); } catch (e) { return false; }
  }

  /* ---------- per document (the app page and the notes frames) ---------- */
  var DOCS = [];
  function supported(win) { return !!(win.CSS && win.CSS.highlights && win.Highlight); }
  function css(doc) {
    if (doc.getElementById('ha-hl-css')) return;
    var s = doc.createElement('style'); s.id = 'ha-hl-css';
    s.textContent = COL.map(function (c, k) { return '::highlight(ha-hl-' + k + '){background-color:' + c[2] + '}'; }).join('') +
      '::highlight(ha-hl-pv){background-color:rgba(128,128,128,.30);text-decoration:underline 2px}' +
      'html.ha-pen :not(input):not(textarea):not([contenteditable=true]){-webkit-user-select:none!important;user-select:none!important;-webkit-touch-callout:none!important}' +
      'html.ha-pen body{cursor:crosshair}html.ha-pen button,html.ha-pen a[href]{cursor:pointer}';
    (doc.head || doc.documentElement).appendChild(s);
  }
  function attach(win) {
    var doc; try { doc = win.document; if (!doc || !doc.body) return; } catch (e) { return; }
    for (var i = 0; i < DOCS.length; i++) if (DOCS[i].doc === doc) return;
    var D = { win: win, doc: doc, live: [], t: 0 };
    DOCS.push(D);
    css(doc);
    doc.documentElement.classList.toggle('ha-pen', pen);
    try {
      new win.MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) {
          var t = ms[i].target, e = t.nodeType === 1 ? t : t.parentElement;
          if (!(e && e.closest && e.closest('.ha-hl-ui'))) { sched(D); return; }
        }
      }).observe(doc.body, { childList: true, subtree: true, characterData: true });
    } catch (e) {}
    penEvents(D);
    sched(D);
  }
  function alive(D) { try { return !!(D.doc.defaultView && D.doc.body && D.doc.body.isConnected); } catch (e) { return false; } }
  function sched(D) { if (D.t) return; D.t = setTimeout(function () { D.t = 0; apply(D); }, 350); }
  function allApply() { DOCS = DOCS.filter(alive); DOCS.forEach(function (D) { sched(D); }); }
  function apply(D) {
    if (!alive(D)) return;
    var doc = D.doc, list = [];
    if (COUNT && S.uid) {
      var w = walker(doc, doc.body), n, seen = new Set();
      while ((n = w.nextNode())) {
        if (n.nodeType !== 3 || !/\S/.test(n.data)) continue;
        var c = contOf(n); if (!c || seen.has(c)) continue; seen.add(c);
        var raw = c.textContent, nt = norm(raw); if (!nt) continue;
        var recs = BY[hash(nt)]; if (!recs) continue;
        var cx = null;
        for (var i = 0; i < recs.length; i++) {
          var r = recs[i];
          if (r.x) { if (cx === null) cx = ctxOf(c); if (cx !== r.x) continue; }
          var a = find(raw, r.q, r.o); if (a < 0) continue;
          var rg = mkRange(doc, c, a, a + r.q.length);
          if (rg) list.push({ r: rg, rec: r, c: c, a: a, b: a + r.q.length });
        }
      }
    }
    D.live = list;
    paint(D);
  }
  function paint(D) {
    var win = D.win; if (!supported(win)) return;
    var by = COL.map(function () { return []; });
    D.live.forEach(function (e) { by[(e.rec.c | 0) % COL.length].push(e.r); });
    by.forEach(function (rs, k) {
      if (rs.length) { var h = new win.Highlight(); rs.forEach(function (r) { h.add(r); }); win.CSS.highlights.set('ha-hl-' + k, h); }
      else win.CSS.highlights.delete('ha-hl-' + k);
    });
  }
  function order(doc, p, q) { /* p before q? */
    if (p.n === q.n) return p.o <= q.o;
    return !!(p.n.compareDocumentPosition(q.n) & 4);
  }
  function span(D, s, e) { /* two points -> word-snapped start/end, or null */
    if (!s || !e) return null;
    if (!order(D.doc, s, e)) { var t = s; s = e; e = t; }
    var ws = wordAt(s), we = wordAt(e);
    return { sn: s.n, so: ws ? ws.a : s.o, en: e.n, eo: we ? we.b : Math.min(e.o + 1, e.n.data.length) };
  }
  function preview(D, s, e) {
    var win = D.win, sp = span(D, s, e); if (!supported(win) || !sp) return;
    try { var r = D.doc.createRange(); r.setStart(sp.sn, sp.so); r.setEnd(sp.en, sp.eo); win.CSS.highlights.set('ha-hl-pv', new win.Highlight(r)); } catch (x) {}
  }
  function unpreview(D) { try { if (supported(D.win)) D.win.CSS.highlights.delete('ha-hl-pv'); } catch (x) {} }
  function pieces(D, sp) {
    var doc = D.doc, w = walker(doc, doc.body), n, out = [], cur = null, k = 0;
    w.currentNode = sp.sn;
    n = sp.sn;
    while (n && k++ < 5000) {
      if (n.nodeType === 3) {
        var a = n === sp.sn ? sp.so : 0, b = n === sp.en ? sp.eo : n.data.length;
        if (b > a && /\S/.test(n.data.slice(a, b))) {
          var c = contOf(n), base = c ? baseOf(c, n) : -1;
          if (c && base >= 0) {
            if (cur && cur.c === c) cur.b = base + b;
            else { cur = { c: c, a: base + a, b: base + b }; out.push(cur); }
          }
        }
      }
      if (n === sp.en) break;
      n = w.nextNode();
    }
    return out;
  }
  function addSpan(D, sp) {
    if (!S.uid || !sp) return false;
    var ps = pieces(D, sp), g = rid(), t = now(), added = 0;
    ps.forEach(function (p) {
      var raw = p.c.textContent, a = p.a, b = Math.min(p.b, raw.length);
      while (a < b && /\s/.test(raw.charAt(a))) a++;
      while (b > a && /\s/.test(raw.charAt(b - 1))) b--;
      if (b <= a) return;
      if (b - a > MAXQ) b = a + MAXQ;
      D.live.forEach(function (e) { if (e.c === p.c && e.a < b && a < e.b && S.r[e.rec.i] && !S.r[e.rec.i].z) delRec(e.rec.i); });
      if (COUNT + added >= MAXN) return;
      addRec({ i: rid(), g: g, s: hash(norm(raw)), x: ctxOf(p.c), o: a, q: raw.slice(a, b), c: col, t: t });
      added++;
    });
    if (COUNT + added >= MAXN) toast('You have reached ' + MAXN + ' highlights. Remove some to add more.');
    changed();
    return true;
  }
  function tapAt(D, x, y) {
    var p = textAt(D.doc, x, y); if (!p) return false;
    for (var i = 0; i < D.live.length; i++) {
      var e = D.live[i];
      try {
        if (e.r.comparePoint(p.n, p.o) === 0 && !(p.n === e.r.endContainer && p.o >= e.r.endOffset)) {
          var g = e.rec.g;
          for (var id in S.r) { var r = S.r[id]; if (r && !r.z && (id === e.rec.i || (g && r.g === g))) delRec(id); }
          changed(); return true;
        }
      } catch (x2) {}
    }
    var wd = wordAt(p); if (!wd) return false;
    return addSpan(D, { sn: wd.n, so: wd.a, en: wd.n, eo: wd.b });
  }

  /* ---------- pen input ---------- */
  var pen = false, M = null, T = null, swallow = 0, lastTouch = 0;
  function penEvents(D) {
    var doc = D.doc, cap = true;
    doc.addEventListener('mousedown', function (e) {
      if (!pen || e.button !== 0 || now() - lastTouch < 900 || passEl(e.target)) return;
      e.preventDefault();
      M = { D: D, x: e.clientX, y: e.clientY, s: textAt(doc, e.clientX, e.clientY), moved: false };
    }, cap);
    doc.addEventListener('mousemove', function (e) {
      if (!M || M.D !== D) return;
      if (!M.moved && Math.abs(e.clientX - M.x) + Math.abs(e.clientY - M.y) < 6) return;
      M.moved = true;
      var p = textAt(doc, e.clientX, e.clientY);
      if (p && !M.s) M.s = p;
      if (p && M.s) { M.e = p; preview(D, M.s, p); }
    }, cap);
    doc.addEventListener('mouseup', function (e) {
      if (!M || M.D !== D) return;
      var m = M; M = null; unpreview(D);
      var did = (m.moved && m.s && m.e) ? addSpan(D, span(D, m.s, m.e)) : tapAt(D, e.clientX, e.clientY);
      if (did) swallow = now();
    }, cap);
    doc.addEventListener('click', function (e) {
      if (pen && now() - swallow < 700 && !passEl(e.target)) { e.preventDefault(); e.stopPropagation(); }
    }, cap);
    doc.addEventListener('contextmenu', function (e) { if (pen && !passEl(e.target)) e.preventDefault(); }, cap);
    doc.addEventListener('touchstart', function (e) {
      lastTouch = now();
      if (!pen || e.touches.length !== 1 || passEl(e.target)) { T = null; return; }
      var t = e.touches[0];
      T = { D: D, x: t.clientX, y: t.clientY, t0: now(), long: false };
      T.timer = setTimeout(function () {
        if (!T || T.D !== D) return;
        T.s = textAt(doc, T.x, T.y);
        if (T.s) { T.long = true; try { navigator.vibrate && navigator.vibrate(12); } catch (x) {} preview(D, T.s, T.s); }
      }, 380);
    }, { capture: true, passive: true });
    doc.addEventListener('touchmove', function (e) {
      if (!T || T.D !== D) return;
      var t = e.touches[0];
      if (!T.long) { if (Math.abs(t.clientX - T.x) + Math.abs(t.clientY - T.y) > 10) { clearTimeout(T.timer); T = null; } return; }
      e.preventDefault();
      var p = textAt(doc, t.clientX, t.clientY);
      if (p) { T.e = p; preview(D, T.s, p); }
    }, { capture: true, passive: false });
    doc.addEventListener('touchend', function (e) {
      lastTouch = now();
      if (!T || T.D !== D) return;
      clearTimeout(T.timer); var m = T; T = null; unpreview(D);
      var did = false;
      if (m.long) did = addSpan(D, span(D, m.s, m.e || m.s));
      else if (now() - m.t0 < 500) did = tapAt(D, m.x, m.y);
      if (did || m.long) { if (e.cancelable) e.preventDefault(); swallow = now(); }
    }, { capture: true, passive: false });
    doc.addEventListener('touchcancel', function () { if (T && T.D === D) { clearTimeout(T.timer); T = null; unpreview(D); } }, true);
    doc.addEventListener('keydown', function (e) { if (pen && e.key === 'Escape') setPen(false); }, cap);
  }

  /* ---------- controls (app page only) ---------- */
  var fab = null, bar = null, tipEl = null, dots = [];
  function el(t, cssText, txt) { var e = document.createElement(t); if (cssText) e.style.cssText = cssText; if (txt != null) e.textContent = txt; return e; }
  var ICON = '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.5 4.5l4 4L9 19H5v-4z"/><path d="M13 7l4 4"/><path d="M4 22h9" stroke-width="3" class="ha-hl-ink"/></svg>';
  function toast(msg) {
    var t = el('div', 'position:fixed;left:50%;bottom:150px;transform:translateX(-50%);z-index:2147483600;max-width:min(420px,calc(100vw - 32px));background:#1b2430;color:#fff;padding:10px 14px;border-radius:12px;font:14px/1.4 system-ui,-apple-system,Segoe UI,sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.3)', msg);
    t.className = 'ha-hl-ui'; document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 5200);
  }
  function build() {
    fab = el('button', 'position:fixed;right:18px;bottom:86px;z-index:2147483600;width:50px;height:50px;border-radius:50%;border:2px solid var(--ds-hairline,#d9dde3);background:var(--surface,#fff);color:var(--ds-ink,#1b2430);display:none;align-items:center;justify-content:center;box-shadow:0 6px 18px rgba(0,0,0,.22);cursor:pointer;padding:0;-webkit-tap-highlight-color:transparent');
    fab.type = 'button'; fab.className = 'ha-hl-ui'; fab.innerHTML = ICON;
    fab.setAttribute('aria-label', 'Highlighter'); fab.title = 'Highlighter';
    fab.onclick = function () {
      if (!supported(window)) { toast('Highlighting needs a newer browser: Chrome or the Android app, or iPhone with iOS 17.2 or later.'); return; }
      setPen(!pen);
    };
    bar = el('div', 'position:fixed;right:12px;bottom:146px;z-index:2147483600;display:none;flex-direction:column;align-items:flex-end;gap:6px;max-width:calc(100vw - 24px);font:13.5px/1.4 system-ui,-apple-system,Segoe UI,sans-serif');
    bar.className = 'ha-hl-ui';
    tipEl = el('div', 'background:#1b2430;color:#fff;border-radius:12px;padding:8px 12px;max-width:300px;box-shadow:0 4px 14px rgba(0,0,0,.25)',
      'Tap a word to highlight it. Hold and drag for a phrase. Tap a highlight to remove it.');
    var row = el('div', 'display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px;background:var(--surface,#fff);border:1px solid var(--ds-hairline,#d9dde3);border-radius:999px;padding:6px 8px;box-shadow:0 4px 14px rgba(0,0,0,.18)');
    COL.forEach(function (c, k) {
      var b = el('button', 'width:30px;height:30px;border-radius:50%;border:2px solid rgba(0,0,0,.15);background:' + c[1] + ';cursor:pointer;padding:0;-webkit-tap-highlight-color:transparent');
      b.type = 'button'; b.setAttribute('aria-label', c[0]); b.title = c[0];
      b.onclick = function () { col = k; pj('ha-hl-col', k); mark(); };
      dots.push(b); row.appendChild(b);
    });
    bar.appendChild(tipEl); bar.appendChild(row);
    document.body.appendChild(bar); document.body.appendChild(fab);
    mark();
  }
  function mark() {
    dots.forEach(function (b, k) { b.style.outline = k === col ? '3px solid var(--ds-ink,#1b2430)' : 'none'; b.style.outlineOffset = '2px'; b.setAttribute('aria-pressed', k === col); });
    if (fab) {
      fab.style.background = pen ? COL[col][1] : 'var(--surface,#fff)';
      fab.style.color = pen ? '#1b2430' : 'var(--ds-ink,#1b2430)';
      var ink = fab.querySelector('.ha-hl-ink'); if (ink) ink.setAttribute('stroke', COL[col][1]);
      fab.setAttribute('aria-pressed', pen);
      fab.title = pen ? 'Highlighter on: tap here to stop' : 'Highlighter';
    }
  }
  function setPen(on) {
    pen = !!on; M = null; T = null;
    DOCS = DOCS.filter(alive);
    DOCS.forEach(function (D) { D.doc.documentElement.classList.toggle('ha-pen', pen); unpreview(D); });
    if (bar) {
      bar.style.display = pen ? 'flex' : 'none';
      var n = +(gj('ha-hl-tips') || 0);
      tipEl.style.display = pen && n < 4 ? 'block' : 'none';
      if (pen && n < 4) pj('ha-hl-tips', n + 1);
    }
    mark();
  }
  function showFab(on) {
    if (!fab) return;
    fab.style.display = on ? 'flex' : 'none';
    if (!on && pen) setPen(false);
    if (on && !gj('ha-hl-new')) {
      pj('ha-hl-new', 1);
      var b = el('div', 'position:fixed;right:76px;bottom:94px;z-index:2147483600;background:#1b2430;color:#fff;border-radius:12px;padding:8px 12px;font:13.5px/1.35 system-ui,-apple-system,Segoe UI,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.25);max-width:220px', 'New: highlight while you read. Tap the pen.');
      b.className = 'ha-hl-ui'; document.body.appendChild(b);
      setTimeout(function () { b.remove(); }, 9000);
    }
  }

  /* ---------- sync with the member's profile ---------- */
  var busy = false, pend = 0;
  function later(f, ms) { clearTimeout(pend); pend = setTimeout(f, ms); }
  function sync(keep) {
    if (busy || !cfg.url || !cfg.anonKey || !S.uid) return;
    var s = session();
    if (!s || s.uid !== S.uid || (s.exp && s.exp * 1000 < now() + 30e3)) return;
    if (navigator.onLine === false) return;
    var up = [], sent = {};
    for (var id in S.d) {
      if (up.length >= 400) break;
      var r = S.r[id];
      if (!r) { delete S.d[id]; continue; }
      up.push(r.z ? { i: id, z: true } : { i: r.i, g: r.g, s: r.s, x: r.x || '', o: r.o, q: r.q, c: r.c });
      sent[id] = S.d[id];
    }
    busy = true;
    fetch(cfg.url + '/rest/v1/rpc/hl_sync', {
      method: 'POST', keepalive: !!keep && JSON.stringify(up).length < 60000,
      headers: { apikey: cfg.anonKey, Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_up: up, p_since: S.since })
    }).then(function (res) { return res.ok ? res.json() : Promise.reject(res.status); }).then(function (out) {
      if (s.uid !== S.uid) return;
      for (var id in sent) if (S.d[id] === sent[id]) { delete S.d[id]; if (S.r[id] && S.r[id].z) delete S.r[id]; }
      var rows = (out && out.rows) || [], any = false;
      rows.forEach(function (w) {
        if (!w || !w.i || S.d[w.i]) return;
        if (w.z) { if (S.r[w.i]) { delete S.r[w.i]; any = true; } return; }
        var o = S.r[w.i];
        if (!o || o.q !== w.q || o.c !== w.c || o.s !== w.s || o.o !== w.o) any = true;
        S.r[w.i] = { i: w.i, g: w.g || '', s: w.s, x: w.x || '', o: +w.o || 0, q: w.q, c: +w.c || 0, t: o ? o.t : now() };
      });
      if (out && out.until) S.since = out.until;
      save();
      if (any) { index(); allApply(); }
      busy = false;
      if ((out && out.more) || Object.keys(S.d).length) later(sync, 1200);
    }).catch(function () { busy = false; });
  }

  /* ---------- start ---------- */
  function watchFrames() {
    var fs = document.getElementsByTagName('iframe');
    for (var i = 0; i < fs.length; i++) {
      var f = fs[i];
      if (f.__haHL) continue; f.__haHL = 1;
      if (/report\.html/.test(f.getAttribute('src') || '')) continue;
      (function (f) {
        var go = function () { try { if (f.contentWindow && f.contentDocument) attach(f.contentWindow); } catch (e) {} };
        f.addEventListener('load', go);
        try { if (f.contentDocument && f.contentDocument.readyState === 'complete') go(); } catch (e) {}
      })(f);
    }
  }
  function tick() {
    var s = session(), uid = s ? s.uid : null;
    if (uid !== S.uid) { load(uid); allApply(); if (uid) sync(); }
    watchFrames();
    var inApp = !!uid && !document.querySelector('.en-card') && !document.querySelector('.hxs-q');
    showFab(inApp);
  }
  function start() {
    if (!document.body) return setTimeout(start, 200);
    build();
    attach(window);
    tick();
    setInterval(tick, 1500);
    setInterval(function () { if (!document.hidden) sync(); }, 90e3);
    addEventListener('online', function () { sync(); });
    document.addEventListener('visibilitychange', function () { if (document.hidden && Object.keys(S.d).length) sync(true); else if (!document.hidden) sync(); });
    addEventListener('storage', function (e) { if (e.key && e.key === S.key) { load(S.uid); allApply(); } });
  }
  window.__haHighlight = { attach: attach, sync: sync, count: function () { return COUNT; } };
  start();
})();
