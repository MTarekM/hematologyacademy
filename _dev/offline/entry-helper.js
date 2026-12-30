/* ha-offline-grant v5 (Dec 30; v4 z1080, v3 z1078, v2 z1075, v1 z1069). Lets a member who opened the bank online open it again with no
   network, for up to OFFLINE_DAYS days after that last online open.
   - After the server hands this device the content key, the key is kept on this device only,
     encrypted with a device key that the browser itself holds and will not hand out
     (a non-extractable AES-GCM key in IndexedDB "ha-offline"). Nothing is sent anywhere.
   - With no network, the sign-in check, the device check and the key request fall back to
     that stored grant. With a network, they behave exactly as before.
   - The server answering "no access" or "not active" removes the grant. Signing out keeps it
     but stops it from being used by itself: with no network the sign-in page then offers
     "Sign in offline as <email>" (window.__haOfflineSignIn), which only works for the account
     that last opened the bank online on this device, within the 30 days.
   - v5: when the network answers but this device's sign-in has ended by itself (the member did
     not press Sign out), a member who opened the bank here online in the last 30 days goes
     straight into the saved copy instead of the sign-in page, and a bar offers "Sign in again"
     (window.__haSignInAgain). This is the same 30-day reach as with no network.
   Wired in by two one-line splices at the gate's tt() call sites. */
(function () {
  if (typeof window === "undefined" || window.__haOffWrap) return;
  /* With no network from the start, the gate's owner, protect and admin-question lookups skip
     the sign-in service at once (entry splices z1080) instead of each waiting ~30 s on the
     sign-in library's token-refresh retries. */
  try { if (navigator.onLine === false) window.__haOfflineMode = true; } catch (e) {}
  var DB = "ha-offline", ST = "kv", OFFLINE_DAYS = 30;
  function open() {
    return new Promise(function (res, rej) {
      var r;
      try { r = indexedDB.open(DB, 1); } catch (e) { rej(e); return; }
      r.onupgradeneeded = function () { try { r.result.createObjectStore(ST); } catch (e) {} };
      r.onsuccess = function () { res(r.result); };
      r.onerror = function () { rej(r.error); };
    });
  }
  function tx(mode, fn) {
    return open().then(function (db) {
      return new Promise(function (res) {
        try {
          var st = db.transaction(ST, mode).objectStore(ST), q = fn(st);
          q.onsuccess = function () { res(q.result === undefined ? null : q.result); };
          q.onerror = function () { res(null); };
        } catch (e) { res(null); }
      });
    }).catch(function () { return null; });
  }
  function get(k) { return tx("readonly", function (s) { return s.get(k); }); }
  function put(k, v) { return tx("readwrite", function (s) { return s.put(v, k); }); }
  function del(k) { return tx("readwrite", function (s) { return s.delete(k); }); }
  function signedOut() { try { return localStorage.getItem("qb-signedout") === "1"; } catch (e) { return false; } }
  /* The sign-in ended by itself (not Sign out) on a device that opens automatically. */
  function lapsedOk() {
    try { return !signedOut() && localStorage.getItem("qb-remember") !== "0" && localStorage.getItem("qb-opened") === "1"; } catch (e) { return false; }
  }
  function lapsed(on) { window.__haSignInLapsed = !!on; }
  async function deviceKey() {
    var w = await get("wrap");
    if (w) return w;
    w = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
    await put("wrap", w);
    return w;
  }
  async function save(email, key) {
    try {
      if (!key) return;
      var w = await deviceKey();
      var iv = crypto.getRandomValues(new Uint8Array(12));
      var ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv: iv }, w, new TextEncoder().encode(String(key)));
      await put("grant", { email: String(email || "").toLowerCase(), iv: iv, ct: ct, at: Date.now() });
      try { localStorage.setItem("ha-off-grant", String(Date.now())); } catch (e) {}
    } catch (e) {}
  }
  async function load(evenSignedOut) {
    try {
      if (signedOut() && !evenSignedOut) return null;
      var g = await get("grant");
      if (!g || !g.ct || !g.iv) return null;
      if (!(Date.now() - Number(g.at || 0) <= OFFLINE_DAYS * 864e5)) return null;
      var w = await get("wrap");
      if (!w) return null;
      var pt = await crypto.subtle.decrypt({ name: "AES-GCM", iv: g.iv }, w, g.ct);
      return { email: g.email || "", key: new TextDecoder().decode(pt), at: Number(g.at) };
    } catch (e) { return null; }
  }
  async function clear() {
    await del("grant");
    try { localStorage.removeItem("ha-off-grant"); } catch (e) {}
  }
  /* "Offline" means the sign-in service cannot be reached at all, not that it said no. */
  function unreachable() {
    try { if (navigator.onLine === false) return Promise.resolve(true); } catch (e) {}
    var a = window.ACADEMY_ADMIN || {};
    if (!a.url) return Promise.resolve(false);
    return new Promise(function (res) {
      var done = false, t = setTimeout(function () { if (!done) { done = true; res(true); } }, 6000);
      fetch(String(a.url).replace(/\/+$/, "") + "/auth/v1/health", { mode: "no-cors", cache: "no-store" })
        .then(function () { if (!done) { done = true; clearTimeout(t); res(false); } },
              function () { if (!done) { done = true; clearTimeout(t); res(true); } });
    });
  }
  /* The phone says it has no network: answer from the grant at once. Without this the sign-in
     library spends up to 30 seconds retrying a token refresh before it gives up. */
  function surelyOffline() { try { return navigator.onLine === false; } catch (e) { return false; } }
  function slow(p, ms) {
    var SLOW = {};
    return Promise.race([p, new Promise(function (r) { setTimeout(function () { r(SLOW); }, ms); })])
      .then(function (v) { return { slow: v === SLOW, v: v }; });
  }
  function mode(on) {
    window.__haOfflineMode = !!on;
    try { window.dispatchEvent(new CustomEvent("ha-offline-mode", { detail: { offline: !!on } })); } catch (e) {}
  }
  window.__haOffWrap = function (a) {
    if (!a || a.qa || a.__haOff) return a;
    var o = Object.assign({}, a);
    o.__haOff = 1;
    o.session = async function () {
      if (surelyOffline() && !signedOut()) {
        var g0 = await load();
        if (g0 && g0.email) { mode(true); return { email: g0.email, token: "", offline: true }; }
      }
      var s = null, call = a.session().catch(function () { return null; });
      var r = await slow(call, 8000);
      if (r.slow) {
        var g1 = await load();
        if (g1 && g1.email && !signedOut() && (await unreachable())) { mode(true); return { email: g1.email, token: "", offline: true }; }
        s = await call;
      } else s = r.v;
      if (s) return s;
      if (signedOut()) return null;
      var g = await load();
      if (!g || !g.email) return null;
      if (!(await unreachable())) {
        if (!lapsedOk()) return null;
        lapsed(true); mode(true);
        return { email: g.email, token: "", offline: true, lapsed: true };
      }
      mode(true);
      return { email: g.email, token: "", offline: true };
    };
    o.registerDevice = async function (d, l) {
      if ((surelyOffline() || window.__haSignInLapsed) && (await load())) { mode(true); return "ok"; }
      try { return await a.registerDevice(d, l); } catch (e) {
        if ((await load()) && (await unreachable())) { mode(true); return "ok"; }
        throw e;
      }
    };
    o.contentKey = async function () {
      var k;
      if (surelyOffline() || window.__haSignInLapsed) { var g0 = await load(); if (g0) { mode(true); return g0.key; } }
      try {
        var call = a.contentKey(), r = await slow(call.catch(function (e) { return { __err: e }; }), 10000);
        if (r.slow) {
          var g1 = await load();
          if (g1 && (await unreachable())) { mode(true); call.catch(function () {}); return g1.key; }
          k = await call;
        } else if (r.v && r.v.__err) throw r.v.__err;
        else k = r.v;
      } catch (e) {
        var c = e && e.code;
        if (c === "no_access" || c === "not_active") { await clear(); throw e; }
        var g = await load();
        if (g && (await unreachable())) { mode(true); return g.key; }
        throw e;
      }
      var em = "";
      try { var s = await a.session(); em = (s && s.email) || ""; } catch (e) {}
      await save(em, k);
      mode(false);
      return k;
    };
    o.signOut = async function () {
      return a.signOut();
    };
    return o;
  };
  /* For the essays scripts, which fetch the key themselves: only after their own request
     could not reach the server. */
  window.__haOfflineKey = async function () { var g = await load(); return g ? g.key : null; };
  /* Offline sign-in: the account kept on this device, after Sign out or when the gate shows the
     Google button with no network. Clears the signed-out mark and reloads; the gate then opens
     the saved copy by itself. Refuses when the network answers (sign in with Google then). */
  window.__haOfflineSignIn = async function () {
    var g = await load(true);
    if (!g) return false;
    if (!(await unreachable())) return false;
    try {
      localStorage.removeItem("qb-signedout");
      localStorage.setItem("qb-opened", "1");
      localStorage.setItem("qb-remember", "1");
    } catch (e) {}
    try { location.reload(); } catch (e) {}
    return true;
  };
  window.__haOfflineGrant = async function (evenSignedOut) {
    var g = await load(!!evenSignedOut);
    return g ? { email: g.email, at: g.at, until: g.at + OFFLINE_DAYS * 864e5, days: OFFLINE_DAYS } : null;
  };
  window.__haOfflineClear = clear;
  /* From the "sign-in ended" bar: show the sign-in page once, then the app opens as usual. */
  window.__haSignInAgain = function () {
    try { localStorage.setItem("qb-signedout", "1"); } catch (e) {}
    try { location.reload(); } catch (e) {}
  };
})();
