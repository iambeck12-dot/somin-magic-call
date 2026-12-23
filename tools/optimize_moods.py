# -*- coding: utf-8 -*-
"""mood_raw/{char}-{mood}.mp4 → assets/{char}-{mood}.mp4 (720×1280, 24fps, 무음 H.264, faststart, ~350~550KB)"""
import os, sys, subprocess, tempfile

ROOT = '/workspace/somin-magic-call'
RAW = os.path.join(ROOT, 'tools', 'mood_raw')
OUT = os.path.join(ROOT, 'assets')

def encode(src, dst, crf):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-an',
           '-vf', 'scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2',
           '-r', '24', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf),
           '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-movflags', '+faststart', dst]
    subprocess.run(cmd, check=True)

def pick_and_encode(src, dst):
    tmp = dst + '.tmp.mp4'
    size = 0
    for crf in (27, 29, 31, 26, 25, 24):
        encode(src, tmp, crf)
        size = os.path.getsize(tmp)
        if 300*1024 <= size <= 580*1024:
            break
        if crf == 27 and size < 300*1024:
            continue  # try lower crf next
    os.replace(tmp, dst)
    return size

if __name__ == '__main__':
    chars = sys.argv[1].split(',') if len(sys.argv) > 1 else ['ruby','star','ribbon','cat','dog','rabbit']
    total = 0
    for c in chars:
        for f in sorted(os.listdir(RAW)):
            if not f.startswith(c + '-') or not f.endswith('.mp4') or f.startswith('_'):
                continue
            dst = os.path.join(OUT, f)
            sz = pick_and_encode(os.path.join(RAW, f), dst)
            total += sz
            print('%s -> %s (%d KB)' % (f, os.path.relpath(dst, ROOT), sz // 1024), flush=True)
    print('total %d KB' % (total // 1024))
