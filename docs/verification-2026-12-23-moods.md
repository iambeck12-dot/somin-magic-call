# 검증 기록 — 6종 캐릭터 8가지 행동·표정 영상·동적 이름 호칭 v7 (2026-12-23)

- 배포 URL: https://iambeck12-dot.github.io/somin-magic-call/
- 검증 도구: Playwright Chromium (viewport 390×844, DPR 2, is_mobile, has_touch, LD_LIBRARY_PATH=/workspace/tmp/libs/root/usr/lib/x86_64-linux-gnu)

## 이번 변경 요약
### 1) 인사 간단화 + 동적 이름 호칭
- `[통화 시작]` 메시지·`AI_EXTRA_RULES`·6종 `greet`를 "안녕! 나는 OO이야. 너는 이름이 뭐야?"처럼 과장 없이 짧게 이름을 먼저 묻는 인사로 변경.
- 6종 `FAIRY_AI_PROMPTS`의 '5살 여자아이 소민이', '소민아' 고정 호칭 제거 → `[이름 부르기]` 규칙 추가(이름을 알려 주면 `set_caller_name` 도구로 저장, 그 통화 동안만 이름+아/야로 호칭, 모르면 '너').
- `DIALOGUES`·`TOUCH_LINES`·`REMOTE_LINES`의 '소민이/소민아' 제거. 앱 제목/홈 제목 등 브랜딩만 유지.
- Gemini Live setup에 `set_caller_name`, `set_expression` functionDeclarations 추가. 도구 호출에 `toolResponse`로 응답(`callAs`에 받침 맞춘 '아/야' 포함).
- 보조: 입력 전사에서 "내 이름은 OO(이야/야/이에요…)" 패턴을 감지해 이름 저장(도구 호출이 누락됐을 때).
- 받침 판정: 한글 음절 (코드-0xAC00)%28 → 있으면 '아', 없으면 '야' (예: 지민→지민아, 유나→유나야, 민준→민준아, 하늘→하늘아).

### 2) 행동·표정 영상 8종 (`assets/{char}-{mood}.mp4`)
- 8가지: `affection`(애교·쓰담) `blep`(메롱) `sneeze`(재채기) `kiss`(윙크·손하트) `pout`(삐짐) `laugh`(폭소) `peekaboo`(까꿍) `yummy`(냠냠).
- 규격: 720×1280, 24fps, 4.0초, 무음 H.264(main, yuv420p), faststart, 각 408~578KB.
- **현재 생성 완료: 9/48** — 루비핑 8종 전부 + 별콩이 `affection`.
  - `videos` 명령은 실행 간 31초 속도 제한이 있고, 9개 생성 시점에 계정 사용량 한도 도달(`energy_exhausted: usage credits are used up`)으로 나머지 39개는 대기.
  - 남은 생성: `python3 tools/gen_moods.py <char> ... 1` → `python3 tools/optimize_moods.py <char>` → `python3 tools/build_moods_manifest.py` (완료된 파일은 건너뜀).
- `assets/moods-manifest.json`: 실제 준비된 영상만 목록화. 앱은 매니페스트에 있는 영상만 재생해 없는 영상은 404 없이 기본 루프만 유지하고 `data-mood`만 설정.
- 전환 구조: `#soloFairy` 안에 `<video class="char-video">`(기본 4초 루프) + `<video class="char-video char-mood">`(겹친 레이어) 2중. 기본은 계속 재생된 상태에서 행동 레이어를 opacity 크로스페이드(.16s)로 올렸다가 `ended`(또는 최대 4.6초 타임아웃) 시 내려 기본 루프로 복귀 → 끊김·깜빡임 없음.
- 통화 시작 후 1.4초 뒤 현재 캐릭터의 준비된 행동 영상을 순서대로 미리 받아 서비스워커 런타임 캐시에 저장.

### 3) 터치·제스처·버튼·대화 연동
- 부위 존: 머리/코(신규)/볼/배 (`TOUCH_ZONES[char].nose`).
- 머리 톡톡·쓰담(드래그/길게 누르기) → `affection` · 코 톡톡 → `sneeze` · 볼 톡톡 → `blep` · 배 누르기 → `laugh`.
- 같은 부위 2.2초 안 2번째 탭 → `peekaboo`, 3번 연타 → `pout`.
- 버튼: 하트→`kiss`, 딸기→`yummy`, 춤→`laugh`, 마법→`peekaboo`, 대답 응→`affection`, 아니→`pout`.
- Gemini Live: `set_expression` 도구 호출이 우선. 도구 호출 뒤 1.5초를 제외하고 응답 전사 키워드(까꿍·에취·냠냠·사랑해·삐짐·하하·메롱·행복 등)로 보조 전환(턴당 행동별 1회).
- 터치 메시지: `[터치: 머리|코|볼|배]`, 삐짐/까꿍은 뒤에 `[행동: 삐짐]`/`[행동: 까꿍]` 추가.

### 4) 서비스워커 v7
- `somin-magic-call-v7`: 코어 + 썸네일 6 + 포스터 6 + 기본 루프 mp4 6 + `moods-manifest.json` precache. 행동 영상 48개는 런타임 캐시.

## 로컬 검증 (통과) — `tools/test_moods_local.py`
- `console_errors: []` (온라인 구간 전체)
- 루비핑(TTS 모드): 간단 인사("안녕! 나는 루비핑이야. 너는 이름이 뭐야?"), video 2개 마운트, 기본 루프 계속 재생
  - 머리→affection(재생·show·기본 pause 아님) → ended 후 show 해제·stage.mood null·기본 currentTime 계속 진행
  - 코→sneeze(+is-nose), 볼→blep, 볼 2탭→peekaboo, 배 3연타(laugh→peekaboo→pout), 머리 쓰담 드래그→affection
  - 버튼 6종: heart→kiss, strawberry→yummy, dance→laugh, magic→peekaboo, 응→affection, 아니→pout
- 6종 캐릭터: 인사 모두 간단·이름 묻기·'소민' 없음, 머리 탭 시 data-mood=affection, 매니페스트에 있는 루비핑·별콩이만 실제 영상 재생(나머지는 폴백, 콘솔 오류 0)
- Gemini Live(가짜 WS): setup tools = `set_expression`(enum 8종)·`set_caller_name`, 프롬프트에 `[이름 부르기]`·`[터치: 코]`·도구 규칙·'소민' 없음·'5살 여자아이' 없음, 첫 메시지에 캐릭터 이름·이름 묻기
  - `set_expression('kiss')` → 영상 전환 + toolResponse `{ok:true, expression:'kiss'}`
  - `set_caller_name`: 지민→지민아, 유나→유나야, 민준→민준아, 서윤→서윤아, 하늘→하늘아 + `data-caller`·`stage.callerName`·toolResponse `callAs`
  - 응답 전사 키워드 '까꿍! 찾았다!' → 도구 호출 없이 peekaboo
  - 코 터치 → `[터치: 코]` + sneeze, 배 3연타 → `[터치: 배] [행동: 삐짐]`
  - 입력 전사 백업: '내 이름은 서윤이야' → 서윤아
- 서비스워커 v7: `somin-magic-call-v7` 활성, 기본 mp4 6·매니페스트·썸네일 precache, ruby-affection 런타임 캐시, 루비핑 행동 8개 prefetch 확인
- 기존 회귀: `tools/test_local.py` 통과(콘솔 0), `tools/test_ai_local.py` 통과(콘솔 0, `magic_accessory_shown`은 v5에서 사라진 `#soloAccessory`를 보는 옛 검사라 false)

대표 스크린샷 (`tools/shots/`, git 제외): `localv7-01-ruby-affection.png`, `localv7-02-ruby-sneeze.png`, `localv7-03-ruby-blep.png`, `localv7-04-ruby-peekaboo.png`, `localv7-05-ruby-laugh.png`, `localv7-06-ruby-pout.png`, `localv7-08-ruby-kiss.png`, `localv7-09-ruby-yummy.png`, `localv7-10-star-affection.png`, `localv7-11-ai-ruby-kiss-tool.png`.

## 배포 URL 검증 (통과) — `tools/verify_live_moods.py` → `tools/shots/moods_live_report.json`
- https://iambeck12-dot.github.io/somin-magic-call/ (커밋 `d357d59`, 390×844 모바일 뷰포트)
- 서비스워커 v7 활성(`somin-magic-call-v7`), 기본 mp4 6·매니페스트·썸네일 precache, 루비핑 행동 8개 런타임 캐시
- 루비핑: 간단 인사 확인, 머리→affection→기본 복귀, 코→sneeze, 볼→blep, 2탭→peekaboo, 배 3연타→laugh→peekaboo→pout, 머리 쓰담→affection, 버튼 6종(kiss·yummy·laugh·peekaboo·affection·pout) 모두 재생
- 6종 인사 모두 간단·이름 묻기·'소민' 없음 / 별콩이 affection 재생 / 리보미는 매니페스트 폴백(show=false, 404 없음)
- Gemini Live(가짜 WS): 도구 2종·enum 8종·프롬프트 규칙, 첫 메시지, set_expression(kiss)→영상+toolResponse, set_caller_name 지민→지민아·유나→유나야, 키워드 까꿍, [터치: 코]→sneeze, 3연타→[터치: 배] [행동: 삐짐]
- **콘솔 에러 0건**

대표 스크린샷 (`docs/screenshots/`): `livev7-01-ruby-home.png`, `livev7-02-ruby-affection.png`, `livev7-03-ruby-sneeze.png`, `livev7-04-ruby-blep.png`, `livev7-05-ruby-peekaboo.png`, `livev7-06-ruby-pout.png`, `livev7-07-ruby-kiss.png`, `livev7-08-ruby-yummy.png`, `livev7-09-star-affection.png`, `livev7-10-ai-ruby-kiss-tool.png`, `livev7-11-ai-ruby-pout.png`.

## 후속 완료 — 나머지 39개 행동 영상 생성·배포 v8 (2026-12-23 19:35~20:33)

사용량 한도 초기화 티켓으로 크레딧이 충전된 뒤 나머지 39개를 이어서 생성해 **6종 × 8가지 = 48/48개**를 완성했다.

### 생성
- 대상: `star` 7종(blep·sneeze·kiss·pout·laugh·peekaboo·yummy), `ribbon`·`cat`·`dog`·`rabbit` 각 8종 = 39개(루비핑 8 + 별콩이 affection은 기존).
- 도구: `tools/gen_moods.py`(프롬프트·`run_one`) + `tools/gen_moods_loop.py`(셸 호출 300초 한도 안에서 남은 시간이 160초 이상일 때만 다음 `videos`를 시작하는 드라이버, `videos`가 남은 시간 150초 미만이면 `timeout_too_short`로 거부하기 때문).
- 1개당 24~103초(31초 속도 제한 대기 포함), 19:35~20:25 총 39개.
- 아동 안전 필터(`content_blocked`, 미과금)로 3건이 막혀 문구를 순하게 조정 후 통과: `star-laugh`("입을 가리고 웃는" 표현으로), `ribbon-affection`("포근한 안아줌" 표현으로), `ribbon-blep`("혀를 살짝 내미는" 표현으로).
- 생성 원본: `tools/mood_raw/{char}-{mood}.mp4`(git 제외, 48개). 프레임 확인 시트: `tools/frames/sheet-{star,ribbon,cat,dog,rabbit}.png`(git 제외).
- `python3 tools/optimize_moods.py star,ribbon,cat,dog,rabbit` → 720×1280·24fps·4.0초·무음 H.264(main, yuv420p)·faststart, 338~580KB(기존 ruby 8종 포함 48개 전부).
- 프레임 점검: 별콩이(눈감음·메롱·손하트·입가리기 웃음·까꿍·삐짐·재채기·딸기), 리보미(같은 8종), 고양이(그루밍·메롱·앞발 들기·하품 웃음·앞발 까꿍·고개 돌림·재채기·딸기), 강아지(포근·메롱·앞발 들기(3초 부근)·웃음·앞발 까꿍·삐짐·재채기·입에 딸기), 토끼(포근·윙크 메롱·앞발 들기·웃음·앞발 까꿍·삐짐·재채기·당근 냠냠) — 모두 의도대로 확인.
- `assets/moods-manifest.json`: 6종 × 8종 = 48개.
- **서비스워커 v7 → v8** (`somin-magic-call-v8`): `moods-manifest.json`이 캐시 퍼스트라 v7 캐시를 그대로 둔 기존 기기에도 새 48개 매니페스트가 반영되도록 캐시 이름을 올렸다.
- 테스트 기대값 갱신: `test_moods_local.py`·`verify_live_moods.py`의 "리보미 폴백(show=false)"을 6종 모두 머리 톡톡→`{char}-affection.mp4` 재생(`six_affection_play_ok`)으로 변경.

### 로컬 검증 (통과) — `tools/test_moods_local.py` (커밋 `d192cb5`)
- `console_errors: []`, `greet_simple_ok`·`two_videos`·`base_loop_playing`·`head_affection_ok`·`return_to_base_ok`·코→sneeze·볼→blep·2탭→peekaboo·배 3연타→laugh/peekaboo/pout·쓰담→affection·`buttons_ok` 모두 true
- 6종 인사 `all_six_greet_ok: true`, 머리 탭 → `data-mood=affection`·`six_affection_play_ok: true`(ruby·star·ribbon·cat·dog·rabbit 각 `assets/{char}-affection.mp4` 실제 재생)
- Gemini Live(가짜 WS) 도구·이름·키워드·터치 모두 통과, `sw_cache_names: ['somin-magic-call-v8']`·`sw_has_v8: true`·`sw_precache_ok: true`·`sw_mood_runtime_cached: true`·`sw_prefetch_all_ruby: 8`

### 배포 URL 검증 (통과) — `tools/verify_live_moods.py` (커밋 `d192cb5`, GitHub Pages `built` 확인 후)
- https://iambeck12-dot.github.io/somin-magic-call/ (390×844 모바일, `live_manifest_total: 48`, `sw.js` v8 서빙 확인)
- `console_errors: []`, `sw_controller: true`, `sw_v8: true`, `sw_precache_ok: true`, `sw_runtime_moods_cached: 8`
- 루비핑 8가지 행동·버튼·터치·제스처 전환 및 기본 루프 복귀 모두 true
- 6종 인사·`six_mood_set_ok: true`·`six_affection_play_ok: true` (star·ribbon·cat·dog·rabbit 모두 각 `-affection.mp4` 재생)
- Gemini Live: 도구 2종·enum 8종·프롬프트·첫 메시지·`set_expression(kiss)`·`set_caller_name`(지민→지민아, 유나→유나야)·키워드 까꿍·`[터치: 코]`→sneeze·3연타→`[터치: 배] [행동: 삐짐]` 모두 true

## 남은 것 / 알려진 한계
- ~~행동 영상 39개 생성 대기~~ → 위 "후속 완료"에서 48/48 완성·배포함.
- 매니페스트에 없는 행동(현재 없음)은 기본 루프 + 기존 CSS 반응만 유지하는 폴백 경로가 그대로 남아 있다.
- 실제 Gemini API 키로 실제 서버에서 `tools`/functionCalling 호출이 되는지는 실기기 확인 전(테스트는 가짜 WS). `gemini-live-1`이 도구 선언을 거절하면 다음 모델(`gemini-2.5-flash-native-audio-preview-12-2025`)로 자동 폴백된다.
- 앱 제목/홈 제목('소민이 마법 보석함')과 `manifest.webmanifest` 이름은 브랜딩으로 그대로 두었다.
