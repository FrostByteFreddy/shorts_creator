"""python3 tests/test_reconnect.py      a page that stays open while the studio starts again with new code. No Blender needed, takes about 10 seconds"""
import http.client, json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

REPO = Path(__file__).resolve().parent.parent


class Reconnect(unittest.TestCase):
    """A real ./studio in its own folder, its code is changed while it runs."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='studio_reconnect_'))
        for d in ('app', 'pipeline', 'kit'):
            shutil.copytree(REPO / d, cls.tmp / d, ignore=shutil.ignore_patterns('__pycache__'))
        (cls.tmp / 'videos').mkdir()
        env = {k: v for k, v in os.environ.items() if k != 'STUDIO_ROOT'}
        cls.p = subprocess.Popen([sys.executable, '-m', 'app', 'serve', '--port', '0', '--no-browser'], cwd=cls.tmp, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        info = cls.tmp / '.studio/server.json'
        for _ in range(100):
            if info.exists():
                break
            time.sleep(.1)
        u = urlsplit(json.loads(info.read_text())['url'])
        cls.port, cls.key = u.port, parse_qs(u.query)['key'][0]

    @classmethod
    def tearDownClass(cls):
        cls.p.kill()
        cls.p.wait()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def ask(self, path, method='GET', body=None, **head):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        h = {'Cookie': f'studio_{self.port}={self.key}', 'Origin': f'http://127.0.0.1:{self.port}', 'Content-Type': 'application/json', **head}
        c.request(method, path, None if body is None else json.dumps(body), h)
        r = c.getresponse()
        d = r.read()
        c.close()
        return r, json.loads(d) if r.getheader('Content-Type', '').startswith('application/json') else d.decode()

    def code(self):
        return self.ask('/api/state')[1]['code']

    def change_and_wait(self, text):
        """Adds to the code like Claude does, and returns when the live view ended and the new studio answers."""
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        c.request('GET', '/api/events', headers={'Cookie': f'studio_{self.port}={self.key}'})
        live = c.getresponse()
        with open(self.tmp / 'app/story.py', 'a') as f:
            f.write(text)
        while live.read(1 << 16):                                          # ends by itself, otherwise the time runs out
            pass
        c.close()
        for _ in range(100):
            try:
                return self.ask('/api/setup')
            except OSError:
                time.sleep(.1)
        self.fail('the studio did not come back')

    def test_restart_keeps_the_page_allowed_and_brings_new_lists(self):
        self.assertNotIn('made_up', self.ask('/api/setup')[1]['shots']['size'])
        r, setup = self.change_and_wait("\nSIZES['made_up'] = 'Made up'\n")
        for _ in range(50):                                                # the old one may have given its last answer
            if 'made_up' in setup['shots']['size']:
                break
            time.sleep(.1)
            try:
                r, setup = self.ask('/api/setup')
            except OSError:
                pass
        self.assertEqual(r.status, 200, 'same address, same key')
        self.assertIn('made_up', setup['shots']['size'])
        self.assertIsNone(self.p.poll())
        self.assertEqual(self.ask('/api/save_version', 'POST', {'project': 'nothing'})[0].status, 400, 'asked and answered, not refused')

    def test_page_knows_its_own_code(self):
        r, page = self.ask('/')
        self.assertEqual(r.getheader('Cache-Control'), 'no-store')
        a = self.code()
        self.assertRegex(a, r'^[0-9a-f]{16}$')
        self.assertIn(f'<html lang="en" data-code="{a}">', page)
        self.assertEqual(int(r.getheader('Content-Length')), len(page.encode()))
        css = self.tmp / 'app/web/style.css'
        old = css.read_bytes()
        os.utime(css)
        self.assertEqual(self.code(), a, 'saved without a change')
        css.write_bytes(old + b'\n')
        self.assertNotEqual(self.code(), a)
        self.assertIn(self.code(), self.ask('/')[1])
        css.write_bytes(old)
        self.assertEqual(self.code(), a)

    def test_who_may_ask_stays_the_same(self):
        for path in ('/', '/api/state', '/api/setup', '/api/events', '/static/app.js'):
            self.assertEqual(self.ask(path, Cookie=f'studio_{self.port}=wrong')[0].status, 403, path)
            self.assertEqual(self.ask(path, Host='evil.example')[0].status, 403, path)
        self.assertNotIn('data-code', self.ask('/', Cookie='')[1])
        for bad in ({'Cookie': ''}, {'Origin': 'http://evil.example'}, {'Host': 'evil.example'}):
            self.assertEqual(self.ask('/api/save_version', 'POST', {'project': 'x'}, **bad)[0].status, 403, bad)
        self.assertEqual(self.ask('/?key=wrong', Cookie='')[0].status, 403)


if __name__ == '__main__':
    unittest.main()
