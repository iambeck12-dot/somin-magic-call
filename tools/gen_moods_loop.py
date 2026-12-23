# -*- coding: utf-8 -*-
"""셸 호출 300초 한도 안에서 gen_moods.run_one을 이어서 돌리는 드라이버.

videos 명령은 남은 셸 시간이 150초 미만이면 시작을 거부하므로(timeout_too_short),
남은 시간이 160초 이상일 때만 다음 작업을 시작한다. 이미 있는 결과는 gen_moods.run_one이 건너뛴다.

usage: python3 gen_moods_loop.py <chars,csv> <moods,csv> [budget_sec=285]
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_moods as G

MARGIN = 172
GAP = 32


def main():
    chars = sys.argv[1].split(',')
    moods = sys.argv[2].split(',')
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 285
    t0 = time.time()
    deadline = t0 + budget
    pending, done = [], []
    jobs = [(c, m) for c in chars for m in moods]
    for c, m in jobs:
        out = os.path.join(G.RAW, '%s-%s.mp4' % (c, m))
        if os.path.exists(out) and os.path.getsize(out) > 100000:
            continue
        if deadline - time.time() < MARGIN:
            pending.append('%s-%s' % (c, m))
            continue
        cc, mm, st, dt = G.run_one(c, m)
        print('%s-%s: %s (%ss)' % (cc, mm, st, dt), flush=True)
        if st == 'ok':
            done.append('%s-%s' % (cc, mm))
        if st != 'skip' and st != 'ok':
            low = str(st).lower()
            if 'energy_exhausted' in low or 'credits are used' in low or 'usage limit' in low:
                print('ENERGY_EXHAUSTED %s-%s %s' % (cc, mm, st), flush=True)
                sys.exit(3)
            if 'timeout_too_short' in low:
                pending.append('%s-%s' % (cc, mm))
                continue
        if deadline - time.time() >= MARGIN + GAP:
            time.sleep(GAP)
    have = sorted(f for f in os.listdir(G.RAW) if f.endswith('.mp4') and not f.startswith('_'))
    print('LANE_DONE done=%s pending=%s raw_files=%d elapsed=%.0fs' % (done, pending, len(have), time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
