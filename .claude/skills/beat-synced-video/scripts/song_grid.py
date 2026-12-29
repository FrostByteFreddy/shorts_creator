"""Measure a song so cuts can be placed on real hits (numpy + ffmpeg only).
  song_grid.py SONG                                   tempo candidates + loudness every 2 s (find the drop)
  song_grid.py SONG --bpm 155 --start 86.681 --beats 52 [--fps 30]   which drum hits on which beat, how late, which frame"""
import argparse, subprocess, numpy as np
p = argparse.ArgumentParser(); p.add_argument('song'); p.add_argument('--bpm', type=float); p.add_argument('--start', type=float, default=0.); p.add_argument('--beats', type=int, default=52); p.add_argument('--fps', type=float, default=30.); a = p.parse_args()
def load(sr, extra=()):
    r = subprocess.run(['ffmpeg', '-v', 'error', *extra, '-i', a.song, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode or not r.stdout: raise SystemExit('ffmpeg could not read the song: ' + r.stderr.decode()[-300:])
    return np.frombuffer(r.stdout, 'f4')
if not a.bpm:
    sr, H, N = 22050, 256, 1024; x = load(sr); fr = sr / H; w = np.hanning(N).astype('f4'); n = (len(x) - N) // H
    S = np.concatenate([np.abs(np.fft.rfft(np.stack([x[i * H:i * H + N] * w for i in range(k, min(k + 4000, n))]), axis=1)).astype('f4') for k in range(0, n, 4000)]); f = np.fft.rfftfreq(N, 1 / sr)
    on = np.maximum(np.diff(np.log1p(20 * S), axis=0), 0).sum(1); on = np.convolve(np.maximum(on - np.convolve(on, np.ones(43) / 43, 'same'), 0), [.25, .5, 1, .5, .25], 'same')
    def score(b):
        q = 60 / b * fr; k = np.arange(int(len(on) / q) - 1); v = [on[np.round(o + k * q).astype(int)].mean() for o in np.arange(0, q, 1.)]; j = int(np.argmax(v)); return v[j] / on.mean(), j / fr
    out = []
    for s, o, b in sorted(((*score(b), b) for b in np.arange(60, 200, .05)), reverse=True):
        if all(abs(b - q[2]) > 1 for q in out): out.append((s, o, b))
        if len(out) == 6: break
    print('tempo candidates (half/double tempo are both normal, pick the one the hi-hats follow):')
    for s, o, b in out: print(f'  {b:7.2f} BPM   score {s:4.2f}   first beat at {o:.3f} s')
    db = lambda q: 10 * np.log10(q.sum(1).mean() + 1e-9); P = S ** 2; print('\n  sec    sub    mid   high   (dB; the drop is where sub jumps up)')
    for s in range(0, int(len(x) / sr), 2):
        q = P[int(s * fr):int((s + 2) * fr)]
        if len(q): print(f'{s:5d} {db(q[:, (f > 30) & (f < 130)]):6.1f} {db(q[:, (f > 300) & (f < 3000)]):6.1f} {db(q[:, f > 5000]):6.1f}')
else:
    sr, B = 44100, 60 / a.bpm; pre = min(.2, a.start); x = load(sr, ['-ss', str(a.start - pre), '-t', str(a.beats * B + .4)])
    def env(lo, hi, ms):
        F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); F[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(F, len(x)) ** 2; k = int(sr * ms / 1000); c = np.cumsum(np.r_[np.zeros(k), y]); return np.sqrt(np.maximum(c[k:] - c[:-k], 0) / k)
    E = {'kick': env(30, 120, 14), 'snare': env(1800, 7000, 3), 'tick': env(6000, 14000, 3)}; top = {n: np.percentile(e, 98) for n, e in E.items()}; late = []
    print(f'beat = {B:.4f} s = {B * a.fps:.2f} frames\nbeat   time    frame  hits (ms after the grid, loudness vs loudest)')
    for b in range(a.beats):
        t0 = pre + b * B; hits = []
        for n, e in E.items():
            i0 = int(max(0, t0 - .03) * sr); s = e[i0:int((t0 + .10) * sr)]
            if len(s) < sr * .1: continue
            base = np.median(s[:int(.022 * sr)]) + 1e-6; pk = s.max()
            if pk > 2 * base and pk > .15 * top[n]:
                ms = (i0 / sr + int(np.argmax(s > base + .3 * (pk - base))) / sr - t0) * 1000; hits.append(f'{n} {ms:+.0f}ms {min(pk / top[n], 9.9):.1f}'); late.append(ms)
        print(f'{b:3d} {b * B:7.3f}s  f{1 + round(b * B * a.fps):4d}  ' + ('   '.join(hits) or '-- nothing: do NOT cut here'))
    if late: print(f'\nhits sit {np.median(late):+.0f} ms from the grid (median). Add that to beat times before rounding to frames; if it is over 25 ms, fix --start instead.')
