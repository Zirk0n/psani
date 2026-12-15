const CACHE = 'psani-v10';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'favicon.svg', 'favicon.ico'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// síť má přednost, aby se nová verze projevila hned; offline jede z cache
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(
    fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request).then(r => r || caches.match('index.html')))
  );
});

function readState() {
  return new Promise(resolve => {
    const r = indexedDB.open('psani', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('kv');
    r.onerror = () => resolve(null);
    r.onsuccess = () => {
      const g = r.result.transaction('kv').objectStore('kv').get('state');
      g.onsuccess = () => resolve(g.result || null);
      g.onerror = () => resolve(null);
    };
  });
}
function writeState(s) {
  return new Promise(resolve => {
    const r = indexedDB.open('psani', 1);
    r.onsuccess = () => { const tx = r.result.transaction('kv', 'readwrite'); tx.objectStore('kv').put(s, 'state'); tx.oncomplete = resolve; tx.onerror = resolve; };
    r.onerror = resolve;
  });
}
const pad = n => String(n).padStart(2, '0');
const dayKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

async function remind() {
  const s = await readState();
  if (!s || !s.notify) return;
  const now = new Date(), k = dayKey(now);
  if (s.practicedDay === k || s.notifiedDay === k || now.getHours() < s.hour || now.getDay() === 0 || now.getDay() === 6) return;
  const n = s.name ? ', ' + s.name : '';
  const lines = s.streak
    ? [`Série ${s.streak} dní visí na vlásku. Klidně si ji sním${n}.`, `Dneska ještě nic? Tvoje série ${s.streak} dní bude brzy moje.`]
    : [`Klávesnice je dneska nějak moc čistá${n}.`, 'Ramm čeká na pódiu. Já doufám, že nepřijdeš.'];
  await self.registration.showNotification('Stein', {body: lines[Math.floor(Math.random() * lines.length)], icon: 'icon-192.png', badge: 'icon-192.png', tag: 'psani'});
  s.notifiedDay = k;
  await writeState(s);
}
self.addEventListener('periodicsync', e => { if (e.tag === 'pripominka') e.waitUntil(remind()); });
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({type: 'window', includeUncontrolled: true}).then(list => {
    for (const c of list) if ('focus' in c) return c.focus();
    return self.clients.openWindow('./');
  }));
});
