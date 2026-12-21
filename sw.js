// Minimal service worker. It exists so the site is installable. It stores nothing.
//
// There is deliberately no document cache. The site cannot work offline: meta.json,
// the encrypted payload parts and every image come over the network and this worker
// does not cache any of them, so a stored document bought a screen that loaded and
// then could do nothing. It also cost us the one failure that cannot be diagnosed
// from the server side: a phone running a document that named a bundle we had
// already replaced. A blank browser error is the honest outcome of being offline.
//
// The one thing this worker does to a request: a navigation to the site root that
// carries no ?v= build marker is redirected once, to the same root with ?v=<BUILD>.
// That is the rescue for a shell that predates the in-page build check. Such a shell
// never fetches version.json and so can never move itself; sw.js is the only URL it
// re-requests on every navigation. The redirect cannot loop: the target carries ?v=,
// and a request that carries ?v= is passed straight through. It touches nothing else:
// deep paths, other origins, subresources and every request that already carries a
// build marker are left to the browser exactly as before.
//
// BUILD is baked in at publish and must equal the build in version.json.
const CACHE_PREFIX = 'ha-';
const BUILD = 'z1030';
const ROOT = new URL(self.registration.scope).pathname;
const BARE = ROOT.replace(/\/$/, '');

self.addEventListener('install', () => { self.skipWaiting(); });

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // Drop every cache this origin holds under our prefix, including ha-doc-v1,
    // so an installed copy stops serving the document it stored.
    const names = await caches.keys();
    await Promise.all(names.filter((n) => n.startsWith(CACHE_PREFIX)).map((n) => caches.delete(n)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.mode !== 'navigate' || req.method !== 'GET') return;
  let u;
  try { u = new URL(req.url); } catch (e) { return; }
  if (u.origin !== self.location.origin) return;
  if (u.searchParams.has('v')) return;
  const atRoot = u.pathname === ROOT || u.pathname === ROOT + 'index.html' || u.pathname === BARE;
  if (!atRoot) return;
  const target = u.pathname + '?v=' + encodeURIComponent(BUILD) + (u.hash || '');
  event.respondWith(new Response(null, {
    status: 302,
    headers: { Location: target, 'Cache-Control': 'no-store' }
  }));
});
