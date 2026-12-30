"""python3 -m unittest discover tests      no Blender needed: a stand-in writes the files. Takes a few seconds"""
import http.client, json, os, shutil, stat, sys, tempfile, threading, time, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TMP = Path(tempfile.mkdtemp(prefix='studio_test_'))
os.environ['STUDIO_ROOT'] = str(TMP)
sys.path.insert(0, str(REPO))
FAKE = r'''#!/usr/bin/env python3
import sys, os, json, time, pathlib, subprocess
a = sys.argv
if '--version' in a: print('Blender 5.3.1'); sys.exit()
script = a[a.index('--python') + 1]; rest = a[a.index('--') + 1:] if '--' in a else []; text = open(script).read()
if script.endswith('info.py'): json.dump(dict(first=1, last=12, fps=30, shots=[dict(name='A', first=1, last=6), dict(name='B', first=7, last=12)]), open(rest[0], 'w')); print('CHECK shots 2')
elif script.endswith('frames.py'):
    out, pc, sm, fs = rest; os.makedirs(out, exist_ok=True); F = range(int(fs.split('-')[0]), int(fs.split('-')[1]) + 1) if '-' in fs else map(int, fs.split(','))
    for f in F:
        q = f'{out}/{f:04d}.' + os.environ['REEL_FORMAT']
        if os.path.exists(q): continue
        time.sleep(float(os.environ.get('FAKE_SLEEP', '.02')))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=0x{f * 9:02x}4080:s=108x192', '-frames:v', '1', out + '/.part.' + os.environ['REEL_FORMAT']], check=True); os.replace(out + '/.part.' + os.environ['REEL_FORMAT'], q); print('SHOT', f, .02, flush=True)
else:
    if 'BOOM' in text: print('Error: BOOM'); sys.exit(1)
    d = pathlib.Path(script).parent; (d / 'build').mkdir(exist_ok=True); (d / 'build/scene.blend').write_text(text + str(time.time())); (d / 'audio').mkdir(exist_ok=True); json.dump(dict(shots=[0], sound=[]), open(d / 'audio/events.json', 'w')); print('CHECK problems 0'); print('LOST fog')
'''


def setUpModule():
    for d in ('pipeline', 'kit', 'fonts', 'scripts', 'app', 'unreal'):
        shutil.copytree(REPO / d, TMP / d, ignore=shutil.ignore_patterns('Saved', 'Content', 'Intermediate', 'DerivedDataCache', 'src', '__pycache__'))
    b = TMP / 'tools/base/bin'
    b.mkdir(parents=True)
    (b / 'blender').write_text(FAKE)
    (b / 'blender').chmod(0o755)
    (TMP / 'videos').mkdir()
    (TMP / '.studio').mkdir()
    (TMP / '.studio/settings.json').write_text('{"wait_foreign": false, "keep_awake": false, "nice": 0}')


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def wait(id, status=None, secs=40):
    from app import jobs
    end = time.time() + secs
    while time.time() < end:
        j = jobs.load(id)
        if j['status'] not in jobs.ACTIVE if status is None else status(j):
            return j
        time.sleep(.1)
    raise AssertionError(f'job did not get there: {j}')


class Flow(unittest.TestCase):
    n = 0

    def video(self, **data):
        from app.project import Project, create
        Flow.n += 1
        id = f'v{Flow.n}'
        create(id, 'explainer', 'Test', voice=False)
        p = TMP / 'videos' / id
        r = json.loads((p / 'reel.json').read_text())
        r.update(data)
        (p / 'reel.json').write_text(json.dumps(r))
        s = json.loads((p / 'script.json').read_text())
        s['music'] = None
        (p / 'script.json').write_text(json.dumps(s))
        return Project(id)

    def run_step(self, p, step, **k):
        from app import jobs
        j = wait(jobs.start(p.id, step, **k))
        self.assertEqual(j['status'], 'done', j.get('error'))
        return j

    def fresh(self, p):
        from app.project import Project
        return Project(p.id)

    def test_whole_way(self):
        from app import jobs
        from app.core import StudioError
        p = self.video()
        j = self.run_step(p, 'stills')
        self.assertIn('LOST fog', j['warnings'])
        r = p.result(j['result'])
        self.assertEqual(len(r['files']), 2)
        self.run_step(p, 'draft')
        with self.assertRaisesRegex(StudioError, 'not approved'):
            jobs.start(p.id, 'final')
        p.approve('draft', p.result_key('draft'), True)
        self.assertEqual(p.frame_dir('test'), p.frame_dir('final'))
        self.run_step(p, 'test')
        j = self.run_step(p, 'final')
        self.assertEqual(j['frames']['before'], 3, 'test frames are used again')
        self.assertTrue((p.dir / 'out/final_blender.mp4').exists())

    def test_rollback(self):
        p = self.video()
        first = (p.dir / 'scene.py').read_text()
        k1 = self.run_step(p, 'stills')['result']
        p.approve('stills', k1, True)
        v1 = p.head()
        (p.dir / 'scene.py').write_text(first + '\n# darker\n')
        (p.dir / 'extra.py').write_text('x = 1\n')
        p = self.fresh(p)
        self.assertIsNone(p.result(p.result_key('stills')), 'a change makes it outdated')
        self.run_step(p, 'stills')
        (p.dir / 'scene.py').write_text(first + '\n# never rendered\n')
        saved = p.restore(v1)
        self.assertEqual((p.dir / 'scene.py').read_text(), first)
        self.assertFalse((p.dir / 'extra.py').exists())
        p = self.fresh(p)
        self.assertEqual(p.result_key('stills'), k1)
        self.assertTrue(p.result(k1)['approved'])
        p.restore(saved)
        self.assertIn('never rendered', (p.dir / 'scene.py').read_text())
        self.assertTrue((p.dir / 'extra.py').exists())
        self.assertEqual(len(p.versions()), 3)

    def test_old_scene_comes_back(self):
        """Going back must not render with the newer .blend."""
        p = self.video()
        first = (p.dir / 'scene.py').read_text()
        self.run_step(p, 'stills')
        v1, blend = p.head(), (p.dir / 'build/scene.blend').read_text()
        (p.dir / 'scene.py').write_text(first + '\n# other\n')
        self.run_step(self.fresh(p), 'stills')
        p.restore(v1)
        self.run_step(self.fresh(p), 'draft')
        self.assertEqual((p.dir / 'build/scene.blend').read_text(), blend)

    def test_failed_build_keeps_the_old_scene(self):
        from app import jobs
        p = self.video()
        self.run_step(p, 'stills')
        blend = (p.dir / 'build/scene.blend').read_text()
        (p.dir / 'scene.py').write_text('BOOM')
        j = wait(jobs.start(p.id, 'stills'))
        self.assertEqual(j['status'], 'failed')
        self.assertIn('BOOM', j['error'])
        self.assertEqual((p.dir / 'build/scene.blend').read_text(), blend)

    def test_stop_and_go_on(self):
        from app import jobs
        os.environ['FAKE_SLEEP'] = '.4'
        try:
            p = self.video()
            id = jobs.start(p.id, 'draft')
            wait(id, lambda j: (j.get('frames') or {}).get('done', 0) >= 2)
            jobs.stop(id)
            j = wait(id)
        finally:
            del os.environ['FAKE_SLEEP']
        self.assertEqual(j['status'], 'stopped')
        self.assertFalse(list((p.dir / 'build').glob('pinned_*')))
        j = self.run_step(p, 'draft')
        self.assertGreaterEqual(j['frames']['before'], 2)

    def test_settings(self):
        from app import settings as st
        from app.core import StudioError
        for bad in ({'width': 1081}, {'fps': 31}, {'width': True}, {'nope': 1}, {'nice': 5}, {'draft_crf': 99}):
            with self.assertRaises(StudioError, msg=bad):
                st.check(bad)
        (TMP / 'config.env').write_text("VIDEO_TYPE='car reels, my own'\nENGINE=blender\nUNREAL_ROOT=/a/b\nEVIL=$(touch x)\n")
        st.save_defaults({'fps': 60, 'unreal_root': "/o'dd path"})
        self.assertEqual(st.user_defaults()['unreal_root'], "/o'dd path")
        self.assertEqual(st.user_defaults()['video_type'], 'car reels, my own')
        st.save_defaults({'fps': None})
        p = self.video(settings={'width': 720, 'height': 1280})
        self.assertEqual((p.set['width'], p.set['fps'], p.set_from['width']), (720, 30, 'video'))
        a = p.result_key('stills')
        p.data['settings']['draft_crf'] = 30
        from app.project import Project
        (p.dir / 'reel.json').write_text(json.dumps(p.data))
        q = Project(p.id)
        self.assertEqual(q.result_key('stills'), a, 'draft compression does not touch stills')
        self.assertNotEqual(q.result_key('draft'), p.result_key('draft'))
        self.assertEqual(q.frame_key('draft'), p.frame_key('draft'), 'and no frame is rendered again')

    def test_car_paths(self):
        from app.project import Project, create
        create('car1', 'car', 'Car')
        p = Project('car1')
        self.assertTrue(any(not m['ok'] for m in p.missing()))
        p.prepare_work()
        self.assertTrue((p.work / 'scripts/rs6_anim.py').exists())
        self.assertFalse((p.work / 'assets/rs6').is_symlink())
        a = p.stage_key('car'), p.stage_key('anim'), p.stage_key('look')
        f = p.dir / 'scripts/rs6_look.py'
        f.write_text(f.read_text() + '\n#\n')
        q = Project('car1')
        b = q.stage_key('car'), q.stage_key('anim'), q.stage_key('look')
        self.assertEqual(a[:2], b[:2])
        self.assertNotEqual(a[2], b[2])
        d = json.loads((p.dir / 'reel.json').read_text())
        d['chain'][3]['script'] = 'scripts/../../../evil.py'
        (p.dir / 'reel.json').write_text(json.dumps(d))
        from app.core import StudioError
        with self.assertRaises(StudioError):
            Project('car1').stages()

    def test_inputs_nobody_may_miss(self):
        """A texture in a folder, a helper script: both change the picture, so both must make it outdated."""
        from app.project import Project, create
        d = TMP / 'assets/polyhaven/snow_02'
        d.mkdir(parents=True, exist_ok=True)
        (d / 'a.png').write_text('one')
        create('car2', 'car', 'Car')
        p = Project('car2')
        k = p.stage_key('forest'), p.stage_key('anim')
        (d / 'a.png').write_text('two')
        q = Project('car2')
        self.assertNotEqual(q.stage_key('forest'), k[0])
        f = p.dir / 'scripts/rs6_anim.py'
        (p.dir / 'scripts/helper_moves.py').write_text('A = 1')
        f.write_text('import helper_moves\n' + f.read_text())
        a = Project('car2').stage_key('anim')
        (p.dir / 'scripts/helper_moves.py').write_text('A = 2')
        self.assertNotEqual(Project('car2').stage_key('anim'), a)

    def test_notes(self):
        from app import feedback
        p = self.video()
        n = feedback.add(p, 'stills', 'darker')
        self.assertEqual(feedback.send(p), 1)
        feedback.reply(p, n['id'], 'done')
        self.assertEqual(feedback.notes(p)[0]['status'], 'answered')

    def test_web(self):
        from app.server import make_server
        s = make_server(0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        port, p = s.server_address[1], self.video()
        good = {'Host': f'127.0.0.1:{port}', 'Cookie': f'{s.cookie}={s.key}', 'Origin': f'http://127.0.0.1:{port}', 'Content-Type': 'application/json'}

        def ask(method, path, body=None, **change):
            h = {k: v for k, v in {**good, **change}.items() if v is not None}
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            c.putrequest(method, path, skip_host=True)
            b = json.dumps(body).encode() if body is not None else b''
            for k, v in {**h, **({'Content-Length': str(len(b))} if method == 'POST' else {})}.items():
                c.putheader(k, v)
            c.endheaders(b or None)
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        self.assertEqual(ask('GET', '/api/state')[0], 200)
        self.assertEqual(ask('GET', '/api/state', Cookie=None)[0], 403)
        self.assertEqual(ask('GET', '/api/state', Host='evil.example')[0], 403)
        self.assertEqual(ask('GET', '/?key=wrong', Cookie=None)[0], 403)
        self.assertEqual(ask('GET', f'/?key={s.key}', Cookie=None)[0], 302)
        act = {'project': p.id, 'values': {'fps': 60}}
        self.assertEqual(ask('POST', '/api/settings', act, Origin='http://evil.example')[0], 403)
        self.assertEqual(ask('POST', '/api/settings', act, Origin=None)[0], 403)
        self.assertEqual(ask('POST', '/api/settings', act)[0], 200)
        self.assertEqual(json.loads((p.dir / 'reel.json').read_text())['settings'], {'fps': 60})
        self.assertEqual(ask('POST', '/api/__init__', {})[0], 404)
        for bad in ('/media/../x', f'/media/{p.id}/results/..%2f..%2f/reel.json', '/static/..%2fserver.py', f'/media/{p.id}/results/a/reel.json'):
            self.assertEqual(ask('GET', bad)[0], 404, bad)
        k = self.run_step(p, 'draft')['result']
        st, body, h = ask('GET', f'/media/{p.id}/results/{k}/draft.mp4', Range='bytes=0-99')
        self.assertEqual((st, len(body)), (206, 100))
        self.assertEqual(ask('GET', f'/media/{p.id}/results/{k}/draft.mp4', Range='bytes=99999999-')[0], 416)
        v = json.loads(ask('GET', f'/api/state?project={p.id}')[1])['project']
        self.assertEqual(next(x for x in v['steps'] if x['id'] == 'draft')['state'], 'ready')
        s.closing = True
        s.shutdown()
        s.server_close()


if __name__ == '__main__':
    unittest.main()
