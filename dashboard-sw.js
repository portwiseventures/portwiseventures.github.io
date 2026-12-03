/* Portwise staff dashboard: minimal service worker.
   Only keeps a copy of the dashboard's own program files so the app opens quickly and shows a friendly message offline.
   It never touches Supabase/API traffic, never stores data, tokens or documents, and ignores every other page. */
var V = 'pw-staff-shell-v2', SHELL = ['business-dashboard.html', 'dashboard.css', 'dashboard-core.js', 'dashboard-mods.js', 'pw-config.js', 'theme.js'];
self.addEventListener('install', function (e) { e.waitUntil(caches.open(V).then(function (c) { return c.addAll(SHELL); }).catch(function () { }).then(function () { return self.skipWaiting(); })); });
self.addEventListener('activate', function (e) { e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== V; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); })); });
self.addEventListener('fetch', function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== self.location.origin) return;           // never touch other sites (Supabase) or non-GET
  var p = u.pathname.replace(/^\//, ''), shell = SHELL.indexOf(p) > -1;
  if (!shell && r.mode !== 'navigate') return;
  e.respondWith(fetch(r).then(function (res) { if (res.ok && shell) { var cp = res.clone(); caches.open(V).then(function (c) { c.put(r, cp); }); } return res; })
    .catch(function () { return caches.match(r).then(function (m) { return m || (r.mode === 'navigate' ? new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:Arial;background:#142D4C;color:#fff;display:grid;place-items:center;min-height:100vh;text-align:center;padding:24px"><div><h2>You are offline</h2><p>Reconnect to the internet and reopen the app.</p></div>', { headers: { 'Content-Type': 'text/html; charset=utf-8' } }) : Response.error()); }); }));
});
