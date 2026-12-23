# 검증 기록 — 캐릭터 터치 반응 v6 (2026-12-23)

- 배포 URL: https://iambeck12-dot.github.io/somin-magic-call/
- 코드 커밋: `8bcf073` (캐릭터 터치 반응 v6) · GitHub Pages 빌드 `built` 확인
- 검증 도구: Playwright Chromium (viewport 390×844, DPR 2, is_mobile, has_touch)

## 바뀐 것 요약
- 통화 화면 실사 캐릭터 프레임(`#soloFairy`) 위에 **부위별 터치 반응**(6종 캐릭터 공통, 캐릭터별 얼굴 위치 보정):
  - **머리 톡톡 / 쓰담쓰담(드래그 또는 450ms 꾹 누름)** — 얼굴에 따뜻한 빛(`.bliss`)·양 볼 발그레·하트가 뿅뿅 떠오르고 머리를 살짝 갸웃(`headNod`·`petSway`). 캐릭터별 머리 대사 + 추임새.
  - **볼 찌르기** — 양 볼 발그레(`.blush`, blur+multiply)·살짝 흔들기(`cheekWiggle`)·간지러운 대사.
  - **배 누르기** — `#soloFairyWrap`이 통통 튀고(`bellyBounce` 680ms) 별·반짝이(`.touch-star` 5개 + 이모지) + 까르르 대사.
  - 연타해도 화면 효과는 350ms 간격으로 즉시, 말은 TTS 2.5초 쿨다운. 전면 카메라 PIP·하단 버튼·뒤로가기는 충돌 없음.
- **캐릭터별 터치 존** `TOUCH_ZONES` — 720×1280 영상에서 측정한 볼 타원(좌/우 cx,cy,rx,ry %)과 머리↔배 경계(headBottom y%). 눈꺼풀 오버레이는 실사 영상에서 어긋나 보여(클로드 프로도 비권장) 빼고, 얼굴 빛+볼 발그레+하트+머리 갸웃으로 대신함(영상 루프의 자연스러운 눈 깜빡임은 유지).
- **대사 36개**(챗GPT 작성, 6캐릭터×머리·볼·배 각 2개) `TOUCH_LINES` + 머리 추임새. 짧은 1문장을 말풍선과 TTS(하이톤 톤 유지)로 함께 출력.
- **Gemini Live 연동** — AI 대화 중 터치하면 `sendAiTouch`가 `[터치: 머리/볼/배]`를 clientContent로 전송(350ms 묶음·최대 1초 대기·4초 쿨다운). 말하는 중이면 오디오를 끊고(barge-in) `thinking` 상태로 전환. 시스템 프롬프트에 `[터치 반응 규칙]` 추가. API 키가 없거나 AI 미연결이면 기존 TTS 대사로 반응.
- pointer 이벤트만 사용(`click` 미사용), `#soloFairy{touch-action:none}`, 마지막 손가락 우선, `pointercancel`·`lostpointercapture`·`visibilitychange`·통화 종료 시 정리(클로드 프로 Opus 5.6 검토 반영).
- `sw.js` 캐시 `somin-magic-call-v5` → **`somin-magic-call-v6`**.

## 캐릭터별 반응 예시 (머리 / 볼 / 배)
| 캐릭터 | 머리 톡톡·쓰담 | 볼 찌르기 | 배 누르기 |
|---|---|---|---|
| 루비핑(ruby) | "히힛! 소민이가 쓰담쓰담해 줬네, 행복해!" | "꺄악! 볼이 간질간질해~" | "꺄르르! 간질간질, 웃음 마법 발동!" |
| 별콩이(star) | "반짝반짝! 소민이가 쓰담해 줬어!" | "앗! 볼이 간질간질 별나라 간다!" | "으하하! 배가 통통 별처럼 튀어!" |
| 리보미(ribbon) | "어머나~ 쓰담쓰담해 주니 마음이 포근해!" | "꺄~ 간지러워서 리본이 흔들려!" | "꺄르르~ 웃음이 리본처럼 팔랑팔랑!" |
| 나비(cat) | "야옹~ 기분 좋아냥!" | "앗! 내 볼이 간질간질하냥!" | "냐하하! 배가 간질간질하냥!" |
| 콩이(dog) | "멍멍! 소민이가 쓰담쓰담해 줬다멍!" | "앗멍! 볼이 간질간질하다멍!" | "으하하! 배가 간질간질하다멍!" |
| 토토(rabbit) | "깡충~ 소민이가 쓰담해 줘서 행복해!" | "앗! 볼이 간질간질해, 깡충!" | "꺄르르! 배가 간질간질, 깡충깡충!" |

## 로컬 검증 (통과)
`tools/test_touch_local.py` → `tools/shots/touch_local_report.json` — 콘솔 에러 0건
- 고양이(나비): 오버레이(빛 1·볼터치 2), `touch-action:none`
- 머리 톡톡 → `is-head`·하트 3개·스티커 3개·"야옹~ 기분 좋아냥!" TTS 일치 (1.4초 뒤 클래스 해제)
- 볼 찌르기 → `is-cheek`·발그레 opacity 0.9·"앗! 내 볼이 간질간질하냥!"
- 배 누르기 → `is-belly`·랩 `belly-bounce`·별 5개·이모지 6개·"까르르~ 배가 통통 튄다냥!" / 배 연타 5번에 TTS 추가 0건
- 머리 쓰담 드래그(마우스 포인터) → `is-head petting`·하트 2개 이상·머리 대사 1회, 손 떼면 `petting` 해제
- PIP(전면 카메라) 터치 → 반응 없음. 하단 하트 버튼 → `data-expr="heart"`·스티커 10 정상
- 6종 캐릭터 모두 오버레이 정상 + 머리 톡톡 대사/TTS 일치
- Gemini Live(가짜 WS): 프롬프트에 `[터치 반응 규칙]`·`[터치: 머리]`·`괄호 문구는 읽지 말고` 포함(기존 '나비'·'~냥' 유지)
  - 머리 터치 → 350ms 뒤 `[터치: 머리]` 전송 → `thinking` → "소민이가 내 머리 쓰다듬어 줬네! 기분 좋아~" 말풍선 → `listen`
  - 배 연타 5번 → `[터치: 배]` **1회** 전송(4초 쿨다운) · 4.2초 뒤 볼 → `[터치: 볼]` → "꺄아! 볼이 간질간질하냥!"
  - AI가 말하는 중 터치 → 즉시 `think`로 끊고 `[터치: 머리]` 전송 (barge-in)
- 서비스워커 캐시: `somin-magic-call-v6` 하나만 남음
- 기존 회귀: `tools/test_local.py` 통과(콘솔 0), `tools/test_ai_local.py` 통과(콘솔 0, `magic_accessory_shown`은 v5에서 사라진 `#soloAccessory`를 보는 옛 검사라 false), `tools/test_video_local.py` 통과(v5 기능 유지, 온라인 콘솔 0 · 오프라인 Google Fonts 1건은 v5와 동일한 알려진 것; `heart_shadow_glow`는 250ms box-shadow 전환 중간값 0.992를 읽은 타이밍 플레이크)

## 배포 URL 검증 (통과)
`tools/verify_live_touch.py` → `docs/screenshots/livev6_report.json`
- 서비스워커 `somin-magic-call-v6` 활성, 테마 탭 2종, 나비 영상 로딩 OK
- 머리 톡톡 → `is-head`·하트 3·"야옹~ 기분 좋아냥!"(말풍선=TTS) / 볼 → `is-cheek`·"냥! 볼을 콕 찌르면 부끄럽다냥!" / 배 → `is-belly`·`belly-bounce`·별 5·"냐하하! 배가 간질간질하냥!"
- 쓰담 드래그 → `is-head petting`·하트 2, 손 떼면 해제 / PIP 무반응
- 루비핑·별콩이·토토 머리 톡톡 대사·TTS 일치
- 오프라인 재로드: 홈·루비핑 영상 재생·머리 톡톡 반응("히힛! 소민이가 쓰담쓰담해 줬네, 행복해!") 정상
- Gemini Live(가짜 WS): `[터치: 머리]` 전송 → "소민이가 내 머리 쓰다듬어 줬네! 기분 좋아~" / 배 연타 5번 → `[터치: 배]` 1회
- **콘솔 에러: 온라인 0건** (오프라인 재로드 때 Google Fonts `net::ERR_FAILED` 1건 — v5와 동일한 오프라인 한정·기능 영향 없음)

대표 스크린샷 (`docs/screenshots/`):
- `livev6-01-cat-head.png` · `livev6-02-cat-cheek.png` · `livev6-03-cat-belly.png` · `livev6-04-cat-petting.png`
- `livev6-05-ruby-head.png` · `livev6-06-star-head.png` · `livev6-07-rabbit-head.png`
- `livev6-08-cat-ai-head.png` · `livev6-09-cat-ai-belly.png`

## 알려진 한계 / 남은 확인
- 실제 Gemini API 키를 넣은 실기기에서 터치 → AI 말 반응(실제 서버·음질·지연)은 가짜 WebSocket으로만 검증했다.
- 실기기(특히 iPhone Safari)에서의 쓰담 드래그 감도·하이톤 TTS 동시 재생은 사람이 직접 만져 봐야 확정된다.
- 눈꺼풀 감김은 3D와 달리 실사 영상에서 자연스럽게 구현되지 않아 빼고, 따뜻한 빛+볼 발그레+하트+머리 갸웃으로 "기분 좋아~"를 표현한다.
- 모드 B(아빠 비밀 요정) 소민이 화면의 캐릭터는 이번 터치 반응 범위에서 제외(기존 영상 재생·리모컨 그대로).
