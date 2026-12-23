# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 캐릭터 터치 반응(v6) 로컬 E2E 검증.
- 6종 캐릭터: 터치 오버레이(눈꺼풀 2·볼터치 2) 마크업, 머리/볼/배 탭 반응(클래스·말풍선·TTS·파티클)
- 머리 쓰담 드래그: petting·is-head 유지 + 하트 여러 개 + 대사 1회
- PIP(전면 카메라)·하단 버튼과 충돌 없음
- Gemini Live(가짜 WS): [터치: 머리/볼/배] 전송, 디바운스·4초 쿨다운, 말하는 중 터치 시 끊고 반응
- 서비스워커 v6 캐시
- 콘솔 에러 0건
"""
import json, os, re, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8769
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

ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
        "--autoplay-policy=no-user-gesture-required", "--enable-unsafe-swiftshader"]

INIT_HOOKS = """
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

def frame_pt(p, xp, yp):
    r = p.evaluate("(() => { const r=document.getElementById('soloFairy').getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height}; })()")
    return r['x'] + r['w'] * xp / 100.0, r['y'] + r['h'] * yp / 100.0

def tap(p, xp, yp):
    x, y = frame_pt(p, xp, yp)
    p.touchscreen.tap(x, y)

def wait_video(p):
    p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=9000)

def overlay_info(p):
    return p.evaluate("""(() => {
      const f=document.getElementById('soloFairy');
      return { bliss:f.querySelectorAll('.bliss').length, blushes:f.querySelectorAll('.blush').length,
               touchFx: !!f.querySelector('.touch-fx') };
    })()""")

def frame_state(p):
    return p.evaluate("""(() => {
      const f=document.getElementById('soloFairy'), w=document.getElementById('soloFairyWrap');
      return { cls:f.className, wrapCls:w.className, bubble:document.getElementById('soloBubble').textContent,
               hearts:f.querySelectorAll('.heart-pop').length, stars:f.querySelectorAll('.touch-star').length,
               stickers:document.querySelectorAll('#soloFx .sticker').length,
               blissOpacity: f.querySelector('.bliss') ? getComputedStyle(f.querySelector('.bliss')).opacity : null,
               blushOpacity: f.querySelector('.blush') ? getComputedStyle(f.querySelector('.blush')).opacity : null };
    })()""")

def tts_list(p):
    return p.evaluate("window.__tts.filter(x => x.text && x.text.trim())")

RUBY_L = {
 'ruby': ['히힛! 소민이가 쓰담쓰담해 줬네, 행복해!', '아이 좋아라~ 소민이 손길은 마법 같아!'],
 'star': ['반짝반짝! 소민이가 쓰담해 줬어!', '우와~ 머리가 별처럼 반짝이는 기분이야!'],
 'ribbon': ['어머나~ 쓰담쓰담해 주니 마음이 포근해!', '에헤헤, 소민이 손길이 참 따뜻해!'],
 'cat': ['야옹~ 기분 좋아냥!', '냥냥~ 더 쓰담쓰담해 줘냥!'],
 'dog': ['멍멍! 소민이가 쓰담쓰담해 줬다멍!', '헤헤! 기분 최고다멍!'],
 'rabbit': ['깡충~ 소민이가 쓰담해 줘서 행복해!', '우헤헤~ 귀까지 기분 좋아졌어!'],
}
CHEEK_L = ['꺄악! 볼이 간질간질해~', '에헤헤! 내 볼이 분홍색이 됐어!', '앗! 내 볼이 간질간질하냥!', '냥! 볼을 콕 찌르면 부끄럽다냥!']
BELLY_L = ['꺄르르! 간질간질, 웃음 마법 발동!', '꺄하하! 소민이 덕분에 배꼽이 춤춰!', '냐하하! 배가 간질간질하냥!', '까르르~ 배가 통통 튄다냥!']

def main():
    httpd = serve()
    errors = []
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= A) 키 없는 기기: 고양이 터치 반응 =================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, service_workers='block',
                                  permissions=['camera', 'microphone'])
        ctx.add_init_script(INIT_HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[tts][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[tts][pageerror] {e}"))
        p.goto(BASE, wait_until='load'); p.wait_for_timeout(700)
        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="cat"]').click(); wait_video(p); p.wait_for_timeout(1700)

        report['cat_overlay'] = overlay_info(p)
        report['cat_touch_action_none'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).touchAction")
        report['cat_greet_bubble'] = p.locator('#soloBubble').text_content()

        # 머리 톡톡 (50%, 25%)
        tap(p, 50, 25); p.wait_for_timeout(260)
        SHOT(p, 'localv6-01-cat-head.png')
        s1 = frame_state(p); p.wait_for_timeout(300)
        report['head'] = {'cls_after_tap': s1['cls'], 'bubble': p.locator('#soloBubble').text_content(),
                          'tts_last': (tts_list(p) or [{}])[-1].get('text'), 'hearts': s1['hearts'], 'stickers': s1['stickers'],
                          'bliss_opacity': s1['blissOpacity'], 'blush_opacity': s1['blushOpacity']}
        report['head_ok'] = ('is-head' in s1['cls']) and report['head']['bubble'] in RUBY_L['cat'] and report['head']['tts_last'] == report['head']['bubble'] and s1['hearts'] >= 1
        p.wait_for_timeout(2200)
        report['head_class_cleared'] = 'is-head' not in p.evaluate("document.getElementById('soloFairy').className")

        # 볼 찌르기 (28%, 48%)
        tap(p, 28, 48); p.wait_for_timeout(220)
        SHOT(p, 'localv6-02-cat-cheek.png')
        s2 = frame_state(p); p.wait_for_timeout(300)
        report['cheek'] = {'cls_after_tap': s2['cls'], 'bubble': p.locator('#soloBubble').text_content(),
                           'tts_last': (tts_list(p) or [{}])[-1].get('text'), 'hearts': s2['hearts'], 'blush_opacity': s2['blushOpacity']}
        report['cheek_ok'] = ('is-cheek' in s2['cls']) and report['cheek']['bubble'] in CHEEK_L and report['cheek']['tts_last'] == report['cheek']['bubble']
        p.wait_for_timeout(1100)
        report['cheek_class_cleared'] = 'is-cheek' not in p.evaluate("document.getElementById('soloFairy').className")

        # 배 누르기 (50%, 70%)
        p.wait_for_timeout(1500)
        tap(p, 50, 70); p.wait_for_timeout(220)
        SHOT(p, 'localv6-03-cat-belly.png')
        s3 = frame_state(p); p.wait_for_timeout(300)
        report['belly'] = {'cls_after_tap': s3['cls'], 'wrap_cls': s3['wrapCls'], 'bubble': p.locator('#soloBubble').text_content(),
                           'tts_last': (tts_list(p) or [{}])[-1].get('text'), 'stars': s3['stars'], 'stickers': s3['stickers']}
        report['belly_ok'] = ('is-belly' in s3['cls']) and ('belly-bounce' in s3['wrapCls']) and report['belly']['bubble'] in BELLY_L and s3['stars'] >= 1
        p.wait_for_timeout(900)

        # 배 연타: TTS 는 쿨다운(2.5초)으로 추가되지 않음
        n_tts = len(tts_list(p))
        for _ in range(5):
            tap(p, 50, 70); p.wait_for_timeout(70)
        p.wait_for_timeout(600)
        report['belly_rapid_added_tts'] = len(tts_list(p)) - n_tts

        # 머리 쓰담 드래그 (마우스 포인터로 드래그)
        p.wait_for_timeout(2600)
        hx, hy = frame_pt(p, 50, 26)
        p.mouse.move(hx, hy); p.mouse.down()
        for i in range(1, 13):
            p.mouse.move(hx + i * 4, hy + (i % 3) * 2); p.wait_for_timeout(30)
        p.wait_for_timeout(120)
        s4 = frame_state(p)
        SHOT(p, 'localv6-04-cat-petting.png')
        report['petting'] = {'cls': s4['cls'], 'hearts': s4['hearts'], 'tts_last': (tts_list(p) or [{}])[-1].get('text')}
        report['petting_ok'] = ('petting' in s4['cls']) and ('is-head' in s4['cls']) and s4['hearts'] >= 2 and report['petting']['tts_last'] in RUBY_L['cat']
        p.mouse.up(); p.wait_for_timeout(1800)
        report['petting_cleared'] = 'petting' not in p.evaluate("document.getElementById('soloFairy').className")

        # PIP(전면 카메라) 터치는 캐릭터 반응 없음
        p.wait_for_timeout(3200)
        b_before = p.locator('#soloBubble').text_content()
        pr = p.evaluate("(() => { const r=document.getElementById('soloPip').getBoundingClientRect(); return {x:r.left+r.width/2, y:r.top+r.height/2}; })()")
        p.touchscreen.tap(pr['x'], pr['y']); p.wait_for_timeout(500)
        report['pip_no_reaction'] = (p.locator('#soloBubble').text_content() == b_before) and ('is-head' not in p.evaluate("document.getElementById('soloFairy').className"))

        # 하단 버튼(하트)은 그대로 동작
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(200)
        report['heart_button_expr'] = p.evaluate("document.getElementById('soloFairy').dataset.expr")
        report['heart_button_stickers'] = p.locator('#soloFx .sticker').count()
        p.wait_for_timeout(2100)
        p.locator('#soloBack').click(); p.wait_for_timeout(300)

        # 6종 캐릭터 모두: 오버레이 + 머리 톡톡 대사
        per = {}
        for tid, keys in [('fairy', ['ruby', 'star', 'ribbon']), ('animal', ['cat', 'dog', 'rabbit'])]:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(380)
            for key in keys:
                p.locator(f'.fairy-btn[data-fairy="{key}"]').click(); wait_video(p); p.wait_for_timeout(1600)
                ov = overlay_info(p)
                tap(p, 50, 26); p.wait_for_timeout(500)
                bub = p.locator('#soloBubble').text_content()
                st = frame_state(p)
                per[key] = {'overlay': ov, 'bubble': bub, 'cls': st['cls'], 'hearts': st['hearts'],
                            'head_ok': ('is-head' in st['cls']) and bub in RUBY_L[key]}
                if key == 'rabbit': SHOT(p, 'localv6-05-rabbit-head.png')
                if key == 'ruby': SHOT(p, 'localv6-06-ruby-head.png')
                p.wait_for_timeout(3200)
                p.locator('#soloBack').click(); p.wait_for_timeout(280)
        report['six_chars'] = per
        report['all_6_touch_ok'] = all(v['overlay']['bliss'] == 1 and v['overlay']['blushes'] == 2 and v['head_ok'] for v in per.values())
        ctx.close()

        # ================= B) Gemini Live(가짜 WS): 터치 → AI 대화 =================
        ctx2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx2.add_init_script(INIT_HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[ai][pageerror] {e}"))
        p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(700)
        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(420)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=8000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=8000)
        prompt_text = p2.evaluate("window.__gemini.setups[0]['systemInstruction']['parts'][0]['text']")
        report['ai_prompt_has_touch_rules'] = ('[터치 반응 규칙]' in prompt_text) and ('[터치: 머리]' in prompt_text) and ('[터치: 볼]' in prompt_text) and ('[터치: 배]' in prompt_text) and ('괄호 문구는 읽지 말고' in prompt_text)
        report['ai_prompt_keeps_nabi'] = ('나비' in prompt_text) and ('~냥' in prompt_text)

        # 머리 톡톡 → 350ms 디바운스 후 [터치: 머리] 전송
        tap(p2, 50, 25)
        p2.wait_for_timeout(450)
        report['ai_after_head_tap_state'] = p2.evaluate("window.__stage.state")
        p2.wait_for_function("window.__gemini.clientTexts.includes('[터치: 머리]')", timeout=1500)
        report['ai_head_sent'] = True
        p2.wait_for_function("document.getElementById('soloBubble').textContent.includes('머리 쓰다듬어')", timeout=3000)
        report['ai_head_reply'] = p2.locator('#soloBubble').text_content()
        SHOT(p2, 'localv6-07-ai-cat-head.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        report['ai_state_after_head'] = p2.evaluate("window.__stage.state")

        # 배 연타 5번 → [터치: 배] 1번만(쿨다운 4초)
        p2.wait_for_timeout(4200)
        for _ in range(5):
            tap(p2, 50, 70); p2.wait_for_timeout(70)
        p2.wait_for_timeout(900)
        report['ai_belly_sent_count'] = p2.evaluate("window.__gemini.clientTexts.filter(t => t === '[터치: 배]').length")
        SHOT(p2, 'localv6-08-ai-cat-belly.png')
        p2.wait_for_timeout(4200)

        # 볼 찌르기 → [터치: 볼]
        tap(p2, 28, 48); p2.wait_for_timeout(500)
        p2.wait_for_function("window.__gemini.clientTexts.includes('[터치: 볼]')", timeout=1500)
        report['ai_cheek_sent'] = True
        p2.wait_for_function("document.getElementById('soloBubble').textContent.includes('간질간질')", timeout=3000)
        report['ai_cheek_reply'] = p2.locator('#soloBubble').text_content()
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=5000)
        p2.wait_for_timeout(4200)

        # 말하는 중 터치 → 끊고(barge-in) [터치: 머리] 전송 → thinking
        p2.evaluate("window.__geminiServerSay('오늘 날씨가 참 좋네요! 같이 놀아 볼까요? 소민아!')")
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=2000)
        tap(p2, 50, 25); p2.wait_for_timeout(520)
        report['ai_barge_state'] = p2.evaluate("window.__stage.state")
        report['ai_barge_sent'] = p2.evaluate("window.__gemini.clientTexts.filter(t => t === '[터치: 머리]').length")
        SHOT(p2, 'localv6-09-ai-cat-bargein.png')
        p2.wait_for_timeout(900)
        ctx2.close()

        # ================= C) 서비스워커 v6 =================
        ctx3 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, permissions=['camera', 'microphone'])
        p3 = ctx3.new_page()
        p3.on('console', lambda m: errors.append(f"[sw][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p3.on('pageerror', lambda e: errors.append(f"[sw][pageerror] {e}"))
        p3.goto(f"http://localhost:{PORT}/index.html", wait_until='load'); p3.wait_for_timeout(2200)
        p3.evaluate("navigator.serviceWorker && navigator.serviceWorker.ready.then(() => true)")
        p3.wait_for_timeout(1200)
        report['sw_cache_names'] = p3.evaluate("caches.keys()")
        report['sw_has_v6'] = 'somin-magic-call-v6' in (report['sw_cache_names'] or [])
        report['sw_controller'] = p3.evaluate("!!navigator.serviceWorker.controller")
        ctx3.close()

        browser.close()
    httpd.shutdown()
    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'touch_local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
