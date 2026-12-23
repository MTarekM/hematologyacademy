/* Pack sealer for the owner console (admin.html).
   Locks a content pack (a .json.gz payload) with the site's content key, inside this browser.
   The key is fetched with the signed-in session that the question bank stored on this site, is used
   only in memory, and is never shown, stored, logged or sent anywhere else. The output is one
   "sealed-pack.json" file holding the locked bytes, its iv and its file name; nobody can open it
   without the key, so it is safe to send for deployment. */
(function () {
  var root = document.getElementById('ha-sealer');
  if (!root) return;
  var admin = window.ACADEMY_ADMIN || {};

  root.innerHTML = '<h2 style="font-size:18px;margin:28px 0 4px">Seal a content pack</h2>'
    + '<p class="note">Sign in to the question bank in this browser first. Then pick a pack file (.json.gz). '
    + 'It is locked here, in this browser, with the site\'s content key, and you get one file, sealed-pack.json, to download. '
    + 'The key never leaves this page.</p>'
    + '<input type="file" id="ha-seal-file" accept=".gz,application/gzip,application/x-gzip,application/octet-stream">'
    + '<p><button type="button" id="ha-seal-go" disabled style="font:600 15px system-ui;padding:9px 16px;border-radius:10px;border:1px solid #0a5;background:#fff;color:#0a5">Seal the pack</button></p>'
    + '<p class="note" id="ha-seal-msg" aria-live="polite"></p>';
  var fileIn = document.getElementById('ha-seal-file');
  var go = document.getElementById('ha-seal-go');
  var msg = document.getElementById('ha-seal-msg');
  function say(t) { msg.textContent = t; }
  fileIn.addEventListener('change', function () { go.disabled = !fileIn.files || !fileIn.files[0]; say(''); });

  function b64(u8) { var s = ''; for (var i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]); return btoa(s); }
  function unb64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  function hex(buf) { return Array.prototype.map.call(new Uint8Array(buf), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }

  function session() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) return { slot: k, s: JSON.parse(localStorage.getItem(k) || 'null') };
      }
    } catch (e) {}
    return null;
  }
  function refresh(got) {
    if (!got || !got.s || !got.s.refresh_token) return Promise.resolve(null);
    return fetch(admin.url + '/auth/v1/token?grant_type=refresh_token', {
      method: 'POST', headers: { 'Content-Type': 'application/json', apikey: admin.anonKey },
      body: JSON.stringify({ refresh_token: got.s.refresh_token })
    }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j || !j.access_token) return null;
      try {
        var m = {}; for (var k in got.s) m[k] = got.s[k];
        m.access_token = j.access_token; if (j.refresh_token) m.refresh_token = j.refresh_token;
        if (j.expires_in) m.expires_at = Math.floor(Date.now() / 1000) + Number(j.expires_in);
        localStorage.setItem(got.slot, JSON.stringify(m));
      } catch (e) {}
      return j.access_token;
    }, function () { return null; });
  }
  function keyWith(tok) {
    return fetch(admin.url + '/functions/v1/content-key', { headers: { Authorization: 'Bearer ' + tok, apikey: admin.anonKey } })
      .then(function (r) { if (!r.ok) { var e = new Error('key'); e.status = r.status; throw e; } return r.json(); });
  }
  function getKey() {
    var got = session();
    if (!admin.url || !got || !got.s || !got.s.access_token) return Promise.reject(new Error('signin'));
    var exp = Number(got.s.expires_at || 0), stale = exp && exp - Math.floor(Date.now() / 1000) < 120;
    return (stale ? refresh(got).then(function (t) { return t || got.s.access_token; }) : Promise.resolve(got.s.access_token))
      .then(function (t) {
        return keyWith(t).catch(function (e) {
          if (!e || (e.status !== 401 && e.status !== 403)) throw e;
          return refresh(got).then(function (t2) { if (!t2) throw new Error('signin'); return keyWith(t2); });
        });
      })
      .then(function (j) {
        var v = j && (j.key || j.contentKey || j.content_key);
        if (!v) throw new Error('key');
        var raw = unb64(String(v));
        if (raw.length !== 32) throw new Error('key');
        return crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']);
      });
  }
  /* Read the pack's own counts, so the owner sees what is being sealed. */
  function describe(bytes) {
    if (typeof DecompressionStream !== 'function') return Promise.resolve('');
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(function (t) {
      var o = JSON.parse(t), out = [];
      if (o['data/essays']) out.push(Object.keys(o['data/essays']).length + ' essay sets');
      if (o['data/essayLectures']) out.push(Object.keys(o['data/essayLectures']).length + ' lectures');
      if (!out.length) throw new Error('shape');
      return out.join(' and ');
    });
  }
  function download(name, text) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
    a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  }

  go.addEventListener('click', function () {
    var f = fileIn.files && fileIn.files[0];
    if (!f) return;
    go.disabled = true; say('Reading the pack...');
    var bytes, what = '';
    f.arrayBuffer().then(function (buf) {
      bytes = new Uint8Array(buf);
      if (bytes[0] !== 0x1f || bytes[1] !== 0x8b) throw new Error('notgz');
      return describe(bytes).then(function (d) { what = d; }, function () { throw new Error('shape'); });
    }).then(function () {
      say('Getting the key with your sign-in...');
      return getKey();
    }).then(function (key) {
      say('Locking...');
      var iv = crypto.getRandomValues(new Uint8Array(12));
      return crypto.subtle.encrypt({ name: 'AES-GCM', iv: iv }, key, bytes).then(function (ct) {
        return crypto.subtle.decrypt({ name: 'AES-GCM', iv: iv }, key, ct).then(function (back) {
          var b = new Uint8Array(back);
          if (b.length !== bytes.length) throw new Error('roundtrip');
          for (var i = 0; i < b.length; i++) if (b[i] !== bytes[i]) throw new Error('roundtrip');
          return crypto.subtle.digest('SHA-256', ct).then(function (h) {
            var hx = hex(h), ctu = new Uint8Array(ct);
            var out = { v: 1, n: 'essays-' + hx.slice(0, 16) + '.bin', iv: b64(iv), sha256: hx, bytes: ctu.length, contains: what, data: b64(ctu) };
            download('sealed-pack.json', JSON.stringify(out));
            say('Sealed ' + (what || 'the pack') + '. sealed-pack.json is downloading. It can only be opened with the key, so it is safe to send.');
          });
        });
      });
    }).catch(function (e) {
      var m = String((e && e.message) || e);
      if (m === 'signin') say('You are not signed in to the question bank in this browser. Sign in there, then come back to this page.');
      else if (e && (e.status === 401 || e.status === 403)) say('The site would not give the key to this sign-in. Sign in with your own account and try again.');
      else if (m === 'notgz') say('That file is not a .json.gz pack. Pick essay-lectures-pack.json.gz.');
      else if (m === 'shape') say('That file is not a content pack this page knows. Pick essay-lectures-pack.json.gz.');
      else say('Sealing did not finish (' + m.slice(0, 60) + '). Nothing was saved.');
    }).then(function () { go.disabled = false; });
  });
})();
