// Keeps the page usable without a connection, for example at the apiary. Network first, stored copy when offline.
const V = 'is-she-in-1', FILES = ['./', 'app/css/style.css', 'app/icon.svg', 'app/manifest.webmanifest', 'app/js/main.js', 'app/js/audio.js', 'app/js/comb.js', 'app/js/flat.js', 'app/js/rows.js', 'app/js/copy.js', 'app/js/dsp.js', 'app/js/model.js', 'app/js/detect.js', 'app/js/worker.js', 'app/vendor/three.min.js', 'app/model/piping.json', 'app/model/piping.bin', 'app/model/config.json', 'app/data/eval.json', 'app/audio/examples.json', 'app/audio/toot-allan-2017.flac', 'app/audio/nuhive-1-queen.flac', 'app/audio/nuhive-1-no-queen.flac', 'app/audio/quack-synthetic.flac', 'app/audio/speech.flac', 'app/fonts/familjen-grotesk-latin-wght-normal.woff2'];
addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(FILES)).then(() => skipWaiting())));
addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith('is-she-in-') && x !== V).map(x => caches.delete(x)))).then(() => clients.claim())));
addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => { if (r.status === 200) { const c = r.clone(); e.waitUntil(caches.open(V).then(k => k.put(e.request, c))); } return r; }).catch(async () => (await caches.match(e.request, { ignoreSearch: true })) || Response.error()));
});
