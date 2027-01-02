"""Blind comparison and test viewer: reading the answers and counting, without agy and codex."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import compare, viewer


def said(**k):
    return compare.answers('\n'.join(f'{q.upper()} | {k.get(q, 0)} | proof 0:10 | 1:00' for q in compare.ASK))


class Compare(unittest.TestCase):
    def test_wins_only_in_both_orders(self):
        v = compare.verdict(said(whole=2, alive=1, clear=2), said(whole=1, alive=2, clear=2))      # the old film is 1 first, then 2
        self.assertEqual((v['whole'], v['alive']), ('new', 'old'))
        self.assertEqual(v['clear'], 'same')                                                       # twice "film 2" is a habit, not a win
        self.assertEqual(v['sound'], 'same')

    def test_one_order_alone_is_no_win(self):
        self.assertEqual(compare.verdict(said(whole=2), said())['whole'], 'same')

    def test_copies_of_one_film_differ(self):
        import shutil, subprocess, tempfile
        if not shutil.which('ffmpeg'): self.skipTest('no ffmpeg')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=d=1:s=320x180', '-f', 'lavfi', '-i', 'sine=d=1', str(t / 'a.mp4')], check=True)
            compare.copy(t / 'a.mp4', t / '1.mp4', 22); compare.copy(t / 'a.mp4', t / '2.mp4', 23)
            self.assertNotEqual((t / '1.mp4').read_bytes(), (t / '2.mp4').read_bytes())

    def test_only_what_changed(self):
        a, w = bytes(1296), bytes([90]) * 1296; film = [a] * 200
        self.assertEqual(compare.changed(film, film[:40] + [w] * 4 + film[44:]), [[18.5, 23.5]])
        self.assertIsNone(compare.changed(film, film))                                             # nothing differs: whole, the test of the judge
        self.assertIsNone(compare.changed(film, film[:150]))                                       # another length: whole
        self.assertIsNone(compare.changed(film, [w] * 200))

    def test_small_change_in_a_wide_picture(self):
        a = bytes(1296); small = bytes([80]) * 8 + bytes(1288); film = [a] * 200
        self.assertEqual(compare.changed(film, film[:40] + [small] * 4 + film[44:]), [[18.5, 23.5]])
        self.assertIsNone(compare.changed(film, [bytes([9]) * 1296] * 200))                        # noise of the copy is no change

    def test_odd_answers(self):
        self.assertEqual(compare.answers('**Whole** | **2** | x\nnonsense\nWATCH | 7 | x\nother | 1 | x'), {'whole': (2, 'x')})
        self.assertEqual(compare.verdict({}, said(whole=1)), {})


class Viewer(unittest.TestCase):
    def test_count_with_traps(self):
        quiz = [dict(q='a', a='x'), dict(q='b', a='y'), dict(q='c', a='NOT SAID'), dict(q='d', a='NOT SAID')]
        m = viewer.lines('1 | right | -\n**2** | wrong | no reason\n3. | right | -\n4 | wrong | knew it\n9 | right | -', 4)
        self.assertEqual(viewer.count(quiz, m), (1, 2, 1))

    def test_missing_lines_are_wrong(self):
        self.assertEqual(viewer.count([dict(q='a', a='x')], {}), (0, 1, 0))


if __name__ == '__main__':
    unittest.main()
