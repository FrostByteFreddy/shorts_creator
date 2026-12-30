"""python3 pipeline/narration.py FILM SCENE...      the voices of all scenes, one after the other and equally loud -> FILM/audio/voice.wav, FILM/audio/timing.json (lines and scenes with their times in the film)"""
import sys, os, json, wave, numpy as np
D, *IDS = sys.argv[1:]; os.makedirs(f'{D}/audio', exist_ok=True); parts = []; lines = []; scenes = []; t = 0.; SR = 24000
for i in IDS:
    s = f'{D}/scenes/{i}'; T = json.load(open(f'{s}/audio/timing.json')); n = round(T['total'] * SR); x = np.zeros(n, 'f4')
    if os.path.exists(f'{s}/audio/voice.wav'):
        with wave.open(f'{s}/audio/voice.wav') as w:
            if (w.getframerate(), w.getsampwidth(), w.getnchannels()) != (SR, 2, 1): raise SystemExit(f'{i}: the voice must be {SR} Hz, 16 bit, mono')
            v = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype('f4')[:n] / 32768
        x[:len(v)] = v
    loud = x[abs(x) > .02]; parts.append((x, float(np.sqrt((loud ** 2).mean())) if len(loud) else 0))
    lines += [{**l, 'start': round(l['start'] + t, 3), 'end': round(l['end'] + t, 3), 'scene': i} for l in T['lines']]; scenes.append(dict(id=i, start=round(t, 3), end=round(t + n / SR, 3))); t += n / SR
mid = np.median([r for _, r in parts if r] or [1]); out = np.concatenate([x * (mid / r if r else 1) for x, r in parts]); out *= .9 / max(.9, abs(out).max())
with wave.open(f'{D}/audio/voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes())
json.dump(dict(total=round(t, 3), lines=lines, scenes=scenes), open(f'{D}/audio/timing.json', 'w'), indent=1); print(f'CHECK narration {len(IDS)} scenes, {len(lines)} lines, {int(t // 60)} min {t % 60:.0f} s')
