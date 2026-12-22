# -*- coding: utf-8 -*-
"""배포된 GitHub Pages(https://iambeck12-dot.github.io/somin-magic-call/)를
모바일 뷰포트(390x844)로 직접 열어 콘솔 에러·화면 동작을 확인하고 대표 스크린샷을 저장한다."""
import json, os, sys
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'docs', 'screenshots')
os.makedirs(SHOTS, exist_ok=True)
LIVE = "https://iambeck12-dot.github.io/somin-magic-call/"
FAKE = os.path.join(os.path.dirname(__file__), 'fake_peer.js')
ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)

def shot(p, name): p.screenshot(path=os.path.join(SHOTS, name))

def main():
    report = {'live_url': LIVE}
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)

        # ========== A. 실제 배포 URL 그대로 (실기기와 같은 조건: 진짜 PeerJS 서버) ==========
        ctx = browser.new_context(**MOBILE, permissions=['camera', 'microphone'])
        p = ctx.new_page()
        p.on('console', lambda m: errors.append(f"[live][console.{m.type}] {m.text}") if m.type == 'error' else None)
        p.on('pageerror', lambda e: errors.append(f"[live][pageerror] {e}"))
        p.goto(LIVE, wait_until='load')
        p.wait_for_timeout(1200)
        report['title'] = p.title()
        report['home_fairy_btns'] = p.locator('.fairy-btn').count()
        report['sw_registered'] = p.evaluate("navigator.serviceWorker.getRegistrations().then(r => r.length)")
        report['manifest_href'] = p.evaluate("document.querySelector('link[rel=manifest]').getAttribute('href')")
        shot(p, 'live-01-home.png')

        p.locator('.fairy-btn[data-fairy="ruby"]').click()
        p.wait_for_timeout(2000)
        report['solo_bubble_greet'] = p.locator('#soloBubble').text_content()
        report['solo_pip_fallback_shown'] = p.locator('#soloPip').evaluate("el => getComputedStyle(el.querySelector('.mirror-fallback')).display !== 'none' || el.querySelector('video').videoWidth > 0")
        shot(p, 'live-02-solo-greet.png')

        p.locator('#soloDock [data-act="heart"]').click(); p.wait_for_timeout(500)
        report['solo_heart_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
        report['solo_heart_stickers'] = p.locator('#soloFx .sticker').count()
        shot(p, 'live-03-solo-heart.png')

        p.locator('#soloDock [data-act="magic"]').click(); p.wait_for_timeout(500)
        report['solo_magic_accessory'] = p.locator('#soloAccessory.show').count()
        report['solo_magic_bubble'] = p.locator('#soloBubble').text_content()
        shot(p, 'live-04-solo-magic.png')

        p.locator('#soloEnd').click(); p.wait_for_timeout(2300)
        report['solo_back_home'] = p.locator('#home.active').count() == 1

        p.locator('#btnRealtime').click(); p.wait_for_timeout(500)
        report['lobby_key_len'] = len(p.locator('#familyKey').input_value())
        shot(p, 'live-05-lobby.png')
        p.locator('#btnHost').click()
        try:
            p.wait_for_function("document.getElementById('waitStatus').textContent.includes('준비 완료')", timeout=25000)
            report['real_peerjs_host_ready'] = True
        except Exception:
            report['real_peerjs_host_ready'] = False
            report['wait_status'] = p.locator('#waitStatus').text_content()
        shot(p, 'live-06-waiting.png')
        p.locator('#btnCancelWait').click(); p.wait_for_timeout(300)
        p.locator('#lobbyBack').click(); p.wait_for_timeout(300)
        ctx.close()

        # ========== B. 배포 URL + 테스트용 가짜 Peer(두 탭 데이터 연결)로 연결 후 화면들 확인 ==========
        ctxAB = browser.new_context(**MOBILE, service_workers='block', permissions=['camera', 'microphone'])
        with open(FAKE, encoding='utf-8') as f:
            ctxAB.add_init_script(f.read())
        A = ctxAB.new_page(); B = ctxAB.new_page()
        A.on('console', lambda m: errors.append(f"[live-child][console.{m.type}] {m.text}") if m.type == 'error' else None)
        A.on('pageerror', lambda e: errors.append(f"[live-child][pageerror] {e}"))
        B.on('console', lambda m: errors.append(f"[live-parent][console.{m.type}] {m.text}") if m.type == 'error' else None)
        B.on('pageerror', lambda e: errors.append(f"[live-parent][pageerror] {e}"))
        A.goto(LIVE, wait_until='load'); A.wait_for_timeout(700)
        A.locator('#btnRealtime').click(); A.wait_for_timeout(500)
        room = A.locator('#roomDisplay').text_content().strip()
        key = A.locator('#familyKey').input_value()
        report['room'] = room; report['key'] = key
        A.locator('#btnHost').click()
        A.wait_for_function("document.getElementById('waitStatus').textContent.includes('준비 완료')", timeout=15000)
        B.goto(LIVE + f"?room={room}&join=1&key={key}", wait_until='load')
        A.wait_for_selector('#call.active', timeout=15000)
        B.wait_for_selector('#call.active', timeout=15000)
        A.wait_for_timeout(2500)
        report['live_harness_connected'] = True
        report['A_localA_video'] = A.evaluate("(() => { const v=document.getElementById('localA'); return v ? v.videoWidth : 0 })()")
        shot(A, 'live-07-call-A-child.png')
        shot(B, 'live-08-call-A-parent.png')

        B.locator('#panelA [data-reaction="heart"]').click(); B.wait_for_timeout(250)
        B.locator('#panelA [data-overlay="crown"]').click(); B.wait_for_timeout(350)
        report['A_stickers_after_heart'] = A.locator('#callFx .sticker').count()
        report['A_remote_crown'] = A.locator('#remoteAccessory.show.crown').count()
        shot(A, 'live-09-call-A-sticker-crown.png')

        before = A.evaluate("document.getElementById('drawCanvas').toDataURL().length")
        B.locator('#btnDrawToggle').click(); B.wait_for_timeout(300)
        box = B.locator('#drawCanvas').bounding_box()
        B.mouse.move(box['x'] + box['width'] * 0.25, box['y'] + box['height'] * 0.35)
        B.mouse.down()
        B.mouse.move(box['x'] + box['width'] * 0.75, box['y'] + box['height'] * 0.62, steps=14)
        B.mouse.up(); B.wait_for_timeout(700)
        after = A.evaluate("document.getElementById('drawCanvas').toDataURL().length")
        report['draw_synced'] = after > before + 500
        shot(B, 'live-10-call-A-draw.png')

        B.locator('.mode-btn[data-mode="B"]').click(); B.wait_for_timeout(1300)
        report['A_modeB_child'] = A.locator('#modeBChild').is_visible()
        report['B_modeB_parent'] = B.locator('#modeBParent').is_visible()
        report['B_remote_tabs'] = B.locator('#remoteTabs .tab').count()
        shot(A, 'live-11-modeB-child.png')
        shot(B, 'live-12-modeB-parent.png')

        first = B.locator('#remoteLines .line-btn').first
        line = first.text_content()
        first.click(); B.wait_for_timeout(700)
        report['line_sent'] = line
        report['A_bubble_after_line'] = A.locator('#bBubble').text_content()
        report['A_fairy_expr'] = A.locator('#bFairy svg').get_attribute('data-expr')
        report['A_hearts_after_line'] = A.locator('#callFxChild .sticker').count()
        shot(A, 'live-13-modeB-child-line.png')

        B.locator('#remoteInput').fill('소민아, 요정이 너를 정말 좋아한대!')
        B.locator('#remoteSend').click(); B.wait_for_timeout(700)
        report['A_bubble_after_custom'] = A.locator('#bBubble').text_content()

        B.locator('#callHangup').click(); A.wait_for_timeout(1200)
        report['A_home_after_hangup'] = A.locator('#home.active').count() == 1
        ctxAB.close()
        browser.close()

    report['console_errors'] = errors
    with open(os.path.join(SHOTS, 'live_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
