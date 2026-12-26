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
// BUILD is baked in at publish and must equal the build in version.json.
const BUILD = 'z1088';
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
async function fromStore(key, first) {
  const order = first === FILES ? [FILES, SHELL] : [SHELL, FILES];
  for (const name of order) {
    try {
      const c = await caches.open(name);
      const hit = await c.match(key, { ignoreSearch: true, ignoreVary: true });
      if (hit) return hit;
    } catch (e) {}
  }
  return null;
}
async function keep(name, key, res) {
  try { const c = await caches.open(name); await c.put(key, res); } catch (e) {}
}

async function networkFirst(event, key, store) {
  try {
    const res = await fetch(event.request);
    if (storable(res)) event.waitUntil(keep(store, key, res.clone()));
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

self.addEventListener('install', () => { self.skipWaiting(); });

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
    event.respondWith(networkFirst(event, keyFor(u), SHELL));
    return;
  }

  const key = keyFor(u);
  if (immutable(u.pathname)) event.respondWith(cacheFirst(event, key));
  else event.respondWith(networkFirst(event, key, SHELL));
});
