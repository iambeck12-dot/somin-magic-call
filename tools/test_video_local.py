# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 실사 영상 버전(v5) 로컬 E2E 검증.
- 홈: 테마 탭 2종(요정·동물), 실사 얼굴 썸네일 6종 로딩, 동화 탭 없음
- 통화: 6종 9:16 4초 루프 영상이 실제로 재생(readyState·currentTime·videoWidth)되는지
- 버튼: 하트·딸기·춤·마법·대답 CSS 반응
- 가짜 Gemini WS: thinking/speaking/listening 상태 + 프롬프트/목소리/톤
- 키 없는 기기 TTS 폴백
- 가짜 PeerJS: 모드 B(요정 화면)에서도 영상 재생 + 하트 반응
- 서비스워커(v5) 캐시 동작 + 콘솔 에러 0건
"""
import json, os, re, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8768
BASE = f"http://localhost:{PORT}/index.html"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_gemini_ws.js')
FAKE_PEER = os.path.join(os.path.dirname(__file__), 'fake_peer.js')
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

VIDEO_STATE = """(() => {
  const f = document.getElementById('%s');
  if(!f) return null;
  const v = f.querySelector('video');
  if(!v) return {frame:true, video:false, cls:f.className, expr:f.dataset.expr||null, bg:f.style.backgroundImage};
  return { frame:true, video:true, cls:f.className, expr:f.dataset.expr||null, bg:f.style.backgroundImage,
    src:v.getAttribute('src'), rs:v.readyState, vw:v.videoWidth, vh:v.videoHeight, dur:v.duration,
    ct:v.currentTime, paused:v.paused, ended:v.ended, loop:v.loop, muted:v.muted, poster:v.getAttribute('poster'),
    err: v.error ? v.error.code : 0 };
})()"""

def solve_gate(p):
    t = p.locator('#dadQuestion').text_content()
    nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
    p.locator('#dadAnswer').fill(str(nums[0] + nums[1]))
    p.locator('#dadGateBtn').click()
    p.wait_for_timeout(150)

def img_stats(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    crop = im.crop((int(w * 0.28), int(h * 0.28), int(w * 0.72), int(h * 0.60)))
    px = list(crop.getdata())
    n = len(px)
    mean = [sum(c[i] for c in px) / n for i in range(3)]
    var = sum(sum((c[i] - mean[i]) ** 2 for i in range(3)) for c in px) / n
    return {'std': round(var ** 0.5, 1), 'unique': len(set(px))}

def main():
    httpd = serve()
    errors = []
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= 1) 홈: 테마 2종 · 실사 썸네일 6종 =================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, service_workers='block',
                                  permissions=['camera', 'microphone'])
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[home][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[home][pageerror] {e}"))
        p.goto(BASE, wait_until='load'); p.wait_for_timeout(800)

        tabs = p.locator('#themeTabs .theme-tab')
        report['theme_tabs'] = tabs.count()
        report['theme_tab_labels'] = [t.inner_text().replace('\n', ' ').strip() for t in tabs.all()]
        report['theme_tab_ids'] = [t.get_attribute('data-theme') for t in tabs.all()]
        report['default_theme'] = p.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        report['home_no_story_text'] = ('동화' not in p.locator('#home').inner_text()) and ('유니' not in p.locator('#home').inner_text())
        report['home_no_file_input'] = p.locator('input[type=file]').count() == 0

        def theme_info():
            return p.evaluate("""(() => {
              const bs=[...document.querySelectorAll('.fairy-btn')];
              return { keys: bs.map(b=>b.dataset.fairy), names:[...document.querySelectorAll('.fairy-name')].map(n=>n.textContent),
                       imgs: bs.map(b=>{ const i=b.querySelector('img.fairy-thumb'); return i ? {src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0, w:i.naturalWidth, h:i.naturalHeight} : null; }) };
            })()""")

        report['fairy_theme'] = theme_info()
        p.wait_for_timeout(300)
        report['fairy_theme'] = theme_info()
        SHOT(p, 'localv5-01-home-fairy.png')
        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(650)
        report['animal_theme'] = theme_info()
        report['animal_home_class'] = p.evaluate("document.getElementById('home').className")
        report['animal_tip'] = p.locator('#homeTip').text_content()
        SHOT(p, 'localv5-02-home-animal.png')
        p.reload(wait_until='load'); p.wait_for_timeout(700)
        report['theme_persisted'] = p.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(500)

        # ================= 2) 6종 실사 영상 재생 =================
        chars = {}
        all_keys = [('fairy', ['ruby', 'star', 'ribbon']), ('animal', ['cat', 'dog', 'rabbit'])]
        for tid, keys in all_keys:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(450)
            for key in keys:
                p.locator(f'.fairy-btn[data-fairy="{key}"]').click()
                try:
                    p.wait_for_function("(() => { const f=document.getElementById('soloFairy'); const v=f&&f.querySelector('video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=8000)
                    ready = True
                except Exception:
                    ready = False
                p.wait_for_timeout(450)
                st1 = p.evaluate(VIDEO_STATE % 'soloFairy')
                p.wait_for_timeout(700)
                st2 = p.evaluate(VIDEO_STATE % 'soloFairy')
                shot_name = f'localv5-03-{key}.png'
                SHOT(p, shot_name)
                stat = img_stats(os.path.join(SHOTS, shot_name))
                chars[key] = {
                    'ready': ready, 'src': st1.get('src'), 'poster': st1.get('poster'),
                    'size': [st1.get('vw'), st1.get('vh')], 'duration': round(st1.get('dur') or 0, 2),
                    'loop': st1.get('loop'), 'muted': st1.get('muted'), 'paused1': st1.get('paused'), 'paused2': st2.get('paused'),
                    't1': round(st1.get('ct') or 0, 2), 't2': round(st2.get('ct') or 0, 2),
                    'advancing': (st2.get('ct') or 0) > (st1.get('ct') or 0) + 0.1,
                    'name': p.locator('#soloName').text_content(),
                    'frame_bg_has_poster': ('assets/' + key + '.jpg') in (st1.get('bg') or ''),
                    'err': st1.get('err'), 'shot_std': stat['std'], 'shot_unique': stat['unique'],
                }
                p.locator('#soloBack').click(); p.wait_for_timeout(260)
        report['characters'] = chars
        report['all_6_videos_playing'] = all(v['ready'] and v['advancing'] and not v['paused2'] and v['loop'] and v['muted']
                                              and v['size'] == [720, 1280] and v['err'] == 0 and v['shot_std'] > 15
                                              for v in chars.values())

        # ================= 3) 버튼 반응 (루비핑) =================
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2; })()", timeout=8000)
        p.wait_for_timeout(500)
        report['solo_before_ai_greet'] = p.locator('#soloBubble').text_content()
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(220)
        report['heart_expr'] = p.evaluate("document.getElementById('soloFairy').dataset.expr")
        report['heart_stickers'] = p.locator('#soloFx .sticker').count()
        report['heart_shadow_glow'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).boxShadow.includes('rgb(255, 209, 102)') || getComputedStyle(document.getElementById('soloFairy')).boxShadow.includes('255, 209, 102')")
        SHOT(p, 'localv5-04-heart.png')
        p.wait_for_timeout(1100)
        p.locator('#soloDock [data-act="strawberry"]').click(); p.wait_for_timeout(140)
        report['strawberry_eating_class'] = p.evaluate("document.getElementById('soloFairy').classList.contains('eating')")
        report['strawberry_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        SHOT(p, 'localv5-05-strawberry.png')
        p.wait_for_timeout(800)
        p.locator('#soloDock [data-act="dance"]').click(); p.wait_for_timeout(300)
        report['dance_wrap_class'] = p.evaluate("document.getElementById('soloFairyWrap').classList.contains('dancing')")
        report['dance_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        SHOT(p, 'localv5-06-dance.png')
        p.wait_for_timeout(700)
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(180)
        report['magic_frame_class'] = p.evaluate("document.getElementById('soloFairy').classList.contains('magic')")
        report['magic_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        report['magic_stickers'] = p.locator('#soloFx .sticker').count()
        report['magic_flash_on'] = p.evaluate("document.getElementById('soloFlash').classList.contains('on')")
        SHOT(p, 'localv5-07-magic.png')
        p.wait_for_timeout(900)
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(220)
        report['answer_pop_shown'] = p.locator('#answerPop.show').count() == 1
        SHOT(p, 'localv5-08-answer.png')
        p.locator('#answerPop [data-ans="yes"]').click(); p.wait_for_timeout(300)
        report['answer_yes_expr'] = p.evaluate("document.getElementById('soloFairy').dataset.expr")
        report['answer_pop_hidden'] = p.locator('#answerPop.show').count() == 0
        report['video_still_playing_after_buttons'] = p.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v && !v.paused && v.readyState>=2; })()")
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        report['home_after_end'] = p.locator('#home.active').count() == 1
        report['solo_video_paused_after_end'] = p.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return !v || v.paused; })()")
        ctx.close()

        # ================= 4) 아빠 설정 + AI(가짜 WS) + 목소리 톤 =================
        ctx2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx2.add_init_script(INIT_HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); localStorage.setItem('somin.dailyNote', '양치 잘하기'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[ai][pageerror] {e}"))
        p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(700)

        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200); solve_gate(p2)
        report['tone_default_selected'] = p2.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        report['tone_btns'] = [b.inner_text().replace('\n', ' ') for b in p2.locator('#dadTone .tone-btn').all()]
        p2.locator('#dadClose').click(); p2.wait_for_timeout(150)

        # 나비(고양이) 통화: thinking → speaking → listening + 하트 반응
        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(450)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=8000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'thinking'", timeout=6000)
        p2.wait_for_timeout(150)
        report['ai_thinking_state'] = p2.evaluate("window.__stage.state")
        report['ai_thinking_anim'] = p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        report['ai_cat_video_ready'] = p2.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v ? {rs:v.readyState, vw:v.videoWidth, vh:v.videoHeight, paused:v.paused} : null; })()")
        SHOT(p2, 'localv5-09-cat-thinking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
        p2.wait_for_timeout(280)
        report['ai_speaking_state'] = p2.evaluate("window.__stage.state")
        report['ai_speaking_anim'] = p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        pcm = p2.evaluate("window.__pcm")
        report['pcm_rate_fairy'] = pcm[0]['rate'] if pcm else None
        SHOT(p2, 'localv5-10-cat-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        report['ai_listening_state'] = p2.evaluate("window.__stage.state")
        report['ai_listening_anim'] = p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")

        n_pcm_before = p2.evaluate("window.__pcm.length")
        p2.locator('#soloDock [data-act="heart"]').click()
        p2.wait_for_function("window.__stage.state === 'think'", timeout=2000)
        report['ai_button_think_state'] = p2.evaluate("window.__stage.state")
        p2.wait_for_function("window.__pcm.length > %d" % n_pcm_before, timeout=6000)
        report['ai_cat_heart_reply'] = p2.locator('#soloBubble').text_content()
        SHOT(p2, 'localv5-11-cat-heart-reply.png')
        setup = p2.evaluate("window.__gemini.setups[0]")
        prompt_text = setup['systemInstruction']['parts'][0]['text']
        report['cat_setup_model'] = setup['model']
        report['cat_setup_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['cat_prompt_has_nabi'] = ('나비' in prompt_text) and ('~냥' in prompt_text)
        report['cat_prompt_has_slow_hint'] = '천천히 또박또박' in prompt_text
        report['cat_prompt_has_note'] = '오늘의 한 마디: 양치 잘하기' in prompt_text
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 귀엽게 → 토토(토끼) + PCM ×1.04
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200); solve_gate(p2)
        p2.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p2.wait_for_timeout(100)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        report['tone_baby_saved'] = p2.evaluate("localStorage.getItem('somin.voiceTone2')")
        report['key_kept_after_save'] = p2.evaluate("localStorage.getItem('somin.geminiKey')") == KEY
        p2.evaluate("window.__pcm.length = 0")
        p2.locator('.fairy-btn[data-fairy="rabbit"]').click()
        p2.wait_for_function("window.__pcm.length >= 1", timeout=8000)
        pcm3 = p2.evaluate("window.__pcm")
        report['pcm_rate_baby'] = pcm3[0]['rate'] if pcm3 else None
        setup_r = p2.evaluate("window.__gemini.setups[1]")
        prompt_r = setup_r['systemInstruction']['parts'][0]['text']
        report['rabbit_prompt_has_toto'] = ('토토' in prompt_r)
        report['rabbit_video_playing'] = p2.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v ? {rs:v.readyState, vw:v.videoWidth, paused:v.paused, src:v.getAttribute('src')} : null; })()")
        SHOT(p2, 'localv5-12-rabbit-speaking.png')
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 소민이 전용 동화 탭이 사라졌는지: localStorage에 story가 남아 있어도 fairy로 열림
        p2.evaluate("localStorage.setItem('somin.theme','story')")
        p2.reload(wait_until='load'); p2.wait_for_timeout(600)
        report['legacy_story_theme_falls_back'] = p2.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        ctx2.close()

        # ================= 5) 키 없는 기기 TTS 폴백 + 영상 =================
        ctx4 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx4.add_init_script(INIT_HOOKS)
        p4 = ctx4.new_page()
        p4.on('console', lambda m: errors.append(f"[tts][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p4.on('pageerror', lambda e: errors.append(f"[tts][pageerror] {e}"))
        p4.goto(BASE, wait_until='load'); p4.wait_for_timeout(600)
        p4.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p4.wait_for_timeout(420)
        p4.locator('.fairy-btn[data-fairy="dog"]').click(); p4.wait_for_timeout(2400)
        tts = p4.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
        report['tts_default_last'] = tts[-1] if tts else None
        report['tts_default_bubble'] = p4.locator('#soloBubble').text_content()
        report['tts_dog_video'] = p4.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v ? {rs:v.readyState, vw:v.videoWidth, vh:v.videoHeight, paused:v.paused, ct:Math.round(v.currentTime*100)/100} : null; })()")
        SHOT(p4, 'localv5-13-dog-tts.png')
        p4.locator('#soloDock [data-act="heart"]').click(); p4.wait_for_timeout(400)
        report['tts_heart_bubble'] = p4.locator('#soloBubble').text_content()
        p4.locator('#soloEnd').click(); p4.wait_for_timeout(2300)
        report['tts_back_home'] = p4.locator('#home.active').count() == 1
        ctx4.close()

        # ================= 6) 가짜 PeerJS: 모드 B 요정 화면 영상 =================
        ctxAB = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, service_workers='block',
                                    permissions=['camera', 'microphone'])
        with open(FAKE_PEER, encoding='utf-8') as f:
            ctxAB.add_init_script(f.read())
        A = ctxAB.new_page(); B = ctxAB.new_page()
        A.on('console', lambda m: errors.append(f"[child][console.{m.type}] {m.text}") if m.type == 'error' else None)
        A.on('pageerror', lambda e: errors.append(f"[child][pageerror] {e}"))
        B.on('console', lambda m: errors.append(f"[parent][console.{m.type}] {m.text}") if m.type == 'error' else None)
        B.on('pageerror', lambda e: errors.append(f"[parent][pageerror] {e}"))
        A.goto(BASE, wait_until='load'); A.wait_for_timeout(600)
        # 소민이 폰: 먼저 요정을 골라 state.solo.fairy를 정하고 홈으로 돌아온 뒤 실시간 통화 시작
        A.locator('.fairy-btn[data-fairy="star"]').click(); A.wait_for_timeout(700)
        A.locator('#soloBack').click(); A.wait_for_timeout(300)
        A.locator('#btnRealtime').click(); A.wait_for_timeout(350)
        A.locator('#btnHost').click()
        try:
            A.wait_for_function("document.getElementById('waitStatus').textContent.includes('준비 완료')", timeout=20000)
            report['host_ready'] = True
        except Exception:
            report['host_ready'] = False
            report['host_wait_status'] = A.locator('#waitStatus').text_content()
        room = A.locator('#waitCode').text_content().strip()
        fkey = A.locator('#familyKey').input_value()
        B.goto(BASE + f"?room={room}&join=1&key={fkey}", wait_until='load')
        try:
            A.wait_for_selector('#call.active', timeout=25000)
            B.wait_for_selector('#call.active', timeout=25000)
            report['call_connected'] = True
        except Exception:
            report['call_connected'] = False
        A.wait_for_timeout(1500)
        if report.get('call_connected'):
            report['A_remoteA_video'] = A.evaluate("(() => { const v=document.getElementById('remoteA'); return v ? {w:v.videoWidth,h:v.videoHeight,rs:!!v.srcObject} : null })()")
            SHOT(A, 'localv5-14-callA-child.png')
            # 모드 B 전환
            B.locator('.mode-btn[data-mode="B"]').click(); A.wait_for_timeout(1600)
            report['A_modeB_child_shown'] = A.locator('#modeBChild').is_visible()
            report['B_modeB_parent_shown'] = B.locator('#modeBParent').is_visible()
            bst = A.evaluate(VIDEO_STATE % 'bFairy')
            report['A_modeB_char_video'] = bst
            report['A_modeB_char_playing'] = bool(bst and bst.get('video') and (bst.get('ready') or bst.get('rs', 0) >= 2) and not bst.get('paused') and bst.get('vw') == 720)
            A.wait_for_timeout(600)
            bst2 = A.evaluate(VIDEO_STATE % 'bFairy')
            report['A_modeB_advancing'] = bool(bst2 and bst2.get('ct', 0) > (bst.get('ct', 0) + 0.1))
            SHOT(A, 'localv5-15-modeB-child.png')
            B.locator('#remoteLines .line-btn').first.click(); A.wait_for_timeout(600)
            report['A_modeB_after_line'] = A.evaluate(VIDEO_STATE % 'bFairy')
            report['A_modeB_bubble'] = A.locator('#bBubble').text_content()
            SHOT(A, 'localv5-16-modeB-child-line.png')
            A.locator('.mode-btn[data-mode="A"]').click(); A.wait_for_timeout(500)
            report['B_back_to_A'] = B.locator('#panelA.active').count() == 1
            B.locator('#callHangup').click(); A.wait_for_timeout(1200)
            report['A_after_hangup_home'] = A.locator('#home.active').count() == 1
        ctxAB.close()

        # ================= 7) 서비스워커 v5 캐시 + 오프라인 영상 =================
        ctx7 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, permissions=['camera', 'microphone'])
        p7 = ctx7.new_page()
        p7.on('console', lambda m: errors.append(f"[sw][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p7.on('pageerror', lambda e: errors.append(f"[sw][pageerror] {e}"))
        p7.goto(f"http://localhost:{PORT}/index.html", wait_until='load'); p7.wait_for_timeout(1800)
        p7.evaluate("navigator.serviceWorker && navigator.serviceWorker.ready.then(() => true)")
        p7.wait_for_timeout(1500)
        report['sw_controller'] = p7.evaluate("!!navigator.serviceWorker.controller")
        report['sw_cache_names'] = p7.evaluate("caches.keys()")
        report['sw_cached_assets'] = p7.evaluate("""(async () => { const k = await caches.keys(); if(!k.length) return []; const c = await caches.open(k[0]); const ks = await c.keys(); return ks.map(r => new URL(r.url).pathname.split('/').pop()).filter(x => /thumb-|^\\w+\\.jpg$|index\\.html|sw\\.js|peerjs/.test(x)); })()""")
        p7.locator('.fairy-btn[data-fairy="ruby"]').click()
        try:
            p7.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=8000)
            report['sw_video_ready_online'] = True
        except Exception:
            report['sw_video_ready_online'] = False
        p7.wait_for_timeout(800)
        report['sw_cached_video_after_play'] = p7.evaluate("""(async () => { const k = await caches.keys(); const c = await caches.open(k[0]); const ks = await c.keys(); return ks.map(r => new URL(r.url).pathname).filter(x => x.endsWith('.mp4')); })()""")
        # 오프라인으로 전환 → 같은 페이지 재로드 + 루비핑 영상 캐시 재생
        ctx7.set_offline(True)
        try:
            p7.reload(wait_until='load'); p7.wait_for_timeout(900)
            report['sw_offline_home_loaded'] = p7.locator('#home.active').count() == 1
            report['sw_offline_thumb_ok'] = p7.evaluate("(() => { const i=document.querySelector('.fairy-btn img.fairy-thumb'); return !!(i && i.complete && i.naturalWidth>0); })()")
            p7.locator('.fairy-btn[data-fairy="ruby"]').click()
            try:
                p7.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=8000)
                report['sw_offline_video_ready'] = True
            except Exception:
                report['sw_offline_video_ready'] = False
            p7.wait_for_timeout(700)
            report['sw_offline_video_state'] = p7.evaluate(VIDEO_STATE % 'soloFairy')
            SHOT(p7, 'localv5-17-offline-ruby.png')
        except Exception as e:
            report['sw_offline_error'] = str(e)
        ctx7.set_offline(False)
        ctx7.close()

        browser.close()
    httpd.shutdown()
    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'video_local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
