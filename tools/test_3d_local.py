# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 3D 멀티테마·목소리 톤 로컬 E2E 검증.
가짜 Gemini WebSocket(tools/fake_gemini_ws.js) 주입 + 합성 24kHz PCM 재생으로
테마 탭 3종(9캐릭터) · Three.js 3D 캐릭터 렌더링/동작 · Web Audio 피치업 · TTS 피치 ·
아빠 설정창 목소리 톤 선택 · WebGL 미지원 2D 폴백 · 콘솔 에러 0건을 확인한다."""
import json, os, re, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8767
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

def solve_gate(p):
    t = p.locator('#dadQuestion').text_content()
    nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
    p.locator('#dadAnswer').fill(str(nums[0] + nums[1]))
    p.locator('#dadGateBtn').click()
    p.wait_for_timeout(150)

def img_stats(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    crop = im.crop((int(w * 0.3), int(h * 0.30), int(w * 0.7), int(h * 0.55)))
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

        # ================= 1) 홈 테마 탭 3종 · 9캐릭터 =================
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, service_workers='block',
                                  permissions=['camera', 'microphone'])
        ctx.add_init_script(INIT_HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[home][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[home][pageerror] {e}"))
        p.goto(BASE, wait_until='load'); p.wait_for_timeout(700)

        tabs = p.locator('#themeTabs .theme-tab')
        report['theme_tabs'] = tabs.count()
        report['theme_tab_labels'] = [t.inner_text().replace('\n', ' ').strip() for t in tabs.all()]
        report['default_theme_selected'] = p.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        report['default_btn_fairy_keys'] = [b.get_attribute('data-fairy') for b in p.locator('.fairy-btn').all()]
        report['default_btn_names'] = [n.inner_text() for n in p.locator('.fairy-name').all()]
        report['home_has_no_file_input'] = p.locator('input[type=file]').count() == 0
        report['home_has_no_photo_import_text'] = ('불러오기' not in p.locator('#home').inner_text())
        SHOT(p, 'local3d-01-home-fairy.png')

        themes = {}
        for tid in ['animal', 'story']:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(520)
            themes[tid] = {
                'keys': [b.get_attribute('data-fairy') for b in p.locator('.fairy-btn').all()],
                'names': [n.inner_text() for n in p.locator('.fairy-name').all()],
                'home_class': p.evaluate("document.getElementById('home').className"),
                'tip': p.locator('#homeTip').text_content(),
                'saved': p.evaluate("localStorage.getItem('somin.theme')"),
            }
            SHOT(p, f'local3d-02-home-{tid}.png')
        report['themes'] = themes
        p.reload(wait_until='load'); p.wait_for_timeout(600)
        report['theme_persisted_after_reload'] = p.locator('#themeTabs .theme-tab[aria-selected="true"]').get_attribute('data-theme')
        report['home_story_btn_keys'] = [b.get_attribute('data-fairy') for b in p.locator('.fairy-btn').all()]
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(400)

        # ================= 2) 9캐릭터 3D 렌더링 =================
        chars = {}
        for tid, keys in [('fairy', ['ruby', 'star', 'ribbon']), ('animal', ['cat', 'dog', 'rabbit']), ('story', ['unicorn', 'mermaid', 'dino'])]:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(420)
            for key in keys:
                p.locator(f'.fairy-btn[data-fairy="{key}"]').click()
                try:
                    p.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=12000)
                    ok3d = True
                except Exception:
                    ok3d = False
                p.wait_for_timeout(650)
                st = p.evaluate("(() => { const s = window.__s3d; const c = document.getElementById('solo3d'); return { ok: s.ok, key: s.key, meshes: s.char ? s.char.children.length : 0, cw: c.width, ch: c.height, name: document.getElementById('soloName').textContent }; })()")
                shot_name = f'local3d-03-{key}.png'
                SHOT(p, shot_name)
                stat = img_stats(os.path.join(SHOTS, shot_name))
                chars[key] = {'mode3d': ok3d, 's3d_ok': st['ok'], 's3d_key': st['key'], 'name': st['name'],
                              'meshes': st['meshes'], 'canvas': [st['cw'], st['ch']], 'std': stat['std'], 'unique_colors': stat['unique']}
                p.locator('#soloBack').click(); p.wait_for_timeout(280)
        report['characters_3d'] = chars
        report['all_9_3d_rendered'] = all(v['mode3d'] and v['s3d_ok'] and v['s3d_key'] == k and v['meshes'] > 8 and v['unique_colors'] > 120
                                          for k, v in chars.items())

        # ================= 3) 3D 동작(하트·딸기·춤·마법) · AI 상태 =================
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(420)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=12000)
        p.wait_for_timeout(400)
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(250)
        report['3d_heart_particles_active'] = p.evaluate("window.__s3d.pool.filter(x => x.life > 0 && x.heart).length")
        report['3d_expr_heart'] = p.evaluate("window.__s3d.expr")
        SHOT(p, 'local3d-04-heart.png')
        p.locator('#soloDock [data-act="strawberry"]').click(); p.wait_for_timeout(350)
        report['3d_eat_started'] = p.evaluate("window.__s3d.eatStart > 0")
        SHOT(p, 'local3d-05-strawberry.png')
        p.wait_for_timeout(700)
        p.locator('#soloDock [data-act="dance"]').click(); p.wait_for_timeout(400)
        report['3d_dancing'] = p.evaluate("window.__s3d.danceUntil > performance.now()")
        SHOT(p, 'local3d-06-dance.png')
        p.wait_for_timeout(600)
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(500)
        report['3d_magic_crown_visible'] = p.evaluate("window.__s3d.accKind === 'crown' && window.__s3d.accCrown.visible && !window.__s3d.accEars.visible")
        report['3d_magic_particles_active'] = p.evaluate("window.__s3d.pool.filter(x => x.life > 0 && !x.heart).length")
        SHOT(p, 'local3d-07-magic-crown.png')
        p.wait_for_timeout(800)
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(500)
        report['3d_magic_catears_visible'] = p.evaluate("window.__s3d.accKind === 'catears' && window.__s3d.accEars.visible && !window.__s3d.accCrown.visible")
        SHOT(p, 'local3d-08-magic-catears.png')
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        report['home_after_end'] = p.locator('#home.active').count() == 1
        report['3d_loop_stopped_after_end'] = p.evaluate("!window.__s3d.raf && !window.__s3d.ok")
        ctx.close()

        # ================= 4) 아빠 설정창 목소리 톤 + 실시간 AI(가짜 WS) + PCM 피치 =================
        ctx2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx2.add_init_script(INIT_HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); localStorage.setItem('somin.dailyNote', '양치 잘하기'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[ai3d][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[ai3d][pageerror] {e}"))
        p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(600)

        # 기본값: 저장된 톤 없음 → 요정 하이톤(fairy)
        report['tone_default_storage'] = p2.evaluate("localStorage.getItem('somin.voiceTone')")
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200)
        solve_gate(p2)
        report['tone_default_selected'] = p2.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        report['tone_btn_labels'] = [b.inner_text().replace('\n', ' ') for b in p2.locator('#dadTone .tone-btn').all()]
        report['legacy_storage_keys_intact'] = p2.evaluate("localStorage.getItem('somin.geminiKey')") == KEY and p2.evaluate("localStorage.getItem('somin.dailyNote')") == '양치 잘하기'
        SHOT(p2, 'local3d-09-dad-tone.png')

        # 아기톤 선택 → 저장 → localStorage
        p2.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p2.wait_for_timeout(120)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        report['tone_baby_saved'] = p2.evaluate("localStorage.getItem('somin.voiceTone')")
        report['key_note_kept_after_save'] = p2.evaluate("localStorage.getItem('somin.geminiKey')") == KEY and p2.evaluate("localStorage.getItem('somin.dailyNote')") == '양치 잘하기'

        # 새로고침 후 설정창 → 아기톤 유지, 다시 요정 하이톤으로 저장
        p2.reload(wait_until='load'); p2.wait_for_timeout(500)
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200); solve_gate(p2)
        report['tone_baby_restored_in_form'] = p2.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        p2.locator('#dadTone .tone-btn[data-tone="fairy"]').click(); p2.wait_for_timeout(100)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        report['tone_fairy_saved'] = p2.evaluate("localStorage.getItem('somin.voiceTone')")

        # 동물 '나비' 통화: 3D + AI(가짜 WS) + PCM 피치 ×1.22 + 생각/말하기/듣기 3D 상태
        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(450)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=8000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'thinking'", timeout=6000)
        p2.wait_for_timeout(120)
        report['3d_state_thinking'] = p2.evaluate("window.__s3d.state")
        report['3d_think_ring_visible'] = p2.evaluate("!!(window.__s3d.sparkRing && window.__s3d.sparkRing.visible)")
        SHOT(p2, 'local3d-10-cat-thinking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
        p2.wait_for_timeout(260)
        report['3d_state_speaking'] = p2.evaluate("window.__s3d.state")
        report['3d_mouth_smooth'] = round(p2.evaluate("window.__s3d.mouthSmooth"), 3)
        report['3d_speak_particles'] = p2.evaluate("window.__s3d.pool.filter(x => x.life > 0).length")
        pcm = p2.evaluate("window.__pcm")
        report['pcm_playbacks'] = len(pcm)
        report['pcm_rate_fairy'] = pcm[0]['rate'] if pcm else None
        report['pcm_dur_values'] = [round(x['dur'], 3) for x in pcm[:3]]
        SHOT(p2, 'local3d-11-cat-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        report['3d_state_listening'] = p2.evaluate("window.__s3d.state")

        # 버튼 → [버튼: 하트] + thinking 3D 상태 → 반응 말하기
        n_pcm_before = p2.evaluate("window.__pcm.length")
        p2.locator('#soloDock [data-act="heart"]').click()
        p2.wait_for_function("window.__s3d.state === 'think'", timeout=2000)
        report['3d_state_think_on_button'] = p2.evaluate("window.__s3d.state")
        p2.wait_for_function("window.__pcm.length > %d" % n_pcm_before, timeout=6000)
        report['cat_heart_reply'] = p2.locator('#soloBubble').text_content()
        SHOT(p2, 'local3d-12-cat-heart.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)

        setup = p2.evaluate("window.__gemini.setups[0]")
        prompt_text = setup['systemInstruction']['parts'][0]['text']
        report['cat_setup_model'] = setup['model']
        report['cat_setup_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['cat_prompt_has_nabi'] = ('나비' in prompt_text) and ('~냥' in prompt_text)
        report['cat_prompt_has_slow_hint'] = '천천히 또박또박' in prompt_text
        report['cat_prompt_has_note'] = '오늘의 한 마디: 양치 잘하기' in prompt_text
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 기본(×1.00) 톤으로 바꾸면 PCM playbackRate 1.0
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200); solve_gate(p2)
        p2.locator('#dadTone .tone-btn[data-tone="normal"]').click(); p2.wait_for_timeout(100)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        p2.evaluate("window.__pcm.length = 0")
        p2.locator('.fairy-btn[data-fairy="dog"]').click()
        p2.wait_for_function("window.__pcm.length >= 1", timeout=8000)
        pcm2 = p2.evaluate("window.__pcm")
        report['pcm_rate_normal'] = pcm2[0]['rate'] if pcm2 else None
        setup_dog = p2.evaluate("window.__gemini.setups[1]")
        prompt_dog = setup_dog['systemInstruction']['parts'][0]['text']
        report['dog_prompt_has_kong'] = ('콩이' in prompt_dog) and ('~멍' in prompt_dog)
        report['dog_setup_voice'] = setup_dog['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['normal_prompt_has_no_slow_hint'] = '천천히 또박또박' not in prompt_dog
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 아기톤(×1.14) → 토토(분홍 토끼) 3D + PCM ×1.14
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(200); solve_gate(p2)
        p2.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p2.wait_for_timeout(100)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        p2.evaluate("window.__pcm.length = 0")
        p2.locator('.fairy-btn[data-fairy="rabbit"]').click()
        p2.wait_for_function("window.__pcm.length >= 1", timeout=8000)
        pcm3 = p2.evaluate("window.__pcm")
        report['pcm_rate_baby'] = pcm3[0]['rate'] if pcm3 else None
        SHOT(p2, 'local3d-13-rabbit-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)
        ctx2.close()

        # ================= 5) 동화 3종 3D + AI 프롬프트(가짜 WS) =================
        ctx3 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx3.add_init_script(INIT_HOOKS)
        ctx3.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); localStorage.setItem('somin.voiceTone', 'fairy'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx3.add_init_script(f.read())
        p3 = ctx3.new_page()
        p3.on('console', lambda m: errors.append(f"[story][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p3.on('pageerror', lambda e: errors.append(f"[story][pageerror] {e}"))
        p3.goto(BASE, wait_until='load'); p3.wait_for_timeout(600)
        p3.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p3.wait_for_timeout(420)
        story = {}
        for i, (key, nm) in enumerate([('unicorn', '유니'), ('mermaid', '마리'), ('dino', '디노')]):
            p3.locator(f'.fairy-btn[data-fairy="{key}"]').click()
            p3.wait_for_function("document.getElementById('soloFairyWrap').classList.contains('mode3d')", timeout=12000)
            p3.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=8000)
            p3.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
            p3.wait_for_timeout(250)
            SHOT(p3, f'local3d-14-{key}-speaking.png')
            su = p3.evaluate("window.__gemini.setups[%d]" % i)
            pt = su['systemInstruction']['parts'][0]['text']
            story[key] = {
                'name_in_prompt': nm in pt,
                'voice': su['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName'],
                'state': p3.evaluate("window.__s3d.state"),
                'mouth': round(p3.evaluate("window.__s3d.mouthSmooth"), 3),
            }
            p3.locator('#soloEnd').click(); p3.wait_for_timeout(2300)
        report['story_characters_ai'] = story
        ctx3.close()

        # ================= 6) 키 없는 기기 TTS 피치 (아기톤/요정 톤/기본값) =================
        ctx4 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx4.add_init_script(INIT_HOOKS)
        p4 = ctx4.new_page()
        p4.on('console', lambda m: errors.append(f"[tts][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p4.on('pageerror', lambda e: errors.append(f"[tts][pageerror] {e}"))
        p4.goto(BASE, wait_until='load'); p4.wait_for_timeout(600)
        report['has_speech_synthesis'] = p4.evaluate("'speechSynthesis' in window")
        p4.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p4.wait_for_timeout(420)
        p4.locator('.fairy-btn[data-fairy="dog"]').click(); p4.wait_for_timeout(2200)
        tts_default = p4.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
        report['tts_default_tone'] = {'count': len(tts_default), 'last': tts_default[-1] if tts_default else None}
        SHOT(p4, 'local3d-15-dog-legacy-2d.png')
        report['tts_default_bubble'] = p4.locator('#soloBubble').text_content()
        p4.locator('#soloBack').click(); p4.wait_for_timeout(300)

        p4.locator('#btnDadLock').click(); p4.wait_for_timeout(200); solve_gate(p4)
        p4.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p4.wait_for_timeout(100)
        p4.locator('#dadSave').click(); p4.wait_for_timeout(300)
        report['tts_saved_without_key_tone'] = p4.evaluate("localStorage.getItem('somin.voiceTone')")
        p4.evaluate("window.__tts.length = 0")
        p4.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p4.wait_for_timeout(420)
        p4.locator('.fairy-btn[data-fairy="unicorn"]').click(); p4.wait_for_timeout(2200)
        tts_baby = p4.evaluate("window.__tts.filter(x => x.text && x.text.trim())")
        report['tts_baby_last'] = tts_baby[-1] if tts_baby else None
        report['legacy_unicorn_2d_visible'] = p4.locator('#soloFairy svg').count() == 1
        ctx4.close()

        # ================= 7) WebGL 미지원 시 2D SVG 폴백 =================
        ctx5 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx5.add_init_script(INIT_HOOKS)
        ctx5.add_init_script("(() => { const orig = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(t, ...a){ if(/webgl/i.test(t)) return null; return orig.call(this, t, ...a); }; })();")
        p5 = ctx5.new_page()
        p5.on('console', lambda m: errors.append(f"[nowebgl][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p5.on('pageerror', lambda e: errors.append(f"[nowebgl][pageerror] {e}"))
        p5.goto(BASE, wait_until='load'); p5.wait_for_timeout(600)
        p5.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p5.wait_for_timeout(420)
        p5.locator('.fairy-btn[data-fairy="cat"]').click(); p5.wait_for_timeout(2200)
        report['nowebgl_failed_flag'] = p5.evaluate("window.__s3d.failed === true && window.__s3d.ok === false")
        report['nowebgl_no_mode3d'] = p5.locator('#soloFairyWrap.mode3d').count() == 0
        report['nowebgl_svg_visible'] = p5.locator('#soloFairy svg').is_visible()
        report['nowebgl_greet_bubble'] = p5.locator('#soloBubble').text_content()
        p5.locator('#soloDock [data-act="heart"]').click(); p5.wait_for_timeout(400)
        report['nowebgl_heart_bubble'] = p5.locator('#soloBubble').text_content()
        SHOT(p5, 'local3d-16-nowebgl-2d-fallback.png')
        p5.locator('#soloEnd').click(); p5.wait_for_timeout(2300)
        report['nowebgl_back_home'] = p5.locator('#home.active').count() == 1
        ctx5.close()

        # ================= 8) AI 연결 실패 → 버튼 놀이 폴백에서도 3D 유지 =================
        ctx6 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, service_workers='block',
                                   permissions=['camera', 'microphone'])
        ctx6.add_init_script(INIT_HOOKS)
        ctx6.add_init_script("try{ localStorage.setItem('somin.geminiKey', 'AIzaFALLBACK_TEST_KEY_1234567890abcdef'); localStorage.setItem('somin.dailyNote', ''); }catch(e){}")
        ctx6.add_init_script("window.__geminiMode = 'fail';")
        with open(FAKE, encoding='utf-8') as f:
            ctx6.add_init_script(f.read())
        p6 = ctx6.new_page()
        p6.on('console', lambda m: errors.append(f"[aifb][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p6.on('pageerror', lambda e: errors.append(f"[aifb][pageerror] {e}"))
        p6.goto(BASE, wait_until='load'); p6.wait_for_timeout(600)
        p6.locator('#themeTabs .theme-tab[data-theme="story"]').click(); p6.wait_for_timeout(420)
        p6.locator('.fairy-btn[data-fairy="dino"]').click()
        p6.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=5000)
        p6.wait_for_function("!document.getElementById('aiPill').classList.contains('show') && document.getElementById('soloBubble').textContent.length > 0", timeout=9000)
        p6.wait_for_timeout(400)
        report['aifail_3d_still_on'] = p6.locator('#soloFairyWrap.mode3d').count() == 1
        report['aifail_state_idle'] = p6.evaluate("window.__s3d.state")
        report['aifail_greet_bubble'] = p6.locator('#soloBubble').text_content()
        p6.locator('#soloDock [data-act="heart"]').click(); p6.wait_for_timeout(400)
        report['aifail_heart_bubble'] = p6.locator('#soloBubble').text_content()
        report['aifail_3d_heart_particles'] = p6.evaluate("window.__s3d.pool.filter(x => x.life > 0).length")
        SHOT(p6, 'local3d-17-ai-fallback-3d.png')
        ctx6.close()

        browser.close()
    httpd.shutdown()
    report['console_errors'] = errors
    with open(os.path.join(SHOTS, '3d_local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
