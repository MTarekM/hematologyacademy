/* Pack sealer on the in-app Admin screen (owner only).
   Same sealing as pack-sealer-b4fbf74bd03c3201.js on admin.html: the content key is fetched with the
   owner's own stored sign-in, used only in memory, and never shown, stored, logged or sent anywhere else.
   Adds one section after "Recent activity" whenever the Admin screen is open. */
(function () {
  function mount(root) {
    var admin = window.ACADEMY_ADMIN || {};

    root.innerHTML = '<h3 style="margin:0 0 8px">Seal a content pack</h3>'
      + '<p style="margin:0 0 8px;font-size:13.5px;color:#3c4a52">Pick a pack file (.json.gz). It is locked here, on this device, with the site\'s content key, using your own sign-in, '
      + 'and you get one file, sealed-pack.json, to download. The key never leaves this screen.</p>'
      + '<input type="file" data-ha-seal-file accept=".gz,application/gzip,application/x-gzip,application/octet-stream">'
      + '<p style="margin:10px 0"><button type="button" class="qb-toggle" data-ha-seal-go disabled>Seal the pack</button></p>'
      + '<p style="margin:0 0 8px;font-size:13.5px;color:#3c4a52" data-ha-seal-msg aria-live="polite"></p>';
    var fileIn = root.querySelector('[data-ha-seal-file]');
    var go = root.querySelector('[data-ha-seal-go]');
    var msg = root.querySelector('[data-ha-seal-msg]');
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
        if (m === 'signin') say('You are not signed in to the question bank in this browser. Sign in, then open Admin again.');
        else if (e && (e.status === 401 || e.status === 403)) say('The site would not give the key to this sign-in. Sign in with your own account and try again.');
        else if (m === 'notgz') say('That file is not a .json.gz pack. Pick essay-lectures-pack.json.gz.');
        else if (m === 'shape') say('That file is not a content pack this page knows. Pick essay-lectures-pack.json.gz.');
        else say('Sealing did not finish (' + m.slice(0, 60) + '). Nothing was saved.');
      }).then(function () { go.disabled = false; });
    });
  }
  function place() {
    var last = document.querySelector('section[aria-label="Recent activity"]');
    if (!last || !last.parentNode) return;
    if (last.parentNode.querySelector('section[data-ha-sealer]')) return;
    var sec = document.createElement('section');
    sec.setAttribute('data-ha-sealer', '');
    sec.setAttribute('aria-label', 'Seal a content pack');
    sec.style.cssText = last.style.cssText;
    last.parentNode.insertBefore(sec, last.nextSibling);
    mount(sec);
  }
  var queued = false;
  function soon() { if (queued) return; queued = true; requestAnimationFrame(function () { queued = false; place(); }); }
  function start() {
    place();
    new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
