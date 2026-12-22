# 3D 멀티 테마·하이톤 목소리 업그레이드 — 배포·검증 기록 (2026-12-22)

- 저장소: https://github.com/iambeck12-dot/somin-magic-call (public)
- 배포 주소(변경 없음): **https://iambeck12-dot.github.io/somin-magic-call/**
- 배포 커밋: `3de2b60` (GitHub Pages 빌드 `built 3de2b60…`), 앱 코드에 API 키 없음(키는 기존처럼 기기의 `localStorage`에만).
- Three.js: `https://unpkg.com/three@0.149.0/build/three.min.js` (CDN, `sw.js` 캐시 v4에 포함).

## 1) 로컬 E2E — 3D 멀티테마·목소리 톤 (`tools/test_3d_local.py`, 결과 `tools/shots/3d_local_report.json`)

가짜 Gemini WebSocket(`tools/fake_gemini_ws.js`) 주입 + 24kHz PCM 재생 감시로 실제 서버·키 없이 확인.

| 항목 | 결과 |
|---|---|
| 홈 테마 탭 3개 `🧚 요정` / `🐾 동물` / `🦄 동화`, 기본 선택 `fairy` | 통과 |
| 기본(요정) 캐릭터: 루비핑·별콩이·리보미 / 동물: 나비·콩이·토토 / 동화: 유니·마리·디노 | 통과 |
| 테마 전환 시 홈 배경 클래스(`home-theme-animal/story/fairy`)·안내 문구 변경, `localStorage 'somin.theme'` 저장, 새로고침 후 유지 | 통과 |
| '내 폰에서 이미지 직접 불러오기' 제외: `input[type=file]` 0개, '불러오기' 문구 없음 | 통과 |
| 9캐릭터 모두 Three.js 3D 렌더링(`#soloFairyWrap.mode3d`, `__s3d.ok=true`, 캔버스 649×649 CSS 324px, 중앙 영역 고유색 5,000~7,200색·표준편차 40~71) | 9/9 통과 |
| 하트 → 3D 하트 파티클 6개 + 표정 `heart` | 통과 |
| 딸기 → 3D 딸기 먹기 시작(`eatStart`), 춤 → `danceUntil` | 통과 |
| 마법 1회 → 3D 왕관 보이기/고양이 귀 숨김 + 3D 별 파티클 6개, 2회 → 3D 고양이 귀 | 통과 |
| 통화 종료 후 3D 루프 정지(`raf=0`), 홈 복귀 | 통과 |
| 아빠 설정창 '목소리 톤' 3버튼(기본 ×1.00 / 아기톤 ×1.14 / 요정 하이톤 ×1.22), 저장값 없을 때 기본 선택 = 요정 하이톤 | 통과 |
| 기존 `somin.geminiKey`·`somin.dailyNote` 유지, 톤 저장은 `somin.voiceTone`(ID)만 추가 | 통과 |
| 아기톤 저장 → 새로고침 후 설정창에 아기톤 유지, 요정 하이톤 재저장 | 통과 |
| 실시간 AI(나비, 가짜 WS): 연결→`think`(반짝이 링 표시)→`speak`(입 `mouthSmooth` 0.63, 하트/별 파티클)→`listen`→버튼 하트→`think`→반응 말풍선 "하트 받았어요! 와, 고마워 소민아!" | 통과 |
| PCM 재생 `playbackRate`: 요정 하이톤 1.22 / 기본 1.0 / 아기톤 1.14 (dur 0.32s = 24kHz 0.32초 청크) | 통과 |
| setup: `models/gemini-live-1`, 나비 목소리 `Leda`·콩이 `Aoede`, 나비 프롬프트에 '나비'·'~냥'·'오늘의 한 마디: 양치 잘하기'·(1.14배 이상일 때) '천천히 또박또박' 포함, 기본 톤엔 미포함 | 통과 |
| 동화 3종 AI: 유니 `Kore` / 마리 `Sulafat` / 디노 `Puck`, 각 프롬프트에 이름 포함, 3D `speak` 상태 | 3/3 통과 |
| 키 없는 기기 TTS: 톤 미저장 기본 = 요정 하이톤 pitch 1.7, 아기톤 pitch 1.5 (rate 1.0), 2D SVG 통화 화면 | 통과 |
| WebGL 미지원(`getContext('webgl*') → null`) 시 `__s3d.failed=true`, `mode3d` 없음, 2D SVG 보임, 나비 인사·하트 대사 정상, 콘솔 에러 0 | 통과 |
| AI 연결 실패 폴백에서도 3D 유지(`mode3d`), 상태 `idle`, 디노 인사·하트 대사·3D 하트 파티클 6 | 통과 |
| 콘솔 에러 | **0건** |

기존 회귀 테스트 그대로 통과:
- `tools/test_local.py`(혼자 놀이·PeerJS 얼굴통화 모드 A·함께 그리기·비밀 요정 리모컨 모드 B·가족 열쇠 차단): 콘솔 에러 0.
- `tools/test_ai_local.py`(아빠 설정창·연결 테스트·AI 상태·버튼 7종·끼어들기·세션 재개·실패 폴백·연결 테스트 실패): 콘솔 에러 0.

## 2) 배포 URL 모바일 뷰포트(390×844) 직접 확인 (`tools/verify_live_3d.py`, 결과 `docs/screenshots/live3d_report.json`)

- 테마 탭 3개(요정·동물·동화), 요정 `루비핑·별콩이·리보미` → 동물 `나비·콩이·토토` → 동화 `유니·마리·디노` 전환, 홈 배경 클래스 변경, 파일 입력 0개.
- 서비스워커: `controller` 있음, 캐시 키 **`somin-magic-call-v4`**, 캐시에 `index.html`과 `https://unpkg.com/three@0.149.0/build/three.min.js` 포함 확인.
- 3D(배포 URL): 동화 유니콘 → `mode3d`, 하트 파티클 6, 마법 3D 왕관 보임. 동물 나비 → `mode3d`, 딸기 먹기 시작. 요정 루비핑 → `mode3d`.
- 아빠 설정창: 톤 버튼 3개, 기본 선택 요정 하이톤 → 아기톤 저장(`somin.voiceTone=baby`, 키 없음 유지) → 키 없는 TTS pitch 1.5("멍멍! 오늘도 신나요!") → 새로고침 후 테마(`animal`)·톤(`baby`) 유지 → 설정창에 아기톤 표시 → 요정 하이톤 복원(`fairy`) → TTS pitch 1.7("소민이에게 사랑을 보낼게요!").
- 배포 URL + 가짜 Gemini WebSocket(나비): 연결 → `think`(반짝이 링) → `speak`(입 0.60, 파티클, 말풍선 "소민아! 안녕! 오늘도 만나서 반가워요.", PCM `playbackRate` 1.22) → `listen` → 하트 버튼 반응 "하트 받았어요! 와, 고마워 소민아!" / setup 목소리 `Leda`, 프롬프트에 '나비'·'~냥'·'천천히 또박또박' 확인.
- 동화 디노: AI 말하기 + 3D `speak`, 목소리 `Puck`.
- WebGL 미지원: `mode3d` 없음, `failed=true`, 2D SVG 마리 보임, "바닷속에서 놀러 왔어요!"·하트 대사 정상.
- AI 연결 실패 폴백: 3D 유지, "쿵쿵! 디노 등장!"·하트 대사·3D 하트 파티클 6.
- 콘솔 에러 **0건**.
- 기존 배포 회귀: `tools/verify_live.py`(PeerJS 실제 방 열기·모드 A/B·그리기·리모컨)와 `tools/verify_live_ai.py`(키 없음 설정창·실시간 AI 가짜 WS) 모두 통과, 콘솔 에러 0.

## 3) 확인하지 못한 것 (실기기·실키 필요)
- **실제 Gemini API 키로 실제 서버와 실시간 통화**: 테스트 환경엔 키가 없어 가짜 WebSocket으로만 검증함. 실기기에서 아빠가 키를 넣고 확인 필요.
- 실제 폰에서의 3D 60fps·발열(특히 스위프트셰이더가 아닌 실기기 GPU), 피치 1.14/1.22가 실제 폰 스피커에서 음질을 깨지 않는지 — 값은 클로드 프로 검토 권장값(상시 1.22 상한)으로 설정함.
- 실제 폰 TTS 기기의 pitch 1.5/1.7 음색 차이(기기 음성에 따라 효과가 약할 수 있음 — 클로드 프로).
- iOS Safari의 Web Audio 동작·카메라+마이크+WebGL 동시 사용.

## 4) 대표 스크린샷 (배포 URL, 390×844)
- 홈 테마: `docs/screenshots/live3d-01-home-fairy.png`, `live3d-02-home-animal.png`, `live3d-03-home-story.png`
- 3D 캐릭터: `live3d-04-unicorn-3d.png`, `live3d-05-unicorn-magic.png`, `live3d-06-cat-3d.png`, `live3d-07-cat-strawberry.png`, `live3d-08-ruby-3d.png`, `live3d-10-dog-legacy-3d.png`
- 아빠 설정창 목소리 톤: `live3d-09-dad-tone.png`
- 실시간 AI + 3D 상태: `live3d-11-cat-ai-thinking.png`, `live3d-12-cat-ai-speaking.png`, `live3d-13-cat-ai-listening.png`, `live3d-14-cat-ai-heart.png`, `live3d-15-dino-ai-speaking.png`
- 폴백: `live3d-16-nowebgl-2d-fallback.png`, `live3d-17-ai-fallback-3d.png`
- 로컬 9종 3D: `tools/shots/local3d-03-<key>.png` (ruby/star/ribbon/cat/dog/rabbit/unicorn/mermaid/dino)
- 로컬 검증 결과 JSON: `docs/screenshots/3d_local_report.json`
