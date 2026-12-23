# -*- coding: utf-8 -*-
"""assets/ 에 실제로 있는 행동 영상만 모아 assets/moods-manifest.json 생성"""
import os, json, io
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
A = os.path.join(ROOT, 'assets')
MOODS = ['affection','blep','sneeze','kiss','pout','laugh','peekaboo','yummy']
CHARS = ['ruby','star','ribbon','cat','dog','rabbit','santa']
m = {}
for c in CHARS:
    have = [x for x in MOODS if os.path.exists(os.path.join(A, '%s-%s.mp4' % (c, x)))]
    if have: m[c] = have
io.open(os.path.join(A, 'moods-manifest.json'), 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1))
print(json.dumps(m, ensure_ascii=False), 'total', sum(len(v) for v in m.values()))
