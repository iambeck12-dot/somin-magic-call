# 소민이 마법 영상통화 — 실시간 AI 요정 대화 업그레이드 AI 팀 기여 기록 (2026-12-22)

팀장(피클)이 브라우저(Playwright, 기존 Google 로그인 세션)로 세 AI에게 각자 특화 영역을 실제로 질문하고 받은 답변 요약.
질문 시각: 2026-12-22 21:50~22:01 KST (Gemini 21:50, ChatGPT 21:51, Claude 21:51)

## 1) 🔍 제미나이 (gemini.google.com) — UI/UX·캐릭터 애니메이션 + Live API 스펙
대화: https://gemini.google.com/app/68131d8ece465cbf

### 실시간 음성 통화 상태별 애니메이션
- 요정 SVG 컨테이너에 상태 클래스(`state-listening` / `state-thinking` / `state-speaking`)만 토글하는 방식 제안.
- 색: 기존 팔레트와 어울리게 `#FF69B4`(핫핑크), `#FFB6C1`, `#FFF0F5`, `#FFD700`(골드).
- (a) 듣는 중: 고개 좌우로 살짝 기울기(`headTilt` ±3deg, 2.8s), 입은 작게 벌린 미소, 바깥으로 퍼지는 핑크→골드 링 파동(`pulseRing` 1.8s).
- (b) 생각하는 중: 반짝이 3개가 시차를 두고 점멸(`twinkle`, 0.4s 간격), 몸 살랑살랑, 볼터치 강조.
- (c) 말하는 중: 입 모양 `lipSync`(scaleY 0.45↔1.2, 0.36s), 경쾌한 바운스(`happyBounce` 0.7s), 반짝이 계속 점멸.
  - 팁: **AnalyserNode로 실제 출력 음량(rms)을 계산해 입 scaleY에 직접 매핑**하면 CSS 반복보다 훨씬 자연스러운 립싱크.
- (d) 아빠 전용 숨김 설정창: 1) 2단계 잠금(제목 2.5초 길게 누르기 + 어른 확인 문제: 간단한 사칙연산), 2) 모달은 `rgba(74,44,59,.55)`+blur 배경, `#FFF0F5` 카드·`#FFB6C1` 테두리·`border-radius:24px`.
  - API 키는 `type="password"` + 눈 토글, localStorage 저장, 연결 테스트는 WebSocket 핸드셰이크(setup → setupComplete)만 해보고 즉시 종료.
  - '오늘 요정이 꼭 해줬으면 하는 한 마디'는 textarea로 받아 통화 시작 시 systemInstruction 뒤에 자동으로 붙임.
- Web Audio 주의: 마이크 기본 샘플레이트(44.1/48kHz)는 다르므로 AudioWorklet 안에서 16kHz로 다운샘플 후 Int16 변환; 24kHz 출력은 `nextStartTime` 기준 스케줄링; iOS는 사용자 제스처 안에서 `audioContext.resume()`; `echoCancellation/noiseSuppression/autoGainControl` 켜기.
- [제미나이가 불확실로 표시한 부분] 2026년 12월 무료 티어 모델명/한도 — 피클이 공식 문서로 확인함(아래 '공식 문서 확인' 참고).

### 공식 문서로 확인한 Gemini Live API 스펙 (2026-12-22, aistudio.google.com/docs)
- 엔드포인트: `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=API_KEY`
- 무료 티어 가능 모델: `gemini-live-1`(권장, BidiGenerateContent 지원, 무료 RPM 5·RPD 20·동시 5세션) / `gemini-2.5-flash-native-audio-preview-12-2025`(무료).
- setup: `model:"models/gemini-live-1"`, `generationConfig:{responseModalities:["AUDIO"], speechConfig:{voiceConfig:{prebuiltVoiceConfig:{voiceName}}, languageCode:"ko-KR"}}`, `systemInstruction`, `inputAudioTranscription:{}`, `outputAudioTranscription:{}`, `realtimeInputConfig.automaticActivityDetection{LOW/HIGH...}`, `sessionResumption:{}`, `contextWindowCompression:{slidingWindow:{}}`.
- 입력: `realtimeInput.audio.{data: base64(Int16LE), mimeType:"audio/pcm;rate=16000"}`, 텍스트: `realtimeInput.text` 또는 `clientContent.turns[{role:"user",parts:[{text}],turnComplete:true}]`.
- 출력: `serverContent.modelTurn.parts[].inlineData`(24kHz PCM), `outputTranscription`/`inputTranscription`, `interrupted`, `generationComplete`, `turnComplete`; `setupComplete` 전에는 아무것도 보내면 안 됨.
- 세션: 오디오 전용 무압축 15분(압축 시 무제한), 연결 수명 약 60분(GoAway), 120초 클라이언트 무활동 시 1008 종료 → 마이크 스트림을 계속 보내면 됨.

## 2) 💡 챗GPT (chatgpt.com) — 요정 3종 5살 눈높이 시스템 프롬프트
대화: https://chatgpt.com/c/6b2a721d-9bc8-83ec-94a0-64a72d83f4a4

- 요정별 완성 프롬프트 3종(루비핑·별콩이·리보미)을 작성해 그대로 `index.html`의 `FAIRY_AI_PROMPTS`에 반영.
- 공통 구조: [캐릭터 설정] → [말투와 성격] → [대화 규칙] → [버튼 반응 규칙] → [오늘의 한 마디] → [안전 규칙] → [음성 대화 최종 규칙].
- 핵심 규칙: 다정한 존댓말('소민아'), 한 번에 1~2문장·한 문장 25~60자, 맞장구→공감/칭찬→짧은 질문 하나, 말 끝까지 기다리기, 같은 표현 반복 금지, 이모지·괄호 지문 금지(음성).
- 요정별 개성: 루비핑(다정·사랑 표현·하트 마법), 별콩이(신남·장난기·'반짝반짝/짜잔'), 리보미(포근·차분·마음부터 들어주기).
- 버튼 반응: `[버튼: 하트/딸기/춤/왕관/고양이 귀/응/아니]` 메시지마다 예시 대사와 규칙 — "버튼을 눌렀다는 사실은 설명하지 않는다".
- `오늘의 한 마디:`가 프롬프트 끝에 붙으면 자연스러운 순간에 한 번만 꺼내고 잔소리·반복 금지, 없으면 지어내지 않기.
- 안전: 무섭거나 폭력적·성인 내용 금지, 개인정보(이름·주소·전화번호·학교) 묻지 않기, 아프거나 다쳤다면 아빠·엄마에게 말하라고 다정하게, 모르는 건 모른다고, 소민이를 다그치지 않기.
- 앱에서 챗GPT 프롬프트 뒤에 `[실시간 음성 통화 규칙]`(한국어만, `[통화 시작]`이면 인사, `[버튼: ...]` 즉시 반응, 조용하면 재촉하지 않기)을 추가하고, 설정창의 '오늘의 한 마디'를 `오늘의 한 마디: …`로 붙임.

## 3) 💻 클로드 프로 (claude.ai) — 코드 설계·검토
대화: https://claude.ai/chat/d2cb317b-8a40-3a81-b90e-2b1af33d4d0a
(긴 코드 작성·자체 모의 테스트(40개 중 39개 통과)를 진행하던 중, 사용자 일정으로 중단하고 공식 문서 확인 핵심만 짧게 받음. 클로드가 만든 패치는 사용하지 않고 피클이 직접 구현·검증함.)

클로드가 확인해 준 핵심:
- **엔드포인트·모델**: `...BidiGenerateContent?key=…` + `models/gemini-live-1`(무료 등급 있음), 예비 모델 `gemini-4-live`.
- **setup**: `generationConfig.responseModalities:["AUDIO"]`, `speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName`; (레거시 네이티브 오디오 모델은 languageCode 미지원 → 피클은 공식 문서대로 `gemini-live-1`에만 `languageCode:'ko-KR'` 적용). VAD `silenceDurationMs` 권장 500~800(어린이는 900으로 여유 있게). 세션: `sessionResumption:{}` + `newHandle` → 다음 연결 `handle`, `contextWindowCompression:{slidingWindow:{}}`.
- **입력 함정**: `audio/pcm;rate=16000` 리틀엔디언 Int16 base64 → `realtimeInput.audio`(`mediaChunks`는 폐기 예정), `setupComplete` 전 전송 금지, 수신이 Blob일 수 있음.
- **출력 함정**: 24kHz 청크 이어 붙여 예약 재생, 모든 parts 처리, `interrupted`면 예약된 소리 모두 중지·큐 비우기, AudioContext는 터치 순간에 생성.
- **키**: AI Studio는 이제 `AQ.` 키만 발급 → `AIza` 형식 검사 금지(피클: 둘 다 허용하도록 수정). localStorage는 같은 `github.io` 주소(iambeck12-dot.github.io)의 다른 페이지도 읽을 수 있고, WebSocket 실패 시 브라우저 콘솔에 키가 든 URL이 찍힐 수 있음 → 전용 무료 프로젝트 키 사용·노출 시 폐기.
- **⚠ 약관·무료 등급 주의(중요)**: 클로드가 Gemini API 약관을 확인해 "18세 미만을 대상으로 하거나 그들이 쓸 가능성이 큰 앱은 Gemini API 약관상 금지(유료도 동일)"라고 지적함. 또한 무료 등급은 입력·응답이 사람의 검토 대상이 될 수 있고 개인정보를 넣지 말라고 안내하므로, 아이 목소리·이름을 보내는 이 용도에 부적절할 수 있음. → 아빠(사용자)가 키를 넣기 전에 이 점을 알고 선택해야 함. (피클은 이 앱을 아이용으로 강제하지 않으며, 키를 넣지 않으면 기존 버튼 놀이만 동작함.)
- **폴백 체크리스트**: 키 없음·키 오류·오프라인·마이크 거부는 바로 버튼 놀이로, 끊김은 재접속 후 버튼 놀이로, 인사 중복 방지, 마이크·타이머 정리.

## 4) 🧚 피클 — 취합·구현·배포·검증
- `index.html`에 아빠 전용 설정 모달, AI 상태(듣는 중/생각 중/말하는 중) 표정·입모양·반짝이·링·점 애니메이션, AudioWorklet(ScriptProcessor 폴백) 16kHz PCM 캡처, 공유 AudioContext 24kHz PCM 스케줄 재생+Analyser 립싱크, Gemini Live WebSocket 세션(모델 폴백·interrupted·goAway·세션 재개·재연결 실패 시 버튼 놀이 폴백) 구현.
- 요청하지 않은 범용 기능은 넣지 않고 기존 혼자 놀이·PeerJS 얼굴통화(모드 A)·비밀 요정 리모컨(모드 B)·PWA를 그대로 유지(기존 로컬·라이브 테스트 통과).
- `tools/fake_gemini_ws.js` + `tools/test_ai_local.py`(로컬), `tools/verify_live_ai.py`(배포 URL)로 검증.
