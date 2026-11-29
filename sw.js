// Bump CACHE on every release; keep it equal to the footer version label.
// If the script in index.html changed, also run: node tools/csp-hash.js (see the comment at the top of index.html).
const CACHE = 'stillzeit-v40';
const ASSETS = ['.', 'index.html', 'config.js', 'manifest.json', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      // only this app's own old caches: other apps on the same web address keep theirs
      .then(keys => Promise.all(keys.filter(k => k.startsWith('stillzeit-') && k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network first, cache fallback: updates arrive when online, the app works offline.
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  // the version check asks the server directly and is never stored
  if (e.request.cache === 'no-store') return;
  // pages: ask the server whether there is a newer copy instead of trusting the browser's 10-minute cache
  const net = e.request.mode === 'navigate' ? fetch(e.request.url, { cache: 'no-cache', credentials: 'same-origin' }) : fetch(e.request);
  e.respondWith(
    net
      .then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return res; })
      .catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
