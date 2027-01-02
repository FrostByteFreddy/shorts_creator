"""python3 scripts/get_sounds.py [FOLDER]      real recordings -> assets/sounds/NAME_1.wav ..., they replace the made-up sounds of pipeline/sound.py
17 files, 31 MB, from https://bigsoundbank.com (licence CC0: free, also commercial, no credit needed). Files already in FOLDER (usual: assets/sounds_raw) are not loaded again."""
import subprocess, sys, urllib.request, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'assets/sounds_raw'; OUT = ROOT / 'assets/sounds'; SR = 48000
RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)

def cut(id, a=0., d=None, speed=1., lo=40, hi=16000):                      # a piece of a recording. speed .5 = half as fast and an octave lower, sounds twice as big
    f = RAW / f'{id}.mp3'
    if not f.exists():
        print('loading', f.name); tmp = f.with_suffix('.part')
        with urllib.request.urlopen(f'https://bigsoundbank.com/UPLOAD/mp3/{id}.mp3', timeout=60) as r: tmp.write_bytes(r.read())
        tmp.rename(f)
    chain = f'asetrate={int(SR * speed)},aresample={SR},highpass=f={lo},lowpass=f={hi}'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), *(['-t', str(d)] if d else []), '-i', str(f), '-af', chain, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).astype('f8')
def soft(x, i=.004, o=.08):                                                # no click at the ends
    k = np.arange(len(x)) / SR; return x * (np.clip(k / i, 0, 1) * np.clip((len(x) / SR - k) / o, 0, 1))[:, None]
def mix(d, *parts):                                                        # parts: (sound, start in s, how strong, left -1 .. right 1)
    y = np.zeros((int(d * SR), 2))
    for x, t, g, p in parts: i = int(t * SR); x = x[:max(0, len(y) - i)]; y[i:i + len(x)] += x * g * np.array([min(1, 1 - p), min(1, 1 + p)])
    return y
def loop(x, f=1.5):                                                        # the end melts into the beginning, so it can repeat
    n = int(f * SR); k = np.linspace(0, 1, n)[:, None]; y = x[:-n].copy(); y[:n] = y[:n] * np.sqrt(k) + x[-n:] * np.sqrt(1 - k); return y
def even(x): return x / (np.sqrt((x ** 2).mean()) + 1e-9)
def save(name, *all):
    for old in OUT.glob(f'{name}_*.wav'): old.unlink()
    for n, x in enumerate(all, 1):
        with wave.open(str(OUT / f'{name}_{n}.wav'), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x / abs(x).max() * .7 * 32767).astype('<i2').tobytes())
    print(f'{name:9}', ' '.join(f'{len(x) / SR:.1f}s' for x in all))
R = np.random.default_rng(8)

save('splash', soft(cut('1519', .08), o=.6), soft(cut('1520', .08, 4.5, .8), o=1), soft(cut('1521', .08, None, .85), o=.6))
save('birds', *(loop(cut('0691', a, 34, lo=250)) for a in (4, 62, 108)))
save('water', *(loop(cut('2756', a, 30, lo=150, hi=2600)) for a in (10, 90)))
def heavy(a): return loop(even(cut('2756', a, 24)) + .8 * even(cut('3430', a % 30, 24, lo=50, hi=500)))
save('falls', heavy(20), heavy(120)); save('under', loop(cut('3430', 15, 34, .8, hi=700)))
save('flood', *(loop(even(cut('2756', a, 20, .7, lo=120, hi=3500))) for a in (50, 150)))
save('creak', *(soft(cut('0683', a, d, .36, lo=60, hi=3500), .06, .4) for a, d in ((.35, 1.3), (6.6, 1.6), (19, 2.4), (13.2, 1.9))))     # a gate, slowed down: a big steel frame bends
save('breaker', *(soft(cut('1092', a, .8, .75), o=.2) for a in (.2, 2.95, 6.7, 9.1, 11.3)))
save('dig', *(soft(cut('1305', a, 1.1, hi=9000), .05, .3) for a in (51.95, 53.9, 63.3, 68.25)))
save('motor', loop(cut('1443', 8, 36, hi=6000))); save('rig', loop(cut('0804', 2, 24, .85, hi=7000)))
save('winch', loop(cut('1134', 1, 17, .5, hi=3500))); save('keys', soft(cut('2839', .38, 5.9)))
def run(a, sp): return cut('0514', a, 7.5, sp, lo=90, hi=7000)
save('feet', mix(6.5, *((run(R.random() * 2, .9 + .2 * R.random()), R.random() * .3, .5 + .5 * R.random(), p) for p in np.linspace(-.7, .7, 6))))
save('step', *(soft(cut('1117', a - .06, .5, hi=8000), o=.15) for a in (.48, 46.0, 54.02, 68.08)))
save('crack', *(soft(mix(1.1, (cut('1299', a, .35, .45, hi=7000), 0, 1, 0), (cut('1022', b, .9, .7, hi=1500), 0, .25, 0)), o=.3) for a, b in ((3.7, 11.6), (1.08, 16.5), (.2, 14.9))))
STONES = (1.68, 4.6, 6.2, 10.05, 11.65, 13.2, 14.92, 16.5, 18.58, 25.0, 27.9)
def rocks(d): return mix(d, *((cut('1022', R.choice(STONES), 1.1, .45 + .45 * R.random(), hi=6000), R.random() ** 1.1 * d * .93, .3 + .7 * R.random(), 1.4 * R.random() - .7) for _ in range(int(d * 9))))
save('collapse', rocks(6), rocks(6))
