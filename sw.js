// Minimal service worker. It exists so the site is installable. It stores nothing.
//
// There is deliberately no document cache. The site cannot work offline: meta.json,
// the encrypted payload parts and every image come over the network and this worker
// does not cache any of them, so a stored document bought a screen that loaded and
// then could do nothing. It also cost us the one failure that cannot be diagnosed
// from the server side: a phone running a document that named a bundle we had
// already replaced. A blank browser error is the honest outcome of being offline.
//
// Every request, including navigations, is left to the browser. There is no
// respondWith anywhere in this file.
const CACHE_PREFIX = 'ha-';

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
