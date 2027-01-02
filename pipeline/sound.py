"""python3 pipeline/sound.py DIR [--guide]      sounds of the shot list and of the scenes + music + voice, -14 LUFS -> audio/mix.wav.  --guide: only the shot list, for the storyboard -> audio/guide.wav
Every sound gets its loudness from sounds.json, in dB against the measured voice: 0 = as loud as the voice. The music makes room for the voice and follows the shot list (starts, low, full, stops dead, fades out).
A file assets/sounds/NAME.wav (or NAME_1.wav, NAME_2.wav ...) replaces the made-up sound of that name."""
import json, os, re, subprocess, sys, wave, zlib
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from shots import SOUNDS, sounds
D = Path(sys.argv[1]); A = D / 'audio'; GUIDE = '--guide' in sys.argv; SR = 48000; ROOT = Path(__file__).resolve().parent.parent
read = lambda f, d=None: json.loads(f.read_text(encoding='utf-8')) if f.exists() else d
S, T, SHOTS = read(D / 'script.json'), read(A / 'timing.json')['total'], read(A / 'shots.json', []); E = {'sound': []} if GUIDE else read(A / 'events.json', {'sound': []}); N = int(T * SR); pi = np.pi
db = lambda x: 10 ** (x / 20)
def load(f, chain='anull', loop=False):                                    # any sound file -> stereo, 48 kHz
    r = subprocess.run(['ffmpeg', '-v', 'error', *(['-stream_loop', '-1'] if loop else []), '-i', str(f), '-t', str(T), '-af', chain, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode: raise SystemExit(f'error: {f} cannot be read: {r.stderr.decode()[:200]}')
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).astype('f8')
STORE = {}
def own_sound(f): STORE[f] = STORE[f] if f in STORE else load(f); return STORE[f]
def fill(x): return np.pad(x[:N], ((0, max(0, N - len(x))), (0, 0)))
def quick(n):                                                              # next length that is fast to transform
    k = 2 ** max(0, int(np.ceil(np.log2(max(n, 2)))) - 3); return -(-n // k) * k
def band(x, lo, hi):
    m = quick(len(x)); f = np.fft.rfftfreq(m, 1 / SR); return np.fft.irfft(np.fft.rfft(x, m) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), m)[:len(x)]
def loud(x, w=.05):                                                        # loudness of the loudest moment, w seconds long. Below 70 Hz small speakers play nothing, so it does not count
    y = band(x, 70, 9000) ** 2; k = max(1, int(w * SR)); c = np.concatenate([[0], np.cumsum(y)]); return float(np.sqrt(max((c[k:] - c[:-k]).max() if len(y) > k else c[-1], 0) / k))

# ---------------------------------------------------------------- made-up sounds. q = seconds from the beginning, r = chance that is the same every time
def ax(d): return np.arange(int(d * SR)) / SR
def nz(r, q): return r.standard_normal(len(q))
def nb(r, q, lo, hi): x = band(nz(r, q), lo, hi); return x / (x.std() + 1e-9)
def ping(q, *parts): return sum(a * np.sin(2 * pi * f * q) * np.exp(-q * d) for f, d, a in parts)
def grains(r, q, rate, lo, hi, d=60, spread=1.):                           # many tiny knocks: crumbling, tearing, crackling
    x = np.zeros(len(q)); n = max(1, int(rate * len(q) / SR))
    for i, a in zip(r.integers(0, len(q), n), r.exponential(spread, n)): x[i] += a * r.choice([-1, 1])
    k = ax(min(.12, 6 / d)); c = r.standard_normal(len(k)) * np.exp(-k * d); m = quick(len(x) + len(c)); return band(np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(c, m), m)[:len(q)], lo, hi)
def slow(r, q, f):                                                         # a wandering value, 0 to 1
    m = max(2, int(q[-1] * f) + 3); return np.interp(q * f, np.arange(m), r.random(m))
def tone(q, f, h=(1, .5, .3)): p = 2 * pi * np.cumsum(np.broadcast_to(f, q.shape)) / SR; return sum(a * np.sin(p * (i + 1)) for i, a in enumerate(h))
bump = lambda q, a, b: np.clip(q / a, 0, 1) * np.exp(-np.clip(q - a, 0, None) * b)
def rip(r): q = ax(.55); v = .35 + .65 * slow(r, q, 14); return (grains(r, q, 2600, 1200, 9500, 420) * 3 + .5 * nb(r, q, 1800, 8000) * .3) * v * np.clip(q / .03, 0, 1) * np.clip((.55 - q) / .06, 0, 1)
def step(r): q = ax(.22); return ping(q, (95, 38, 1), (210, 60, .5)) + .3 * nb(r, q, 300, 2500) * np.exp(-q * 45)
def snow(r): q = ax(.3); return grains(r, q, 1500, 900, 6500, 300) * np.sin(pi * np.clip(q / .3, 0, 1)) ** .7
def dig(r): q = ax(.6); return .8 * nb(r, q, 700, 5200) * bump(q, .05, 9) + grains(r, q, 260, 250, 3000, 90) * np.exp(-np.clip(q - .15, 0, None) * 7) + .8 * ping(q, (120, 22, 1))
def clank(r): q = ax(1.1); return ping(q, (523, 7, .7), (1187, 9, .8), (1893, 13, .6), (2971, 17, .5), (4450, 26, .3)) + .9 * nb(r, q, 1000, 7000) * np.exp(-q * 90) + ping(q, (140, 30, 1.2))
def clink(r): q = ax(.5); return ping(q, (1730, 24, 1), (2890, 32, .7), (4410, 45, .5))
def clunk(r): q = ax(.6); f = .9 + .2 * r.random(); return ping(q, (120 * f, 20, 1), (283 * f, 34, .7), (611 * f, 48, .5), (1370 * f, 70, .3)) + .9 * nb(r, q, 250, 3500) * np.exp(-q * 75) + .25 * grains(r, q, 120, 800, 5000, 200) * np.exp(-q * 14)
def thud(r): q = ax(.8); return tone(q, 62 + 70 * np.exp(-q * 18), (1, .7, .45, .25)) * np.exp(-q * 7.5) + .7 * nb(r, q, 90, 900) * np.exp(-q * 20)
def hit(r): q = ax(1.4); return tone(q, 48 + 80 * np.exp(-q * 14), (1, .7, .5, .3)) * np.exp(-q * 4.5) + nb(r, q, 100, 2600) * np.exp(-q * 14) + .5 * grains(r, q, 120, 300, 4000, 60) * np.exp(-q * 4)
def bonk(r): q = ax(.45); return tone(q, 330 - 90 * np.clip(q / .1, 0, 1), (1, .25, .3)) * np.exp(-q * 13) + .5 * nb(r, q, 500, 3000) * np.exp(-q * 110)
def crack(r): q = ax(1.2); f = .7 + .6 * r.random(); return 1.3 * nb(r, q, 250 * f, 3800 * f) * np.exp(-q * 55) + 1.4 * grains(r, q, 160, 250, 4200 * f, 110) * np.exp(-q * (3 + 4 * r.random())) + ping(q, (150 * f, 22, 1), (77 * f, 14, .8))
def snap(r): q = ax(.16); return nb(r, q, 1200, 9000) * np.exp(-q * 110) + ping(q, (1450, 60, .8))
def click(r): q = ax(.09); k = np.clip(q - .035, 0, None); return nb(r, q, 1800, 9000) * (np.exp(-q * 420) + .6 * (q > .035) * np.exp(-k * 420)) + ping(q, (2300, 150, .6))
def pop(r): q = ax(.16); return tone(q, 340 + 700 * np.clip(q / .07, 0, 1), (1, .15)) * np.sin(pi * np.clip(q / .11, 0, 1))
def tick(r): q = ax(.08); return ping(q, (2650, 130, 1), (4100, 170, .5), (900, 120, .5))
def splash(r): q = ax(2.4); x = .9 * nb(r, q, 250, 2600) * bump(q, .05, 3.2) + .5 * nb(r, q, 2000, 6500) * bump(q, .09, 6) + 1.1 * tone(q, 85 + 90 * np.exp(-q * 9), (1, .4)) * bump(q, .01, 8); return x + 1.1 * plop(r, q, 26, 140, 620) * bump(q, .15, 1.7)
def drop(r): q = ax(.25); return tone(q, 620 + 900 * np.clip((q - .02) / .09, 0, 1), (1,)) * bump(q, .012, 26)
def whoosh(r): q = ax(.75); c = np.exp(-((q - .38) / .15) ** 2); return (nb(r, q, 250, 1500) + 1.1 * nb(r, q, 1200, 6000) * c) * c
def swish(r): q = ax(.34); return nb(r, q, 1500, 8000) * np.exp(-((q - .15) / .065) ** 2)
def psh(r): q = ax(.9); return nb(r, q, 1500, 9500) * bump(q, .012, 5)
def blip(r): q = ax(.16); return ping(q, (880, 26, 1), (1320, 34, .5))
def sub(r): q = ax(2.2); return tone(q, 42 + 60 * np.exp(-q * 5), (1, .8, .5, .3)) * bump(q, .01, 2.2) + .4 * nb(r, q, 100, 700) * np.exp(-q * 9)
def riser(r): q = ax(2.); k = q / 2; return (nb(r, q, 500, 5000) * .7 + tone(q, 160 * 2 ** (1.6 * k), (.7, .5, .4))) * k ** 2.2 * np.clip((2 - q) / .015, 0, 1)
def breath(r): q = ax(1.1); return nb(r, q, 500, 3800) * np.sin(pi * np.clip(q / 1.1, 0, 1)) ** 1.6
def bell(r): q = ax(1.8); return ping(q, (1318, 2.6, 1), (2637, 4, .45), (3560, 5, .35), (5270, 8, .2))
def squeak(r): q = ax(.4); return tone(q, 900 + 500 * np.sin(pi * q / .4) + 40 * np.sin(2 * pi * 31 * q), (1, .6, .4, .3)) * np.sin(pi * np.clip(q / .4, 0, 1)) ** .8
def wind(r, q): return (nb(r, q, 180, 900) + .35 * nb(r, q, 900, 2400) * slow(r, q, .8)) * (.45 + .55 * slow(r, q, .5))
def rush(r, q): return (nb(r, q, 250, 2200) + .4 * nb(r, q, 1800, 6000) + .5 * nb(r, q, 80, 260)) * (.7 + .3 * slow(r, q, 3))
def room(r, q): return nb(r, q, 90, 500) + .15 * nb(r, q, 500, 3000)
def hum(r, q): return tone(q, 58, (1, .8, .55, .35, .2)) * (.85 + .15 * slow(r, q, .6)) + .25 * nb(r, q, 80, 600)
def drill(r, q): f = 118 + 6 * slow(r, q, 5); return tone(q, f, (.8, .7, .6, .5, .5, .4, .4)) * (.7 + .3 * np.sin(2 * pi * 27 * q)) + 1.1 * nb(r, q, 900, 5500) * (.6 + .4 * slow(r, q, 18)) + .6 * grains(r, q, 220, 300, 3000, 90)
def motor(r, q): f = 88 + 4 * slow(r, q, 2); return tone(q, f, (1, .8, .6, .4, .3)) * (.8 + .2 * np.sin(2 * pi * 14 * q)) + .4 * nb(r, q, 200, 1600)
def hyd(r, q): return nb(r, q, 700, 3800) * .6 + tone(q, 150 + 90 * q / q[-1], (.6, .3))
def rumble(r, q): return nb(r, q, 60, 260) * (.6 + .4 * slow(r, q, 3)) + .5 * grains(r, q, 25, 120, 900, 20) + .25 * nb(r, q, 260, 900)
def lava(r, q):
    x = .5 * nb(r, q, 70, 350)
    for i in r.integers(0, max(1, len(q) - SR // 2), int(q[-1] * 4) + 1): k = ax(.05 + .16 * r.random()); x[i:i + len(k)] += (2.5 * tone(k, 90 + 160 * r.random() + 260 * k / k[-1], (1, .4)) * np.sin(pi * k / k[-1]))[:len(x) - i]
    return x
def plop(r, q, rate, lo, hi):                                              # bubbles: short tones that rise
    x = np.zeros(len(q))
    for i in r.integers(0, max(1, len(q) - 99), max(1, int(q[-1] * rate))): k = ax(.03 + .09 * r.random()); f = lo * (hi / lo) ** r.random(); y = np.sin(2 * pi * np.cumsum(f * (1 + .5 * k / k[-1])) / SR) * bump(k, .006, 30) * r.exponential(.6); x[i:i + len(k)] += y[:len(x) - i]
    return x
def water(r, q): return (nb(r, q, 300, 2600) + .45 * nb(r, q, 2600, 6000) * slow(r, q, 1.1)) * (.35 + .65 * slow(r, q, .35) * (.5 + .5 * slow(r, q, .9))) + .35 * nb(r, q, 120, 450) + .5 * plop(r, q, 5, 300, 900)
def fire(r, q): return .35 * nb(r, q, 120, 800) * (.6 + .4 * slow(r, q, 4)) + 1.6 * grains(r, q, 16, 900, 7500, 260)
def birds(r, q):
    x = .06 * nb(r, q, 300, 3000)
    for i in r.integers(0, len(q), int(q[-1] * 1.3) + 1):
        f, m = 2500 + 2200 * r.random(), r.integers(2, 6)
        for j in range(m): k = ax(.07); a = i + int(j * .11 * SR); y = tone(k, f + 500 * np.sin(2 * pi * k / .07), (1, .15)) * np.sin(pi * k / k[-1]) * (.4 + .6 * r.random()); x[a:a + len(k)] += y[:max(0, len(x) - a)]
    return x
def crickets(r, q): return sum(np.sin(2 * pi * f * q) * np.clip(np.sin(2 * pi * 31 * q), 0, 1) * (np.sin(2 * pi * s * q + p) > .1) for f, s, p in ((4300, 1.1, 0), (4720, .83, 2))) + .1 * nb(r, q, 200, 2000)
def drone(r, q): return tone(q, 73.4, (1, .7, .5, .3, .2)) + tone(q, 77.8, (.7, .5, .35)) * slow(r, q, .3) + .3 * nb(r, q, 100, 700) * slow(r, q, .4)
def vacuum(r, q): f = 210 + 260 * (1 - np.exp(-q * 1.5)); return tone(q, f, (.7, .5, .4, .2)) + nb(r, q, 700, 6000) * .9
def creak(r, q):                                                            # steel or wood sticks and slips: knocks that come faster and slower, ringing in a few hard tones
    x = np.zeros(len(q)); t = .05 + .3 * r.random()
    while t < q[-1]:
        d = .5 + 1.1 * r.random(); k = ax(d); at, hits = 0., []; f0 = 14 + 22 * r.random()
        while at < d - .02: hits.append((at, .4 + .6 * r.random())); at += (1 + .5 * (r.random() - .5)) / (f0 * (1 + .9 * np.sin(pi * at / d)))
        y = np.zeros(len(k)); m = ax(.16); ring = ping(m, *[(f * (.93 + .14 * r.random()), d_, a_) for f, d_, a_ in ((212, 26, 1), (487, 34, .8), (905, 46, .5), (1630, 60, .3))])
        for h, v in hits: i = int(h * SR); y[i:i + len(m)] += v * ring[:len(y) - i]
        y *= np.sin(pi * np.clip(k / d, 0, 1)) ** .7; i = int(t * SR); x[i:i + len(k)] += y[:max(0, len(x) - i)]; t += d * .8 + 1.6 * r.random()
    return x
def flood(r, q): return (nb(r, q, 180, 1500) + .5 * nb(r, q, 1500, 5000) * slow(r, q, 2)) * (.6 + .4 * slow(r, q, 1.3)) + .8 * plop(r, q, 22, 160, 700)
def falls(r, q): return 1.2 * nb(r, q, 60, 300) * (.75 + .25 * slow(r, q, 2)) + nb(r, q, 300, 3000) * (.8 + .2 * slow(r, q, 4)) + .35 * nb(r, q, 3000, 7500)
def under(r, q): return nb(r, q, 60, 320) * (.6 + .4 * slow(r, q, .5)) + .5 * plop(r, q, 2.5, 120, 420)
def keys(r, q):                                                             # typing: no two strokes alike
    x, t = np.zeros(len(q)), .02
    while t < q[-1] - .06: k = ax(.09); g = .7 + .6 * r.random(); y = g * (nb(r, k, 900, 5500) * np.exp(-k * 150) + ping(k, (240 * g, 60, .9), (1900 * g, 95, .5))); i = int(t * SR); x[i:i + len(k)] += y[:max(0, len(x) - i)]; t += .055 + .075 * r.random()
    return x
def stamp(r): q = ax(.5); k = np.clip(q - .05, 0, None); return tone(q, 88 + 60 * np.exp(-q * 30), (1, .5, .2)) * np.exp(-q * 20) + .8 * nb(r, q, 700, 3200) * np.exp(-q * 85) + .25 * (q > .05) * nb(r, q, 300, 1800) * np.exp(-k * 30)
def breaker(r): q = ax(.7); k = np.clip(q - .035, 0, None); g = .92 + .16 * r.random(); return ping(q, (96 * g, 18, 1.1), (340 * g, 36, .7), (1240 * g, 60, .4)) + nb(r, q, 500, 5000) * np.exp(-q * 120) + .7 * (q > .035) * nb(r, q, 1200, 6000) * np.exp(-k * 160)
def feet(r, q):                                                             # several people run on hard ground
    x = np.zeros(len(q))
    for _ in range(7):
        t, d, g = .35 * r.random(), .3 + .07 * r.random(), .5 + .5 * r.random()
        while t < q[-1] - .05: k = ax(.14); y = g * (.6 * ping(k, (105 + 40 * r.random(), 45, 1)) + .8 * nb(r, k, 350, 3200) * bump(k, .012, 42)); i = int(t * SR); x[i:i + len(k)] += y[:max(0, len(x) - i)]; t += d * (.93 + .14 * r.random())
    return x
def collapse(r, q): e = np.clip(q / (.35 * q[-1]), 0, 1) ** 1.5 * np.clip((q[-1] - q) / (.45 * q[-1]), 0, 1); return e * (nb(r, q, 60, 300) + 1.5 * grains(r, q, 45, 150, 1800, 30) + .5 * nb(r, q, 300, 2200) * slow(r, q, 5))
def winch(r, q): f = 46 + 30 * np.clip(q / .8, 0, 1) * np.clip((q[-1] - q) / .6, 0, 1); return tone(q, f, (1, .7, .6, .3, .25)) * .7 + .5 * tone(q, f * 7.3, (.3, .15)) * slow(r, q, 6) + .35 * nb(r, q, 200, 1800) + .9 * grains(r, q, 7, 300, 2400, 70)
def rig(r, q): p = np.clip(np.sin(2 * pi * 1.35 * q), 0, 1) ** 5; return tone(q, 41 + 2 * slow(r, q, 1), (1, .8, .6, .35)) * .6 + nb(r, q, 70, 500) * (.4 + .9 * p) + .5 * nb(r, q, 600, 2600) * (.3 + .7 * slow(r, q, 7)) * .5
def rattle(r, q): return grains(r, q, 30, 1500, 4200, 160) * (.4 + .6 * slow(r, q, 3))
def drag(r, q): return (nb(r, q, 180, 1600) + .5 * grains(r, q, 180, 400, 4500, 120)) * (.35 + .65 * (.5 + .5 * np.sin(2 * pi * .9 * q)) ** .7)

# ---------------------------------------------------------------- everything on its place
VO = A / 'voice.wav'; voice = os.environ.get('REEL_VOICE', '1') == '1' and VO.exists(); v = fill(load(VO, 'highpass=f=80,equalizer=f=420:t=q:w=1.3:g=-3,equalizer=f=2600:t=q:w=1:g=2.5,acompressor=threshold=0.12:ratio=3:attack=8:release=120:makeup=1.6')) if voice else np.zeros((N, 2))
hop = SR // 100; rows = max(1, N // hop); level = np.sqrt((v[:rows * hop, 0].reshape(rows, hop) ** 2).mean(1) + 1e-12) if N >= hop else np.array([1e-6]); talk = level > .02; REF = float(np.sqrt((level[talk] ** 2).mean())) if talk.sum() > 20 else .12
BED = subprocess.Popen([sys.executable, str(ROOT / 'pipeline/bed.py'), str(D)]) if S.get('bed') and not S.get('music') else None      # the studio's own music, made meanwhile
LIST = []                                                                  # name, start, end, extra dB
for s, after in zip(SHOTS, [*SHOTS[1:], {}]):                              # a long sound rings a little into the next shot, except when that one comes with a bang
    for name, a, b, g in sounds(s.get('sound')):
        a0 = s['start'] + a; long = SOUNDS[name][2:]; LIST.append((name, a0, (s['start'] + b if b is not None else s['end'] + (.15 if after.get('cut') == 'smash' or after.get('space') != s.get('space') else .6)) if long else None, g, s.get('space')))
for name, a, *more in E['sound']:
    if name not in SOUNDS: raise SystemExit(f'error: the scene asks for a sound "{name}" that does not exist. There are: {", ".join(SOUNDS)}')
    LIST.append((name, a, more[0] if SOUNDS[name][2:] and more else a + 1 if SOUNDS[name][2:] else None, 0, next((s.get('space') for s in SHOTS if s['start'] <= a < s['end']), None)))
# where a shot takes place: "space": "open" | "hall" | "close" | "under". Length of the echo in s, delay, darkest and brightest Hz, how much of it. None = a little room
SPACE = {None: (.5, 0, 250, 4200, .16), 'close': (.18, 0, 300, 5000, .07), 'open': (.9, .05, 200, 2600, .12), 'hall': (2.6, .035, 120, 2400, .42), 'under': (1.1, .01, 60, 500, .3)}
WIDE = {'wind', 'rush', 'room', 'rumble', 'lava', 'water', 'fire', 'birds', 'crickets', 'flood', 'falls', 'under', 'feet', 'collapse', 'rattle'}   # both ears hear their own
bus = {k: np.zeros((N, 2)) for k in SPACE}; fx = np.zeros((N, 2)); told = []; seen = {}
for name, a, b, g, where in sorted(LIST, key=lambda x: x[1]):
    n = seen[name] = seen.get(name, 0) + 1; r = np.random.default_rng(zlib.crc32(name.encode()) + 7919 * n); own = sorted((ROOT / 'assets/sounds').glob(f'{name}.*')) + sorted((ROOT / 'assets/sounds').glob(f'{name}_*'))
    if a >= T: print(f'WARNING sound: {name} at {a:.1f} s comes after the end'); continue
    if own:
        x = own_sound(own[n % len(own)]).copy(); x = x if b else x.mean(1)
        if not b: y = np.concatenate([[0], np.cumsum(band(x, 70, 9000) ** 2)]); w = SR // 20; a = max(0, a - max(0, int((y[w:] - y[:-w]).argmax()) / SR + .02))   # a recording begins before its hit: the hit belongs on the time asked for
        if b: m = int((min(b, T) - a) * SR); x = np.concatenate([x] * (m // len(x) + 1))[:m]
    else:
        k = ax(max(.3, min(b, T) - a)) if b else None; x = globals()[name](r, k) if b else globals()[name](r)
        if b and name in WIDE: y = globals()[name](np.random.default_rng(zlib.crc32(name.encode()) + 7919 * n + 1), k); x = np.stack([.85 * x + .53 * y, .85 * x - .53 * y], 1)
    if name == 'riser': a = max(0, a - len(x) / SR)
    if b: k = ax(len(x) / SR)[:len(x)]; e = len(x) / SR; i, o = min(.25, e / 4), min(.7, e / 3); x = (x[:len(k)].T * np.clip(k / i, 0, 1) * np.clip((e - k) / o, 0, 1)).T
    if where == 'under': x = np.stack([band(c, 20, 480) for c in x.T], 1) if x.ndim > 1 else band(x, 20, 480)
    x = x * REF * db(SOUNDS[name][1] + g) / max(loud(x if x.ndim < 2 else x[:, 0], .4 if b else .05), 1e-9); p = 0 if b else .28 * (r.random() - .5); i = int(a * SR); x = x[:N - i]
    bus[where if where in SPACE else None][i:i + len(x)] += x if x.ndim > 1 else np.stack([x * (1 - p), x * (1 + p)], 1); told.append((name, i, len(x), bool(b)))
for where, dry in bus.items():                                             # every place has its own echo
    fx += dry
    if not dry.any(): continue
    long_, late, lo, hi, much = SPACE[where]; r = np.random.default_rng(1); k = ax(long_ + late); tail = np.stack([band(r.standard_normal(len(k)) * (k >= late) * np.exp(-np.clip(k - late, 0, None) * 6.9 / long_), lo, hi) for _ in (0, 1)], 1); tail /= np.sqrt((tail ** 2).sum(0)) + 1e-9; m = quick(N + len(k))
    fx += much * np.stack([np.fft.irfft(np.fft.rfft(dry[:, c], m) * np.fft.rfft(tail[:, c], m), m)[:N] for c in (0, 1)], 1)
def _follow(x, up, down):
    y = np.empty(len(x)); s = 0.
    for i, q in enumerate(x): s += (q - s) * (up if q > s else down); y[i] = s
    return y
duck = np.interp(np.arange(N) / hop, np.arange(rows), _follow(np.clip(level / REF, 0, 1), .25, .016)) if voice else np.zeros(N)
MU = S.get('music')
if not MU and S.get('bed'):                                                # no song chosen: the studio's own quiet music, which follows the moods of the shots
    if BED.wait(): raise SystemExit('error: the music could not be made')
    MU = str((A / 'bed.wav').resolve())
mu = np.zeros((N, 2)); states = [(s['start'], s['music']) for s in SHOTS if s.get('music')]
if MU and (ROOT / MU).exists():
    x = fill(load(ROOT / MU, loop=True)); q = np.arange(N) / SR; full = REF * db(-5); x *= full / max(float(np.sqrt((x ** 2).mean())), 1e-6); want = np.empty(rows); now, i, step_ = (0. if any(w == 'start' for _, w in states[:1]) else 1.), 0, .02
    aim = now
    for j in range(rows):
        while i < len(states) and states[i][0] <= j * hop / SR:
            w = states[i][1]; aim, step_ = {'start': (1, .03), 'full': (1, .02), 'low': (.4, .015), 'stop': (0, 1), 'out': (0, .006)}[w]; i += 1
        now += (aim - now) * step_; want[j] = now
    mu = x * (np.interp(np.arange(N) / hop, np.arange(rows), want) * db(-10 * duck) * np.clip(q / .3, 0, 1) * np.clip((T - q) / 1.5, 0, 1))[:, None]
air = band(np.random.default_rng(5).standard_normal(N), 90, 2200) if SHOTS else np.zeros(N); air *= REF * db(-40) / (air.std() + 1e-9)     # never dead silence
fx *= db(-3 * duck)[:, None]; out = v + mu + fx + air[:, None]
dull = []
for name, i, n, long in told:
    h = 0 if long else int(np.convolve(fx[i:i + n, 0] ** 2, np.ones(480), 'same').argmax()); i += max(0, h - 960); m = min(n, SR if long else SR // 5); a = float(np.sqrt((band(fx[i:i + m, 0], 120, 9000) ** 2).mean())) if m > 100 else 1; o = float(np.sqrt((band((v + mu)[i:i + m, 0], 120, 9000) ** 2).mean())) if m > 100 else 0
    if not long and a < o * db(-15): dull.append(f'{name} at {i / SR:.1f} s')
if dull: print(f'WARNING sound: Hardly to be heard under voice and music: {", ".join(dull[:6])}' + (f' and {len(dull) - 6} more' if len(dull) > 6 else ''))
RAW, TO = A / '.raw.wav', A / ('guide.wav' if GUIDE else 'mix.wav')
def put(x, f, g=1.):
    with wave.open(str(f), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x * g, -1, 1) * 32767).astype('<i2').tobytes())
top = abs(out).max(); k = .5 / max(top, 1e-9) if top > .5 else 1.; put(out, RAW, k); t = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(RAW), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; lufs = float(re.findall(r'I:\s+(-?[\d.]+|-inf) LUFS', t)[-1]); gain = min(30, -14 - lufs) if lufs > -60 else 0
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(RAW), '-af', f'volume={gain}dB,alimiter=limit=0.8:level=false:attack=4:release=60', '-ar', str(SR), '-c:a', 'pcm_s16le', str(TO)], check=True); RAW.unlink()
print(f'CHECK sound {len(told)} sounds of {len(seen)} kinds, music {"yes" if MU and mu.any() else "no"}, {T:.1f} s')
