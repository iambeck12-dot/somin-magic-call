# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(행동·표정 영상 48개 + 동적 이름 호칭)를 모바일 뷰포트(390x844)로 열어
- 간단 인사(이름 묻기)·'소민' 고정 호칭 제거(6종)
- 2중 video 크로스페이드: 루비핑 8가지 행동(터치·제스처·버튼), ended 후 기본 루프 복귀
- 6종 모두 affection 영상 재생 확인
- Gemini Live(가짜 WS): 도구 선언·set_expression·set_caller_name(아/야)·키워드 보조·[터치: 코]
- 서비스워커 v13 precache·런타임 캐시, 콘솔 에러 0건
확인하고 대표 스크린샷을 docs/screenshots/livev7-*.png로 저장한다."""
import json, os
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'docs', 'screenshots')
os.makedirs(SHOTS, exist_ok=True)
LIVE = "https://iambeck12-dot.github.io/somin-magic-call/"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
KEY = 'AIzaTESTKEY_abcdefghijklmnopqrstuvwx1234'
MOODS = ['affection', 'blep', 'sneeze', 'kiss', 'pout', 'laugh', 'peekaboo', 'yummy']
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

def wait_base(p, timeout=15000):
    p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video.char-video:not(.char-mood)'); return v && v.readyState>=2 && v.videoWidth===720; })()", timeout=timeout)

def mood_info(p):
    return p.evaluate("""(() => {
      const f=document.getElementById('soloFairy');
      const b=f.querySelector('video.char-video:not(.char-mood)'), m=f.querySelector('video.char-mood');
      return { stage: window.__stage.mood, caller: window.__stage.callerName || '', dataMood: f.dataset.mood || '', dataCaller: f.dataset.caller || '',
               show: !!(m && m.classList.contains('show')), mvSrc: m ? m.getAttribute('src') || '' : '', mvTime: m ? m.currentTime : 0,
               basePaused: b ? b.paused : null, baseTime: b ? b.currentTime : 0, videos: f.querySelectorAll('video').length };
    })()""")

def wait_mood(p, mood, timeout=6000, need_show=True):
    if need_show:
        p.wait_for_function("(m) => window.__stage.mood === m && (() => { const v=document.querySelector('#soloFairy video.char-mood'); return v && v.classList.contains('show') && v.currentTime > 0.05 && !v.paused; })()", arg=mood, timeout=timeout)
    else:
        p.wait_for_function("(m) => window.__stage.mood === m || document.getElementById('soloFairy').dataset.mood === m", arg=mood, timeout=timeout)

def wait_mood_end(p, timeout=8000):
    p.wait_for_function("window.__stage.mood === null", timeout=timeout)

def main():
    report = {'live_url': LIVE}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ============ A. 배포 URL: 루비핑 8가지 행동 + 6종 인사 + SW v7 ============
        ctx = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx.add_init_script(HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[A][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[A][pageerror] {e}"))
        p.goto(LIVE, wait_until='load'); p.wait_for_timeout(1500)
        try:
            p.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller", timeout=12000)
            report['sw_controller'] = True
        except Exception:
            report['sw_controller'] = False
        p.wait_for_timeout(1400)
        try:
            p.wait_for_function("async () => { const c = await caches.open('somin-magic-call-v13'); const rs = await c.keys(); return rs.some(r => r.url.endsWith('/assets/rabbit.mp4')) && rs.some(r => r.url.endsWith('/assets/moods-manifest.json')); }", timeout=12000)
        except Exception:
            pass
        report['sw_cache_keys'] = p.evaluate("caches.keys()")
        report['sw_v8'] = 'somin-magic-call-v13' in (report['sw_cache_keys'] or [])
        urls = p.evaluate("""async () => { const c = await caches.open('somin-magic-call-v13'); const rs = await c.keys(); return rs.map(r => r.url); }""")
        report['sw_precache_ok'] = all(any(u.endswith(s) for u in urls) for s in ['/assets/ruby.mp4', '/assets/rabbit.mp4', '/assets/moods-manifest.json', '/assets/thumb-ruby.jpg'])
        report['live_manifest'] = p.evaluate("fetch('assets/moods-manifest.json').then(r=>r.json())")

        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(400)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        wait_base(p); p.wait_for_timeout(1800)
        g = p.locator('#soloBubble').text_content()
        report['ruby_greet'] = g
        report['ruby_greet_ok'] = g in ['안녕! 나는 루비핑이야. 너는 이름이 뭐야?', '안녕! 오늘 기분 어때?']
        shot(p, 'livev7-01-ruby-home.png')

        tap(p, 50, 25); wait_mood(p, 'affection'); p.wait_for_timeout(450)
        shot(p, 'livev7-02-ruby-affection.png')
        mi = mood_info(p)
        report['head_affection_ok'] = mi['stage'] == 'affection' and mi['mvSrc'].endswith('assets/ruby-affection.mp4') and mi['show'] and mi['basePaused'] is False
        wait_mood_end(p); p.wait_for_timeout(300)
        m2 = mood_info(p); t0 = m2['baseTime']; p.wait_for_timeout(400); t1 = mood_info(p)['baseTime']
        report['return_to_base_ok'] = (m2['show'] is False) and (m2['stage'] is None) and (m2['basePaused'] is False) and (t1 > t0 + 0.15)

        p.wait_for_timeout(2300); tap(p, 49, 41); wait_mood(p, 'sneeze'); p.wait_for_timeout(400)
        shot(p, 'livev7-03-ruby-sneeze.png')
        report['nose_sneeze_ok'] = mood_info(p)['mvSrc'].endswith('ruby-sneeze.mp4')
        wait_mood_end(p)

        p.wait_for_timeout(2300); tap(p, 32, 44); wait_mood(p, 'blep'); p.wait_for_timeout(350)
        shot(p, 'livev7-04-ruby-blep.png')
        report['cheek_blep_ok'] = mood_info(p)['mvSrc'].endswith('ruby-blep.mp4')
        wait_mood_end(p)

        p.wait_for_timeout(2300); tap(p, 32, 44); p.wait_for_timeout(240); tap(p, 32, 44)
        wait_mood(p, 'peekaboo'); p.wait_for_timeout(500)
        shot(p, 'livev7-05-ruby-peekaboo.png')
        report['double_tap_peekaboo_ok'] = mood_info(p)['mvSrc'].endswith('ruby-peekaboo.mp4')
        wait_mood_end(p)

        p.wait_for_timeout(2300); tap(p, 50, 70); wait_mood(p, 'laugh'); p.wait_for_timeout(300)
        tap(p, 50, 70); wait_mood(p, 'peekaboo'); p.wait_for_timeout(260)
        tap(p, 50, 70); wait_mood(p, 'pout'); p.wait_for_timeout(550)
        shot(p, 'livev7-06-ruby-pout.png')
        report['belly_laugh_ok'] = True
        report['triple_tap_pout_ok'] = mood_info(p)['mvSrc'].endswith('ruby-pout.mp4')
        wait_mood_end(p)

        p.wait_for_timeout(2300); tap(p, 50, 26)
        hx, hy = frame_pt(p, 50, 26)
        p.mouse.move(hx, hy); p.mouse.down()
        for i in range(1, 10):
            p.mouse.move(hx + i * 4, hy + (i % 3) * 2); p.wait_for_timeout(25)
        wait_mood(p, 'affection'); p.wait_for_timeout(200)
        report['pet_drag_affection_ok'] = mood_info(p)['mvSrc'].endswith('ruby-affection.mp4')
        p.mouse.up(); wait_mood_end(p)

        p.wait_for_timeout(2300)
        btn = {}
        p.locator('#soloDock [data-act="heart"]').click(); wait_mood(p, 'kiss'); btn['heart'] = mood_info(p)['mvSrc']; p.wait_for_timeout(450)
        shot(p, 'livev7-07-ruby-kiss.png')
        p.locator('#soloDock [data-act="strawberry"]').click(); wait_mood(p, 'yummy'); btn['strawberry'] = mood_info(p)['mvSrc']; p.wait_for_timeout(450)
        shot(p, 'livev7-08-ruby-yummy.png')
        p.locator('#soloDock [data-act="dance"]').click(); wait_mood(p, 'laugh'); btn['dance'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="magic"]').click(); wait_mood(p, 'peekaboo'); btn['magic'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        p.locator('#answerPop button[data-ans="yes"]').click(); wait_mood(p, 'affection'); btn['yes'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        p.locator('#answerPop button[data-ans="no"]').click(); wait_mood(p, 'pout'); btn['no'] = mood_info(p)['mvSrc']
        report['buttons'] = btn
        report['buttons_ok'] = (btn['heart'].endswith('ruby-kiss.mp4') and btn['strawberry'].endswith('ruby-yummy.mp4') and btn['dance'].endswith('ruby-laugh.mp4') and
                                btn['magic'].endswith('ruby-peekaboo.mp4') and btn['yes'].endswith('ruby-affection.mp4') and btn['no'].endswith('ruby-pout.mp4'))
        wait_mood_end(p); p.wait_for_timeout(2500)
        urls2 = p.evaluate("""async () => { const c = await caches.open('somin-magic-call-v13'); const rs = await c.keys(); return rs.map(r => r.url); }""")
        report['sw_runtime_moods_cached'] = sum(1 for u in urls2 if '/assets/ruby-' in u and u.endswith('.mp4'))
        p.locator('#soloBack').click(); p.wait_for_timeout(300)

        # 6종 인사 + 6종 모두 affection 영상 재생
        six = {}
        for tid, keys in [('fairy', ['star', 'ribbon']), ('animal', ['cat', 'dog', 'rabbit'])]:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(380)
            for key in keys:
                p.locator(f'.fairy-btn[data-fairy="{key}"]').click(); wait_base(p); p.wait_for_timeout(1700)
                gg = p.locator('#soloBubble').text_content()
                tap(p, 50, 25)
                try:
                    p.wait_for_function("() => { const f=document.getElementById('soloFairy'); const m=f.querySelector('video.char-mood'); return f.dataset.mood==='affection' && m && m.classList.contains('show') && !m.paused && m.currentTime>0.02; }", timeout=5000)
                except Exception:
                    pass
                p.wait_for_timeout(120)
                mm = mood_info(p)
                six[key] = {'greet': gg, 'gree_ok': ('안녕' in gg) and ('소민' not in gg) and any(x in gg for x in ['이름이 뭐야', '어때', '어땠', '뭐 하고', '같이 놀까']),
                            'dataMood': mm['dataMood'], 'show': mm['show'], 'mvSrc': mm['mvSrc']}
                if key == 'star': shot(p, 'livev7-09-star-affection.png')
                p.wait_for_timeout(500); p.locator('#soloBack').click(); p.wait_for_timeout(280)
        report['six_chars'] = six
        report['six_greet_ok'] = all(v['gree_ok'] for v in six.values())
        report['six_mood_set_ok'] = all(v['dataMood'] == 'affection' for v in six.values())
        report['star_affection_play_ok'] = six['star']['show'] is True and six['star']['mvSrc'].endswith('star-affection.mp4')
        # 6종 모두 8가지 행동 영상이 있으므로 머리 톡톡 → 각 캐릭터 affection 영상이 실제로 재생된다
        report['six_affection_play_ok'] = all(v['show'] is True and v['mvSrc'].endswith(k + '-affection.mp4') for k, v in six.items())
        ctx.close()

        # ============ B. 배포 URL + Gemini Live(가짜 WS) ============
        ctx2 = browser.new_context(**MOBILE, permissions=['camera', 'microphone'], service_workers='block')
        ctx2.add_init_script(HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[B][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[B][pageerror] {e}"))
        p2.goto(LIVE, wait_until='load'); p2.wait_for_timeout(1200)
        p2.locator('.fairy-btn[data-fairy="ruby"]').click()
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=10000)
        p2.wait_for_timeout(500)
        setup = p2.evaluate("window.__gemini.setups[0]")
        pt = setup['systemInstruction']['parts'][0]['text']
        decls = setup['tools'][0]['functionDeclarations']
        report['tool_names'] = [d['name'] for d in decls]
        report['tool_enum'] = [d for d in decls if d['name'] == 'set_expression'][0]['parameters']['properties']['expression']['enum']
        report['prompt_ok'] = ('[이름 부르기]' in pt) and ('[터치: 코]' in pt) and ('set_expression' in pt) and ('set_caller_name' in pt) and ('소민' not in pt) and ('5살 여자아이' not in pt) and ('너는 이름이 뭐야' in pt)
        first = p2.evaluate("window.__gemini.clientTexts[0]")
        report['first_text'] = first
        report['first_text_ok'] = ('[통화 시작]' in first) and ('이름' in first) and ('루비핑' in first) and ('소민' not in first)
        p2.wait_for_timeout(900)

        p2.evaluate("window.__geminiExpr('kiss')"); wait_mood(p2, 'kiss'); p2.wait_for_timeout(400)
        shot(p2, 'livev7-10-ai-ruby-kiss-tool.png')
        report['tool_expr_ok'] = mood_info(p2)['mvSrc'].endswith('ruby-kiss.mp4') and any(r.get('name') == 'set_expression' and r.get('response', {}).get('ok') is True for r in p2.evaluate("window.__gemini.toolResponses.flat()"))
        wait_mood_end(p2)

        p2.evaluate("window.__geminiSetName('지민')"); p2.wait_for_timeout(350)
        n1 = mood_info(p2)
        p2.evaluate("window.__geminiSetName('유나')"); p2.wait_for_timeout(350)
        n2 = mood_info(p2)
        report['name_calls'] = {'지민': n1['caller'], '유나': n2['caller']}
        report['name_ok'] = n1['caller'] == '지민아' and n2['caller'] == '유나야' and n2['dataCaller'] == '유나야'
        p2.wait_for_timeout(700)
        report['name_bubble'] = p2.locator('#soloBubble').text_content()
        report['name_reply_ok'] = '유나야' in report['name_bubble']

        p2.wait_for_timeout(3600)
        p2.evaluate("window.__geminiServerSay('까꿍! 찾았다!')"); wait_mood(p2, 'peekaboo')
        report['keyword_peekaboo_ok'] = mood_info(p2)['mvSrc'].endswith('ruby-peekaboo.mp4'); p2.wait_for_timeout(900)

        p2.wait_for_timeout(3600)
        tap(p2, 49, 41)
        p2.wait_for_function("window.__gemini.clientTexts.some(t => t.indexOf('[터치: 코]') === 0)", timeout=3000)
        wait_mood(p2, 'sneeze')
        report['ai_nose_touch_ok'] = True
        p2.wait_for_timeout(4200)
        for _ in range(3):
            tap(p2, 50, 70); p2.wait_for_timeout(200)
        p2.wait_for_function("window.__gemini.clientTexts.some(t => t.indexOf('[터치: 배] [행동: 삐짐]') === 0)", timeout=3000)
        report['ai_pout_touch_ok'] = True
        shot(p2, 'livev7-11-ai-ruby-pout.png')
        ctx2.close()
        browser.close()

    report['console_errors'] = errors
    with open(os.path.join(ROOT, 'tools', 'shots', 'moods_live_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
