"""Own voices: the checks of a recording, with made-up sound. No microphone, no model."""
import io, math, random, tempfile, unittest, wave
from pathlib import Path
from unittest import mock
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import voices
from app.core import StudioError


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


if __name__ == '__main__': unittest.main()
