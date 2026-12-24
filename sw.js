/* 소민이 마법 영상통화 — 서비스워커 (오프라인에서도 열리게) */
const CACHE = 'somin-magic-call-v17';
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
  './assets/thumb-santa.jpg',
  './assets/ruby.jpg',
  './assets/ruby-depth.jpg',
  './assets/ruby-fly-a.webp',
  './assets/ruby-fly-b.webp',
  './assets/ruby-wing-l.webp',
  './assets/ruby-wing-r.webp',
  './assets/ruby-room.jpg',
  './assets/star.jpg',
  './assets/star-depth.jpg',
  './assets/star-fly-b.webp',
  './assets/star-room.jpg',
  './assets/ribbon.jpg',
  './assets/ribbon-depth.jpg',
  './assets/ribbon-fly-b.webp',
  './assets/ribbon-room.jpg',
  './assets/cat.jpg',
  './assets/cat-depth.jpg',
  './assets/cat-fly-a.webp',
  './assets/cat-fly-b.webp',
  './assets/cat-room.jpg',
  './assets/dog.jpg',
  './assets/dog-depth.jpg',
  './assets/dog-fly-a.webp',
  './assets/dog-fly-b.webp',
  './assets/dog-room.jpg',
  './assets/rabbit.jpg',
  './assets/rabbit-depth.jpg',
  './assets/rabbit-fly-a.webp',
  './assets/rabbit-fly-b.webp',
  './assets/rabbit-room.jpg',
  './assets/santa.jpg',
  './assets/santa-depth.jpg',
  './assets/santa-fly-a.webp',
  './assets/santa-fly-b.webp',
  './assets/santa-room.jpg',
  './assets/ruby.mp4',
  './assets/star.mp4',
  './assets/ribbon.mp4',
  './assets/cat.mp4',
  './assets/dog.mp4',
  './assets/rabbit.mp4',
  './assets/santa.mp4',
  './assets/moods-manifest.json',
  // 행동·표정 영상 48개(assets/{char}-{mood}.mp4)는 처음 재생할 때 런타임 캐시에 저장
  'https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    /* 브라우저 임시 저장본 말고 항상 새 파일로 채운다 */ caches.open(CACHE).then((cache) => Promise.allSettled(ASSETS.map((u) => cache.add(new Request(u, { cache: 'reload' }))))).then(() => self.skipWaiting())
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

  // 실사 캐릭터 영상(mp4): 전체 파일을 캐시하고, Range 요청에는 206 조각으로 답한다 (아이폰 사파리는 206이어야 재생)
  if (url.pathname.endsWith('.mp4')) {
    const range = req.headers.get('range');
    event.respondWith(
      caches.match(req.url).then((hit) => hit || fetch(req.url).then((res) => {
        if (res && res.status === 200) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req.url, copy)).catch(() => {});
        }
        return res;
      })).then((res) => (range && res.status === 200 ? sliceRange(res, range) : res))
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

async function sliceRange(res, range) {
  const blob = await res.blob();
  const size = blob.size;
  const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
  if (!m || (!m[1] && !m[2])) return new Response(blob, { status: 200, headers: { 'Content-Type': 'video/mp4' } });
  const start = m[1] ? Number(m[1]) : Math.max(0, size - Number(m[2]));
  const end = m[1] && m[2] ? Math.min(Number(m[2]), size - 1) : size - 1;
  if (start >= size || start > end) return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + size } });
  return new Response(blob.slice(start, end + 1, 'video/mp4'), {
    status: 206,
    headers: {
      'Content-Type': 'video/mp4',
      'Content-Length': String(end - start + 1),
      'Content-Range': 'bytes ' + start + '-' + end + '/' + size,
      'Accept-Ranges': 'bytes'
    }
  });
}
