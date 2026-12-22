# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 실시간 AI 요정(Gemini Live) 로컬 검증.
가짜 WebSocket(tools/fake_gemini_ws.js)을 주입해 실제 서버 없이
설정창·setup 메시지·마이크 PCM 전송·24kHz 재생/상태·버튼 반응·재연결·폴백을 확인한다."""
import json, os, re, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8766
BASE = f"http://localhost:{PORT}/index.html"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
KEY = 'AIzaTESTKEY_abcdefghijklmnopqrstuvwx1234'
SHOT = lambda p, name: p.screenshot(path=os.path.join(SHOTS, name))

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]

def solve_gate(p):
    t = p.locator('#dadQuestion').text_content()
    nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
    p.locator('#dadAnswer').fill(str(nums[0] + nums[1]))
    p.locator('#dadGateBtn').click()
    p.wait_for_timeout(150)

def main():
    httpd = serve()
    errors = []
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= 1) 설정창 + 실시간 AI 통화 성공 경로 =================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, service_workers='block',
                                  permissions=['camera', 'microphone'])
        with open(FAKE, encoding='utf-8') as f:
            ctx.add_init_script(f.read())
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[ai][pageerror] {e}"))
        p.goto(BASE, wait_until='load'); p.wait_for_timeout(600)

        # 홈 제목 2.5초 길게 누르기 → 설정창
        box = p.locator('#homeTitle').bounding_box()
        p.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        p.mouse.down(); p.wait_for_timeout(2750); p.mouse.up()
        p.wait_for_timeout(150)
        report['longpress_opens_modal'] = p.locator('#dadModal.show').count() == 1
        report['lock_btn_exists'] = p.locator('#btnDadLock').count() == 1
        SHOT(p, 'ai-01-dad-gate.png')

        # 틀린 답 → 통과 못 함
        t = p.locator('#dadQuestion').text_content()
        nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
        p.locator('#dadAnswer').fill(str(nums[0] + nums[1] + 1))
        p.locator('#dadGateBtn').click(); p.wait_for_timeout(120)
        report['gate_wrong_err'] = p.locator('#dadGateErr').text_content()
        report['gate_form_hidden_after_wrong'] = p.locator('#dadForm').is_hidden()
        # 맞는 답 → 설정 폼
        solve_gate(p)
        report['gate_form_visible'] = p.locator('#dadForm').is_visible()
        p.locator('#dadKey').fill(KEY)
        p.locator('#dadNote').fill('양치 잘하기')
        p.locator('#dadTest').click()
        p.wait_for_function("document.getElementById('dadTestResult').textContent.includes('성공')", timeout=6000)
        report['dad_test_success'] = p.locator('#dadTestResult').text_content()
        report['dad_key_is_password'] = p.locator('#dadKey').get_attribute('type') == 'password'
        SHOT(p, 'ai-02-dad-form.png')
        p.locator('#dadSave').click(); p.wait_for_timeout(300)
        report['saved_key'] = p.evaluate("localStorage.getItem('somin.geminiKey')") == KEY
        report['saved_note'] = p.evaluate("localStorage.getItem('somin.dailyNote')")
        report['modal_closed_after_save'] = p.locator('#dadModal.show').count() == 0

        # 키가 코드/localStorage 밖으로 나가지 않는지(파일에 키 없음)는 별도 검사
        # 새로고침 후 유지 + 요정 클릭 → 실시간 AI 연결
        p.reload(wait_until='load'); p.wait_for_timeout(600)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=6000)
        report['connecting_pill'] = p.locator('#aiPillText').text_content()
        SHOT(p, 'ai-03-connecting.png')
        # setupComplete → thinking → greeting → speaking
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'thinking'", timeout=5000)
        report['thinking_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
        report['thinking_pill'] = p.locator('#aiPillText').text_content()
        SHOT(p, 'ai-05-thinking.png')
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=5000)
        p.wait_for_timeout(120)
        report['speaking_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
        report['speaking_pill'] = p.locator('#aiPillText').text_content()
        report['mouth_open_var_set'] = p.evaluate("document.getElementById('soloFairy').style.getPropertyValue('--mouth-open')")
        report['bubble_while_speaking'] = p.locator('#soloBubble').text_content()
        SHOT(p, 'ai-06-speaking.png')
        # 재생이 끝나면 듣는 중
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        report['listening_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
        report['listening_pill'] = p.locator('#aiPillText').text_content()
        SHOT(p, 'ai-04-listening.png')

        # 소민이 말 입력(전사) → 생각 중 → 턴 완료 → 듣는 중
        p.evaluate("window.__gemini.ws._emit({serverContent:{inputTranscription:{text:'오늘 유치원에서 그림 그렸어'}}})")
        p.wait_for_timeout(120)
        report['thinking_on_input'] = p.evaluate("document.getElementById('soloStage').dataset.aiState")
        p.evaluate("window.__gemini.ws._emit({serverContent:{turnComplete:true}})")
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=3000)

        # 버튼(하트) → [버튼: 하트] 텍스트 + AI 반응
        p.locator('#soloDock [data-act="heart"]').click()
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=3000)
        p.wait_for_timeout(100)
        report['heart_bubble'] = p.locator('#soloBubble').text_content()
        report['heart_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
        SHOT(p, 'ai-07-heart-reply.png')
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)

        # 나머지 버튼: 딸기 / 춤 / 마법(왕관→고양이 귀) / 응·아니
        def press_and_wait(sel, wait_ms=200):
            p.locator(sel).click(); p.wait_for_timeout(wait_ms)
            try:
                p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
            except Exception:
                pass
        press_and_wait('#soloDock [data-act="strawberry"]', 950)
        press_and_wait('#soloDock [data-act="dance"]', 250)
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(300)
        report['magic_accessory_shown'] = p.locator('#soloAccessory.show').count() == 1
        try: p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        except Exception: pass
        press_and_wait('#soloDock [data-act="magic"]', 250)
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        report['answer_pop_shown'] = p.locator('#answerPop.show').count() == 1
        p.locator('#answerPop [data-ans="yes"]').click(); p.wait_for_timeout(200)
        try: p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        except Exception: pass
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        p.locator('#answerPop [data-ans="no"]').click(); p.wait_for_timeout(200)
        try: p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        except Exception: pass

        texts = p.evaluate("window.__gemini.clientTexts")
        report['client_texts'] = texts
        report['button_texts_ok'] = all(any(tb in x for x in texts) for tb in ['[통화 시작]', '[버튼: 하트]', '[버튼: 딸기]', '[버튼: 춤]', '[버튼: 왕관]', '[버튼: 고양이 귀]', '[버튼: 응]', '[버튼: 아니]'])
        report['mic_audio_chunks'] = p.evaluate("window.__gemini.audioChunks")

        setup = p.evaluate("window.__gemini.setups[0]")
        prompt_text = setup['systemInstruction']['parts'][0]['text']
        report['setup_model'] = setup['model']
        report['setup_modalities'] = setup['generationConfig']['responseModalities']
        report['setup_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['setup_lang'] = setup['generationConfig']['speechConfig'].get('languageCode')
        report['setup_vad'] = setup['realtimeInputConfig']['automaticActivityDetection']
        report['setup_activity_handling'] = setup['realtimeInputConfig'].get('activityHandling')
        report['setup_has_transcriptions'] = ('inputAudioTranscription' in setup) and ('outputAudioTranscription' in setup)
        report['prompt_has_character'] = ('루비핑' in prompt_text) and ('[버튼: 하트]' in prompt_text)
        report['prompt_has_note'] = '오늘의 한 마디: 양치 잘하기' in prompt_text
        report['prompt_len'] = len(prompt_text)

        # interrupted(끼어들기) → 재생 중지 + 듣는 중
        p.evaluate("window.__geminiServerSay('하트가 반짝반짝!')")
        p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=3000)
        p.evaluate("window.__geminiInterrupt()")
        p.wait_for_timeout(120)
        report['interrupted_state'] = p.evaluate("document.getElementById('soloStage').dataset.aiState")
        report['interrupted_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')

        # 세션 재개: 핸들 저장 → 끊김 → 재연결(같은 핸들, 재인사 없음)
        p.evaluate("window.__geminiResumeHandle('HANDLE_TEST_1')"); p.wait_for_timeout(80)
        p.evaluate("window.__geminiDrop(1006)")
        p.wait_for_function("window.__gemini.setups.length >= 2", timeout=5000)
        p.wait_for_timeout(400)
        setup2 = p.evaluate("window.__gemini.setups[1]")
        report['resume_handle_sent'] = (setup2.get('sessionResumption') or {}).get('handle')
        report['regreet_count'] = sum(1 for x in p.evaluate("window.__gemini.clientTexts") if '[통화 시작]' in x)
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(300)
        try: p.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        except Exception: pass
        report['works_after_resume'] = sum(1 for x in p.evaluate("window.__gemini.clientTexts") if '[버튼: 하트]' in x) >= 2

        # 통화 끊기 → 홈 복귀 + AI 정리
        p.locator('#soloEnd').click(); p.wait_for_timeout(2400)
        report['end_back_home'] = p.locator('#home.active').count() == 1
        report['end_ai_pill_hidden'] = p.locator('#aiPill.show').count() == 0
        report['end_stage_state_cleared'] = p.evaluate("!document.getElementById('soloStage').dataset.aiState")
        report['end_ws_closed'] = p.evaluate("window.__gemini.ws ? window.__gemini.ws.readyState === 3 : true")
        ctx.close()

        # ================= 2) 연결 실패 → 기존 버튼 놀이 폴백 =================
        ctx2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx2.add_init_script("try{localStorage.setItem('somin.geminiKey','AIzaFALLBACK_TEST_KEY_1234567890abcdef');localStorage.setItem('somin.dailyNote','');}catch(e){}")
        ctx2.add_init_script("window.__geminiMode = 'fail';")
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[fb][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[fb][pageerror] {e}"))
        p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(600)
        p2.locator('.fairy-btn[data-fairy="star"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=5000)
        p2.wait_for_function("!document.getElementById('aiPill').classList.contains('show') && document.getElementById('soloBubble').textContent.length > 0", timeout=8000)
        p2.wait_for_timeout(300)
        report['fallback_models_tried'] = p2.evaluate("window.__gemini.setups.map(s => s.model)")
        report['fallback_2nd_no_lang'] = 'languageCode' not in p2.evaluate("window.__gemini.setups[1].generationConfig.speechConfig")
        report['fallback_pill_hidden'] = p2.locator('#aiPill.show').count() == 0
        report['fallback_stage_cleared'] = not p2.evaluate("!!document.getElementById('soloStage').dataset.aiState")
        report['fallback_greet_bubble'] = p2.locator('#soloBubble').text_content()
        SHOT(p2, 'ai-08-fallback.png')
        p2.locator('#soloDock [data-act="heart"]').click(); p2.wait_for_timeout(350)
        report['fallback_heart_bubble'] = p2.locator('#soloBubble').text_content()
        report['fallback_heart_expr'] = p2.locator('#soloFairy svg').get_attribute('data-expr')

        # 연결 테스트 실패 배지
        p2.locator('#soloBack').click(); p2.wait_for_timeout(300)
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(150)
        solve_gate(p2)
        p2.locator('#dadTest').click()
        p2.wait_for_function("document.getElementById('dadTestResult').textContent.includes('거절') || document.getElementById('dadTestResult').textContent.includes('❌')", timeout=6000)
        report['dad_test_fail'] = p2.locator('#dadTestResult').text_content()
        ctx2.close()

        browser.close()

    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'ai_local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
