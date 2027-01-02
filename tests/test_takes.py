"""Hints about shots: a long take is judged as one thing, films made of cuts are judged as before. Run: python3 -m unittest discover -s tests -p "test_takes.py" """
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.story import acts, check_lines, new_story, script_hints, takes

EQUAL, SAME, STILL = 'equally long', 'of the same size', 'names no movement'


def line(seconds=5, **shot):
    return ['', seconds, {'shots': [dict(dict(see='A lake', size='wide', move='push', sound='water'), **shot)]}]


def hints(*parts, type='mystery'):
    parts = [check_lines(list(p)) for p in parts]
    return ' '.join(script_hints(new_story(type, 120), parts))


class Takes(unittest.TestCase):
    def test_joined_by_movement(self):
        k = takes([dict(name='a'), dict(name='b', cut='action'), dict(name='c', cut='cut'), dict(name='d'), dict(name='e', cut='action'), dict(name='f', cut='smash')])
        self.assertEqual([[s['name'] for s in t] for t in k], [['a', 'b'], ['c'], ['d', 'e'], ['f']])

    def test_new_scene_begins_a_new_take(self):
        self.assertEqual(len(takes([dict(part=0), dict(part=0, cut='action'), dict(part=1, cut='action')])), 2)
        t = hints([line()], *[[line(cut='action')] for _ in range(7)])
        self.assertIn(EQUAL, t)
        self.assertIn(SAME, t)

    def test_nothing_to_say_inside_a_take(self):
        t = hints([line()] + [line(cut='action') for _ in range(9)])
        self.assertNotIn(EQUAL, t)
        self.assertNotIn(SAME, t)

    def test_cuts_are_judged_as_before(self):
        t = hints([line() for _ in range(10)])
        self.assertIn('All shots are about equally long (5.', t)
        self.assertIn('9 times a hard cut goes to a shot of the same size', t)
        self.assertIn('let the camera travel on (On movement)', t)
        self.assertNotIn('(On movement)', hints([line() for _ in range(10)], type='reel'))

    def test_equal_takes(self):
        t = hints([line(cut='action' if i % 2 else 'cut') for i in range(12)])
        self.assertIn('All takes are about equally long (10.', t)

    def test_sizes_count_at_the_cut(self):
        """The last station of a take meets the first one of the next."""
        sizes = [('wide', 'cut'), ('close', 'action'), ('wide', 'cut'), ('close', 'action'), ('wide', 'cut')]
        self.assertNotIn(SAME, hints([line(size=s, cut=c) for s, c in sizes]))
        sizes = [('wide', 'cut'), ('close', 'action'), ('close', 'cut'), ('wide', 'action'), ('wide', 'cut')]
        self.assertIn('2 times a hard cut', hints([line(size=s, cut=c) for s, c in sizes]))

    def test_without_movement(self):
        long = lambda see, **x: hints([line(20, see=see, **{'move': 'still', **x})])
        self.assertIn(STILL, long('An empty room with a chair'))
        self.assertIn(STILL, long('A man in a room. Nothing moves'))
        self.assertNotIn(STILL, long('One barge pops up. Then another'))
        self.assertNotIn(STILL, long('An empty room with a chair', move='push'))
        self.assertNotIn(STILL, hints([line(5, see='An empty room', move='still')]))

    def test_words_for_movement(self):
        for see in ('He runs away', 'Two people pull at the rope', 'All lights go off', 'One sheet is pushed on the other', 'Nobody waits. A door opens'):
            self.assertTrue(acts(see), see)
        for see in ('', 'The calm lake. The bus stands in it, tiny', 'The drill does not move', 'A waterfall on a photo'):
            self.assertFalse(acts(see), see)

    def test_script_stays_untouched(self):
        lines = check_lines([line(), line(cut='action')])
        old = copy.deepcopy(lines)
        script_hints(new_story('mystery', 120), [lines])
        self.assertEqual(lines, old)

    def test_the_lake(self):
        d = ROOT / 'videos/08_the_lake_that_vanished'
        t = ' '.join(script_hints(json.loads((d / 'story.json').read_text(encoding='utf-8')), [json.loads((d / 'script.json').read_text(encoding='utf-8'))['lines']]))
        self.assertNotIn(EQUAL, t)
        self.assertNotIn('One barge pops up', t)
        self.assertNotIn('a school bus hangs', t)


if __name__ == '__main__':
    unittest.main()
