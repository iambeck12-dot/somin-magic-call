# 실시간 AI 요정 대화 업그레이드 — 배포·검증 기록 (2026-12-22)

- 저장소: https://github.com/iambeck12-dot/somin-magic-call (public)
- 배포 주소(변경 없음): **https://iambeck12-dot.github.io/somin-magic-call/**
- 배포 커밋: `434178f` (GitHub Pages 빌드 `built 434178f`), 앱 코드에 API 키 없음(새 키는 localStorage에만).

## 1) 로컬 E2E — 실시간 AI (`tools/test_ai_local.py` + `tools/fake_gemini_ws.js`, 결과 `tools/shots/ai_local_report.json`)

가짜 Gemini WebSocket을 주입해 실제 서버·실제 키 없이 확인:

| 항목 | 결과 |
|---|---|
| 홈 제목 2.5초 길게 누르기 → 아빠 설정창 / 🔒 버튼 존재 | 열림 / 있음 |
| 어른 확인 문제 틀린 답 → 차단, 맞는 답 → 설정 폼 | 통과 |
| 연결 테스트(성공 가짜 서버) | "✅ 연결 성공! 요정과 이야기할 수 있어요" |
| API 키 `type=password`, 저장 → localStorage(`somin.geminiKey`)·메모(`somin.dailyNote`) 저장, 모달 닫힘 | 통과 |
| 새로고침 후 요정 클릭 → 연결: 상태 표시 ✨ 요정 깨우는 중 → 💭 생각 중(표정 think) → 🗣️ 말하고 있어(표정 talk, `--mouth-open` 0.48) → 👂 듣고 있어(표정 listen) | 통과 |
| 말하는 중 말풍선에 출력 전사 표시("소민아! 안녕! 오늘도 만나서 반가워요.") | 통과 |
| 마이크 16kHz PCM 청크 전송 (`realtimeInput.audio`, `audio/pcm;rate=16000`) | 93청크 |
| 버튼 → `[버튼: 하트/딸기/춤/왕관/고양이 귀/응/아니]` 텍스트 전송 + AI 반응 말풍선("하트 받았어요! 와, 고마워 소민아!") | 8종 모두 통과 |
| setup 메시지 | `models/gemini-live-1`, `AUDIO`, voice `Aoede`, `languageCode ko-KR`, VAD(start HIGH/end LOW, prefix 300ms, silence 900ms), `activityHandling START_OF_ACTIVITY_INTERRUPTS`, input/output transcription, sessionResumption, contextWindowCompression |
| 시스템 프롬프트에 루비핑 캐릭터·버튼 규칙·`오늘의 한 마디: 양치 잘하기` 포함(2,361자) | 통과 |
| interrupted(끼어들기) → 재생 중지 + 듣는 중(listen) 복귀 | 통과 |
| 세션 재개: `newHandle` 저장 → 끊김 → 재연결 시 `sessionResumption.handle` 전송, 재인사 없음, 버튼 반응 계속 동작 | 통과 |
| 통화 끊기 → 홈 복귀, 상태 표시 숨김, WebSocket 닫힘 | 통과 |
| 연결 실패 폴백(가짜 서버 1007): `gemini-live-1` → `gemini-2.5-flash-native-audio-preview-12-2025`(languageCode 없음) 시도 후 기존 TTS 인사·하트 버튼 놀이로 전환 | 통과 |
| 연결 테스트 실패 배지 | "❌ 연결이 거절됐어요 (1007) — 키를 확인해 주세요" |
| 콘솔 에러 | **0건** |

## 2) 배포 URL 모바일 뷰포트(390×844) 직접 확인

### 2-1. 실시간 AI (`tools/verify_live_ai.py`, `docs/screenshots/live_ai_report.json`)
- 키 없는 실제 배포 URL: 제목 길게 누르기 → 설정창 → 어른 문제 → 설정 폼(키·메모·연결 테스트·저장 칸) → 닫기 모두 통과. 키 없이 루비핑 클릭 시 기존 TTS 인사("소민이에게 사랑을 보낼게요!")·하트("우와! 사랑 하트가 왔어요!") → 홈 복귀.
- 배포 URL + 가짜 WebSocket + localStorage 테스트 키: ✨ 요정 깨우는 중 → 🗣️ 말하고 있어(talk, mouth 0.43, 말풍선) → 👂 듣고 있어(listen) → 🍓 버튼 → "와! 딸기 고마워 소민아~" → 통화 끊기 → 홈. setup `models/gemini-live-1`·`Aoede`·`ko-KR`·오늘의 한 마디 포함, 마이크 27청크.
- 콘솔 에러 **0건**.

### 2-2. 기존 기능 회귀 (`tools/verify_live.py`, `docs/screenshots/live_report.json`)
- 홈 요정 3개, SW 1개, manifest, 혼자 놀이 인사·하트·마법·통화 끊기, 실제 PeerJS 방 열기(`준비 완료!`), 모드 A 스티커·왕관·함께 그리기, 모드 B 전환·리모컨 대사·직접 입력·종료 모두 통과, 콘솔 에러 **0건**.

## 3) 확인하지 못한 것 (실기기·실키 필요)
- **실제 Gemini API 키로 실제 서버와 통화해 본 것**: 테스트 환경에는 키가 없어 가짜 WebSocket으로만 검증함. 실기기에서 아빠가 키를 넣고 `🔌 연결 테스트` → 요정 클릭으로 확인 필요.
- 실제 폰 마이크/스피커 음질, 한국어 목소리(Aoede/Leda/Sulafat) 발음, 에코 캔슬 성능.
- 무료 티어 한도(`gemini-live-1` RPD 20/일, RPM 5, 동시 5세션)에서 장시간 대화 시 동작.

## 4) 꼭 알아 둘 주의(클로드 프로 검토)
- Gemini API 약관상 18세 미만 대상 앱은 허용되지 않을 수 있음(유료 포함) — 클로드 확인.
- 무료 등급은 입력이 품질 개선·사람 검토 대상이 될 수 있어 아이 목소리·이름을 보내는 용도로 부적절할 수 있음 — 사용자가 판단해 키 입력 여부 결정.
- 새 Gemini 키는 `AQ.Ab...` 형식(2026-05-28~), 예전 키는 `AIza...`. 같은 github.io 주소의 다른 앱도 localStorage를 읽을 수 있고, WebSocket 연결 실패 시 브라우저 콘솔에 키가 든 URL이 찍힐 수 있음 → 이 앱 전용 무료 키 사용 권장, 노출 시 AI Studio에서 폐기.

## 5) 스크린샷
- 배포 URL(390×844): `docs/screenshots/live-20-dad-gate.png`, `live-21-dad-form.png`, `live-22-nokey-legacy.png`, `live-23-ai-connecting.png`, `live-24-ai-speaking.png`, `live-25-ai-listening.png`, `live-26-ai-strawberry.png`
- 로컬 AI 흐름(같은 화면): `docs/screenshots/local-ai-01-dad-gate.png` … `local-ai-08-fallback.png`
- 기존 기능: `docs/screenshots/live-01-home.png` … `live-13-modeB-child-line.png`
