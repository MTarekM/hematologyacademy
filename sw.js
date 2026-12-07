// Minimal service worker. It exists so the site is installable, and it now also
// makes sure a returning visitor gets the current document rather than a page the
// browser cached for ten minutes.
//
// Scope: navigation requests only. For those it goes to the network first, with
// cache: 'no-store' so the HTTP cache cannot answer with the previous build, keeps
// the document it just fetched as an offline fallback, and falls back to that copy
// only when the network fails. Every other request (the app chunk, meta.json, the
// encrypted payload parts, images) is left to the browser: no respondWith, nothing
// stored, so a stale payload can never come from a cache we own.
const DOC_CACHE = 'ha-doc-v1';

self.addEventListener('install', () => { self.skipWaiting(); });

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter((n) => n !== DOC_CACHE).map((n) => caches.delete(n)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || req.mode !== 'navigate') return;
  event.respondWith((async () => {
    try {
      const fresh = await fetch(req, { cache: 'no-store' });
      if (fresh && fresh.ok) {
        try {
          const cache = await caches.open(DOC_CACHE);
          await cache.put(new Request(req.url, { method: 'GET' }), fresh.clone());
        } catch (e) { /* storing the fallback is best effort */ }
      }
      return fresh;
    } catch (e) {
      try {
        const cache = await caches.open(DOC_CACHE);
        const hit = (await cache.match(req)) || (await cache.match(self.registration.scope));
        if (hit) return hit;
      } catch (e2) { /* fall through */ }
      return Response.error();
    }
  })());
});
