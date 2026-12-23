# AI 팀 기여 기록 — 캐릭터 터치 반응 v6 (2026-12-23)

소민이 마법 영상통화 앱(실사 영상 6캐릭터)에 부위별 터치 반응을 추가하며 세 AI에 실제 브라우저 로그인 세션으로 질문·답변을 받아 반영했습니다.

| AI | 대화 | 받은 것 → 반영 |
|---|---|---|
| 🔍 제미나이 | https://gemini.google.com/app/1001b698645db756 | 실사 영상 위 오버레이 요령(반투명·블러·블렌딩), 볼터치 `radial-gradient + blur(6px) + multiply`, 배 통통 점프 680ms(0→22% scale(1.04,.955)→55% translateY(-18px)→100%), 별·반짝이 방사 640ms, 하트 하늘로 상승. → `.blush`·`.heart-pop`·`.touch-star`·`bellyBounce` CSS에 반영 |
| 💡 챗GPT | https://chatgpt.com/c/6b2b8d97-ddb0-83ec-a088-f129935bdbda | 6캐릭터×머리·볼·배 각 2개, 총 36개 5살 눈높이 대사(나비 "야옹~ 기분 좋아냥!" / 콩이 "멍멍! 소민이가 쓰담쓰담해 줬다멍!" / 토토 "깡충~ 소민이가 쓰담해 줘서 행복해!" / 루비핑 "히힛! 소민이가 쓰담쓰담해 줬네, 행복해!" 등), 머리 추임새(히힛!·반짝!·에헤헤!·냥~·멍!·깡충!), Gemini Live `[터치 반응 규칙]`. → `TOUCH_LINES`·`AI_EXTRA_RULES`에 그대로 반영 |
| 💻 클로드 프로 (Opus 5.6) | https://claude.ai/chat/a148fb44-2f2e-3a3d-8896-92a6a7dbe9c9 | pointer 이벤트만 사용, `touch-action:none`, 마지막 손가락 우선, pointercancel/lostpointercapture/visibilitychange 정리, 쓰담 전환 16px·탭 ≤600ms·하트 36px/120ms·같은 부위 FX 350ms, AI 전송 350ms 디바운스·최대 1초·쿨다운 4초, TTS 쿨다운 2.5초, 점프는 `.char-frame` 대신 `#soloFairyWrap`에(사파리 둥근 모서리 깨짐 방지), 실사 영상 눈꺼풀 패치 오버레이 비권장. → `TOUCH_T` 수치·`touchBind()`·`touchQueueSay()`·`bellyBounce()`에 반영 |
| 🐾 피클 | — | 저장소 확인, 캐릭터별 얼굴·볼 위치 측정(`TOUCH_ZONES`), 구현·테스트(`tools/test_touch_local.py`, `tools/verify_live_touch.py`)·서비스워커 v6·배포 |

## 반영 중 바꾼 점 (제미나이안 → 실제 화면)
- **눈꺼풀 오버레이**: 제미나이의 반투명 피부톤 눈꺼풀 CSS를 먼저 구현해 실사 영상에 얹어 보니, 영상 속 얼굴이 움직여 눈 위에 색종이를 붙인 것처럼 어긋났습니다(클로드 프로도 같은 이유로 비권장). 그래서 눈꺼풀 패치는 빼고 **얼굴 전체에 따뜻한 빛(radial glow) + 양 볼 발그레 + 하트가 뿅뿅 + 머리 갸웃(headNod·petSway)**으로 "기분 좋아~" 반응을 표현했습니다. (영상 루프 자체에 자연스러운 눈 깜빡임이 들어 있음)
- **볼 위치**: 일반 비율(제미나이·클로드 제안) 대신 6캐릭터 720×1280 영상에서 눈·볼 위치를 직접 측정해 `TOUCH_ZONES`에 캐릭터별 %로 저장했습니다.
- **배·머리 연타**: AI가 말하는 도중 매 터치를 보내면 말이 계속 끊겨서, 화면 반응은 즉시(350ms 간격) 보여 주고 말/AI 전송은 350ms 묶음 + 4초 쿨다운(키 없는 TTS는 2.5초)으로 제한했습니다.
