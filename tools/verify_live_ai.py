# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(실시간 AI 요정 업그레이드)를 모바일 뷰포트(390x844)로 열어
아빠 설정창 · 키 없음 폴백 · (가짜 WebSocket으로) 실시간 AI 통화 흐름 · 콘솔 에러 0건을 확인한다."""
import json, os, re
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'docs', 'screenshots')
os.makedirs(SHOTS, exist_ok=True)
LIVE = "https://iambeck12-dot.github.io/somin-magic-call/"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
KEY = 'AIzaTESTKEY_abcdefghijklmnopqrstuvwx1234'
ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
def shot(p, name): p.screenshot(path=os.path.join(SHOTS, name))

def main():
    report = {'live_url': LIVE}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # A. 실제 배포 URL 그대로 — 키 없는 기기: 설정창 열기/닫기 + 기존 버튼 놀이 폴백
        ctx = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[live][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[live][pageerror] {e}"))
        p.goto(LIVE, wait_until='load'); p.wait_for_timeout(1000)
        report['title'] = p.title()
        report['home_has_lock_btn'] = p.locator('#btnDadLock').count() == 1
        report['ai_code_live'] = 'gemini-live-1' in p.content()
        # 제목 길게 누르기로 설정창
        box = p.locator('#homeTitle').bounding_box()
        p.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        p.mouse.down(); p.wait_for_timeout(2750); p.mouse.up(); p.wait_for_timeout(150)
        report['live_longpress_modal'] = p.locator('#dadModal.show').count() == 1
        shot(p, 'live-20-dad-gate.png')
        t = p.locator('#dadQuestion').text_content()
        nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
        p.locator('#dadAnswer').fill(str(nums[0] + nums[1])); p.locator('#dadGateBtn').click(); p.wait_for_timeout(200)
        report['live_dad_form_visible'] = p.locator('#dadForm').is_visible()
        report['live_dad_has_key_note_test'] = all(p.locator(s).count() == 1 for s in ['#dadKey', '#dadNote', '#dadTest', '#dadSave'])
        shot(p, 'live-21-dad-form.png')
        p.locator('#dadClose').click(); p.wait_for_timeout(150)
        report['live_modal_closed'] = p.locator('#dadModal.show').count() == 0

        # 키 없는 상태 → 기존 버튼 놀이(TTS) 폴백
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_timeout(1900)
        report['nokey_greet_bubble'] = p.locator('#soloBubble').text_content()
        report['nokey_no_ai_pill'] = p.locator('#aiPill.show').count() == 0
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(400)
        report['nokey_heart_bubble'] = p.locator('#soloBubble').text_content()
        shot(p, 'live-22-nokey-legacy.png')
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        report['nokey_back_home'] = p.locator('#home.active').count() == 1
        ctx.close()

        # B. 배포 URL + 테스트용 가짜 Gemini WebSocket 주입 → 실시간 AI 요정 통화 흐름
        ctx2 = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        ctx2.add_init_script(f"try{{localStorage.setItem('somin.geminiKey','{KEY}');localStorage.setItem('somin.dailyNote','양치 잘하기');}}catch(e){{}}")
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[live-ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[live-ai][pageerror] {e}"))
        p2.goto(LIVE, wait_until='load'); p2.wait_for_timeout(700)
        p2.locator('.fairy-btn[data-fairy="ruby"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=7000)
        report['ai_connecting_pill'] = p2.locator('#aiPillText').text_content()
        shot(p2, 'live-23-ai-connecting.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
        p2.wait_for_timeout(120)
        report['ai_speaking_pill'] = p2.locator('#aiPillText').text_content()
        report['ai_speaking_expr'] = p2.locator('#soloFairy svg').get_attribute('data-expr')
        report['ai_mouth_var'] = p2.evaluate("document.getElementById('soloFairy').style.getPropertyValue('--mouth-open')")
        report['ai_bubble'] = p2.locator('#soloBubble').text_content()
        shot(p2, 'live-24-ai-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        report['ai_listening_pill'] = p2.locator('#aiPillText').text_content()
        report['ai_listening_expr'] = p2.locator('#soloFairy svg').get_attribute('data-expr')
        shot(p2, 'live-25-ai-listening.png')
        p2.locator('#soloDock [data-act="strawberry"]').click()
        p2.wait_for_function("document.getElementById('soloBubble').textContent.indexOf('딸기') >= 0", timeout=5000)
        report['ai_strawberry_bubble'] = p2.locator('#soloBubble').text_content()
        shot(p2, 'live-26-ai-strawberry.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        setup = p2.evaluate("window.__gemini.setups[0]")
        report['ai_setup_model'] = setup['model']
        report['ai_setup_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['ai_setup_lang'] = setup['generationConfig']['speechConfig'].get('languageCode')
        report['ai_prompt_has_note'] = '오늘의 한 마디: 양치 잘하기' in setup['systemInstruction']['parts'][0]['text']
        report['ai_client_texts'] = p2.evaluate("window.__gemini.clientTexts")
        report['ai_mic_chunks'] = p2.evaluate("window.__gemini.audioChunks")
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2400)
        report['ai_back_home'] = p2.locator('#home.active').count() == 1
        report['ai_pill_hidden_after_end'] = p2.locator('#aiPill.show').count() == 0
        ctx2.close()
        browser.close()

    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'live_ai_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
