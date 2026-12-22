# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 — 로컬 자동 검증 (혼자놀이 / 실시간 통화 / 비밀 리모컨)"""
import json, os, sys, time, threading, functools, http.server, socketserver
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SHOTS = os.path.join(ROOT, 'tools', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8765
BASE = f"http://localhost:{PORT}/index.html"

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]

def new_page(browser, errors, tag):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, service_workers='block',
                              permissions=['camera', 'microphone'])
    p = ctx.new_page()
    p.on('console', lambda m: errors.append(f"[{tag}][console.{m.type}] {m.text}") if m.type == 'error' else None)
    p.on('pageerror', lambda e: errors.append(f"[{tag}][pageerror] {e}"))
    return ctx, p

def main():
    httpd = serve()
    errors = []
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=ARGS)
        # ---------- 1) 혼자 놀이 ----------
        ctx, p = new_page(browser, errors, 'solo')
        p.goto(BASE, wait_until='load')
        p.wait_for_timeout(800)
        report['home_title'] = p.title()
        report['home_fairy_btns'] = p.locator('.fairy-btn').count()
        p.screenshot(path=os.path.join(SHOTS, 'local-01-home.png'))

        p.locator('.fairy-btn').first.click()
        p.wait_for_timeout(1900)
        report['solo_active'] = p.locator('#solo.active').count() == 1
        report['solo_bubble_greet'] = p.locator('#soloBubble').text_content()
        report['solo_pip_nocam'] = p.locator('#soloPip.no-cam').count()
        p.screenshot(path=os.path.join(SHOTS, 'local-02-solo-greet.png'))

        for act, wait in [('heart', 500), ('strawberry', 900), ('dance', 700), ('magic', 500)]:
            p.locator(f'#soloDock [data-act="{act}"]').click()
            p.wait_for_timeout(wait)
            if act == 'heart':
                report['solo_heart_expr'] = p.locator('#soloFairy svg').get_attribute('data-expr')
                report['solo_heart_stickers'] = p.locator('#soloFx .sticker').count()
                p.screenshot(path=os.path.join(SHOTS, 'local-03-solo-heart.png'))
            if act == 'magic':
                report['solo_magic_accessory'] = p.locator('#soloAccessory.show').count()
                p.screenshot(path=os.path.join(SHOTS, 'local-04-solo-magic.png'))
            report[f'solo_{act}_bubble'] = p.locator('#soloBubble').text_content()

        p.locator('#soloDock [data-act="answer"]').click()
        p.wait_for_timeout(300)
        report['answer_pop_shown'] = p.locator('#answerPop.show').count() == 1
        p.locator('#answerPop [data-ans="yes"]').click()
        p.wait_for_timeout(500)
        report['solo_yes_bubble'] = p.locator('#soloBubble').text_content()
        p.locator('#soloDock [data-act="answer"]').click()
        p.wait_for_timeout(200)
        p.locator('#answerPop [data-ans="no"]').click()
        p.wait_for_timeout(400)
        report['solo_no_bubble'] = p.locator('#soloBubble').text_content()

        p.locator('#soloEnd').click()
        p.wait_for_timeout(2300)
        report['solo_back_home'] = p.locator('#home.active').count() == 1
        ctx.close()

        # ---------- 2) 실시간 통화 (host=소민이 / 아빠) — WebRTC 대신 BroadcastChannel 가짜 Peer로 로직 검증 ----------
        # (샌드박스는 UDP 반출이 막혀 실제 WebRTC ICE가 완성되지 않으므로, 앱의 PeerJS 사용 로직을 그대로 두고
        #  PeerJS API만 흉내 내는 가짜 Peer를 페이지에 주입해 데이터·모드전환·낙서·리모컨 흐름을 끝까지 검증한다.)
        FAKE_PEER_JS = os.path.join(os.path.dirname(__file__), 'fake_peer.js')
        ctxAB = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, service_workers='block',
                                    permissions=['camera', 'microphone'])
        with open(FAKE_PEER_JS, encoding='utf-8') as f:
            ctxAB.add_init_script(f.read())
        A = ctxAB.new_page(); B = ctxAB.new_page()
        A.on('console', lambda m: errors.append(f"[child][console.{m.type}] {m.text}") if m.type == 'error' else None)
        A.on('pageerror', lambda e: errors.append(f"[child][pageerror] {e}"))
        B.on('console', lambda m: errors.append(f"[parent][console.{m.type}] {m.text}") if m.type == 'error' else None)
        B.on('pageerror', lambda e: errors.append(f"[parent][pageerror] {e}"))
        A.goto(BASE, wait_until='load'); A.wait_for_timeout(600)
        A.locator('#btnRealtime').click()
        A.wait_for_timeout(400)
        report['lobby_room'] = A.locator('#roomDisplay').text_content()
        A.screenshot(path=os.path.join(SHOTS, 'local-05-lobby.png'))
        A.locator('#btnHost').click()
        # peer open 대기
        try:
            A.wait_for_function("document.getElementById('waitStatus').textContent.includes('준비 완료')", timeout=20000)
            report['host_ready'] = True
        except Exception as e:
            report['host_ready'] = False
            report['host_wait_status'] = A.locator('#waitStatus').text_content()
        A.screenshot(path=os.path.join(SHOTS, 'local-06-waiting.png'))
        room = A.locator('#waitCode').text_content().strip()
        report['wait_code'] = room
        report['family_key_present'] = len(A.locator('#familyKey').input_value()) == 6
        fkey = A.locator('#familyKey').input_value()

        B.goto(BASE + f"?room={room}&join=1&key={fkey}", wait_until='load')
        try:
            A.wait_for_selector('#call.active', timeout=25000)
            B.wait_for_selector('#call.active', timeout=25000)
            report['call_connected_both'] = True
        except Exception as e:
            report['call_connected_both'] = False
            report['A_wait_status2'] = A.locator('#waitStatus').text_content()
            report['B_wait_status2'] = B.locator('#waitStatus').text_content()
        A.wait_for_timeout(3500)

        report['A_remoteA_video'] = A.evaluate("(() => { const v=document.getElementById('remoteA'); return v ? {w:v.videoWidth,h:v.videoHeight,rs:!!v.srcObject} : null })()")
        report['B_remoteA_video'] = B.evaluate("(() => { const v=document.getElementById('remoteA'); return v ? {w:v.videoWidth,h:v.videoHeight,rs:!!v.srcObject} : null })()")
        report['A_localA_video'] = A.evaluate("(() => { const v=document.getElementById('localA'); return v ? {w:v.videoWidth,h:v.videoHeight,rs:!!v.srcObject} : null })()")
        A.screenshot(path=os.path.join(SHOTS, 'local-07-call-A-child.png'))
        B.screenshot(path=os.path.join(SHOTS, 'local-08-call-A-parent.png'))
        if not report.get('call_connected_both'):
            print('NOT CONNECTED — aborting realtime part')
            report['console_errors'] = errors
            print(json.dumps(report, ensure_ascii=False, indent=2))
            with open(os.path.join(SHOTS, 'local_report.json'), 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            ctxAB.close(); browser.close(); httpd.shutdown()
            return

        # 스티커 (B → A)
        B.locator('#panelA [data-reaction="heart"]').click()
        B.wait_for_timeout(250)
        report['A_got_sticker'] = A.locator('#callFx .sticker').count()
        report['B_own_sticker'] = B.locator('#callFx .sticker').count()
        # 오버레이 (B → A)
        B.locator('#panelA [data-overlay="crown"]').click()
        B.wait_for_timeout(350)
        report['A_remote_accessory'] = A.locator('#remoteAccessory.show.crown').count()
        report['B_local_accessory'] = B.locator('#localAccessory.show.crown').count()
        A.screenshot(path=os.path.join(SHOTS, 'local-09-call-A-sticker-crown.png'))

        # 함께 그리기 (B가 그림 → A 캔버스에도 그려짐)
        before = A.evaluate("document.getElementById('drawCanvas').toDataURL().length")
        B.locator('#btnDrawToggle').click()
        B.wait_for_timeout(300)
        report['B_palette_shown'] = B.locator('#palette.show').count()
        box = B.locator('#drawCanvas').bounding_box()
        p0 = (box['x'] + box['width'] * 0.3, box['y'] + box['height'] * 0.35)
        p1 = (box['x'] + box['width'] * 0.7, box['y'] + box['height'] * 0.6)
        B.mouse.move(*p0); B.mouse.down(); B.mouse.move(p1[0], p1[1], steps=12); B.mouse.up()
        B.wait_for_timeout(700)
        afterB = B.evaluate("document.getElementById('drawCanvas').toDataURL().length")
        afterA = A.evaluate("document.getElementById('drawCanvas').toDataURL().length")
        report['draw_B_len'] = afterB; report['draw_A_before'] = before; report['draw_A_after'] = afterA
        report['draw_synced'] = afterA > before + 500
        B.screenshot(path=os.path.join(SHOTS, 'local-10-call-A-draw.png'))

        # 모드 B 전환 (B에서 클릭 → A도 전환)
        B.locator('.mode-btn[data-mode="B"]').click()
        B.wait_for_timeout(1200)
        report['A_modeB_child_shown'] = A.locator('#modeBChild').is_visible()
        report['B_modeB_parent_shown'] = B.locator('#modeBParent').is_visible()
        report['B_tabs'] = B.locator('#remoteTabs .tab').count()
        report['B_lines'] = B.locator('#remoteLines .line-btn').count()
        A.screenshot(path=os.path.join(SHOTS, 'local-11-modeB-child.png'))
        B.screenshot(path=os.path.join(SHOTS, 'local-12-modeB-parent.png'))

        # 리모컨 대사 전송
        first_line = B.locator('#remoteLines .line-btn').first.text_content()
        B.locator('#remoteLines .line-btn').first.click()
        B.wait_for_timeout(600)
        report['line_sent'] = first_line
        report['A_bubble_after_line'] = A.locator('#bBubble').text_content()
        report['A_fairy_expr_after_line'] = A.locator('#bFairy svg').get_attribute('data-expr')
        report['A_modeB_hearts'] = A.locator('#callFxChild .sticker').count()
        A.screenshot(path=os.path.join(SHOTS, 'local-13-modeB-child-line.png'))

        B.locator('#remoteInput').fill('소민아, 요정이 너를 정말 좋아한대!')
        B.locator('#remoteSend').click()
        B.wait_for_timeout(700)
        report['A_bubble_after_custom'] = A.locator('#bBubble').text_content()

        # 모드 A로 복귀
        A.locator('.mode-btn[data-mode="A"]').click()
        A.wait_for_timeout(600)
        report['B_back_to_A'] = B.locator('#panelA.active').count() == 1
        report['A_remoteA_video_again'] = A.evaluate("(() => { const v=document.getElementById('remoteA'); return v ? {w:v.videoWidth,h:v.videoHeight,rs:!!v.srcObject} : null })()")

        # 끊기 (B) → A 홈으로
        B.locator('#callHangup').click()
        A.wait_for_timeout(1200)
        report['A_after_hangup_home'] = A.locator('#home.active').count() == 1
        report['B_after_hangup_home'] = B.locator('#home.active').count() == 1

        # 가족 열쇠가 다른 기기(번호만 입력)는 연결되지 않고 안내 토스트가 뜨는지
        C = ctxAB.new_page()
        C.on('pageerror', lambda e: errors.append(f"[stranger][pageerror] {e}"))
        C.goto(BASE + f"?room={room}&join=1&key=zzzzzz", wait_until='load')
        C.wait_for_timeout(1900)
        report['wrong_key_toast'] = C.locator('#toast').text_content()
        report['wrong_key_not_connected'] = C.locator('#call.active').count() == 0
        report['wrong_key_back_to_lobby'] = C.locator('#lobby.active').count() == 1
        ctxAB.close()
        browser.close()
    httpd.shutdown()
    report['console_errors'] = errors
    print(json.dumps(report, ensure_ascii=False, indent=2))
    with open(os.path.join(SHOTS, 'local_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    main()
