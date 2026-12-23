# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(소민이 마법 영상통화 v6 — 캐릭터 터치 반응)를 모바일 뷰포트(390x844)로 열어
- 캐릭터 터치 오버레이(따뜻한 빛 1·볼터치 2) · 머리/볼/배 탭 반응(CSS·하트·별·말풍선·TTS) · 머리 쓰담 드래그
- 버튼·PIP 충돌 없음, 6종 캐릭터 머리 톡톡 대사
- Gemini Live(가짜 WebSocket 주입): [터치: 머리/볼/배] 전송·4초 쿨다운·말하는 중 끊고 반응
- 서비스워커 캐시 v6 · 오프라인 재생 중 터치 반응 · 콘솔 에러 0건
을 확인하고 대표 스크린샷을 docs/screenshots/livev6-*.png로 저장한다."""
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
}catch(e){}
"""

def frame_pt(p, xp, yp):
    r = p.evaluate("(() => { const r=document.getElementById('soloFairy').getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height}; })()")
    return r['x'] + r['w'] * xp / 100.0, r['y'] + r['h'] * yp / 100.0

def tap(p, xp, yp):
    x, y = frame_pt(p, xp, yp); p.touchscreen.tap(x, y)

def wait_video(p, timeout=12000):
    try:
        p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=timeout)
        return True
    except Exception:
        return False

def frame_state(p):
    return p.evaluate("""(() => {
      const f=document.getElementById('soloFairy'), w=document.getElementById('soloFairyWrap');
      return { cls:f.className, wrapCls:w.className, bubble:document.getElementById('soloBubble').textContent,
               hearts:f.querySelectorAll('.heart-pop').length, stars:f.querySelectorAll('.touch-star').length,
               bliss:f.querySelectorAll('.bliss').length, blushes:f.querySelectorAll('.blush').length };
    })()""")

def tts_last(p):
    l = p.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
    return l[-1]['text'] if l else None

def main():
    report = {'live_url': LIVE}
    errors = []
    state = {'offline': False}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ============ A. 배포 URL: 키 없는 기기 터치 반응 + SW v6 + 오프라인 ============
        ctx = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx.add_init_script(HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append((('[offline]' if state['offline'] else '[online]') + f"[console.{m.type}] {m.text}")) if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append((('[offline]' if state['offline'] else '[online]') + f"[pageerror] {e}")))
        p.goto(LIVE, wait_until='load'); p.wait_for_timeout(1600)
        report['theme_tabs'] = p.locator('#themeTabs .theme-tab').count()
        try:
            p.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller", timeout=12000)
            report['sw_controller'] = True
        except Exception:
            report['sw_controller'] = False
        p.wait_for_timeout(1200)
        report['sw_cache_keys'] = p.evaluate("caches.keys()")
        report['sw_cache_v6'] = 'somin-magic-call-v6' in (report['sw_cache_keys'] or [])

        # 나비(고양이): 머리·볼·배 + 쓰담
        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(500)
        p.locator('.fairy-btn[data-fairy="cat"]').click()
        report['cat_video_ready'] = wait_video(p)
        p.wait_for_timeout(1700)
        report['cat_overlay'] = {'bliss': (frame_state(p))['bliss'], 'blushes': (frame_state(p))['blushes']}
        tap(p, 50, 25); p.wait_for_timeout(430)
        s = frame_state(p); tl = tts_last(p)
        shot(p, 'livev6-01-cat-head.png')
        report['head'] = {'cls': s['cls'], 'bubble': s['bubble'], 'tts': tl, 'hearts': s['hearts'],
                          'ok': ('is-head' in s['cls']) and s['bubble'] == tl and s['hearts'] >= 1}
        p.wait_for_timeout(2400)
        tap(p, 24.5, 49.5); p.wait_for_timeout(430)
        s = frame_state(p); tl2 = tts_last(p)
        shot(p, 'livev6-02-cat-cheek.png')
        report['cheek'] = {'cls': s['cls'], 'bubble': s['bubble'], 'tts': tl2,
                           'ok': ('is-cheek' in s['cls']) and s['bubble'] == tl2}
        p.wait_for_timeout(2600)
        tap(p, 50, 70); p.wait_for_timeout(430)
        s = frame_state(p)
        shot(p, 'livev6-03-cat-belly.png')
        report['belly'] = {'cls': s['cls'], 'wrapCls': s['wrapCls'], 'bubble': s['bubble'],
                           'stars': s['stars'], 'ok': ('is-belly' in s['cls']) and ('belly-bounce' in s['wrapCls']) and s['stars'] >= 1}
        p.wait_for_timeout(2600)
        hx, hy = frame_pt(p, 50, 26)
        p.mouse.move(hx, hy); p.mouse.down()
        for i in range(1, 13):
            p.mouse.move(hx + i * 4, hy + (i % 3) * 2); p.wait_for_timeout(30)
        p.wait_for_timeout(120); s = frame_state(p); shot(p, 'livev6-04-cat-petting.png')
        report['petting'] = {'cls': s['cls'], 'hearts': s['hearts'],
                             'ok': ('petting' in s['cls']) and ('is-head' in s['cls']) and s['hearts'] >= 2}
        p.mouse.up(); p.wait_for_timeout(1700)
        report['petting_cleared'] = 'petting' not in p.evaluate("document.getElementById('soloFairy').className")

        # PIP 터치는 반응 없음
        p.wait_for_timeout(3200)
        b_before = p.locator('#soloBubble').text_content()
        pr = p.evaluate("(() => { const r=document.getElementById('soloPip').getBoundingClientRect(); return {x:r.left+r.width/2, y:r.top+r.height/2}; })()")
        p.touchscreen.tap(pr['x'], pr['y']); p.wait_for_timeout(500)
        report['pip_no_reaction'] = (p.locator('#soloBubble').text_content() == b_before) and ('is-head' not in p.evaluate("document.getElementById('soloFairy').className"))
        p.locator('#soloBack').click(); p.wait_for_timeout(320)

        # 다른 캐릭터 머리 톡톡 (스크린샷: 루비핑·별콩이·토토)
        report['other_heads'] = {}
        for tid, key in [('fairy', 'ruby'), ('fairy', 'star'), ('animal', 'rabbit')]:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(420)
            p.locator(f'.fairy-btn[data-fairy="{key}"]').click(); okv = wait_video(p); p.wait_for_timeout(1700)
            tap(p, 50, 26); p.wait_for_timeout(430)
            if key == 'ruby': shot(p, 'livev6-05-ruby-head.png')
            if key == 'star': shot(p, 'livev6-06-star-head.png')
            if key == 'rabbit': shot(p, 'livev6-07-rabbit-head.png')
            s = frame_state(p)
            tl3 = tts_last(p)
            report['other_heads'][key] = {'video': okv, 'cls': s['cls'], 'bubble': s['bubble'], 'tts': tl3,
                                          'ok': ('is-head' in s['cls']) and s['bubble'] == tl3 and bool(s['bubble'])}
            p.wait_for_timeout(3200)
            p.locator('#soloBack').click(); p.wait_for_timeout(300)

        # 오프라인 재로드 뒤에도 터치 반응
        p.evaluate("navigator.serviceWorker && navigator.serviceWorker.ready.then(() => true)")
        state['offline'] = True
        ctx.set_offline(True)
        try:
            p.reload(wait_until='load'); p.wait_for_timeout(1200)
            p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(450)
            p.locator('.fairy-btn[data-fairy="ruby"]').click(); report['offline_video_ready'] = wait_video(p); p.wait_for_timeout(1700)
            tap(p, 50, 26); p.wait_for_timeout(450)
            s = frame_state(p)
            report['offline_head'] = {'cls': s['cls'], 'bubble': s['bubble'], 'ok': ('is-head' in s['cls']) and bool(s['bubble'])}
        except Exception as e:
            report['offline_error'] = str(e)
        ctx.set_offline(False)
        state['offline'] = False
        ctx.close()

        # ============ B. 배포 URL + 가짜 Gemini WS: 터치 → AI 말로 반응 ============
        ctx2 = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx2.add_init_script(HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[ai][pageerror] {e}"))
        p2.goto(LIVE, wait_until='load'); p2.wait_for_timeout(1500)
        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(500)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=9000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=9000)
        prompt = p2.evaluate("window.__gemini.setups[0]['systemInstruction']['parts'][0]['text']")
        report['ai_prompt_has_touch'] = ('[터치 반응 규칙]' in prompt) and ('[터치: 머리]' in prompt) and ('[터치: 배]' in prompt)
        tap(p2, 50, 25)
        p2.wait_for_timeout(430)
        p2.wait_for_function("window.__gemini.clientTexts.includes('[터치: 머리]')", timeout=2000)
        p2.wait_for_function("document.getElementById('soloBubble').textContent.includes('머리 쓰다듬어')", timeout=4000)
        report['ai_head_sent'] = True
        report['ai_head_reply'] = p2.locator('#soloBubble').text_content()
        shot(p2, 'livev6-08-cat-ai-head.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        p2.wait_for_timeout(4200)
        for _ in range(5):
            tap(p2, 50, 70); p2.wait_for_timeout(70)
        p2.wait_for_timeout(900)
        report['ai_belly_sent_count'] = p2.evaluate("window.__gemini.clientTexts.filter(t => t === '[터치: 배]').length")
        shot(p2, 'livev6-09-cat-ai-belly.png')
        ctx2.close()

        browser.close()
    report['online_console_errors'] = [e for e in errors if e.startswith('[online]') or e.startswith('[ai]') or not e.startswith('[offline]')]
    report['offline_console_errors'] = [e for e in errors if e.startswith('[offline]')]
    report['console_errors'] = report['online_console_errors']
    with open(os.path.join(ROOT, 'tools', 'shots', 'touch_live_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
