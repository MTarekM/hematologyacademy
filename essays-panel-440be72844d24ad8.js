/* ha-essays-panel v1 - essay questions rendered inside the app page, no second document.
   Loads the same encrypted pack the site serves, decrypts with the site's content key,
   and renders short and long essays for the lecture, ASH-SAP chapter or conference entry
   that is currently on screen. Styling uses the app's own CSS variables only. */
(function () {
  if (window.__haEssaysPanel) return;
  window.__haEssaysPanel = 1;
  try { window.__haEssaysPanelEntries = (window.__haEssaysPanelEntries || 0) + 1; } catch (e) {}

  var INDEX = 'essays-index.json';
  var DATA = null;          /* {sets, index} once loaded */
  var LOADING = null;
  var PANEL = null;         /* the panel element currently mounted */
  var OPEN = false;
  var CURRENT = null;       /* the key the panel was opened for */
  var PANELIDENT = null;    /* the lecture identity the panel was opened for */
  /* Load-step record, filled as load() runs and printed by the diagnostic card. */
  var DIAGLOG = { ckStatus: null, ckErr: null, keyLen: null, decrypt: null, index: null, loadError: null,
    dcsupport: null, gunzip: null, json: null, topkeys: null, sets: null, mapcount: null, plain: null, load2: null };
  var diagProbeStarted = false;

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
  function sessionSlot() {
    var slot = null, raw = null;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { slot = k; raw = localStorage.getItem(k); break; }
      }
    } catch (e) {}
    var sess = null;
    try { sess = raw ? JSON.parse(raw) : null; } catch (e) {}
    return { slot: slot, sess: sess };
  }
  /* The access token has a sixty-minute life. The panel used to fetch the key once and never
     again: no getSession, no refresh, no retry. A lecture opened after expiry showed no tab at
     all until something else re-ran the panel, and a first load that raced the session showed
     the same nothing. One refresh, one retry, and a re-load when the stored session changes. */
  /* z1090: the panel no longer renews the sign-in itself. Its own refresh_token grant ran on
     every failed load, and the tick re-ran load() every 1.5 s and on every page change, so a
     member whose key fetch failed renewed their sign-in every few seconds: thousands of auth
     writes an hour, which used up the database's disk budget and froze the app. It also
     rotated the token behind the app's client. Now it only picks up a newer token that the
     app's client has already stored. */
  function refreshSession(admin, slot, sess) {
    try {
      var now = sessionSlot();
      var t = now && now.sess && now.sess.access_token;
      if (t && sess && t !== sess.access_token) { DIAGLOG.refresh = 'newer stored token'; return Promise.resolve(t); }
    } catch (e) {}
    DIAGLOG.refresh = 'skipped (app renews the sign-in)';
    return Promise.resolve(null);
  }
  function refreshSessionOld(admin, slot, sess) {
    if (!admin || !admin.url || !sess || !sess.refresh_token) return Promise.resolve(null);
    return fetch(admin.url + '/auth/v1/token?grant_type=refresh_token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', apikey: admin.anonKey },
      body: JSON.stringify({ refresh_token: sess.refresh_token })
    }).then(function (r) {
      DIAGLOG.refresh = 'HTTP ' + r.status;
      return r.ok ? r.json() : null;
    }, function (e) {
      DIAGLOG.refresh = 'error ' + String((e && e.message) || e).slice(0, 60);
      return null;
    }).then(function (j) {
      if (!j || !j.access_token) return null;
      try {
        var merged = {};
        for (var k in sess) merged[k] = sess[k];
        merged.access_token = j.access_token;
        if (j.refresh_token) merged.refresh_token = j.refresh_token;
        if (j.expires_in) merged.expires_at = Math.floor(Date.now() / 1000) + Number(j.expires_in);
        if (slot) localStorage.setItem(slot, JSON.stringify(merged));
        DIAGLOG.refresh = 'ok';
      } catch (e) {}
      return j.access_token;
    });
  }
  function fetchKey(admin, tok) {
    return fetch(admin.url + '/functions/v1/content-key', { headers: { Authorization: 'Bearer ' + tok, apikey: admin.anonKey } })
      .then(function (r) {
        DIAGLOG.ckStatus = r.status;
        if (!r.ok) { var err = new Error('key'); err.status = r.status; throw err; }
        return r.json();
      }, function (e) {
        DIAGLOG.ckErr = String((e && e.message) || e).slice(0, 90);
        /* z1069: no network at all, so use the key this device kept from its last online open. */
        var off = window.__haOfflineKey ? window.__haOfflineKey() : Promise.resolve(null);
        return off.then(function (k) {
          if (!k) throw new Error('key');
          DIAGLOG.ckErr += ' (offline copy used)';
          return { key: k };
        }, function () { throw new Error('key'); });
      });
  }
  function key() {
    var admin = window.ACADEMY_ADMIN || {};
    var got = sessionSlot();
    if (!admin.url || !got.sess || !got.sess.access_token) return Promise.reject(new Error('nosession'));
    var tok = got.sess.access_token;
    var exp = Number(got.sess.expires_at || 0);
    var stale = exp && (exp - Math.floor(Date.now() / 1000) < 120);
    var first = stale ? refreshSession(admin, got.slot, got.sess).then(function (t) { return t || tok; }) : Promise.resolve(tok);
    return first.then(function (t0) {
      return fetchKey(admin, t0).catch(function (e) {
        if (!e || e.status !== 401) throw e;
        return refreshSession(admin, got.slot, got.sess).then(function (t1) {
          if (!t1) throw new Error('key');
          return fetchKey(admin, t1);
        });
      });
    }).then(function (j) {
      var v = j && (j.key || j.contentKey || j.content_key);
      if (!v) throw new Error('key');
      try { DIAGLOG.keyLen = b64(String(v)).length; } catch (e) {}
      return crypto.subtle.importKey('raw', b64(String(v)), 'AES-GCM', false, ['decrypt']);
    });
  }
  /* Pure-JS gzip/DEFLATE decoder, used only when the browser has no DecompressionStream.
     Header and trailer are parsed per RFC 1952; the stream is decoded per RFC 1951.
     The output buffer is sized from the gzip trailer, so the whole member is decoded. */
  var LEN_BASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
  var LEN_EXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  var DIST_BASE = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
  var DIST_EXTRA = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  var CLEN_ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];

  function inflateGzip(src) {
    if (!src || src.length < 18) throw new Error('gzip: too short');
    if (src[0] !== 0x1f || src[1] !== 0x8b) throw new Error('gzip: bad magic');
    if (src[2] !== 8) throw new Error('gzip: not deflate');
    var flg = src[3], p = 10;
    if (flg & 4) { if (p + 2 > src.length) throw new Error('gzip: truncated header'); var xlen = src[p] | (src[p + 1] << 8); p += 2 + xlen; }
    if (flg & 8) { while (p < src.length && src[p++] !== 0) {} }
    if (flg & 16) { while (p < src.length && src[p++] !== 0) {} }
    if (flg & 2) p += 2;
    if (p >= src.length) throw new Error('gzip: truncated header');
    var isize = (src[src.length - 4] | (src[src.length - 3] << 8) | (src[src.length - 2] << 16) | (src[src.length - 1] << 24)) >>> 0;
    var out = new Uint8Array(isize), op = 0;

    var pos = p, bitbuf = 0, bitcnt = 0;
    function getbits(n) {
      while (bitcnt < n) {
        if (pos >= src.length) throw new Error('gzip: unexpected end of data');
        bitbuf |= src[pos++] << bitcnt;
        bitcnt += 8;
      }
      var v = bitbuf & ((1 << n) - 1);
      bitbuf >>>= n;
      bitcnt -= n;
      return v;
    }
    function buildTree(lens, n) {
      var counts = new Uint16Array(16), offs = new Uint16Array(16), symbols = new Uint16Array(n), i;
      for (i = 0; i < n; i++) counts[lens[i]]++;
      counts[0] = 0;
      for (i = 1; i < 16; i++) offs[i] = offs[i - 1] + counts[i - 1];
      for (i = 0; i < n; i++) if (lens[i]) symbols[offs[lens[i]]++] = i;
      return { counts: counts, symbols: symbols };
    }
    function decodeSym(t) {
      var code = 0, first = 0, index = 0;
      for (var len = 1; len < 16; len++) {
        code |= getbits(1);
        var count = t.counts[len];
        if (code - first < count) return t.symbols[index + (code - first)];
        index += count;
        first = (first + count) << 1;
        code <<= 1;
      }
      throw new Error('gzip: bad huffman code');
    }
    function codes(lit, dist) {
      for (;;) {
        var sym = decodeSym(lit);
        if (sym < 256) {
          if (op >= isize) throw new Error('gzip: output overflow');
          out[op++] = sym;
        } else if (sym === 256) {
          return;
        } else {
          sym -= 257;
          if (sym >= 29) throw new Error('gzip: bad length symbol');
          var len = LEN_BASE[sym] + getbits(LEN_EXTRA[sym]);
          var dsym = decodeSym(dist);
          if (dsym >= 30) throw new Error('gzip: bad distance symbol');
          var d = DIST_BASE[dsym] + getbits(DIST_EXTRA[dsym]);
          var from = op - d;
          if (from < 0) throw new Error('gzip: distance before start');
          if (op + len > isize) throw new Error('gzip: output overflow');
          for (var i = 0; i < len; i++) out[op + i] = out[from + i];
          op += len;
        }
      }
    }

    var last = 0, guard = 0;
    while (!last) {
      if (++guard > 200000) throw new Error('gzip: block loop');
      last = getbits(1);
      var type = getbits(2);
      if (type === 0) {
        bitbuf = 0; bitcnt = 0;
        if (pos + 4 > src.length) throw new Error('gzip: truncated stored block');
        var slen = src[pos] | (src[pos + 1] << 8);
        pos += 4;
        if (pos + slen > src.length || op + slen > isize) throw new Error('gzip: stored block overrun');
        out.set(src.subarray(pos, pos + slen), op);
        op += slen;
        pos += slen;
      } else if (type === 1) {
        var fl = new Uint8Array(288), i2;
        for (i2 = 0; i2 < 144; i2++) fl[i2] = 8;
        for (i2 = 144; i2 < 256; i2++) fl[i2] = 9;
        for (i2 = 256; i2 < 280; i2++) fl[i2] = 7;
        for (i2 = 280; i2 < 288; i2++) fl[i2] = 8;
        var dl = new Uint8Array(30), j2;
        for (j2 = 0; j2 < 30; j2++) dl[j2] = 5;
        codes(buildTree(fl, 288), buildTree(dl, 30));
      } else if (type === 2) {
        var hlit = getbits(5) + 257, hdist = getbits(5) + 1, hclen = getbits(4) + 4, i3;
        var clens = new Uint8Array(19);
        for (i3 = 0; i3 < hclen; i3++) clens[CLEN_ORDER[i3]] = getbits(3);
        var clTree = buildTree(clens, 19);
        var all = new Uint8Array(hlit + hdist), idx = 0;
        while (idx < hlit + hdist) {
          var s2 = decodeSym(clTree);
          if (s2 < 16) all[idx++] = s2;
          else if (s2 === 16) {
            if (idx === 0) throw new Error('gzip: repeat with no previous length');
            var prev = all[idx - 1], r = 3 + getbits(2);
            while (r-- && idx < hlit + hdist) all[idx++] = prev;
          } else if (s2 === 17) {
            var r2 = 3 + getbits(3);
            while (r2-- && idx < hlit + hdist) all[idx++] = 0;
          } else {
            var r3 = 11 + getbits(7);
            while (r3-- && idx < hlit + hdist) all[idx++] = 0;
          }
        }
        codes(buildTree(all.subarray(0, hlit), hlit), buildTree(all.subarray(hlit), hdist));
      } else {
        throw new Error('gzip: bad block type');
      }
    }
    if (op !== isize) throw new Error('gzip: length mismatch, got ' + op + ' expected ' + isize);
    return out;
  }

  function utf8ToString(bytes) {
    if (typeof TextDecoder === 'function') { try { return new TextDecoder('utf-8').decode(bytes); } catch (e) {} }
    var out = '', i = 0, n = bytes.length;
    while (i < n) {
      var c = bytes[i++];
      if (c < 0x80) out += String.fromCharCode(c);
      else if (c < 0xE0) out += String.fromCharCode(((c & 0x1F) << 6) | (bytes[i++] & 0x3F));
      else if (c < 0xF0) out += String.fromCharCode(((c & 0x0F) << 12) | ((bytes[i++] & 0x3F) << 6) | (bytes[i++] & 0x3F));
      else {
        var cp = ((c & 0x07) << 18) | ((bytes[i++] & 0x3F) << 12) | ((bytes[i++] & 0x3F) << 6) | (bytes[i++] & 0x3F);
        cp -= 0x10000;
        out += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF));
      }
    }
    return out;
  }

  /* DecompressionStream where the browser has it; the built-in decoder where it does not.
     If both fail the error propagates, load() records it, and the panel stays silent. */
  function gunzipText(plain) {
    var bytes = new Uint8Array(plain);
    function fallback() {
      try {
        var t = utf8ToString(inflateGzip(bytes));
        DIAGLOG.gunzip = 'fallback ok, ' + bytes.length + ' in, ' + t.length + ' chars out';
        return t;
      } catch (e) {
        DIAGLOG.gunzip = 'fallback failed: ' + ((e && e.name) || 'Error') + ': ' + String((e && e.message) || e);
        throw e;
      }
    }
    if (typeof DecompressionStream === 'function') {
      try {
        return new Response(new Blob([plain]).stream().pipeThrough(new DecompressionStream('gzip'))).text()
          .then(function (t) { DIAGLOG.gunzip = 'DecompressionStream ok'; return t; },
            function (e) {
              DIAGLOG.gunzip = 'DecompressionStream failed (' + ((e && e.name) || 'Error') + '), fallback used';
              return fallback();
            });
      } catch (e) {
        DIAGLOG.gunzip = 'DecompressionStream threw (' + ((e && e.name) || 'Error') + '), fallback used';
        return Promise.resolve().then(fallback);
      }
    }
    return Promise.resolve().then(fallback);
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
      return gunzipText(plain);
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
  var FAILS = 0, NEXT_TRY = 0, LAST_TRY = 0;
  function load(force) {
    if (DATA) return Promise.resolve(DATA);
    if (LOADING) return LOADING;
    var nowMs = Date.now();
    if (nowMs < NEXT_TRY && !(force && nowMs - LAST_TRY > 10000)) return Promise.reject(new Error('backoff'));
    LAST_TRY = nowMs;
    LOADING = Promise.all([key(), loadIndex()]).then(function (out) {
      var ck = out[0], idx = out[1], packs = (idx && idx.packs) || [];
      DIAGLOG.index = packs.length + ' packs, first=' + (packs[0] && packs[0].n ? packs[0].n : 'none');
      if (!packs.length) throw new Error('nopacks');
      return Promise.all(packs.map(function (p) { return loadPack(ck, p); })).then(function (objs) {
        var sets = {}, list = null, map = null, fills = [];
        objs.forEach(function (o) {
          /* z1068: a data/fillOnly pack only fills gaps after every other pack */
          if (o && o['data/fillOnly']) { fills.push(o); return; }
          var s = o['data/essays'] || {};
          Object.keys(s).forEach(function (k) { sets[k] = s[k]; });
          /* Index and map merge by key, exactly as the sets do. A later pack wins per key;
             a key it does not carry keeps the earlier pack's entry instead of vanishing.
             Replacing the map wholesale let a pack with a stale map take another writer's
             lectures off the site, which is the fault this fixes. */
          if (o['data/essaysIndex']) {
            var ix = o['data/essaysIndex'];
            list = list || {};
            Object.keys(ix).forEach(function (k) { list[k] = ix[k]; });
          }
          if (o['data/essaysMap']) {
            var mm = o['data/essaysMap'];
            map = map || {};
            Object.keys(mm).forEach(function (k) { map[k] = mm[k]; });
          }
        });
        fills.forEach(function (o) {
          var have = {}, k, cn = panelCanon;
          for (k in sets) if (Object.prototype.hasOwnProperty.call(sets, k)) have[cn(k)] = 1;
          var s = o['data/essays'] || {};
          Object.keys(s).forEach(function (k) { if (!have[cn(k)]) { sets[k] = s[k]; have[cn(k)] = 1; } });
        });
        /* z1074: sets the essays tab builds on the device (ASH papers no pack covers) fill gaps here too */
        var more = typeof window.__haEssaysEndLoad === 'function'
          ? window.__haEssaysEndLoad().catch(function () { return null; }) : Promise.resolve(null);
        return more.then(function (E) {
          try {
            if (E && E.sets) {
              var have2 = {}, k2, cn2 = panelCanon;
              for (k2 in sets) if (Object.prototype.hasOwnProperty.call(sets, k2)) have2[cn2(k2)] = 1;
              for (k2 in E.sets) if (Object.prototype.hasOwnProperty.call(E.sets, k2) && !have2[cn2(k2)]) { sets[k2] = E.sets[k2]; have2[cn2(k2)] = 1; }
            }
          } catch (e) {}
          DATA = { sets: sets, index: list || {}, map: map || {} };
          FAILS = 0; NEXT_TRY = 0;
          LOADING = null;
          return DATA;
        });
      });
    }).catch(function (e) {
      DIAGLOG.loadError = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 140);
      FAILS++; NEXT_TRY = Date.now() + Math.min(900000, 30000 * Math.pow(2, Math.min(FAILS - 1, 5)));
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
        + esc((typeof r === 'string') ? r : (r.cite || r.label || '')) + (r.claim ? ': ' + esc(r.claim) : '') + '</li>';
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
    /* z1074: the lecture first, where one is written for this chapter or paper */
    var lh = '';
    try { lh = typeof window.__haLectureHTML === 'function' ? window.__haLectureHTML(set.lectureKey || set.setKey || set.key || '') : ''; } catch (e) { lh = ''; }
    if (lh) h += '<details open style="margin:0 0 16px"><summary style="cursor:pointer;font:600 16px/1.4 inherit;margin:0 0 10px">Lecture</summary>' + lh + '</details>'
      + '<div style="font:600 16px/1.4 inherit;margin:0 0 10px">Essay questions</div>';
    if (sN) h += (set.short || []).map(function (q) { return question(q, 'short'); }).join('');
    if (lN) h += (set.long || []).map(function (q) { return question(q, 'long'); }).join('');
    return h;
  }
  var SURFACE = 'lecture';
  function emptyLine() {
    return SURFACE === 'abstract'
      ? 'The essay set for this topic is being written. The questions arrive with the next packs.'
      : 'The essay set for this lecture is being written. The tab stays here for every lecture, and the questions arrive with the next packs.';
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

  /* ASH-SAP has no single index set: the pack holds one set per chapter. The list is
     built from the pack, never hard-coded, and is silent when the pack holds none. */
  function sapChapters(D) {
    var out = [];
    for (var k in (D && D.sets ? D.sets : {})) {
      if (/^sap\d+-\d+$/.test(k)) out.push(k);
    }
    out.sort(function (a, b) {
      var pa = a.split('-'), pb = b.split('-');
      var ea = parseInt(pa[0].slice(3), 10), eb = parseInt(pb[0].slice(3), 10);
      if (ea !== eb) return ea - eb;
      return parseInt(pa[1], 10) - parseInt(pb[1], 10);
    });
    return out;
  }
  function renderSapIndex(D) {
    var ch = sapChapters(D);
    if (!ch.length) return message('No ASH-SAP chapter sets are in the bank yet. The bank is built one chapter at a time.');
    var h = '<div style="font:600 11px/1.4 inherit;letter-spacing:.08em;text-transform:uppercase;color:' + V.teal + '">ASH-SAP</div>';
    h += '<h3 style="margin:2px 0 10px;font:600 20px/1.3 inherit">Essay questions by chapter</h3>';
    h += '<div data-ha-sap-list="1" style="display:flex;flex-wrap:wrap;gap:8px">';
    h += ch.map(function (k) {
      var m = k.match(/^sap(\d+)-(\d+)$/);
      var label = 'Edition ' + m[1] + ' · chapter ' + m[2];
      return '<button type="button" data-ha-sap-open="' + esc(k) + '" style="font:600 13px/1 inherit;color:' + V.teal
        + ';background:' + V.surface + ';border:1px solid ' + V.line + ';border-radius:999px;padding:8px 14px;cursor:pointer">'
        + esc(label) + '</button>';
    }).join('');
    return h + '</div>';
  }

  var ANCHOREL = null;
  function mount(anchor, key) {
    ANCHOREL = anchor || null;
    SURFACE = (anchor && anchor.className && String(anchor.className).indexOf('cf-card') >= 0) ? 'abstract' : 'lecture';
    /* One panel at a time. Opening a second set - a different card, or a different lecture -
       must replace the first, not stack under it. */
    try {
      var olds = document.querySelectorAll('[data-ha-essay-panel]'), oi;
      for (oi = 0; oi < olds.length; oi++) { if (olds[oi].parentNode) olds[oi].parentNode.removeChild(olds[oi]); }
    } catch (e) {}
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
    load(true).then(function (D) {
      if (key === 'index-sap') {
        p.innerHTML = renderSapIndex(D);
        var opens = p.querySelectorAll('[data-ha-sap-open]');
        for (var oi = 0; oi < opens.length; oi++) {
          (function (btn) {
            btn.addEventListener('click', function (ev) {
              ev.preventDefault();
              mount(anchor, btn.getAttribute('data-ha-sap-open'));
            });
          })(opens[oi]);
        }
        return;
      }
      if (!key) {
        p.innerHTML = message(emptyLine());
        return;
      }
      var set = D.sets[key];
      if (!set) {
        p.innerHTML = message(emptyLine());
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

  function button(label, key, anchor, attrs, ident) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.setAttribute(attrs, '1');
    b.style.cssText = 'font:600 13px/1 inherit;color:' + V.teal + ';background:' + V.surface + ';border:1px solid ' + V.line
      + ';border-radius:999px;padding:8px 14px;cursor:pointer;margin-left:8px';
    b.addEventListener('click', function (ev) {
      ev.preventDefault();
      /* Resolve at click time, so a pack that loads after the tab appears still counts. */
      /* The app publishes its own current lecture on window.__haLecPH, and it is read at
         click time so a page that has changed since the tab was placed cannot open the
         wrong set. The stored key and the DOM scan are the fallbacks, in that order. */
      var k = null, wk = windowKey();
      if (wk) k = setForLecture(wk.key, wk.quiet);
      if (!k) k = key;
      if (!k && ident) {
        var arr = Array.isArray(ident) ? ident : [ident], ai;
        for (ai = 0; ai < arr.length && !k; ai++) k = resolveIdentity(arr[ai]);
      }
      if (!k) {
        try { var sd = scanMappedIdentity(); if (sd) k = resolveIdentity(sd); } catch (e) {}
      }
      PANELIDENT = (wk && wk.key) || null;
      if (!PANELIDENT) {
        try { var si = scanMappedIdentity(); PANELIDENT = si ? si.k : null; } catch (e) {}
      }
      if (OPEN && CURRENT === k) { close(); b.textContent = label; return; }
      mount(anchor(), k);
      OPEN = true;
      CURRENT = k;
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

  function mapIdentity(o) {
    if (!o || typeof o !== 'object' || Array.isArray(o)) return null;
    var names = ['id', 'key', 'k'], i, v;
    for (i = 0; i < names.length; i++) {
      v = o[names[i]];
      if (typeof v === 'string' && DATA && DATA.map && Object.prototype.hasOwnProperty.call(DATA.map, v)) {
        var lab = null;
        if (typeof o.label === 'string') lab = o.label;
        else if (typeof o.title === 'string') lab = o.title;
        else if (typeof o.name === 'string') lab = o.name;
        else if (typeof o.n === 'string') lab = o.n;
        return { k: v, lab: lab };
      }
    }
    return null;
  }

  /* Every identity the chain offers, in order. The resolver takes the first that the map
     holds, so an object the map does not know can no longer stop the search. */
  function allIdentities(props) {
    var out = [];
    if (!props || typeof props !== 'object') return out;
    var cands = [props.lecture, props.lec, props.item, props.data, props.children, props.topic, props.quiz, props.bank, props.sub, props.t];
    try {
      var seen = 0;
      for (var pn in props) {
        if (++seen > 40) break;
        if (pn === 'children') continue;
        var pv = props[pn];
        if (pv && typeof pv === 'object' && !Array.isArray(pv)) cands.push(pv);
      }
    } catch (e) {}
    for (var i = 0; i < cands.length; i++) {
      var c = cands[i];
      if (!c || typeof c !== 'object' || Array.isArray(c)) continue;
      var id = mapIdentity(c);
      if (id) out.push(id);
      if (typeof c.key === 'string' && (typeof c.title === 'string' || typeof c.name === 'string')
          && (c.sections || c.props || c.objectives || c.srcs)) {
        out.push({ k: c.key, lab: (typeof c.label === 'string' ? c.label : (typeof c.title === 'string' ? c.title : (typeof c.name === 'string' ? c.name : null))) });
      } else if (typeof c.id === 'string' && /^md[12]-[0-9]+$/.test(c.id)) {
        out.push({ k: c.id, lab: (typeof c.label === 'string' ? c.label : null) });
      } else if (typeof c.k === 'string') {
        out.push({ k: c.k, lab: (typeof c.label === 'string' ? c.label : (typeof c.n === 'string' ? c.n : null)) });
      }
    }
    return out;
  }

  function normText(t) {
    return String(t || '').replace(/\s+/g, ' ').trim().toLowerCase();
  }
  function headingText() {
    var hs = document.querySelectorAll('#root h1,#root h2,main h1,main h2,h1,h2'), i;
    for (i = 0; i < hs.length; i++) {
      var t = String(hs[i].textContent || '').trim();
      if (t) return t;
    }
    return '';
  }
  function pickIdentity(list) {
    if (!list || !list.length) return null;
    var h = normText(headingText()), i, id, l;
    var byLabel = [], rest = [];
    for (i = 0; i < list.length; i++) {
      id = list[i];
      l = normText(id.lab);
      if (l && l.length >= 4 && h && (h === l || h.indexOf(l) >= 0)) byLabel.push(id);
      else rest.push(id);
    }
    if (byLabel.length === 1) return byLabel[0];
    if (byLabel.length > 1) return null;
    if (rest.length === 1) return rest[0];
    var resolved = [], j;
    for (j = 0; j < rest.length; j++) { if (resolveIdentity(rest[j])) resolved.push(rest[j]); }
    if (resolved.length === 1) return resolved[0];
    return null;
  }
  /* The identity lives on the React props of the lecture BODY, not on the tab row and not
     in the URL: the app is hash-routed and keeps its view in state, so location.hash is the
     same string on every page. The scan is by element, not by "best element": every heading,
     plus any element whose class names a lecture, section or topic. Each one is walked up to
     collect every identity its props chain offers, duplicates dropped, and then the map is
     the only authority: an identity the map does not hold cannot be chosen. One mapped
     identity is the answer. More than one is settled by the visible title, or by silence. */
  function scanElements() {
    var out = [], i;
    var hs = document.querySelectorAll('h1,h2,h3,h4');
    for (i = 0; i < hs.length && out.length < 60; i++) out.push(hs[i]);
    var cl = document.querySelectorAll('[class*="lect"],[class*="Lec"],[class*="sec"],[class*="Sec"],[class*="topic"],[class*="Topic"]');
    for (i = 0; i < cl.length && out.length < 140; i++) if (out.indexOf(cl[i]) < 0) out.push(cl[i]);
    return out;
  }
  var scanCacheKey = null, scanCacheVal = null, scanCacheAt = 0;
  function scanMappedIdentity() {
    if (!DATA || !DATA.map) return null;
    var els, i, j, sig, hs = document.querySelectorAll('h1,h2,h3,h4'), t = '';
    for (i = 0; i < hs.length && i < 12; i++) t += '|' + normText(hs[i].textContent);
    sig = document.getElementsByTagName('*').length + t;
    if (sig === scanCacheKey && Date.now() - scanCacheAt < 1500) return scanCacheVal;
    els = scanElements();
    var acc = [], seen = {};
    for (i = 0; i < els.length; i++) {
      var list = identitiesFromProps(els[i]);
      for (j = 0; j < list.length; j++) {
        var id = list[j];
        if (!id || typeof id.k !== 'string' || !id.k) continue;
        if (!Object.prototype.hasOwnProperty.call(DATA.map, id.k)) continue;
        if (seen[id.k]) continue;
        seen[id.k] = 1; acc.push(id);
      }
    }
    var res = null;
    if (acc.length === 1) res = acc[0];
    else if (acc.length > 1) {
      var titles = [], ts = document.querySelectorAll('h1,h2'), h, k, hit = null, hits = 0;
      for (i = 0; i < ts.length && i < 12; i++) { h = normText(ts[i].textContent); if (h) titles.push(h); }
      for (i = 0; i < acc.length; i++) {
        var l = normText(acc[i].lab);
        if (!l || l.length < 4) continue;
        for (k = 0; k < titles.length; k++) {
          if (titles[k] === l || titles[k].indexOf(l) >= 0) { hit = acc[i]; hits++; break; }
        }
      }
      res = hits === 1 ? hit : null;
    }
    scanCacheKey = sig; scanCacheVal = res; scanCacheAt = Date.now();
    return res;
  }

  function identitiesFromBody() {
    var acc = [], seen = {}, hs = document.querySelectorAll('#root h1,#root h2,#root h3,#root h4,h1,h2,h3,h4'), i, j;
    for (i = 0; i < hs.length && i < 40 && acc.length < 20; i++) {
      var list = identitiesFromProps(hs[i]);
      for (j = 0; j < list.length; j++) {
        if (!seen[list[j].k]) { seen[list[j].k] = 1; acc.push(list[j]); }
      }
    }
    return acc;
  }
  function resolveIdentity(ident) {
    if (!ident) return null;
    return setForLecture(ident.k, false) || (ident.lab ? setForLecture(ident.lab, true) : null);
  }

  function findLectureKey(props) {
    /* Returns {k, lab}: the identity to look up, and the label carried by the same object.
       The map may hold either form, so the caller tries the id and then the label. */
    if (!props || typeof props !== 'object') return null;
    var cands = [props.lecture, props.lec, props.item, props.data, props.children, props.topic, props.quiz, props.bank, props.sub, props.t];
    var i, c, d;
    /* Minified builds rename props: the production bundle carries the lecture object on
       prop "t". After the named candidates, take any own prop (bounded) whose value has
       the same shape, so a rename cannot hide the object. */
    var extra = [];
    try {
      var seen = 0;
      for (var pn in props) {
        if (++seen > 40) break;
        if (pn === 'children') continue;
        var pv = props[pn];
        if (pv && typeof pv === 'object' && !Array.isArray(pv)) extra.push(pv);
      }
    } catch (e) {}
    cands = cands.concat(extra);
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
    /* Last resort, and the only rule the app cannot defeat: any object in the chain that
       carries a short identity field (id, key, or the minified k) whose value is a key the
       map actually holds. The map is authoritative, so this cannot pick a stranger. */
    for (i = 0; i < cands.length; i++) {
      var hit = mapIdentity(cands[i]);
      if (hit) return hit;
    }
    return null;
  }
  function identitiesFromProps(start) {
    try {
      var el = start, hops = 0;
      while (el && hops < 40) {
        var fib = null;
        for (var k in el) {
          if (k.indexOf('__reactFiber$') === 0 || k.indexOf('__reactInternalInstance$') === 0) { fib = el[k]; break; }
        }
        if (fib) {
          var f = fib, n = 0, acc = [], accSeen = {};
          while (f && n < 80 && acc.length < 20) {
            var kk = allIdentities(f.memoizedProps || f.pendingProps), qi;
            for (qi = 0; qi < kk.length; qi++) {
              if (!accSeen[kk[qi].k]) { accSeen[kk[qi].k] = 1; acc.push(kk[qi]); }
            }
            f = f.return; n++;
          }
          if (acc.length) return acc;
        }
        el = el.parentElement; hops++;
      }
    } catch (e) {}
    return [];
  }
  /* z1076: one name per ASH-SAP chapter or ASH Education paper (year and number), the same rule
     as the essays tab, so a page called ash24-01 finds the set and lecture filed as ash24-01-aml-mrd. */
  function panelCanon(x) {
    var s = String(x == null ? '' : x).replace(/^data\//, ''), m = /^sap(\d+)-0*(\d+)$/.exec(s), a;
    if (m) return 'sap' + m[1] + '-' + m[2];
    a = /^ash(\d{2})-0*(\d+)(?:-.*)?$/.exec(s);
    return a ? 'ash' + a[1] + '-' + a[2] : s;
  }
  var CSETS = null, CSRC = null;
  function setByCanon(k) {
    if (!DATA || !DATA.sets) return null;
    if (CSRC !== DATA.sets) { CSRC = DATA.sets; CSETS = {}; for (var q in DATA.sets) if (Object.prototype.hasOwnProperty.call(DATA.sets, q) && !CSETS[panelCanon(q)]) CSETS[panelCanon(q)] = q; }
    var c = panelCanon(k);
    return c !== String(k) || /^(ash\d{2}|sap\d+)-\d+$/.test(c) ? (CSETS[c] || null) : null;
  }
  function setForLecture(lectureKey, quiet) {
    if (!lectureKey || !DATA || !DATA.map) return null;
    var setKey = DATA.map[lectureKey];
    if (!setKey || !DATA.sets[setKey]) { var byC = setByCanon(lectureKey); if (byC) return byC; }
    if (!setKey) {
      /* A label miss is expected: only the MD topics carry label keys. Leave a breadcrumb
         in the console so a typo in a label is visible in the field, but never a warning. */
      if (quiet && !noted[lectureKey]) { noted[lectureKey] = 1; try { console.info('ha-essays: no set for label "' + lectureKey + '"'); } catch (e) {} }
      if (!quiet && !noted[lectureKey]) { noted[lectureKey] = 1; try { console.info('ha-essays: identity "' + lectureKey + '" is not in the map'); } catch (e) {} }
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

  /* A lecture is on screen when the page (outside the essay panels this file and essays-end
     add) shows the lecture card's LECTURE line or a heading with the lecture's title. */
  function ownNode(el) {
    return !!(el && el.closest && el.closest('[data-ha-essay-panel],[data-ha-essays-end],[data-ha-essay-pop],.cf'));
  }
  function normT(t) { return String(t == null ? '' : t).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(); }
  function lectureOnScreen(P) {
    try {
      var want = normT(P && P.label), els = document.querySelectorAll('h1,h2,h3'), i, t;
      for (i = 0; i < els.length; i++) {
        if (ownNode(els[i])) continue;
        t = normT(els[i].textContent);
        if (want && t && (t === want || t.indexOf(want) === 0 || want.indexOf(t) === 0)) return true;
      }
      els = document.querySelectorAll('div,span');
      for (i = 0; i < els.length; i++) {
        if (els[i].childElementCount || String(els[i].textContent || '').trim() !== 'LECTURE') continue;
        if (!ownNode(els[i])) return true;
      }
    } catch (e) {}
    return false;
  }
  function windowKey() {
    try {
      var S = window.__haSub, h = String(location.hash || '');
      if (S && typeof S === 'object' && (S !== acceptedSub || h === acceptedSubHash)) {
        if (typeof S.id === 'string' && S.id) { acceptedSub = S; acceptedSubHash = h; return { key: S.id, quiet: false, src: '__haSub.id' }; }
        if (typeof S.label === 'string' && S.label) { acceptedSub = S; acceptedSubHash = h; return { key: S.label, quiet: true, src: '__haSub.label' }; }
      }
      var P = window.__haLecPH, h2 = h;
      if (P && typeof P === 'object' && (P !== acceptedPH || h2 === acceptedPHHash)) {
        /* Two places in the app set this global and they are different shapes: the lecture
           component sets {id, label}, and the tab-row Lecture button sets {label} with no id.
           Whichever runs last wins, so a label-only object can be sitting here on a lecture
           page. A label is a title, not an identity: refuse it, and let resolution fall
           through to the stored key and then the DOM scan, which are keyed on the map. */
        /* z1127: the lecture component sets this global and nothing clears it, so after a lecture
           every later screen (Admin, Flags, the bank) still named that lecture, and its essays
           were placed and left open there. It now counts only while that lecture is on screen. */
        if (typeof P.id === 'string' && P.id && lectureOnScreen(P)) { acceptedPH = P; acceptedPHHash = h2; return { key: P.id, quiet: false, src: '__haLecPH.id' }; }
      }
    } catch (e) {}
    return null;
  }

  function topAnchor() {
    /* The control goes inside the lecture card, above its title. It is NEVER placed on #root
       or body: that fallback is what put the pill at document x=0 y=0, above the header, on a
       43,187px page, where a reader scrolling the lecture never meets it. A heading inside the
       site header or nav is not the lecture title either. No anchor means no control on this
       tick - the next tick tries again, and a control that appears a moment late is worth more
       than one nobody can see. */
    var el = document.querySelector('#root h1') || document.querySelector('#root h2')
      || document.querySelector('main h1') || document.querySelector('main h2')
      || document.querySelector('h1') || document.querySelector('h2');
    if (!el || !el.parentNode) return null;
    try {
      if (el.closest && el.closest('header,nav,[role="banner"],[role="navigation"]')) return null;
    } catch (e) {}
    return el;
  }

  /* Diagnostic. Off unless the URL carries ?diag=1, which no student link ever has.
     It only reads and reports; it changes no resolution behaviour. */
  var DIAG = false;
  try { DIAG = /(^|[?&])diag=1(&|$)/.test(String(location.search || '')); } catch (e) {}
  var lastPath = 'nothing placed', lastAnchor = 'none', TICKS = 0, diagBusy = false, diagText = '', diagLast = 0;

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
  function diagScanDoc() {
    try { var s = scanMappedIdentity(); return s ? (s.k + ' lab=' + (s.lab || '-')) : 'none'; } catch (e) { return 'error ' + e.message; }
  }
  function diagChain() {
    try {
      var row = tabRow();
      if (!row) return 'row: none';
      var out = [], hops = 0, el = row;
      while (el && hops < 40 && out.length < 12) {
        var fib = null;
        for (var k in el) {
          if (k.indexOf('__reactFiber$') === 0 || k.indexOf('__reactInternalInstance$') === 0) { fib = el[k]; break; }
        }
        if (fib) {
          var f = fib, n = 0;
          while (f && n < 80 && out.length < 12) {
            var pr = f.memoizedProps;
            if (pr && typeof pr === 'object') {
              for (var pn in pr) {
                var v = pr[pn];
                if (typeof v === 'string' && (pn === 'id' || pn === 'key' || pn === 'k' || pn === 'name' || pn === 'label')) {
                  out.push(pn + '=' + v);
                } else if (v && typeof v === 'object' && !Array.isArray(v)) {
                  for (var qn in v) {
                    if (typeof v[qn] === 'string' && (qn === 'id' || qn === 'key' || qn === 'k')) out.push(pn + '.' + qn + '=' + v[qn]);
                    if (out.length >= 12) break;
                  }
                }
                if (out.length >= 12) break;
              }
            }
            f = f.return; n++;
          }
        }
        el = el.parentElement; hops++;
      }
      return out.length ? out.join(' | ') : 'none found';
    } catch (e) { return 'error'; }
  }

  function diagIdentity(el) {
    if (!el) return 'none';
    try {
      var id = identitiesFromProps(el)[0];
      if (!id) return 'none';
      return 'k=' + id.k + ' lab=' + (id.lab === null || id.lab === undefined ? 'none' : id.lab);
    } catch (e) { return 'error'; }
  }
  function diagSet(el) {
    if (!el) return 'none';
    try {
      var id = identitiesFromProps(el)[0];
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
  /* Runs the same pipeline as loadPack, step by step, and records where it stops.
     Nothing here is a shortcut: fetch the index, fetch the pack, decrypt, gunzip, parse. */
  function diagProbe() {
    DIAGLOG.dcsupport = (typeof DecompressionStream === 'function') ? 'yes' : 'no';
    DIAGLOG.gunzip = 'not reached';
    DIAGLOG.json = 'not reached';
    try {
      load(true).then(function (D) {
        DIAGLOG.load2 = 'resolved, sets=' + Object.keys(D.sets || {}).length;
      }).catch(function (e) {
        DIAGLOG.load2 = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 120);
      });
    } catch (e) { DIAGLOG.load2 = 'threw ' + String((e && e.message) || e).slice(0, 100); }
    try {
      fetch('essays-index.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (idx) {
        var p = ((idx && idx.packs) || [])[0];
        if (!p) { DIAGLOG.gunzip = 'index names no pack'; return; }
        return key().then(function (ck) {
          return fetch(p.n, { cache: 'force-cache' }).then(function (r) { return r.arrayBuffer(); }).then(function (buf) {
            return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(p.iv) }, ck, buf);
          }).then(function (plain) {
            return gunzipText(plain).then(function (t) { return t; },
              function (e) {
                DIAGLOG.gunzip = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 110);
                return null;
              });
          }).then(function (t) {
            if (t === null || t === undefined) return;
            try {
              var o = JSON.parse(t);
              DIAGLOG.json = 'ok';
              DIAGLOG.topkeys = Object.keys(o).join(', ');
              DIAGLOG.sets = String(Object.keys(o['data/essays'] || {}).length);
              DIAGLOG.mapcount = String(Object.keys(o['data/essaysMap'] || {}).length);
            } catch (e) {
              DIAGLOG.json = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 110);
              DIAGLOG.plain = String(t).slice(0, 80);
            }
          });
        });
      }).catch(function (e) {
        if (DIAGLOG.gunzip === 'not reached') DIAGLOG.gunzip = 'pipeline error ' + String((e && e.message) || e).slice(0, 100);
      });
    } catch (e) { DIAGLOG.gunzip = 'threw ' + String((e && e.message) || e).slice(0, 100); }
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
      var D = DATA || null;
      if (D && D.sets && D.map) {
        var n = 0, md = 0, total = 0;
        for (var kk in D.sets) n++;
        for (var k2 in D.map) { total++; if (/^md[12-]/.test(k2)) md++; }
        L.push('pack: present sets=' + n + ' map=' + total + ' mdkeys=' + md);
      } else {
        L.push('pack: ' + (D ? 'present but empty' : 'absent'));
      }
      L.push('DATA: ' + (D ? ('object keys=[' + Object.keys(D).join(',') + '] mapkeys=' + Object.keys(D.map || {}).length + ' haemophilia=' + (D.sets && D.sets['haemophilia'] ? 'yes' : 'no')) : String(D)));
      L.push('map first ten: ' + (D && D.map ? JSON.stringify(Object.keys(D.map).slice(0, 10)) : 'none'));
      L.push('instance: __haEssaysPanel=' + String(window.__haEssaysPanel) + ' entries=' + String(window.__haEssaysPanelEntries) + ' loading=' + (LOADING ? 'yes' : 'no'));
      var pre = diagPreflight();
      L.push('admin: ' + pre.admin);
      L.push('session: ' + pre.session);
      L.push('token: ' + pre.token);
      L.push('content-key: ' + (DIAGLOG.ckStatus !== null ? 'HTTP ' + DIAGLOG.ckStatus : (DIAGLOG.ckErr ? 'error ' + DIAGLOG.ckErr : 'not reached')));
      L.push('key: ' + (DIAGLOG.keyLen !== null ? 'yes, ' + DIAGLOG.keyLen + ' bytes' : 'not reached'));
      L.push('decrypt: ' + (DIAGLOG.decrypt || 'not reached'));
      L.push('index: ' + (DIAGLOG.index || 'not reached'));
      L.push('load error: ' + (DIAGLOG.loadError || 'none'));
      L.push('load() call: ' + (DIAGLOG.load2 || 'pending'));
      L.push('decompress support: ' + (DIAGLOG.dcsupport === null ? 'not checked' : DIAGLOG.dcsupport));
      L.push('gunzip: ' + (DIAGLOG.gunzip || 'not checked'));
      L.push('json: ' + (DIAGLOG.json || 'not checked') + (DIAGLOG.plain ? ' plain="' + DIAGLOG.plain + '"' : ''));
      L.push('topkeys: ' + (DIAGLOG.topkeys || 'not reached'));
      L.push('sets: ' + (DIAGLOG.sets || 'not reached') + ' mapcount: ' + (DIAGLOG.mapcount || 'not reached'));
      var has = function (key) {
        try { return (D && D.map && Object.prototype.hasOwnProperty.call(D.map, key)) ? 'yes -> ' + D.map[key] : 'no'; } catch (e) { return 'error'; }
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
      L.push('chain: ' + diagChain());
      L.push('identity at tabRow: ' + diagIdentity(row));
      L.push('setForLecture at tabRow: ' + diagSet(row));
      var best = diagScanBest();
      L.push('identity at scan best: ' + (best ? diagIdentity(best) : 'none'));
      L.push('setForLecture at scan best: ' + (best ? diagSet(best) : 'none'));
      var btns = document.querySelectorAll('[data-ha-essay]');
      L.push('button: ' + (btns.length ? 'present' : 'absent') + ' nodes=' + btns.length);
      L.push('placed by: ' + lastPath);
      /* "present nodes=1" described a pill sitting at document 0,0 for hours. Placement is part
         of the diagnosis now: which anchor, what it is positioned against, and where it is. */
      try {
        var bt0 = btns.length ? btns[0] : null, ar0 = null, ax0 = null, ay0 = null, op0 = null;
        if (bt0) {
          var rr = bt0.getBoundingClientRect();
          ax0 = Math.round(rr.left + (window.pageXOffset || 0));
          ay0 = Math.round(rr.top + (window.pageYOffset || 0));
          op0 = bt0.offsetParent ? (bt0.offsetParent.id || bt0.offsetParent.tagName) : 'none';
          var pr0 = bt0.parentNode;
          ar0 = pr0 ? (pr0.tagName + (pr0.className ? '.' + String(pr0.className).split(' ')[0] : '')) : 'none';
        }
        L.push('control anchor: ' + lastAnchor + ' | parent: ' + ar0 + ' | offsetParent: ' + op0 + ' | x=' + ax0 + ' y=' + ay0);
      } catch (e) { L.push('control anchor: error'); }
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

  /* The identity the page is showing right now, from the app's global first and the DOM
     scan second. Used only to notice that the view has changed under an open panel. */
  function currentIdent() {
    try {
      var wk = windowKey();
      if (wk && wk.key && DATA && DATA.map && Object.prototype.hasOwnProperty.call(DATA.map, wk.key)) return wk.key;
    } catch (e) {}
    try { var sd = scanMappedIdentity(); if (sd && sd.k) return sd.k; } catch (e) {}
    return null;
  }
  function resetEssayButtons() {
    var bs = document.querySelectorAll('[data-ha-essay]'), i;
    for (i = 0; i < bs.length; i++) { if (bs[i].textContent !== 'Essay questions') bs[i].textContent = 'Essay questions'; }
  }

  /* Conference Updates: every abstract card carries the control, and the only job is to
     open the set for that card's AREA. The area is the fourth segment of the card's own
     dot-separated meta line ("ASH · 2026 · 1003 · AML / APL"), read at click time. It is
     matched exactly against the pack map - never searched for inside the text, never a
     nearest match. A missing, empty or unmatched segment gets the "being written" line. */
  function areaOf(card) {
    try {
      var m = card.querySelector('.cf-meta');
      if (!m) return '';
      /* The chip ("Cautionary", "Low-Resource") is a child span inside .cf-meta, so the
         element's textContent glues it onto the area ("CMLCautionary"). Read the meta
         element's own text nodes and nothing else: never strip a known chip word from the
         end of a string, which is resemblance matching and would break on a new chip. */
      var txt = '', i, n;
      for (i = 0; i < m.childNodes.length; i++) {
        n = m.childNodes[i];
        if (n.nodeType === 3) txt += n.nodeValue;
      }
      var parts = String(txt).split('\u00b7');
      if (parts.length < 4) return '';
      return parts[3].trim();
    } catch (e) { return ''; }
  }
  function abstractToken(card) {
    var t = card.querySelector('.cf-title');
    return 'abstract:' + areaOf(card) + ':' + String((t && t.textContent) || '').slice(0, 40);
  }
  function abstractButton(card) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = 'Essay questions';
    b.setAttribute('data-ha-abstract', '1');
    b.style.cssText = 'font:600 13px/1 inherit;color:' + V.teal + ';background:' + V.surface + ';border:1px solid ' + V.line
      + ';border-radius:999px;padding:8px 14px;cursor:pointer;margin:8px 0';
    b.addEventListener('click', function (ev) {
      ev.preventDefault();
      var area = areaOf(card), k = null, tok = abstractToken(card);
      if (area && DATA && DATA.map && Object.prototype.hasOwnProperty.call(DATA.map, area)) {
        var sk = DATA.map[area];
        if (sk && DATA.sets && DATA.sets[sk]) k = sk;
      }
      if (OPEN && CURRENT === tok) { close(); b.textContent = 'Essay questions'; return; }
      PANELIDENT = null;                 /* the lecture guard must not fire on a card page */
      mount(card, k);
      OPEN = true;
      CURRENT = tok;
      b.textContent = 'Hide essay questions';
    });
    return b;
  }
  function placeAbstractControls() {
    var cards = document.querySelectorAll('article.cf-card'), i;
    for (i = 0; i < cards.length && i < 300; i++) {
      if (!cards[i].querySelector('[data-ha-abstract]')) cards[i].appendChild(abstractButton(cards[i]));
    }
  }

  function tick() {
    if (diagBusy) return;
    TICKS++;
    if (!DATA && !LOADING) { try { load().catch(function () {}); } catch (e) {} }
    try {
      /* Navigation inside the app does not always fire hashchange, so anything we placed
         is checked against the live document every tick. */
      if (PANEL && !document.body.contains(PANEL)) { PANEL = null; OPEN = false; CURRENT = null; }
      /* Navigation inside the app keeps the same hash and re-renders in place, so a panel
         left open for one lecture stays in the DOM under the next one. The panel is keyed
         to the identity it was opened for, and it closes the moment the page's identity is
         a different one. A page with no identity closes it too. */
      if (OPEN && ANCHOREL && !document.body.contains(ANCHOREL)) {
        /* The card or the lecture it was opened for has been re-rendered away - a filter
           change, a navigation. Close rather than leave the wrong set on screen. */
        try {
          var ps = document.querySelectorAll('[data-ha-essay-panel]'), pi;
          for (pi = 0; pi < ps.length; pi++) { if (ps[pi].parentNode) ps[pi].parentNode.removeChild(ps[pi]); }
        } catch (e) {}
        close(); PANEL = null; OPEN = false; CURRENT = null; ANCHOREL = null; PANELIDENT = null;
        resetEssayButtons(); lastPath = 'closed: anchor gone';
      }
      if (OPEN && PANEL && PANELIDENT) {
        var ci = currentIdent();
        if (ci !== PANELIDENT) { close(); PANELIDENT = null; resetEssayButtons(); lastPath = 'closed: identity changed to ' + (ci || 'none'); }
      }
      try { placeAbstractControls(); } catch (e) {}
      var live = document.querySelectorAll('[data-ha-essay],[data-ha-sap]');
      for (var li2 = live.length - 1; li2 >= 0; li2--) {
        if (!document.body.contains(live[li2])) { live[li2].parentNode.removeChild(live[li2]); }
      }
      /* z1127: a button placed for a lecture goes once that lecture has left the screen */
      try {
        var wbs = document.querySelectorAll('[data-ha-essay-src="window"]');
        if (wbs.length && !windowKey()) {
          for (var wi = 0; wi < wbs.length; wi++) if (wbs[wi].parentNode) wbs[wi].parentNode.removeChild(wbs[wi]);
          if (OPEN) { close(); PANEL = null; OPEN = false; CURRENT = null; ANCHOREL = null; PANELIDENT = null; lastPath = 'closed: lecture left the screen'; }
        }
      } catch (e) {}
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
            if (at) {
              var bw = button('Essay questions', wset, (function (h) { return function () { return h; }; })(at), 'data-ha-essay');
              bw.style.marginLeft = '0';
              bw.setAttribute('data-ha-essay-src', 'window');
              at.parentNode.insertBefore(bw, at);
              placed = true;
              lastAnchor = 'h:' + String((at.textContent || '')).trim().slice(0, 40);
              lastPath = 'window:' + wk.src;
            } else {
              placed = false;
              lastAnchor = 'none yet (retrying)';
              lastPath = 'window:' + wk.src + ' (no anchor, not placed)';
            }
          }
        }
        var row = placed ? null : tabRow();
        if (row) {
          /* The tab is on every lecture page, whether or not a set exists for it yet:
             the student must always have somewhere to click, and an absent tab reads as
             a broken site. With no set the panel says the set is being written. */
          /* On the MD2 route the lecture object is not in the tab row's ancestors at all;
             it sits in the body subtree, reachable from the lecture headings. Try the row
             first, then the body, and let the heading pick between candidates. */
          var lks = identitiesFromProps(row);
          var bodyIds = identitiesFromBody(), bi, bs = {};
          for (bi = 0; bi < lks.length; bi++) bs[lks[bi].k] = 1;
          for (bi = 0; bi < bodyIds.length; bi++) { if (!bs[bodyIds[bi].k]) { bs[bodyIds[bi].k] = 1; lks.push(bodyIds[bi]); } }
          var lk = lks.length ? lks[0] : null;
          var chosen = pickIdentity(lks);
          if (chosen) {
            var reordered = [chosen], ri;
            for (ri = 0; ri < lks.length; ri++) { if (lks[ri] !== chosen) reordered.push(lks[ri]); }
            lks = reordered;
          }
          var sc = scanMappedIdentity(), scSet = sc ? resolveIdentity(sc) : null;
          if (sc && lks.indexOf(sc) < 0) lks.unshift(sc);
          var setKey = scSet ? scSet : (chosen ? resolveIdentity(chosen) : null);
          var b = button('Essay questions', setKey, function () { return anchorFor(row); }, 'data-ha-essay', lks);
          row.appendChild(b);
          placed = true;
          lastPath = scSet ? 'docScan' : (setKey ? 'tabRow' : 'tabRow (no set yet)');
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
              var k2s = identitiesFromProps(cand[s2]), k2 = k2s.length ? k2s[0] : null;
              if (k2 && (/^md[12]-[0-9]+$/.test(k2.k)
                  || (k2.lab && DATA && DATA.map && DATA.map[k2.lab])
                  || (k2.k && DATA && DATA.map && Object.prototype.hasOwnProperty.call(DATA.map, k2.k)))) {
                var sk2 = null, ki;
                for (ki = 0; ki < k2s.length && !sk2; ki++) sk2 = resolveIdentity(k2s[ki]);
                var host = anchorFor(cand[s2]);
                var b2 = button('Essay questions', sk2, (function (h) { return function () { return h; }; })(host), 'data-ha-essay', k2s);
                b2.style.marginLeft = '0';
                if (host && host.parentNode) host.parentNode.insertBefore(b2, host);
                else if (host) host.insertBefore(b2, host.firstChild);
                placed = true;
                lastPath = sk2 ? 'scan' : 'scan (no set yet)';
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
      if (DIAG) {
        if (!diagProbeStarted) { diagProbeStarted = true; setTimeout(diagProbe, 900); }
        renderDiag();
      }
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
    /* The app re-renders inside #root on navigation and never rewrites the hash, so a timer
       alone leaves a stale panel up for up to a second and a half. Watch the root the app
       re-renders and run the same tick on the mutation, with a cooldown so the nodes we
       insert ourselves do not drive a loop. */
    try {
      var obsRoot = document.getElementById('root') || document.body;
      var obsBusy = false, obsLast = 0;
      var obs = new MutationObserver(function () {
        if (obsBusy) return;
        if (Date.now() - obsLast < 250) return;
        obsBusy = true;
        setTimeout(function () {
          obsBusy = false; obsLast = Date.now();
          try { tick(); } catch (e) {}
        }, 60);
      });
      obs.observe(obsRoot, { childList: true, subtree: true });
    } catch (e) {}
    window.addEventListener('hashchange', function () {
      /* The pack is content-addressed and does not depend on the route, so it is kept.
         Discarding it here left DATA null for the rest of the session, because nothing
         called load() again. */
      close();
      var bs = document.querySelectorAll('[data-ha-essay],[data-ha-sap]');
      for (var i = 0; i < bs.length; i++) bs[i].parentNode.removeChild(bs[i]);
      tick();
    });
    try {
      window.addEventListener('storage', function (e) {
        if (e && e.key && e.key.indexOf('sb-') === 0) { DATA = null; load().catch(function () {}); }
      });
    } catch (e) {}
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible' && !DATA) { load().catch(function () {}); }
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
