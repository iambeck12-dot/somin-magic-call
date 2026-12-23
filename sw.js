/* 소민이 마법 영상통화 — 서비스워커 (오프라인에서도 열리게) */
const CACHE = 'somin-magic-call-v7';
const ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  // 실사 캐릭터 6종: 얼굴 썸네일 + 영상통화 포스터(작은 JPEG) + 기본 루프 영상 6종
  './assets/thumb-ruby.jpg',
  './assets/thumb-star.jpg',
  './assets/thumb-ribbon.jpg',
  './assets/thumb-cat.jpg',
  './assets/thumb-dog.jpg',
  './assets/thumb-rabbit.jpg',
  './assets/ruby.jpg',
  './assets/star.jpg',
  './assets/ribbon.jpg',
  './assets/cat.jpg',
  './assets/dog.jpg',
  './assets/rabbit.jpg',
  './assets/ruby.mp4',
  './assets/star.mp4',
  './assets/ribbon.mp4',
  './assets/cat.mp4',
  './assets/dog.mp4',
  './assets/rabbit.mp4',
  './assets/moods-manifest.json',
  // 행동·표정 영상 48개(assets/{char}-{mood}.mp4)는 처음 재생할 때 런타임 캐시에 저장
  'https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => Promise.allSettled(ASSETS.map((u) => cache.add(u)))).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // PeerJS 시그널링(웹소켓)·외부 API는 가로채지 않는다.
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;

  if (req.mode === 'navigate') {
    // 페이지 이동: 캐시 우선, 없으면 네트워크 후 캐시 저장
    event.respondWith(
      caches.match('./index.html').then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put('./index.html', copy)).catch(() => {});
        return res;
      })).catch(() => caches.match('./index.html'))
    );
    return;
  }

  // 실사 캐릭터 영상(mp4): 브라우저가 Range(206)로 요청해도 전체 파일(200)을 받아 캐시한다
  if (url.pathname.endsWith('.mp4')) {
    event.respondWith(
      caches.match(req.url).then((hit) => {
        if (hit) return hit;
        return fetch(req.url).then((res) => {
          if (res && res.status === 200) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(req.url, copy)).catch(() => {});
          }
          return res;
        }).catch(() => caches.match(req.url));
      })
    );
    return;
  }

  // 정적 자산: 캐시 퍼스트 + 네트워크 폴백(성공 시 캐시 갱신, 200 전체 응답만 저장)
  event.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && (res.status === 200 || res.type === 'opaque')) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit);
    })
  );
});
