# 소민이 마법 영상통화 — 3D 멀티 테마 업그레이드 AI 팀 기여 기록 (2026-12-22)

팀장(피클)이 브라우저(Playwright, 기존 Google 로그인 세션)로 세 AI에게 각자 특화 영역을 실제로 질문하고 받은 답변 요약.
질문 시각: 2026-12-22 22:19~22:30 KST (Gemini 22:19, ChatGPT 22:19, Claude 22:20 — index.html 첨부)

## 1) 🔍 제미나이 (gemini.google.com) — 테마 탭 홈 UI + Three.js SD 비율 3D 캐릭터 9종 + 상태 애니메이션 설계
대화: https://gemini.google.com/app/b15f7547397a2903

### 홈 테마 탭 (그림 중심 3탭)
- `role="tablist"` 탭 3개, 높이 56~60px(터치 타깃 44px 이상), 좌우 여백 16px·gap 8px → 탭 1개 약 114px.
- 상단 28~32px 둥근 배지 안 일러스트(🧚/🐾/🦄) + 하단 12px Jua 라벨(요정/동물/동화).
- 테마별 색(채택):
  - 요정: 배경 `#FFE4F1→#FFB7D5→#F48FB1`, 활성 `#FF69B4`/테두리 `#FFD166`, 텍스트 `#8A2458`
  - 동물: 배경 `#F3FFFC→#E2FBF4→#FFF0CF`, 활성 `#4ECDC4`/`#FFD166`, 텍스트 `#2C6E69`
  - 동화: 배경 `#F6F1FF→#D9C8FF→#8E74D6`, 활성 `#9B7EF2`/`#FFD166`, 텍스트 `#4C358C`
- 탭 활성 피드백: `translateY(-2px) scale(1.03)` + `box-shadow 0 6px 16px rgba(138,36,88,.16)` (200ms, 스프링 이징).
- 그리드 전환: 새 패널 `cellIn` 260ms + 버튼별 `stagger 45ms`; `:active scale(.95)`.

### 3D 캐릭터 9종 명세 (채택한 수치)
- 공통 월드: 전체 높이 H=2.2, 머리 지름 ≈0.48H(1.05), 몸통 0.26H(0.55~0.60), 발 0.14H(0.28~0.34), 카메라 fov 35 / z 5.6(여유 확보), 포커스 y≈1.10.
- 공통 파츠: 눈 Sphere+하이라이트, 볼터치 납작 Sphere, 입은 scale.y 가변 Sphere(음량 연동).
- 캐릭터별 파츠·색(모두 기본 geometry 조합 + 압출 하트/별):
  - 루비핑: 양갈래 Sphere×2, 하트 더듬이(하트 압출+기둥), Cone 원피스, 납작 Sphere 날개, Capsule 발. `#FF85B3 #FFD1E3 #FFD166 #FFFFFF`
  - 별콩이: 별핀 Octahedron, 별 날개, Cone 치마. `#FFE066 #FFF3BF #FF70A6 #7CE0F9`
  - 리보미: 생머리 Sphere 패널, 대형 리본 2구+knot, Cone 튜닉. `#C4A4F5 #E4D6FF #FF85B3 #FFD166`
  - 나비(고양이): Cone 고양이 귀×2+분홍 안쪽, 하늘색 리본(챗GPT 콘셉트 반영 `#7CE0F9`), 이마 줄무늬, 수염 얇은 Cylinder×4, 구슬 꼬리. `#FFB36B #FFF6EA #FF85B3 #6D597A`
  - 콩이(강아지): 처진 귀 Capsule/Sphere×2, 눈 주변 반점, 콩 모양 코, 목걸이 Torus, 짧은 꼬리. `#D4A373 #FAEDCD #4A3525 #FF69B4`
  - 토토(토끼): 긴 귀×2(안쪽 분홍), 솜꼬리 Sphere, 노란 리본, 길쭉한 발. `#FF9EBB #FFE5EC #FFFFFF #FFD166`
  - 유니(유니콘): 황금 Cone 뿔 + Torus 나선 링 2겹, 무지개 갈기 Sphere 7구(정면에서 보이게 얼굴 옆 배치), Cone 꼬리. `#F3E8FF #B79CF5 #FFD166 #7CE0F9`
  - 마리(인어공주): 웨이브 머리 Sphere 군집, 조개 왕관(Cone)+진주, 상체+진주 목걸이, 아래로 좁아지는 Cone 인어 꼬리+지느러미 Cone×2. `#FF758F #7CE0F9 #A8F0E6 #FFD166`
  - 디노(공룡): 주둥이 Sphere, 등뿔 Cone×5, 통통 배, 굵은 Cone 꼬리. `#7ED957 #D8F8C4 #FFD166 #4A7C59`

### 상태별 애니메이션 수치(채택)
| 상태 | 수치 |
|---|---|
| 듣기 | `y += sin(2πt/2.4)*0.06`, 고개 `rot.z = sin(2πt/1.8)*0.08rad` |
| 생각 | 고개 `rot.x=-0.14rad`, `rot.y=sin(2πt/1.6)*0.22`, 눈 scale.y 0.65, 반짝이 링 `rot.y += 3.2*dt` |
| 말하기 | `v_smooth = lerp(v, 1-exp(-18·dt))`, 입 `scaleY = 0.25 + v*2.15`, 몸 바운스 `v*0.09*|sin(2πt/0.45)|`, `v>0.35`이면 0.35s 간격 하트·별 파티클 |
| 춤추기 | 주기 0.72s 좌우 기울기 0.18rad + 점프 0.20 |
| 딸기 | 1.8s: 0~0.6 접근 / 0.6~1.2 입 최대 / 1.2~1.8 볼 1.22배 → 파티클 상승 0.85u/s |
| 마법 | 0~0.4s 360° 스핀 + scale 1→1.15→1, 왕관·고양이 귀 0.35s 탄성 등장, 3D 왕관은 머리 위 y+0.50 |

### 60fps 성능 팁(채택)
- geometry·material 공용 캐시 재사용, MeshLambertMaterial + HemisphereLight 1 + DirectionalLight 2, 그림자 끔,
  `setPixelRatio(min(dpr, 1.75))`, 파티클은 하트/별 공용 지오메트리 28개 풀(재사용), `webglcontextlost` 시 2D SVG 폴백.

## 2) 💡 챗GPT (chatgpt.com) — 동물 3종·동화 3종 5살 눈높이 성격·말투 시스템 프롬프트와 버튼 대사
대화: https://chatgpt.com/c/6b2a78b1-0770-83ec-b9e6-5998ebd43a4b

- 6종 시스템 프롬프트([캐릭터 설정]/[말투와 성격]/[대화 규칙]/[버튼 반응 규칙]/[오늘의 한 마디]/[안전 규칙]/[음성 대화 최종 규칙])를 받아 `FAIRY_AI_PROMPTS`에 그대로 반영(앱 공통 규칙에 맞춰 '오늘의 한 마디'는 프롬프트 끝에 붙는 형식으로 정리).
  - 나비(고양이): 새침+애교, "~냥"을 가끔. 우유빛 크림+하늘색 리본·분홍 발바닥.
  - 콩이(강아지): 활발+충직, "~멍"을 가끔. 크림색+통통한 귀·콩 모양 코·꼬리 흔들면 반짝.
  - 토토(분홍 토끼): 수줍+다정, "깡충/토토" 표현. 긴 귀·복숭아 볼·작은 리본.
  - 유니(아기 유니콘): 용감+꿈 많은 모험가. 무지개 갈기·마법 뿔.
  - 마리(아기 인어공주): 포근+호기심. 조개 왕관·진주빛 비늘 꼬리.
  - 디노(아기 공룡): 씩씩+먹보, "쿵쿵/~르르". 작은 등뿔·통통한 배.
- 버튼별 반응 예시 대사([버튼: 하트/딸기/춤/왕관/고양이 귀/응/아니])와 버튼 놀이용 짧은 대사(인사·칭찬·양치·잠자리·작별 각 2개)를 받아 `DIALOGUES` 6종에 반영.
- 추천 목소리 톤: 나비=새침한 아기 여자 목소리, 콩이=밝은 아기 목소리, 토토=부드러운 여자아이, 유니=맑은 요정 하이톤, 마리=잔잔한 여자 목소리, 디노=귀여운 꼬마 남자아이 → Gemini Live 음성 배정: 나비 `Leda`, 콩이 `Aoede`, 토토 `Sulafat`, 유니 `Kore`, 마리 `Sulafat`, 디노 `Puck`.
- 챗GPT가 함께 제안한 '버튼은 고정 대사 우선, 실시간 대화는 Gemini Live로 분리' 구조는 기존 앱 방식(AI 통화 중에는 [버튼: …] 텍스트로 AI가 반응, 키 없으면 고정 대사 TTS)을 그대로 유지.
- '캐릭터별 친밀도' 아이디어는 이번 범위 밖이라 넣지 않음.

## 3) 💻 클로드 프로 (claude.ai) — Three.js 통합 어댑터·Web Audio 피치업·목소리 톤 설정 코드 설계/검토
대화: https://claude.ai/chat/849ee391-8804-3aa8-9b7c-f05150981bd8 (index.html 첨부, 임시 사본에 스케치를 붙여 데스크톱 브라우저로 직접 시험)

채택·반영한 핵심:
- **Three.js 버전**: `three@0.149.0/build/three.min.js` 권장(r160 전역 빌드는 콘솔 경고, r161부터 전역 빌드 없음). → 채택.
- **캔버스 위치**: `#soloFairy` 안이 아니라 `#soloFairyWrap`의 형제로 두어야 `innerHTML` 교체에 지워지지 않음. → 채택(`canvas#solo3d`).
- **표정 전달 통로**: dataset.expr을 직접 쓰는 3곳(setExpr, 2.8초 복귀 타이머, aiApplyExpr) 모두 3D 상태(`s3d.expr`)에도 전달해야 함. → 채택.
- **수명**: 렌더러 1개 재사용, 캐릭터 전환 시 이전 char 제거, 숨겨진 화면에서는 크기 0 → `ResizeObserver`로 wrap 크기 관찰해 `setSize(w, h, false)`. → 채택.
- **WebGL 폴백**: WebGL이 없으면 Three.js가 직접 console.error를 내므로 먼저 `getContext('webgl2')||getContext('webgl')`로 확인하고 성공한 context를 렌더러에 넘김. `webglcontextlost`에서 dead 처리 후 2D 전환. → 채택(콘솔 에러 0건에 필수).
- **피치 업 핵심**: `node.playbackRate.value = rate`를 start() 전에, `nextStartTime += buf.duration / rate`(나누지 않으면 청크마다 무음이 생김 — 클로드 실측 1.22배·200ms 청크 5개에서 144ms 공백 → 나누면 0ms). `scheduleListeningAfterDrain()`은 수정 불필요. Analyser는 배속 후 소리를 읽어 입모양 자동 일치, fftSize 256→512로 떨림 완화. → 채택.
- **톤 표(채택)**: 기본 base `1.0` / TTS pitch 1.3, 아기 baby `1.14`(+2.3반음) / TTS pitch 1.5, 요정 fairy `1.22`(+3.4반음) / TTS pitch 1.7. 상시 상한 1.22(1.3은 장난용) → 3단계만 넣음. 1.14배 이상이면 프롬프트에 "조금 천천히 또박또박 말해 주세요" 추가. → 채택.
- **톤 저장**: 숫자가 아니라 ID를 `localStorage 'somin.voiceTone'`에 저장, 키 없음·잘못된 값이면 기본값. `saveAiConfig`는 키 지우기에서도 불리므로 톤은 별도 함수로 → 채택(`saveVoiceTone`/`loadVoiceTone`, 기본값 `fairy` = 요정 하이톤).
- **기존 버그**: `soloEndCall()`의 1.9초 종료 타이머가 취소되지 않아 종료→뒤로→다른 친구 빠른 클릭 시 새 통화가 끊길 수 있음 → `state.solo.endTimer`로 저장해 `closeSolo()`·`openSolo()`에서 해제. → 채택.
- **9종 확장 함정**: `DIALOGUES`·`FAIRY_AI_PROMPTS`에 새 키 없으면 TypeError/자기소개 오류, `fairyMarkup`은 모르는 키를 리보미로 그림 → 6종 모두 대사·프롬프트·2D 마크업 추가로 해결. 홈에 9명을 한 번에 넣지 않고 테마 탭으로 3명씩 보여 390×844에 맞춤.
- **회귀 체크리스트**(AI 상태 기계·PeerJS 모드 A/B·서비스워커·콘솔 0)대로 `tools/test_local.py`, `tools/test_ai_local.py`, `tools/test_3d_local.py`에서 확인.
- 서비스워커: Three.js CDN을 `sw.js` v4 ASSETS에 추가(기존처럼 `Promise.allSettled`로 개별 실패 허용). 클로드는 `vendor/` 동봉을 권했지만 이번 요구사항은 "Three.js(CDN)"이라 CDN+캐시 유지.

## 4) 🧚 피클 — 취합·구현·배포·검증
- `index.html`: 테마 탭 3개(요정/동물/동화)·테마별 배경·그리드 전환 애니메이션, 9종 2D 폴백 일러스트(`critterMarkup`), Three.js 3D 렌더러(`build3dChar`/`tick3d` — 9종 SD 캐릭터, 상태 4종+춤·딸기·마법, 3D 하트/별 파티클 풀, 3D 왕관·고양이 귀, 반짝이 링), Web Audio 피치업(playbackRate+스케줄 나눗셈), TTS 피치(톤별), 아빠 설정창 목소리 톤 3단계(`somin.voiceTone`), 기존 키 호환.
- `sw.js`: 캐시 `somin-magic-call-v4`, Three.js CDN 자산 추가.
- '내 폰에서 이미지 직접 불러오기'는 넣지 않음(파일 입력 0개 확인).
- `tools/test_3d_local.py`(로컬 E2E), `tools/verify_live_3d.py`(배포 URL 검증) 추가, 기존 테스트로 회귀 확인.
