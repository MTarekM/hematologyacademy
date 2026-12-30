// Service worker: keeps the site usable offline for a member, without ever serving an old
// page while the network is there.
//
// History that shapes this file: until z1068 the worker stored nothing, because an earlier
// cache-first document once served a page that named a bundle we had already replaced. So:
//
//  - Pages and every file that can change under the same name (version.json, meta.json,
//    config.json, essays-index.json, index.html, ...) are NETWORK FIRST. While the network
//    answers, the student gets exactly what the server serves, as before. The last good copy
//    is kept and used only when the network does not answer at all.
//  - Files whose name changes when their bytes change (the *.bin page store, assets/, atlas/,
//    and the add-on scripts and data named -<16 hex>) are CACHE FIRST: the bytes under that
//    name never change, so a stored copy is always right. A request made with cache "reload"
//    (the app's retry after a bad hash) goes to the network and replaces the stored copy.
//  - Nothing from another origin is touched: the sign-in service, the content key, Google and
//    the ASH Image Bank are left to the browser exactly as before. The worker never sees or
//    stores the content key. The packs it stores are the same encrypted files the site serves
//    to anyone.
//  - A request carrying the header x-ha-offline is the page's own "save for offline" download;
//    the page stores it itself (with a size and hash check), so the worker passes it through.
//
// The one redirect is kept from z1068: a navigation to the site root that carries no ?v= build
// marker is redirected once, to the same root with ?v=<BUILD>.
//
// Dec 30 (second copy): a member's offline report showed the phone clearing this site's Cache
// Storage at almost every fresh start while its IndexedDB and localStorage stayed. So the core of
// the saved copy (the start page, start-up files, add-on scripts, config, meta, the question-bank
// parts, essays and conference packs; not lecture pictures, downloads or atlas pictures) is also
// kept in IndexedDB "ha-off-mirror". When Cache Storage has lost a file, the worker answers from
// the mirror and puts the file back into Cache Storage. Nothing new leaves the device.
//
// BUILD is baked in at publish and must equal the build in version.json.
const BUILD = 'z1133';
const ROOT = new URL(self.registration.scope).pathname;
const BARE = ROOT.replace(/\/$/, '');
const SHELL = 'ha-off-shell-v1';
const FILES = 'ha-off-files-v1';
const KEEP = [SHELL, FILES];

// Same rule as offline-*.js uses to choose the store.
function immutable(path) {
  if (/\.bin$/.test(path)) return true;
  if (path.indexOf(ROOT + 'assets/') === 0) return true;
  if (path.indexOf(ROOT + 'atlas/') === 0) return true;
  if (/-[0-9a-f]{16}\.(js|json|css)$/.test(path)) return true;
  return false;
}
function keyFor(u) {
  // One stored copy per path: ?v=, ?_= and ?b= stamps are cache busters, not other files.
  let p = u.pathname;
  if (p === BARE || p === ROOT) p = ROOT + 'index.html';
  return u.origin + p;
}
function storable(res) {
  return !!res && res.status === 200 && (res.type === 'basic' || res.type === 'default');
}
// ---------- the IndexedDB mirror of the core ----------
const MDB = 'ha-off-mirror', MST = 'f';
let MDBP = null;
function mdb() {
  if (MDBP) return MDBP;
  MDBP = new Promise((res, rej) => {
    let r;
    try { r = indexedDB.open(MDB, 1); } catch (e) { rej(e); return; }
    r.onupgradeneeded = () => { try { r.result.createObjectStore(MST); } catch (e) {} };
    r.onsuccess = () => { const db = r.result; db.onversionchange = () => { try { db.close(); } catch (e) {} MDBP = null; }; res(db); };
    r.onerror = () => rej(r.error);
  }).catch((e) => { MDBP = null; throw e; });
  return MDBP;
}
function mreq(mode, fn) {
  return mdb().then((db) => new Promise((res) => {
    try {
      const tx = db.transaction(MST, mode), q = fn(tx.objectStore(MST));
      if (mode === 'readonly') { q.onsuccess = () => res(q.result === undefined ? null : q.result); q.onerror = () => res(null); }
      else { tx.oncomplete = () => res(true); tx.onerror = () => res(false); tx.onabort = () => res(false); }
    } catch (e) { res(null); }
  })).catch(() => null);
}
function mGet(key) { return mreq('readonly', (st) => st.get(key)); }
function mPut(key, buf, type) { return mreq('readwrite', (st) => st.put({ b: buf, t: type || '', s: buf.byteLength, at: Date.now() }, key)); }
// Lecture pictures, downloads and atlas pictures stay in Cache Storage only (they are large and
// can be saved again); everything else the app needs to start and open the bank is mirrored.
let EXTRA = null;
async function extras() {
  if (EXTRA) return EXTRA;
  const out = new Set();
  try {
    let r = null;
    try { const c = await caches.open(SHELL); r = await c.match(self.location.origin + ROOT + 'meta.json', { ignoreSearch: true }); } catch (e) {}
    let meta = null;
    if (r) meta = await r.json();
    else { const m = await mGet(self.location.origin + ROOT + 'meta.json'); if (m) meta = JSON.parse(new TextDecoder().decode(m.b)); }
    ((meta && meta.files) || []).forEach((f) => { const k = String(f.k || ''); if (k.indexOf('dl:') === 0 || /^L\d+$/.test(k)) out.add(self.location.origin + ROOT + f.n); });
    EXTRA = out;
  } catch (e) {}
  return out;
}
async function mirrorable(key) {
  const path = new URL(key).pathname;
  if (path.indexOf(ROOT + 'atlas/') === 0) return false;
  if (/\.(jpe?g|png|webp|gif|mp4|mp3|m4a|pdf)$/i.test(path)) return false;
  if (/\.bin$/.test(path)) return !(await extras()).has(key);
  return true;
}
async function mirror(key, res) {
  try {
    if (!(await mirrorable(key))) return;
    const buf = await res.arrayBuffer();
    await mPut(key, buf, res.headers.get('content-type') || '');
    if (/\/meta\.json$/.test(key)) EXTRA = null;
  } catch (e) {}
}
async function fromStore(key, first) {
  const order = first === FILES ? [FILES, SHELL] : [SHELL, FILES];
  for (const name of order) {
    try {
      const c = await caches.open(name);
      const hit = await c.match(key, { ignoreSearch: true, ignoreVary: true });
      if (hit) return hit;
    } catch (e) {}
  }
  // Cache Storage lost it: answer from the mirror and put it back.
  const m = await mGet(key);
  if (m && m.b) {
    const headers = m.t ? { 'content-type': m.t } : {};
    const store = immutable(new URL(key).pathname) ? FILES : SHELL;
    try { const c = await caches.open(store); c.put(key, new Response(m.b.slice(0), { status: 200, headers })).catch(() => {}); } catch (e) {}
    return new Response(m.b, { status: 200, headers });
  }
  return null;
}
async function keep(name, key, res) {
  let copy = null;
  try { copy = res.clone(); } catch (e) {}
  try { const c = await caches.open(name); await c.put(key, res); } catch (e) {}
  if (copy) await mirror(key, copy);
}

// ---------- the help page for an offline start with nothing stored (z1115) ----------
// When there is no network and no stored start page, the browser used to show its own bare
// "You're offline" screen. The worker now answers with this page instead: what is missing, why,
// and the three steps that fix it. It is built here, so it needs nothing stored.
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
async function savedCount() {
  let n = 0;
  for (const name of KEEP) { try { const c = await caches.open(name); n += (await c.keys()).length; } catch (e) {} }
  return n;
}
async function helpPage() {
  const n = await savedCount();
  const why = n > 0
    ? 'Part of the app is saved on this phone, but not the start page yet, so it cannot open without internet this time.'
    : 'This phone has no saved copy of the app. Either it was never saved here, or the phone cleared it to free space.';
  const html = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<meta name="theme-color" content="#b3141f"><title>Hematology Academy: needs internet once</title>' +
    '<style>body{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#fff7f7;color:#2b0d10}' +
    'main{max-width:520px;margin:0 auto;padding:28px 20px}h1{font-size:22px;margin:10px 0 6px;color:#b3141f}' +
    '.logo{width:56px;height:56px;border-radius:50%;background:#b3141f;display:flex;align-items:center;justify-content:center}' +
    '.logo i{width:28px;height:28px;border:5px solid #fff;border-radius:50%;box-sizing:border-box;display:block;position:relative}' +
    '.logo i:after{content:"";position:absolute;left:6px;top:6px;width:6px;height:6px;border-radius:50%;background:#fff}' +
    'ol{padding-left:22px;margin:8px 0}li{margin:6px 0}.card{background:#fff;border:1px solid #f0c9cc;border-radius:12px;padding:14px 16px;margin:14px 0}' +
    'button{font:inherit;font-weight:700;background:#b3141f;color:#fff;border:0;border-radius:10px;padding:12px 18px;width:100%;margin-top:8px}' +
    'small{color:#6b4a4d}</style></head><body><main><div class="logo"><i></i></div>' +
    '<h1>You are offline, and the app is not saved on this phone yet</h1>' +
    '<p>' + esc(why) + '</p>' +
    '<div class="card"><b>To use Hematology Academy without internet:</b><ol>' +
    '<li>Connect to the internet and open the app.</li>' +
    '<li>Open the question bank once.</li>' +
    '<li>Go to your profile. Under <b>Offline use</b>, wait until it says <b>Ready</b>.</li></ol>' +
    'After that, it opens without internet for 30 days from your last online open.</div>' +
    '<p><small>So the phone keeps the copy, install the app from Chrome\'s menu (Install app or Add to Home screen), and keep some free space on the phone.</small></p>' +
    '<button type="button" onclick="location.reload()">Try again</button>' +
    '<p><small>This page reloads by itself when the internet is back.</small></p>' +
    '<script>addEventListener("online",function(){location.reload()})<\/script>' +
    '</main></body></html>';
  return new Response(html, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
}

async function networkFirst(event, key, store, noKeep) {
  try {
    const res = await fetch(event.request);
    if (storable(res)) {
      const copy = res.clone();
      // The start page is kept here only when no copy is stored yet (first visit); later builds
      // store it together with their files at install (precache).
      event.waitUntil((async () => { if (!noKeep || !(await fromStore(key, store))) await keep(store, key, copy); })());
    }
    return res;
  } catch (err) {
    const hit = await fromStore(key, store);
    if (hit) return hit;
    throw err;
  }
}
async function cacheFirst(event, key) {
  const req = event.request;
  if (req.cache !== 'reload' && req.cache !== 'no-store') {
    const hit = await fromStore(key, FILES);
    if (hit) return hit;
  }
  try {
    const res = await fetch(req);
    if (storable(res)) event.waitUntil(keep(FILES, key, res.clone()));
    return res;
  } catch (err) {
    const hit = await fromStore(key, FILES);
    if (hit) return hit;
    throw err;
  }
}

// Dec 28 (offline start): the worker now saves this build's start-up files when it installs, so a
// phone that has opened the site once online can start it offline, even before the member's bank
// has opened and the page's own "save for offline" has run. Before this, the page was stored only
// when it loaded under an active worker, so the first launch with no internet often showed the
// browser's own "You're offline" screen. The page and its files are saved as one set: if any
// start-up file cannot be fetched, nothing of the set is stored and the last working set stays.
// For the same reason an online page load no longer replaces the stored start page by itself
// (it used to, even when the new build's files were not saved yet).
async function precache() {
  const base = self.registration.scope;
  const abs = (p) => new URL(p, base);
  const get = async (p) => {
    const r = await fetch(abs(p).href + (abs(p).search ? '&' : '?') + '_=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) throw new Error(p + ' ' + r.status);
    return r;
  };
  const page = await get('index.html');
  const html = await page.clone().text();
  const want = new Set(['config.json', 'meta.json', 'version.json', 'admin-config.js', 'manifest.webmanifest', 'essays-index.json']);
  const sameSite = (v) => { try { const u = new URL(v, base); return u.origin === self.location.origin && u.pathname.indexOf(ROOT) === 0 ? u.pathname.slice(ROOT.length) : null; } catch (e) { return null; } };
  for (const m of html.matchAll(/<script[^>]+src="([^"]+)"/g)) { const r = sameSite(m[1]); if (r) want.add(r); }
  for (const m of html.matchAll(/<link[^>]+href="([^"]+\.css)"/g)) { const r = sameSite(m[1]); if (r) want.add(r); }
  const em = html.match(/<meta name="ha-entry" content="([^"]+)"/);
  if (em) { const r = sameSite(em[1]); if (r) want.add(r); }
  try {
    const man = await (await get('offline-files.json')).json();
    (man.shell || []).forEach((f) => { if (/^assets\/.+\.(js|css)$/.test(f.p)) want.add(f.p); });
  } catch (e) {}
  const files = await caches.open(FILES), shell = await caches.open(SHELL);
  const staged = [];
  await Promise.all([...want].map(async (rel) => {
    const u = abs(rel), key = keyFor(u), imm = immutable(u.pathname);
    if (imm && (await files.match(key) || await mGet(key))) return;
    const res = await fetch(u.href, { cache: imm ? 'default' : 'no-store' });
    if (!storable(res)) throw new Error(rel + ' ' + res.status);
    staged.push([imm ? files : shell, key, res]);
  }));
  for (const [c, key, res] of staged) { const copy = res.clone(); await c.put(key, res); await mirror(key, copy); }
  const pcopy = page.clone();
  await shell.put(keyFor(abs('index.html')), page);
  await mirror(keyFor(abs('index.html')), pcopy);
}

self.addEventListener('install', (event) => {
  event.waitUntil(precache().catch((e) => {
    // Never block the update on a failed save while online: the network-first page keeps working.
    // The page stays the last stored one, which still matches its stored files.
    try { console.warn('[sw] start-up files not saved:', e && e.message || e); } catch (_) {}
  }).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // Drop any older cache this origin holds under our prefix (ha-doc-v1 and the like), so an
    // installed copy stops serving a document it stored. The two offline stores stay.
    const names = await caches.keys();
    await Promise.all(names.filter((n) => n.startsWith('ha-') && KEEP.indexOf(n) < 0).map((n) => caches.delete(n)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  let u;
  try { u = new URL(req.url); } catch (e) { return; }
  if (u.origin !== self.location.origin) return;
  if (u.pathname.indexOf(ROOT) !== 0 && u.pathname !== BARE) return;
  if (req.headers.get('x-ha-offline')) return;
  if (req.headers.get('range')) return;

  if (req.mode === 'navigate') {
    const atRoot = u.pathname === ROOT || u.pathname === ROOT + 'index.html' || u.pathname === BARE;
    if (atRoot && !u.searchParams.has('v')) {
      const target = u.pathname + '?v=' + encodeURIComponent(BUILD) + (u.hash || '');
      event.respondWith(new Response(null, {
        status: 302,
        headers: { Location: target, 'Cache-Control': 'no-store' }
      }));
      return;
    }
    const k = keyFor(u);
    // No network and nothing stored for this page: the help page, not the browser's bare offline screen.
    event.respondWith(networkFirst(event, k, SHELL, k === u.origin + ROOT + 'index.html').catch(() => helpPage()));
    return;
  }

  const key = keyFor(u);
  if (immutable(u.pathname)) event.respondWith(cacheFirst(event, key));
  else event.respondWith(networkFirst(event, key, SHELL));
});
