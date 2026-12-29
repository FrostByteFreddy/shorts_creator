"""beat_check.py VIDEO --bpm 155 --cuts 59,106,141 [--stops 12]
Independent test on the FINISHED video: finds picture changes from pixels and drum hits from sound, prints the gap.
Video must start on beat 0. --stops: beats where the sound drops out instead of hitting."""
import argparse, subprocess, sys, numpy as np
p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('--bpm', type=float, required=True); p.add_argument('--cuts', required=True); p.add_argument('--stops', default=''); a = p.parse_args()
W, H, sr, B = 90, 160, 44100, 60 / a.bpm; stops = [int(s) for s in a.stops.split(',') if s]
n, d = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout.strip().strip(',').split('/'); fps = int(n) / int(d)
run = lambda q: subprocess.run(['ffmpeg', '-v', 'error', '-i', a.video] + q + ['-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
im = np.frombuffer(run(['-an', '-vf', f'scale={W}:{H},format=gray', '-f', 'rawvideo']), 'u1').reshape(-1, H, W).astype('f4'); x = np.frombuffer(run(['-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le']), 'f4')
if not len(x): sys.exit('no sound in this video')
d = np.r_[0, np.abs(np.diff(im, axis=0)).mean((1, 2))]; r = np.array([d[i] / (np.median(np.r_[d[max(1, i - 4):i], d[i + 1:i + 5]]) + 1.) if i else 0 for i in range(len(d))])
def env(lo, hi, ms):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); F[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(F, len(x)) ** 2; k = int(sr * ms / 1000); c = np.cumsum(np.r_[np.zeros(k), y]); return np.sqrt(np.maximum(c[k:] - c[:-k], 0) / k)
E = {n: env(*q)[::44] for n, q in {'kick': (30, 120, 14), 'snare': (1800, 7000, 3), 'tick': (6000, 14000, 3)}.items()}; dt = 44 / sr   # about 1 ms steps
def hits(e, share):                                                     # real onsets only: sharp rise AND loud compared with the whole clip
    top, out = np.percentile(e, 98), []; c = np.cumsum(np.r_[0, e]); before = lambda i: (c[i] - c[i - 20]) / 20
    i = 20
    while i < len(e) - 40:
        pk = e[i:i + 40].max(); b = before(i)
        if e[i + 8] > 2 * b and pk > share * top:
            out.append((i + int(np.argmax(e[i:i + 40] > b + .3 * (pk - b)))) * dt); i += 60
        else: i += 1
    return np.array(out)
HIT = {'kick': hits(E['kick'], .4), 'snare': hits(E['snare'], .15), 'tick': hits(E['tick'], .15)}; worst, limit = 0, 1000 / fps
for F in map(int, a.cuts.split(',')):
    lo = max(1, F - 8); q = lo + int(np.argmax(r[lo:F + 7])); tv = q / fps; b = round(tv / B)
    if b in stops:
        e = E['tick']; k = int(tv / dt); base = np.median(e[max(0, k - 150):k - 50]); w = e[k - 100:k + 200] < .5 * base; t, n = ((k - 100 + int(np.argmax(w))) * dt if w.any() else 1e9), 'sound stops'
    else: t, n = min(((h[np.argmin(abs(h - tv))], n) for n, h in HIT.items() if len(h)), key=lambda z: abs(z[0] - tv), default=(1e9, 'no hit'))
    gap = (tv - t) * 1000; worst = max(worst, abs(gap)); print(f'cut f{F:4d} | picture changes f{q + 1:4d} = {tv:6.3f}s | {n:11s} near beat {b:2d} at {t:6.3f}s | gap {gap:+5.0f} ms = {gap / limit:+.1f} frames' + ('   <-- OFF' if abs(gap) > limit else ''))
print(f'worst gap {worst:.0f} ms, one frame = {limit:.0f} ms ->', 'OK' if worst <= limit else 'OFF BEAT'); sys.exit(0 if worst <= limit else 1)
