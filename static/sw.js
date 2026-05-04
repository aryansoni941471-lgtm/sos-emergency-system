const CACHE_NAME = 'sos-app-v1';
const urlsToCache = [
  '/',
  '/home',
  '/static/sos-main.css',
  '/static/sos-main.js'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        return cache.addAll(urlsToCache);
      })
  );
});

self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request)
      .then(response => {
        if (response) {
          return response; // Return from cache
        }
        return fetch(event.request);
      })
  );
});
