/* ha-essays v1 - essay question layer for Hematology Academy
   Adds: an Essay questions button on every lecture page, an ASH-SAP essay
   button on the Lectures and Guidelines hub, and an Essay questions button on
   Conference Updates. Content is served encrypted and decrypted in the page
   with the same content key the app uses, so nothing is readable without a
   signed-in session. */
(function () {
  if (window.__HAESSAYS) return;
  window.__HAESSAYS = 1;

  var BIN = 'essays-1b5376ee729e6b1d.bin';
  var IV = 'nvRgKthIASCYcetn';
  var ACCENT = '#b3141f';
  var DATA = null;
  var PENDING = null;

  function b64(s) {
    var b = atob(s), u = new Uint8Array(b.length);
    for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    return u;
  }

  function sessionKey() {
    var admin = window.ACADEMY_ADMIN || {};
    var raw = null;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { raw = localStorage.getItem(k); break; }
      }
    } catch (e) {}
    if (!admin.url || !raw) return Promise.reject(new Error('no session'));
    var tok;
    try { tok = JSON.parse(raw).access_token; } catch (e) { return Promise.reject(e); }
    if (!tok) return Promise.reject(new Error('no token'));
    return fetch(admin.url + '/functions/v1/content-key', {
      headers: { Authorization: 'Bearer ' + tok, apikey: admin.anonKey }
    }).then(function (r) {
      if (!r.ok) throw new Error('key ' + r.status);
      return r.json();
    }).then(function (j) {
      var k = j && (j.key || j.contentKey || j.content_key);
      if (!k) throw new Error('no key');
      return crypto.subtle.importKey('raw', b64(String(k)), 'AES-GCM', false, ['decrypt']);
    });
  }

  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (PENDING) return PENDING;
    PENDING = sessionKey().then(function (k) {
      return fetch(BIN, { cache: 'force-cache' }).then(function (r) {
        if (!r.ok) throw new Error('bin ' + r.status);
        return r.arrayBuffer();
      }).then(function (buf) {
        return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(IV) }, k, buf);
      });
    }).then(function (plain) {
      var stream = new Blob([plain]).stream().pipeThrough(new DecompressionStream('gzip'));
      return new Response(stream).text();
    }).then(function (txt) {
      DATA = JSON.parse(txt);
      return DATA;
    }).catch(function (e) {
      PENDING = null;
      throw e;
    });
    return PENDING;
  }

  /* ---------- styling ---------- */
  var css = ''
    + '.ha-ess-btn{font:inherit;font-size:13px;padding:5px 11px;border-radius:999px;border:1px solid ' + ACCENT + ';background:#fff;color:' + ACCENT + ';cursor:pointer}'
    + '.ha-ess-btn:hover{background:#fdf1f2}'
    + '.ha-ess-veil{position:fixed;inset:0;background:rgba(20,10,12,.45);z-index:2147483000;display:flex;justify-content:center;align-items:flex-start;overflow:auto;padding:24px 12px 60px}'
    + '.ha-ess-sheet{background:#fff;max-width:860px;width:100%;border-radius:14px;box-shadow:0 18px 50px rgba(0,0,0,.28);font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1c1c1e}'
    + '.ha-ess-head{display:flex;gap:10px;align-items:flex-start;justify-content:space-between;padding:16px 18px 10px;border-bottom:1px solid #eee;position:sticky;top:0;background:#fff;border-radius:14px 14px 0 0}'
    + '.ha-ess-head h3{margin:0;font-size:17px;line-height:1.3}'
    + '.ha-ess-sub{font-size:12.5px;color:#6b6b70;margin-top:3px}'
    + '.ha-ess-x{border:0;background:#f2f2f4;border-radius:8px;width:30px;height:30px;font-size:16px;cursor:pointer;line-height:1}'
    + '.ha-ess-body{padding:14px 18px 22px}'
    + '.ha-ess-tabs{display:flex;gap:8px;margin:0 0 12px;flex-wrap:wrap}'
    + '.ha-ess-tab{font:inherit;font-size:13px;padding:5px 12px;border-radius:999px;border:1px solid #d6d6db;background:#fff;cursor:pointer}'
    + '.ha-ess-tab[aria-pressed=true]{border-color:' + ACCENT + ';color:' + ACCENT + ';font-weight:600}'
    + '.ha-q{border:1px solid #e6e6ea;border-radius:11px;padding:14px 15px;margin:0 0 14px}'
    + '.ha-q h4{margin:0 0 6px;font-size:14px;color:' + ACCENT + ';letter-spacing:.02em}'
    + '.ha-q .ha-meta{font-size:12px;color:#6b6b70;margin-left:8px;font-weight:400}'
    + '.ha-q p{margin:0 0 9px}'
    + '.ha-q .ha-stem{background:#faf7f7;border-left:3px solid ' + ACCENT + ';padding:9px 11px;border-radius:0 8px 8px 0}'
    + '.ha-q .ha-ask{font-weight:600}'
    + '.ha-q details{margin-top:9px}'
    + '.ha-q summary{cursor:pointer;font-size:13px;color:' + ACCENT + ';font-weight:600}'
    + '.ha-q ul{margin:7px 0 0;padding-left:19px}'
    + '.ha-q li{margin:0 0 4px}'
    + '.ha-q .ha-lab{font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:#8a8a90;margin:11px 0 2px}'
    + '.ha-empty{color:#6b6b70;font-size:14px;padding:6px 0 2px}'
    + '.ha-list{list-style:none;margin:0;padding:0}'
    + '.ha-list li{border-bottom:1px solid #f0f0f2;padding:8px 0;display:flex;gap:10px;justify-content:space-between;align-items:baseline}'
    + '.ha-list button{font:inherit;font-size:13.5px;border:0;background:none;color:#1c1c1e;text-align:left;cursor:pointer;padding:0}'
    + '.ha-list button:hover{color:' + ACCENT + ';text-decoration:underline}'
    + '.ha-count{font-size:12px;color:#8a8a90;white-space:nowrap}';

  function style() {
    if (document.getElementById('ha-ess-css')) return;
    var s = document.createElement('style');
    s.id = 'ha-ess-css';
    s.textContent = css;
    document.head.appendChild(s);
  }

  /* ---------- panel ---------- */
  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }

  function itemHTML(q, kind) {
    var marks = q.marks ? q.marks + ' marks' : '';
    var mins = q.minutes ? ' · ' + q.minutes + ' min' : '';
    var out = '<div class="ha-q"><h4>' + (kind === 'long' ? 'Long essay' : 'Short essay') + ' ' + q.n
      + '<span class="ha-meta">' + marks + mins + '</span></h4>';
    if (q.stem) out += '<p class="ha-stem">' + esc(q.stem) + '</p>';
    out += '<p class="ha-ask">' + esc(q.ask) + '</p>';
    out += '<details><summary>Mark scheme</summary>';
    if (q.plan && q.plan.length) {
      out += '<div class="ha-lab">Plan</div><ul>' + q.plan.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>';
    }
    if (q.must && q.must.length) {
      out += '<div class="ha-lab">A good answer must contain</div><ul>' + q.must.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>';
    }
    if (q.credit && q.credit.length) {
      out += '<div class="ha-lab">Credit for</div><ul>' + q.credit.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>';
    }
    if (q.avoid && q.avoid.length) {
      out += '<div class="ha-lab">Lose marks for</div><ul>' + q.avoid.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>';
    }
    if (q.source) out += '<div class="ha-lab">Source</div><p style="font-size:12.5px;color:#6b6b70">' + esc(q.source) + '</p>';
    out += '</details></div>';
    return out;
  }

  function setHTML(q, kind) {
    var set = DATA && DATA['data/essays'] ? DATA['data/essays'][q.key] : null;
    if (!set) {
      return '<p class="ha-empty">Essay questions for this ' + (kind === 'sap' ? 'chapter' : kind === 'conference' ? 'session' : 'lecture')
        + ' are not written yet. The bank is being built one item at a time; this page will fill in when its set lands.</p>';
    }
    var shortN = (set.short || []).length, longN = (set.long || []).length;
    var out = '<div class="ha-ess-sub" style="margin:-4px 0 10px">' + shortN + ' short essay' + (shortN === 1 ? '' : 's')
      + ' and ' + longN + ' long essay' + (longN === 1 ? '' : 's') + '. Answers open under each question.</div>';
    if (shortN) {
      out += '<div class="ha-lab" style="margin-top:2px">Short essays</div>';
      out += set.short.map(function (x) { return itemHTML(x, 'short'); }).join('');
    }
    if (longN) {
      out += '<div class="ha-lab" style="margin-top:6px">Long essays</div>';
      out += set.long.map(function (x) { return itemHTML(x, 'long'); }).join('');
    }
    return out;
  }

  function listHTML(rows, kind) {
    if (!rows.length) return '<p class="ha-empty">No index entries.</p>';
    var written = {};
    var sets = (DATA && DATA['data/essays']) || {};
    Object.keys(sets).forEach(function (k) { written[k] = (sets[k].short || []).length + (sets[k].long || []).length; });
    return '<ul class="ha-list">' + rows.map(function (r) {
      var n = written[r.key] || 0;
      return '<li><button data-esskey="' + esc(r.key) + '" data-kind="' + kind + '">' + esc(r.title) + '</button>'
        + '<span class="ha-count">' + (n ? n + ' written' : (r.items ? r.items + ' items' : '')) + '</span></li>';
    }).join('') + '</ul>';
  }

  var veil = null;
  function close() {
    if (veil && veil.parentNode) veil.parentNode.removeChild(veil);
    veil = null;
  }

  function open(title, sub, bodyHTML, onBody) {
    style();
    close();
    veil = document.createElement('div');
    veil.className = 'ha-ess-veil';
    veil.innerHTML = '<div class="ha-ess-sheet" role="dialog" aria-modal="true">'
      + '<div class="ha-ess-head"><div><h3>' + esc(title) + '</h3><div class="ha-ess-sub">' + esc(sub) + '</div></div>'
      + '<button class="ha-ess-x" aria-label="Close">×</button></div>'
      + '<div class="ha-ess-body">' + bodyHTML + '</div></div>';
    veil.addEventListener('click', function (e) {
      if (e.target === veil || e.target.className === 'ha-ess-x') close();
    });
    document.body.appendChild(veil);
    if (onBody) onBody(veil.querySelector('.ha-ess-body'));
    return veil;
  }

  function openSet(key, kind, title) {
    var label = kind === 'sap' ? 'ASH-SAP chapter' : kind === 'conference' ? 'Conference update' : 'Lecture';
    open(title || key, label + ' · short and long essay questions', '<p class="ha-empty">Loading…</p>', function (body) {
      load().then(function () {
        body.innerHTML = setHTML({ key: key }, kind)
          + '<div style="margin-top:16px"><button class="ha-ess-btn" id="ha-ess-back">← Back to the list</button></div>';
        var back = body.querySelector('#ha-ess-back');
        if (back) back.onclick = function () { openIndex(kind); };
      }).catch(function (e) {
        body.innerHTML = '<p class="ha-empty">The essay bank could not be opened just now. Sign in again and retry.</p>';
      });
    });
  }

  function openIndex(kind) {
    var idx = (DATA && DATA['data/essaysIndex']) || {};
    if (kind === 'sap') {
      var rows = (idx.sap || []).map(function (r) {
        return { key: r.key, title: (r.ed === '9' ? 'SAP 9 · ch ' : 'SAP 8 · ch ') + r.n + ' · ' + r.title, items: r.items };
      });
      open('ASH-SAP essay questions', 'Every ASH-SAP chapter we carry, 9th and 8th edition', listHTML(rows, 'sap'), wireList);
    } else {
      var rows2 = (idx.conference || []).map(function (r) {
        return { key: r.key, title: r.title, items: r.items };
      });
      open('Conference update essays', 'ASH 2024, 2025 and 2026 sessions', listHTML(rows2, 'conference'), wireList);
    }
  }

  function wireList(body) {
    body.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('button[data-esskey]') : null;
      if (!b) return;
      var key = b.getAttribute('data-esskey'), kind = b.getAttribute('data-kind');
      openSet(key, kind, b.textContent);
    });
  }

  function openFor(kind) {
    open(kind === 'sap' ? 'ASH-SAP essay questions' : 'Conference update essays',
      'Loading…', '<p class="ha-empty">Loading…</p>', function (body) {
        load().then(function () { openIndex(kind); }).catch(function () {
          body.innerHTML = '<p class="ha-empty">The essay bank could not be opened just now. Sign in again and retry.</p>';
        });
      });
  }

  /* ---------- entry points ---------- */
  function lectureKeyFromTitle(t) {
    try {
      var L = window.__D['data/lectures'].LECTURES;
      for (var i = 0; i < L.length; i++) if (L[i].title === t) return L[i].key;
    } catch (e) {}
    return null;
  }

  function addLectureButton() {
    var btn = document.querySelector('button[data-ha-essay]');
    if (btn) return;
    var lecture = null, all = document.querySelectorAll('button.qb-toggle');
    for (var i = 0; i < all.length; i++) {
      if (all[i].textContent.trim() === 'Lecture') { lecture = all[i]; break; }
    }
    if (!lecture) return;
    var row = lecture.parentElement;
    if (!row || row.querySelector('button[data-ha-essay]')) return;
    var title = null, key = null;
    var hs = document.querySelectorAll('h1,h2,h3,[role=heading]');
    for (var j = 0; j < hs.length; j++) {
      var t = hs[j].textContent.trim();
      var kk = lectureKeyFromTitle(t);
      if (kk) { title = t; key = kk; break; }
    }
    if (!key) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'qb-toggle';
    b.setAttribute('data-ha-essay', '1');
    b.setAttribute('aria-pressed', 'false');
    b.textContent = 'Essay questions';
    b.onclick = function () { openSet(key, 'lecture', title); };
    row.appendChild(b);
  }

  function addSapButton() {
    if (document.querySelector('button[data-ha-sap]')) return;
    var chip = null, all = document.querySelectorAll('button');
    for (var i = 0; i < all.length; i++) {
      if (all[i].textContent.trim() === 'Adult haematology' && all[i].className.indexOf('qb-toggle') >= 0) { chip = all[i]; break; }
    }
    if (!chip) return;
    var row = chip.parentElement;
    if (!row) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'ha-ess-btn';
    b.setAttribute('data-ha-sap', '1');
    b.textContent = 'ASH-SAP essay questions';
    b.style.marginLeft = 'auto';
    b.onclick = function () { openFor('sap'); };
    row.appendChild(b);
  }

  function addConfButton() {
    if (document.querySelector('button[data-ha-conf]')) return;
    var h2 = null, hs = document.querySelectorAll('h2');
    for (var i = 0; i < hs.length; i++) if (hs[i].textContent.trim() === 'Conference Updates') { h2 = hs[i]; break; }
    if (!h2) return;
    var host = h2.parentElement;
    if (!host || host.querySelector('button[data-ha-conf]')) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'ha-ess-btn';
    b.setAttribute('data-ha-conf', '1');
    b.textContent = 'Essay questions';
    b.style.marginLeft = '8px';
    b.onclick = function () { openFor('conference'); };
    host.appendChild(b);
  }

  function tick() {
    try {
      addLectureButton();
      addSapButton();
      addConfButton();
    } catch (e) {}
  }

  function start() {
    style();
    tick();
    var mo = new MutationObserver(function () { tick(); });
    mo.observe(document.body, { childList: true, subtree: true });
    setInterval(tick, 1500);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
