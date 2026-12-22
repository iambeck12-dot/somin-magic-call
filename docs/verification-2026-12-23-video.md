# 검증 기록 — 실사 영상 버전 v5 (2026-12-23)

- 배포 URL: https://iambeck12-dot.github.io/somin-magic-call/
- 배포 커밋: `ae8ea1c` (실사 영상 버전 v5: 6캐릭터 실사 이미지·4초 루프 영상 + 동화 테마·Three.js 제거)
- 검증 도구: Playwright Chromium (viewport 390×844, DPR 2, is_mobile, has_touch)

## 바뀐 것 요약
- 홈: 테마 탭 2개(🧚 요정 · 🐾 동물), 실사 얼굴 썸네일 6종(`assets/thumb-{key}.jpg`, 360×360).
  - 동화 테마(유니·마리·디노) 삭제. localStorage에 옛 `story` 값이 남아 있어도 `fairy`로 열림.
- 통화 화면: Three.js 캔버스 대신 9:16 4초 루프 영상 `<video autoplay loop muted playsinline poster="assets/{key}.jpg">`.
  - 영상 로딩 전·실패 시 포스터(`assets/{key}.jpg`)가 프레임 배경에 남아 화면이 비지 않음.
  - 상태·버튼 반응은 CSS 애니메이션: 듣기 `charListenTilt`, 생각 `charThinkGlow`, 말하기 `charTalkBounce`, 춤 `charDance`, 딸기 `charEat`, 마법 `charMagic`, 하트 금빛 테두리 글로우.
- `sw.js` 캐시 `somin-magic-call-v5`: 썸네일 6·포스터 6 사전 캐시, mp4는 첫 재생 때 전체 파일(200)로 캐시해 오프라인 재생 가능. Three.js CDN 제거.
- 기존 기능(실시간 Gemini Live 음성 대화·아빠 설정창·하이톤 목소리·WebRTC 가족 통화·모드 A/B·하트/딸기/춤/마법/대답 버튼·PWA 설치) 유지.

## 캐릭터 자산 (`assets/`, 합계 3.5MB)

| key | 이름 | 영상 (9:16 720×1280, 24fps, 4.0초, 무음 H.264) | 포스터 jpg | 썸네일 jpg |
|---|---|---|---|---|
| ruby | 루비핑 | ruby.mp4 412KB | ruby.jpg 122KB | thumb-ruby.jpg 24KB |
| star | 별콩이 | star.mp4 548KB | star.jpg 142KB | thumb-star.jpg 28KB |
| ribbon | 리보미 | ribbon.mp4 456KB | ribbon.jpg 138KB | thumb-ribbon.jpg 27KB |
| cat | 나비 | cat.mp4 416KB | cat.jpg 124KB | thumb-cat.jpg 24KB |
| dog | 콩이 | dog.mp4 460KB | dog.jpg 121KB | thumb-dog.jpg 22KB |
| rabbit | 토토 | rabbit.mp4 344KB | rabbit.jpg 113KB | thumb-rabbit.jpg 18KB |

- 원본 고해상도 PNG(864×1152, cat 756×1344)는 저장소를 가볍게 하려고 `downloads/`에 보관: `rubyping-photoreal-sample.png`, `kongi-photoreal-sample.png`, `star-photoreal-sample.png`, `ribbon-photoreal-sample.png`, `cat-photoreal-sample.png`, `rabbit-photoreal-sample.png`.
- 영상은 원본을 9:16으로 중앙 크롭한 프레임을 첫 프레임으로 `videos --duration 4 --aspect-ratio 9:16` 생성 후, ffmpeg로 무음·CRF 27·faststart 재인코딩.

## 로컬 검증 (통과)
1. `tools/test_video_local.py` (신규) — 콘솔 에러 0건(온라인 구간)
   - 테마 탭 2개(요정·동물), 동화 탭 없음, 썸네일 6장 naturalWidth>0
   - 6종 영상 모두 `readyState=4`, `videoWidth×videoHeight=720×1280`, `duration=4`, `loop`, `muted`, `error.code=0`, `currentTime` 0.7초 동안 +0.7초 진행(실제 재생), 일시정지 아님
   - 루비핑 버튼: 하트(`data-expr=heart`, 금빛 box-shadow, 스티커 10) · 딸기(`charEat`) · 춤(`charDance`) · 마법(`charMagic`, flash, 이모지) · 대답 팝업/숨김, 버튼 뒤에도 영상 계속 재생, 통화 끊기 후 영상 pause
   - 아빠 설정창 목소리 톤 기본 `fairy`, 나비 실시간 AI(가짜 WS): think→speak→listen, `charThinkGlow`→`charTalkBounce`→`charListenTilt`, PCM playbackRate 1.22, 프롬프트에 나비·~냥·오늘의 한 마디 포함, 버튼 하트 반응. 아기톤 저장 ×1.14, 토토 프롬프트 확인
   - 키 없는 기기 TTS(콩이) 인사·하트 반응 + 영상 재생 유지
   - 가짜 PeerJS 모드 B: 소민이(host) 화면 `#bFairy`에서 루비핑 영상 재생·진행, 리모컨 대사 후 `data-expr=heart`
   - 서비스워커 v5: 사전 캐시(썸네일·포스터·index·peerjs), 루비핑 재생 후 `ruby.mp4` 캐시, 오프라인 재로드 후 홈·썸네일·루비핑 영상 재생(readyState 4, 진행 확인)
2. 기존 테스트 회귀 확인 — 둘 다 `console_errors: []`
   - `tools/test_local.py` (가짜 PeerJS: 로비·연결·스티커·왕관·함께 그리기·모드 B 리모컨·가족 열쇠 차단) 통과
   - `tools/test_ai_local.py` (아빠 설정창·게이트·연결 테스트·Gemini Live setup·마이크 PCM·24kHz 재생·재연결·모델 폴백·키 없음 폴백) 통과

## 배포 URL 검증 (통과)
`tools/verify_live_video.py` → `tools/shots/video_live_report.json`
- `theme_tabs=2`, `has_story_tab=false`, 요정·동물 썸네일 6장 로딩 OK
- 서비스워커: `somin-magic-call-v5` 활성, 썸네일 6·포스터 6 사전 캐시, `three` 없음
- 6종 영상 모두 재생·진행(720×1280, 4초, loop, muted, error 0), 재생 후 mp4 6개 캐시됨
- 하트 글로우/딸기/춤/마법/대답 반응, `magic_anim=charMagic`
- 오프라인 전환 후 재로드: 홈·썸네일·루비핑 영상 재생(진행 확인)
- 목소리 톤 기본 `fairy`, 나비 AI think/speak/listen + 애니메이션 3종, PCM rate 1.22, 하트 반응 버블, 아기톤 1.14, 토토 영상 재생
- 콘솔 에러: 온라인 구간 0건. (오프라인 재로드 때 Google Fonts CSS `fonts.googleapis.com/css2?family=Jua` 가 캐시에 없어 `net::ERR_FAILED` 1건 — 오프라인 전용이며 기능 영향 없음. 앱 글자는 시스템 폰트 폴백으로 정상 표시)

대표 스크린샷 (`docs/screenshots/`):
- `livev5-01-home-fairy.png`, `livev5-02-home-animal.png`
- `livev5-03-ruby.png`, `livev5-03-dog.png`, `livev5-03-cat.png`
- `livev5-04-heart.png`, `livev5-05-dance.png`, `livev5-06-magic.png`, `livev5-07-offline-ruby.png`
- `livev5-08-dad-settings.png`, `livev5-09-cat-thinking.png`, `livev5-10-cat-speaking.png`, `livev5-11-rabbit-speaking.png`

로컬 스크린샷(`tools/shots/`, git 제외): `localv5-01-home-fairy.png` … `localv5-17-offline-ruby.png`, `video_local_report.json`.

## 알려진 한계 / 남은 확인
- 실제 Gemini API 키를 넣은 실기기에서의 음질·발화 지연, 실제 폰에서의 4초 루프 이음매 체감은 아직 사람이 확인하지 않았다(테스트는 가짜 WebSocket).
- 영상은 4초 클립이 처음으로 되돌아가는 방식이라 루프 이음매가 아주 살짝 보일 수 있다.
- 오프라인에서 Jua 폰트(CSS 외부)는 로드되지 않아 시스템 폰트로 대체된다.
- 모드 B(아빠 비밀 요정) 소민이 화면의 요정은 기존과 같이 `state.solo.fairy || 'ruby'`라서 루비핑으로 열린다(기존 동작 유지).
