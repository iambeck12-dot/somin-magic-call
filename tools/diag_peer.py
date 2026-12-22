# -*- coding: utf-8 -*-
import os, time, json
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><html><body><script src="https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js"></script>
<script>
window.LOG = [];
function log(x){ window.LOG.push(String(x)); console.log('DIAG', x); }
</script></body></html>"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--disable-features=WebRtcHideLocalIpsWithMdns","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--autoplay-policy=no-user-gesture-required"])
    ca = b.new_context(permissions=['camera','microphone']); cb = b.new_context(permissions=['camera','microphone'])
    A = ca.new_page(); B = cb.new_page()
    for p, tag in [(A,'A'), (B,'B')]:
        p.on('console', lambda m, t=tag: print(t, 'console:', m.text) if 'DIAG' in m.text or m.type=='error' else None)
        p.on('pageerror', lambda e, t=tag: print(t, 'pageerror:', e))
        p.goto('https://example.com', wait_until='domcontentloaded')
    # about:blank has no peerjs; navigate to data? use example.com + addScriptTag
    for p in (A,B):
        p.add_script_tag(url='https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js')
    A.evaluate("""() => { window.peer = new Peer('somin-mc-diag1', {debug:1}); peer.on('open', id => console.log('DIAG host open '+id)); peer.on('error', e => console.log('DIAG host err '+e.type+' '+e.message)); peer.on('connection', c => { console.log('DIAG host got conn'); c.on('data', d => console.log('DIAG host data '+d)); c.on('open', ()=>console.log('DIAG host conn open')); }); peer.on('call', call => { console.log('DIAG host got call'); call.answer(); }); }""")
    A.wait_for_timeout(4000)
    B.evaluate("""() => { window.peer = new Peer({debug:1}); peer.on('open', id => { console.log('DIAG caller open '+id); const c = peer.connect('somin-mc-diag1', {reliable:true}); c.on('open', ()=>{ console.log('DIAG caller conn open'); c.send('hi'); }); c.on('error', e=>console.log('DIAG caller conn err '+e)); const call = peer.call('somin-mc-diag1', new MediaStream()); call.on('stream', s=>console.log('DIAG caller stream')); }); peer.on('error', e => console.log('DIAG caller err '+e.type+' '+e.message)); }""")
    B.wait_for_timeout(6000)
    print('A log:', A.evaluate("JSON.stringify(window.LOG)") if False else '')
    ca.close(); cb.close(); b.close()
