# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(실사 영상 버전 v5)를 모바일 뷰포트(390x844)로 열어
테마 2종(요정·동물) · 실사 썸네일 6종 · 6종 4초 루프 영상 실제 재생 · 버튼 CSS 반응 ·
아빠 설정창 목소리 톤 · 실시간 AI 연결(가짜 WebSocket 주입)/상태 애니메이션 ·
서비스워커 캐시 v5 · 오프라인 재생 · 콘솔 에러 0건을 확인하고 대표 스크린샷을 docs/screenshots/에 저장한다."""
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

VIDEO_STATE = """(() => {
  const f = document.getElementById('soloFairy'); if(!f) return null;
  const v = f.querySelector('video');
  if(!v) return { video:false };
  return { video:true, src:v.getAttribute('src'), rs:v.readyState, vw:v.videoWidth, vh:v.videoHeight,
           dur:v.duration, ct:v.currentTime, paused:v.paused, loop:v.loop, muted:v.muted,
           poster:v.getAttribute('poster'), expr:f.dataset.expr||null, cls:f.className, err: v.error ? v.error.code : 0 };
})()"""

def solve_gate(p):
    t = p.locator('#dadQuestion').text_content()
    nums = [int(x) for x in re.findall(r'\d+', t)[:2]]
    p.locator('#dadAnswer').fill(str(nums[0] + nums[1]))
    p.locator('#dadGateBtn').click(); p.wait_for_timeout(180)

def wait_video(p, timeout=12000):
    try:
        p.wait_for_function("(() => { const v=document.querySelector('#soloFairy video'); return v && v.readyState>=2 && v.videoWidth>0; })()", timeout=timeout)
        return True
    except Exception:
        return False

def main():
    report = {'live_url': LIVE}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ================= A. 배포 URL — 키 없는 기기: 테마 2종·썸네일·6종 영상·버튼·SW =================
        ctx = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx.add_init_script(HOOKS)
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[live][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[live][pageerror] {e}"))
        p.goto(LIVE, wait_until='load'); p.wait_for_timeout(1600)
        report['title'] = p.title()
        report['theme_tabs'] = p.locator('#themeTabs .theme-tab').count()
        report['theme_tab_labels'] = [t.inner_text().replace('\n', ' ').strip() for t in p.locator('#themeTabs .theme-tab').all()]
        report['has_story_tab'] = p.locator('#themeTabs .theme-tab[data-theme="story"]').count() > 0
        report['fairy_theme'] = p.evaluate("""(() => { const bs=[...document.querySelectorAll('.fairy-btn')]; return { keys:bs.map(b=>b.dataset.fairy), names:[...document.querySelectorAll('.fairy-name')].map(n=>n.textContent),
          imgs: bs.map(b => { const i=b.querySelector('img.fairy-thumb'); return i ? {src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0} : null; }) }; })()""")
        shot(p, 'livev5-01-home-fairy.png')

        # 서비스워커 v5 + 사전 캐시 자산 확인
        try:
            p.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller", timeout=10000)
            report['sw_controller'] = True
        except Exception:
            report['sw_controller'] = False
        p.wait_for_timeout(1200)
        sw = p.evaluate("(async () => { const keys = await caches.keys(); const out = {}; for(const k of keys){ const c = await caches.open(k); out[k] = (await c.keys()).map(r => new URL(r.url).pathname); } return out; })()")
        report['sw_cache_keys'] = list(sw.keys())
        report['sw_cache_v5'] = 'somin-magic-call-v5' in sw
        all_urls = sum(sw.values(), [])
        report['sw_precached_thumbs'] = sorted([u.split('/')[-1] for u in all_urls if '/assets/thumb-' in u])
        report['sw_precached_posters'] = sorted([u.split('/')[-1] for u in all_urls if re.search(r'/assets/(ruby|star|ribbon|cat|dog|rabbit)\.jpg$', u)])
        report['sw_has_three_js'] = any('three' in u for u in all_urls)

        p.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p.wait_for_timeout(600)
        report['animal_theme'] = p.evaluate("""(() => { const bs=[...document.querySelectorAll('.fairy-btn')]; return { keys:bs.map(b=>b.dataset.fairy), names:[...document.querySelectorAll('.fairy-name')].map(n=>n.textContent),
          imgs: bs.map(b => { const i=b.querySelector('img.fairy-thumb'); return i ? {src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0} : null; }) }; })()""")
        report['animal_home_class'] = p.evaluate("document.getElementById('home').className")
        shot(p, 'livev5-02-home-animal.png')

        # 6종 영상 실제 재생
        chars = {}
        for tid, keys in [('animal', ['cat', 'dog', 'rabbit']), ('fairy', ['ruby', 'star', 'ribbon'])]:
            p.locator(f'#themeTabs .theme-tab[data-theme="{tid}"]').click(); p.wait_for_timeout(480)
            for key in keys:
                p.locator(f'.fairy-btn[data-fairy="{key}"]').click()
                ready = wait_video(p)
                p.wait_for_timeout(520)
                st1 = p.evaluate(VIDEO_STATE)
                p.wait_for_timeout(650)
                st2 = p.evaluate(VIDEO_STATE)
                if key in ('ruby', 'dog', 'cat'):
                    shot(p, f'livev5-03-{key}.png')
                chars[key] = {
                    'ready': ready, 'src': st1.get('src'), 'poster': st1.get('poster'),
                    'size': [st1.get('vw'), st1.get('vh')], 'duration': round(st1.get('dur') or 0, 2),
                    'loop': st1.get('loop'), 'muted': st1.get('muted'), 'paused2': st2.get('paused'),
                    't1': round(st1.get('ct') or 0, 2), 't2': round(st2.get('ct') or 0, 2),
                    'advancing': (st2.get('ct') or 0) > (st1.get('ct') or 0) + 0.1,
                    'name': p.locator('#soloName').text_content(), 'err': st1.get('err'),
                }
                p.locator('#soloBack').click(); p.wait_for_timeout(280)
        report['characters'] = chars
        report['all_6_videos_playing'] = all(v['ready'] and v['advancing'] and not v['paused2'] and v['loop'] and v['muted']
                                              and v['size'] == [720, 1280] and v['err'] == 0 for v in chars.values())
        report['sw_cached_videos_after_play'] = sorted([u.split('/')[-1] for k, v in sw.items() for u in v if u.endswith('.mp4')])
        sw2 = p.evaluate("(async () => { const keys = await caches.keys(); const out = {}; for(const k of keys){ const c = await caches.open(k); out[k] = (await c.keys()).map(r => new URL(r.url).pathname); } return out; })()")
        report['sw_cached_videos_after_play'] = sorted([u.split('/')[-1] for v in sw2.values() for u in v if u.endswith('.mp4')])

        # 버튼 반응 (루비핑)
        p.locator('#themeTabs .theme-tab[data-theme="fairy"]').click(); p.wait_for_timeout(450)
        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        wait_video(p); p.wait_for_timeout(500)
        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(450)
        report['heart_expr'] = p.evaluate("document.getElementById('soloFairy').dataset.expr")
        report['heart_glow'] = 'rgb(255, 209, 102)' in p.evaluate("getComputedStyle(document.getElementById('soloFairy')).boxShadow")
        report['heart_stickers'] = p.locator('#soloFx .sticker').count()
        shot(p, 'livev5-04-heart.png')
        p.wait_for_timeout(1000)
        p.locator('#soloDock [data-act="strawberry"]').click(); p.wait_for_timeout(150)
        report['strawberry_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        p.wait_for_timeout(900)
        p.locator('#soloDock [data-act="dance"]').click(); p.wait_for_timeout(320)
        report['dance_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        shot(p, 'livev5-05-dance.png')
        p.wait_for_timeout(3500)
        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(160)
        report['magic_anim'] = p.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")
        report['magic_flash'] = p.evaluate("document.getElementById('soloFlash').classList.contains('on')")
        shot(p, 'livev5-06-magic.png')
        p.wait_for_timeout(900)
        p.locator('#soloDock [data-act="answer"]').click(); p.wait_for_timeout(220)
        report['answer_pop'] = p.locator('#answerPop.show').count() == 1
        p.locator('#answerPop [data-ans="yes"]').click(); p.wait_for_timeout(250)
        report['answer_hidden'] = p.locator('#answerPop.show').count() == 0
        report['video_still_playing'] = p.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return !!(v && !v.paused && v.readyState>=2); })()")
        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        report['home_after_end'] = p.locator('#home.active').count() == 1

        # 오프라인 전환: 이미 본 루비핑 영상은 캐시에서 재생
        try:
            ctx.set_offline(True)
            p.reload(wait_until='load'); p.wait_for_timeout(1100)
            report['offline_home_loaded'] = p.locator('#home.active').count() == 1
            report['offline_thumb_ok'] = p.evaluate("(() => { const i=document.querySelector('.fairy-btn img.fairy-thumb'); return !!(i && i.complete && i.naturalWidth>0); })()")
            p.locator('.fairy-btn[data-fairy="ruby"]').click()
            report['offline_video_ready'] = wait_video(p, 9000)
            p.wait_for_timeout(500)
            ost = p.evaluate(VIDEO_STATE)
            report['offline_video'] = {k: ost.get(k) for k in ('src', 'rs', 'vw', 'vh', 'paused', 'ct', 'loop')}
            report['offline_video_advancing'] = p.evaluate("(() => { const v=document.querySelector('#soloFairy video'); const a=v.currentTime; return new Promise(r => setTimeout(() => r(v.currentTime > a + 0.1), 600)); })()")
            shot(p, 'livev5-07-offline-ruby.png')
        except Exception as e:
            report['offline_error'] = str(e)
        ctx.set_offline(False)
        ctx.close()

        # ================= B. 배포 URL — 목소리 톤 + 실시간 AI(가짜 WS) =================
        errors_b_start = len(errors)
        ctx2 = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        ctx2.add_init_script(HOOKS)
        ctx2.add_init_script("try{ localStorage.setItem('somin.geminiKey', '%s'); localStorage.setItem('somin.dailyNote', '양치 잘하기'); }catch(e){}" % KEY)
        with open(FAKE, encoding='utf-8') as f:
            ctx2.add_init_script(f.read())
        p2 = ctx2.new_page()
        p2.on('console', lambda m: errors.append(f"[live-ai][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p2.on('pageerror', lambda e: errors.append(f"[live-ai][pageerror] {e}"))
        p2.goto(LIVE, wait_until='load'); p2.wait_for_timeout(1200)
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(220); solve_gate(p2)
        report['tone_default_selected'] = p2.locator('#dadTone .tone-btn.on').get_attribute('data-tone')
        shot(p2, 'livev5-08-dad-settings.png')
        p2.locator('#dadClose').click(); p2.wait_for_timeout(180)

        p2.locator('#themeTabs .theme-tab[data-theme="animal"]').click(); p2.wait_for_timeout(450)
        p2.locator('.fairy-btn[data-fairy="cat"]').click()
        p2.wait_for_function("document.getElementById('aiPill').classList.contains('show')", timeout=8000)
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'thinking'", timeout=6000)
        p2.wait_for_timeout(150)
        report['ai_thinking'] = {'state': p2.evaluate("window.__stage.state"), 'anim': p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")}
        report['ai_cat_video'] = p2.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v ? {rs:v.readyState, vw:v.videoWidth, vh:v.videoHeight, paused:v.paused} : null; })()")
        shot(p2, 'livev5-09-cat-thinking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'speaking'", timeout=6000)
        p2.wait_for_timeout(260)
        report['ai_speaking'] = {'state': p2.evaluate("window.__stage.state"), 'anim': p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")}
        pcm = p2.evaluate("window.__pcm")
        report['pcm_rate_fairy'] = round(pcm[0]['rate'], 2) if pcm else None
        shot(p2, 'livev5-10-cat-speaking.png')
        p2.wait_for_function("document.getElementById('soloStage').dataset.aiState === 'listening'", timeout=6000)
        report['ai_listening'] = {'state': p2.evaluate("window.__stage.state"), 'anim': p2.evaluate("getComputedStyle(document.getElementById('soloFairy')).animationName")}
        setup = p2.evaluate("window.__gemini.setups[0]")
        prompt_text = setup['systemInstruction']['parts'][0]['text']
        report['cat_setup_model'] = setup['model']
        report['cat_setup_voice'] = setup['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName']
        report['cat_prompt_ok'] = ('나비' in prompt_text) and ('~냥' in prompt_text) and ('오늘의 한 마디: 양치 잘하기' in prompt_text)
        n0 = p2.evaluate("window.__pcm.length")
        p2.locator('#soloDock [data-act="heart"]').click()
        p2.wait_for_function("window.__stage.state === 'think'", timeout=2000)
        report['ai_heart_reply_state'] = p2.evaluate("window.__stage.state")
        p2.wait_for_function("window.__pcm.length > %d" % n0, timeout=6000)
        report['ai_heart_reply_bubble'] = p2.locator('#soloBubble').text_content()
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)

        # 아기톤 저장 + 토토(토끼) 영상
        p2.locator('#btnDadLock').click(); p2.wait_for_timeout(220); solve_gate(p2)
        p2.locator('#dadTone .tone-btn[data-tone="baby"]').click(); p2.wait_for_timeout(100)
        p2.locator('#dadSave').click(); p2.wait_for_timeout(300)
        report['tone_baby_saved'] = p2.evaluate("localStorage.getItem('somin.voiceTone2')")
        p2.evaluate("window.__pcm.length = 0")
        p2.locator('.fairy-btn[data-fairy="rabbit"]').click()
        p2.wait_for_function("window.__pcm.length >= 1", timeout=8000)
        report['pcm_rate_baby'] = round(p2.evaluate("window.__pcm")[0]['rate'], 2)
        report['rabbit_video'] = p2.evaluate("(() => { const v=document.querySelector('#soloFairy video'); return v ? {rs:v.readyState, vw:v.videoWidth, paused:v.paused, src:v.getAttribute('src')} : null; })()")
        shot(p2, 'livev5-11-rabbit-speaking.png')
        p2.locator('#soloEnd').click(); p2.wait_for_timeout(2300)
        report['ai_section_errors'] = errors[errors_b_start:]
        ctx2.close()

        browser.close()
    report['console_errors'] = errors
    with open(os.path.join(ROOT, 'tools', 'shots', 'video_live_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
