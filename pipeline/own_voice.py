"""python3 pipeline/own_voice.py VOICE TONE "TEXT" OUT.wav      speaks with a voice recorded on the page (My Voice)
speak(voice, [(text, tone), ...]) -> list of wav files. One container per call: no network, sees only one working folder, ends afterwards, so the graphics card is free again."""
import json, os, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); IMAGE = 'studio-voice:1'
def reference(voice, tone, to):
    """Sentences of one tone, one after the other, up to 30 seconds -> the text in it. An unknown tone falls back to one that is recorded."""
    from app.voices import TONES, WORDS, folder, one
    v = one(voice); tone = tone if tone in v['tones'] else (v['tones'] or [None])[0]
    if not tone: raise SystemExit(f'error: the voice "{voice}" has no finished recordings yet. On the page: Window, My Voice')
    keys = [k for k in (f'{tone}-{i}' for i in range(20)) if k in v['clips'] and not v['clips'][k]['notes']]; text, parts, sr, total = [], [], 0, 0
    for k in keys:
        with wave.open(str(folder(voice) / f'{k}.wav')) as w:
            if sr and w.getframerate() != sr: continue
            sr = w.getframerate(); b = w.readframes(w.getnframes()); total += len(b) / 2 / sr
        parts.append(b); text.append(WORDS[k])
        if total > 30: break
    with wave.open(str(to), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b''.join(parts))
    return ' '.join(text)
def container(work):
    gpu = ['--device', 'nvidia.com/gpu=all'] if shutil.which('nvidia-smi') else []
    return ['docker', 'run', '--rm', '--network', 'none', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', *gpu, '--user', f'{os.getuid()}:{os.getgid()}', '-v', f'{work}:/work', IMAGE]
def speak(voice, lines, out):
    """lines = [(text, tone)], out = folder for 0.wav, 1.wav ..."""
    with tempfile.TemporaryDirectory(prefix='studio_voice_') as tmp:
        refs = {t: reference(voice, t, Path(tmp) / f'ref_{i}.wav') for i, t in enumerate(dict.fromkeys(t for _, t in lines))}; num = {t: i for i, t in enumerate(refs)}
        json.dump(dict(refs=[dict(file=f'ref_{num[t]}.wav', text=x) for t, x in refs.items()], lines=[dict(text=x, ref=num[t]) for x, t in lines]), open(Path(tmp) / 'job.json', 'w'))
        r = subprocess.run(container(tmp), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        made = [Path(tmp) / f'{i}.wav' for i in range(len(lines))]
        if r.returncode or not all(f.exists() for f in made): raise SystemExit('error: the voice container failed: ' + ' '.join(r.stdout.strip().splitlines()[-3:])[-600:])
        return [Path(shutil.copy(f, Path(out) / f.name)) for f in made]
if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t: shutil.copy(speak(sys.argv[1], [(sys.argv[3], sys.argv[2])], t)[0], sys.argv[4])
