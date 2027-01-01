"""Flat pictures (kit/flat.js), storyboard from real pictures, the studio's own music. A scene of a few seconds, small."""
import base64, json, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
import io, os
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'kit'))

# two sheets .03 apart, seen from far away: the pale rim behind must never come through (pale hole in the lake film)
SCENE = """import { sheet, view, rect } from '/files/flat.js'
export default ({ cut }) => { sheet('a', rect(-200, -200, 200, 200), '#803020', null, 5, { rim: '#ffffff', edge: 0, feel: 'none' })
  return { shots: { near: view(t => [0, 0, 40 + 10 * t]), far: view(t => [0, 0, 120 + 9 * t]) }, sound: [], draw(t) {} } }"""


def folder(tmp):
    d = Path(tmp) / 'v'; (d / 'audio').mkdir(parents=True); (d / 'scene.js').write_text(SCENE)
    (d / 'script.json').write_text(json.dumps({'lines': [['', 4, {'shots': [{'name': 'near'}]}], ['', 4, {'shots': [{'name': 'far'}]}]], 'bed': {'key': 'D', 'first': 'calm', 'moods': {'far': 'none'}}}))
    (d / 'audio/timing.json').write_text(json.dumps({'total': 8, 'lines': []}))
    (d / 'audio/shots.json').write_text(json.dumps([{'name': 'near', 'start': 0, 'end': 4}, {'name': 'far', 'start': 4, 'end': 8}]))
    return d


class Flat(unittest.TestCase):
    def test_storyboard_from_scene_and_layers_stay_apart(self):
        from PIL import Image
        from draw import from_scene
        if not (ROOT / 'tools/three').exists(): self.skipTest('three.js is not installed')
        old = {k: os.environ.get(k) for k in ('REEL_SIZE', 'REEL_FPS')}; os.environ.update(REEL_SIZE='320x180', REEL_FPS='30')
        try:
            with tempfile.TemporaryDirectory() as tmp:
                for at in (.1, {'far': .9, '*': .5}):
                    P = from_scene(folder(tmp + f'/{at if isinstance(at, float) else "d"}'), at, 320); self.assertEqual(list(P), ['near', 'far'])
                    for name, svg in P.items():
                        a = np.asarray(Image.open(io.BytesIO(base64.b64decode(svg.split('base64,')[1].split('"')[0]))).convert('RGB')).astype(int)
                        self.assertLess(a[..., 2].max(), 120, f'the rim shows through in {name}')
        finally:
            for k, v in old.items(): os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)

    def test_bed(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = folder(tmp); subprocess.run([sys.executable, str(ROOT / 'pipeline/bed.py'), str(d)], check=True, capture_output=True)
            with wave.open(str(d / 'audio/bed.wav')) as w: n, r, x = w.getnframes(), w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2) / 32768
            self.assertAlmostEqual(n / r, 8, delta=.05); loud = lambda a, b: float(np.sqrt((x[int(a * r):int(b * r)] ** 2).mean()))
            self.assertGreater(loud(1.5, 3.5), .002); self.assertLess(loud(7, 8), .35 * loud(1.5, 3.5), 'mood none has to go quiet')


if __name__ == '__main__':
    unittest.main()
