# 소민이 마법 영상통화 (`somin-magic-call`) — Claude Code 인수인계 문서

이 문서는 지금까지 제작·배포된 **소민이 마법 영상통화 PWA**를 Claude Code에서 바로 이어서 수정할 수 있도록 핵심 구조, 파일 위치, 기능, 주의사항을 정리한 안내서입니다.

---

## 1. 저장소 및 배포 정보

- **GitHub 저장소**: `https://github.com/iambeck12-dot/somin-magic-call`
- **기본 브랜치**: `main` (푸시 시 GitHub Pages 자동 배포)
- **배포 주소**: `https://iambeck12-dot.github.io/somin-magic-call/`
- **최신 상태**: 서비스워커 `v18` (`somin-magic-call-v18`)
- **아키텍처**: 백엔드 없는 순수 정적 PWA (`index.html` 단일 파일 앱 + `sw.js` + `assets/`)

```bash
git clone https://github.com/iambeck12-dot/somin-magic-call.git
cd somin-magic-call
```

---

## 2. 디렉토리 및 주요 파일 구조

- `index.html` — 전체 UI, CSS 애니메이션, 캐릭터 정의, 시스템 프롬프트, 터치/행동 영상 전환, Gemini Live WebSocket, PeerJS WebRTC 로직 포함
- `sw.js` — 오프라인·런타임 캐시 관리용 서비스워커 (`const CACHE = 'somin-magic-call-v18'`)
- `manifest.webmanifest`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png` — PWA 홈 화면 설치용 매니페스트 및 아이콘
- `assets/` — 실사 미디어 에셋
  - 썸네일(홈 원형 버튼): `thumb-{char}.jpg` (360×360)
  - 포스터(영상 로딩 전 폴백): `{char}.jpg`
  - 기본 4초 루프 영상(6개): `{char}.mp4` (720×1280, 24fps, 무음 H.264)
  - 행동·표정 영상(53개 = 6캐릭터 × 8행동 + 산타 5개): `{char}-{mood}.mp4`
  - 매니페스트: `moods-manifest.json` (총 53개)
- `tools/` — 로컬/배포 E2E 검증 및 에셋 생성 스크립트
  - `test_moods_local.py`, `verify_live_moods.py`: Playwright 기반 390×844 모바일 뷰포트·콘솔 에러·`fake_gemini_ws.js` 테스트
  - `gen_moods.py`, `optimize_moods.py`, `build_moods_manifest.py`: 행동 영상 생성/최적화/매니페스트 빌드 스크립트
- `README.md` — 상세 기능 히스토리 및 사용법

---

## 3. 현재 구현된 기능 (v18 기준)

### 3-1. 캐릭터 & 테마 (3테마 · 7종)
- **🧚 요정**: `ruby` (루비핑), `star` (별콩이), `ribbon` (리보미)
- **🐾 동물**: `cat` (나비), `dog` (콩이), `rabbit` (토토)
- **🎅 산타**(v10): `santa` (산타 할아버지). 15초 영상 한 편을 장면별로 잘라 만들어 기본 1개 + 행동 5개(`affection`·`kiss`·`laugh`·`peekaboo`·`yummy`)만 있음. 없는 3개(`blep`·`sneeze`·`pout`)는 `MOOD_ALIAS`로 비슷한 영상 재생
  - 프롬프트 규칙: 선물을 약속하거나 "울면 선물 없다"처럼 겁주는 말 금지
- *(참고: 기존 3D Three.js 및 동화 테마는 v5에서 제거되고 실사 이미지+영상으로 전환됨)*

### 3-2. 8가지 행동·표정 영상 (총 48개)
각 캐릭터마다 아래 8가지 `mood` 영상(`assets/{char}-{mood}.mp4`)을 2중 `<video>` 전환으로 끊김 없이 재생합니다.
1. `affection`: 애교 / 쓰담쓰담 반응
2. `blep`: 메롱
3. `sneeze`: 재채기
4. `kiss`: 손키스 / 손하트
5. `pout`: 삐짐 / 귀여운 화내기
6. `laugh`: 폭소 / 활짝 웃기
7. `peekaboo`: 까꿍
8. `yummy`: 냠냠 (딸기 등)

- 전환 트리거: 하단 행동 버튼, 화면 터치/드래그, Gemini Live 도구 호출(`set_expression`), AI 응답 키워드

### 3-3. 화면 터치 반응 (v6)
- `TOUCH_ZONES`·`TOUCH_LINES` 기반으로 캐릭터별 얼굴 위치 보정 적용
- 부위: 머리·코·볼·배·**팔**(동물은 앞발)·**몸**(다리·옷자락). `TOUCH_ZONES`의 `arms`는 어깨→손을 잇는 선, `belly`는 타원
- **톡 누르기**: 부위별 행동 영상·이모지·소리·대사. **네모 틀(`.char-frame`)은 흔들거나 확대하지 않음**(v11, 사용자 요청)
- **쓰다듬기(문지르기·길게 누르기)**: 모든 부위 지원. `PET` 표에서 부위별 행동·이모지·소리·대사를 정함
- Gemini Live 연결 중에는 `[터치: 부위]` 또는 `[쓰다듬기: 부위]` 메시지를 AI에게 전달해 말·표정으로 반응

### 3-3b. 입체 보기 (v12 루비핑, v16 모든 친구)
- `startDepth()`가 영상 두 겹을 WebGL 캔버스에 다시 그리며 `assets/{char}-depth.jpg`(밝을수록 앞)만큼 시점에 따라 어긋나게 함. 틀은 고정, 안쪽 그림만 움직임
- 시점: 휴대폰 기울기(아이폰은 '입체' 버튼을 눌러 허락) → 마우스 → 없으면 아주 천천히 둘러보기. 끄기/켜기는 `localStorage 'somin.depth'`
- 세기는 `DEPTH_CHARS`의 `amp`. 고개를 크게 움직이는 동물은 세게 하면 귀 가장자리가 찢어져 보이므로 .1 안팎으로 둠. WebGL이 안 되면 원래 영상이 보임

### 3-3c. 날아다니기 (v14 루비핑, v16 모든 친구)
- 루비핑 그림: `assets/ruby-fly-a.webp`(나는 자세)·`ruby-fly-b.webp`(손 흔드는 자세)·`ruby-wing-l/r.webp`(날개)·`ruby-room.jpg`(요정이 나간 방). Creative Claw로 만든 한 장을 잘라 씀
- 나머지 여섯: 이미 있는 사진·영상에서 오려낸 앉은 모습(`{char}-fly-a/b.webp`, 별콩이·리보미는 b만)과 빈 방(`{char}-room.jpg`). 코드로 그린 구름(`flyCloud`)이 아래쪽을 가려 줌. 날개는 루비핑 날개에 `tint` 색을 입힘(산타는 없음). **유료 그림을 쓰지 않음**
- `FLY_CHARS`에 그림과 날개가 붙는 위치를 적고, `flyTick`/`flyDraw`가 투명 캔버스(`.fly-canvas`)에 날갯짓·비행 길·반짝이 가루를 그림. **네모 틀은 움직이지 않음**
- 전화를 걸면 날아와 인사하고 틀 안으로(`flyIntro`), '날기' 버튼·AI 도구 `fly_around`·한참 가만히 있을 때(`flyIdle`) 한 바퀴(`flyTour`). 나는 동안 화면을 누르면 손가락으로 날아오고 요정을 누르면 까르르(`flyTouch`)
- 휴대폰의 '움직임 줄이기'가 켜져 있으면 저절로 날지 않음.

### 3-3d. 한글 놀이 (v14, 모든 캐릭터)
- 통화 화면 왼쪽 위 '가나다' 버튼 → 글자 카드(`#hangul`). `HG_SETS`: 가나다 14개, 아야어여 10개(낱말·그림 포함), 내 이름(`me`, v16)
- 글자는 폰트가 아니라 획(`HG_C`·`HG_V`)으로 그려 순서 번호·점선·손가락 안내를 보여 줌. 손가락이 획을 따라가면 색이 채워짐(`hgMove`, 넉넉하게 인정). **틀려도 지적·채점하지 않음**
- 읽어 주기: AI 통화 중이면 `[한글 카드: …]`·`[한글 완성: …]`을 보내 요정 목소리로, 4초 안에 소리가 없으면 기기 목소리로(`hgSay`). 아이가 말로 부탁하면 AI가 `show_letter`로 카드를 띄움
- **내 이름 쓰기**(v16): 한글 1~5글자 이름을 한 글자씩 쓰고, 다 쓰면 이름 전체를 보여 주며 축하(`hgNameStep`). `hgJamo`가 글자를 나누고 `hgStrokes`가 받침·겹모음·쌍자음까지 자리를 잡음. 이름은 어른이 적은 것(`name`, 이 기기에만 저장) → 통화에서 들은 이름(저장 안 함) → 없으면 `#hgName` 칸으로 물어봄. 코드에 특정 이름을 넣지 말 것
- 기록은 `localStorage 'somin.hangul'`

### 3-4. 실시간 AI 음성 대화 (Gemini Live API)
- **연결 방식**: 브라우저 → `BidiGenerateContent` WebSocket 직접 연결 (API 키는 기기 `localStorage`에만 저장)
- **모델 fallback**: `gemini-live-1` 우선 → 실패 시 `gemini-2.5-flash-native-audio-preview-12-2025`
- **캐릭터 보이스**(v17): 사용자가 편하다고 한 루비핑의 `Sulafat`를 요정·동물 모두의 기본으로 쓰고 빠르기만 ×0.98~1.04로 조금 달리함(`VOICE_PACE`). `santa`는 `Charon`(전용 규칙 `AI_VOICE_RULES_SANTA`). 예전의 Leda·Achernar·Algenib는 "이상하다"는 의견으로 기본에서 뺌
  - 프롬프트의 목소리 문장은 여섯 친구 모두 루비핑과 같은 문장을 씀. "아기 강아지", "걸걸한 목소리", "속삭이듯"처럼 **목소리를 꾸미게 하는 지시를 넣지 말 것**. 귀여움은 낱말('냥', '멍')로만 표현
  - 아빠 설정의 '친구 목소리'에서 친구별로 직접 들어보고 고름(`VOICE_CHOICES`, `previewVoice`, `localStorage 'somin.voices'`, 저장을 눌러야 반영)
  - **할아버지 느낌**(v18): AI에게 쉰 소리를 연기시키지 않고, 받은 소리를 앱에서 다듬음. `AGE_LEVELS` 조금/보통(기본)/많이 = 느리게·낮게(×.94/.89/.84) + 잔잔한 떨림 + 저음 두툼·고음 부드럽게(`pcmPush`의 `age`, `ageChain`). `localStorage 'somin.santaAge'`. 말투는 '아이고', '어디 보자' 같은 낱말로
  - 들어보기는 한 번 들은 목소리를 기억해 다시 연결하지 않음(`vp.cache`). 구글 문서상 `gemini-live-1` 무료는 하루 20회(2026-12 기준, 프로젝트당)이고 그 뒤에는 다음 모델 → 기기 목소리로 넘어감
  - 인사말은 `helloLine`(=`DIALOGUES[key].greet[0]`)만 사용. 이름 뒤에 '이야'를 그냥 붙이면 "나비이야"처럼 틀린 말이 됨(v16까지 루비핑만 맞았음)
- **오디오 파이프라인**: 16kHz PCM 마이크 입력 → 24kHz PCM 재생. 조각마다 `playbackRate`를 바꾸면 이음매에서 틱 소리가 나므로 `pcmPush`가 한 줄로 이어 변환함(v17). 빠르기 (`localStorage 'somin.voiceTone2'`에 따라 다정하게 ×1.00(기본) / 귀엽게 ×1.04 / 밝은 요정 ×1.08). **배속을 더 올리지 말 것**: 예전 ×1.22가 아이에게 무섭게 들렸음. 말투는 `AI_VOICE_RULES`에서 지시
- **첫인사 보장**(v13): 첫마디는 항상 `greet[0]`("안녕! 나는 OO이야. 너는 이름이 뭐야?", `sayIntro`). AI 연결 중 4초 동안 목소리가 없으면 앱이 기기 목소리로 먼저 인사하고(`ai.introduced`) 계속 듣는다. `gemini-live-1`은 스스로 판단해 대답하지 않을 수 있음
- **침묵 방지**: 그 뒤에도 말을 건넸는데 조용하면 `onReplyStall` → 다음 모델 → 기기 목소리. 첫인사가 끝날 때까지 마이크 소리를 보내지 않음(`ai.micOpen`)
- **도구 결과 전달**(v13): `gemini-live-1`은 도구가 비동기라 `scheduling`을 붙여 보냄. 말한 차례면 `SILENT`, 말없이 도구만 부른 차례면 `WHEN_IDLE`(`flushTools`)
- **자막 정리**(v11): `cleanCaption`이 AI 자막에서 `<ctrl46>` 같은 기계 표시, 괄호 지문, 영어 단어, 기호를 숨김(아이 이름과 짧은 대문자 말은 유지)
- **Gemini Function Calling 도구**:
  - `set_expression(mood)`: 대화 맥락에 맞춰 캐릭터 행동 영상 즉시 전환
  - `fly_around()`, `show_letter(letter)`: 날아다니기, 한글 카드 띄우기(v14). `letter`가 `이름`이면 내 이름 쓰기
  - `set_caller_name(name)`: 통화 시작 시 먼저 이름을 묻고, 사용자가 말한 이름을 해당 통화 동안만 불러줌 (초기 인사 문구는 과장 없이 간단하게 유지)
- **아빠 전용 설정창**: 홈 제목(**소민이 마법 보석함**) 2.5초 길게 누르기 또는 우측 하단 🔒 버튼 → 덧셈 어른 확인 → API 키·연결 테스트·오늘의 한 마디·목소리 톤 설정

### 3-5. 오프라인·폴백 및 가족 영상통화
- **폴백**: API 키가 없거나 연결이 실패하면 자동으로 Web Speech API(TTS) 기반 버튼 놀이로 전환
- **가족 영상통화 (PeerJS WebRTC)**: 4자리 방 번호 + 6자리 가족 열쇠 해시 기반 연결
  - **끊김 복구**(v13): `linkTick`(1초마다)이 안내 서버와 두 폰의 연결을 살핌. 대기 중 서버가 끊기면 같은 방으로 다시 접속, 통화 중 끊기면 화면을 유지한 채 60초 동안 다시 걸기(`dial`). 아빠가 먼저 걸어도 아이가 방을 열면 연결됨. 다른 앱에 다녀오면 `resumeRealtime`이 방과 카메라를 되살림. 화면 꺼짐 방지는 `keepAwake`
  - **한계**: 중계(TURN) 서버가 없어 서로 다른 인터넷(LTE↔와이파이)에서는 연결이 막힐 수 있음. PeerJS 기본 TURN은 2026-12 현재 없어짐. 가입이 필요한 서비스를 쓰면 `PEER_OPTIONS.config.iceServers`에 추가(열쇠를 공개 저장소에 넣지 말 것)
  - **모드 A**: 일반 얼굴 영상통화 + 스티커 + 함께 그리기(DataChannel)
  - **왕관·고양이 귀**: MediaPipe 얼굴 찾기(CDN, 기기 안에서만 처리)로 얼굴 위치·기울기·크기를 따라감. 버튼을 한 번 더 누르면 벗김(`wear`, `setWear`)
  - **모드 B**: 아빠 비밀 요정 리모컨 (소민이 화면엔 요정, 아빠 화면엔 대사 버튼 22종·직접 입력)

---

## 4. 수정 및 배포 시 주의사항

1. **서비스워커 캐시 버전 올리기 필수**
   - `index.html`이나 `assets/`를 수정한 뒤 배포할 때는 반드시 `sw.js` 상단의 `const CACHE = 'somin-magic-call-v18';`을 `v19`, `v20` 등으로 올려야 모바일 홈 화면 PWA에 변경 사항이 반영됩니다.
2. **유지해야 할 규칙 및 제외 기능**
   - **저작권**: 공식 캐치티니핑 이미지·성우 음성은 사용하지 않고 현재 오리지널 실사 캐릭터를 유지합니다.
   - **고정 호칭 금지**: 프롬프트·대사에 특정 이름('소민이')을 고정하지 않고 `set_caller_name`으로 이름을 물어보고 인식하는 방식을 유지합니다.
   - **간단한 인사**: 통화 시작 시 "누구한테 전화해서 너무 기뻐요" 같은 과장된 인사 문구는 넣지 않습니다.
   - **제외된 기능**: '내 폰에서 이미지 직접 불러오기' 기능과 하단 '대답'(응/아니) 버튼(v16에서 뺌)은 사용자 요청으로 제외되어 있습니다.
   - **비용**: 사용자는 무료로만 진행하기를 원합니다. 크레딧이나 요금이 드는 일은 먼저 물어보세요.
3. **로컬 테스트**
   - 수정 후 `python3 tools/test_moods_local.py` (Playwright 필요)로 모바일 뷰포트, 콘솔 에러 0건, 행동 전환 동작을 확인할 수 있습니다.
