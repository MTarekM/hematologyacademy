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
      .then(function (r) { if (!r.ok) throw new Error('key'); return r.json(); })
      .then(function (j) {
        var v = j && (j.key || j.contentKey || j.content_key);
        if (!v) throw new Error('key');
        return crypto.subtle.importKey('raw', b64(String(v)), 'AES-GCM', false, ['decrypt']);
      });
  }
  /* Packs are content-addressed, so a cached copy can never be the wrong bytes. */
  function loadPack(ck, p) {
    return fetch(p.n, { cache: 'force-cache' }).then(function (r) {
      if (!r.ok) throw new Error('pack ' + r.status);
      return r.arrayBuffer();
    }).then(function (buf) {
      return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(p.iv) }, ck, buf);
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
      if (!packs.length) throw new Error('nopacks');
      return Promise.all(packs.map(function (p) { return loadPack(ck, p); })).then(function (objs) {
        var sets = {}, list = null;
        objs.forEach(function (o) {
          var s = o['data/essays'] || {};
          Object.keys(s).forEach(function (k) { sets[k] = s[k]; });
          if (o['data/essaysIndex']) list = o['data/essaysIndex'];
        });
        DATA = { sets: sets, index: list || {} };
        return DATA;
      });
    }).catch(function (e) { LOADING = null; throw e; });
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
        + esc(r.cite) + (r.claim ? ' &mdash; ' + esc(r.claim) : '') + '</li>';
    }).join('') + '</ol>';
  }
  function question(q, kind) {
    var out = '<article style="margin:0 0 22px;padding:14px 16px;border:1px solid ' + V.line + ';border-radius:10px;background:' + V.surface + '">';
    out += '<h4 style="margin:0 0 8px;font:600 15px/1.35 inherit">' + (kind === 'long' ? 'Long essay' : 'Short essay') + ' ' + q.n
      + '<span style="float:right;font:500 12px/1.6 inherit;color:' + V.teal + '">' + (q.marks ? q.marks + ' marks' : '')
      + (q.minutes ? ' &middot; ' + q.minutes + ' min' : '') + '</span></h4>';
    if (q.stem) out += '<p style="margin:8px 0">' + esc(q.stem) + '</p>';
    out += '<p style="margin:8px 0;font-weight:600">' + esc(q.ask) + '</p>';
    if (q.model) {
      out += block('Model answer', '<div style="margin:4px 0 0">' + String(q.model).split(/\n\n+/).map(function (p) {
        return '<p style="margin:6px 0">' + esc(p) + '</p>';
      }).join('') + '</div>');
    }
    if (q.must) out += block('Mark scheme &mdash; a good answer must contain', list(q.must));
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
    p.innerHTML = message('Loading essay questions&hellip;');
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
    b.style.cssText = 'font:600 13px/1.2 inherit;color:#b3141f;background:#fff;border:1px solid #b3141f'
      + ';border-radius:999px;padding:5px 11px;cursor:pointer;margin-left:8px;display:inline-block;white-space:nowrap';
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

  function lecList() {
    try {
      var L = (window.__D && window.__D['data/lectures'] && window.__D['data/lectures'].LECTURES) || [];
      return Array.isArray(L) ? L : [];
    } catch (e) { return []; }
  }
  function norm(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function lecKey(t) {
    var L = lecList(), i, x = norm(t);
    if (!x) return null;
    for (i = 0; i < L.length; i++) if (norm(L[i].title) === x) return L[i].key;
    for (i = 0; i < L.length; i++) {
      var tt = norm(L[i].title);
      if (tt && tt.length > 6 && (x.indexOf(tt) === 0 || tt.indexOf(x) === 0)) return L[i].key;
    }
    return null;
  }
  function currentKey() {
    var hs = document.querySelectorAll('h1,h2,h3,[role=heading]');
    for (var i = 0; i < hs.length; i++) {
      var k = lecKey(hs[i].textContent);
      if (k) return { key: k, el: hs[i] };
    }
    return null;
  }
  var WARNED = {};
  function warnOnce(k, msg) {
    if (WARNED[k]) return;
    WARNED[k] = 1;
    try { console.warn('[ha-essays] ' + msg); } catch (e) {}
  }
  window.__haEssaysPanelDiag = function () {
    try { return diag(); } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
  };
  function diag() {
    var hs = document.querySelectorAll('h1,h2,h3,[role=heading]');
    var heads = [];
    for (var i = 0; i < hs.length && i < 25; i++) heads.push(norm(hs[i].textContent).slice(0, 90));
    var L = lecList();
    return {
      ok: true,
      hasD: !!(window.__D && window.__D['data/lectures']),
      lectures: L.length,
      headings: heads,
      matched: currentKey() ? currentKey().key : null,
      tabRow: !!tabRow(),
      buttons: document.querySelectorAll('[data-ha-essay]').length,
      loaded: !!DATA,
      open: OPEN
    };
  }

  function anchorFor(el) {
    /* The lecture body is the highest ancestor of the title that does not contain the whole app. */
    var node = el, best = el;
    while (node && node.parentElement && node.parentElement.id !== 'root' && node.parentElement.tagName !== 'BODY') {
      node = node.parentElement;
      best = node;
    }
    return best;
  }

  /* The tab row: leaf labels "Lecture" and "Quick facts", shared parent. This is the
     node the previous injector used, and it is stable across re-renders. */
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

  function tick() {
    try {
      /* lecture pages: the title is an h2 */
      if (!document.querySelector('[data-ha-essay]')) {
        var row = tabRow();
        if (!row) warnOnce('row', 'no tab row found yet (no Lecture / Quick facts labels on this view)');
        if (!row && !lecList().length) warnOnce('data', 'window.__D["data/lectures"].LECTURES is empty or not loaded');
        if (row && !currentKey()) warnOnce('gate', 'tab row found but no heading matched a lecture title (the gate)');
        if (row && !row.querySelector('[data-ha-essay]')) {
          var b = document.createElement('button');
          b.type = 'button';
          b.textContent = 'Essay questions';
          b.setAttribute('data-ha-essay', '1');
          b.setAttribute('title', 'Short and long essay questions for this lecture');
          b.style.cssText = 'font:600 13px/1.2 inherit;color:#b3141f;background:#fff;border:1px solid #b3141f'
            + ';border-radius:999px;padding:5px 11px;cursor:pointer;margin-left:8px;display:inline-block;white-space:nowrap';
          b.addEventListener('click', function (ev) {
            ev.preventDefault();
            var c = currentKey();
            if (!c) { b.textContent = 'Essay questions (open a lecture)'; return; }
            if (OPEN && CURRENT === c.key) { close(); b.textContent = 'Essay questions'; return; }
            mount(anchorFor(c.el || document.body), c.key);
            OPEN = true; CURRENT = c.key;
            b.textContent = 'Hide essay questions';
            if (PANEL && PANEL.scrollIntoView) { try { PANEL.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (e) {} }
          });
          row.appendChild(b);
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
    } catch (e) {}
  }

  function start() {
    tick();
    new MutationObserver(tick).observe(document.body, { childList: true, subtree: true });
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
