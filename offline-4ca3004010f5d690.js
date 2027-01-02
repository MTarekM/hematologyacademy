/* Hematology Academy - offline use (z1069, kept current z1070, worker registered here z1075, offline sign-in z1078, essentials-based Ready and kept storage z1080,
   z1115: the worker owns the stored page (z1114 saves it with its start-up files); Ready means the device can start offline now; no repeat save prompts; help when the bank cannot open offline;
   Dec 31 (later): on Android browsers the section offers "Get the Android app" (app/Hematology-Academy.apk);
   Dec 31: inside the Android app (user agent HAApp/ and window.HAApp), the section says the copy
   is kept in the app's own storage and shows no install or protection hints;
   Dec 30 (later): Save everything keeps lecture pictures, downloads, guidelines and atlas pictures in
   the second copy too, and Remove takes them out of both;
   Dec 30 (second copy): the core is also kept in IndexedDB "ha-off-mirror" (the worker reads it when
   the phone has cleared Cache Storage); the report shows how many files the mirror holds;
   Dec 30: a bar when the sign-in ended by itself and the saved copy opened instead, with Sign in again;
   z1120: keep the copy: protected storage asked on every online open, an Install button where the phone offers one, a note when the phone cleared the copy, and a report the member can copy and send).
   1. After a member's bank opens online, the core (the app itself, the question bank, essays,
      conference packs) is saved on this device in the background, so the app opens with no
      internet next time. Skipped when the browser asks to save data.
   2. An "Offline use" section after "Your devices" on the profile screen shows what is saved,
      the device storage, how long offline opening lasts, and a button to save everything else
      (lecture pictures, lecture and guideline downloads, atlas pictures) with progress.
   3. A small "Offline" note shows for a few seconds when the app opened without network.
   Every file saved is the same file the site serves to anyone: the packs stay encrypted. The
   content key is handled by the entry's offline grant (ha-offline-grant), never here.
   Stores: Cache Storage ha-off-files-v1 (files whose name changes with their bytes) and
   ha-off-shell-v1 (files that keep their name); sw.js reads both. */
(function () {
  "use strict";
  if (window.__haOfflineUI) return;
  window.__haOfflineUI = 1;

  var SHELL = "ha-off-shell-v1", FILES = "ha-off-files-v1";

  /* Register the service worker here. The entry registers it on window "load", but the entry
     starts after DOMContentLoaded and usually runs after "load" has fired, so that listener
     never ran and phones had no worker: offline, the browser showed its own "No internet"
     page. This script is a deferred classic script, so it runs before "load". */
  var SWREG = null;
  try {
    if ("serviceWorker" in navigator && navigator.serviceWorker && navigator.serviceWorker.register) {
      SWREG = navigator.serviceWorker.register("sw.js").catch(function (e) {
        try { console.warn("[offline] service worker not registered:", e && e.message || e); } catch (_) {}
        return null;
      });
    }
  } catch (e) {}
  var MANIFEST = "offline-files.json";
  var BASE = new URL("./", location.href);
  var ROOTP = BASE.pathname;
  var PAGE_KEY = BASE.origin + ROOTP + "index.html";

  var LABEL = { core: "question bank, essays and conference updates", lectures: "lecture pictures",
                downloads: "lecture and guideline downloads", atlas: "atlas pictures" };

  function abs(p) { return new URL(p, BASE).href; }
  function immutable(path) {
    if (/\.bin$/.test(path)) return true;
    if (path.indexOf(ROOTP + "assets/") === 0) return true;
    if (path.indexOf(ROOTP + "atlas/") === 0) return true;
    if (/-[0-9a-f]{16}\.(js|json|css)$/.test(path)) return true;
    return false;
  }
  function keyFor(url) {
    var u = new URL(url), p = u.pathname;
    if (p === ROOTP || p === ROOTP.replace(/\/$/, "")) p = ROOTP + "index.html";
    return u.origin + p;
  }
  function mb(n) { n = Number(n) || 0; return n >= 1e9 ? (Math.round(n / 1e8) / 10) + " GB" : Math.max(n > 0 ? 1 : 0, Math.round(n / 1e6)) + " MB"; }
  function hex(buf) { var a = new Uint8Array(buf), s = ""; for (var i = 0; i < a.length; i++) s += a[i].toString(16).padStart(2, "0"); return s; }
  function hasCaches() { try { return !!window.caches && !!window.caches.open; } catch (e) { return false; } }

  async function readJSON(p) {
    var r = await fetch(abs(p) + "?_=" + Date.now(), { cache: "no-store" });
    if (!r.ok) throw new Error(p + " " + r.status);
    return r.json();
  }

  /* What there is to save, in four groups, read from the served files of this moment. */
  async function plan() {
    var man = await readJSON(MANIFEST);
    var meta = await readJSON("meta.json");
    var ei = null;
    try { ei = await readJSON("essays-index.json"); } catch (e) {}
    var g = { core: [], lectures: [], downloads: [], atlas: [] }, seen = {};
    var entry = "";
    try { var em0 = document.querySelector('meta[name="ha-entry"]'); entry = em0 && em0.content ? keyFor(abs(em0.content)) : ""; } catch (e) {}
    /* Essential: what the app needs to start and open the bank. Ready depends on these only, so
       a new add-on file or pack from a later build is saved in the background without the
       section saying the copy is not ready. */
    function essential(path, k, metaKey) {
      if (metaKey !== undefined) return /^(d|s|l|x)$/.test(metaKey);
      var rel = new URL(abs(path)).pathname.slice(ROOTP.length);
      if (/^(index\.html|config\.json|meta\.json|version\.json|admin-config\.js)$/.test(rel)) return true;
      if (/^assets\/.+\.(js|css)$/.test(rel)) return true;
      return k === entry;
    }
    function add(group, path, sz, h, metaKey) {
      var url = abs(path), k = keyFor(url);
      if (seen[k]) return;
      seen[k] = 1;
      g[group].push({ url: url, key: k, sz: Number(sz) || 0, h: h || "", imm: immutable(new URL(url).pathname), ess: group === "core" && essential(path, k, metaKey),
        bank: metaKey !== undefined && /^(d|s|l|x)$/.test(metaKey), grp: group });
    }
    (man.shell || []).forEach(function (f) { add("core", f.p, f.sz); });
    try {
      var em = document.querySelector('meta[name="ha-entry"]');
      if (em && em.content) add("core", em.content);
      Array.prototype.forEach.call(document.querySelectorAll("script[src]"), function (s) {
        var u = new URL(s.src, location.href);
        if (u.origin === location.origin && u.pathname.indexOf(ROOTP) === 0) add("core", u.pathname.slice(ROOTP.length));
      });
      var im = document.querySelector("script[type=importmap]");
      var map = im ? JSON.parse(im.textContent || "{}") : {};
      Object.keys((map && map.imports) || {}).forEach(function (k) { add("core", map.imports[k]); });
    } catch (e) {}
    var esz = {};
    (man.essays || []).forEach(function (f) { esz[f.p] = f.sz; });
    ((ei && ei.packs) || []).forEach(function (p) { if (p && p.n) add("core", p.n, esz[p.n]); });
    (meta.files || []).forEach(function (f) {
      var k = String(f.k || "");
      var grp = k.indexOf("dl:") === 0 ? "downloads" : (/^L\d+$/.test(k) ? "lectures" : "core");
      add(grp, f.n, f.sz, f.h, k);
    });
    (man.atlas || []).forEach(function (f) { add("atlas", f.p, f.sz); });
    return { groups: g, build: man.build || "", sig: String((meta.files || []).length) + ":" + String(meta.build || "") };
  }

  /* ---------- the IndexedDB mirror of the core (same store the worker reads) ---------- */
  var MDB = "ha-off-mirror", MST = "f", MDBP = null;
  function mdb() {
    if (MDBP) return MDBP;
    MDBP = new Promise(function (res, rej) {
      var r;
      try { r = indexedDB.open(MDB, 1); } catch (e) { rej(e); return; }
      r.onupgradeneeded = function () { try { r.result.createObjectStore(MST); } catch (e) {} };
      r.onsuccess = function () { var db = r.result; db.onversionchange = function () { try { db.close(); } catch (e) {} MDBP = null; }; res(db); };
      r.onerror = function () { rej(r.error); };
    }).catch(function (e) { MDBP = null; throw e; });
    return MDBP;
  }
  function mreq(mode, fn) {
    return mdb().then(function (db) {
      return new Promise(function (res) {
        try {
          var tx = db.transaction(MST, mode), q = fn(tx.objectStore(MST));
          if (mode === "readonly") { q.onsuccess = function () { res(q.result === undefined ? null : q.result); }; q.onerror = function () { res(null); }; }
          else { tx.oncomplete = function () { res(true); }; tx.onerror = function () { res(false); }; tx.onabort = function () { res(false); }; }
        } catch (e) { res(null); }
      });
    }).catch(function () { return null; });
  }
  function mGet(k) { return mreq("readonly", function (st) { return st.get(k); }); }
  function mPut(k, buf, type) { return mreq("readwrite", function (st) { return st.put({ b: buf, t: type || "", s: buf.byteLength, at: Date.now() }, k); }); }
  function mDel(k) { return mreq("readwrite", function (st) { return st.delete(k); }); }
  async function mKeys() { var ks = await mreq("readonly", function (st) { return st.getAllKeys(); }); return Array.isArray(ks) ? ks : []; }
  function hasIDB() { try { return !!window.indexedDB; } catch (e) { return false; } }

  async function storedKeys() {
    var have = {};
    for (var name of [FILES, SHELL]) {
      try {
        var c = await caches.open(name), ks = await c.keys();
        ks.forEach(function (r) { have[keyFor(r.url)] = 1; });
      } catch (e) {}
    }
    if (hasIDB()) { try { (await mKeys()).forEach(function (k) { have[k] = 1; }); } catch (e) {} }
    return have;
  }
  async function status(p) {
    var have = await storedKeys(), out = {};
    Object.keys(p.groups).forEach(function (n) {
      var t = { n: 0, have: 0, bytes: 0, haveBytes: 0, ess: 0, essHave: 0 };
      p.groups[n].forEach(function (it) {
        t.n++; t.bytes += it.sz;
        if (it.ess) t.ess++;
        if (have[it.key]) { t.have++; t.haveBytes += it.sz; if (it.ess) t.essHave++; }
      });
      out[n] = t;
    });
    return { groups: out, have: have };
  }

  async function saveOne(it, onBytes) {
    var res = await fetch(it.url, { cache: it.imm ? "force-cache" : "no-store", headers: { "x-ha-offline": "1" } });
    if (!res.ok) throw new Error("http " + res.status);
    var parts = [], got = 0;
    if (res.body && res.body.getReader) {
      var rd = res.body.getReader();
      for (;;) {
        var x = await rd.read();
        if (x.done) break;
        parts.push(x.value); got += x.value.length;
        if (onBytes) onBytes(x.value.length);
      }
    } else {
      var b = new Uint8Array(await res.arrayBuffer());
      parts.push(b); got = b.length;
      if (onBytes) onBytes(b.length);
    }
    var buf = new Uint8Array(got), off = 0;
    parts.forEach(function (p) { buf.set(p, off); off += p.length; });
    if (it.sz && it.imm && got !== it.sz) throw new Error("short read " + got + " of " + it.sz);
    if (it.h && it.h.length === 64) {
      var d = hex(await crypto.subtle.digest("SHA-256", buf));
      if (d !== it.h) throw new Error("hash mismatch");
    }
    var type = res.headers.get("content-type") || "";
    if (!type && /\.m?js$/.test(it.url)) type = "text/javascript";
    var c = await caches.open(it.imm ? FILES : SHELL);
    await c.put(it.key, new Response(buf.slice(0), { status: 200, headers: type ? { "content-type": type } : {} }));
    if (hasIDB()) { try { await mPut(it.key, buf.buffer, type); } catch (e) {} }
  }

  var RUN = null;
  /* Save every missing item of the named groups. Never runs twice at once. */
  async function save(p, names, opt) {
    if (RUN) return RUN.promise;
    opt = opt || {};
    var have = await storedKeys(), todo = [], total = 0;
    names.forEach(function (n) {
      p.groups[n].forEach(function (it) {
        // The page itself is stored by the worker, only once every file it needs is here.
        if (it.key === PAGE_KEY) return;
        if (!have[it.key] || !it.imm) { todo.push(it); total += it.sz; }
      });
    });
    var st = { total: total, done: 0, files: todo.length, filesDone: 0, failed: [], stop: false };
    RUN = st;
    var workers = opt.workers || 4, i = 0;
    st.promise = (async function () {
      async function worker() {
        while (!st.stop && i < todo.length) {
          var it = todo[i++], counted = 0;
          try {
            await saveOne(it, function (n) { counted += n; st.done += n; if (opt.progress) opt.progress(st); });
          } catch (e) {
            st.done -= counted;
            st.failed.push(it.url);
          }
          st.filesDone++;
          if (opt.progress) opt.progress(st);
        }
      }
      var ws = [];
      for (var w = 0; w < workers; w++) ws.push(worker());
      await Promise.all(ws);
      if (!st.stop && opt.prune) await prune(p);
      return st;
    })().finally(function () { RUN = null; });
    return st.promise;
  }
  /* Drop saved page-store parts that the served meta.json no longer names (replaced packs). */
  async function prune(p) {
    var keep = {};
    Object.keys(p.groups).forEach(function (n) { p.groups[n].forEach(function (it) { keep[it.key] = 1; }); });
    try {
      var c = await caches.open(FILES), ks = await c.keys();
      for (var r of ks) { var k = keyFor(r.url); if (/\.bin$/.test(k) && !keep[k]) await c.delete(r); }
    } catch (e) {}
    if (hasIDB()) { try { for (var mk of await mKeys()) { if (/\.bin$/.test(mk) && !keep[mk]) await mDel(mk); } } catch (e) {} }
  }
  async function removeExtras(p) {
    var c = await caches.open(FILES);
    for (var n of ["lectures", "downloads", "atlas"]) {
      for (var it of p.groups[n]) { try { await c.delete(it.key); } catch (e) {} if (hasIDB()) { try { await mDel(it.key); } catch (e) {} } }
    }
  }

  /* Jan 2: an Android app report showed the start page never stored in Cache Storage (the
     worker's own copy failed in the app's web view), so with no network the worker had nothing
     to open. Once every other core file of this build is stored, the page stores its own start
     page too, only when the server's page is this same build. */
  async function ensurePage(p) {
    try {
      if (!p || !p.groups || !p.groups.core || navigator.onLine === false) return;
      var have = await storedKeys();
      if (have[PAGE_KEY]) return;
      for (var it of p.groups.core) if (it.key !== PAGE_KEY && !have[it.key]) return;
      var mine = ""; try { var mm = document.querySelector('meta[name="ha-build"]'); mine = (mm && mm.content) || ""; } catch (e) {}
      var res = await fetch(ROOTP + "index.html?_=" + Date.now(), { cache: "no-store", headers: { "x-ha-offline": "1" } });
      if (!res.ok) return;
      var html = await res.text();
      var m = /<meta name="ha-build" content="([^"]+)"/.exec(html);
      if (!m || !mine || m[1] !== mine || (p.build && m[1] !== p.build)) return;
      var buf = new TextEncoder().encode(html), type = "text/html; charset=utf-8";
      var c = await caches.open(SHELL);
      await c.put(PAGE_KEY, new Response(buf.slice(0), { status: 200, headers: { "content-type": type } }));
      if (hasIDB()) { try { await mPut(PAGE_KEY, buf.buffer, type); } catch (e) {} }
    } catch (e) {}
  }

  /* ---------- background save of the core ---------- */
  async function grant() { try { return window.__haOfflineGrant ? await window.__haOfflineGrant() : null; } catch (e) { return null; } }
  function saveData() { try { return !!(navigator.connection && navigator.connection.saveData); } catch (e) { return false; } }
  var autoTried = false;
  function wantsAll() { try { return localStorage.getItem("ha-off-all") === "1"; } catch (e) { return false; } }
  async function autoCore() {
    if (autoTried || !hasCaches()) return;
    if (!window.__haAppReady || navigator.onLine === false || window.__haOfflineMode || saveData()) return;
    if (!(await grant())) return;
    autoTried = true;
    window.__haOffChecked = Date.now();
    /* Ask the browser to keep this site's storage (Chrome decides by itself, without a prompt),
       so the saved copy is not cleared under storage pressure. */
    try { await persisted(true); } catch (e) {}
    try {
      var p = await plan();
      var mark = p.build + "|" + p.sig;
      var s = await status(p);
      // A member who pressed Save everything keeps everything current: new packs, lectures,
      // downloads and atlas pictures are saved on each online open too.
      var names = wantsAll() ? ["core", "lectures", "downloads", "atlas"] : ["core"];
      var done = false;
      try { done = localStorage.getItem("ha-off-core") === mark + "|" + names.length; } catch (e) {}
      var complete = names.every(function (n) { return s.groups[n].have === s.groups[n].n; });
      if (done && complete) { await ensurePage(p); return; }
      var r = await save(p, names, { workers: 2, prune: true, progress: function () { render(); } });
      await ensurePage(p);
      if (!r.failed.length) { try { localStorage.setItem("ha-off-core", mark + "|" + names.length); } catch (e) {} }
      try { if (r.failed.length) localStorage.setItem("ha-off-failed", "1"); else localStorage.removeItem("ha-off-failed"); } catch (e) {}
      try { var lg = await logNow(); if (lg && lg.n >= 20 && lg.pg) LOST = null; } catch (e) {}
    } catch (e) {
      try { console.info("[offline] core save stopped:", e && e.message || e); } catch (_) {}
    }
    render();
  }

  /* ---------- keeping the copy, and evidence when the phone clears it (z1119) ----------
     Nothing in the app deletes the saved copy as a whole. A browser clears a site's saved files
     (Cache Storage, IndexedDB and the worker together) when the phone runs low on space, unless the
     site has protected ("persistent") storage. localStorage is not part of that clearing, so a short
     log there shows afterwards when a complete copy was last seen and that it went. Nothing personal
     is logged: counts, sizes, the build and yes/no flags. */
  var LOGK = "ha-off-log";
  function readLog() { try { var a = JSON.parse(localStorage.getItem(LOGK) || "[]"); return Array.isArray(a) ? a : []; } catch (e) { return []; } }
  async function snapshot() {
    var n = 0, page = false;
    for (var name of [FILES, SHELL]) {
      try { var c = await caches.open(name), ks = await c.keys(); n += ks.length; if (name === SHELL) page = ks.some(function (r) { return keyFor(r.url) === PAGE_KEY; }); } catch (e) {}
    }
    var mi = -1; if (hasIDB()) { try { mi = (await mKeys()).length; } catch (e) {} }
    var est = null; try { est = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : null; } catch (e) {}
    var per = await persisted(false);
    var g = null; try { g = await grant(); } catch (e) {}
    var b = ""; try { var m = document.querySelector('meta[name="ha-build"]'); b = m && m.content || ""; } catch (e) {}
    return { t: Date.now(), b: b, n: n, pg: page ? 1 : 0, p: per === true ? 1 : (per === false ? 0 : -1), g: g ? 1 : 0,
      u: est && est.usage ? Math.round(est.usage / 1e6) : -1, q: est && est.quota ? Math.round(est.quota / 1e6) : -1,
      i: standalone() ? 1 : 0, on: navigator.onLine === false ? 0 : 1, sd: saveData() ? 1 : 0, mi: mi };
  }
  var LOST = null;
  async function logNow() {
    if (!hasCaches()) return null;
    var cur = await snapshot(), log = readLog(), prev = null;
    for (var i = log.length - 1; i >= 0; i--) { if (log[i].n >= 20 && log[i].pg) { prev = log[i]; break; } }
    var last = log.length ? log[log.length - 1] : null;
    // A full copy was seen before, and now almost nothing is saved: the phone cleared it.
    if (prev && cur.n < 5 && (!last || last.n >= 5 || last.lost)) { cur.lost = prev.t; }
    if (cur.n < 5 && last && last.lost && !cur.lost) cur.lost = last.lost;
    if (cur.lost) LOST = { at: cur.lost, files: prev ? prev.n : 0, mi: cur.mi };
    log.push(cur);
    while (log.length > 30) log.shift();
    try { localStorage.setItem(LOGK, JSON.stringify(log)); } catch (e) {}
    return cur;
  }
  function reportText() {
    var log = readLog(), lines = ["Hematology Academy offline report", "now: " + new Date().toISOString() + " " + (navigator.userAgent || "")];
    lines.push("t | build | files | page | protected | signin | MB used/quota | installed | online | savedata | cleared | mirror");
    log.forEach(function (e) {
      lines.push([new Date(e.t).toISOString().slice(0, 16), e.b, e.n, e.pg, e.p, e.g, e.u + "/" + e.q, e.i, e.on, e.sd, e.lost ? new Date(e.lost).toISOString().slice(0, 16) : "", e.mi === undefined ? "" : e.mi].join(" | "));
    });
    return lines.join("\n");
  }
  var INSTALL = null;
  try {
    window.addEventListener("beforeinstallprompt", function (ev) { try { ev.preventDefault(); } catch (e) {} INSTALL = ev; if (BOX) render(); });
    window.addEventListener("appinstalled", function () { INSTALL = null; try { persisted(true).then(function () { if (BOX) refresh(); }); } catch (e) {} });
  } catch (e) {}
  async function install() {
    var ev = INSTALL; if (!ev) return;
    INSTALL = null;
    try { await ev.prompt(); var r = ev.userChoice ? await ev.userChoice : null; VIEW.msg = r && r.outcome === "accepted" ? "Installed. Open Hematology Academy from its icon from now on." : ""; } catch (e) {}
    try { await persisted(true); } catch (e) {}
    await refresh();
  }
  async function copyReport() {
    var t = reportText();
    try { await navigator.clipboard.writeText(t); VIEW.msg = "Report copied. Paste it in a message to the owner."; }
    catch (e) { VIEW.report = t; VIEW.msg = "Copy the report below and paste it in a message to the owner."; }
    render();
  }

  /* ---------- the Offline use section ---------- */
  var BOX = null, VIEW = { p: null, s: null, est: null, g: null, msg: "", armed: false };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") e.textContent = attrs[k];
      else if (k === "on") e.addEventListener("click", attrs[k]);
      else e.setAttribute(k, attrs[k]);
    });
    (kids || []).forEach(function (c) { if (c) e.appendChild(c); });
    return e;
  }
  function android() { try { return /Android/i.test(navigator.userAgent || ""); } catch (e) { return false; } }
  function ios() { try { return /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1); } catch (e) { return false; } }
  function inApp() { try { return /HAApp\//.test(navigator.userAgent || "") && !!window.HAApp; } catch (e) { return false; } }
  function standalone() { if (inApp()) return true; try { return (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true; } catch (e) { return false; } }
  function line(t) { return el("small", { style: "display:block;margin-top:4px", text: t }); }

  async function workerReady() {
    try {
      if (!navigator.serviceWorker) return false;
      if (navigator.serviceWorker.controller) return true;
      var r = SWREG ? await SWREG : null;
      return !!(r && r.active);
    } catch (e) { return false; }
  }
  async function persisted(ask) {
    try {
      if (!navigator.storage || !navigator.storage.persisted) return null;
      if (await navigator.storage.persisted()) return true;
      if (ask && navigator.storage.persist && !/Firefox\//.test(navigator.userAgent || "")) return await navigator.storage.persist();
      return false;
    } catch (e) { return null; }
  }
  async function refresh() {
    VIEW.persisted = await persisted(false);
    try { VIEW.sw = await workerReady(); } catch (e) { VIEW.sw = false; }
    try { VIEW.g = await grant(); } catch (e) { VIEW.g = null; }
    if (hasCaches()) {
      try { VIEW.p = await plan(); VIEW.s = await status(VIEW.p); } catch (e) { VIEW.msg = VIEW.msg || ""; }
      try {
        var b = { n: 0, have: 0 };
        if (VIEW.p) VIEW.p.groups.core.forEach(function (it) { if (it.bank) { b.n++; if (VIEW.s.have[it.key]) b.have++; } });
        VIEW.bank = b;
      } catch (e) { VIEW.bank = null; }
    }
    try { VIEW.est = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : null; } catch (e) { VIEW.est = null; }
    render();
  }

  function render() {
    if (!BOX) return;
    var kids = [el("b", { text: "Offline use" })];
    if (!hasCaches()) {
      kids.push(line("This browser cannot keep an offline copy. Use Chrome, Edge, Safari or Firefox."));
    } else {
      var g = VIEW.g;
      if (g) {
        var until = new Date(g.until);
        kids.push(line("This device can open the bank without internet until " + until.toLocaleDateString() +
          ". Each time you open it online, that date moves " + g.days + " days on."));
      } else {
        kids.push(line("Open the bank once while online on this device, and it will also open here without internet."));
      }
      var s = VIEW.s && VIEW.s.groups;
      if (s) {
        var c = s.core;
        /* Ready means this device can start offline now: a stored start page (the worker stores it
           only together with all its start-up files), the offline sign-in and the question bank.
           Files of a newer build still arriving do not make it "not ready": the stored copy opens. */
        var bank = VIEW.bank || { n: 0, have: 0 };
        var pageSaved = !!(VIEW.s.have && VIEW.s.have[PAGE_KEY]);
        var ready = !!VIEW.g && VIEW.sw && pageSaved && bank.n > 0 && bank.have === bank.n;
        var updating = ready && c.have < c.n;
        kids.push(el("p", { class: ready ? "en-ok" : "en-note", role: "status", style: "margin:6px 0 0;font-weight:700",
          text: ready ? "Ready: this device will open the app with no internet." + (updating ? " An update is being saved in the background; until it is, the saved copy opens offline." : "")
            : !VIEW.sw ? "Not ready yet: close the app and open it again once while online to finish setting up offline use."
            : !VIEW.g ? "Not ready yet: open the question bank once while online."
            : "Not ready yet: saving the app and question bank (" + c.essHave + " of " + c.ess + " files). Keep the app open online until this says Ready." }));
        if (LOST) kids.push(el("p", { class: "en-note", role: "status", style: "margin:6px 0 0",
          text: LOST.mi >= 20
            ? "The phone cleared the browser's copy of the saved files after " + new Date(LOST.at).toLocaleDateString() + ". The app keeps a second copy of everything you saved, so it still opens without internet."
            : "The phone cleared the saved copy after " + new Date(LOST.at).toLocaleDateString() + " (" + LOST.files + " files were saved then). It is being saved again now." }));
        if (inApp()) kids.push(line("Kept in the app's own storage: the browser and phone cleaners don't clear it. Only Clear storage or uninstalling the app removes it."));
        else if (VIEW.persisted !== null && VIEW.persisted !== undefined) kids.push(line(VIEW.persisted
          ? "Protected storage: this copy stays on the device until you remove it; only changed files are fetched again."
          : standalone()
            ? "Storage is not protected yet: the phone may clear this copy when it runs low on space. Keep some free space; the app asks for protection each time it opens online."
            : "Storage is not protected: the phone may clear this copy when it runs low on space. Install the app so the phone keeps it."));
        if (!inApp() && android()) {
          kids.push(el("a", { class: "en-mini", style: "display:inline-block;margin-top:6px;text-decoration:none", href: "app/Hematology-Academy.apk", download: "Hematology-Academy.apk",
            text: "Get the Android app" }));
          kids.push(line("The app keeps everything you save in its own storage, which the phone's cleaners don't clear. Open the downloaded file, allow installs from Chrome once, then tap Install."));
        }
        if (INSTALL && !standalone()) kids.push(el("button", { type: "button", class: "en-mini", style: "margin-top:6px", text: "Install the app (keeps the saved copy)", on: install }));
        else if (!standalone() && !VIEW.persisted && !ios()) kids.push(line("To install: open Chrome's menu (the three dots) and choose Install app or Add to Home screen."));
        kids.push(line(c.have === c.n
          ? "Saved for offline: the app, " + LABEL.core + " (" + mb(c.bytes) + ")."
          : "Saved for offline: the app, " + LABEL.core + " (" + c.have + " of " + c.n + " files; the rest are new and on their way)."));
        var missing = [], rest = 0, all = 0;
        ["lectures", "downloads", "atlas"].forEach(function (n) {
          var t = s[n]; all += t.bytes;
          if (t.have < t.n) { missing.push(LABEL[n] + " (" + mb(t.bytes - t.haveBytes) + ")"); rest += t.bytes - t.haveBytes; }
        });
        var all2 = wantsAll();
        kids.push(line(missing.length ? (all2 ? "New since your last save, being saved by itself: " : "Not saved yet: ") + missing.join(", ") + "."
          : "Lecture pictures, downloads and atlas pictures are saved too (" + mb(all) + ")."));
        if (all2) kids.push(line("New content is saved by itself each time you open the app online."));
        var run = RUN;
        if (run) {
          var pct = run.total ? Math.min(100, Math.round(run.done / run.total * 100)) : Math.round(run.filesDone / Math.max(1, run.files) * 100);
          kids.push(el("div", { class: "en-bar", role: "progressbar", "aria-label": "Saving for offline use", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(pct), style: "margin-top:8px" },
            [el("i", { style: "width:" + pct + "%" })]));
          kids.push(line("Saving: " + mb(run.done) + " of " + mb(run.total) + " (" + run.filesDone + " of " + run.files + " files)."));
          if (run.big) kids.push(el("button", { type: "button", class: "en-mini en-mini-ghost", style: "margin-top:6px", text: "Stop", on: function () { run.stop = true; VIEW.msg = "Stopped. What was saved stays saved."; } }));
        } else {
          var btns = [];
          var coreMissing = c.have < c.n;
          // After Save everything, new content is saved by itself on each online open, so the
          // button only comes back when that last save could not finish.
          var lastFailed = false;
          try { lastFailed = localStorage.getItem("ha-off-failed") === "1"; } catch (e) {}
          if (VIEW.g && ((!all2 && missing.length) || (all2 && lastFailed && (missing.length || coreMissing))))
            btns.push(el("button", { type: "button", class: "en-mini", text: (all2 ? "Retry saving (" : "Save everything (") + mb(rest + (coreMissing ? c.bytes - c.haveBytes : 0)) + ")", on: saveAll }));
          if (s.lectures.have + s.downloads.have + s.atlas.have > 0) {
            btns.push(el("button", { type: "button", class: "en-mini en-mini-ghost", text: VIEW.armed ? "Press again to remove" : "Remove pictures and downloads", on: removeAll }));
          }
          if (btns.length) kids.push(el("div", { style: "display:flex;gap:8px;flex-wrap:wrap;margin-top:8px" }, btns));
        }
      }
      if (VIEW.msg) kids.push(el("p", { class: "en-note", role: "status", style: "margin:6px 0 0", text: VIEW.msg }));
      var est = VIEW.est;
      if (est && est.quota) kids.push(line("Storage: this site uses " + mb(est.usage) + "; about " + mb(Math.max(0, est.quota - est.usage)) + " more is available to it on this device."));
      if (VIEW.g && !RUN) {
        kids.push(line("Signing out keeps offline sign-in for this account on this device. On a shared device, remove it:"));
        kids.push(el("button", { type: "button", class: "en-mini en-mini-ghost", style: "margin-top:4px", text: VIEW.armedG ? "Press again to remove offline sign-in" : "Remove offline sign-in from this device", on: forgetGrant }));
      }
      if (ios() && !standalone()) kids.push(line("On iPhone and iPad, add Hematology Academy to your Home Screen so the phone keeps this copy."));
      kids.push(el("button", { type: "button", class: "en-mini en-mini-ghost", style: "margin-top:8px", text: "Copy offline report", on: copyReport }));
      if (VIEW.report) kids.push(el("textarea", { readonly: "readonly", style: "width:100%;min-height:90px;margin-top:6px;font:11px monospace" }, [document.createTextNode(VIEW.report)]));
      kids.push(line("ASH Image Bank pictures come from ASH's own site, so they still need internet."));
    }
    BOX.textContent = "";
    kids.forEach(function (k) { BOX.appendChild(k); });
  }

  async function saveAll() {
    if (RUN || !VIEW.p) return;
    VIEW.msg = ""; VIEW.armed = false;
    try { if (navigator.storage && navigator.storage.persist) await navigator.storage.persist(); } catch (e) {}
    var s = VIEW.s.groups, need = 0;
    ["core", "lectures", "downloads", "atlas"].forEach(function (n) { need += s[n].bytes - s[n].haveBytes; });
    var est = VIEW.est;
    if (est && est.quota && need > (est.quota - est.usage) * 0.95) {
      VIEW.msg = "This device has about " + mb(est.quota - est.usage) + " free for the site, and saving everything needs " + mb(need) + ". Free some space and try again.";
      render(); return;
    }
    var pr = save(VIEW.p, ["core", "lectures", "downloads", "atlas"], { workers: 4, prune: true, progress: render });
    if (RUN) RUN.big = true;
    render();
    var r = await pr;
    if (!r.stop && !r.failed.length) { try { localStorage.setItem("ha-off-all", "1"); localStorage.removeItem("ha-off-failed"); } catch (e) {} }
    VIEW.msg = r.stop ? VIEW.msg : (r.failed.length ? r.failed.length + " files could not be saved. Press Save again to retry them." : "Everything is saved for offline use.");
    await refresh();
  }
  async function forgetGrant() {
    if (!VIEW.armedG) { VIEW.armedG = true; render(); setTimeout(function () { VIEW.armedG = false; render(); }, 5000); return; }
    VIEW.armedG = false;
    try { if (window.__haOfflineClear) await window.__haOfflineClear(); VIEW.msg = "Offline sign-in removed from this device. It comes back the next time you open the bank online."; } catch (e) {}
    await refresh();
  }
  async function removeAll() {
    if (!VIEW.armed) { VIEW.armed = true; render(); setTimeout(function () { VIEW.armed = false; render(); }, 5000); return; }
    VIEW.armed = false;
    try { localStorage.removeItem("ha-off-all"); } catch (e) {}
    try { await removeExtras(VIEW.p); VIEW.msg = "Removed. The app and the question bank stay saved."; } catch (e) { VIEW.msg = "Could not remove them just now."; }
    await refresh();
  }

  function mount() {
    var devs = document.querySelectorAll('[aria-label="Your devices"]');
    for (var i = 0; i < devs.length; i++) {
      var d = devs[i];
      if (d.closest && d.closest(".en-card")) continue; // the sign-in gate's device-limit box
      if (d.nextElementSibling && d.nextElementSibling.getAttribute("data-ha-offline") === "1") { BOX = d.nextElementSibling; return; }
      BOX = el("div", { class: "en-devs", role: "region", "aria-label": "Offline use", "data-ha-offline": "1", style: "flex-basis:100%" });
      d.parentNode.insertBefore(BOX, d.nextSibling);
      render();
      refresh();
      return;
    }
    if (BOX && !BOX.isConnected) BOX = null;
  }

  /* ---------- offline sign-in on the sign-in page ---------- */
  var GATE = null;
  async function gateBox() {
    var card = null, gbtn = null, cards = document.querySelectorAll(".en-card");
    for (var ci = 0; ci < cards.length && !gbtn; ci++) {
      var cand = cards[ci].querySelectorAll(".en-g");
      for (var cj = 0; cj < cand.length; cj++) if (!(cand[cj].closest && cand[cj].closest('[data-ha-offline-gate="1"]'))) { card = cards[ci]; gbtn = cand[cj]; break; }
    }
    var off = navigator.onLine === false;
    if (!card || !gbtn || !off) { if (GATE) { try { GATE.remove(); } catch (e) {} GATE = null; } return; }
    if (GATE && GATE.isConnected) return;
    var g = null;
    try { g = window.__haOfflineGrant ? await window.__haOfflineGrant(true) : null; } catch (e) { g = null; }
    if (GATE && GATE.isConnected) return;
    var kids = [el("b", { text: "You're offline" })];
    if (g && g.email) {
      kids.push(line("This device can open your saved copy without internet until " + new Date(g.until).toLocaleDateString() + "."));
      var b = el("button", { type: "button", class: "en-g", style: "margin-top:8px", text: "Sign in offline as " + g.email, on: async function () {
        b.disabled = true; b.textContent = "Opening your saved copy...";
        var ok = false;
        try { ok = await window.__haOfflineSignIn(); } catch (e) { ok = false; }
        if (!ok) { b.disabled = false; b.textContent = "Sign in offline as " + g.email; msg.textContent = "The internet is back, so sign in with Google above."; }
      } });
      var msg = el("p", { class: "en-note", role: "status", style: "margin:6px 0 0" });
      kids.push(b, msg);
    } else {
      kids.push(line("Signing in needs internet the first time on this device. After you open the question bank once online, you can sign in here without internet for 30 days."));
    }
    GATE = el("section", { class: "en-step", "aria-label": "Offline sign-in", "data-ha-offline-gate": "1", style: "display:block" }, [el("div", { class: "en-body" }, kids)]);
    var form = card.querySelector("form");
    if (form) form.insertBefore(GATE, form.firstChild); else card.appendChild(GATE);
  }

  /* ---------- the sign-in ended by itself (Dec 30) ----------
     The entry's grant opened the saved copy because this device's sign-in had ended, though the
     network answers. Say so once, quietly, and offer to sign in again; nothing is blocked. */
  var lapseShown = false;
  /* Jan 1: a sign-in that is still stored with its renewal token has not ended: the sign-in
     library renews it as soon as the sign-in service answers (a phone just woken often has no
     connection for a few seconds). Only a sign-in with nothing stored gets the bar. */
  function storedSignIn() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf("sb-") === 0 && k.indexOf("-auth-token") > 0) { var s = JSON.parse(localStorage.getItem(k) || "null"); if (s && s.refresh_token) return true; }
      }
    } catch (e) {}
    return false;
  }
  function lapseBar() {
    if (lapseShown || !window.__haSignInLapsed || !window.__haAppReady) return;
    if (storedSignIn()) return;
    lapseShown = true;
    var bar = el("div", { role: "status", "data-ha-lapse": "1",
      style: "position:fixed;left:8px;right:8px;bottom:10px;z-index:2147483000;background:#fff;color:#2b0d10;border:1px solid #f0c9cc;border-radius:12px;box-shadow:0 4px 18px rgba(0,0,0,.18);font:14px/1.45 system-ui,-apple-system,sans-serif;padding:10px 12px;display:flex;gap:10px;align-items:center;flex-wrap:wrap" }, [
      el("span", { style: "flex:1 1 220px", text: "Your sign-in on this device ended, so the app opened your saved copy. Sign in again when it suits you to keep your progress in your account." })
    ]);
    bar.appendChild(el("button", { type: "button", class: "en-mini", text: "Sign in again", on: function () { try { window.__haSignInAgain && window.__haSignInAgain(); } catch (e) {} } }));
    bar.appendChild(el("button", { type: "button", class: "en-mini en-mini-ghost", text: "Later", on: function () { try { bar.remove(); } catch (e) {} } }));
    (document.body || document.documentElement).appendChild(bar);
  }

  /* ---------- the brief Offline note ---------- */
  var noted = false;
  function note() {
    if (noted || window.__haSignInLapsed || !(window.__haOfflineMode || navigator.onLine === false) || !window.__haAppReady) return;
    noted = true;
    var n = el("div", { role: "status", "data-ha-offline-note": "1",
      style: "position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:2147483000;background:#222;color:#fff;font:13px/1.4 system-ui,-apple-system,sans-serif;padding:6px 14px;border-radius:14px;opacity:.92",
      text: "Offline: you are using the copy saved on this device." });
    (document.body || document.documentElement).appendChild(n);
    setTimeout(function () { try { n.remove(); } catch (e) {} }, 5000);
  }

  /* ---------- help when the bank cannot open offline ---------- */
  function bankHelp() {
    var off = navigator.onLine === false || !!window.__haOfflineMode;
    // Take away a help line whose error is gone (the app redraws), or once the network is back.
    var old = document.querySelectorAll('[data-ha-offline-help="1"]');
    for (var j = 0; j < old.length; j++) {
      var pv = old[j].previousElementSibling;
      if (!off || !pv || (pv.textContent || "").indexOf("Could not open the bank") !== 0) { try { old[j].remove(); } catch (e) {} }
    }
    if (!off) return;
    var cands = document.querySelectorAll("p, div, span");
    for (var i = 0; i < cands.length; i++) {
      var e = cands[i];
      if (e.children && e.children.length) continue;
      var t = e.textContent || "";
      if (t.indexOf("Could not open the bank") !== 0) continue;
      var nx = e.nextElementSibling;
      if (nx && nx.getAttribute && nx.getAttribute("data-ha-offline-help") === "1") continue;
      var h = el("p", { class: "en-note", role: "status", "data-ha-offline-help": "1", style: "margin:6px 0 0",
        text: "You are offline, and part of the question bank is not saved on this phone yet. Connect to the internet, open the question bank once, and wait until Offline use on your profile says Ready. After that it opens here without internet." });
      if (e.parentNode) e.parentNode.insertBefore(h, e.nextSibling);
    }
  }

  var tick = 0;
  function poll() {
    tick++;
    try { mount(); } catch (e) {}
    try { note(); } catch (e) {}
    try { gateBox(); } catch (e) {}
    try { bankHelp(); } catch (e) {}
    try { lapseBar(); } catch (e) {}
    if (window.__haAppReady && !autoTried && !poll.auto) { poll.auto = 1; setTimeout(function () { poll.auto = 0; autoCore(); }, 4000); }
  }
  try {
    new MutationObserver(function () { if (!poll.q) { poll.q = 1; setTimeout(function () { poll.q = 0; poll(); }, 300); } })
      .observe(document.documentElement, { childList: true, subtree: true });
  } catch (e) {}
  setInterval(poll, 2000);
  window.addEventListener("online", function () { autoTried = false; poll(); });
  try {
    setTimeout(function () {
      (navigator.onLine !== false ? persisted(true) : Promise.resolve(null)).catch(function () {}).then(function () { return logNow(); })
        .then(function () { if (BOX) refresh(); }).catch(function () {});
    }, 3000);
  } catch (e) {}
  window.addEventListener("offline", function () { poll(); });
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState !== "visible" || RUN) return;
    if (BOX) refresh();
    // At most every 30 minutes, look again for content added since the last save.
    if (Date.now() - (window.__haOffChecked || 0) > 18e5) autoTried = false;
  });

  /* Dec 31: a bar at the bottom of the page. On Android browsers it offers the app to new and
     existing members alike (hidden for 7 days by its close button). Inside the app it appears only
     when app/app-version.json names a newer app than this one, and its link opens the new app
     file in Chrome, which installs it over this one and keeps everything saved. */
  var APK_SITE = "app/Hematology-Academy.apk";
  var APK_OFFSITE = "https://raw.githubusercontent.com/MTarekM/hematologyacademy/main/app/Hematology-Academy.apk";
  function appBar(msg, href, btn, hideKey, hideMs, dl, act) {
    try {
      if (document.getElementById("ha-appbar")) return;
      if (+(localStorage.getItem(hideKey) || 0) > Date.now()) return;
      var bs = "background:#facc15;color:#111;font-weight:700;border-radius:8px;padding:8px 12px;text-decoration:none;white-space:nowrap;border:0;font:inherit;font-weight:700;cursor:pointer";
      var a = href ? el("a", { href: href, style: bs, text: btn }) : el("button", { type: "button", style: bs, text: btn });
      if (dl) a.setAttribute("download", "Hematology-Academy.apk");
      if (!href) a.addEventListener("click", function () { try { localStorage.setItem(hideKey, String(Date.now() + hideMs)); } catch (e) {} try { act && act(); } catch (e) {} });
      var x = el("button", { type: "button", "aria-label": "Close", style: "background:none;border:0;color:#fff;font-size:22px;line-height:1;padding:4px 6px;cursor:pointer", text: "\u00d7" });
      var bar = el("div", { id: "ha-appbar", role: "region", "aria-label": "Hematology Academy app",
        style: "position:fixed;left:8px;right:8px;bottom:calc(8px + env(safe-area-inset-bottom,0px));z-index:2147483000;display:flex;align-items:center;gap:10px;background:#7f1d1d;color:#fff;border-radius:12px;padding:10px 10px 10px 14px;box-shadow:0 6px 24px rgba(0,0,0,.35);font:14px/1.35 system-ui,sans-serif" },
        [el("span", { style: "flex:1", text: msg }), a, x]);
      x.addEventListener("click", function () { try { localStorage.setItem(hideKey, String(Date.now() + hideMs)); } catch (e) {} bar.remove(); });
      a.addEventListener("click", function () { setTimeout(function () { bar.remove(); }, 500); });
      document.body.appendChild(bar);
    } catch (e) {}
  }
  function appBarCheck() {
    if (inApp()) {
      if (navigator.onLine === false) return;
      fetch("app/app-version.json?t=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
        var have = +(window.HAApp && HAApp.version && HAApp.version()) || 0;
        if (j && +j.code > have) appBar("A new version of the app is ready. Tap Update, open the downloaded file and tap Update again. Everything you saved stays.", APK_OFFSITE, "Update", "ha-appbar-upd", 864e5, false);
      }).catch(function () {});
    } else if (android()) {
      appBar("Get the Hematology Academy app: it keeps your downloads saved and opens without internet. Tap Download, open the file, allow installs from Chrome once, then tap Install.", APK_SITE, "Download", "ha-appbar-get", 7 * 864e5, true);
    } else if (standalone()) {
      return;
    } else if (ios()) {
      appBar("Keep Hematology Academy on your Home Screen: tap Share, then Add to Home Screen. It opens like an app and keeps your saved copy.", null, "Got it", "ha-appbar-ios", 14 * 864e5, false);
    } else if (INSTALL) {
      appBar("Install Hematology Academy on this computer: it opens in its own window and keeps your saved copy.", null, "Install", "ha-appbar-pc", 14 * 864e5, false, install);
    } else if (!appBarCheck.waiting) {
      appBarCheck.waiting = 1;
      window.addEventListener("beforeinstallprompt", function () { setTimeout(appBarCheck, 500); });
    }
  }
  setTimeout(appBarCheck, 2500);

  /* Jan 1: inside the Android app there is no pull-to-refresh, so a newer build is taken by
     itself: when the app opens or comes back after a while, and the server already serves the
     newer page, the app asks the worker to update and loads the new page. The site's
     "A newer version is available. Reload" bar is not shown in the app. */
  function pageBuild() { try { var m = document.querySelector('meta[name="ha-build"]'); return (m && m.content) || ""; } catch (e) { return ""; } }
  function zNum(b) { var m = /^z(\d+)$/.exec(String(b || "")); return m ? +m[1] : 0; }
  function autoUpdate() {
    if (!standalone() || navigator.onLine === false || !window.fetch) return;
    var have = zNum(pageBuild());
    if (!have) return;
    fetch("version.json?t=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (v) {
      var b = v && v.build, want = zNum(b);
      if (!want || want <= have) return;
      var key = "ha-autoupd:" + b;
      try { if (+(sessionStorage.getItem(key) || 0) > Date.now() - 12e4) return; } catch (e) {}
      var url = location.pathname + "?v=" + encodeURIComponent(b);
      return fetch(url, { cache: "no-store" }).then(function (r) { return r.ok ? r.text() : ""; }).then(function (html) {
        var m = /<meta name="ha-build" content="([^"]+)"/.exec(html || "");
        if (!m || zNum(m[1]) <= have) return;
        try { sessionStorage.setItem(key, String(Date.now())); } catch (e) {}
        var go = function () { try { location.replace(url); } catch (e) {} };
        try {
          navigator.serviceWorker.getRegistration().then(function (r) { return r && r.update(); }).catch(function () {}).then(function () { setTimeout(go, 300); });
          setTimeout(go, 4000);
        } catch (e) { go(); }
      });
    }).catch(function () {});
  }
  /* Jan 1: the same for the installed web app (iPhone Home Screen, installed on a computer or
     Android), which has no reload either. */
  if (standalone()) {
    setTimeout(autoUpdate, 1500);
    var hiddenAt = 0;
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") { hiddenAt = Date.now(); return; }
      if (hiddenAt && Date.now() - hiddenAt > 3e5) autoUpdate();
    });
    /* The site's own reload bar for a newer build: the app updates by itself instead. */
    try {
      new MutationObserver(function () {
        if (!window.__haBankNotice || !/newer version/i.test(window.__haBankNotice)) return;
        var d = document.querySelectorAll('div[role="alert"]');
        for (var i = 0; i < d.length; i++) if (/newer version/i.test(d[i].textContent || "")) { d[i].remove(); autoUpdate(); }
      }).observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) {}
  }

  // For tests and for the owner's console. No key or member data is reachable through this.
  window.__haOffline = { plan: plan, status: status, save: save, prune: prune, removeExtras: removeExtras, keyFor: keyFor, immutable: immutable, autoCore: autoCore, logNow: logNow, reportText: reportText };
})();
