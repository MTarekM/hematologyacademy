/* Pack sealer on the in-app Admin screen (owner only).
   Same sealing as pack-sealer-b4fbf74bd03c3201.js on admin.html: the content key is fetched with the
   owner's own stored sign-in, used only in memory, and never shown, stored, logged or sent anywhere else.
   Adds one section after "Recent activity" whenever the Admin screen is open.
   Save to Drive (z1066): puts the sealed file into a "Hematology Academy sealed packs" folder in the owner's
   own Google Drive, with Google's drive.file permission (the site can only see files it made itself). */
(function () {
  function mount(root) {
    var admin = window.ACADEMY_ADMIN || {};

    root.innerHTML = '<h3 style="margin:0 0 8px">Seal a content pack</h3>'
      + '<p style="margin:0 0 8px;font-size:13.5px;color:#3c4a52">Pick a pack file (.json.gz). It is locked here, on this device, with the site\'s content key, using your own sign-in, '
      + 'and you get one file, sealed-pack.json, to download. The key never leaves this screen.</p>'
      + '<input type="file" data-ha-seal-file accept=".gz,application/gzip,application/x-gzip,application/octet-stream">'
      + '<p style="margin:10px 0"><button type="button" class="qb-toggle" data-ha-seal-go disabled>Seal the pack</button> '
      + '<button type="button" class="qb-toggle" data-ha-seal-drive disabled>Save to Drive</button></p>'
      + '<p style="margin:0 0 8px;font-size:13.5px;color:#3c4a52" data-ha-seal-msg aria-live="polite"></p>';
    var fileIn = root.querySelector('[data-ha-seal-file]');
    var go = root.querySelector('[data-ha-seal-go]');
    var msg = root.querySelector('[data-ha-seal-msg]');
    var driveBtn = root.querySelector('[data-ha-seal-drive]');
    var lastSealed = null;
    var FOLDER = 'Hematology Academy sealed packs';
    function loadGis() {
      return new Promise(function (ok, bad) {
        if (window.google && google.accounts && google.accounts.oauth2) return ok();
        var s = document.createElement('script');
        s.src = 'https://accounts.google.com/gsi/client'; s.async = true;
        s.onload = function () { ok(); }; s.onerror = function () { bad(new Error('gis')); };
        document.head.appendChild(s);
      });
    }
    function driveToken(hint) {
      return new Promise(function (ok, bad) {
        var cid = (window.__CFG && window.__CFG.clientId) || '';
        if (!cid) return bad(new Error('gis'));
        var tc = google.accounts.oauth2.initTokenClient({
          client_id: cid, scope: 'https://www.googleapis.com/auth/drive.file', login_hint: hint || undefined,
          callback: function (r) { if (r && r.access_token) ok(r.access_token); else bad(new Error('drive-denied')); },
          error_callback: function () { bad(new Error('drive-denied')); }
        });
        tc.requestAccessToken({ prompt: '' });
      });
    }
    function driveJson(tok, url, opt) {
      opt = opt || {}; opt.headers = opt.headers || {}; opt.headers.Authorization = 'Bearer ' + tok;
      return fetch(url, opt).then(function (r) { if (!r.ok) { var e = new Error('drive'); e.status = r.status; throw e; } return r.json(); });
    }
    function driveFolder(tok) {
      var q = "name='" + FOLDER + "' and mimeType='application/vnd.google-apps.folder' and trashed=false";
      return driveJson(tok, 'https://www.googleapis.com/drive/v3/files?spaces=drive&fields=files(id)&q=' + encodeURIComponent(q))
        .then(function (j) {
          if (j.files && j.files.length) return j.files[0].id;
          return driveJson(tok, 'https://www.googleapis.com/drive/v3/files?fields=id', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: FOLDER, mimeType: 'application/vnd.google-apps.folder' })
          }).then(function (f) { return f.id; });
        });
    }
    function stamp() { var d = new Date(), p = function (x) { return ('0' + x).slice(-2); };
      return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + '-' + p(d.getHours()) + p(d.getMinutes()); }
    function driveSave(item) {
      var hint = ''; try { var g = session(); hint = g && g.s && g.s.user && g.s.user.email || ''; } catch (e) {}
      var name = 'sealed-pack-' + stamp() + '.json', tok;
      return loadGis().then(function () { return driveToken(hint); }).then(function (t) { tok = t; return driveFolder(tok); })
        .then(function (folder) {
          var b = 'haSeal' + Math.random().toString(36).slice(2);
          var body = '--' + b + '\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'
            + JSON.stringify({ name: name, parents: [folder], mimeType: 'application/json' })
            + '\r\n--' + b + '\r\nContent-Type: application/json\r\n\r\n' + item.text + '\r\n--' + b + '--';
          return driveJson(tok, 'https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name', {
            method: 'POST', headers: { 'Content-Type': 'multipart/related; boundary=' + b }, body: body
          });
        }).then(function (f) { return f.name || name; });
    }
    driveBtn.addEventListener('click', function () {
      if (!lastSealed) return;
      driveBtn.disabled = true; say('Saving to your Google Drive...');
      driveSave(lastSealed).then(function (nm) {
        say('Saved ' + nm + ' in the "' + FOLDER + '" folder of your Google Drive.');
      }, function (e) {
        var m = String((e && e.message) || e);
        if (m === 'drive-denied') say('Google did not give permission to save to your Drive. Press Save to Drive again and allow it, or send the downloaded file instead.');
        else if (m === 'gis') say('Could not reach Google sign-in. Check the connection and press Save to Drive again.');
        else say('Saving to Drive did not finish (' + ((e && e.status) || m).toString().slice(0, 40) + '). The downloaded file is still on this device.');
      }).then(function () { driveBtn.disabled = false; });
    });
    function say(t) { msg.textContent = t; }
    fileIn.addEventListener('change', function () { go.disabled = !fileIn.files || !fileIn.files[0]; lastSealed = null; driveBtn.disabled = true; say(''); });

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
    /* Dec 30: this script no longer renews the sign-in itself (essays-panel stopped in z1090).
       Its own refresh_token grant rotated the token behind the app's sign-in client, and
       Supabase ends a sign-in whose old token is used again, so members were signed out.
       It now waits up to 6 s for the newer token that the app's client stores. */
    var cur = got && got.s && got.s.access_token, tries = 0;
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
              var text = JSON.stringify(out); download('sealed-pack.json', text); lastSealed = { text: text }; driveBtn.disabled = false;
              say('Sealed ' + (what || 'the pack') + '. sealed-pack.json is downloading. It can only be opened with the key, so it is safe to send. Press Save to Drive to put it in your Google Drive too.');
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
