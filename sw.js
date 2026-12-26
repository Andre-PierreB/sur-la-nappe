// Copie de l'appli sur l'appareil : le réseau d'abord ; sans réponse en 2,5 s, la copie.
// Fichiers à version fixe (Firebase, polices, icônes) : la copie d'abord.
const C = "nappe-1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith("nappe-") && x !== C).map(x => caches.delete(x)))).then(() => clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if(e.request.method !== "GET") return;
  const fixe = (u.hostname === "www.gstatic.com" && u.pathname.startsWith("/firebasejs/")) || u.hostname === "fonts.gstatic.com" || u.hostname === "fonts.googleapis.com" || (u.href.startsWith(self.registration.scope) && /-v\d+-\d+\.png$/.test(u.pathname));
  const page = e.request.mode === "navigate" && u.href.startsWith(self.registration.scope);
  if(!fixe && !page) return;
  const cle = page ? self.registration.scope : e.request;
  e.respondWith((async () => {
    const c = await caches.open(C), copie = await c.match(cle);
    if(fixe && copie) return copie;
    const net = fetch(e.request).then(r => { if(r.ok) c.put(cle, r.clone()); return r; });
    if(!copie) return net;
    net.catch(() => {});
    return Promise.race([net.catch(() => copie), new Promise(ok => setTimeout(() => ok(copie), 2500))]);
  })());
});
