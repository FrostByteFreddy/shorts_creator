"""python3 -m unittest tests/test_material.py      pipeline/fetch.py with invented answers, nothing goes to the internet"""
import email.message, getpass, http.client, importlib.util, io, json, math, shutil, socket, subprocess, sys, tempfile, unittest, urllib.error, urllib.parse
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
try:
    from PIL import Image
except ImportError:
    Image = None

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('fetch', REPO / 'pipeline/fetch.py')
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)


def jpg(w=640, h=480, colour='#888888'):
    b = io.BytesIO()
    Image.new('RGB', (w, h), colour).save(b, 'JPEG')
    return b.getvalue()


def size(f):
    with Image.open(f) as im:
        return im.size


def page(n, title='Lake.jpg', licence='CC BY 4.0', w=800, h=600, **more):
    u = f'https://upload.wikimedia.org/{n}'
    i = dict(url=f'{u}/full.jpg', descriptionurl=f'https://commons.wikimedia.org/wiki/File:{n}', width=w, height=h, thumburl=f'{u}/thumb/{n}.jpg/420px-{n}.jpg',
             extmetadata=dict(LicenseShortName=dict(value=licence), Artist=dict(value='<a href="x">Ann &amp; Bob</a>')))
    return dict(index=n, title='File:' + title, imageinfo=[{**i, **more}])


def found(*pages):
    return json.dumps(dict(query=dict(pages={str(p['index']): p for p in pages}))).encode()


class Case(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix='material_test_'))
        self.addCleanup(shutil.rmtree, self.d, True)
        (self.d / 'material/.find').mkdir(parents=True)
        self.out = io.StringIO()
        r = redirect_stdout(self.out)
        r.__enter__()
        self.addCleanup(r.__exit__, None, None, None)
        self.sleep = self.patch(fetch.time, 'sleep')
        self.open = self.patch(fetch.urllib.request, 'urlopen', side_effect=AssertionError('a test wanted the internet'))

    def patch(self, *a, **k):
        p = mock.patch.object(*a, **k)
        self.addCleanup(p.stop)
        return p.start()

    def answers(self, f):
        """load() answers with f(url), the asked addresses are kept"""
        self.asked = []
        self.patch(fetch, 'load', side_effect=lambda url, data=None, **k: (self.asked.append((url, data)), f(url))[1])

    def says(self, text, f, *a):
        with self.assertRaises(SystemExit) as e:
            f(*a)
        self.assertIn(text, str(e.exception))

    def sources(self):
        return json.loads((self.d / 'material/sources.json').read_text(encoding='utf-8'))

    def credits(self):
        return (self.d / 'credits.txt').read_text(encoding='utf-8')

    def listed(self, kind='photo', **more):
        g = dict(title='Lake.jpg', licence='CC BY 4.0', by='Ann', when='1980', about='', url='https://upload.wikimedia.org/a/Lake.jpg', page='https://commons.wikimedia.org/wiki/File:Lake.jpg', w=800, h=600, small='https://upload.wikimedia.org/thumb/a/Lake.jpg/420px-Lake.jpg', rank=1)
        (self.d / f'material/.find/{kind}.json').write_text(json.dumps([{**g, **more}]))


class Licence(unittest.TestCase):
    def test_free_ones(self):
        for s, rank in {'Public domain': 0, 'CC0': 0, 'PD-USGov': 0, 'No restrictions': 0, 'CC BY 4.0': 1, 'CC-BY-3.0': 1, 'CC BY 3.0 igo': 1, 'CC BY-SA 4.0': 2, 'CC-BY-SA-3.0': 2, 'CC SA 1.0': 2}.items():
            self.assertEqual(fetch.free(s), rank, s)

    def test_all_others_are_refused(self):
        for s in ('', 'CC BY-NC 2.0', 'CC BY-ND 4.0', 'CC BY-NC-SA 4.0', 'cc-by-nc-3.0', 'CC BY-NonCommercial', 'CC BY Non-Commercial', 'GFDL', 'Fair use', 'All rights reserved', 'Copyrighted free use', 'CC Sampling Plus 1.0', 'Access accorded by USA'):
            self.assertIsNone(fetch.free(s), s)


class Load(Case):
    def reply(self, b):
        r = mock.MagicMock()
        r.__enter__.return_value = io.BytesIO(b)
        return r

    def fails(self, code, **head):
        m = email.message.Message()
        for k, v in head.items():
            m[k.replace('_', '-')] = v
        return urllib.error.HTTPError('https://a.org/x', code, 'no', m, io.BytesIO())

    def test_says_who_we_are_but_not_who_the_user_is(self):
        self.open.side_effect = [self.reply(b'ok')]
        self.assertEqual(fetch.load('https://a.org/x'), b'ok')
        r = self.open.call_args[0][0]
        self.assertEqual(dict(r.header_items()), {'User-agent': 'shorts-studio/1.0 (local video tool)'})
        for x in (getpass.getuser(), socket.gethostname(), str(Path.home()), '@'):
            self.assertNotIn(x, fetch.UA['User-Agent'])

    def test_busy_server_is_asked_again(self):
        for late, secs in (('7', 7), ('9999', 30), ('0', 4), ('-5', 4), ('Wed, 21 Oct 2026 07:28:00 GMT', 4), ('soon', 4)):
            self.open.side_effect = [self.fails(429, Retry_After=late), self.reply(b'ok')]
            self.assertEqual(fetch.load('https://a.org/x'), b'ok')
            self.assertEqual(self.sleep.call_args[0][0], secs, late)

    def test_gives_up_with_a_sentence(self):
        self.open.side_effect = [self.fails(404)]
        self.says('a.org answers 404', fetch.load, 'https://a.org/x')
        for e in (self.fails(503), TimeoutError('slow'), http.client.IncompleteRead(b'half'), http.client.BadStatusLine('?')):
            self.open.reset_mock()
            self.open.side_effect = [e] * 3
            self.says('a.org', fetch.load, 'https://a.org/x')
            self.assertEqual(self.open.call_count, 3)

    def test_too_big(self):
        self.patch(fetch, 'MOST', 10)
        self.open.side_effect = [self.reply(b'x' * 10), self.reply(b'x' * 11)]
        self.assertEqual(len(fetch.load('https://a.org/x')), 10)
        self.says('bigger', fetch.load, 'https://a.org/x')

    def test_only_the_web(self):
        for u in ('file:///etc/passwd', 'ftp://a.org/x', 'http://a.org/x', '', None):
            self.says('not a web address', fetch.load, u)
        self.open.assert_not_called()


class Note(Case):
    q = dict(title='Lake', by='Ann', licence='CC BY 4.0', source='https://a.org')

    def test_twice_is_one_line(self):
        for _ in range(2):
            fetch.note(self.d, 'lake.jpg', **self.q)
        fetch.note(self.d, 'lake.jpg', **{**self.q, 'title': 'Other'})
        fetch.note(self.d, 'a.jpg', **{**self.q, 'by': ''})
        self.assertEqual(list(self.sources()), ['a.jpg', 'lake.jpg'])
        self.assertEqual(self.credits(), '--- material (written by ./studio get) ---\na.jpg: Lake, author not named, CC BY 4.0, https://a.org\nlake.jpg: Other, Ann, CC BY 4.0, https://a.org\n')

    def test_lines_of_others_stay_above_and_below(self):
        c = self.d / 'credits.txt'
        c.write_text('Music: me\n', encoding='utf-8')
        fetch.note(self.d, 'lake.jpg', **self.q)
        with c.open('a', encoding='utf-8') as f:
            f.write('Voice: Zoë\n')
        for _ in range(2):
            fetch.note(self.d, 'lake.jpg', **self.q)
        t = self.credits()
        for x in ('Music: me', 'Voice: Zoë', 'lake.jpg: ', '--- material'):
            self.assertEqual(t.count(x), 1, x)


@unittest.skipUnless(Image, 'needs Pillow')
class Find(Case):
    def find(self, b, kind='photo'):
        self.answers(lambda u: b if 'api.php' in u else jpg(420, 300))
        fetch.find(self.d, kind, 'lake')
        return json.loads((self.d / f'material/.find/{kind}.json').read_text(encoding='utf-8'))

    def test_list(self):
        got = self.find(found(page(1, 'Share.jpg', 'CC BY-SA 4.0'), page(2, 'No.jpg', 'CC BY-NC 4.0'), page(3), page(4, 'Tiny.jpg', w=300)))
        self.assertEqual([g['title'] for g in got], ['Lake.jpg', 'Share.jpg'])
        self.assertEqual(got[0]['by'], 'Ann & Bob')
        self.assertTrue((self.d / 'material/.find/sheet.jpg').exists())
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.asked[0][0]).query)
        self.assertEqual(q['gsrsearch'], ['lake filetype:bitmap'])
        self.assertNotIn(self.d.name, str(self.asked))

    def test_holes_in_the_answer(self):
        got = self.find(found(page(1), dict(index=2, title='File:gone.jpg'), page(3, extmetadata=[]), page(4, url=None), page(5, width=None), page(6, thumburl=None)))
        self.assertEqual(len(got), 1)

    def test_nothing_found(self):
        self.assertEqual(self.find(b'{"batchcomplete": ""}'), [])
        self.says('found nothing', fetch.picked, self.d, 'photo', '1')

    def test_broken_answers(self):
        for b in (b'', b'<html>busy</html>', b'[]', b'\xff\xfe\x00'):
            self.answers(lambda u: b)
            self.says('Wikimedia sent something broken', fetch.find, self.d, 'photo', 'lake')

    def test_too_busy_for_too_long(self):
        self.answers(lambda u: b'{"error": {"info": "too busy"}}')
        self.says('too busy', fetch.find, self.d, 'photo', 'lake')
        self.assertEqual(len(self.asked), 6)

    def test_one_broken_small_picture_does_not_spoil_the_sheet(self):
        def f(u):
            if 'api.php' in u: return found(page(1), page(2), page(3))
            if '/1/' in u: raise SystemExit('error: answers 404')
            return b'no picture' if '/2/' in u else jpg(420, 300)
        self.answers(f)
        fetch.find(self.d, 'photo', 'lake')
        self.assertTrue((self.d / 'material/.find/sheet.jpg').exists())


class Get(Case):
    def test_number_from_the_list(self):
        self.says('first ./studio find', fetch.picked, self.d, 'photo', '1')
        self.listed()
        for n in ('0', '2', '-1', 'x', '1.5', ''):
            self.says('numbers 1 to 1', fetch.picked, self.d, 'photo', n)
        self.assertEqual(fetch.picked(self.d, 'photo', '1')['title'], 'Lake.jpg')

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_photo(self):
        self.listed(title='../../../evil.jpg')
        self.answers(lambda u: jpg())
        for _ in range(2):
            fetch.photo(self.d, 'lake', '1')
        self.assertEqual(sorted(p.name for p in (self.d / 'material').iterdir()), ['.find', 'lake.jpg', 'sources.json'])
        self.assertEqual(self.sources()['lake.jpg']['licence'], 'CC BY 4.0')
        self.assertEqual(self.credits().count('lake.jpg: '), 1)

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_big_photo(self):
        t = 'https://upload.wikimedia.org/thumb/a/Map-100px-x.tif/'
        self.listed(w=9000, h=9000, small=t + 'lossy-page1-420px-Map-100px-x.tif.jpg')
        self.answers(lambda u: jpg(3000, 1000))
        fetch.photo(self.d, 'lake', '1')
        self.assertEqual(self.asked[0][0], t + 'lossy-page1-1920px-Map-100px-x.tif.jpg')
        self.assertEqual(size(self.d / 'material/lake.jpg'), (2400, 800))

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_answer_is_no_picture(self):
        self.listed()
        for b in (b'', b'<html>', jpg()[:300]):
            self.answers(lambda u: b)
            self.says('not a picture', fetch.photo, self.d, 'lake', '1')
        self.assertFalse((self.d / 'material/sources.json').exists())

    def test_audio(self):
        self.listed('audio')
        self.answers(lambda u: b'sound')
        run = self.patch(fetch.subprocess, 'run')
        fetch.audio(self.d, 'radio', '1')
        self.assertEqual(run.call_args[0][0][-1], str(self.d / 'material/radio.wav'))
        self.assertIn('radio.wav', self.sources())
        for e in (subprocess.CalledProcessError(1, 'ffmpeg'), FileNotFoundError('ffmpeg')):
            run.side_effect = e
            self.says('ffmpeg', fetch.audio, self.d, 'other', '1')
        self.assertNotIn('other.wav', self.sources())
        self.assertFalse((self.d / 'material/.find/raw').exists())


class Maps(Case):
    def js(self, name):
        t = (self.d / f'material/{name}.js').read_text(encoding='utf-8')
        return {l.split(' = ')[0][13:]: json.loads(l.split(' = ', 1)[1]) for l in t.splitlines() if l.startswith('export const ')}

    def test_map(self):
        p = lambda *a: [dict(lat=y, lon=x) for x, y in a]
        name = '"];\nalert(1)//'
        r = dict(elements=[dict(type='node', lat=0, lon=.01, tags=dict(place='town', name=name)),
                           dict(type='way', geometry=p((0, 0), (.02, 0), (.02, .02), (0, .02), (0, 0)), tags=dict(natural='water', name='Lake')),
                           dict(type='way', geometry=p((0, 0), (.02, 0)), tags=dict(highway='primary'))])
        self.answers(lambda u: json.dumps(r).encode())
        for _ in range(2):
            fetch.map(self.d, 'lake', '0', '0', '5')
        m = self.js('lake')
        self.assertEqual(m['places'], [[name, 1.1132, 0, 'town']])
        self.assertAlmostEqual(m['water'][0]['size'], 2.2264 * 2.2114, 2)
        self.assertEqual(m['lines'][0]['kind'], 'road')
        self.assertEqual((self.sources()['lake.js']['licence'], self.credits().count('OpenStreetMap')), ('ODbL', 1))

    def test_map_answers(self):
        for b, t in ((b'<html>', 'OpenStreetMap sent something broken'), (b'{"remark": "timed out"}', 'timed out')):
            self.answers(lambda u: b)
            self.says(t, fetch.map, self.d, 'lake', '0', '0', '5')
        self.answers(lambda u: b'{}')
        fetch.map(self.d, 'lake', '0', '0', '5')
        self.assertEqual(self.js('lake'), dict(water=[], lines=[], places=[]))

    def test_numbers(self):
        self.answers(lambda u: self.fail('asked with wrong numbers'))
        for f, a in ((fetch.map, 'x 0 5'), (fetch.map, '0 0 0'), (fetch.map, '0 0 -5'), (fetch.map, '0 0 9999'), (fetch.map, 'nan 0 5'), (fetch.map, '0 inf 5'),
                     (fetch.satellite, '91 0 5'), (fetch.satellite, '0 0 0'), (fetch.world, '-200 0 10 10'), (fetch.world, 'a 0 10 10')):
            if f is fetch.satellite and not Image: continue
            self.says('must be a number', f, self.d, 'a', *a.split())
        self.says('west before east', fetch.world, self.d, 'a', '10', '0', '-10', '10')

    def test_world_keeps_no_broken_file(self):
        self.patch(fetch, 'ROOT', self.d)
        for b in (b'<html>', b'{}', b'{"features": ['):
            self.answers(lambda u: b)
            self.says('Natural Earth', fetch.world, self.d, 'gulf', '0', '0', '10', '10')
            self.assertEqual(list((self.d / 'assets/maps').iterdir()), [])
        square = [[1, 1], [5, 1], [5, 5], [1, 5], [1, 1]]
        self.answers(lambda u: json.dumps(dict(features=[dict(geometry=dict(type='Polygon', coordinates=[square]), properties=dict(NAME='Land'))])).encode())
        for _ in range(2):
            fetch.world(self.d, 'gulf', '0', '0', '10', '10')
        self.assertEqual(len(self.asked), 3)                               # the second time nothing is loaded
        self.assertEqual(self.js('gulf')['land'][0]['name'], 'Land')
        self.assertEqual(self.sources()['gulf.js']['by'], 'Natural Earth')

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_satellite(self):
        tile = jpg(256, 256)
        self.answers(lambda u: tile)
        fetch.satellite(self.d, 'above', '30', '-92', '5')
        w, h = size(self.d / 'material/above.jpg')
        self.assertAlmostEqual(w / h, 16 / 9, 1)
        self.assertLessEqual(len(self.asked), 160)
        self.assertEqual(self.js('above')['reach'], [5, 2.8125])
        self.assertIn('USGS', self.sources()['above.jpg']['by'])
        fetch.satellite(self.d, 'alps', '46', '8', '100')
        self.assertIn('NASA', self.sources()['alps.jpg']['by'])
        self.answers(lambda u: b'<html>')
        self.says('not a picture', fetch.satellite, self.d, 'bad', '46', '8', '100')

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_satellite_over_the_edge(self):
        self.answers(lambda u: self.fail('asked for tiles that do not exist'))
        for a in (('0', '179.9', '100'), ('84', '0', '500'), ('60', '0', '9999')):
            self.says('edge of the map', fetch.satellite, self.d, 'a', *a)

    def test_map_and_satellite_do_not_overwrite_each_other(self):
        js = self.d / 'material/lake.js'
        fetch.taken(self.d, 'lake', 'map')
        js.write_text('// 5 km around 0, 0\n')
        fetch.taken(self.d, 'lake', 'map')
        fetch.taken(self.d, 'lake', 'photo')
        self.says('another name', fetch.taken, self.d, 'lake', 'satellite')
        fetch.write(self.d, 'lake', 'the picture lake.jpg shows', reach=[1, 1])
        fetch.taken(self.d, 'lake', 'satellite')
        self.says('another name', fetch.taken, self.d, 'lake', 'world')

    def test_shapes(self):
        line = [[x / 10, math.sin(x) * .001] for x in range(50)]
        self.assertEqual(fetch.simple(line, .01), [line[0], line[-1]])
        r, = fetch.rings([[(0, 0), (1, 0)], [(1, 1), (1, 0)], [(1, 1), (0, 0)], [(5, 5)]])
        self.assertEqual((r[0], len(r)), (r[-1], 4))
        self.assertEqual(fetch.rings([[(0, 0), (1, 0)]]), [[(0, 0), (1, 0)]])   # a shore with a hole in it must not run forever


class Command(Case):
    def run_(self, *a):
        return subprocess.run([sys.executable, str(REPO / 'pipeline/fetch.py'), str(self.d), *a], capture_output=True, text=True)

    def test_names_cannot_leave_the_folder(self):
        for name in ('../evil', '/tmp/evil', 'a/b', '.find', 'A', 'a b', 'a\n', ''):
            r = self.run_('get', 'photo', name, '1')
            self.assertEqual((r.returncode, r.stdout), (1, ''), name)
            self.assertIn('./studio get VIDEO', r.stderr)

    def test_wrong_words(self):
        for a in (('find', 'map', 'x'), ('find', 'photo', 'two', 'words'), ('get', 'note', 'x', '1'), ('get', 'map', 'x', '1'), ('get', 'photo', 'x', '1', '2')):
            r = self.run_(*a)
            self.assertEqual(r.returncode, 1)
            self.assertIn('./studio get VIDEO', r.stderr, a)
            self.assertNotIn('Traceback', r.stderr)


if __name__ == '__main__':
    unittest.main()
