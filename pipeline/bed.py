"""python3 pipeline/bed.py DIR      quiet music made by the studio itself, no rights to clear. script.json: "bed": {"key": "D", "moods": {"shot name": "calm|uneasy|driven|sad|warm|none"}} -> audio/bed.wav, as long as the voice. The mood holds until the next shot that names one."""
import json, sys, wave
from pathlib import Path
import numpy as np
SR = 48000; D = Path(sys.argv[1]); A = D / 'audio'; S = json.loads((D / 'script.json').read_text(encoding='utf-8')); B = S.get('bed') or {}; T = json.loads((A / 'timing.json').read_text())['total']; SH = json.loads((A / 'shots.json').read_text(encoding='utf-8'))
root = 2 ** (['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'].index(B.get('key', 'D')) / 12) * 65.406; N = int(T * SR); out = np.zeros((N + SR * 12, 2)); R = np.random.default_rng(3)
# chords in half steps above the root, seconds per chord, seconds per plucked note (0 = none), pulse in the bass, brightness
MOOD = {'calm': ([[0, 7, 14, 16], [-3, 4, 9, 16], [5, 12, 16, 21], [-5, 7, 11, 14]], 7, 1.75, 0, .35), 'uneasy': ([[0, 7, 13, 15], [0, 6, 12, 15], [1, 8, 13, 17], [0, 7, 12, 15]], 6, 1.5, 1.5, .22), 'driven': ([[0, 7, 12, 15], [-4, 3, 8, 15], [-2, 5, 10, 14], [0, 7, 14, 15]], 4, .25, .5, .5), 'sad': ([[0, 7, 15, 19], [-4, 8, 12, 15], [3, 10, 15, 19], [-2, 5, 10, 14]], 7, 1.75, 0, .28), 'warm': ([[0, 7, 16, 19], [5, 12, 16, 21], [-3, 9, 12, 16], [7, 11, 14, 19]], 6, .75, 0, .45)}
hz = lambda n: root * 2 ** (n / 12)
def put(x, at, pan=0.):
    i = int(at * SR); x = x[:max(0, len(out) - i)]; out[i:i + len(x), 0] += x * np.cos((pan + 1) * np.pi / 4); out[i:i + len(x), 1] += x * np.sin((pan + 1) * np.pi / 4)
def pad(n, d, bright):
    t = np.arange(int((d + 2.5) * SR)) / SR; x = sum(np.sin(2 * np.pi * hz(n) * k * (1 + c) * t + R.random() * 6) * bright ** (k - 1) / k for k in (1, 2, 3) for c in (-.0022, .0019)); return x * np.clip(t / 1.8, 0, 1) ** 1.5 * np.clip((d + 2.5 - t) / 2.5, 0, 1) ** 1.5 * (1 + .12 * np.sin(2 * np.pi * .17 * t + n))
def pluck(n, bright):
    t = np.arange(int(3.2 * SR)) / SR; f = hz(n + 24); return sum(np.sin(2 * np.pi * f * k * t) * bright ** (k - 1) * np.exp(-t * (1.6 + k * 1.3)) for k in (1, 2, 3, 4)) * np.clip(t / .006, 0, 1)
def low(n, d):
    t = np.arange(int(d * SR)) / SR; f = hz(n - 12 if n > 4 else n); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 5) * np.clip(t / .01, 0, 1)
M, now = [], B.get('first', 'calm')
for s in SH:
    now = (B.get('moods') or {}).get(s['name'], now)
    if not M or M[-1][2] != now: M.append([s['start'], T, now]); M[-2:-1] and M[-2].__setitem__(1, s['start'])
for a, b, m in M:
    if m not in MOOD: continue
    chords, d, step, pulse, br = MOOD[m]; t, i = a, 0
    while t < b - .4:
        c, L = chords[i % len(chords)], min(d, b - t)
        for j, n in enumerate(c): put(pad(n + (12 if j else 0), L, br) * (.055 if j else .10), t, (j - 1.5) * .35)
        k = 0
        while step and k * step < L - .1: put(pluck(c[(k * 3 + i) % len(c)] + (12 if k % 5 == 3 else 0), br) * (.085 if step < .5 else .17) * (1 if k % 4 == 0 else .7), t + k * step, .6 * np.sin(k * 2.4)); k += 1
        k = 0
        while pulse and k * pulse < L - .1: put(low(c[0], .45) * (.3 if k % 2 == 0 else .18) * (.7 if pulse > 1 else 1), t + k * pulse); k += 1
        t += L; i += 1
# a room round it: echoes that get darker
wet = np.zeros_like(out)
for d, g in ((.031, .3), (.047, .28), (.083, .25), (.131, .22), (.211, .2), (.337, .17), (.541, .13), (.877, .09)):
    i = int(d * SR); w = np.cumsum(out, 0); q = 24; y = (w[q:] - w[:-q]) / q; wet[i + q:] += g * y[:len(wet) - i - q][:, ::-1]
x = (out + .8 * wet)[:N]; x *= .5 / np.abs(x).max(); x *= np.clip(np.arange(N) / SR / .5, 0, 1)[:, None] * np.clip((T - np.arange(N) / SR) / 2, 0, 1)[:, None]
with wave.open(str(A / 'bed.wav'), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
print('CHECK bed', round(T, 1), 's,', len(M), 'moods:', ', '.join(m for *_, m in M))
