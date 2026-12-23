# -*- coding: utf-8 -*-
"""6종 캐릭터 × 8가지 행동 영상 생성 (videos 명령) → tools/mood_raw/{char}-{mood}.mp4"""
import os, sys, subprocess, time, concurrent.futures as cf

ROOT = '/workspace/somin-magic-call'
RAW = os.path.join(ROOT, 'tools', 'mood_raw')
os.makedirs(RAW, exist_ok=True)

CHARS = {
 'ruby':   'a cheerful little girl fairy with pastel pink pigtails, heart-tipped antennae, iridescent translucent wings and a pink tulle dress with a heart brooch, sitting on a pink bed in a softly lit pink bedroom with warm fairy lights',
 'star':   'a cheerful little girl fairy with golden-blonde pigtails, tiny golden star hairpins, iridescent fairy wings and a pale yellow tulle dress with a star brooch, sitting on a pink bed in a warm fairy-light bedroom',
 'ribbon': 'a gentle little girl fairy with wavy lavender hair, a big pink satin bow headband, pointed ears, purple iridescent wings and a lilac lace dress with pink ribbon bows, sitting on a bed in a warm fairy-light room',
 'cat':    'an adorable photorealistic fluffy orange tabby kitten with huge amber eyes and a mint green collar with a silver bell, sitting on a pink blanket in a cozy pastel bedroom with warm fairy lights',
 'dog':    'a small fluffy cream-and-caramel puppy with floppy ears and a pink collar with a golden bell, sitting on a pink bed in a cozy pastel bedroom with warm fairy lights',
 'rabbit': 'an adorable white fluffy baby bunny with big dark eyes, long pink-lined ears and a pink knitted sweater with a carrot patch, sitting at a table in a cozy pastel room with warm fairy lights',
}

ACTIONS_KID = {
 'affection': 'She closes her eyes with a blissful happy smile, gently sways her head side to side and leans toward the camera as if her head is being stroked, rosy cheeks, shoulders relaxing with joy, then opens her eyes and smiles warmly at the camera.',
 'blep':      'She playfully sticks her tongue out in a cute blep, winks one eye, gives a cheeky teasing grin, tilts her head to the side, then giggles.',
 'sneeze':    'Her nose twitches and her face scrunches up, then she gives a cute little "achoo" sneeze with a small head bob and bounce, sniffs, and smiles shyly at the camera.',
 'kiss':      'She winks one eye, makes a cute little heart shape with her fingers in front of her chest, smiles sweetly and tilts her head toward the camera, then waves.',
 'pout':      'She puffs both cheeks full of air, pouts her lips, makes a cute grumpy huff, crosses her arms and turns her head slightly away, then peeks back at the camera.',
 'laugh':     'She bursts into joyful laughter, holds her tummy, bounces and wiggles with happiness, eyes squinting with glee.',
 'peekaboo':  'She covers her eyes with both hands, pauses, then uncovers her eyes and reveals a big bright smile, playing peek-a-boo with the camera.',
 'yummy':     'She holds a red strawberry in her hand, takes a happy bite, chews with her cheeks puffed out full of food, eyes sparkling, and licks her lips contentedly.',
}

ACTIONS_ANIMAL = {
 'affection': 'It closes its eyes with a blissful happy expression, leans its head toward the camera as if enjoying a head stroke, ears relaxing, sways side to side contentedly, then opens its eyes and blinks happily.',
 'blep':      'It playfully sticks its pink tongue out in a cute blep, winks one eye, gives a cheeky teasing look, tilts its head, then blinks playfully.',
 'sneeze':    'Its nose twitches and its whiskers tremble, then it gives a cute tiny "achoo" sneeze with a small head bob and bounce, sniffs, and looks at the camera.',
 'kiss':      'It winks one eye, tilts its head sweetly and lifts one front paw toward the camera as if sending a little heart, then blinks affectionately.',
 'pout':      'It puffs its cheeks out, pouts its mouth in a cute grumpy huff, turns its head slightly away, then peeks back at the camera.',
 'laugh':     'It bursts into joyful giggles, bounces up and down on its paws, ears flapping cheerfully, eyes squinting with glee.',
 'peekaboo':  'It covers its eyes with both front paws, pauses, then uncovers its eyes and reveals a bright happy look as if playing peek-a-boo with the camera.',
 'yummy':     'It happily munches a red strawberry with its cheeks puffed out full of food, eyes sparkling, licking its mouth contentedly.',
}
ANIMAL_OVERRIDE_YUMMY = {'rabbit': 'It happily nibbles an orange carrot with its cheeks puffed out, chewing adorably, nose wiggling, eyes sparkling with delight.'}

TAIL = 'Same character, same outfit, same room and lighting as the reference image. Photorealistic, one continuous static vertical shot, camera fixed. No text, no captions, no dialogue, no speech, soft ambient room tone only.'

def prompt_for(char, mood):
    scene = CHARS[char]
    if char in ('cat', 'dog', 'rabbit'):
        act = ANIMAL_OVERRIDE_YUMMY.get(char) if mood == 'yummy' else None
        act = act or ACTIONS_ANIMAL[mood]
        return 'Using this exact reference image as the first frame: the same photorealistic scene of %s. %s %s' % (scene, act, TAIL)
    return 'Using this exact reference image as the first frame: the same photorealistic scene of %s. %s %s' % (scene, ACTIONS_KID[mood], TAIL)

def run_one(char, mood):
    out = os.path.join(RAW, '%s-%s.mp4' % (char, mood))
    if os.path.exists(out) and os.path.getsize(out) > 100000:
        return (char, mood, 'skip', 0)
    img = os.path.join(ROOT, 'assets', char + '.jpg')
    cmd = ['videos', prompt_for(char, mood), '--image', img, '--duration', '4',
           '--aspect-ratio', '9:16', '--out', out]
    t0 = time.time()
    last = ''
    for attempt in range(4):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        if r.returncode == 0 and os.path.exists(out):
            return (char, mood, 'ok', round(time.time() - t0, 1))
        last = (r.stdout or '') + (r.stderr or '')
        if 'rate_limited' in last or 'rate limit' in last:
            time.sleep(33); continue
        break
    return (char, mood, 'FAIL: ' + last[-260:], round(time.time() - t0, 1))

if __name__ == '__main__':
    chars = sys.argv[1].split(',') if len(sys.argv) > 1 else list(CHARS)
    moods = sys.argv[2].split(',') if len(sys.argv) > 2 else list(ACTIONS_KID)
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    jobs = [(c, m) for c in chars for m in moods]
    t0 = time.time()
    if workers <= 1:
        for i, (c, m) in enumerate(jobs):
            cc, mm, st, dt = run_one(c, m)
            print('%s-%s: %s (%ss)' % (cc, mm, st, dt), flush=True)
            if i < len(jobs) - 1 and st != 'skip':
                time.sleep(32)
    else:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(run_one, c, m): (c, m) for c, m in jobs}
            for f in cf.as_completed(futs):
                c, m, st, dt = f.result()
                print('%s-%s: %s (%ss)' % (c, m, st, dt), flush=True)
    print('TOTAL %.1fs, files=%d' % (time.time() - t0, len([f for f in os.listdir(RAW) if f.endswith('.mp4')])))
