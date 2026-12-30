/* ha-essays-end v1 (z1057 tabs fix, z1063 lecture tab, z1072 lectures and essays built on the device, z1074 lecture helpers for the panel and tabs, z1076 ASH paper names match by year and number, z1077 any answer format and a status line) - one standalone script that puts a lecture's essay set at the END of the page:
   after the last content block and immediately before the bottom navigation row.
   It is independent of essays-panel-<hash>.js: it binds no tab, touches no panel flag, and carries
   none of the panel's placement code. The loader below is the panel's own decrypt routine, copied
   verbatim; everything after it is this file's own identity, mount, fill and re-render logic. */
(function () {
  if (window.__haEssaysEnd) return;
  window.__haEssaysEnd = 1;

  var INDEX = 'essays-index.json';
  var DATA = null, LOADING = null;
  var DIAGLOG = { ckStatus: null, ckErr: null, keyLen: null, decrypt: null, index: null, loadError: null,
    dcsupport: null, gunzip: null, json: null, topkeys: null, sets: null, mapcount: null, plain: null, load2: null };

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
  function refreshSession(admin, slot, sess) {
    /* Dec 30: this script no longer renews the sign-in itself (essays-panel stopped in z1090).
       Its own refresh_token grant rotated the token behind the app's sign-in client, and
       Supabase ends a sign-in whose old token is used again, so members were signed out.
       It now waits up to 6 s for the newer token that the app's client stores. */
    var cur = sess && sess.access_token, tries = 0;
    return new Promise(function (res) {
      (function look() {
        var t = null;
        try {
          for (var i = 0; i < localStorage.length; i++) {
            var k = localStorage.key(i);
            if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { var s = JSON.parse(localStorage.getItem(k) || 'null'); t = s && s.access_token; break; }
          }
        } catch (e) {}
        if (t && t !== cur) return res(t);
        if (++tries > 12) return res(null);
        setTimeout(look, 500);
      })();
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
    if (!admin.url || !got.sess || !got.sess.access_token) {
      /* Dec 30: no stored sign-in, but the app opened the saved copy (no network, or the sign-in
         ended by itself): use the key this device kept, as the app does. */
      if (window.__haOfflineMode && window.__haOfflineKey) {
        return window.__haOfflineKey().then(function (k) {
          if (!k) throw new Error('nosession');
          return crypto.subtle.importKey('raw', b64(String(k)), 'AES-GCM', false, ['decrypt']);
        });
      }
      return Promise.reject(new Error('nosession'));
    }
    var tok = got.sess.access_token;
    var exp = Number(got.sess.expires_at || 0);
    var stale = exp && (exp - Math.floor(Date.now() / 1000) < 120);
    var first = stale ? refreshSession(admin, got.slot, got.sess).then(function (t) { return t || tok; }) : Promise.resolve(tok);
    return first.then(function (t0) {
      return fetchKey(admin, t0).catch(function (e) {
        if (!e || (e.status !== 401 && e.status !== 403)) throw e;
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
  /* z1072: a lecture and an essay set for every ASH Education paper whose questions the app
     holds but no pack covers yet (ASH 2026 papers 1-50 are the case today). Built on this
     device, from the app's own questions only, with the same rules as the build tool that made
     the 2024 and 2025 lectures; nothing is stored or sent. A pack's own set or lecture always wins. */
  var DTITLES = {"ash26-01-cd7-car-t": "CD7 CAR-T therapy in T-cell acute leukemia/lymphoma: past, present and future", "ash26-02-new-standards-gvhd": "New standards in GVHD prophylaxis: toward a future without GVHD", "ash26-03-targeting-acute-chroni": "Targeting acute and chronic graft-versus-host disease with effective new therapies", "ash26-04-donor-all-increasing": "Donor for all: increasing access and improving outcomes", "ash26-05-novel-therapies-follic": "Novel therapies for follicular lymphoma: immune-effector cell based", "ash26-06-beyond-immune-effector": "Beyond immune effector cell therapy: non-T-cell–engaging strategies in follicular lymphoma", "ash26-07-follicular-lymphoma-ro": "Follicular lymphoma: role of molecular disease characterization in diagnosis and prognosis", "ash26-08-mechanisms-clonal-pers": "Mechanisms of clonal persistence and progression in MPN", "ash26-09-preventing-progression": "Preventing progression and overcoming resistance in MPNs", "ash26-10-mutation-targeted-ther": "Mutation-targeted therapies in MPN: a new dawn?", "ash26-11-vascular-anomalies-und": "Vascular anomalies: understanding the health care experiences of patients and caregivers", "ash26-12-targeted-therapies-pi3": "Targeted therapies for PI3K/AKT/mTOR pathway disorders", "ash26-13-targeted-therapies-vas": "Targeted therapies for vascular anomalies with RAS/MAPK pathway pathogenic variants", "ash26-14-who-needs-more": "Who needs more, who needs less? Risk-adapted frontline care in classic Hodgkin lymphoma", "ash26-15-therapeutic-approaches": "Therapeutic approaches for relapsed/refractory Hodgkin lymphoma in a rapidly evolving treatment landscape", "ash26-16-personalized-care-pati": "Personalized care of patients cured from Hodgkin lymphoma", "ash26-17-choosing-sequencing-an": "Choosing and sequencing anemia-directed treatment options in lower-risk myelodysplastic syndromes", "ash26-18-higher-risk-mds": "Higher risk MDS: is two better than one?", "ash26-19-straight-point-targete": "Straight to the point: targeted therapies in myelodysplastic syndromes and clonal cytopenia of undetermined significance", "ash26-20-mission-critical-care": "Mission-critical care: approaching a service member or veteran with a hematologic malignancy", "ash26-21-beyond-uniform-underst": "Beyond the uniform: understanding B-cell malignancy risks in military personnel", "ash26-22-service-cells-toxic": "From service to cells: toxic exposures, myeloid malignancies, and the search for pragmatic solutions for veterans", "ash26-23-building-hematology-ca": "Building hematology capacity globally", "ash26-24-clinical-perspective-c": "A clinical perspective on clonal evolution in chronic lymphocytic leukemia", "ash26-25-first-second-line": "First and second-line therapy of chronic lymphocytic leukemia", "ash26-26-treatment-relapsed-ref": "Treatment of relapsed or refractory chronic lymphocytic leukemia and of Richter transformation", "ash26-27-dealing-workforce-chal": "Dealing with workforce challenges in classical hematology", "ash26-28-use-virtual-care": "The use of virtual care in classical hematology to overcome geographic and resource limitations", "ash26-29-future-artificial-inte": "The future of artificial intelligence in hematology: harnessing large language models for learning and practice", "ash26-30-frontline-therapy-diff": "Frontline therapy of diffuse large B-cell lymphoma", "ash26-31-novel-therapeutic-appr": "Novel therapeutic approaches for relapsed or refractory diffuse large B-cell lymphoma", "ash26-32-laboratory-testing-met": "Laboratory testing in methemoglobinemia", "ash26-33-inherited-methemoglobi": "Inherited methemoglobinemia: not only and not always cyanosis. Different pathophysiology, different mutated genes, and different management", "ash26-34-acquired-methemoglobin": "Acquired methemoglobinemia: who, why, and what to do", "ash26-35-beyond-remission-long": "Beyond remission: long-term hematopoietic toxicity and second malignancies after CAR-T cell therapy", "ash26-36-immune-determinants-in": "Immune determinants of infections after CAR T-cell therapy: a framework for prevention and management", "ash26-37-practical-review-delay": "A practical review of delayed neurologic and gastrointestinal immune toxicities after", "ash26-38-clonal-hematopoiesis-i": "Clonal hematopoiesis of indeterminate potential and arterial thrombosis: mechanisms and clinical implications", "ash26-39-clones-clots-clonal": "Clones and clots: clonal hematopoiesis in the management of venous thromboembolism", "ash26-40-role-inflammasome-inhi": "Role of inflammasome inhibitors in the intersection of CH and thrombosis", "ash26-41-management-considerati": "Management considerations in inherited hemolytic anemias", "ash26-42-hematopoietic-cell-tra": "Hematopoietic cell transplantation in severe congenital hemolytic anemias", "ash26-43-emerging-therapies-tre": "Emerging therapies for treatment of hereditary hemolytic anemias", "ash26-44-complement-inhibition": "Complement inhibition in sickle cell disease", "ash26-45-what-s-new": "What’s new in pain management in sickle cell disease?", "ash26-46-after-fall-trial": "After the fall: trial design, national and international, in the modern era of sickle cell disease", "ash26-47-targeted-therapies-gen": "Targeted therapies: from genomic insights to therapeutic strategies", "ash26-48-car-t-cell": "CAR T-cell therapy in pediatric AML: current limitations and emerging opportunities", "ash26-49-antibody-drug-conjugat": "Antibody-drug conjugates in pediatric AML: delivering targeted payloads", "ash26-50-pregnancy-transfusion": "Pregnancy in transfusion-dependent and non-transfusion dependent thalassemia (TDT and NTDT)"};
  function dClean(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function dItems(v) {
    var out = [], k, x, i;
    if (!v || typeof v !== 'object') return out;
    if (Object.prototype.toString.call(v) === '[object Array]') v = { items: v };
    for (k in v) {
      if (!Object.prototype.hasOwnProperty.call(v, k)) continue;
      x = v[k];
      if (Object.prototype.toString.call(x) !== '[object Array]') continue;
      for (i = 0; i < x.length; i++) if (x[i] && typeof x[i] === 'object' && x[i].options != null) out.push(x[i]);
    }
    return out;
  }
  /* z1077: the answer as an index, whether it is stored as a number, a digit or a letter */
  function dAns(it) {
    var a = it.answer, o = it.options || [];
    if (a == null && it.correct != null) a = it.correct;
    if (typeof a === 'string') {
      var t2 = a.trim();
      if (/^\d+$/.test(t2)) a = Number(t2);
      else if (/^[A-Ha-h]$/.test(t2)) a = t2.toUpperCase().charCodeAt(0) - 65;
      else { var ix = -1; for (var i2 = 0; i2 < o.length; i2++) if (dClean(o[i2]) === dClean(t2)) { ix = i2; break; } a = ix; }
    }
    return typeof a === 'number' && a >= 0 && a < o.length ? a : -1;
  }
  function dKey(it) {
    var o = it.options || [], a = dAns(it), t, q;
    if (typeof a !== 'number' || a < 0 || a >= o.length) return '';
    t = dClean(o[a]).replace(/\.+$/, '');
    if (t.length < 70) { q = dClean(it.ask); return (/\?$/.test(q) ? q : q.replace(/\.+$/, '') + '?') + ' ' + t + '.'; }
    return t + '.';
  }
  function dLc(t) { t = dClean(t); return t.length > 1 && /[a-z]/.test(t.charAt(1)) ? t.charAt(0).toLowerCase() + t.slice(1) : t; }
  function dCase(it) {
    var o = it.options || [], a = dAns(it);
    var t = typeof a === 'number' && a >= 0 && a < o.length ? dClean(o[a]) : '';
    return t.length < 70 ? dClean(it.stem) : '';
  }
  function dAvoid(it) {
    var t = dClean(it.distractors);
    return t ? t.replace(/^The distractors\s+/, 'Answers that ').replace(/^The wrong options\s+/, 'Answers that ') : '';
  }
  function dSent(t) {
    return dClean(t).replace(/([.!?])\s+(?=[A-Z0-9])/g, '$1\u0000').split('\u0000').map(function (s) { return s.trim(); }).filter(function (s) { return s.length > 20; });
  }
  var DGEN = /^(introduction|background|overview|conclusions?|summary|key points?|discussion|case( \d+)?|clinical case( \d+)?)$/i;
  function dTopic(it) { var t = dClean(it.topic); return (!t || DGEN.test(t)) && dClean(it.stem) ? dClean(it.stem).replace(/\.+$/, '') : t; }
  function dUniq(a) { var s = {}, o = [], i; for (i = 0; i < a.length; i++) if (!s['$' + a[i]]) { s['$' + a[i]] = 1; o.push(a[i]); } return o; }
  function dSrcs(its) { return dUniq(its.map(function (i) { return dClean(i.source); }).filter(Boolean)).sort(); }
  function dLecture(u) {
    var by = [], idx = {}, i, t, g;
    for (i = 0; i < u.items.length; i++) {
      t = dClean(u.items[i].topic) || 'Key points';
      if (!idx['$' + t]) { idx['$' + t] = { t: t, its: [] }; by.push(idx['$' + t]); }
      idx['$' + t].its.push(u.items[i]);
    }
    return {
      key: u.key, title: u.title, label: u.label, surface: 'education',
      basedOn: 'Built from the ' + u.items.length + ' questions on this paper in the app (' + u.from + '): the point each question tests and its explanation. Nothing is added from outside the app.',
      sections: by.map(function (g) {
        return { title: g.t.replace(/^Chapter\s+\d+\s*:\s*/, ''), points: g.its.map(dKey), cases: g.its.map(dCase),
          text: g.its.map(function (i) { return dClean(i.rationale); }).filter(Boolean), src: dSrcs(g.its).slice(0, 3) };
      }),
      sources: dSrcs(u.items).slice(0, 12)
    };
  }
  function dEssays(u) {
    var its = u.items, n = its.length, pick = [], i, j, short = [], long = [], groups = [], m = Math.min(6, n);
    if (n < 3) return null;
    for (i = 0; i < m; i++) pick.push(Math.round(i * (n - 1) / Math.max(1, m - 1)));
    pick = dUniq(pick).sort(function (a, b) { return a - b; });
    for (j = 0; j < pick.length; j++) {
      var it = its[pick[j]], kp = dKey(it), ra = dClean(it.rationale);
      short.push({ n: j + 1, marks: 10, minutes: 12, stem: dClean(it.stem),
        ask: 'Write short notes on ' + dLc(dTopic(it)) + ', as set out in this paper: what is known and what it means for the patient.',
        model: kp + (ra ? '\n\n' + ra : ''), must: [kp], credit: dSent(ra).slice(0, 3),
        avoid: dAvoid(it) ? [dAvoid(it)] : [], refs: dClean(it.source) ? [{ cite: dClean(it.source) }] : [] });
    }
    for (i = 0; i < n; i += 3) { g = []; for (j = i; j < Math.min(n, i + 3); j++) g.push(its[j]); if (g.length >= 2) groups.push(g); }
    var g;
    groups = groups.slice(0, 2);
    for (j = 0; j < groups.length; j++) {
      var gi = groups[j], tops = dUniq(gi.map(function (x) { return dLc(dTopic(x)); }));
      long.push({ n: j + 1, marks: 20, minutes: 30,
        stem: 'This question is on the ' + u.label + ' paper "' + u.title + '".',
        ask: tops.length > 1 ? 'Discuss ' + tops.slice(0, -1).join(', ') + ' and ' + tops[tops.length - 1] + ', giving the evidence for each and how it changes management.'
          : 'Discuss ' + tops[0] + ', giving the evidence and how it changes management.',
        model: gi.map(function (x) { var r = dClean(x.rationale); return dKey(x) + (r ? ' ' + r : ''); }).join('\n\n'),
        must: gi.map(dKey),
        credit: [].concat.apply([], gi.map(function (x) { return dSent(x.rationale).slice(0, 1); })),
        avoid: gi.map(dAvoid).filter(Boolean),
        refs: dSrcs(gi).map(function (c) { return { cite: c }; }) });
    }
    return { key: u.key, setKey: u.key, lectureKey: u.key, surface: 'education', edition: u.label, title: u.title,
      basedOn: 'Written from the ' + n + ' questions on this paper in the app (' + u.from + '); every answer point is the paper\'s own, as the app states it.',
      short: short, long: long };
  }
  function derive(sets, lects) {
    var D = window.__D, k, m, key, its, seen, i, hs = {}, hl = {}, src, t, u, made = 0;
    if (!D || typeof D !== 'object') return 0;
    for (k in sets) if (Object.prototype.hasOwnProperty.call(sets, k)) hs[canon(k)] = 1;
    for (k in lects) if (Object.prototype.hasOwnProperty.call(lects, k)) hl[canon(k)] = 1;
    for (k in D) {
      if (!Object.prototype.hasOwnProperty.call(D, k)) continue;
      m = /^data\/(ash(\d{2})-\d{2,3}-[A-Za-z0-9-]+)$/.exec(k);
      if (!m) continue;
      key = m[1];
      if (hs[canon(key)] && hl[canon(key)]) continue;
      its = []; seen = {};
      try { its = dItems(D[k]); } catch (e) { its = []; }
      its = its.filter(function (x) { var h = dClean(x.rationale) + '|' + dKey(x); if (seen['$' + h] || !dKey(x)) return false; seen['$' + h] = 1; return true; });
      if (!its.length) continue;
      src = dClean(its[0].source);
      t = DTITLES[key] || src.replace(/^ASH Hematology 20\d\d \(ASH Education Program\),\s*/, '').replace(/,\s*(printed )?pages?\s*[0-9].*$/, '').trim() || key;
      u = { key: key, title: t, label: 'ASH Education Program 20' + m[2], from: k, items: its };
      if (!hl[canon(key)]) { lects[key] = dLecture(u); hl[canon(key)] = 1; made++; }
      if (!hs[canon(key)]) { var es = dEssays(u); if (es) { sets[key] = es; hs[canon(key)] = 1; made++; } }
    }
    DIAGLOG.derived = made;
    return made;
  }
  function waitD() {
    var w = window.__waitD;
    if (typeof w !== 'function') return Promise.resolve();
    return Promise.race([Promise.resolve().then(function () { return w('data/ash26-01-cd7-car-t'); }).catch(function () {}),
      new Promise(function (r) { setTimeout(r, 6000); })]);
  }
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
  function load() {
    if (DATA) return Promise.resolve(DATA);
    if (LOADING) return LOADING;
    LOADING = Promise.all([key(), loadIndex()]).then(function (out) {
      var ck = out[0], idx = out[1], packs = (idx && idx.packs) || [];
      DIAGLOG.index = packs.length + ' packs, first=' + (packs[0] && packs[0].n ? packs[0].n : 'none');
      if (!packs.length) throw new Error('nopacks');
      return Promise.all(packs.map(function (p) { return loadPack(ck, p); })).then(function (objs) {
        var sets = {}, list = null, map = null, lects = {}, fills = [];
        objs.forEach(function (o) {
          /* z1068: a pack marked data/fillOnly only fills gaps, after every other pack:
             it never replaces a set or lecture that another pack already carries. */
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
          /* z1063: lectures that go before each set's essays, keyed by set key; a later pack wins per key */
          if (o['data/essayLectures']) {
            var lx = o['data/essayLectures'];
            Object.keys(lx).forEach(function (k) { lects[k] = lx[k]; });
          }
          if (o['data/essaysMap']) {
            var mm = o['data/essaysMap'];
            map = map || {};
            Object.keys(mm).forEach(function (k) { map[k] = mm[k]; });
          }
        });
        fills.forEach(function (o) {
          var have = {}, k;
          for (k in sets) if (Object.prototype.hasOwnProperty.call(sets, k)) have[canon(k)] = 1;
          var s = o['data/essays'] || {};
          Object.keys(s).forEach(function (k) { if (!have[canon(k)]) { sets[k] = s[k]; have[canon(k)] = 1; } });
          var lh = {};
          for (k in lects) if (Object.prototype.hasOwnProperty.call(lects, k)) lh[canon(k)] = 1;
          var lx = o['data/essayLectures'] || {};
          Object.keys(lx).forEach(function (k) { if (!lh[canon(k)]) { lects[k] = lx[k]; lh[canon(k)] = 1; } });
        });
        return waitD().then(function () {
          try { derive(sets, lects); } catch (e) { DIAGLOG.derived = 'error ' + String((e && e.message) || e).slice(0, 80); }
          DATA = { sets: sets, index: list || {}, map: map || {}, lectures: lects };
          LOADING = null;
          return DATA;
        });
      });
    }).catch(function (e) {
      DIAGLOG.loadError = (e && e.name ? e.name + ': ' : '') + String((e && e.message) || e).slice(0, 140);
      LOADING = null;
      throw e;
    });
    return LOADING;
  }

  /* ---- identity ------------------------------------------------------------
     Two rules only, first hit wins: the app's own published lecture id, then the
     page title matched against the map's label keys. No props scan, no DOM walk
     for identity: the page either says who it is or its title does. */
  var STOP = { a: 1, an: 1, the: 1, and: 1, or: 1, of: 1, in: 1, on: 1, at: 1, for: 1, to: 1, with: 1,
    by: 1, from: 1, into: 1, its: 1, it: 1, is: 1, are: 1, as: 1, that: 1, this: 1, these: 1, those: 1, part: 1 };

  function norm(s) {
    var t = String(s == null ? '' : s).toLowerCase().replace(/[^0-9a-z\u00c0-\u024f]+/g, ' ').replace(/\s+/g, ' ').trim();
    if (!t) return '';
    var w = t.split(' '), out = [], i;
    for (i = 0; i < w.length; i++) { if (!STOP[w[i]]) out.push(w[i]); }
    return out.join(' ');
  }
  function beforeColon(s) {
    var t = String(s == null ? '' : s), c = t.indexOf(':');
    return c > 0 ? t.slice(0, c) : t;
  }
  function dropMdPrefix(n) { return n.replace(/^md\d+ \d+ /, ''); }

  function pageTitle() {
    var hs = document.querySelectorAll('#root h1,#root h2,main h1,main h2,h1,h2'), i;
    for (i = 0; i < hs.length; i++) {
      var el = hs[i];
      try { if (el.closest && el.closest('header,[role="banner"]')) continue; } catch (e) {}
      var t = String(el.textContent == null ? '' : el.textContent).trim();
      if (t) return t;
    }
    return '';
  }
  function pageNorm() {
    var n = norm(beforeColon(pageTitle()));
    return dropMdPrefix(n);
  }
  function labelNorm(k) { return dropMdPrefix(norm(k)); }

  /* Titles that can name the page, in order: the page's own heading first, then any heading
     inside a lecture card (".qb-card"). The second kind is what the MD2 view needs: there the
     page heading is "MD2 topics" and the lecture title sits in its own card further down. */
  function titleCandidates() {
    var out = [], seen = {}, hs = document.querySelectorAll('#root h1,#root h2,main h1,main h2,h1,h2,h3,h4'), i, el, t, inCard;
    for (i = 0; i < hs.length; i++) {
      el = hs[i];
      try { if (el.closest && el.closest('header,[role="banner"]')) continue; } catch (e) {}
      t = String(el.textContent == null ? '' : el.textContent).trim();
      if (!t || seen[t]) continue;
      inCard = false;
      try { inCard = !!(el.closest && el.closest('.qb-card')); } catch (e) {}
      if (out.length && !inCard) continue;
      seen[t] = 1;
      out.push({ el: el, text: t, inCard: inCard });
    }
    return out;
  }
  function normTitle(text) { return dropMdPrefix(norm(beforeColon(text))); }

  function setNorm(t) { return norm(beforeColon(t)); }

  function toks(s) { var n = norm(s); return n ? n.split(' ') : []; }
  function commonPrefix(a, b) {
    var i = 0;
    while (i < a.length && i < b.length && a[i] === b[i]) i++;
    return i;
  }
  /* The set's title, or the identity's own label, has to share the start of the page title. This is
     the check that keeps a stale global from putting one lecture's essays under another: the app
     sets window.__haLecPH on the lecture that sets it and leaves it there, so on the next lecture
     it still names the last one. Two shared leading words, or one long distinctive one, is enough
     for a title that continues past the set's title ("Thrombotic thrombocytopenic purpura and
     complement-mediated..." for the TTP set). */
  function agreesWithTitle(set, ident, pn) {
    var p = toks(pn);
    if (!p.length) return false;
    var best = Math.max(commonPrefix(p, set ? toks(beforeColon(set.title)) : []), commonPrefix(p, toks(ident)));
    if (best >= 2) return true;
    return best === 1 && p[0].length >= 6;
  }

  function identFromGlobal(pn) {
    var P = window.__haLecPH, id;
    if (!P || typeof P !== 'object') return null;
    id = P.id;
    if (typeof id !== 'string' || !id) return null;
    if (!DATA || !DATA.map || !Object.prototype.hasOwnProperty.call(DATA.map, id)) return null;
    if (!agreesWithTitle(DATA.sets[DATA.map[id]], id, pn)) {
      logOnce('stale:' + id, 'ha-essays: ignoring __haLecPH.id "' + id + '", which does not match this page title; the title rule decides instead');
      return null;
    }
    return { ident: id, setKey: DATA.map[id], via: '__haLecPH.id' };
  }

  /* Two ways a title can name a set, both equality: the set's own title equals the page title up
     to its first colon, or a label key does (with the set's title still agreeing). Equality, not a
     prefix, on purpose: a page titled "Anticoagulation in pregnancy" must not claim the set or the
     label key "Anticoagulation". Matches are grouped by set; the longest wins, and a tie between
     two sets mounts nothing. */
  function identFromTitle(pn) {
    if (!pn || !DATA || !DATA.map) return null;
    var hits = {}, k, set, setKey, ln, sn, score, label, cur, keys, i, bestKey = null, bestScore = -1, tie = false;
    for (k in DATA.map) {
      if (!Object.prototype.hasOwnProperty.call(DATA.map, k)) continue;
      setKey = DATA.map[k];
      set = DATA.sets[setKey];
      if (!set) continue;
      sn = setNorm(set.title);
      score = 0;
      label = false;
      if (sn && sn === pn) score = sn.length;
      if (/\s/.test(k)) {
        ln = labelNorm(k);
        if (ln && ln === pn && sn && (pn.indexOf(sn) === 0 || sn.indexOf(pn) === 0)) {
          if (ln.length > score) score = ln.length;
          label = true;
        }
      }
      if (!score) continue;
      cur = hits[setKey];
      if (!cur) hits[setKey] = { ident: k, setKey: setKey, score: score, label: label };
      else {
        if (score > cur.score) cur.score = score;
        if (label && !cur.label) { cur.ident = k; cur.label = true; }
      }
    }
    keys = Object.keys(hits);
    for (i = 0; i < keys.length; i++) {
      cur = hits[keys[i]];
      if (cur.score > bestScore) { bestScore = cur.score; bestKey = keys[i]; tie = false; }
      else if (cur.score === bestScore) tie = true;
    }
    if (!bestKey || tie) return null;
    cur = hits[bestKey];
    return { ident: cur.ident, setKey: cur.setKey, via: cur.label ? 'title label' : 'set title' };
  }

  /* A stored global is only evidence if the page itself shows that lecture: some heading on it
     must equal the set's title (or the identity's label). Otherwise it is a leftover from the last
     lecture and is dropped, and the title rule decides. */
  /* The page's own heading must BE this set: some heading the page shows, compared by equality with
     the set's title or with the topic label the set hangs from. Headings only - a stray "Back to
     the bank" is not evidence, and neither is the same words appearing in body text. */
  function headingMatches(set, ident) {
    var cands = titleCandidates(), i, t;
    var sn = set ? setNorm(set.title) : '', ln = labelNorm(ident);
    for (i = 0; i < cands.length; i++) {
      t = normTitle(cands[i].text);
      if (!t) continue;
      if ((sn && t === sn) || (ln && t === ln)) return cands[i];
    }
    return null;
  }

  function confirmGlobal(g, cands) {
    if (!g) return null;
    var set = DATA.sets[g.setKey], sn = set ? setNorm(set.title) : '', ln = labelNorm(g.ident), i, t;
    for (i = 0; i < cands.length; i++) {
      t = normTitle(cands[i].text);
      if (!t) continue;
      if ((sn && t === sn) || (ln && t === ln)) { g.titleEl = cands[i].el; return g; }
    }
    return null;
  }

  function resolveIdentity() {
    if (!DATA || !DATA.map) return null;
    var cands = titleCandidates(), i, m;
    m = confirmGlobal(identFromGlobal(pageNorm()), cands);
    if (m) return m;
    for (i = 0; i < cands.length; i++) {
      m = identFromTitle(normTitle(cands[i].text));
      if (m) { m.titleEl = cands[i].el; return m; }
    }
    return null;
  }

  /* ---- mount ---------------------------------------------------------------
     One rule. The last element on the page whose own text starts with "Back to";
     its parent is the navigation row that holds both buttons; that row's
     previousElementSibling is the last content block. The section goes after the
     content block. Nowhere else, and never inside the row. */
  var MOUNTED = null;   /* {ident, setKey, el, setTitle, labelNorm} */
  var DBG = null;       /* last placement decision, mirrored on window.__haEssaysEndDebug */
  var LOGGED = {};

  function logOnce(id, msg) {
    if (LOGGED[id]) return;
    LOGGED[id] = 1;
    try { console.info(msg); } catch (e) {}
  }

  function backToEl() {
    var all = document.querySelectorAll('button,a,span,div,li,p'), i, j, last = null, el, t, kids, deeper;
    for (i = 0; i < all.length; i++) {
      el = all[i];
      if (el.hasAttribute && el.hasAttribute('data-ha-essays-end')) continue;
      t = String(el.textContent == null ? '' : el.textContent).replace(/^\s+/, '');
      if (!/^Back to/i.test(t)) continue;
      deeper = false;
      kids = el.children;
      for (j = 0; j < kids.length; j++) {
        if (/^Back to/i.test(String(kids[j].textContent == null ? '' : kids[j].textContent).replace(/^\s+/, ''))) { deeper = true; break; }
      }
      if (!deeper) last = el;
    }
    return last;
  }

  function unmount() {
    var olds = document.querySelectorAll('[data-ha-essays-end]'), i;
    for (i = 0; i < olds.length; i++) { if (olds[i].parentNode) olds[i].parentNode.removeChild(olds[i]); }
    MOUNTED = null;
    restorePanel();
    window.__haEssaysEndPage = null;
    try { window.dispatchEvent(new CustomEvent('ha-essays-end', { detail: null })); } catch (e) {}
  }

  /* The mounted identity is still the page's identity when the page title still agrees with it.
     Used only while the identity is momentarily unreadable (a re-render between ticks), so a
     section that is already correct is never torn down and rebuilt. */
  function stillSamePage() {
    if (!MOUNTED || !MOUNTED.el || !MOUNTED.el.isConnected) return false;
    var cands = titleCandidates(), i, pn;
    var sn = setNorm(MOUNTED.setTitle), ln = MOUNTED.labelNorm;
    for (i = 0; i < cands.length; i++) {
      pn = normTitle(cands[i].text);
      if (!pn) continue;
      if ((!!sn && (pn.indexOf(sn) === 0 || sn.indexOf(pn) === 0)) || (!!ln && (pn.indexOf(ln) === 0 || ln.indexOf(pn) === 0))) return true;
    }
    return false;
  }

  function tagOf(el) {
    if (!el) return 'none';
    var c = el.className && typeof el.className === 'string' ? '.' + el.className.split(/\s+/)[0] : '';
    return (el.tagName || '?') + c;
  }
  /* The lecture's own title, the same element identity reads. */
  function lectureTitleEl() {
    var hs = document.querySelectorAll('#root h1,#root h2,main h1,main h2,h1,h2'), i, el, t;
    for (i = 0; i < hs.length; i++) {
      el = hs[i];
      try { if (el.closest && el.closest('header,[role="banner"]')) continue; } catch (e) {}
      t = String(el.textContent == null ? '' : el.textContent).trim();
      if (t) return el;
    }
    return null;
  }
  /* The container that holds the lecture: walk up from the title to the first ancestor that also
     holds the Back row and enough text to be the body, and stop before the app shell. Positional
     placement broke on pages whose Back row sits at the top, so this is structural: whatever the
     row's position, the section is appended to this container as its last child. */
  function containerFor(titleEl, row) {
    if (!titleEl || !row) return null;
    var node = titleEl, p;
    while (node && node.parentElement && node.parentElement !== document.body) {
      p = node.parentElement;
      if (p.id === 'root' || p.tagName === 'MAIN' || p.tagName === 'BODY') return null;
      node = p;
      if (!p.contains(row) || !p.contains(titleEl)) continue;
      if (p === row || p.contains(sec0())) continue;
      if (p.querySelector('footer') || p.querySelector('header.ha-header')) continue;
      if ((p.innerText || '').length < 1000) continue;
      return p;
    }
    return null;
  }
  /* The page's own furniture: on a topic page whose lecture has not been written, the card sits in
     the same column as the disclaimer and the copyright line, and appending to that column put the
     section after the footer. The footer is the element that carries the copyright line; the
     section goes immediately before it, inside the column and below the disclaimer. A page with no
     such line inside its container is left to the old rule, which is the lecture body. */
  function footerAnchor(container) {
    if (!container) return null;
    var all = container.querySelectorAll('*'), i, el, best = null, t;
    for (i = 0; i < all.length; i++) {
      el = all[i];
      if (el.hasAttribute && el.hasAttribute('data-ha-essays-end')) continue;
      t = String(el.textContent == null ? '' : el.textContent);
      if (t.length > 600 || !/All rights reserved/i.test(t)) continue;
      best = el;
    }
    if (!best) return null;
    var p = best.parentElement;
    while (p && p !== container) {
      t = String(p.textContent == null ? '' : p.textContent);
      if (t.length > 600 || !/All rights reserved/i.test(t)) break;
      best = p; p = p.parentElement;
    }
    return best;
  }

  function sec0() { return document.querySelector('[data-ha-essays-end]'); }

  function bodyLen(el) { return el ? String(el.innerText == null ? '' : el.innerText).length : 0; }
  /* The host still holds a heading with this lecture's title, so it is still that lecture. */
  function hostHasTitle(host, titleText) {
    if (!host || !titleText) return false;
    var want = normTitle(titleText), hs = host.querySelectorAll('h1,h2,h3,h4'), i;
    for (i = 0; i < hs.length; i++) { if (normTitle(hs[i].textContent) === want) return true; }
    return false;
  }


  /* When the matched title lives in a lecture card (".qb-card") and that card's parent is not the
     page shell, the inline lecture container is that parent: its children are the lecture's own
     cards and sections, so appending there puts the section at the end of the inline lecture. */
  function containerForTitle(titleEl, row) {
    var card = null;
    try { card = titleEl && titleEl.closest ? titleEl.closest('.qb-card') : null; } catch (e) {}
    if (card && card.parentElement) {
      var p = card.parentElement;
      var shell = (p.id === 'root' || p.tagName === 'MAIN' || p.tagName === 'BODY');
      if (!shell && (!row || !p.contains(row)) && !p.querySelector('footer') && !p.querySelector('header.ha-header')
        && (p.innerText || '').length >= 300) return p;
    }
    return containerFor(titleEl, row);
  }

  /* The panel puts its own "Essay questions" pill on the same page. The one it appends to a topic
     row is a duplicate - that row already has its Lecture button - and only that one is hidden;
     it comes back when the section is torn down. Reversible, and it never touches the panel's own
     state or its tab. */
  /* A row pill is one the panel appended to a topic row: the row also holds that topic's
     "Questions (...)" button and its "Lecture" button. Nothing else in the document qualifies, so
     every other pill the panel makes - on a lecture page, a guideline page, an abstract card - is
     left exactly as the panel made it. If a pill cannot be shown to sit in such a row it is not
     touched: a button that should have stayed visible is worse than one that should have gone. */
  function isRowPill(p) {
    var host = p && p.parentElement;
    if (!host) return false;
    var bs = host.querySelectorAll('button'), i, hasQ = false, hasL = false, t;
    for (i = 0; i < bs.length; i++) {
      if (bs[i] === p) continue;
      t = String(bs[i].textContent || '').trim();
      if (/^Questions\b/.test(t)) hasQ = true;
      else if (t === 'Lecture') hasL = true;
    }
    return hasQ && hasL;
  }
  function suppressPanel() {
    var bs = document.querySelectorAll('[data-ha-essay]'), i, n = 0;
    for (i = 0; i < bs.length; i++) {
      if (!isRowPill(bs[i])) continue;
      n++;
      if (bs[i].getAttribute('data-ha-end-hid') === '1') continue;
      bs[i].setAttribute('data-ha-end-hid', '1');
      bs[i].setAttribute('data-ha-end-prev-display', bs[i].style.display || '');
      bs[i].style.display = 'none';
    }
    window.__haEssaysEndPills = { rowPills: n, at: Date.now() };
  }
  /* "Back to start" inside a tab goes to the tab list; from anywhere else it keeps the app's own
     behaviour, which is Home. The nav's My Tabs control is always in the document - the nav is a
     plain grid with no viewport branch in it - so one click on it opens the list. Only the tab
     card's own button is touched: the same label on the review, lecture and sources screens is a
     different control with a different handler, and those are left alone. */
  /* Where he is decides what Back to start should do, and the app does not expose its view, so the
     screens are read from what they render:
       - a tab card: window.__haTab set and the card's own "questions across" line;
       - a lecture opened from a tab: the app's own "Back to the tab" button;
       - Home: its heading is "Start Here";
       - the My Tabs screen: it renders no nav at all (the nav is drawn only while that screen is
         closed), so there is no My Tabs control to click and the app's own handler runs - which is
         the Home step he asked for.
     A tab screen is sticky: once a tab card or a lecture inside a tab has been on screen, the next
     screen - Review, a search, a lecture - is still his tab until Home or the tab list is shown.
     Anything else leaves the app's own handler alone. */
  var IN_TAB = false;
  function bodyHas(txt) {
    try { return String(document.body.innerText || '').indexOf(txt) >= 0; } catch (e) { return false; }
  }
  function tabCardOnScreen() {
    return !!(window.__haTab && window.__haTab.name) && bodyHas('questions across');
  }
  function backToTabOnScreen() {
    var bs = document.querySelectorAll('button'), i;
    for (i = 0; i < bs.length; i++) if (String(bs[i].textContent || '').trim() === 'Back to the tab') return true;
    return false;
  }
  function homeOnScreen() {
    var hs = document.querySelectorAll('h1,h2,h3'), i;
    for (i = 0; i < hs.length; i++) if (String(hs[i].textContent || '').trim() === 'Start Here') return true;
    return false;
  }
  function refreshTabContext() {
    if (tabCardOnScreen() || backToTabOnScreen()) IN_TAB = true;
    else if (homeOnScreen()) IN_TAB = false;
    return IN_TAB;
  }
  function navButton(label) {
    var bs = document.querySelectorAll('button.nav-pill'), i;
    for (i = 0; i < bs.length; i++) if (String(bs[i].textContent || '').trim() === label) return bs[i];
    return null;
  }
  var BACKBUSY = false;
  function onBackToStart(ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var b = t.closest('button');
    if (!b || String(b.textContent || '').trim() !== 'Back to start') return;
    if (BACKBUSY) return;                    /* never re-enter on the click we make ourselves */
    if (!refreshTabContext()) return;        /* not a tab screen: the app keeps its own behaviour */
    var my = navButton('My Tabs');
    if (!my) return;                         /* the tab list is already open: let the app go Home */
    ev.preventDefault();
    ev.stopPropagation();
    BACKBUSY = true;
    try { my.click(); } catch (e) {} finally { BACKBUSY = false; }
  }

  function restorePanel() {
    var bs = document.querySelectorAll('[data-ha-essay][data-ha-end-hid]'), i;
    for (i = 0; i < bs.length; i++) {
      bs[i].style.display = bs[i].getAttribute('data-ha-end-prev-display') || '';
      bs[i].removeAttribute('data-ha-end-hid');
      bs[i].removeAttribute('data-ha-end-prev-display');
    }
  }


  function mount(id) {
    var rowEl = backToEl();
    var row = rowEl && rowEl.parentElement ? rowEl.parentElement : null;
    var titleEl = (headingMatches(DATA.sets[id.setKey], id.ident) || {}).el || id.titleEl || lectureTitleEl();
    var container = containerForTitle(titleEl, row);
    var titleText = titleEl ? String(titleEl.textContent || '').trim() : '';
    /* Fail closed. No Back row, no body of lecture text, or a container that does not show this
       lecture's own title means this is not a lecture page: mount nothing rather than risk a
       section on the wrong page. */
    if (!row) {
      DBG = { path: 'none', reason: 'no-back-row', ident: id.ident, at: new Date().toISOString() };
      window.__haEssaysEndDebug = DBG;
      logOnce('noback:' + id.ident, 'ha-essays: no "Back to" row on this page, so no essay section was placed');
      return;
    }
    var set = DATA.sets[id.setKey];
    /* The page's OWN heading must be the topic or lecture this set belongs to. Not "somewhere in
       the container's text" - that check compared the container with the element it had just
       picked, so it was always true. A page whose heading is not this set's title (or the topic
       label it hangs from) gets nothing: "Back to the bank" on the flags screen starts with
       "Back to" and was enough to mount a lecture's essays there. */
    var headHit = headingMatches(set, id.ident);
    if (!headHit) {
      DBG = { path: 'none', reason: 'heading-mismatch', ident: id.ident, heading: String((lectureTitleEl() || {}).textContent || '').slice(0, 60), at: new Date().toISOString() };
      window.__haEssaysEndDebug = DBG;
      logOnce('head:' + id.ident, 'ha-essays: no heading on this page is this set, so no essay section was placed');
      return;
    }
    if (!container || bodyLen(container) < 1000 || !hostHasTitle(container, titleText)) {
      DBG = { path: 'none', reason: 'no-lecture-body', ident: id.ident, container: tagOf(container), title: titleText.slice(0, 40), at: new Date().toISOString() };
      window.__haEssaysEndDebug = DBG;
      logOnce('nobody:' + id.ident, 'ha-essays: this page does not carry a lecture body for "' + id.ident + '", so no essay section was placed');
      return;
    }
    var sec = document.createElement('section');
    sec.className = 'ha-essays-end';
    sec.setAttribute('data-ha-essays-end', '1');
    sec.setAttribute('data-ha-essays-ident', id.ident);
    sec.innerHTML = renderFor(set);          /* filled at creation: no spinner, no later fill */
    sec.addEventListener('click', onClick);
    var foot = footerAnchor(container);
    if (container && foot && foot.parentNode === container) {
      /* a page column that also holds the copyright line: sit above the footer, below the disclaimer */
      container.insertBefore(sec, foot);
      DBG = { path: 'before-footer', ident: id.ident, container: tagOf(container), foot: tagOf(foot), title: tagOf(titleEl), pack: window.__haEssaysEndPack || DIAGLOG.index, at: new Date().toISOString() };
    } else if (container) {
      container.appendChild(sec);
      DBG = { path: 'container', ident: id.ident, container: tagOf(container), title: tagOf(titleEl), row: tagOf(row), pack: window.__haEssaysEndPack || DIAGLOG.index, at: new Date().toISOString() };
    } else if (row && row.previousElementSibling && row.parentNode) {
      /* The old positional rule, kept only for a page whose container cannot be identified. */
      var anchor = row.previousElementSibling;
      anchor.parentNode.insertBefore(sec, anchor.nextSibling);
      DBG = { path: 'row', ident: id.ident, anchor: tagOf(anchor), pack: window.__haEssaysEndPack || DIAGLOG.index, at: new Date().toISOString() };
    } else {
      logOnce('nomount:' + id.ident, 'ha-essays: no lecture container and no "Back to" row on this page, so no essay section was placed');
      DBG = { path: 'none', ident: id.ident, at: new Date().toISOString() };
      window.__haEssaysEndDebug = DBG;
      return;
    }
    window.__haEssaysEndDebug = DBG;
    /* Read by the panel so it can drop its own "Essay questions" button on pages the section
       has taken over. Null whenever no section is on the page, so a topic row never loses its
       only way in. */
    window.__haEssaysEndPage = { ident: id.ident, setKey: id.setKey, path: DBG.path };
    try { window.dispatchEvent(new CustomEvent('ha-essays-end', { detail: window.__haEssaysEndPage })); } catch (e) {}
    MOUNTED = { ident: id.ident, setKey: id.setKey, el: sec, setTitle: set ? set.title : '', titleText: titleText, labelNorm: labelNorm(id.ident) };
  }

  function tick() {
    try {
      ensure();
      suppressPanel();
      refreshTabContext();
      ensureTabs();
      var id = resolveIdentity();
      if (!id) {
        if (MOUNTED && !stillSamePage()) unmount();
        return;
      }
      /* z1080: while the essay pop-up shows this section it sits in the pop-up, not the lecture */
      if (MOUNTED && MOUNTED.el && MOUNTED.el.isConnected && !(MOUNTED.el.closest && MOUNTED.el.closest('[data-ha-essay-pop]'))) {
        var host = MOUNTED.el.parentElement;
        if (!host || bodyLen(host) < 1000 || !hostHasTitle(host, MOUNTED.titleText)) { unmount(); return; }
      }
      if (MOUNTED && MOUNTED.ident === id.ident && MOUNTED.el && MOUNTED.el.isConnected) { suppressPanel(MOUNTED.el); return; }
      unmount();
      mount(id);
      if (MOUNTED) suppressPanel(MOUNTED.el);
    } catch (e) {
      logOnce('tick:' + String((e && e.message) || e), 'ha-essays: ' + String((e && e.message) || e));
    }
  }

  var LOADTRIED = 0;
  function ensure() {
    if (DATA || LOADING) return;
    if (Date.now() - LOADTRIED < 15000) return;
    LOADTRIED = Date.now();
    load().then(function () { window.__haEssaysEndPack = DIAGLOG.index; tick(); }, function (e) {
      logOnce('load:' + String((e && e.message) || e), 'ha-essays: the essay pack could not be opened just now (' + String((e && e.message) || e) + ')');
    });
  }

  /* ---- render -------------------------------------------------------------
     Question and its marks/minutes always visible; the model answer, the marking
     guidance and the references sit behind a button, closed on arrival. Each essay
     owns its own button; one control at the top opens or closes all of them. */
  var CSS = '.ha-essays-end{max-width:100%;box-sizing:border-box;margin:26px 0 10px;padding:16px 14px;'
    + 'border:1px solid rgba(0,0,0,.14);border-radius:12px;background:#fff;color:#17222b;'
    + 'font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;white-space:normal;overflow-wrap:anywhere}'
    + '.ha-essays-end *{max-width:100%;box-sizing:border-box;overflow-wrap:anywhere;white-space:normal}'
    + '.ha-essays-end [hidden]{display:none}'
    + '.ha-essays-end .ha-eyebrow{font-size:11px;line-height:1.4;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#0f6f6c}'
    + '.ha-essays-end h3{margin:4px 0 6px;font-size:19px;line-height:1.3;font-weight:600}'
    + '.ha-essays-end .ha-lead{margin:0 0 14px;opacity:.78}'
    + '.ha-essays-end .ha-tools{margin:0 0 16px}'
    + '.ha-essays-end .ha-btn{display:inline-block;min-height:42px;padding:9px 16px;border:1px solid #efc9cc;'
    + 'border-radius:12px;background:#fffafa;color:#b3141f;cursor:pointer;text-align:center;'
    + 'font:700 14.5px/18px "Atkinson Hyperlegible",Lexend,Verdana,"Trebuchet MS",sans-serif;'
    + 'box-shadow:0 2px 6px rgba(0,0,0,.07);-webkit-appearance:none;appearance:none}'
    + '.ha-essays-end .ha-btn:hover{background:#fff}'
    + '.ha-essays-end .ha-btn:active{transform:translateY(1px)}'
    + '.ha-essays-end .ha-btn:focus-visible{outline:3px solid rgba(179,20,31,.35);outline-offset:2px}'
    + '.ha-essays-end .ha-group{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:baseline;justify-content:space-between;'
    + 'margin:22px 0 10px;font-size:17px;line-height:1.3;font-weight:700}'
    + '.ha-essays-end .ha-group span{font-size:12px;line-height:1.6;font-weight:500;color:#0f6f6c}'
    + '.ha-essays-end article{margin:0 0 18px;padding:12px;border:1px solid rgba(0,0,0,.12);border-radius:10px;background:#fff}'
    + '.ha-essays-end h5{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:baseline;justify-content:space-between;'
    + 'margin:0 0 8px;font-size:15px;line-height:1.4;font-weight:600}'
    + '.ha-essays-end .ha-meta{font-size:12px;line-height:1.6;font-weight:500;color:#0f6f6c}'
    + '.ha-essays-end p{margin:8px 0}'
    + '.ha-essays-end .ha-ask{font-weight:600}'
    + '.ha-essays-end .ha-answer{margin-top:12px}'
    + '.ha-essays-end .ha-block{margin:10px 0 0}'
    + '.ha-essays-end .ha-label{font-size:11px;line-height:1.4;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#0f6f6c}'
    + '.ha-essays-end ul,.ha-essays-end ol{margin:6px 0 0;padding-left:18px}'
    + '.ha-essays-end li{margin:4px 0}'
    + '.ha-essays-end .ha-kind{font-weight:600}'
    + '.ha-essays-end .ha-empty{margin:0 0 14px;opacity:.7}';

  /* Replace, do not skip: an older build's stylesheet can already be on the page (a deploy that
     swaps the script mid-session), and its rules would otherwise style this markup wrongly. */
  var EDU_CSS = '.ha-edu-list{display:flex;flex-direction:column;gap:8px;margin:0 0 14px}'
    + '.ha-edu-set{display:block;width:100%;box-sizing:border-box;text-align:left;white-space:normal;'
    + 'word-break:break-word;overflow-wrap:anywhere;font:600 13.5px/1.35 inherit;color:var(--ds-teal,#0f6b52);'
    + 'background:var(--surface,#fff);border:1px solid var(--ds-hairline,#d9dde3);border-radius:10px;'
    + 'padding:10px 12px;cursor:pointer}'
    + '.ha-edu-set:active,.ha-edu-set:hover{border-color:var(--ds-teal,#0f6b52)}'
    + '.ha-edu-set:focus-visible{outline:2px solid var(--ds-teal,#0f6b52);outline-offset:1px}';

  /* The tab body takes the app's own look: the app's qb-card, qb-stem and qb-toggle classes and its
     colour variables. These rules only lay out what the app has no class for: the question header
     line, the answer blocks and their labels. No box, background or font is set on the body. */
  var TAB_CSS = '[data-ha-ash-body]{display:block;width:100%;max-width:720px;margin:0 0 16px}'
    + '[data-ha-ash-body] [hidden]{display:none}'
    + '[data-ha-ash-body] .ha-q{margin:0 0 12px}'
    + '[data-ha-ash-body] .ha-qh{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:baseline;justify-content:space-between;margin:0 0 8px;font-size:15px}'
    + '[data-ha-ash-body] .ha-meta{font-size:12px;font-weight:500;color:var(--ds-teal)}'
    + '[data-ha-ash-body] .ha-answer{margin-top:12px;padding-top:10px;border-top:1px solid var(--ds-hairline)}'
    + '[data-ha-ash-body] .ha-block{margin:10px 0 0}'
    + '[data-ha-ash-body] .ha-label{font-size:11px;line-height:1.4;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--ds-teal)}'
    + '[data-ha-ash-body] .ha-answer p{margin:8px 0}'
    + '[data-ha-ash-body] ul,[data-ha-ash-body] ol{margin:6px 0 0;padding-left:20px}'
    + '[data-ha-ash-body] li{margin:4px 0}'
    + '[data-ha-ash-body] .ha-kind{font-weight:600}'
    + '[data-ha-ash-body] *{overflow-wrap:anywhere}'
    /* the essays panel puts its own Essay questions pill beside any Lecture button; inside our body that
       pill duplicates our own tab, so it is hidden here and only here */
    + '[data-ha-ash-body] [data-ha-essay],[data-ha-ash-body] [data-ha-abstract]{display:none!important}';

  function styleOnce() {
    var st = document.getElementById('ha-essays-end-style');
    if (!st) {
      st = document.createElement('style');
      st.id = 'ha-essays-end-style';
      (document.head || document.documentElement).appendChild(st);
    }
    if (st.textContent !== CSS + EDU_CSS + TAB_CSS) st.textContent = CSS + EDU_CSS + TAB_CSS;
  }

  var SEQ = 0;
  function ul(label, items) {
    if (!items || !items.length) return '';
    return '<div class="ha-block"><div class="ha-label">' + esc(label) + '</div><ul>'
      + items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>';
  }
  /* A reference has to print something usable even when it carries no cite. The families in the pack
     use different shapes: {cite, ...} in the SAP sets, {label, doi, pmcid, verified} in the Education
     sets (ten of ten in ash26-09), plain strings in the older ones. esc(null) is an empty string, so
     a ref without a cite printed as a bare "Source." with nothing after it.
     Order: cite, then label, then the string itself, then the identifiers, then the kind; a ref that
     carries none of those says so rather than printing an empty line. */
  function refText(r) {
    if (r == null) return '';
    /* the typeof test comes first: a plain string has no .cite, and a string ref would print empty */
    var t = (typeof r === 'string') ? r : (r.cite || r.label || '');
    if (!t && typeof r === 'object') {
      if (r.doi) t = 'doi:' + r.doi;
      else if (r.pmcid) t = r.pmcid;
      else if (r.page) t = 'p. ' + r.page;
      else if (r.source) t = r.source;
    }
    return String(t || '');
  }
  function refList(items) {
    if (!items || !items.length) return '';
    return '<div class="ha-block"><div class="ha-label">References</div><ol>'
      + items.map(function (r) {
        var txt = refText(r);
        var obj = r && typeof r === 'object';
        var kind = (obj && r.kind) ? String(r.kind) : 'Source';
        var claim = (obj && r.claim) ? String(r.claim) : '';
        if (!txt) return '<li><span class="ha-kind">Source</span> not stated in this set</li>';
        return '<li><span class="ha-kind">' + esc(kind) + '.</span> ' + esc(txt) + (claim ? ': ' + esc(claim) : '') + '</li>';
      }).join('') + '</ol></div>';
  }
  function question(q, kind) {
    var meta = [], n = ++SEQ, ans = 'ha-ans-' + n, btn = 'ha-btn-' + n, out = '<article>';
    if (q.marks) meta.push(q.marks + ' marks');
    if (q.minutes) meta.push(q.minutes + ' min');
    out += '<h5><span class="ha-kind">' + (kind === 'long' ? 'Long essay' : 'Short essay') + ' ' + esc(q.n || '') + '</span>'
      + (meta.length ? '<span class="ha-meta">' + esc(meta.join(' \u00b7 ')) + '</span>' : '') + '</h5>';
    if (q.stem) out += '<p>' + esc(q.stem) + '</p>';
    out += '<p class="ha-ask">' + esc(q.ask) + '</p>';
    out += '<div class="ha-tools"><button type="button" class="ha-btn" id="' + btn + '" data-ha-toggle aria-expanded="false" aria-controls="' + ans + '">Show answer</button></div>';
    out += '<div class="ha-answer" id="' + ans + '" role="region" aria-labelledby="' + btn + '" hidden>';
    if (q.model) {
      out += '<div class="ha-block"><div class="ha-label">Model answer</div>'
        + String(q.model).split(/\n\n+/).map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') + '</div>';
    }
    out += ul('Mark scheme: a good answer must contain', q.must);
    out += ul('Credit for', q.credit);
    out += ul('Lose marks for', q.avoid);
    out += refList(q.refs);
    return out + '</div></article>';
  }
  function counts(sN, lN) {
    var s = sN + ' short essay' + (sN === 1 ? '' : 's');
    var l = lN + ' long essay' + (lN === 1 ? '' : 's');
    if (sN && lN) return s + ' and ' + l + '.';
    if (sN) return s + '. This set has no long essays.';
    return l + '. This set has no short essays.';
  }
  function group(label, kind, list, n) {
    var h = '<h4 class="ha-group">' + esc(label) + '<span>' + n + ' question' + (n === 1 ? '' : 's') + '</span></h4>';
    if (!n) return h + '<p class="ha-empty">No ' + kind + ' essays in this set.</p>';
    return h + list.map(function (q) { return question(q, kind); }).join('');
  }
  /* ---- ASH Education list -------------------------------------------------
     The education sets have no route of their own: the only way in is the pill the panel puts on
     that abstract's card in Conference Updates, which a student cannot find unless he already knows
     the paper. This adds a chip beside the ASH-SAP one on the Review screen and a panel that lists
     every education set by edition, newest first, labelled with the article's own title. Opening one
     replaces whatever the panel was showing. Additive: nothing here mounts, hides, repairs or
     navigates anything else, and if the pack holds no education sets the chip is never created.
     Which sets: the pack's own surface field. A real set (ash26-09, written 21 December 2026) carries
     surface:"education", edition:"ASH Education Program 2026", key/setKey/lectureKey:"ash26-09" and
     title = the article's own title, so the filter reads surface and matches educ/conf, and the
     edition is the four-digit year inside that edition label. The key shape (ash<yy>-<nn>, the way
     the SAP chapters are sap<edition>-<chapter>) is only the fallback for a set that carries no
     surface field; it is never consulted when the field is there. Left out on purpose: sap* sets
     (the SAP list owns those) and the md1 and md2 identities, which are lectures, not sets. */
  var EDUCHIP = 'Show ASH Education essays';
  var EDUOPEN = null, EDUDATA = null;

  /* The set's OWN surface, per set. Reading one value for the whole pack made the list depend on
     where a set sat in pack order: whichever surface-carrying set came last decided every set. */
  function isEduSet(set, k) {
    if (set && typeof set === 'object') {
      var names = ['surface', 'kind', 'family', 'track', 'series'], i, v;
      for (i = 0; i < names.length; i++) {
        v = set[names[i]];
        if (typeof v === 'string' && /educ|conf/i.test(v)) return true;
      }
    }
    return /^ash\d{2}-/.test(String(k || ''));
  }
  /* The year, in this order: the set's own edition label, the ash<yy>- key, a four-digit year
     anywhere else in the key, then the set's own dates. A conference set with no edition field and
     a key that is not ash<yy>- used to fall through to empty and disappear from the list. */
  function eduYear(s) {
    var t = String(s || ''), m;
    m = /(?:^|[^a-z0-9])ash(\d{2})-/.exec(t);
    if (m) return '20' + m[1];
    m = /(19|20)\d{2}/.exec(t);
    return m ? m[0] : '';
  }
  /* The year in the pack's own map key, for a set whose set key carries none: the education and
     conference rows are mapped under data/ash26-02-... while the set itself may be keyed otherwise. */
  function eduYearFromMap(setKey) {
    var m = DATA && DATA.map, k, y, best = '';
    if (!m) return '';
    for (k in m) {
      if (!Object.prototype.hasOwnProperty.call(m, k)) continue;
      if (m[k] !== setKey) continue;
      y = eduYear(k);
      if (y && (!best || y > best)) best = y;
    }
    return best;
  }
  function eduEdition(set, k) {
    var key = String(k || ''), m, d;
    var e = set && set.edition != null ? String(set.edition) : '';
    m = /(19|20)\d{2}/.exec(e);
    if (m) return m[0];
    m = eduYear(key);
    if (m) return m;
    m = eduYearFromMap(k);
    if (m) return m;
    d = set && (set.updated || set.published || set.date || (set.article && set.article.published));
    return eduYear(d);
  }
  function eduSets(D) {
    var sets = (D && D.sets) || {}, out = [], k, y;
    for (k in sets) {
      if (!Object.prototype.hasOwnProperty.call(sets, k)) continue;
      if (!isEduSet(sets[k], k)) continue;
      y = eduEdition(sets[k], k);
      if (!y) continue;
      out.push({ key: k, edition: y, title: String((sets[k] && sets[k].title) || k) });
    }
    out.sort(function (a, b) {
      if (a.edition !== b.edition) return a.edition < b.edition ? 1 : -1;
      return a.key < b.key ? -1 : (a.key > b.key ? 1 : 0);
    });
    return out;
  }
  function renderEduIndex(D) {
    var list = eduSets(D), i, j, ed = null, n, h;
    if (!list.length) return '<p class="ha-lead">No ASH Education sets are in the bank on this device yet.</p>';
    h = '<div class="ha-eyebrow">ASH Education</div><h3>Essay questions by paper</h3>';
    for (i = 0; i < list.length; i++) {
      if (list[i].edition !== ed) {
        if (ed !== null) h += '</div>';
        ed = list[i].edition; n = 0;
        for (j = 0; j < list.length; j++) if (list[j].edition === ed) n++;
        h += '<h4 class="ha-group">Edition ' + esc(ed) + '<span>' + n + (n === 1 ? ' paper' : ' papers') + '</span></h4><div class="ha-edu-list">';
      }
      h += '<button type="button" class="ha-edu-set" data-ha-edu-open="' + esc(list[i].key) + '">' + esc(list[i].title) + '</button>';
    }
    if (ed !== null) h += '</div>';
    return h;
  }
  function paintEduSet(set) {
    if (!EDUOPEN) return;
    EDUOPEN.innerHTML = '<div data-ha-ashedu-body="1">' + renderFor(set) + '</div>'
      + '<div class="ha-tools"><button type="button" class="ha-btn" data-ha-edu-back="1">Back to the list</button></div>';
  }
  function openEduSet(key) {
    var p = EDUOPEN;
    if (!p) return;
    if (EDUDATA && EDUDATA.sets && EDUDATA.sets[key]) { paintEduSet(EDUDATA.sets[key]); return; }
    p.innerHTML = '<p class="ha-lead">Loading the set...</p>';
    load().then(function (D) {
      EDUDATA = D;
      if (!EDUOPEN) return;
      var set = D && D.sets ? D.sets[key] : null;
      if (!set) { EDUOPEN.innerHTML = '<p class="ha-lead">That set is not in the bank on this device yet.</p>'; return; }
      paintEduSet(set);
    }, function () {
      if (EDUOPEN) EDUOPEN.innerHTML = '<p class="ha-lead">The essay bank could not be opened just now. Sign in on the site and try again.</p>';
    });
  }
  /* ---- ASH-SAP and ASH Education are tabs in the Review row, in the row's own design ----
     z1057. The z1056 tabs had two faults, both seen on the live site:
       1. The list's buttons were dead. The one click listener in this file is bound to the
          lecture end-section only, so a chapter or paper button inside the tab body did nothing:
          the tab showed titles and pressing one never showed the questions.
       2. The body was put inside the row's header (the flex line that holds "Back to start"),
          and only that header's later children were hidden, of which there are none. So the
          app's own search, subtabs and topic list stayed on screen under it, and the body was
          drawn with the lecture end-section's white box and system font, not the Review design.
     Now the body sits after the header in the screen's own column, the app's body beneath it is
     hidden while one of these tabs is on and restored when an app tab is pressed, the body owns
     its click listener, and the markup is the Review screen's own: qb-toggle subtabs, a qb-stem
     count line, topic-card buttons, and qb-card questions in the lecture layout.
     Headings are role="heading" divs on purpose: the lecture identity reader looks at h1-h4,
     and a real heading here could make it mount the lecture end-section on the Review screen. */
  var TABDEF = { sap: 'ASH-SAP', edu: 'ASH Education' };
  var OUR = { kind: null, panel: null, hidden: [], stripped: [], view: 'list', setKey: null, year: null, sub: 'lecture', sapEd: null };
  var CARD = 'padding:14px 16px;text-align:left;cursor:pointer;width:100%';

  function tabRowEl() {
    var bs = document.querySelectorAll('button'), i;
    for (i = 0; i < bs.length; i++) if (String(bs[i].textContent || '').trim() === 'Adult haematology') return bs[i].parentElement;
    return null;
  }
  function tabStyle(on) {
    return 'padding:6px 12px;font-size:13px;white-space:nowrap;'
      + 'border-color:' + (on ? 'var(--ds-teal)' : 'var(--ds-hairline)') + ';'
      + 'background:' + (on ? 'var(--accent-soft,#b3141f0f)' : 'var(--surface,#fff)') + ';'
      + 'color:var(--ds-teal);font-weight:' + (on ? 700 : 600);
  }
  function subStyle(on) {
    return 'padding:4px 10px;font-size:12px;white-space:nowrap;'
      + 'border-color:' + (on ? 'var(--ds-teal)' : 'var(--ds-hairline)') + ';'
      + 'background:' + (on ? 'var(--accent-soft,#b3141f0f)' : 'var(--surface,#fff)') + ';'
      + 'color:var(--ds-teal);font-weight:' + (on ? 700 : 500);
  }
  function makeTab(kind) {
    var b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('data-ha-ash-tab', kind);
    b.textContent = TABDEF[kind];
    b.className = 'qb-toggle' + (OUR.kind === kind ? ' on' : '');
    b.style.cssText = tabStyle(OUR.kind === kind);
    b.addEventListener('click', function (ev) { ev.preventDefault(); selectTab(kind); });
    return b;
  }
  /* The header is the row's parent (Back to start, the bold title, the row); the column it sits in
     holds the app's body: search, subtab row, count line and topic list. */
  function headerOf(row) { return row ? row.parentElement : null; }
  function columnOf(row) { var h = headerOf(row); return h ? h.parentElement : null; }

  /* While one of ours is on, the app's selected tab is drawn as unselected. What is changed is
     recorded so it can be put back exactly; React never sees the change because its own state
     still names that tab, so without the record the tab would stay unselected after we close. */
  function stripAppOn(row) {
    var all = row.querySelectorAll('button'), i, b;
    for (i = 0; i < all.length; i++) {
      b = all[i];
      if (b.hasAttribute('data-ha-ash-tab') || !b.classList.contains('on')) continue;
      OUR.stripped.push([b, b.className, b.style.cssText]);
      b.classList.remove('on');
      b.style.borderColor = 'var(--ds-hairline)';
      b.style.background = 'var(--surface,#fff)';
      b.style.fontWeight = 600;
    }
  }
  function restoreAppOn() {
    var i, r;
    for (i = 0; i < OUR.stripped.length; i++) {
      r = OUR.stripped[i];
      try { if (r[0].isConnected) { r[0].className = r[1]; r[0].style.cssText = r[2]; } } catch (e) {}
    }
    OUR.stripped = [];
  }
  function syncTabs() {
    var row = tabRowEl(), i, b, on;
    if (!row) return;
    var mine = row.querySelectorAll('[data-ha-ash-tab]');
    for (i = 0; i < mine.length; i++) {
      b = mine[i];
      on = b.getAttribute('data-ha-ash-tab') === OUR.kind;
      b.className = 'qb-toggle' + (on ? ' on' : '');
      b.style.cssText = tabStyle(on);
    }
    if (OUR.kind) stripAppOn(row);
  }
  /* Hide every app element in the column after the header. Re-run on each tick so an element the
     app adds while our tab is on is hidden too; each is recorded once and restored on close. */
  function hideAppBody(row) {
    var head = headerOf(row), n = head ? head.nextSibling : null;
    while (n) {
      if (n.nodeType === 1 && n !== OUR.panel && !n.hasAttribute('data-ha-ash-body') && n.getAttribute('data-ha-ash-hid') !== '1') {
        n.setAttribute('data-ha-ash-hid', '1');
        OUR.hidden.push([n, n.style.display]);
        n.style.display = 'none';
      }
      n = n.nextSibling;
    }
  }
  function restoreAppBody() {
    var i, n;
    for (i = 0; i < OUR.hidden.length; i++) {
      n = OUR.hidden[i][0];
      try { n.style.display = OUR.hidden[i][1] || ''; n.removeAttribute('data-ha-ash-hid'); } catch (e) {}
    }
    OUR.hidden = [];
  }
  function closeTabs() {
    OUR.kind = null; OUR.view = 'list'; OUR.setKey = null;
    if (OUR.panel && OUR.panel.parentNode) OUR.panel.parentNode.removeChild(OUR.panel);
    restoreAppBody();
    restoreAppOn();
    syncTabs();
  }
  function placePanel(row) {
    var head = headerOf(row), col = columnOf(row);
    if (!head || !col) return false;
    if (!OUR.panel) {
      OUR.panel = document.createElement('div');
      OUR.panel.setAttribute('data-ha-ash-body', '1');
      OUR.panel.addEventListener('click', onTabClick);
    }
    if (OUR.panel.parentNode !== col || OUR.panel.previousSibling !== head) col.insertBefore(OUR.panel, head.nextSibling);
    hideAppBody(row);
    return true;
  }
  function paint() {
    if (!OUR.panel || !OUR.kind) return;
    if (!DATA || !DATA.sets) { OUR.panel.innerHTML = '<p class="qb-stem" style="margin:0 0 12px">Opening the essay bank...</p>'; return; }
    if (OUR.view === 'set' && OUR.setKey && (DATA.sets[OUR.setKey] || lectOf(OUR.setKey))) OUR.panel.innerHTML = renderTabSet(OUR.setKey, DATA.sets[OUR.setKey] || null);
    else { OUR.view = 'list'; OUR.panel.innerHTML = OUR.kind === 'sap' ? renderSapIndex(DATA) : renderEduIndex2(DATA); }
  }
  function selectTab(kind) {
    var row = tabRowEl();
    if (!row) return;
    /* pressing the tab that is already on goes back to its list, as the app's own tabs do */
    OUR.kind = kind; OUR.view = 'list'; OUR.setKey = null;
    if (kind !== 'edu') OUR.year = null;
    if (!placePanel(row)) return;
    syncTabs();
    paint();
    if (!DATA || !DATA.sets) {
      load().then(function () { if (OUR.kind === kind) paint(); }, function () {
        if (OUR.kind === kind && OUR.panel) OUR.panel.innerHTML = '<p class="qb-stem" style="margin:0 0 12px">The essay bank could not be opened just now. Sign in on the site and try again.</p>';
      });
    }
  }
  /* An app tab pressed while ours is on: give the app its own state back before React handles the
     click, so the tab it selects (the same one or another) is drawn correctly. Capture phase, so
     this runs ahead of React's root listener. */
  function onAppTabPress(ev) {
    if (!OUR.kind) return;
    var t = ev.target, b = t && t.closest ? t.closest('button') : null;
    if (!b || b.hasAttribute('data-ha-ash-tab')) return;
    var row = tabRowEl();
    if (!row || b.parentElement !== row) return;
    closeTabs();
  }

  /* z1068: one name per chapter or paper, so a lecture and its essays meet even when one is
     filed as data/ash24-01-x and the other as ash24-01-x, or as sap8-01 and sap8-1. */
  function canon(k) {
    var s = String(k == null ? '' : k).replace(/^data\//, ''), m = /^sap(\d+)-0*(\d+)$/.exec(s), a;
    if (m) return 'sap' + m[1] + '-' + m[2];
    /* z1076: an ASH Education paper is its year and number: the app calls it ash24-01, the
       lectures and essays ash24-01-aml-mrd, and both are the same paper. */
    a = /^ash(\d{2})-0*(\d+)(?:-.*)?$/.exec(s);
    return a ? 'ash' + a[1] + '-' + a[2] : s;
  }
  var LCANON = null, LSRC = null;
  /* z1074: build again whenever the app's data has grown since the last build, so papers whose
     questions arrive after the bank first opened still get their lecture and essays. */
  var LASTDN = -1;
  function ensureDerived() {
    if (!DATA) return;
    var D = window.__D, n = 0, k;
    if (D && typeof D === 'object') for (k in D) if (Object.prototype.hasOwnProperty.call(D, k)) n++;
    if (n === LASTDN) return;
    LASTDN = n;
    try { if (derive(DATA.sets, DATA.lectures)) LSRC = null; } catch (e) {}
  }
  function normT(t) {
    return String(t == null ? '' : t).toLowerCase().replace(/&/g, ' and ').replace(/\([^)]*\)/g, ' ')
      .replace(/^\s*(lecture|chapter|ch)\s*\d+\s*[:.\-]?\s*/, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }
  window.__haEssaysEndLoad = function () { return load().then(function (D) { ensureDerived(); return D; }); };
  window.__haLectureHTML = function (k) {
    if (!DATA) return '';
    ensureDerived();
    var l = lectOf(k);
    return l ? renderLecture(l) : '';
  };
  window.__haLectureByTitle = function (t) {
    if (!DATA || !DATA.lectures) return null;
    ensureDerived();
    var n = normT(t), lx = DATA.lectures, k;
    if (!n) return null;
    for (k in lx) if (Object.prototype.hasOwnProperty.call(lx, k) && lx[k] && normT(lx[k].title) === n) return { key: k, title: lx[k].title, html: renderLecture(lx[k]) };
    return null;
  };
  function lectOf(k) {
    ensureDerived();
    var lx = DATA && DATA.lectures;
    if (!lx) return null;
    if (lx[k]) return lx[k];
    if (LSRC !== lx) { LSRC = lx; LCANON = {}; for (var q in lx) if (Object.prototype.hasOwnProperty.call(lx, q)) LCANON[canon(q)] = lx[q]; }
    return LCANON[canon(k)] || null;
  }
  function setCounts(s, key) {
    var sN = s && s.short ? s.short.length : 0, lN = s && s.long ? s.long.length : 0, out = [];
    if (key && lectOf(key)) out.push('Lecture');
    if (sN) out.push(sN + ' short essay' + (sN === 1 ? '' : 's'));
    if (lN) out.push(lN + ' long essay' + (lN === 1 ? '' : 's'));
    if (out.length === 1 && out[0] === 'Lecture') return 'Lecture; essay questions not written yet';
    return out.length ? out.join(', ') : 'Questions not written yet';
  }
  function cardBtn(key, title, sub, s) {
    return '<button type="button" class="qb-toggle" style="' + CARD + '" data-ha-edu-open="' + esc(key) + '">'
      + '<b>' + esc(title) + '</b><br><span style="font-size:12.5px;opacity:.8">' + esc(sub) + '</span><br>'
      + '<span style="font-size:12px;opacity:.7">' + esc(setCounts(s, key)) + '</span></button>';
  }
  function groupHead(t) { return '<div role="heading" aria-level="3" style="margin:10px 0 0;font-size:15px;font-weight:700">' + esc(t) + '</div>'; }
  var LEAD = ', laid out the same way: a lecture first where one is written, then short and long essays with the model answer, mark scheme and references behind a button. Reading only. Your questions and progress are untouched.';

  function sapSets(D) {
    var sets = (D && D.sets) || {}, lx = (D && D.lectures) || {}, out = [], seen = {}, k, s, m, surf;
    for (k in sets) {
      if (!Object.prototype.hasOwnProperty.call(sets, k)) continue;
      s = sets[k];
      surf = String((s && s.surface) || '').toLowerCase();
      m = /^sap(\d+)-(\d+)$/.exec(k);
      if (surf !== 'sap' && !(m && !surf)) continue;
      m = m || /sap(\d+)-(\d+)/.exec(k);
      seen[k] = 1; seen[canon(k)] = 1;
      out.push({ key: k, ed: m ? Number(m[1]) : 0, chapter: m ? Number(m[2]) : 0, title: String((s && s.title) || (lx[k] && lx[k].title) || k).replace(/^.*?chapter\s*\d+\s*:\s*/i, ''), set: s });
    }
    /* a chapter that has a lecture and no essay set yet still lists, so its lecture can be read */
    for (k in lx) {
      if (!Object.prototype.hasOwnProperty.call(lx, k) || seen[k] || seen[canon(k)]) continue;
      m = /^sap(\d+)-(\d+)$/.exec(k);
      if (!m) continue;
      out.push({ key: k, ed: Number(m[1]), chapter: Number(m[2]), title: String(lx[k].title || k), set: null });
    }
    out.sort(function (a, b) { return (b.ed - a.ed) || (a.chapter - b.chapter) || (a.key < b.key ? -1 : 1); });
    return out;
  }
  function edName(n) { return n === 1 ? '1st' : n === 2 ? '2nd' : n === 3 ? '3rd' : n + 'th'; }
  function renderSapIndex(D) {
    var all = sapSets(D), eds = [], i, h = '', ed, list;
    if (!all.length) return '<p class="qb-stem" style="margin:0 0 12px">No ASH-SAP chapters are in the bank on this device yet.</p>';
    for (i = 0; i < all.length; i++) if (eds.indexOf(all[i].ed) < 0) eds.push(all[i].ed);
    ed = OUR.sapEd != null && eds.indexOf(OUR.sapEd) >= 0 ? OUR.sapEd : eds[0];
    OUR.sapEd = ed;
    if (eds.length > 1) {
      h += '<div style="height:1px;background:var(--ds-hairline);width:100%;margin:2px 0 6px"></div><div style="display:flex;gap:6px;flex-wrap:wrap;width:100%;margin:0 0 4px">';
      for (i = 0; i < eds.length; i++) h += '<button type="button" class="qb-toggle' + (eds[i] === ed ? ' on' : '') + '" data-ha-ash-saped="' + eds[i] + '" style="' + subStyle(eds[i] === ed) + '">' + (eds[i] ? edName(eds[i]) + ' edition' : 'Other') + '</button>';
      h += '</div>';
    }
    list = all.filter(function (x) { return x.ed === ed; });
    h += '<p class="qb-stem" style="margin:0 0 12px">' + list.length + ' ASH-SAP chapter' + (list.length === 1 ? '' : 's') + LEAD + '</p>';
    h += '<div style="display:grid;gap:10px">' + groupHead('ASH-SAP' + (ed ? ', ' + edName(ed) + ' edition' : '') + ', by chapter');
    for (i = 0; i < list.length; i++) h += cardBtn(list[i].key, list[i].title, 'ASH-SAP' + (list[i].ed ? ' ' + edName(list[i].ed) + ' edition' : '') + (list[i].chapter ? ' \u00b7 Chapter ' + list[i].chapter : ''), list[i].set);
    return h + '</div>';
  }
  function eduTabList(D) {
    ensureDerived();
    var list = eduSets(D), have = {}, lx = (D && D.lectures) || {}, k, y, i;
    for (i = 0; i < list.length; i++) { have[list[i].key] = 1; have[canon(list[i].key)] = 1; }
    for (k in lx) {
      if (!Object.prototype.hasOwnProperty.call(lx, k) || have[k] || have[canon(k)]) continue;
      if (String(lx[k].surface || '') !== 'education' && !/^ash\d{2}-/.test(k)) continue;
      y = eduYear(k) || eduYear(lx[k].label || '');
      if (y) list.push({ key: k, edition: y, title: String(lx[k].title || k) });
    }
    list.sort(function (a, b) {
      if (a.edition !== b.edition) return a.edition < b.edition ? 1 : -1;
      return a.key < b.key ? -1 : (a.key > b.key ? 1 : 0);
    });
    return list;
  }
  function renderEduIndex2(D) {
    var list = eduTabList(D), years = [], i, h, y, shown, sets = (D && D.sets) || {};
    if (!list.length) return '<p class="qb-stem" style="margin:0 0 12px">No ASH Education sets are in the bank on this device yet.</p>';
    for (i = 0; i < list.length; i++) if (years.indexOf(list[i].edition) < 0) years.push(list[i].edition);
    y = OUR.year && years.indexOf(OUR.year) >= 0 ? OUR.year : years[0];
    OUR.year = y;
    h = '<div style="height:1px;background:var(--ds-hairline);width:100%;margin:2px 0 6px"></div>'
      + '<div style="display:flex;gap:6px;flex-wrap:wrap;width:100%;margin:0 0 4px">';
    for (i = 0; i < years.length; i++) {
      h += '<button type="button" class="qb-toggle' + (years[i] === y ? ' on' : '') + '" data-ha-ash-year="' + esc(years[i]) + '" style="' + subStyle(years[i] === y) + '">' + esc(years[i]) + '</button>';
    }
    h += '</div>';
    shown = list.filter(function (x) { return x.edition === y; });
    h += '<p class="qb-stem" style="margin:0 0 12px">' + shown.length + ' paper' + (shown.length === 1 ? '' : 's') + ' from the ASH Education Program ' + esc(y) + LEAD + '</p>';
    h += '<div style="display:grid;gap:10px">' + groupHead('ASH Education Program ' + y);
    for (i = 0; i < shown.length; i++) h += cardBtn(shown[i].key, shown[i].title, 'ASH Education Program ' + y, sets[shown[i].key]);
    return h + '</div>';
  }
  function tabQuestion(q, kind) {
    var meta = [], n = ++SEQ, ans = 'ha-ans-' + n, btn = 'ha-btn-' + n, out = '<div class="qb-card ha-q" style="padding:16px 18px">';
    if (q.marks) meta.push(q.marks + ' marks');
    if (q.minutes) meta.push(q.minutes + ' min');
    out += '<div role="heading" aria-level="4" class="ha-qh"><b>' + (kind === 'long' ? 'Long essay' : 'Short essay') + ' ' + esc(q.n || '') + '</b>'
      + (meta.length ? '<span class="ha-meta">' + esc(meta.join(' \u00b7 ')) + '</span>' : '') + '</div>';
    if (q.stem) out += '<p class="qb-stem">' + esc(q.stem) + '</p>';
    out += '<p class="qb-stem" style="font-weight:700">' + esc(q.ask) + '</p>';
    out += '<button type="button" class="qb-toggle" id="' + btn + '" data-ha-toggle aria-expanded="false" aria-controls="' + ans + '">Show answer</button>';
    out += '<div class="ha-answer" id="' + ans + '" role="region" aria-labelledby="' + btn + '" hidden>';
    if (q.model) {
      out += '<div class="ha-block"><div class="ha-label">Model answer</div>'
        + String(q.model).split(/\n\n+/).map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') + '</div>';
    }
    out += ul('Mark scheme: a good answer must contain', q.must);
    out += ul('Credit for', q.credit);
    out += ul('Lose marks for', q.avoid);
    out += refList(q.refs);
    return out + '</div></div>';
  }
  function tabGroup(label, kind, list, gid) {
    var h = '<div id="' + gid + '" role="heading" aria-level="3" style="margin:14px 0 10px;font-size:17px;font-weight:700">' + esc(label)
      + ' <span style="font-size:12.5px;font-weight:500;opacity:.75">' + list.length + ' question' + (list.length === 1 ? '' : 's') + '</span></div>';
    if (!list.length) return h + '<p class="qb-stem" style="opacity:.7">No ' + kind + ' essays in this set.</p>';
    return h + list.map(function (q) { return tabQuestion(q, kind); }).join('');
  }
  /* The two tabs of a set, in the lecture screen's own Lecture / Quick facts style: the lecture first. */
  function subTabs(lec, hasEss) {
    var on = OUR.sub, b = function (id, label) {
      var sel = on === id;
      return '<button type="button" class="qb-toggle" data-ha-ash-sub="' + id + '" aria-pressed="' + (sel ? 'true' : 'false') + '" style="font-weight:' + (sel ? 700 : 400) + (sel ? ';outline:2px solid #b3141f' : '') + '">' + label + '</button>';
    };
    return '<div style="display:flex;gap:8px;margin:0 0 12px">' + (lec ? b('lecture', 'Lecture') : '') + b('essays', 'Essay questions') + '</div>';
  }
  function renderLecture(lec) {
    var h = '<p class="qb-stem" style="margin:0 0 12px;opacity:.85">' + esc(lec.basedOn || '') + '</p>', i, j, s, secs = lec.sections || [];
    if (secs.length > 1) {
      h += '<div style="display:flex;gap:6px;flex-wrap:wrap;margin:0 0 16px">';
      for (i = 0; i < secs.length; i++) h += '<button type="button" class="qb-toggle" style="padding:6px 11px;font-size:12.5px" data-ha-ash-jump="ha-lec-' + i + '">' + esc(secs[i].title) + '</button>';
      h += '</div>';
    }
    for (i = 0; i < secs.length; i++) {
      s = secs[i];
      h += '<div class="qb-card ha-q" id="ha-lec-' + i + '" style="padding:16px 18px"><div role="heading" aria-level="3" style="margin:0 0 8px;font-size:17px;font-weight:700">' + esc(s.title) + '</div>';
      for (j = 0; j < (s.points || []).length; j++) {
        if (s.cases && s.cases[j]) h += '<p class="qb-stem" style="opacity:.8;font-size:.95em">' + esc(s.cases[j]) + '</p>';
        h += '<p class="qb-stem" style="font-weight:700">' + esc(s.points[j]) + '</p>';
        if (s.text && s.text[j]) h += '<p class="qb-stem">' + esc(s.text[j]) + '</p>';
      }
      if (s.src && s.src.length) h += '<div class="ha-label" style="margin-top:8px">Source</div><p class="qb-stem" style="font-size:12.5px;opacity:.8">' + s.src.map(esc).join('<br>') + '</p>';
      h += '</div>';
    }
    return h;
  }
  /* z1077: why a paper has no lecture on this device, in one short line with the build, so a
     screenshot says whether the phone runs the current build and holds the paper's questions. */
  function buildTag() {
    try { var m = document.querySelector('meta[name="ha-build"]'); return m && m.content ? String(m.content) : '?'; } catch (e) { return '?'; }
  }
  function lectureStatus(key) {
    var D = window.__D, c = canon(key), n = 0, k, got = 0;
    try {
      if (D && typeof D === 'object') for (k in D) {
        if (!Object.prototype.hasOwnProperty.call(D, k)) continue;
        if (/^data\/ash\d{2}-/.test(k) && canon(k) === c) { got = 1; n += dItems(D[k]).length; }
      }
    } catch (e) {}
    return 'Build ' + buildTag() + ' \u00b7 no lecture on this device yet (' + (got ? n + ' question' + (n === 1 ? '' : 's') + ' read for this paper' : 'this paper\'s questions are not loaded') + ').';
  }
  function renderTabSet(key, set) {
    var back = OUR.kind === 'sap' ? 'Back to ASH-SAP chapters' : 'Back to ASH Education papers';
    var lec = lectOf(key), sub, m, sN = set && set.short ? set.short.length : 0, lN = set && set.long ? set.long.length : 0;
    var nav = '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 10px"><button type="button" class="qb-toggle" data-ha-ash-back="1">' + back + '</button></div>';
    if (OUR.kind === 'sap') { m = /sap(\d+)-(\d+)/.exec(key); sub = lec && lec.label ? lec.label : 'ASH-SAP' + (m ? ' ' + edName(Number(m[1])) + ' edition \u00b7 Chapter ' + m[2] : ''); }
    else sub = 'ASH Education Program ' + (eduEdition(set, key) || eduYear(key) || '');
    if (!lec) OUR.sub = 'essays';
    var title = String((set && set.title) || (lec && lec.title) || key).replace(/^.*?chapter\s*\d+\s*:\s*/i, '');
    var h = '<div data-ha-ashedu-body="1" style="margin:6px 0 16px;max-width:820px">' + nav;
    h += '<div role="heading" aria-level="2" style="margin:6px 0 2px;font-size:1.5em;font-weight:700;line-height:1.25">' + esc(title) + '</div>';
    h += '<p class="qb-stem" style="margin:0 0 12px;opacity:.85">' + esc(sub) + ' \u00b7 ' + esc(setCounts(set, key)) + '.</p>';
    h += subTabs(lec, true);
    if (!lec) h += '<p class="qb-stem" data-ha-lecstat="1" style="margin:0 0 10px;font-size:12px;opacity:.6">' + esc(lectureStatus(key)) + '</p>';
    if (lec && OUR.sub === 'lecture') return h + renderLecture(lec) + '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 0"><button type="button" class="qb-toggle" data-ha-ash-sub="essays">Go to the essay questions</button><button type="button" class="qb-toggle" data-ha-ash-back="1">' + back + '</button></div></div>';
    h += '<p class="qb-stem" style="margin:0 0 12px;opacity:.85">Marks and timing are shown with each question; the model answer, the mark scheme and the references stay behind a button.</p>';
    if (!sN && !lN) return h + '<p class="qb-stem">The essay questions for this ' + (OUR.kind === 'sap' ? 'chapter' : 'paper') + ' are being written. They arrive with the next packs.</p>' + nav + '</div>';
    h += '<div style="display:flex;gap:6px;flex-wrap:wrap;margin:0 0 16px">'
      + (sN ? '<button type="button" class="qb-toggle" style="padding:6px 11px;font-size:12.5px" data-ha-ash-jump="ha-ash-short">Short essays</button>' : '')
      + (lN ? '<button type="button" class="qb-toggle" style="padding:6px 11px;font-size:12.5px" data-ha-ash-jump="ha-ash-long">Long essays</button>' : '')
      + '<button type="button" class="qb-toggle" style="padding:6px 11px;font-size:12.5px" data-ha-all aria-expanded="false">Show all answers</button></div>';
    h += tabGroup('Short essays', 'short', set.short || [], 'ha-ash-short');
    h += tabGroup('Long essays', 'long', set.long || [], 'ha-ash-long');
    return h + nav.replace('margin:6px 0 10px', 'margin:14px 0 0') + '</div>';
  }
  function onTabClick(ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var op = t.closest('[data-ha-edu-open]');
    if (op) { ev.preventDefault(); OUR.view = 'set'; OUR.sub = 'lecture'; OUR.setKey = op.getAttribute('data-ha-edu-open'); paint(); scrollTop(); return; }
    var sb = t.closest('[data-ha-ash-sub]');
    if (sb) { ev.preventDefault(); OUR.sub = sb.getAttribute('data-ha-ash-sub'); paint(); scrollTop(); return; }
    var se = t.closest('[data-ha-ash-saped]');
    if (se) { ev.preventDefault(); OUR.sapEd = Number(se.getAttribute('data-ha-ash-saped')); paint(); return; }
    var bk = t.closest('[data-ha-ash-back]');
    if (bk) { ev.preventDefault(); OUR.view = 'list'; OUR.setKey = null; paint(); scrollTop(); return; }
    var yr = t.closest('[data-ha-ash-year]');
    if (yr) { ev.preventDefault(); OUR.year = yr.getAttribute('data-ha-ash-year'); paint(); return; }
    var jp = t.closest('[data-ha-ash-jump]');
    if (jp) {
      ev.preventDefault();
      var el = document.getElementById(jp.getAttribute('data-ha-ash-jump'));
      if (el && el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    onClick(ev);   /* show/hide answer and show/hide all, inside [data-ha-ashedu-body] */
  }
  function scrollTop() {
    try { var r = tabRowEl(); if (r && r.scrollIntoView) r.scrollIntoView({ block: 'start' }); } catch (e) {}
  }
  function ensureTabs() {
    var row = tabRowEl(), i, kinds;
    if (!row) {
      /* left the Review screen: the app unmounted the column, and our body with it */
      if (OUR.kind) { OUR.kind = null; OUR.view = 'list'; OUR.setKey = null; OUR.hidden = []; OUR.stripped = []; }
      return;
    }
    if (!DATA || !DATA.sets) return;
    var old = document.querySelectorAll('[data-ha-edu],[data-ha-sap]');
    for (i = 0; i < old.length; i++) { try { old[i].style.display = 'none'; } catch (e) {} }
    var have = row.querySelectorAll('[data-ha-ash-tab]');
    kinds = { sap: 0, edu: 0 };
    for (i = 0; i < have.length; i++) kinds[have[i].getAttribute('data-ha-ash-tab')] = 1;
    if (!kinds.sap) row.appendChild(makeTab('sap'));
    if (!kinds.edu) row.appendChild(makeTab('edu'));
    if (OUR.kind) {
      /* the app redrew the row with one of its own tabs selected after a change of its own state */
      var appB = row.querySelectorAll('button'), appOn = 0;
      for (i = 0; i < appB.length; i++) if (!appB[i].hasAttribute('data-ha-ash-tab') && appB[i].classList.contains('on')) appOn = 1;
      if (appOn && OUR.stripped.length) { closeTabs(); return; }
      if (!OUR.panel || !OUR.panel.isConnected) { placePanel(row); paint(); }
      else hideAppBody(row);
    }
    syncTabs();
  }
  try { document.addEventListener('click', onAppTabPress, true); } catch (e) {}

  function renderFor(set) {
    var sN = set && set.short ? set.short.length : 0;
    var lN = set && set.long ? set.long.length : 0;
    var h = '<div class="ha-eyebrow">Essay questions</div>';
    if (!set || (!sN && !lN)) {
      return h + '<p class="ha-lead">The essay set for this lecture is being written. The questions arrive with the next packs.</p>';
    }
    h += '<h3>' + esc(set.title) + '</h3>';
    h += '<p class="ha-lead">' + counts(sN, lN) + ' Marks and timing are shown with each question; the model answer, the marking guidance and the references stay behind a button.</p>';
    h += '<div class="ha-tools"><button type="button" class="ha-btn" data-ha-all aria-expanded="false">Show all answers</button></div>';
    h += group('Short essays', 'short', set.short || [], sN);
    h += group('Long essays', 'long', set.long || [], lN);
    return h;
  }

  /* One listener on the section, so a rebuilt innerHTML cannot leave dead buttons. */
  function setOne(btn, open) {
    var id = btn.getAttribute('aria-controls');
    var ans = id ? document.getElementById(id) : null;
    if (ans) ans.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.textContent = open ? 'Hide answer' : 'Show answer';
  }
  function syncAll(sec) {
    var a = sec.querySelector('[data-ha-all]');
    if (!a) return;
    var btns = sec.querySelectorAll('[data-ha-toggle]'), i, open = 0;
    for (i = 0; i < btns.length; i++) { if (btns[i].getAttribute('aria-expanded') === 'true') open++; }
    var all = btns.length > 0 && open === btns.length;
    a.setAttribute('aria-expanded', all ? 'true' : 'false');
    a.textContent = all ? 'Hide all answers' : 'Show all answers';
  }
  function onClick(ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var op = t.closest('[data-ha-edu-open]');
    if (op) { ev.preventDefault(); openEduSet(op.getAttribute('data-ha-edu-open')); return; }
    var bk = t.closest('[data-ha-edu-back]');
    if (bk) { ev.preventDefault(); if (EDUOPEN && EDUDATA) EDUOPEN.innerHTML = renderEduIndex(EDUDATA); return; }
    var sec = t.closest('[data-ha-essays-end],[data-ha-ashedu-body]');
    if (!sec) return;
    var all = t.closest('[data-ha-all]'), one, btns, i, open;
    if (all) {
      open = all.getAttribute('aria-expanded') !== 'true';
      btns = sec.querySelectorAll('[data-ha-toggle]');
      for (i = 0; i < btns.length; i++) setOne(btns[i], open);
      all.setAttribute('aria-expanded', open ? 'true' : 'false');
      all.textContent = open ? 'Hide all answers' : 'Show all answers';
      return;
    }
    one = t.closest('[data-ha-toggle]');
    if (!one) return;
    setOne(one, one.getAttribute('aria-expanded') !== 'true');
    syncAll(sec);
  }

  /* ------------------------------------------------------------------ *
   * Stored tab repair.
   *
   * A row-backed tab keeps its own copy of the topic list it was opened
   * with, and the card renders that copy instead of the fetched row. That
   * copy is what goes wrong: it can be empty, shorter than the row, its
   * topic question totals can stop adding up to the tab, or an entry can
   * carry no real lecture while the row's entry for the same topic does.
   *
   * The repair rebuilds the list from the row's own meta.topics - the
   * row's objects, exactly as the row carries them, never a re-derivation
   * and never a tidy-up: the row's topic qid lists overlap and do not
   * partition its flat list, so any tidying would be inventing a taxonomy.
   * Nothing else on the tab is touched - not its name. Since z1080 the
   * tab that is open (home record and the live card) also gets its full
   * qids back from its own row, matched by id only, because the app cut
   * them to 400 on opening; tabs saved in the profile keep theirs. A tab that already matches its row is left alone, so this writes
   * once and then finds nothing to do on every load after that.
   *
   * The rows are the ones the app already fetches: they are taken off its
   * own response, so there is no second request and no extra read of the
   * table. Nothing here clears a list, and nothing is ever derived.
   * ------------------------------------------------------------------ */
  var TABKEY = 'tabank.profiles.v1';
  var ROWURL = /\/rest\/v1\/shared_tabs(\?|$)/;
  var ROWS = null;
  var TDBG = window.__haTabRepairDebug = { ran: false, at: null, rows: 0, repaired: [], left: 0, skipped: [] };

  function lectReal(l) { return !!l && l.placeholder !== true && l.k != null && l.k !== ''; }
  function rowTopics(row) { var m = row && row.meta, t = m && m.topics; return (t && typeof t.length === 'number' && t.length) ? t : null; }
  function hasReal(list) {
    var i, j, L;
    for (i = 0; i < list.length; i++) {
      L = list[i] && list[i].lects;
      if (!L || typeof L.length !== 'number') continue;
      for (j = 0; j < L.length; j++) if (lectReal(L[j])) return true;
    }
    return false;
  }
  function entryFor(list, id) {
    var i;
    for (i = 0; i < list.length; i++) if (list[i] && String(list[i].id) === String(id)) return list[i];
    return null;
  }

  /* Why this tab does not match its row, or '' when it does. */
  function damage(tab, row) {
    var rt = rowTopics(row);
    if (!rt) return '';
    var T = tab && tab.topics;
    if (!T || typeof T.length !== 'number') return '';   /* no stored list at all: not row-backed */
    if (!T.length) return 'empty';
    if (T.length < rt.length) return 'short';
    var i, mine, theirs;
    for (i = 0; i < T.length; i++) {
      mine = T[i];
      if (!mine || mine.id == null) continue;
      theirs = entryFor(rt, mine.id);
      if (!theirs) continue;
      if (!hasReal([mine]) && hasReal([theirs])) return 'placeholder';
    }
    return '';
  }

  function findRow(rows, tab) {
    var i, id = tab && tab.id != null ? String(tab.id) : '', nm = tab && tab.name ? String(tab.name).trim() : '';
    if (id) for (i = 0; i < rows.length; i++) if (rows[i] && String(rows[i].id) === id) return rows[i];
    if (nm) for (i = 0; i < rows.length; i++) if (rows[i] && String(rows[i].name || '').trim() === nm) return rows[i];
    return null;
  }

  /* Rebuilds one tab's topic list from its row. Returns the reason, or ''. */
  function repairTab(tab, rows, opened) {
    if (!tab || typeof tab !== 'object' || !rows) return '';
    var row = findRow(rows, tab);
    if (!row) return '';
    var why = damage(tab, row);
    if (why) tab.topics = rowTopics(row).slice(0);      /* the row's own objects, and nothing else */
    /* z1080: the app cut a tab's question list to its first 400 when it opened it, so the card's
       "N questions across" line and Practice all questions saw only part of a big tab (MD1, MD2)
       while each topic still counted its full list. The row's own full list goes back. */
    var rq = row.qids;
    if (opened && tab.id != null && String(row.id) === String(tab.id) && rq && typeof rq.length === 'number' && (!tab.qids || typeof tab.qids.length !== 'number' || tab.qids.length < rq.length)) {
      tab.qids = rq.slice(0); tab.nq = rq.length;
      why = why ? why + '+qids' : 'qids';
    }
    return why;
  }
  /* A tab of his own (made with + Tab) has no row: its full list is the one kept in his profile. */
  function ownFull(tab, prof) {
    if (!tab || typeof tab !== 'object' || tab.id == null || !prof || !prof.tabs) return '';
    var own = prof.tabs[tab.id];
    if (!own || !own.qids || typeof own.qids.length !== 'number') return '';
    if (tab.qids && typeof tab.qids.length === 'number' && tab.qids.length >= own.qids.length) return '';
    tab.qids = own.qids.slice(0); tab.nq = own.qids.length;
    return 'own-qids';
  }
  function curProfile() {
    try { var st = JSON.parse(localStorage.getItem(TABKEY) || 'null'); return st && st.profiles ? st.profiles[st.cur] : null; } catch (e) { return null; }
  }

  /* One pass over the stored profiles, plus the tab the card is showing. */
  function repairStore(rows) {
    rows = rows || ROWS;
    if (!rows || typeof rows.length !== 'number' || !rows.length) return TDBG;
    ROWS = rows;
    TDBG.rows = rows.length; TDBG.ran = true; TDBG.at = Date.now();
    TDBG.repaired = []; TDBG.skipped = [];   /* this pass only, not the history of the page */
    var raw;
    try { raw = localStorage.getItem(TABKEY); } catch (e) { TDBG.skipped.push('read'); return TDBG; }
    if (!raw) return TDBG;
    var st;
    try { st = JSON.parse(raw); } catch (e) { TDBG.skipped.push('parse'); return TDBG; }
    if (!st || typeof st !== 'object' || !st.profiles || typeof st.profiles !== 'object') { TDBG.skipped.push('shape'); return TDBG; }
    var ids = Object.keys(st.profiles), changed = 0, i, j, why;
    for (i = 0; i < ids.length; i++) {
      var p = st.profiles[ids[i]];
      if (!p || typeof p !== 'object') { TDBG.skipped.push('profile'); continue; }
      if (p.home && p.home.tab) { why = repairTab(p.home.tab, rows, true) || ownFull(p.home.tab, p); if (why) { changed++; TDBG.repaired.push('home:' + why); } }
      if (p.tabs && typeof p.tabs === 'object') {
        var tk = Object.keys(p.tabs);
        for (j = 0; j < tk.length; j++) { why = repairTab(p.tabs[tk[j]], rows); if (why) { changed++; TDBG.repaired.push('tab:' + why); } }
      }
    }
    if (changed) {
      try { localStorage.setItem(TABKEY, JSON.stringify(st)); } catch (e) { TDBG.skipped.push('write'); }
    } else { TDBG.left++; }
    /* the card renders the tab object the app is holding; repair that one too, in place */
    try {
      if (window.__haTab) { why = repairTab(window.__haTab, rows, true); if (why) TDBG.repaired.push('live:' + why); }
    } catch (e) {}
    return TDBG;
  }

  /* The app assigns window.__haTab the moment it opens a tab, which can be before this file
     runs or after the rows arrive. Repair on assignment so the card never renders a damaged copy. */
  function watchLive() {
    try {
      var cur = window.__haTab;
      Object.defineProperty(window, '__haTab', {
        configurable: true,
        enumerable: true,
        get: function () { return cur; },
        set: function (v) {
          try {
            if (v && typeof v === 'object' && ROWS) {
              var why = repairTab(v, ROWS, true);
              if (why) { TDBG.repaired.push('assign:' + why); repairStore(ROWS); }
            }
            if (v && typeof v === 'object') { var ow = ownFull(v, curProfile()); if (ow) TDBG.repaired.push('assign:' + ow); }
          } catch (e) {}
          cur = v;
        }
      });
    } catch (e) { TDBG.skipped.push('live'); }
  }

  /* Take the rows off the app's own shared_tabs response. */
  function setRows(rows) {
    if (!rows || typeof rows.length !== 'number' || !rows.length) return;
    window.__haRowsData = rows;
    window.__haRowTopicMap = null;   /* the card's qid -> topic map is built from these */
    repairStore(rows);
  }
  function hookResponses() {
    try {
      var P = window.Response && window.Response.prototype;
      if (!P || P.__haTabRepair) return;
      P.__haTabRepair = 1;
      var oj = P.json, ot = P.text;
      if (oj) P.json = function () {
        var self = this;
        return oj.apply(this, arguments).then(function (v) {
          try { if (self && self.url && ROWURL.test(self.url) && v && typeof v.length === 'number') setRows(v); } catch (e) {}
          return v;
        });
      };
      if (ot) P.text = function () {
        var self = this;
        return ot.apply(this, arguments).then(function (s) {
          try {
            if (self && self.url && ROWURL.test(self.url)) { var v = JSON.parse(s); if (v && typeof v.length === 'number') setRows(v); }
          } catch (e) {}
          return s;
        });
      };
    } catch (e) { TDBG.skipped.push('hook'); }
  }

  /* Re-runnable by hand: window.__haTabRepair() */
  window.__haTabRepair = function () { return repairStore(ROWS); };

  watchLive();
  hookResponses();
  try { document.addEventListener('click', onBackToStart, true); } catch (e) {}
  if (window.__haRowsData && window.__haRowsData.length) repairStore(window.__haRowsData);
  try { document.addEventListener('DOMContentLoaded', function () { repairStore(ROWS); }); } catch (e) {}
  try { window.addEventListener('load', function () { repairStore(ROWS); }); } catch (e) {}

  styleOnce();
  tick();
  setInterval(tick, 400);
})();
