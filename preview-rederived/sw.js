// Minimal service worker: it caches nothing and answers no request itself.
// It exists so the browser treats the site as an installable app, which is what makes
// Chrome and Android offer "Install app". Every request still goes to the network,
// so a new deploy is picked up immediately and no gated content is ever stored here.
self.addEventListener('install', () => { self.skipWaiting(); });
self.addEventListener('activate', (event) => { event.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', () => { /* no respondWith: the network answers every request */ });
