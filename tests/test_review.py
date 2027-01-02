"""python3 -m unittest tests/test_review.py      pipeline/review.py with stand-ins for agy, codex and ffmpeg"""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    Image = None

REPO = Path(__file__).resolve().parent.parent
FFMPEG = '''#!/bin/sh
for x; do :; done
case "$x" in */$SKIP.jpg) exit 0;; esac
/bin/cp "$PIC" "$x"
'''
SAYS = '#!/bin/sh\n/bin/cat "$0.says"\necho "$@" > "$0.asked"\n'


def rows(score=lambda n: 1, form='{n} | {s} | 0:05 | proof {n}'):
    return '\n'.join(form.format(n=n, s=score(n)) for n in range(1, 51)) + '\n2. SUM: 99\n3. RETELL: a lake goes away.\n5. FIX: 1. 0:45 | bigger\n'


@unittest.skipUnless(Image, 'needs Pillow')
class Review(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix='review_test_'))
        self.addCleanup(shutil.rmtree, self.t, True)
        self.d, self.bin = self.t / 'video', self.t / 'bin'
        for x in (self.bin, self.d / 'audio', self.d / '.studio/results/draft-1'):
            x.mkdir(parents=True)
        (self.d / '.studio/results/draft-1/draft.mp4').write_bytes(b'film')
        self.shots(2)
        (self.d / 'audio/timing.json').write_text(json.dumps(dict(lines=[dict(start=0, end=2, text='A lake.'), dict(start=2, end=3, text='')])))
        Image.new('RGB', (480, 270), '#ffffff').save(self.t / 'pic.jpg')
        self.tool('ffmpeg', FFMPEG)
        self.r = self.d / '.studio/reviews'

    def shots(self, n):
        (self.d / 'audio/shots.json').write_text(json.dumps([dict(name=f's{i}', start=i * 2, end=i * 2 + 2) for i in range(n)]))

    def tool(self, name, text):
        (self.bin / name).write_text(text)
        (self.bin / name).chmod(0o755)

    def says(self, name, text, end=''):
        self.tool(name, SAYS + end)
        (self.bin / f'{name}.says').write_bytes(text if isinstance(text, bytes) else text.encode())

    def go(self, *name, skip='none', code=0):
        r = subprocess.run([sys.executable, str(REPO / 'pipeline/review.py'), str(self.d), *name], capture_output=True, text=True, timeout=60,
                           env=dict(PATH=str(self.bin), PIC=str(self.t / 'pic.jpg'), SKIP=skip, PYTHONIOENCODING='utf-8'))
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertNotIn('Traceback', r.stderr)
        return r.stdout + r.stderr

    def scores(self):
        return json.loads((self.r / 'scores.json').read_text())

    def test_both_forms_and_our_own_sum(self):
        self.says('agy', rows(lambda n: 2 if n > 10 else 0))
        self.says('codex', rows(lambda n: 2 if n > 20 else 1, '{n}. {s} | 0:03.5 | proof {n}'))
        out = self.go('r1')
        self.assertEqual(self.scores(), dict(r1=dict(gemini=80, codex=80)))   # the reviewers wrote 99
        self.assertIn('| **0** 0:05 / proof 7 | **1** 0:03.5 / proof 7 |', (self.r / 'r1/table.md').read_text(encoding='utf-8'))
        both = out.split('lost points with both:')[1]
        self.assertEqual([int(l.split('.')[0]) for l in both.strip().splitlines()], list(range(1, 11)))

    def test_other_ways_to_write_the_table(self):
        for form in ('| {n} | {s} | 0:05 | proof |', '**{n}** | **{s}** | 0:05 | proof', '{n}. {n} | {s} | 0:05 | proof', '{n}. **{s}** | 45 | proof', '- {n} | {s} | - | a | b', '{n}) {s} | 0:05 | proof\r'):
            self.says('agy', rows(lambda n: n % 3, form))
            self.go('r1')
            self.assertEqual(self.scores()['r1'], dict(gemini=51), form)

    def test_missing_rules_and_impossible_scores(self):
        odd = {3: '3 | 3 | 0:05 | x', 4: '4 | -1 | 0:05 | x', 5: '5 | 1.5 | 0:05 | x', 6: '6 | 20 | 0:05 | x', 7: '7. 9 | 0:05 | x', 8: '8. 2 | 5 | 0:05 | x', 9: ''}
        self.says('agy', '\n'.join(odd.get(n, f'{n} | 2 | 0:05 | x') for n in range(0, 53)))
        out = self.go('r1')
        self.assertIn('gemini: 86 of 100 (only 43 rules answered)', out)
        self.assertFalse((self.r / 'scores.json').exists())                # half a table is no score
        table = (self.r / 'r1/table.md').read_text(encoding='utf-8').splitlines()
        self.assertEqual([int(l[2:].split('.')[0]) for l in table[2:] if l.endswith('| - |')], list(odd))
        self.assertEqual(len(table), 52)

    def test_full_points_from_one_is_not_lost_with_both(self):
        self.says('agy', rows(lambda n: 0))
        self.says('codex', rows(lambda n: 2))
        self.assertEqual(self.go('r1').split('lost points with both:')[1].strip(), '')

    def test_one_fails(self):
        self.says('agy', rows(lambda n: 0))
        self.says('codex', 'not logged in | 2 | sorry\n', 'exit 3\n')
        out = self.go('r1')
        self.assertIn('codex gave no scores (exit code 3)', out)
        self.assertNotIn('codex: 0 of 100', out)
        self.assertNotIn('lost points with both', out)
        self.assertEqual(self.scores(), dict(r1=dict(gemini=0)))

    def test_one_only(self):
        self.says('codex', rows())
        out = self.go('r1')
        self.assertIn('agy is not installed, skipped', out)
        self.assertEqual(self.scores(), dict(r1=dict(codex=50)))
        self.assertNotIn('lost points with both', out)

    def test_nobody(self):
        out = self.go('r1')
        self.assertIn('codex is not installed', out)
        self.assertFalse((self.r / 'scores.json').exists())
        self.says('agy', '')
        self.says('codex', b'\xff\xfe broken', 'exit 1\n')
        self.assertIn('no reviewer gave scores', self.go('r1', code=1))

    def test_older_rounds_stay(self):
        self.says('agy', rows())
        self.go('r1')
        self.says('agy', rows(lambda n: 2))
        self.go('r2')
        self.assertEqual(self.scores(), dict(r1=dict(gemini=50), r2=dict(gemini=100)))
        self.says('agy', 'no')
        self.go('r2', code=1)
        self.assertEqual(self.scores(), dict(r1=dict(gemini=50), r2=dict(gemini=100)))
        (self.r / 'scores.json').write_text('{"r1": {"gem')
        self.says('agy', rows())
        self.go('r3')
        self.assertEqual(self.scores(), dict(r3=dict(gemini=50)))
        self.assertEqual((self.r / 'scores.broken.json').read_text(), '{"r1": {"gem')

    def test_name_stays_inside(self):
        self.says('agy', rows())
        for name in ('../../evil', str(self.t / 'evil'), '..', '', 'a/b', '--help'):
            self.assertIn('NAME may have', self.go(name, code=1))
        self.assertFalse((self.t / 'evil').exists() or (self.d / 'evil').exists())
        self.assertFalse((self.bin / 'agy.asked').exists())

    def test_no_draft(self):
        shutil.rmtree(self.d / '.studio/results')
        self.assertIn('there is no draft yet', self.go('r1', code=1))

    def test_pictures_keep_their_place_when_one_is_missing(self):
        self.go('r1', skip='0001')
        im = Image.open(self.r / 'r1/see/sheet_1.jpg').convert('L')
        self.assertEqual([im.getpixel((x * 480 + 240, y * 288 + 150)) > 128 for y in range(2) for x in range(3)], [True, False, True, True, True, True])

    def test_sheets_of_a_longer_draft_are_not_sent_again(self):
        self.shots(11)
        self.says('codex', rows())
        self.go('r1')
        self.assertIn('sheet_2.jpg', (self.bin / 'codex.asked').read_text())
        self.shots(2)
        self.go('r1')
        self.assertNotIn('sheet_2.jpg', (self.bin / 'codex.asked').read_text())
        self.assertEqual(sorted(p.name for p in (self.r / 'r1/see').iterdir()), ['film.mp4', 'rules.md', 'sheet_1.jpg', 'text.md'])


if __name__ == '__main__':
    unittest.main()
