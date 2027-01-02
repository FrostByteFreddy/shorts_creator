"""python3 pipeline/own_voice.py VOICE TONE "TEXT" OUT.wav      speaks with a voice recorded on the page (My Voice)
speak(voice, [(text, tone), ...]) -> list of wav files. One container per call: no network, sees only one working folder, ends afterwards, so the graphics card is free again."""
import json, os, shutil, signal, subprocess, sys, tempfile, threading, uuid, wave
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); IMAGE = 'studio-voice:1'
LONGEST = 25                                              # seconds of recording the model hears. Above 30 it tends to never stop talking
def reference(voice, tone, to):
    """Sentences of one tone, one after the other, up to LONGEST seconds -> the text in it. An unknown tone falls back to one that is recorded."""
    from app.voices import TONES, WORDS, folder, one
    v = one(voice); tone = tone if tone in v['tones'] else (v['tones'] or [None])[0]
    if not tone: raise SystemExit(f'error: the voice "{voice}" has no finished recordings yet. On the page: Edit, My Voice')
    rates = {}                                            # another microphone can have another sampling rate, those do not fit together: take the one with more sound
    for k in (f'{tone}-{i}' for i in range(20)):
        if k not in v['clips'] or v['clips'][k]['notes']: continue
        with wave.open(str(folder(voice) / f'{k}.wav')) as w: sr = w.getframerate(); b = w.readframes(w.getnframes())
        rates.setdefault(sr, []).append((WORDS[k], b, len(b) / 2 / sr))
    sr, clips = max(rates.items(), key=lambda x: sum(c[2] for c in x[1])); use, total = [], 0
    for c in clips:
        if use and total + c[2] > LONGEST: break
        use.append(c); total += c[2]
    with wave.open(str(to), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b''.join(c[1] for c in use))
    return ' '.join(c[0] for c in use)
def container(work, name):
    gpu = ['--device', 'nvidia.com/gpu=all', '-e', 'STUDIO_GPU=1'] if shutil.which('nvidia-smi') else []
    # --pull never: without the image Docker would look for this name on the internet and start whatever it finds there
    # exec in /tmp: the model compiles small helpers for the graphics card there and loads them
    return ['docker', 'run', '--rm', '--init', '--pull', 'never', '--name', name, '--network', 'none', '--read-only', '--tmpfs', '/tmp:rw,exec,nosuid,nodev', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', *gpu, '--user', f'{os.getuid()}:{os.getgid()}', '-v', f'{work}:/work', IMAGE]
def reason(said):
    """What the user can do about it, from what Docker or the container said."""
    low = said.lower()
    for words, text in ((('no such image', 'unable to find image'), 'The voice model is not installed yet. In the terminal: ./setup.sh myvoice'),
                        (('docker.sock: connect: permission denied', 'permission denied while trying to connect'), 'You have no right to use Docker. Your user must be in the group "docker".'),
                        (('cannot connect to the docker daemon', 'failed to connect to the docker api'), 'Docker is not running.'),
                        (('cdi device', 'cdi.k8s.io', 'could not select device', 'no graphics card in the container'), 'Docker does not reach the graphics card. It needs the nvidia-container-toolkit, then: sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml'),
                        (('out of memory',), 'The graphics card has not enough free memory. Close other programs that use it, then try again.')):
        if any(w in low for w in words): return text
    return 'The voice container failed: ' + ' '.join(said.strip().splitlines()[-3:])[-600:]
def run(work, limit):
    """Starts the container and waits for it. Whatever happens, also Stop or too much time: afterwards it is gone. -> exit code, what it said"""
    name, said, late, code = f'studio-voice-{uuid.uuid4().hex[:12]}', [], [], None
    def gone():
        try: subprocess.run(['docker', 'rm', '-f', name], stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired): pass
    try: p = subprocess.Popen(container(work, name), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    except FileNotFoundError: raise SystemExit('error: Docker is not installed. The voice needs it.')
    clock = threading.Timer(limit, lambda: (late.append(1), gone(), p.terminate())); clock.daemon = True; clock.start()
    try:
        for l in p.stdout:
            said.append(l)
            if l.startswith('said '): print(l, end='', flush=True)
        code = p.wait()
    finally:
        clock.cancel()
        if code is None: gone(); p.kill(); p.wait()
        p.stdout.close()
    if late: raise SystemExit('error: The voice took too long and was stopped.')
    return code, ''.join(said)
def speak(voice, lines, out):
    """lines = [(text, tone)], out = folder for 0.wav, 1.wav ..."""
    main = threading.current_thread() is threading.main_thread()
    before = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143)) if main else None          # Stop in the studio: leave through "finally", so neither container nor recordings stay behind
    try:
        with tempfile.TemporaryDirectory(prefix='studio_voice_') as tmp:
            refs = {t: reference(voice, t, Path(tmp) / f'ref_{i}.wav') for i, t in enumerate(dict.fromkeys(t for _, t in lines))}; num = {t: i for i, t in enumerate(refs)}
            (Path(tmp) / 'job.json').write_text(json.dumps(dict(refs=[dict(file=f'ref_{num[t]}.wav', text=x) for t, x in refs.items()], lines=[dict(text=x, ref=num[t]) for x, t in lines])), encoding='utf-8')
            code, said = run(tmp, 900 + 240 * len(lines)); made = [Path(tmp) / f'{i}.wav' for i in range(len(lines))]
            if code or not all(f.exists() for f in made): raise SystemExit('error: ' + reason(said))
            return [Path(shutil.copy(f, Path(out) / f.name)) for f in made]
    finally:
        if main: signal.signal(signal.SIGTERM, before)
if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t: shutil.copy(speak(sys.argv[1], [(sys.argv[3], sys.argv[2])], t)[0], sys.argv[4])
