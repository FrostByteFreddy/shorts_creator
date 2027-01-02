"""Own voices: the checks of a recording, with made-up sound, and the way to the container, with a made-up docker. No microphone, no model."""
import io, json, math, os, random, signal, subprocess, tempfile, time, unittest, wave
from pathlib import Path
from unittest import mock
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import voices
from app.core import StudioError
from pipeline import own_voice
ROOT = Path(__file__).resolve().parent.parent              # not the one of app.core: other tests point that to an empty folder


def clip(seconds=4, loud=.25, noise=.0005, lead=.4, tail=.4, sr=16000):
    r, n, out = random.Random(1), int(sr * (seconds + lead + tail)), bytearray()
    for i in range(n):
        t = i / sr - lead
        v = r.uniform(-noise, noise) + (loud * math.sin(1400 * t) * (.6 + .4 * math.sin(12 * t)) if 0 <= t < seconds else 0)
        out += int(max(-1, min(1, v)) * 32767).to_bytes(2, 'little', signed=True)
    b = io.BytesIO()
    with wave.open(b, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))
    return b.getvalue()


class Voices(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        p = mock.patch.object(voices, 'DIR', Path(t.name)); p.start(); self.addCleanup(p.stop)

    def notes(self, **k): return ' '.join(voices.save_clip(self.id, 'calm-0', clip(**k))['clips']['calm-0']['notes'])

    def test_takes(self):
        with self.assertRaises(StudioError): voices.create('Me', False)
        self.id = voices.create('Mé & Co', True)['id']; self.assertEqual(self.id, 'me-co'); self.assertEqual(voices.create('Me Co', True)['id'], 'me-co-2')
        self.assertEqual(self.notes(), '')
        for word, k in {'Too loud': dict(loud=1.6), 'Very quiet': dict(loud=.01, noise=.0001), 'noise': dict(noise=.06), 'very short': dict(seconds=1.5), 'beginning': dict(lead=0), 'end is cut': dict(tail=0), 'nothing': dict(loud=.0001, noise=.0001)}.items():
            self.assertIn(word, self.notes(**k), word)
        for bad in (b'no sound at all', clip()[:60]):
            with self.assertRaises(StudioError): voices.save_clip(self.id, 'calm-0', bad)
        self.assertEqual(sorted(f.name for f in (voices.DIR / self.id).iterdir()), ['calm-0.wav', 'voice.json'])

    def test_ready_and_gone(self):
        id = voices.create('A', True)['id']; self.assertFalse(voices.one(id)['ready'])
        for i in range(3): v = voices.save_clip(id, f'dry-{i}', clip(4.2))
        self.assertEqual(v['tones'], ['dry']); voices.delete(id); self.assertEqual(voices.every(), [])
        for bad in ('../x', '', 'A', None):
            with self.assertRaises(StudioError): voices.one(bad)
        v = voices.create('B', True)
        with self.assertRaises(StudioError): voices.save_clip(v['id'], '../calm-0', clip())

    def test_broken_files(self):
        id, good = voices.create('A', True)['id'], clip()
        for bad in (b'', good[:45], good[:30], b'RIFF' + bytes(60), good[:20] + b'\x03\x00' + good[22:], good[:22] + b'\x02\x00' + good[24:], good[:24] + bytes(4) + good[28:], clip(61, sr=16000)):
            with self.assertRaises(StudioError): voices.save_clip(id, 'calm-0', bad)
        self.assertEqual(voices.one(id)['clips'], {})
        voices.save_clip(id, 'calm-0', good[:-4001])                       # cut off in the middle of a value: still a recording

    def test_new_take_is_noticed(self):
        """Same length, same notes, other sound: voice.json must change, films look at it."""
        id = voices.create('A', True)['id']; f = voices.DIR / id / 'voice.json'
        voices.save_clip(id, 'calm-0', clip(loud=.25)); a = f.read_bytes(); voices.save_clip(id, 'calm-0', clip(loud=.26)); self.assertNotEqual(a, f.read_bytes())

    def test_damaged_voice(self):
        a, b, c = (voices.create(n, True)['id'] for n in 'ABC'); (voices.DIR / a / 'voice.json').write_text('{oops'); (voices.DIR / b / 'voice.json').write_text('{}')
        self.assertEqual([v['id'] for v in voices.every()], [c])
        voices.delete(a); self.assertEqual(sorted(f.name for f in voices.DIR.iterdir()), [b, c])
        for bad in ('.', '..', '', 'nobody', f'{b}/../{c}'):
            with self.assertRaises(StudioError): voices.delete(bad)
        self.assertEqual(sorted(f.name for f in voices.DIR.iterdir()), [b, c])

    def test_permission(self):
        for no in (False, None, 1, 'true', 'yes'):
            with self.assertRaises(StudioError): voices.create('A', no)
        self.assertFalse(list(voices.DIR.iterdir()))

    def test_not_in_git(self):
        r = subprocess.run(['git', 'check-ignore', 'assets/voices/me/calm-0.wav', 'assets/voices/me/voice.json', 'assets/voices/me/try.wav'], cwd=ROOT, capture_output=True, text=True); self.assertEqual(len(r.stdout.split()), 3)


DOCKER = """#!/usr/bin/env python3
import json, os, sys, time, wave
from pathlib import Path
a, here = sys.argv[1:], Path(__file__).parent; mode = (here / 'mode').read_text()
with open(here / 'log', 'a') as f: f.write(json.dumps(a) + chr(10))
if a[0] == 'rm': sys.exit()
if a[:2] == ['image', 'inspect']:
    if mode == 'ok': sys.exit()
    print({'image': 'Error response from daemon: No such image: x', 'down': 'failed to connect to the docker API at unix:///x; check if the daemon is running', 'denied': 'permission denied while trying to connect to the docker API'}[mode], file=sys.stderr); sys.exit(1)
if mode not in ('ok', 'hang', 'less'): print(mode, file=sys.stderr); sys.exit(125)
if mode == 'hang': (here / 'up').touch(); time.sleep(60)
work = Path(a[a.index('-v') + 1].split(':')[0]); job = json.loads((work / 'job.json').read_text()); (here / 'job').write_text(json.dumps(job))
for r in job['refs']:
    with wave.open(str(work / r['file'])) as w: r['seconds'], r['rate'] = w.getnframes() / w.getframerate(), w.getframerate()
(here / 'job').write_text(json.dumps(job))
for i, l in enumerate(job['lines'][mode == 'less':]):
    with wave.open(str(work / f'{i}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(4800))
    print('said', i + 1, 'of', len(job['lines']), flush=True)
"""


class Container(unittest.TestCase):
    """The real own_voice.py with a docker that only writes down what it was asked."""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.bin, self.tmp, self.out = (Path(t.name) / x for x in ('bin', 'tmp', 'out'))
        for d in (self.bin, self.tmp, self.out, Path(t.name) / 'assets/voices'): d.mkdir(parents=True)
        (self.bin / 'docker').write_text(DOCKER); (self.bin / 'docker').chmod(0o755); self.mode('ok')
        self.env = {'PATH': f'{self.bin}:{os.environ["PATH"]}', 'TMPDIR': str(self.tmp), 'STUDIO_ROOT': t.name}
        for p in (mock.patch.object(voices, 'ROOT', ROOT), mock.patch.object(voices, 'DIR', Path(t.name) / 'assets/voices'), mock.patch.dict(os.environ, self.env), mock.patch.object(tempfile, 'tempdir', str(self.tmp)), mock.patch.object(voices, '_seen', [0, None])): p.start(); self.addCleanup(p.stop)
        self.id = voices.create('Me', True)['id']
        for i in range(8): voices.save_clip(self.id, f'calm-{i}', clip(4.2))

    def mode(self, m): (self.bin / 'mode').write_text(m)
    def calls(self): return [json.loads(l) for l in (self.bin / 'log').read_text().splitlines()]
    def fails(self, text, *lines):
        with self.assertRaises(SystemExit) as e: own_voice.speak(self.id, lines or [('Hello there.', 'calm')], self.out)
        self.assertIn(text, str(e.exception)); self.assertEqual(list(self.tmp.iterdir()), [], 'recordings left in the temporary folder')

    def test_speaks(self):
        with mock.patch('builtins.print'): made = own_voice.speak(self.id, [('One.', 'calm'), ('Two.', 'tense'), ('Three.', 'calm')], self.out)
        self.assertEqual([f.name for f in made], ['0.wav', '1.wav', '2.wav']); self.assertTrue(all(f.stat().st_uid == os.getuid() for f in made)); self.assertEqual(list(self.tmp.iterdir()), [])
        job = json.loads((self.bin / 'job').read_text()); self.assertEqual([l['ref'] for l in job['lines']], [0, 1, 0])
        for r in job['refs']: self.assertLessEqual(r['seconds'], own_voice.LONGEST); self.assertGreater(r['seconds'], 12); self.assertTrue(r['text'].startswith(voices.WORDS['calm-0']))
        a = self.calls()[-1]; self.assertEqual(a[0], 'run')
        for k, v in {'--network': 'none', '--pull': 'never', '--cap-drop': 'ALL', '--security-opt': 'no-new-privileges', '--user': f'{os.getuid()}:{os.getgid()}'}.items(): self.assertEqual(a[a.index(k) + 1], v)
        for k in ('--rm', '--init', '--read-only'): self.assertIn(k, a)
        self.assertIn('exec', a[a.index('--tmpfs') + 1].split(':')[1].split(','))       # without it the model cannot load its compiled helpers
        self.assertEqual(a.count('-v'), 1)

    def test_rates_do_not_mix(self):
        for i in range(2): voices.save_clip(self.id, f'calm-{i}', clip(4.2, sr=24000))
        with mock.patch('builtins.print'): own_voice.speak(self.id, [('One.', 'calm')], self.out)
        r = json.loads((self.bin / 'job').read_text())['refs'][0]; self.assertEqual(r['rate'], 16000); self.assertNotIn(voices.WORDS['calm-0'], r['text']); self.assertIn(voices.WORDS['calm-2'], r['text'])

    def test_clear_messages(self):
        for said, text in {'docker: Error response from daemon: No such image: studio-voice:1': './setup.sh myvoice', 'failed to connect to the docker API at unix:///x': 'not running', 'permission denied while trying to connect to the docker API': 'group "docker"',
                           'CDI device injection failed: unresolvable CDI devices nvidia.com/gpu=all': 'nvidia-ctk', 'torch.OutOfMemoryError: CUDA out of memory.': 'free memory', 'something else': 'something else'}.items():
            self.mode(said); self.fails(text)
        self.mode('less'); self.fails('failed', ('One.', 'calm'), ('Two.', 'calm'))

    def test_stop_and_time(self):
        self.mode('hang')
        with self.assertRaises(SystemExit) as e: own_voice.run(str(self.tmp), 1)
        self.assertIn('too long', str(e.exception)); run, rm = self.calls()[-2:]; self.assertEqual(rm, ['rm', '-f', run[run.index('--name') + 1]])
        (self.bin / 'up').unlink(); p = subprocess.Popen([sys.executable, str(ROOT / 'pipeline/own_voice.py'), self.id, 'calm', 'Hello.', str(self.out / 'x.wav')], env={**os.environ, 'PYTHONPATH': str(ROOT)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 20
        while not (self.bin / 'up').exists() and time.time() < end: time.sleep(.05)
        p.send_signal(signal.SIGTERM); self.assertEqual(p.wait(20), 143); run, rm = self.calls()[-2:]; self.assertEqual(rm, ['rm', '-f', run[run.index('--name') + 1]]); self.assertEqual(list(self.tmp.iterdir()), [])

    def test_page(self):
        for mode, state in {'ok': 'ready', 'image': 'image', 'down': 'docker', 'denied': 'denied'}.items(): self.mode(mode); voices._seen[0] = 0; self.assertEqual(voices.engine(), state)
        with self.assertRaises(StudioError): voices.sample(self.id, 'calm', 'Hello.')
        self.mode('ok'); voices._seen[0] = 0; self.assertEqual(voices.sample(self.id, 'calm', 'Hello.'), 'try.wav'); self.assertTrue((voices.DIR / self.id / 'try.wav').is_file())
        for bad in (('tense', 'Hello.'), ('calm', '  ')):
            with self.assertRaises(StudioError): voices.sample(self.id, *bad)
        self.mode('CUDA out of memory')
        with self.assertRaisesRegex(StudioError, '^The graphics card'): voices.sample(self.id, 'calm', 'Hello.')
        with mock.patch.dict(os.environ, {'PATH': '/nowhere'}): voices._seen[0] = 0; self.assertEqual(voices.engine(), 'missing')


if __name__ == '__main__': unittest.main()
