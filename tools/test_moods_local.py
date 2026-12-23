# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 행동·표정 영상(v7) 로컬 E2E 검증.
- 2중 <video>(기본 루프 + 행동 레이어) 크로스페이드, ended 후 기본 복귀(기본은 멈추지 않음)
- 터치: 머리→affection, 코→sneeze, 볼→blep, 배→laugh, 같은 부위 2탭→peekaboo, 3연타→pout, 머리 쓰담→affection
- 버튼: 하트→kiss, 딸기→yummy, 춤→laugh, 마법→peekaboo, 응→affection, 아니→pout
- 간단 인사(이름 묻기) + 6종 고정 '소민' 제거 확인
- Gemini Live(가짜 WS): 도구 선언(set_expression/set_caller_name), 도구 호출 → 영상·이름 저장(아/야), 응답 키워드 보조, 전사 이름 백업, [터치: 코]
- 서비스워커 v12: 기본 6종+매니페스트 precache, 행동 영상 런타임 캐시
- 콘솔 에러 0건
"""
import json, os, re, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8771
BASE = f"http://localhost:{PORT}/index.html"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
KEY = 'AIzaTESTKEY_abcdefghijklmnopqrstuvwx1234'
SHOT = lambda p, name: p.screenshot(path=os.path.join(SHOTS, name))
MOODS = ['affection', 'blep', 'sneeze', 'kiss', 'pout', 'laugh', 'peekaboo', 'yummy']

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
}catch(e){}
"""

def frame_pt(p, xp, yp):
    r = p.evaluate("(() => { const r=document.getElementById('soloFairy').getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height}; })()")
    return r['x'] + r['w'] * xp / 100.0, r['y'] + r['h'] * yp / 100.0

def tap(p, xp, yp):
    x, y = frame_pt(p, xp, yp)
    p.touchscreen.tap(x, y)

def wait_base(p):
    p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video.char-video:not(.char-mood)'); return v && v.readyState>=2 && v.videoWidth===720; })()", timeout=9000)

def mood_info(p):
    return p.evaluate("""(() => {
      const f=document.getElementById('soloFairy');
      const b=f.querySelector('video.char-video:not(.char-mood)'), m=f.querySelector('video.char-mood');
      const mv = window.__stage.mood;
      return { stage: window.__stage.mood, moodAt: window.__stage.moodAt || 0, caller: window.__stage.callerName,
               dataMood: f.dataset.mood || '', dataCaller: f.dataset.caller || '',
               show: !!(m && m.classList.contains('show')), mvSrc: m ? m.getAttribute('src') || '' : '',
               mvTime: m ? m.currentTime : 0, mvReady: m ? m.readyState : -1, mvErr: m && m.error ? m.error.code : 0,
               mvPaused: m ? m.paused : null,
               basePaused: b ? b.paused : null, baseTime: b ? b.currentTime : 0, baseReady: b ? b.readyState : -1,
               videos: f.querySelectorAll('video').length, mvClass: m ? m.className : '' };
    })()""")

def wait_mood(p, mood, timeout=5000, need_show=True):
    if need_show:
        p.wait_for_function("(m) => window.__stage.mood === m && (() => { const v=document.querySelector('#soloFairy video.char-mood'); return v && v.classList.contains('show') && v.currentTime > 0.05 && !v.paused; })()", arg=mood, timeout=timeout)
    else:
        p.wait_for_function("(m) => window.__stage.mood === m || document.getElementById('soloFairy').dataset.mood === m", arg=mood, timeout=timeout)

def wait_mood_end(p, timeout=7000):
    p.wait_for_function("window.__stage.mood === null", timeout=timeout)

def sw_cache_urls(p, name):
    return p.evaluate("""async (name) => { const ks = await caches.keys(); if (!ks.includes(name)) return null;
      const c = await caches.open(name); const rs = await c.keys(); return rs.map(r => r.url); }""", name)

def main():
    httpd = serve()
    errors = []
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= A) 키 없는 기기(TTS): 루비핑 8가지 행동 =================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, service_workers='block',
                                  permissions=['camera', 'microphone'])
        ctx.add_init_script(INIT_HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[tts][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[tts][pageerror] {e}"))
        p.goto(BASE, wait_until='load'); p.wait_for_timeout(700)
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(380)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        wait_base(p); p.wait_for_timeout(1700)

        greet = p.locator('#soloBubble').text_content()
        report['ruby_greet'] = greet
        report['greet_simple_ok'] = (greet in ['안녕! 나는 루비핑이야. 너는 이름이 뭐야?', '안녕! 오늘 기분 어때?']) and ('소민' not in greet) and ('기뻐' not in greet)
        mi = mood_info(p)
        report['two_videos'] = (mi['videos'] == 2)
        bt0 = mi['baseTime']; p.wait_for_timeout(450); bt1 = mood_info(p)['baseTime']
        report['base_loop_playing'] = (not mi['basePaused']) and (bt1 > bt0 + 0.2)
        report['manifest_loaded'] = p.evaluate("fetch('assets/moods-manifest.json').then(r=>r.json()).then(j=>Object.keys(j))")

        # 머리 톡톡 → affection
        tap(p, 50, 25); wait_mood(p, 'affection'); p.wait_for_timeout(500)
        SHOT(p, 'localv7-01-ruby-affection.png')
        m = mood_info(p)
        report['head_affection'] = {'stage': m['stage'], 'dataMood': m['dataMood'], 'mvSrc': m['mvSrc'], 'basePaused': m['basePaused'], 'show': m['show']}
        report['head_affection_ok'] = m['stage'] == 'affection' and m['mvSrc'].endswith('assets/ruby-affection.mp4') and m['show'] and (m['basePaused'] is False)
        # 행동 영상이 끝나면 기본 루프로 복귀, 기본은 계속 재생 중
        wait_mood_end(p, 7000); p.wait_for_timeout(300)
        m2 = mood_info(p)
        b_a = m2['baseTime']; p.wait_for_timeout(350); b_b = mood_info(p)['baseTime']
        report['return_to_base'] = {'show': m2['show'], 'stage': m2['stage'], 'basePaused': m2['basePaused'], 'baseAdvanced': round(b_b - b_a, 2)}
        report['return_to_base_ok'] = (m2['show'] is False) and (m2['stage'] is None) and (m2['basePaused'] is False) and (b_b > b_a + 0.15)

        # 코 톡톡 → sneeze (streak 초기화 후)
        p.wait_for_timeout(2300)
        tap(p, 49, 41); wait_mood(p, 'sneeze'); p.wait_for_timeout(350)
        SHOT(p, 'localv7-02-ruby-sneeze.png')
        report['nose_sneeze_ok'] = mood_info(p)['mvSrc'].endswith('ruby-sneeze.mp4') and 'is-nose' in p.evaluate("document.getElementById('soloFairy').className")
        wait_mood_end(p)

        # 볼 톡톡 → blep
        p.wait_for_timeout(2300)
        tap(p, 32, 44); wait_mood(p, 'blep'); p.wait_for_timeout(350)
        SHOT(p, 'localv7-03-ruby-blep.png')
        report['cheek_blep_ok'] = mood_info(p)['mvSrc'].endswith('ruby-blep.mp4')
        wait_mood_end(p)

        # 같은 부위 두 번 톡톡 → peekaboo
        p.wait_for_timeout(2300)
        tap(p, 32, 44); p.wait_for_timeout(240); tap(p, 32, 44)
        wait_mood(p, 'peekaboo'); p.wait_for_timeout(350)
        SHOT(p, 'localv7-04-ruby-peekaboo.png')
        report['double_tap_peekaboo_ok'] = mood_info(p)['mvSrc'].endswith('ruby-peekaboo.mp4')
        wait_mood_end(p)

        # 배 누르기 3연타 → laugh → peekaboo → pout
        p.wait_for_timeout(2300)
        tap(p, 50, 70); wait_mood(p, 'laugh'); p.wait_for_timeout(300)
        SHOT(p, 'localv7-05-ruby-laugh.png')
        report['belly_laugh_ok'] = mood_info(p)['mvSrc'].endswith('ruby-laugh.mp4')
        tap(p, 50, 70); wait_mood(p, 'peekaboo'); p.wait_for_timeout(260)
        tap(p, 50, 70); wait_mood(p, 'pout'); p.wait_for_timeout(350)
        SHOT(p, 'localv7-06-ruby-pout.png')
        report['triple_tap_pout_ok'] = mood_info(p)['mvSrc'].endswith('ruby-pout.mp4')
        report['pout_tts_line'] = p.locator('#soloBubble').text_content()
        wait_mood_end(p)

        # 머리 쓰담 드래그 → affection
        p.wait_for_timeout(2300)
        hx, hy = frame_pt(p, 50, 26)
        p.mouse.move(hx, hy); p.mouse.down()
        for i in range(1, 10):
            p.mouse.move(hx + i * 4, hy + (i % 3) * 2); p.wait_for_timeout(25)
        wait_mood(p, 'affection'); p.wait_for_timeout(200)
        report['pet_drag_affection_ok'] = mood_info(p)['mvSrc'].endswith('ruby-affection.mp4') and ('petting' in p.evaluate("document.getElementById('soloFairy').className"))
        SHOT(p, 'localv7-07-ruby-petting.png')
        p.mouse.up(); wait_mood_end(p)

        # 버튼: 하트→kiss, 딸기→yummy, 춤→laugh, 마법→peekaboo, 응→affection, 아니→pout
        p.wait_for_timeout(2300)
        btn = {}
        p.locator('#soloDock [data-act="heart"]').click(); wait_mood(p, 'kiss'); btn['heart'] = mood_info(p)['mvSrc']
        SHOT(p, 'localv7-08-ruby-kiss.png')
        p.locator('#soloDock [data-act="strawberry"]').click(); wait_mood(p, 'yummy'); btn['strawberry'] = mood_info(p)['mvSrc']
        SHOT(p, 'localv7-09-ruby-yummy.png')
        p.locator('#soloDock [data-act="dance"]').click(); wait_mood(p, 'laugh'); btn['dance'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="magic"]').click(); wait_mood(p, 'peekaboo'); btn['magic'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        p.locator('#answerPop button[data-ans="yes"]').click(); wait_mood(p, 'affection'); btn['yes'] = mood_info(p)['mvSrc']
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(200)
        p.locator('#answerPop button[data-ans="no"]').click(); wait_mood(p, 'pout'); btn['no'] = mood_info(p)['mvSrc']
        report['buttons'] = btn
        report['buttons_ok'] = (btn['heart'].endswith('ruby-kiss.mp4') and btn['strawberry'].endswith('ruby-yummy.mp4') and
                                btn['dance'].endswith('ruby-laugh.mp4') and btn['magic'].endswith('ruby-peekaboo.mp4') and
                                btn['yes'].endswith('ruby-affection.mp4') and btn['no'].endswith('ruby-pout.mp4'))
        wait_mood_end(p)
        p.locator('#soloBack').click(); p.wait_for_timeout(300)
        ctx.close()

        # ================= B) 6종 캐릭터: 간단 인사·고정 이름 제거·행동 전환/매니페스트 폴백 =================
        ctx1 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx1.add_init_script(INIT_HOOKS)
        p1 = ctx1.new_page()
        p1.on('console', lambda m: errors.append(f"[six][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p1.on('pageerror', lambda e: errors.append(f"[six][pageerror] {e}"))
        p1.goto(BASE, wait_until='load'); p1.wait_for_timeout(700)
        six = {}
        for tid, keys in [('fairy', ['ruby', 'star', 'ribbon']), ('animal', ['cat', 'dog', 'rabbit'])]:
            p1.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p1.wait_for_timeout(360)
            for key in keys:
                p1.locator(f'.fairy-btn[data-fairy="{key}"]').click(); wait_base(p1); p1.wait_for_timeout(1650)
                g = p1.locator('#soloBubble').text_content()
                tap(p1, 50, 25)
                try:
                    p1.wait_for_function("() => { const f=document.getElementById('soloFairy'); const m=f.querySelector('video.char-mood'); return f.dataset.mood==='affection' && m && m.classList.contains('show') && !m.paused && m.currentTime>0.02; }", timeout=5000)
                except Exception:
                    pass
                p1.wait_for_timeout(120)
                mi1 = mood_info(p1)
                six[key] = {'greet': g, 'greet_ok': ('안녕' in g) and ('이름이 뭐야' in g or '어때' in g or '어땠' in g or '뭐 하고' in g or '같이 놀까' in g) and ('소민' not in g),
                            'dataMood': mi1['dataMood'], 'show': mi1['show'], 'mvSrc': mi1['mvSrc']}
                if key == 'star': SHOT(p1, 'localv7-10-star-affection.png')
                p1.wait_for_timeout(500)
                p1.locator('#soloBack').click(); p1.wait_for_timeout(280)
        report['six_chars'] = six
        report['all_six_greet_ok'] = all(v['greet_ok'] for v in six.values())
        report['six_head_mood_set'] = all(v['dataMood'] == 'affection' for v in six.values())
        # 6종 모두 8가지 행동 영상이 있으므로 머리 톡톡 → 각 캐릭터 affection 영상이 실제로 재생된다
        report['six_affection_play_ok'] = all(six[k]['show'] is True and six[k]['mvSrc'].endswith(k + '-affection.mp4') for k in six)
        ctx1.close()

        # ================= C) Gemini Live(가짜 WS): 도구·이름·키워드 =================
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
        p2.locator('.fairy-btn[data-fairy="ruby"]').click()
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=9000)
        p2.wait_for_timeout(600)
        setup = p2.evaluate("window.__gemini.setups[0]")
        prompt_text = setup['systemInstruction']['parts'][0]['text']
        decls = setup['tools'][0]['functionDeclarations']
        names = [d['name'] for d in decls]
        expr_enum = [d for d in decls if d['name'] == 'set_expression'][0]['parameters']['properties']['expression']['enum']
        report['tools_names'] = names
        report['expr_enum'] = expr_enum
        report['tools_ok'] = ('set_expression' in names) and ('set_caller_name' in names) and (expr_enum == MOODS)
        report['prompt_checks'] = {
            'name_rule': '[이름 부르기]' in prompt_text,
            'no_fixed_name': ('소민' not in prompt_text),
            'no_age_gender_fix': ('5살 여자아이' not in prompt_text),
            'nose_touch': '[터치: 코]' in prompt_text,
            'expr_tool_rule': 'set_expression' in prompt_text,
            'name_tool_rule': 'set_caller_name' in prompt_text,
            'asks_name': '너는 이름이 뭐야' in prompt_text,
        }
        report['prompt_ok'] = all(report['prompt_checks'].values())
        first = p2.evaluate("window.__gemini.clientTexts[0]")
        report['first_client_text'] = first
        report['first_text_ok'] = ('[통화 시작]' in first) and ('이름' in first) and ('루비핑' in first) and ('소민' not in first) and ('과장' in first)
        p2.wait_for_timeout(900)

        # set_expression 도구 호출 → 영상 전환 + toolResponse
        p2.evaluate("window.__geminiExpr('kiss')")
        wait_mood(p2, 'kiss'); p2.wait_for_timeout(300)
        SHOT(p2, 'localv7-11-ai-ruby-kiss-tool.png')
        tr = p2.evaluate("window.__gemini.toolResponses.flat()")
        report['expr_tool_response'] = tr
        report['expr_tool_ok'] = any(r.get('name') == 'set_expression' and r.get('response', {}).get('ok') is True and r.get('response', {}).get('expression') == 'kiss' for r in tr) and mood_info(p2)['mvSrc'].endswith('ruby-kiss.mp4')
        wait_mood_end(p2)

        # set_caller_name 도구 호출 → 받침에 맞춘 아/야
        names_res = {}
        for raw, expect in [('지민', '지민아'), ('유나', '유나야'), ('민준', '민준아'), ('서윤', '서윤아'), ('하늘', '하늘아')]:
            p2.evaluate("(n) => window.__geminiSetName(n)", raw); p2.wait_for_timeout(350)
            names_res[raw] = {'caller': mood_info(p2)['caller'], 'dataCaller': mood_info(p2)['dataCaller'], 'expect': expect}
        report['name_vocative'] = names_res
        report['name_vocative_ok'] = all(v['caller'] == v['expect'] and v['dataCaller'] == v['expect'] for v in names_res.values())
        tr2 = p2.evaluate("window.__gemini.toolResponses.flat().filter(r => r.name === 'set_caller_name')")
        report['name_tool_response_last'] = tr2[-1]
        report['name_tool_ok'] = tr2 and tr2[-1]['response'].get('callAs') == '하늘아' and tr2[-1]['response'].get('ok') is True
        p2.wait_for_timeout(700)
        report['name_reply_bubble'] = p2.locator('#soloBubble').text_content()
        report['name_reply_ok'] = '하늘아' in report['name_reply_bubble']

        # 응답 키워드 보조(도구 호출 없이) → 까꿍
        p2.wait_for_timeout(3500)  # 도구 호출 후 1.5초·이전 영상 종료 대기
        p2.evaluate("window.__geminiServerSay('까꿍! 찾았다!')")
        wait_mood(p2, 'peekaboo')
        report['keyword_peekaboo_ok'] = mood_info(p2)['mvSrc'].endswith('ruby-peekaboo.mp4')
        p2.wait_for_timeout(900)

        # 코 터치 → [터치: 코] + sneeze
        p2.wait_for_timeout(3600)
        tap(p2, 49, 41)
        p2.wait_for_function("window.__gemini.clientTexts.some(t => t.indexOf('[터치: 코]') === 0)", timeout=2500)
        wait_mood(p2, 'sneeze')
        report['ai_nose_touch_ok'] = True
        SHOT(p2, 'localv7-12-ai-ruby-nose.png')
        p2.wait_for_timeout(4200)

        # 같은 부위 3연타 → [터치: 배] [행동: 삐짐]
        for _ in range(3):
            tap(p2, 50, 70); p2.wait_for_timeout(200)
        p2.wait_for_function("window.__gemini.clientTexts.some(t => t.indexOf('[터치: 배] [행동: 삐짐]') === 0)", timeout=3000)
        report['ai_pout_touch_ok'] = True
        SHOT(p2, 'localv7-13-ai-ruby-pout.png')
        ctx2.close()

        # C2) 전사 이름 백업 + 이름 없는 첫 대화
        ctx2b = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, service_workers='block',
                                    permissions=['camera', 'microphone'])
        ctx2b.add_init_script(INIT_HOOKS)
        ctx2b.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2b.add_init_script(f.read())
        p2b = ctx2b.new_page()
        p2b.on('console', lambda m: errors.append(f"[ai2][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2b.on('pageerror', lambda e: errors.append(f"[ai2][pageerror] {e}"))
        p2b.goto(BASE, wait_until='load'); p2b.wait_for_timeout(700)
        p2b.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2b.wait_for_timeout(360)
        p2b.locator('.fairy-btn[data-fairy="cat"]').click()
        p2b.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=9000)
        report['cat_prompt_no_name'] = '소민' not in p2b.evaluate("window.__gemini.setups[0]['systemInstruction']['parts'][0]['text']")
        report['cat_first_text_ok'] = ('나비' in p2b.evaluate("window.__gemini.clientTexts[0]")) and ('이름' in p2b.evaluate("window.__gemini.clientTexts[0]"))
        p2b.evaluate("window.__geminiUserSays('내 이름은 서윤이야')"); p2b.wait_for_timeout(300)
        report['ai_name_backup'] = mood_info(p2b)['caller']
        report['ai_name_backup_ok'] = report['ai_name_backup'] == '서윤아'
        ctx2b.close()

        # ================= D) 서비스워커 v12 =================
        ctx3 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, permissions=['camera', 'microphone'])
        p3 = ctx3.new_page()
        p3.on('console', lambda m: errors.append(f"[sw][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p3.on('pageerror', lambda e: errors.append(f"[sw][pageerror] {e}"))
        p3.goto(BASE, wait_until='load'); p3.wait_for_timeout(2400)
        p3.evaluate("navigator.serviceWorker && navigator.serviceWorker.ready.then(() => true)")
        p3.wait_for_timeout(1800)
        report['sw_cache_names'] = p3.evaluate("caches.keys()")
        report['sw_has_v12'] = 'somin-magic-call-v12' in (report['sw_cache_names'] or [])
        urls = sw_cache_urls(p3, 'somin-magic-call-v12') or []
        report['sw_precache_ok'] = all(any(u.endswith(s) for u in urls) for s in ['/assets/ruby.mp4', '/assets/star.mp4', '/assets/rabbit.mp4', '/assets/moods-manifest.json', '/assets/thumb-ruby.jpg'])
        p3.locator('.fairy-btn[data-fairy="ruby"]').click(); wait_base(p3); p3.wait_for_timeout(1600)
        tap(p3, 50, 25); wait_mood(p3, 'affection'); p3.wait_for_timeout(900)
        urls2 = sw_cache_urls(p3, 'somin-magic-call-v12') or []
        p3.wait_for_timeout(2500)
        urls3 = sw_cache_urls(p3, 'somin-magic-call-v12') or []
        report['sw_mood_runtime_cached'] = any(u.endswith('/assets/ruby-affection.mp4') for u in urls2) or any(u.endswith('/assets/ruby-affection.mp4') for u in urls3)
        report['sw_prefetch_all_ruby'] = sum(1 for u in urls3 if '/assets/ruby-' in u)
        ctx3.close()

        browser.close()
    httpd.shutdown()
    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'moods_local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
