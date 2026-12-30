"""python3 pipeline/mix.py VIDEO   made-to-fit sound effects from audio/events.json + ducked music + voice, -14 LUFS -> audio/mix.wav"""
import sys, os, json, subprocess, wave, numpy as np
D = sys.argv[1]; A = f'{D}/audio'; SR = 48000; E = json.load(open(f'{A}/events.json')); S = json.load(open(f'{D}/script.json')); T = json.load(open(f'{A}/timing.json'))['total']; n = int(T * SR); rng = np.random.default_rng(3); t = np.arange(n) / SR
def ff(*a): subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)
def band(x, lo, hi, _seen={}):                                            # the long noise is filtered the same way again and again: keep it
    if x is noise:
        if (lo, hi) not in _seen: _seen[lo, hi] = _band(x, lo, hi)
        return _seen[lo, hi]
    return _band(x, lo, hi)
def _band(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); F *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); return np.fft.irfft(F, len(x))
norm = lambda x: x / (abs(x).max() + 1e-9)
def env(a, b, i=.4, o=.5): return np.clip((t - a) / i, 0, 1) * np.clip((b - t) / o, 0, 1)
fx = np.zeros(n); noise = rng.standard_normal(n)
def hyd(a, b, up=True, g=.16):                                             # oil rushing plus a pump whine that rises or falls
    global fx; k = env(a, b, .12, .25); p = np.clip((t - a) / (b - a), 0, 1); f = 150 + 90 * (p if up else 1 - p); fx += g * k * (norm(band(noise, 700, 3800)) * .55 + .28 * np.sin(2 * np.pi * np.cumsum(f) / SR) + .12 * np.sin(4 * np.pi * np.cumsum(f) / SR))
def hit(a, g=.7, f0=95, ring=()):                                          # heavy steel on rock
    global fx; i = int(a * SR); m = min(n - i, int(1.3 * SR)); q = np.arange(m) / SR; x = np.sin(2 * np.pi * (f0 * q - 45 * q * q * (q < .5) - 11.25 * (q >= .5))) * np.exp(-q * 6) + .5 * norm(band(rng.standard_normal(m), 80, 1500)) * np.exp(-q * 22) + sum(.12 * np.sin(2 * np.pi * h * q) * np.exp(-q * 9) for h in ring); fx[i:i + m] += g * x
def psh(a, g=.2): 
    global fx; k = np.exp(-np.clip(t - a, 0, None) * 5) * (t >= a) * np.clip((t - a) / .01, 0, 1); fx += g * k * norm(band(noise, 1500, 9000))
def clink(a, g=.18):
    global fx; i = int(a * SR); m = min(n - i, SR // 2); q = np.arange(m) / SR; fx[i:i + m] += g * sum(np.sin(2 * np.pi * h * q) * np.exp(-q * d) for h, d in ((1730, 30), (2890, 38), (4410, 55))) / 2
def motor(a, b, g=.09, f=95): 
    global fx; k = env(a, b, .25, .3); fx += g * k * (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.02 * t) + .5 * norm(band(noise, 200, 1400)))
def wind(a, b, g=.2):
    global fx; fx += g * env(a, b, .8, .8) * norm(band(noise, 180, 900)) * (1 + .5 * np.sin(2 * np.pi * .6 * t))
F = dict(hyd=hyd, hit=hit, psh=psh, clink=clink, motor=motor, wind=wind)
for k, *a in E['sound']: F[k](*a)
for c in E['shots'][1:]: k = np.exp(-((t - c) / .11) ** 2); fx += .035 * k * norm(band(noise, 500, 5000))
FX, RAW, VO = f'{A}/.fx.wav', f'{A}/.raw.wav', f'{A}/voice.wav'; MU = S.get('music'); voice = os.environ.get('REEL_VOICE', '1') == '1' and os.path.exists(VO)
with wave.open(FX, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((fx / max(1, abs(fx).max() / .95) * 32767).astype('<i2').tobytes())
fmt = 'aformat=sample_rates=48000:channel_layouts=stereo'
mus = f'[1:a]{fmt},atrim=0:{T},volume=' + ('0.42' if voice else '0.8') + f',afade=t=in:d=0.4,afade=t=out:st={max(0, T - 2)}:d=2[m]'; src = ['-i', VO] if voice else ['-f', 'lavfi', '-i', f'anullsrc=r={SR}:cl=stereo']; src += ['-stream_loop', '-1', '-i', MU] if MU else ['-f', 'lavfi', '-i', f'anullsrc=r={SR}:cl=stereo']
if voice: g = f'[0:a]{fmt},highpass=f=70,acompressor=threshold=0.12:ratio=3:attack=8:release=120:makeup=1.6,apad,atrim=0:{T},asplit=3[v][k1][k2];{mus};[m][k1]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[md];[2:a]{fmt},volume=0.55[f];[f][k2]sidechaincompress=threshold=0.05:ratio=2.5:attack=15:release=250[fd];[v][md][fd]amix=inputs=3:normalize=0:duration=longest,atrim=0:{T}[o]'
else: g = f'{mus};[2:a]{fmt},volume=0.55[f];[m][f]amix=inputs=2:normalize=0:duration=longest,atrim=0:{T}[o]'
ff(*src, '-i', FX, '-filter_complex', g, '-map', '[o]', RAW)
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', RAW, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; s = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
quiet = 'inf' in s['input_i']                                                # nothing to hear at all: loudness cannot be measured
ff('-i', RAW, *([] if quiet else ['-af', f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={s['input_i']}:measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}:measured_thresh={s['input_thresh']}:offset={s['target_offset']}:linear=true,aresample=48000"]), f'{A}/mix.wav'); [os.remove(p) for p in (FX, RAW)]
print('MIX', T, s['input_i'])
