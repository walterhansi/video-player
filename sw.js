// Hält die App-Dateien im Speicher: Start ist sofort da, auch wenn der kleine Server aus ist.
const CACHE = 'player-v48';
const FILES = ['./', 'index.html', 'manifest.json', 'icon-v2-192.png', 'icon-v2-512.png', 'jsQR.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('player-') && k !== CACHE).map(k => caches.delete(k)))) // nur eigene alte Speicher löschen (andere Apps auf derselben Adresse nicht anfassen)
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  if (url.pathname.endsWith('.tar.gz')) return; // Sprachmodell (46 MB): behält die Spracherkennung selbst im Browser-Speicher
  // Die App-Beschreibung (manifest) immer frisch holen – nur offline aus dem Speicher
  if (url.pathname.endsWith('/manifest.json')) {
    e.respondWith(fetch(req, { cache: 'no-cache' }).then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put('manifest.json', copy)); return res; }).catch(() => caches.match('manifest.json')));
    return;
  }
  const key = req.mode === 'navigate' ? 'index.html' : req;
  e.respondWith(
    caches.open(CACHE).then(async cache => {
      const hit = await cache.match(key, { ignoreSearch: true });
      // Im Hintergrund auffrischen (falls der Server läuft), damit Änderungen beim nächsten Start da sind.
      const fresh = fetch(req.mode === 'navigate' ? 'index.html' : req.url, { cache: 'no-cache' })
        .then(res => { if (res.ok) cache.put(key, res.clone()); return res; })
        .catch(() => null);
      if (hit) { e.waitUntil(fresh); return hit; }
      return (await fresh) || new Response('Offline', { status: 503 });
    })
  );
});
