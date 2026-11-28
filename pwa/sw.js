/* MZI PWA – service worker, verze 6.
   App shell: cache-first. Generování DOCX/PDF je čistý JS v index.html,
   žádné CDN knihovny nejsou potřeba. pdf.js se při nahrání PDF
   případně načte ze sítě a do cache se neukládá (volitelné vylepšení).
   Texty zdrojů (Fáze 3) a obrázky s volnou licencí jsou součástí cache.
   Poznámka: binární obrázky v pwa/images/ nejdou nahrát přes GitHub
   konektor (push-files umí jen text) – při zveřejnění je potřeba
   je nahrát ručně, stejně jako PNG ikony. */
const CACHE = "mzi-pwa-v6";
const APP_SHELL = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icons/icon.svg",
  "./standard.txt",
  "./funkce.txt",
  "./manual.txt",
  "./hdv.txt",
  "./images/vysadba-stromu.jpg",
  "./images/destova-zahrada.jpg",
  "./images/propustna-dlazba.jpg",
  "./images/vsakovaci-pruleh.jpg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(APP_SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const url = event.request.url;
  const isAppShell =
    event.request.mode === "navigate" || APP_SHELL.some((p) => url.endsWith(p.replace("./", "")));

  if (isAppShell) {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        const network = fetch(event.request).then((response) => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put(event.request, copy));
          }
          return response;
        }).catch(() => cached);
        return cached || network;
      })
    );
    return;
  }
  // Ostatní: síť, při výpadku cache.
  event.respondWith(fetch(event.request).catch(() => caches.match(event.request)));
});
