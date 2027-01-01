"""The narrator's mouth follows the voice: loud where somebody speaks, shut in silence, one number per picture"""
import array, ast, math, tempfile, unittest, wave
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def loudness():      # the file reads sys.argv when it is loaded, so only the function is taken
    tree = ast.parse((ROOT / 'pipeline/three_frames.py').read_text(encoding='utf-8')); f = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'loudness')
    box = dict(wave=wave, array=array); exec(compile(ast.Module([f], []), 'loudness', 'exec'), box); return box['loudness']


class Teller(unittest.TestCase):
    def sound(self, parts, rate=24000):
        x = array.array('h', [int(a * math.sin(i * .2)) for long, a in parts for i in range(int(long * rate))]); f = tempfile.NamedTemporaryFile(suffix='.wav'); self.addCleanup(f.close)
        with wave.open(f.name, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(x.tobytes())
        return f.name

    def test_open_when_speaking_shut_when_silent(self):
        v = loudness()(self.sound([(1, 0), (1, 12000), (1, 0)]), 30)
        self.assertAlmostEqual(len(v), 91, delta=1); self.assertLess(max(v[:29]), .05); self.assertGreater(min(v[32:58]), .9); self.assertLess(max(v[63:]), .05)

    def test_silence_only(self):
        self.assertEqual(max(loudness()(self.sound([(1, 0)]), 30)), 0)


if __name__ == '__main__': unittest.main()
