# -*- coding: utf-8 -*-
"""소민이 마법 영상통화 앱 아이콘 생성 (Playwright로 HTML을 PNG로 캡처)"""
import os, sys
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(__file__), '..')

HTML = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden}
.bg{position:relative;width:100vw;height:100vh;display:flex;align-items:center;justify-content:center;
  background:radial-gradient(circle at 28% 22%, #FFE3F0 0%, #FFA6D0 42%, #EF5FA3 100%);}
.glow{position:absolute;width:86%;height:86%;border-radius:50%;
  background:radial-gradient(circle, rgba(255,255,255,.75) 0%, rgba(255,255,255,0) 68%);}
svg{position:relative;width:82%;height:82%;filter:drop-shadow(0 10px 14px rgba(160,20,80,.25))}
.maskable svg{width:62%;height:62%}
</style></head><body><div class="bg" id="bg">
<svg viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="hg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FFB3D6"/><stop offset=".55" stop-color="#FF6FB0"/><stop offset="1" stop-color="#E23D88"/>
    </linearGradient>
    <linearGradient id="cg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFF2B0"/><stop offset="1" stop-color="#FFC93D"/>
    </linearGradient>
  </defs>
  <!-- 날개 -->
  <g opacity=".92">
    <ellipse cx="70" cy="190" rx="58" ry="34" fill="#FFFFFF" transform="rotate(-28 70 190)"/>
    <ellipse cx="70" cy="240" rx="46" ry="26" fill="#FFE4F1" transform="rotate(18 70 240)"/>
    <ellipse cx="330" cy="190" rx="58" ry="34" fill="#FFFFFF" transform="rotate(28 330 190)"/>
    <ellipse cx="330" cy="240" rx="46" ry="26" fill="#FFE4F1" transform="rotate(-18 330 240)"/>
  </g>
  <!-- 왕관 -->
  <g transform="translate(0,-22)">
    <path d="M128 128 L138 62 L172 92 L200 44 L228 92 L262 62 L272 128 Z"
          fill="url(#cg)" stroke="#B87D00" stroke-width="8" stroke-linejoin="round"/>
    <circle cx="200" cy="52" r="9" fill="#FF4D94" stroke="#fff" stroke-width="4"/>
    <circle cx="140" cy="70" r="7" fill="#7CE0F9" stroke="#fff" stroke-width="3"/>
    <circle cx="260" cy="70" r="7" fill="#7CE0F9" stroke="#fff" stroke-width="3"/>
  </g>
  <!-- 하트 보석 -->
  <path d="M200 342 C126 276 62 228 62 152 C62 102 102 70 148 70 C176 70 192 86 200 104 C208 86 224 70 252 70 C298 70 338 102 338 152 C338 228 274 276 200 342 Z"
        fill="url(#hg)" stroke="#FFFFFF" stroke-width="14" stroke-linejoin="round"/>
  <ellipse cx="138" cy="140" rx="26" ry="15" fill="#FFFFFF" opacity=".75" transform="rotate(-32 138 140)"/>
  <circle cx="268" cy="118" r="9" fill="#FFFFFF" opacity=".7"/>
  <!-- 반짝이 -->
  <path d="M66 96 l7 18 18 7 -18 7 -7 18 -7 -18 -18 -7 18 -7z" fill="#FFFFFF"/>
  <path d="M336 292 l8 20 20 8 -20 8 -8 20 -8 -20 -20 -8 20 -8z" fill="#FFFFFF"/>
  <path d="M320 66 l5 12 12 5 -12 5 -5 12 -5 -12 -12 -5 12 -5z" fill="#FFF4B8"/>
  <path d="M84 296 l5 12 12 5 -12 5 -5 12 -5 -12 -12 -5 12 -5z" fill="#FFF4B8"/>
</svg>
</div></body></html>"""

def main():
    html_path = os.path.join(os.path.dirname(__file__), '_icon.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(HTML)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for size, name, maskable in [(512, 'icon-512.png', False), (192, 'icon-192.png', False), (512, 'icon-maskable-512.png', True)]:
            page = browser.new_page(viewport={'width': size, 'height': size}, device_scale_factor=1)
            page.goto('file://' + os.path.abspath(html_path))
            if maskable:
                page.evaluate("document.getElementById('bg').classList.add('maskable')")
            page.wait_for_timeout(150)
            page.screenshot(path=os.path.join(OUT, name), clip={'x': 0, 'y': 0, 'width': size, 'height': size})
            page.close()
            print('saved', name)
        browser.close()

if __name__ == '__main__':
    main()
