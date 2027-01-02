"""tools/voice/bin/python pipeline/speak.py SCENE_DIR      like voice.py, for lines with silent moments and a pace of their own -> audio/voice.wav, audio/timing.json
python3 pipeline/speak.py SCENE_DIR --silent             without a voice: only the times
Spoken lines are kept in .studio/said, so only new sentences are spoken again."""
import hashlib, json, os, re, sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from shots import guess, more
TENS, ONES = 'twenty thirty forty fifty sixty seventy eighty ninety'.split(), 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
def two(n): return ONES[n] if n < 20 else TENS[n // 10 - 2] + (' ' + ONES[n % 10] if n % 10 else '')
def spoken(text, say={}):
    """What the voice reads. Years: 1990 = nineteen ninety (the voice itself says nineteen hundred ninety). "say" in script.json: {"written": "as it sounds"}"""
    for a, b in (say or {}).items(): text = text.replace(a, b)
    return re.sub(r'\b(1[1-9])(\d\d)\b(?![.,]\d)', lambda m: two(int(m[1])) + ' ' + ('hundred' if m[2] == '00' else ('oh ' if m[2][0] == '0' else '') + two(int(m[2]))), text)
D = Path(sys.argv[1]); S = json.loads((D / 'script.json').read_text(encoding='utf-8')); A = D / 'audio'; A.mkdir(exist_ok=True); SR = 24000
if '--silent' in sys.argv: T = guess(S['lines']); T['lines'] = [{**l, 'start': round(l['start'], 3), 'end': round(l['end'], 3)} for l in T['lines']]
else:
    import numpy as np
    keep = D / '.studio/said'; keep.mkdir(parents=True, exist_ok=True); voice, engine, used = S['voice'], None, set()
    def say(text, speed, tone=None):
        global engine
        f = keep / (hashlib.sha256(json.dumps([text, voice, speed, 'whole']).encode()).hexdigest()[:24] + '.npy'); used.add(f.name)
        if f.exists(): return np.load(f)
        if not engine:
            from kokoro_onnx import Kokoro
            K = 'tools/kokoro'; v = np.fromfile(f'{K}/voices/{voice}.bin', 'f4').reshape(-1, 1, 256); np.savez(A / '.voices.npz', **{voice: v}); engine = Kokoro(f'{K}/onnx/model.onnx', str(A / '.voices.npz')); (A / '.voices.npz').unlink()
        w, sr = engine.create(text, voice=voice, speed=speed, lang='en-gb' if voice[0] == 'b' else 'en-us'); w = np.asarray(w, 'f4').ravel(); on = np.flatnonzero(abs(w) > .002)
        if sr != SR or not len(on): raise SystemExit(f'error: the voice said nothing for "{text[:60]}"')
        w = w[max(0, on[0] - 600):on[-1] + 1500]; n = min(480, len(w)); w[-n:] *= np.linspace(1, 0, n); np.save(f, w); return w
    if str(voice).startswith('own:'):                                       # a voice recorded on the page: all new lines at once, because the container takes a while to start
        import shutil, subprocess, tempfile; from own_voice import speak
        mine = Path('assets/voices') / voice[4:] / 'voice.json'
        if not mine.is_file(): raise SystemExit('error: The voice of this video was deleted. Choose another one in its settings, or record it again: Edit, My Voice')
        seed = hashlib.sha256(mine.read_bytes()).hexdigest(); kokoro = say; ready = {}
        file = lambda text, tone: keep / (hashlib.sha256(json.dumps([text, voice, tone, seed]).encode()).hexdigest()[:24] + '.npy')
        want = list(dict.fromkeys((spoken(l[0], S.get('say')), more(l).get('tone') or 'calm') for l in S['lines'] if l[0].strip())); new = [x for x in want if not file(*x).exists()]
        with tempfile.TemporaryDirectory() as tmp:
            for x, f in zip(new, speak(voice[4:], new, tmp) if new else []):
                raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; w = np.frombuffer(raw, 'f4').copy(); on = np.flatnonzero(abs(w) > .01)
                if not len(on): raise SystemExit(f'error: the voice said nothing for "{x[0][:60]}"')
                w = w[max(0, on[0] - 600):on[-1] + 2400]; w *= .12 / max(1e-4, float(np.sqrt(np.mean(w[abs(w) > .01] ** 2)))); n = min(480, len(w)); w[-n:] *= np.linspace(1, 0, n); np.save(file(*x), w)
        used |= {file(*x).name for x in want}
        def say(text, speed, tone):
            w = np.load(file(text, tone))
            if abs(speed - 1) < .011: return w
            return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={min(2, max(.5, speed))}', '-f', 'f32le', '-'], input=w.astype('f4').tobytes(), capture_output=True, check=True).stdout, 'f4').copy()
    t, out, L = .25, [np.zeros(int(.25 * SR), 'f4')], []
    for l in S['lines']:
        w = say(spoken(l[0], S.get('say')), round(S.get('speed', 1) * more(l).get('pace', 1), 3), more(l).get('tone') or 'calm') if l[0].strip() else np.zeros(0, 'f4'); gap = np.zeros(int(l[1] * SR), 'f4'); d = len(w) / SR; L.append(dict(text=l[0], start=round(t, 3), end=round(t + d, 3))); out += [w, gap]; t += d + len(gap) / SR
    w = np.concatenate(out); T = dict(total=t, lines=L); w = w / max(abs(w).max(), 1e-6) * .9 if any(l['text'].strip() for l in L) else w
    with wave.open(str(A / 'voice.wav'), 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((w * 32767).astype('<i2').tobytes())
    for f in keep.iterdir():
        if f.name not in used: f.unlink()
T['total'] = round(T['total'], 3); (A / 'timing.json').write_text(json.dumps(T, indent=1)); print('CHECK voice', len(T['lines']), 'lines', round(T['total'], 1), 's')
