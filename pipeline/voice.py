"""tools/voice/bin/python pipeline/voice.py VIDEO   Kokoro voice-over from script.json (local, Apache 2.0) -> audio/voice.wav, audio/timing.json"""
import sys, json, os, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
D = sys.argv[1]; S = json.load(open(f'{D}/script.json')); V = S['voice']; SP = S['speed']; K = 'tools/kokoro'; A = f'{D}/audio'; os.makedirs(A, exist_ok=True); LINES = [(l[0], l[1], 0, 0) for l in S['lines']]
v = np.fromfile(f'{K}/voices/{V}.bin', 'f4').reshape(-1, 1, 256); np.savez(f'{A}/.voices.npz', **{V: v}); k = Kokoro(f'{K}/onnx/model.onnx', f'{A}/.voices.npz'); os.remove(f'{A}/.voices.npz'); out = []; T = []; t = .25; sr = 24000; out.append(np.zeros(int(t * sr), 'f4'))
for text, pause, a, b in LINES:
    w, sr = k.create(text, voice=V, speed=SP, lang='en-gb' if V[0] == 'b' else 'en-us'); w = np.asarray(w, 'f4').ravel(); on = np.flatnonzero(abs(w) > .01); w = w[max(0, on[0] - 600):on[-1] + 1500]; d = len(w) / sr; T.append(dict(text=text, start=round(t, 3), end=round(t + d, 3))); out += [w, np.zeros(int(pause * sr), 'f4')]; t += d + int(pause * sr) / sr
w = np.concatenate(out); sf.write(f'{A}/voice.wav', w / abs(w).max() * .9, sr); json.dump(dict(total=round(t, 3), lines=T), open(f'{A}/timing.json', 'w'), indent=1); print(V, 'seconds', round(t, 1)); [print(x['start'], x['end'], x['text'][:50]) for x in T]
