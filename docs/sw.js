/* Angor Intelligence – service worker : application installable (Android, ordinateur), dernière situation
   consultable hors ligne, notifications de safety check.
   - pages, code et données : réseau d'abord, copie locale si pas de réseau ;
   - bibliothèques et icônes : copie locale d'abord ;
   - fonds de carte et API externes : jamais mis en cache ici. */
const CACHE = 'angor-v19';  // v19 : avis officiels, salle de crise, comparateur (v0.231) ; v18 : modules app-*.js, main courante (v0.229) ; v17 : app.js découpé, bibliothèques à la demande (v0.175) ; v16 : charte Cartographe, polices et icônes (v0.150) ; v15 : pages et scripts ajoutés depuis la v0.32 (fiabilité, risques, briefing, rapports), données du jour (v0.105) ; v14 : méthode en anglais (v0.32) ; v13 : avis par zone, sources France (v0.31) ; v12 : tri hors échantillon, aide en anglais (v0.29) ; v11 : tri affiné, sources (v0.28) ; v10 : tendances et alerte précoce fusionnées (v0.27) ; v9 : tendances de risques (v0.26) ; v8 : recoupement, médias (v0.25) ; v7 : contrôle des événements (v0.24)
/* Copie installée d'avance : de quoi ouvrir la carte et les pages de lecture sans réseau. Les fichiers de données
   (situation du jour, agenda, rapports…) sont aussi recopiés à chaque lecture réussie (réseau d'abord, ci-dessous). */
const SHELL = ['./', 'index.html', 'app.css', 'app.js', 'app-textes.js', 'avis-journal.js', 'app-briefing.js', 'app-fiches.js', 'app-compte.js', 'app-suivis.js', 'app-buddy.js', 'lib-lazy.js', 'page-theme.js', 'methodologie.js', 'gonogo.js', 'foresight.js', 'ew.js', 'account.js', 'vault.js', 'providers-lib.js',
  'import-sites.js', 'i18n-pages.js', 'compte.html', 'aide.html', 'help.html', 'methodologie.html', 'methodology.html', 'legal.html',
  'fiabilite.html', 'fiabilite.js', 'main-courante.html', 'main-courante.js', 'salle.html', 'salle.js', 'comparer.html', 'comparer.js', 'risques.html', 'risques.js', 'incident.html', 'incident.js', 'prealerte.html', 'prealerte.js', 'brief.html', 'brief.js', 'report.html', 'report.js',
  'rapport-sites.html', 'rapport-sites.js', 'vendor/fonts/fonts.css', 'brand.css', 'vendor/icons.js', 'vendor/leaflet/leaflet.js',
  'vendor/leaflet/leaflet.css', 'vendor/markercluster/leaflet.markercluster.js', 'vendor/markercluster/MarkerCluster.css',
  'vendor/chartjs/chart.umd.min.js', 'data/countries.js', 'data/config.js', 'data/legal.js', 'data/i18n_en.js', 'data/data.js',
  'data/calendar.js', 'data/history/index.js', 'manifest.webmanifest', 'icons/icon-192.png'];

self.addEventListener('install', ev => {
  ev.waitUntil(caches.open(CACHE).then(c => Promise.allSettled(SHELL.map(u => c.add(u)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', ev => {
  ev.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', ev => {
  const req = ev.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;                         // tuiles, Supabase, IA : réseau direct
  const cacheFirst = /\/(vendor|icons)\//.test(url.pathname);
  if (cacheFirst) {
    // copie locale d'abord, mais par adresse complète : app.js?v=nouveau n'est jamais servi par une ancienne copie
    ev.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => { if (r.ok) put(req, r.clone(), true); return r; })));
    return;
  }
  ev.respondWith(fetch(req).then(r => { if (r.ok) put(req, r.clone()); return r; })
    .catch(() => caches.match(req, { ignoreSearch: true }).then(hit => hit || (req.mode === 'navigate' ? caches.match('index.html') : Response.error()))));
});
function put(req, res, keepSearch) {
  const u = new URL(req.url); if (!keepSearch) u.search = '';        // réseau d'abord : une seule copie par fichier
  caches.open(CACHE).then(c => c.put(u.toString(), res)).catch(() => {});
}

/* Notifications (safety check) : envoyées par la fonction Supabase « safety-push ». */
self.addEventListener('push', ev => {
  let d = {};
  try { d = ev.data ? ev.data.json() : {}; } catch (e) { d = { title: 'Angor Intelligence', body: ev.data ? ev.data.text() : '' }; }
  const opts = { body: d.body || '', icon: 'icons/icon-192.png', badge: 'icons/icon-192.png', tag: d.tag || 'angor',
    requireInteraction: !!d.check_id, data: d,
    actions: d.check_id ? [{ action: 'safe', title: 'Je suis en sécurité' }, { action: 'help', title: 'J\'ai besoin d\'aide' }] : [] };
  ev.waitUntil(self.registration.showNotification(d.title || 'Angor Intelligence', opts));
});
self.addEventListener('notificationclick', ev => {
  ev.notification.close();
  const d = ev.notification.data || {};
  let url = d.url || './';
  if (d.check_id) url = `./?safety=${encodeURIComponent(d.check_id)}${ev.action ? '&answer=' + ev.action : ''}`;
  ev.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    for (const c of list) if ('focus' in c) { c.navigate(url); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
