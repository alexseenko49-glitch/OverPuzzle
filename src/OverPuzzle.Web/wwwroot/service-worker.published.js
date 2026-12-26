// После первого запуска игра работает без интернета.
self.importScripts('./service-worker-assets.js');
const NAME = 'overpuzzle-' + self.assetsManifest.version;
self.addEventListener('install', e => e.waitUntil(caches.open(NAME).then(c => c.addAll(self.assetsManifest.assets.filter(a => !/service-worker/.test(a.url)).map(a => new Request(a.url, { integrity: a.hash, cache: 'no-cache' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('overpuzzle-') && n !== NAME).map(n => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => { if (e.request.method === 'GET') e.respondWith(caches.open(NAME).then(async c => (await c.match(e.request.mode === 'navigate' ? 'index.html' : e.request)) || fetch(e.request))); });
