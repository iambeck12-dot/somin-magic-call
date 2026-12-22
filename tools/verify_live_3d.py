# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(3D 멀티테마·목소리 톤 업그레이드)를 모바일 뷰포트(390x844)로 열어
테마 3종 전환 · 3D 캔버스 렌더링(요정/동물/동화) · 아빠 설정창 목소리 톤 선택 ·
실시간 AI 연결(가짜 WebSocket 주입)/폴백 · WebGL 미지원 2D 폴백 · 서비스워커 캐시 v4 ·
콘솔 에러 0건을 확인하고 대표 스크린샷을 docs/screenshots/에 저장한다."""
import json, os, re
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'docs', 'screenshots')
os.makedirs(SHOTS, exist_ok=True)
LIVE = "https://iambeck12-dot.github.io/somin-magic-call/"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
KEY = 'AIzaTESTKEY_abcdefghijklmnopqrstuvwx1234'
ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
        "--autoplay-policy=no-user-gesture-required", "--enable-unsafe-swiftshader"]
MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
def shot(p, name): p.screenshot(path=os.path.join(SHOTS, name))

HOOKS = """
try{
  window.__tts = [];
  if('speechSynthesis' in window){
    window.speechSynthesis.speak = function(u){ try{ window.__tts.push({text:u.text, pitch:u.pitch, rate:u.rate}); }catch(e){} };
  }
  window.__pcm = [];
  const AC0 = window.AudioContext || window.webkitAudioContext;
  if(AC0 && !AC0.prototype.__patched){
    AC0.prototype.__patched = true;
    const orig = AC0.prototype.createBufferSource;
    AC0.prototype.createBufferSource = function(){
      const n = orig.call(this);
      const s = n.start.bind(n);
      n.start = function(when){
        try{ window.__pcm.push({rate: n.playbackRate.value, dur: n.buffer ? n.buffer.duration : 0}); }catch(e){}
        return s(when);
      };
      return n;
    };
  }
}catch(e){}
"""

def solve_gate(p):
    t = p.locator('#dadQuestion').text_content()
    nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
    p.locator('#dadAnswer').fill(str(nums[0] + nums[1]))
    p.locator('#dadGateBtn').click(); p.wait_for_timeout(180)

def main():
    report = {'live_url': LIVE}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= A. 배포 URL — 키 없는 기기: 테마 3종·3D·목소리 톤·SW =================
        ctx = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx.add_init_script(HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[live][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[live][pageerror] {e}"))
        p.goto(LIVE, wait_until='load'); p.wait_for_timeout(1400)
        report['title'] = p.title()
        report['theme_tabs'] = p.locator('#themeTabs .theme-tab').count()
        report['theme_tab_labels'] = [t.inner_text().replace('\n', ' ').strip() for t in p.locator('#themeTabs .theme-tab').all()]
        report['fairy_names'] = [n.inner_text() for n in p.locator('.fairy-name').all()]
        report['no_file_input'] = p.locator('input[type=file]').count() == 0
        shot(p, 'live3d-01-home-fairy.png')

        # 서비스워커 캐시 v4 + Three.js 자산 캐시 확인
        try:
            p.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller", timeout=8000)
            report['sw_controller'] = True
        except Exception:
            report['sw_controller'] = False
        p.wait_for_timeout(800)
        sw = p.evaluate("(async () => { const keys = await caches.keys(); const out = {}; for(const k of keys){ const c = await caches.open(k); out[k] = (await c.keys()).map(r => r.url); } return out; })()")
        report['sw_caches'] = {k: [u for u in v if 'three' in u or 'index.html' in u] for k, v in sw.items()}
        report['sw_cache_v4'] = 'somin-magic-call-v4' in sw
        all_urls = sum(sw.values(), [])
        report['sw_cached_three'] = any('three@0.149.0/build/three.min.js' in u for u in all_urls)

        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(520)
        report['animal_names'] = [n.inner_text() for n in p.locator('.fairy-name').all()]
        report['animal_home_class'] = p.evaluate("document.getElementById('home').className")
        shot(p, 'live3d-02-home-animal.png')
        p.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p.wait_for_timeout(520)
        report['story_names'] = [n.inner_text() for n in p.locator('.fairy-name').all()]
        report['story_home_class'] = p.evaluate("document.getElementById('home').className")
        shot(p, 'live3d-03-home-story.png')

        # 동화 유니콘 3D + 하트·마법
        p.locator('.fairy-btn[data-fairy="unicorn"]').click()
        try:
            p.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=15000)
            report['unicorn_3d'] = True
        except Exception:
            report['unicorn_3d'] = False
        p.wait_for_timeout(900)
        report['unicorn_name'] = p.locator('#soloName').text_content()
        shot(p, 'live3d-04-unicorn-3d.png')
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(300)
        report['unicorn_heart_particles'] = p.evaluate("window.__s3d.pool.filter(x => x.life > 0 && x.heart).length")
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(600)
        report['unicorn_magic_crown'] = p.evaluate("window.__s3d.accKind === 'crown' && window.__s3d.accCrown.visible")
        shot(p, 'live3d-05-unicorn-magic.png')
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)

        # 동물 고양이 3D
        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="cat"]').click()
        p.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=15000)
        p.wait_for_timeout(900)
        report['cat_name'] = p.locator('#soloName').text_content()
        shot(p, 'live3d-06-cat-3d.png')
        p.locator('#soloDock [data-act="strawberry"]').click(); p.wait_for_timeout(500)
        report['cat_eat_started'] = p.evaluate("window.__s3d.eatStart > 0")
        shot(p, 'live3d-07-cat-strawberry.png')
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)

        # 요정 루비핑 3D + 아빠 설정창 목소리 톤(기본=요정 하이톤 → 아기톤 저장 → 새로고침 유지 → 요정 하이톤 복원)
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=15000)
        p.wait_for_timeout(900)
        report['ruby_3d'] = True
        shot(p, 'live3d-08-ruby-3d.png')
        p.locator('#soloBack').click(); p.wait_for_timeout(350)
        p.locator('#btnDadLock').click(); p.wait_for_timeout(200); solve_gate(p)
        report['tone_default_selected'] = p.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        report['tone_buttons'] = [b.inner_text().replace('\n', ' ') for b in p.locator('#dadTone .tone-btn').all()]
        shot(p, 'live3d-09-dad-tone.png')
        p.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p.wait_for_timeout(120)
        p.locator('#dadSave').click(); p.wait_for_timeout(350)
        report['tone_saved_baby'] = p.evaluate("localStorage.getItem('somin.voiceTone')")
        report['key_empty_after_save'] = p.evaluate("!localStorage.getItem('somin.geminiKey')")
        # 키 없는 기기 버튼 놀이 TTS: 아기톤 pitch 1.5
        p.evaluate("window.__tts.length = 0")
        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="dog"]').click(); p.wait_for_timeout(2300)
        tts = p.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
        report['tts_baby_last'] = tts[-1] if tts else None
        report['dog_greet_bubble'] = p.locator('#soloBubble').text_content()
        shot(p, 'live3d-10-dog-legacy-3d.png')
        p.locator('#soloBack').click(); p.wait_for_timeout(300)
        # 새로고침 → 테마(animal)·톤(baby) 유지 → 설정창에서 아기톤 선택 확인 후 요정 하이톤으로 복원
        p.reload(wait_until='load'); p.wait_for_timeout(900)
        report['reload_theme'] = p.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        p.locator('#btnDadLock').click(); p.wait_for_timeout(200); solve_gate(p)
        report['tone_restored_in_form'] = p.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        p.locator('#dadTone .tone-btn[data-tone="fairy"]').click(); p.wait_for_timeout(100)
        p.locator('#dadSave').click(); p.wait_for_timeout(350)
        report['tone_restored_fairy'] = p.evaluate("localStorage.getItem('somin.voiceTone')")
        p.evaluate("window.__tts.length = 0")
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="ruby"]').click(); p.wait_for_timeout(2300)
        tts2 = p.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
        report['tts_fairy_last'] = tts2[-1] if tts2 else None
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        ctx.close()

        # ================= B. 배포 URL + 가짜 Gemini WebSocket: 실시간 AI + 3D 상태 =================
        ctx2 = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        ctx2.add_init_script(HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); localStorage.setItem('somin.dailyNote', '양치 잘하기'); localStorage.setItem('somin.voiceTone', 'fairy'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[live-ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[live-ai][pageerror] {e}"))
        p2.goto(LIVE, wait_until='load'); p2.wait_for_timeout(700)
        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(450)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=10000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'thinking'", timeout=8000)
        p2.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=10000)
        p2.wait_for_timeout(150)
        report['ai_thinking_state_3d'] = p2.evaluate("window.__s3d.state")
        report['ai_thinking_ring'] = p2.evaluate("!!(window.__s3d.sparkRing && window.__s3d.sparkRing.visible)")
        shot(p2, 'live3d-11-cat-ai-thinking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
        p2.wait_for_timeout(280)
        report['ai_speaking_state_3d'] = p2.evaluate("window.__s3d.state")
        report['ai_speaking_mouth'] = round(p2.evaluate("window.__s3d.mouthSmooth"), 3)
        report['ai_speaking_particles'] = p2.evaluate("window.__s3d.pool.filter(x => x.life > 0).length")
        report['ai_speaking_bubble'] = p2.locator('#soloBubble').text_content()
        pcm = p2.evaluate("window.__pcm")
        report['ai_pcm_rate_fairy'] = pcm[0]['rate'] if pcm else None
        shot(p2, 'live3d-12-cat-ai-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        report['ai_listening_state_3d'] = p2.evaluate("window.__s3d.state")
        shot(p2, 'live3d-13-cat-ai-listening.png')
        n0 = p2.evaluate("window.__pcm.length")
        p2.locator('#soloDock [data-act="heart"]').click()
        p2.wait_for_function("window.__pcm.length > %d" % n0, timeout=6000)
        report['ai_heart_reply'] = p2.locator('#soloBubble').text_content()
        shot(p2, 'live3d-14-cat-ai-heart.png')
        setup = p2.evaluate("window.__gemini.setups[0]")
        pt = setup['systemInstruction']['parts'][0]['text']
        report['ai_cat_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['ai_cat_prompt_ok'] = ('나비' in pt) and ('~냥' in pt) and ('천천히 또박또박' in pt)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 동화 디노: 실시간 AI + 3D 말하기
        p2.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p2.wait_for_timeout(450)
        p2.locator('.fairy-btn[data-fairy="dino"]').click()
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=12000)
        p2.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=10000)
        p2.wait_for_timeout(280)
        report['ai_dino_state_3d'] = p2.evaluate("window.__s3d.state")
        shot(p2, 'live3d-15-dino-ai-speaking.png')
        report['ai_dino_voice'] = p2.evaluate("window.__gemini.setups[1].generationConfig.speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName")
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)
        ctx2.close()

        # ================= C. WebGL 미지원 → 2D SVG 폴백 =================
        ctx3 = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        ctx3.add_init_script(HOOKS)
        ctx3.add_init_script("(() => { const orig = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(t, ...a){ if(/webgl/i.test(t)) return null; return orig.call(this, t, ...a); }; })();")
        p3 = ctx3.new_page()
        p3.on('console', lambda m: errors.append(f"[live-nowebgl][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p3.on('pageerror', lambda e: errors.append(f"[live-nowebgl][pageerror] {e}"))
        p3.goto(LIVE, wait_until='load'); p3.wait_for_timeout(800)
        p3.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p3.wait_for_timeout(450)
        p3.locator('.fairy-btn[data-fairy="mermaid"]').click(); p3.wait_for_timeout(2400)
        report['nowebgl_mode3d_off'] = p3.locator('#soloFairyWrap.mode3d').count() == 0
        report['nowebgl_failed'] = p3.evaluate("window.__s3d.failed === true")
        report['nowebgl_svg_visible'] = p3.locator('#soloFairy svg').is_visible()
        report['nowebgl_greet'] = p3.locator('#soloBubble').text_content()
        shot(p3, 'live3d-16-nowebgl-2d-fallback.png')
        p3.locator('#soloDock [data-act="heart"]').click(); p3.wait_for_timeout(400)
        report['nowebgl_heart'] = p3.locator('#soloBubble').text_content()
        ctx3.close()

        # ================= D. AI 연결 실패 → 버튼 놀이 폴백(3D 유지) =================
        ctx4 = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        ctx4.add_init_script(HOOKS)
        ctx4.add_init_script("try{ localStorage.setItem('somin.geminiKey', 'AIzaFALLBACK_TEST_KEY_1234567890abcdef'); }catch(e){}")
        ctx4.add_init_script("window.__geminiMode = 'fail';")
        with open(FAKE, encoding='utf-8') as f:
            ctx4.add_init_script(f.read())
        p4 = ctx4.new_page()
        p4.on('console', lambda m: errors.append(f"[live-aifb][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p4.on('pageerror', lambda e: errors.append(f"[live-aifb][pageerror] {e}"))
        p4.goto(LIVE, wait_until='load'); p4.wait_for_timeout(800)
        p4.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p4.wait_for_timeout(450)
        p4.locator('.fairy-btn[data-fairy="dino"]').click()
        p4.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=6000)
        p4.wait_for_function("!document.getElementById('aiPill').classList.contains('show') && document.getElementById('soloBubble').textContent.length > 0", timeout=9000)
        p4.wait_for_timeout(500)
        report['aifail_3d_still_on'] = p4.locator('#soloFairyWrap.mode3d').count() == 1
        report['aifail_greet'] = p4.locator('#soloBubble').text_content()
        p4.locator('#soloDock [data-act="heart"]').click(); p4.wait_for_timeout(450)
        report['aifail_heart'] = p4.locator('#soloBubble').text_content()
        report['aifail_heart_particles'] = p4.evaluate("window.__s3d.pool.filter(x => x.life > 0).length")
        shot(p4, 'live3d-17-ai-fallback-3d.png')
        ctx4.close()

        browser.close()

    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'live3d_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
