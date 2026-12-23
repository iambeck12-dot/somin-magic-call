# AI 기여 정리 — 행동·표정 영상 8종·동적 이름 호칭 (2026-12-23)

| 담당 | 기여 |
|---|---|
| 제미나이 | 행동 카테고리 8종(affection·blep·sneeze·kiss·pout·laugh·peekaboo·yummy)과 터치 존(머리·코·볼·배) 설계, 크로스페이드 2중 video 전환 UI |
| 챗GPT | 6종 캐릭터별 8가지 행동 생성 프롬프트(아동 안전 규칙에 맞춘 손키스→윙크+손하트 대체), 이름을 묻는 간단 인사 문구, 삐짐·까꿍 TTS 대사, 동적 호칭 규칙 |
| 클로드 프로 | Gemini Live functionCalling(`set_expression`/`set_caller_name`) 구조·`toolResponse`·받침 판별 호칭·입력 전사 백업·매니페스트 폴백·서비스워커 v7 검토 |
| 피클 | 영상 48개 중 9개 생성·ffmpeg 최적화(720×1280·24fps·4초·무음·408~578KB)·코드 조립·매니페스트·로컬 E2E·배포 |

※ 영상 39개는 계정 사용량 한도로 중단되어 오전 4시 리필(또는 초기화 티켓) 후 `tools/gen_moods.py`로 이어서 생성합니다.
