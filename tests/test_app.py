"""python3 -m unittest discover tests      no Blender needed: a stand-in writes the files. Takes a few seconds"""
import http.client, json, os, shutil, stat, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from urllib.parse import quote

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
elif script.endswith('prints.py'):
    import re; t = open(next(x for x in a if x.endswith('.blend'))).read(); odd = {int(x) for x in re.findall(r'ODD (\d+)', t)}; json.dump(dict(frames={str(f): f'{f}{f in odd}' for f in range(1, 13)}), open(rest[0], 'w'))
elif script.endswith('frames.py'):
    tint = '80' if 'LIAR' in open(next(x for x in a if x.endswith('.blend'))).read() else '40'
    out, pc, sm, fs = rest; os.makedirs(out, exist_ok=True); F = range(int(fs.split('-')[0]), int(fs.split('-')[1]) + 1) if '-' in fs else map(int, fs.split(','))
    for f in F:
        q = f'{out}/{f:04d}.' + os.environ['REEL_FORMAT']
        if os.path.exists(q): continue
        time.sleep(float(os.environ.get('FAKE_SLEEP', '.02')))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=0x{f * 9:02x}{tint}80:s=108x192', '-frames:v', '1', out + '/.part.' + os.environ['REEL_FORMAT']], check=True); os.replace(out + '/.part.' + os.environ['REEL_FORMAT'], q); print('SHOT', f, .02, flush=True)
else:
    if 'BOOM' in text: print('Error: BOOM'); sys.exit(1)
    import re; own = re.findall(r"filepath='(build/\w+\.blend)'", text)
    for o in own: os.makedirs('build', exist_ok=True); open(o, 'w').write(text + str(time.time()))
    if own: sys.exit()
    d = pathlib.Path(rest[0]) if script.endswith('cast_scene.py') else pathlib.Path(script).parent; (d / 'build').mkdir(exist_ok=True); (d / 'build/scene.blend').write_text(text + str(time.time())); (d / 'audio').mkdir(exist_ok=True); json.dump(dict(shots=[0], sound=[]), open(d / 'audio/events.json', 'w')); print('CHECK problems 0'); print('LOST fog')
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

    def test_only_changed_frames(self):
        p = self.video()
        j = self.run_step(p, 'preview')
        self.assertEqual(j['frames']['before'], 0)
        scene = p.dir / 'scene.py'
        text = scene.read_text()
        for note, before in (('# ODD 3 ODD 4', 8), ('# ODD 3 ODD 4 LIAR', 10)):      # 2 of the same ones are rendered as a check
            scene.write_text(text + note + '\n')
            j = self.run_step(p, 'preview')
            p = self.fresh(p)
            files = sorted(p.frame_dir('preview').glob('*.jpg'))
            self.assertEqual(len(files), 12)
            self.assertFalse((p.frame_dir('preview') / 'reused.json').exists())
            if 'LIAR' in note:                                            # the scene looks different although the prints say no: nothing may be kept
                self.assertEqual(max(f.stat().st_nlink for f in files), 1)
            else:
                self.assertEqual(j['frames']['before'], before)
                self.assertEqual([f.stem for f in files if f.stat().st_nlink == 1][:2], ['0003', '0004'])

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


class Api(unittest.TestCase):
    """Every button of the page, asked the way the page asks."""

    @classmethod
    def setUpClass(cls):
        from app.server import make_server
        cls.s = make_server(0)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.port = cls.s.server_address[1]
        (TMP / 'music').mkdir(exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=440:d=3', str(TMP / 'music/industrial_cinematic.mp3')], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.s.closing = True
        cls.s.shutdown()
        cls.s.server_close()

    def ask(self, method, path, body=None, raw=None):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        u = f'http://127.0.0.1:{self.port}'
        c.request(method, path, raw if raw is not None else json.dumps(body) if body is not None else None, {'Cookie': f'{self.s.cookie}={self.s.key}', 'Origin': u, 'Content-Type': 'application/json'})
        r = c.getresponse()
        d = r.read()
        c.close()
        return r.status, json.loads(d) if r.getheader('Content-Type', '').startswith('application/json') else d

    def do(self, name, want=200, **b):
        code, d = self.ask('POST', '/api/' + name, b)
        self.assertEqual(code, want, (name, b, d))
        return d

    def new(self, kind='reel', **b):
        id = f'v{time.time_ns() % 10 ** 9}'
        self.do('create', id=id, kind=kind, title='Ü "Test" <b>', **b)
        return id

    def view(self, id):
        return self.ask('GET', f'/api/state?project={id}')[1]['project']

    def step(self, id, step):
        return next(s for s in self.view(id)['steps'] if s['id'] == step)

    def test_engine_brings_its_scene(self):
        a = self.new('explainer')
        d = TMP / 'videos' / a
        for engine, name in (('three', 'scene.js'), ('blender', 'scene.py')):
            (d / name).unlink(missing_ok=True)
            self.do('settings', project=a, values={'engine': engine})
            self.assertTrue((d / name).exists(), name)
            (d / name).write_text('mine')
            self.do('settings', project=a, values={'engine': engine})
            self.assertEqual((d / name).read_text(), 'mine')

    def test_upright_storyboard(self):
        sys.path.insert(0, str(REPO / 'kit'))
        import draw
        self.assertIn('viewBox="0 0 1080 1920"', draw.tall())
        self.assertIn('viewBox="0 0 1920 1080"', draw.pic())

    def make(self, id, step, **b):
        j = wait(self.do('run', project=id, step=step, **b)['job'])
        self.assertEqual(j['status'], 'done', j.get('error'))
        return self.step(id, step)

    def test_create_copy_delete(self):
        a = self.new()
        self.assertEqual(self.view(a)['title'], 'Ü "Test" <b>')
        for bad in ('', 'a b', '../x', 'x\n', 'ü', a, '-x', 'a' * 65):
            self.do('create', 400, id=bad, kind='reel')
        self.do('create', 400, id='zz', kind='nonsense')
        self.do('settings', project=a, values={'fps': 60})
        self.do('note', project=a, step='draft', text='only in the original')
        b = 'copy_of_it'
        self.do('create', id=b, kind='copy', source=a, title='Copy')
        v = self.view(b)
        self.assertEqual((v['title'], v['settings']['fps'], v['notes'], v['kind']), ('Copy', 60, [], 'car'))
        where = self.do('delete', project=b)['where']
        self.assertTrue((TMP / where / 'reel.json').exists())
        self.assertNotIn(b, [p['id'] for p in self.ask('GET', '/api/state')[1]['projects']])
        self.do('delete', 400, project=b)
        for _ in range(3):                                                  # same name again and again within a second
            self.do('create', id=b, kind='reel')
            self.do('delete', project=b)

    def test_settings(self):
        a = self.new()
        for bad in ({'fps': 31}, {'width': 1081}, {'width': 10}, {'grain': 'x'}, {'fps': True}, {'nice': 3}, {'what': 1}, {'draft_samples': 1.5}):
            self.do('settings', 400, project=a, values=bad)
        self.assertEqual(self.ask('POST', '/api/settings', raw='{"project": "%s", "values": {"width": 1e999}}' % a)[0], 400)
        self.do('settings', project=a, values={'width': 1920, 'height': 1080})
        self.assertEqual(self.view(a)['own_settings'], {'width': 1920, 'height': 1080})
        self.do('settings', project=a, values={'width': None, 'height': None})
        self.assertEqual(self.view(a)['own_settings'], {})
        old = self.ask('GET', '/api/state')[1]['defaults']
        self.do('defaults', values={'grain': 7})
        self.assertEqual(self.view(a)['settings']['grain'], 7)
        self.do('defaults', values={'grain': None})
        self.assertEqual(self.ask('GET', '/api/state')[1]['defaults'], old)

    def test_video_details(self):
        a = self.new()
        self.do('video', project=a, title='New', bpm=128.5, skip=['stills', 'test'])
        v = self.view(a)
        self.assertEqual((v['title'], v['music']['bpm'], [s['id'] for s in v['steps']]), ('New', 128.5, ['preview', 'draft', 'final']))
        for bad in (dict(title=' '), dict(bpm=20), dict(bpm='x'), dict(song='../../etc/passwd'), dict(skip=['final']), dict(plate=['zz', '1'])):
            self.do('video', 400, project=a, **bad)
        self.do('video', project=a, bpm=None, skip=[])
        self.assertIsNone(self.view(a)['music']['bpm'])

    def test_song_upload(self):
        a, song = self.new(), (TMP / 'music/industrial_cinematic.mp3').read_bytes()
        up = lambda name, data=song: self.ask('POST', f'/api/upload?project={a}&name=' + quote(name), raw=data)
        code, d = up('Für [Dich] #1 – Remix!.mp3')
        self.assertEqual((code, d['path']), (200, 'assets/music/Für _Dich_ _1 _ Remix_.mp3'))
        self.do('video', project=a, song=d['path'])
        self.do('settings', project=a, values={'fps': 24})
        r = self.make(a, 'preview')['result']
        self.assertGreater(len(self.ask('GET', f'/api/peaks?project={a}&result={r["key"]}')[1]['peaks']), 10)
        self.assertEqual(self.ask('GET', f'/api/peaks?project={a}&result=nope')[1]['peaks'], [])
        for n, data in (('Für [Dich] #1 – Remix!.mp3', song), ('x.exe', song), ('empty.mp3', b''), ('../../up.sh', song)):
            self.assertEqual(up(n, data)[0], 400, n)
        self.assertEqual(up('../../up.mp3')[1]['path'], 'assets/music/up.mp3')

    def test_steps_and_gate(self):
        a = self.new()
        self.do('run', 400, project=a, step='final')
        self.do('run', 400, project=a, step='voice')
        self.do('run', 400, project=a, step='stills', frames=[0])
        self.assertEqual(len(self.make(a, 'stills')['result']['files']), 2)
        self.assertEqual(self.make(a, 'preview')['state'], 'ready')
        k = self.make(a, 'draft')['key']
        self.do('approve', 400, project=a, step='draft', key='draft-0000000000000000', on=True)
        self.do('approve', project=a, step='draft', key=k, on=True)
        self.assertEqual((self.step(a, 'draft')['state'], self.step(a, 'final')['gate']), ('approved', None))
        self.make(a, 'test')
        f = self.make(a, 'final')
        self.assertEqual(f['result']['total'], 12)
        self.do('approve', project=a, step='draft', key=k, on=False)
        self.assertTrue(self.step(a, 'final')['gate'])
        self.do('settings', project=a, values={'draft_percent': 30})
        d = self.step(a, 'draft')
        self.assertEqual((d['state'], d['why'] != []), ('outdated', True))

    def test_versions(self):
        a = self.new()
        n = self.do('save_version', project=a, note='one')['n']
        cut = TMP / 'videos' / a / 'scripts/cut.py'
        first = cut.read_text()
        cut.write_text(first + '# two\n')
        self.assertTrue(self.view(a)['unsaved'])
        saved = self.do('restore', project=a, n=n)['saved']
        self.assertEqual((cut.read_text(), self.view(a)['head'], saved != n), (first, n, True))
        self.do('restore', project=a, n=saved)                              # step forward
        self.assertTrue(cut.read_text().endswith('# two\n'))
        self.do('name_version', project=a, n=saved, note='zwei')
        self.assertEqual({v['n']: v['note'] for v in self.view(a)['versions']}, {n: 'one', saved: 'zwei'})
        self.do('restore', 400, project=a, n=99)

    def test_comments(self):
        a = self.new()
        k = self.make(a, 'draft')['key']
        n = self.do('note', project=a, step='draft', text='darker', result=k, frame=8, x=.5, y=2)
        self.assertEqual((n['pin'], n['shot'], n['status']), ([.5, 1.0], 'B', 'draft'))
        for bad in (dict(text=' '), dict(text='x', step='nope'), dict(text='x', result='draft-0'), dict(text='x', frame=-1)):
            self.do('note', 400, **{**dict(project=a, step='draft'), **bad})
        self.assertEqual(self.do('notes_send', project=a)['sent'], 1)
        self.do('notes_send', 400, project=a)
        self.do('note_status', project=a, id=n['id'], status='answered')
        self.do('note_reply', project=a, id=n['id'], text='not yet')
        self.assertEqual(self.view(a)['notes'][0]['status'], 'open', 'goes straight out, no second click')
        from app import feedback
        from app.project import Project
        self.assertFalse(self.view(a)['listening'])
        feedback.listen(Project(a))
        self.assertTrue(self.view(a)['listening'])
        self.do('note_status', 400, project=a, id=n['id'], status='?')
        self.do('note_delete', project=a, id=n['id'])
        self.assertEqual(self.view(a)['notes'], [])

    def test_script(self):
        a = self.new('explainer', voice=False)
        h = self.view(a)['script']['hash']
        for bad in ([], [['', 1]], [['x', -1]], [['x', '1']], 'x'):
            self.do('script', 400, project=a, hash=h, data={'lines': bad})
        h2 = self.do('script', project=a, hash=h, data={'lines': [['Grüezi <b>', .3]]})['hash']
        self.do('script', 409, project=a, hash=h, data={'lines': [['older page', .3]]})
        self.assertEqual((self.view(a)['script']['hash'], self.view(a)['script']['data']['lines'][0][0]), (h2, 'Grüezi <b>'))

    def test_clean_and_log(self):
        a = self.new()
        j = self.do('run', project=a, step='draft')['job']
        self.do('run', 400, project=a, step='draft')
        self.do('delete', 400, project=a)
        wait(j)
        self.do('settings', project=a, values={'draft_percent': 20})
        self.make(a, 'draft')
        st = self.ask('GET', f'/api/storage?project={a}')[1]
        old = [f['name'] for f in st['frames'] if not f['current']]
        self.assertEqual(len(old), 1)
        self.do('clean', 400, project=a, names=[f['name'] for f in st['frames'] if f['current']][:1])
        self.assertGreater(self.do('clean', project=a, names=old)['freed'], 0)
        self.do('clean', 400, project=a, names=['../../scripts'])
        self.assertIn('SHOT 12', self.ask('GET', f'/api/log?job={j}&from=0')[1]['text'])
        self.assertEqual(self.ask('GET', '/api/log?job=../x&from=0')[0], 400)
        self.do('stop', 400, job=j)

    def test_terminal(self):
        a, b = self.new(), self.new()
        cli = lambda *x: subprocess.run([sys.executable, '-m', 'app', *x], cwd=REPO, env={**os.environ, 'STUDIO_ROOT': str(TMP), 'FAKE_SLEEP': '1'}, capture_output=True, text=True, timeout=40)
        for v in (a, b):
            self.assertEqual(cli('run', v, 'draft', '--no-wait').returncode, 0)
        r = cli('stop', a)
        self.assertEqual((r.returncode, 'stopped' in r.stdout), (0, True), r.stderr)
        self.assertEqual({j['project'] for j in self.ask('GET', '/api/state')[1]['jobs']} & {a, b}, {b})
        self.assertEqual(cli('stop', a).returncode, 1)
        self.assertEqual(cli('stop', b).returncode, 0)
        r = cli('run', a, 'stills', '--frames', '2')                        # follows the progress, also before the first frame
        self.assertEqual((r.returncode, r.stderr), (0, ''))
        for x in (['list'], ['status', a], ['versions', a], ['notes', a], ['help']):
            self.assertEqual(cli(*x).returncode, 0, x)
        self.assertEqual(cli('status', 'nope').returncode, 1)
        self.assertEqual(cli('delete', b).returncode, 0)


if __name__ == '__main__':
    unittest.main()


class Film(Api):
    """Longer videos: scenes with one text, a storyboard, and characters several videos share."""
    for name in [n for n in dir(Api) if n.startswith('test_')]:
        locals()[name] = None                                               # those run once, in Api
    del name

    def text(self, id):
        s = self.view(id)['script']
        return s['data']['parts'], s['hash']

    def film(self):
        id = self.new('film', voice=False)
        parts, h = self.text(id)
        parts[0]['title'] = 'One'
        parts[0]['lines'] = [['First thing.', .4], ['Second thing.', .4]]
        self.do('film_text', project=id, hash=h, data={'parts': parts + [{'id': None, 'title': t, 'lines': [[f'Text of {t}.', .5]]} for t in ('Two', 'Three')]})
        return id

    def test_text_and_storyboard(self):
        id = self.film()
        v = self.view(id)
        self.assertEqual([(s['id'], s['title']) for s in v['scenes']], [(f'{id}--s01', 'One'), (f'{id}--s02', 'Two'), (f'{id}--s03', 'Three')])
        self.assertEqual((v['settings']['width'], self.view(f'{id}--s02')['settings']['width']), (1920, 1920))
        (TMP / 'videos' / id / 'board.py').write_text("CARDS = [('s01', 'first', 'a', '<svg/>'), ('s01', 'second thing', 'b', '<svg/>'), ('s02', 'nowhere', 'c', '<svg/>')]")
        s = self.make(id, 'board')
        r = s['result']
        self.assertEqual([(x['scene'], x['what']) for x in r['shots']], [('s01', 'a'), ('s01', 'b'), ('s02', 'text only'), ('s03', 'text only')])
        self.assertTrue(any('nowhere' in w for w in r['warnings']))
        self.assertEqual((r['shots'][0]['first'], r['shots'][-1]['last'], len(r['scenes'])), (1, r['total'], 3))
        for x, y in zip(r['shots'], r['shots'][1:]):
            self.assertEqual(x['last'] + 1, y['first'])
        self.assertEqual(self.ask('GET', f'/media/{id}/results/{r["key"]}/001.svg')[0], 200)
        self.do('approve', project=id, step='board', key=s['key'], on=True)
        parts, h = self.text(id)                                            # one sentence changes: only that scene is spoken again
        parts[1]['lines'][0][0] = 'Another text for this one.'
        self.do('film_text', project=id, hash=h, data={'parts': parts})
        self.do('film_text', 409, project=id, hash=h, data={'parts': parts})
        self.assertEqual(self.step(id, 'board')['state'], 'outdated')
        j = wait(self.do('run', project=id, step='board')['job'])
        self.assertEqual([p['status'] for p in j['phases']][:3], ['kept', 'done', 'kept'], j.get('error'))
        self.assertEqual(self.do('note', project=id, step='board', text='x', result=self.step(id, 'board')['key'], frame=3)['shot'], 'One: a')

    def test_scenes_become_one_video(self):
        id = self.film()
        for n in (1, 2, 3):                                                 # the stand-in for Blender always makes 12 frames: ask for a text of that length
            f = TMP / 'videos' / id / f'scenes/s0{n}/script.json'
            d = json.loads(f.read_text())
            d['lines'] = [[d['lines'][0][0], .05, .1]]
            f.write_text(json.dumps(d))
        self.do('run', 400, project=id, step='final')
        s = self.make(id, 'draft')
        r = s['result']
        self.assertEqual((r['total'], [(x['id'], x['first'], x['last']) for x in r['scenes']]), (36, [('s01', 1, 12), ('s02', 13, 24), ('s03', 25, 36)]))
        self.assertEqual((r['shots'][2]['name'], r['shots'][2]['first'], len(r['shots'])), ('Two: A', 13, 6))
        f = TMP / 'videos' / id / '.studio/results' / r['key'] / 'draft.mp4'
        n = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames,width,height', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout.strip().strip(',')
        self.assertEqual(n, '960,540,36')
        self.do('approve', project=id, step='draft', key=s['key'], on=True)
        g = TMP / 'videos' / id / 'scenes/s02/scene.py'                     # one scene changes: only its frames are made again
        g.write_text(g.read_text() + '\n# ODD 3\n')
        self.assertEqual(self.step(id, 'draft')['state'], 'outdated')
        self.assertTrue(any('Two' in w and 'scene.py' in w for w in self.step(id, 'draft')['why']), self.step(id, 'draft')['why'])
        j = wait(self.do('run', project=id, step='draft')['job'])
        st = {p['label']: p['status'] for p in j['phases']}
        self.assertEqual((j['status'], st['One'], st['Two'], st['Three']), ('done', 'kept', 'done', 'kept'), j.get('error'))
        f = TMP / 'videos' / id / 'scenes/s01/script.json'                  # a scene that does not fill its time must not get in
        d = json.loads(f.read_text())
        d['lines'][0][2] = 2
        f.write_text(json.dumps(d))
        j = wait(self.do('run', project=id, step='draft')['job'])
        self.assertIn('needs exactly', j.get('error') or '')

    def test_which_program_draws(self):
        id = self.film()
        d = TMP / 'videos' / id / 'scenes/s02'
        self.do('settings', project=f'{id}--s02', values={'engine': 'three'})
        self.assertEqual(self.view(f'{id}--s02')['settings']['engine'], 'blender', 'nothing there that three.js could draw')
        shutil.copy2(REPO / 'app/starter_scene.js', d / 'scene.js')
        self.assertEqual(self.view(f'{id}--s02')['settings']['engine'], 'three')
        self.do('settings', project=f'{id}--s02', values={'engine': None})
        self.assertEqual(self.view(f'{id}--s02')['settings']['engine'], 'blender')
        self.do('settings', project=id, values={'engine': 'three'})
        parts, h = self.text(id)
        self.do('film_text', project=id, hash=h, data={'parts': [*parts, {'id': None, 'title': 'New', 'lines': [['a', .5]]}]})
        self.assertTrue((TMP / 'videos' / id / 'scenes/s04/scene.js').is_file())
        v = self.view(f'{id}--s04')['versions']
        self.do('save_version', project=f'{id}--s04')
        self.assertIn('scene.js', os.listdir(TMP / 'videos' / id / 'scenes/s04/.studio/versions/v0001/files'))

    def test_time_left_of_a_film(self):
        from app.server import eta
        ph = lambda i, st, **k: {'id': f'frames-x--s0{i}', 'status': st, 'expect': None, **k}
        j = {'frames': {'done': 50, 'total': 100, 'rate': .1}, 'phases': [ph(1, 'done', started=100, ended=112), ph(2, 'running', started=112), ph(3, 'todo'), ph(4, 'todo')]}
        self.assertEqual(eta(j), 29, '50 frames here, two more scenes like the first')
        self.assertIsNone(eta({**j, 'phases': j['phases'][1:]}), 'nothing to go by yet')

    def test_characters_in_scene_js(self):
        from app.project import cast_in
        self.assertEqual(cast_in("import { use, light } from 'kit'\nconst MAN = await use('stickman')"), ['stickman'], 'the import from the kit is enough, no other word is needed')
        self.assertEqual(cast_in("import { light } from 'kit'\nuse('stickman')"), [])

    def test_scenes_come_and_go(self):
        id = self.film()
        parts, h = self.text(id)
        self.do('film_text', 400, project=id, hash=h, data={'parts': [{**parts[0], 'lines': []}, *parts[1:]]})
        self.do('film_text', 400, project=id, hash=h, data={'parts': [*parts, {'id': 's09', 'title': 'x', 'lines': [['y', 1]]}]})
        self.do('film_text', project=id, hash=h, data={'parts': [parts[2], {**parts[0], 'lines': parts[0]['lines'] + parts[1]['lines']}]})
        self.assertEqual([s['id'][-3:] for s in self.view(id)['scenes']], ['s03', 's01'])
        self.assertTrue(any(p.name.startswith(f'{id}--s02') for p in (TMP / '.studio/trash').iterdir()))
        n = self.view(id)['versions'][0]['n']
        self.do('restore', project=id, n=n)
        self.assertEqual([s['title'] for s in self.view(id)['scenes']], ['One', 'Two', 'Three'])
        self.do('delete', 400, project=f'{id}--s01')
        self.assertNotIn('script', [s['id'] for s in self.view(f'{id}--s01')['steps']])
        self.do('script', 400, project=f'{id}--s01', hash='x', data={'lines': [['a', 1]]})
        self.make(f'{id}--s01', 'stills')
        self.do('delete', project=id)

    def test_video_becomes_a_film(self):
        id = self.new('explainer', voice=False)
        self.do('to_film', project=id)
        v = self.view(id)
        self.assertEqual((v['kind'], len(v['scenes']), len(self.text(id)[0][0]['lines'])), ('film', 1, 1))
        self.assertIn("/../../../../kit'", (TMP / 'videos' / id / 'scenes/s01/scene.py').read_text())
        self.make(id, 'board')
        self.do('to_film', 400, project=id)
        self.do('defaults', values={'engine': 'three'})
        try:
            id = self.new('explainer', voice=False)
            self.assertEqual([(TMP / 'videos' / id / f).is_file() for f in ('scene.js', 'scene.py')], [True, False])
            self.assertEqual(self.view(id)['settings']['engine'], 'three')
            self.do('to_film', project=id)
            self.assertTrue((TMP / 'videos' / id / 'scenes/s01/scene.js').is_file())
        finally:
            self.do('defaults', values={'engine': 'blender'})

    def test_cast(self):
        shutil.copytree(REPO / 'cast', TMP / 'cast', ignore=shutil.ignore_patterns('.studio', 'build', 'audio', 'out', '__pycache__'), dirs_exist_ok=True)
        m, a, b = self.new('cast', what='object'), self.new('explainer', voice=False), self.new('explainer', voice=False)
        for v in (a, b):
            f = TMP / 'videos' / v / 'scene.py'
            f.write_text(f.read_text() + f"\nfrom cast import use; X = use('{m}')\n")
        s = self.make(a, 'stills')
        self.make(b, 'stills')
        self.do('approve', project=a, step='stills', key=s['key'], on=True)
        self.assertEqual(self.view(a)['cast'][0]['n'], 1)
        for bad in ({'size': 1}, {'color': [1, 2, 0]}, {'color': 'red'}, {'nope': 1}):
            self.do('controls', 400, project=m, values=bad)
        self.do('controls', project=m, values={'size': 80})
        self.assertEqual((self.step(a, 'stills')['state'], self.step(b, 'stills')['state']), ('approved', 'outdated'), 'approved keeps the old one, the other follows')
        self.assertEqual({u['id']: u['old'] for u in self.view(m)['member']['used']}, {a: True, b: False})
        self.assertEqual(self.do('cast_update', member=m, videos=[a, b])['updated'], 1)
        self.assertEqual(self.step(a, 'stills')['state'], 'outdated')
        self.do('cast_keep', project=a, member=m)
        self.assertEqual(self.step(a, 'stills')['state'], 'approved')
        self.do('approve', project=a, step='stills', key=s['key'], on=False)
        self.assertEqual(self.step(a, 'stills')['state'], 'outdated', 'nothing approved any more: follows the newest')
        self.do('delete', 400, project=m)
        self.make(m, 'stills')


class Story(Api):
    """Types of scripts, the plan, the shot list, and what comes out of it."""
    for name in [n for n in dir(Api) if n.startswith('test_')]:
        locals()[name] = None
    del name

    def begun(self, kind='explainer', type='story', seconds=30):
        Story.n = getattr(Story, 'n', 0) + 1
        id = f'story{Story.n}'
        self.do('create', id=id, kind=kind, title=id, voice=False, type=type, seconds=seconds)
        return id

    def plan(self, id):
        v = self.view(id)['story']
        d = {**v['data'], 'idea': 'A cube falls.', 'beats': [{'id': b, 'what': 'x', 'change': 'y', 'link': 'but'} for b in ('want', 'try', 'turn', 'payoff')]}
        return self.do('story', project=id, hash=v['hash'], data=d)['hash']

    LINES = [['He looks at it.', .4, {'beat': 'want', 'shots': [{'see': 'a', 'size': 'wide'}, {'name': 'two', 'see': 'b', 'at': 'at it', 'sound': 'rip .1, wind 0-1 soft'}]}], ['', 1, {'shots': [{'see': 'c', 'cut': 'smash', 'sound': 'thud', 'music': 'stop'}]}]]

    def test_types(self):
        from app.story import TYPES, beats_of, new_story
        for k, t in TYPES.items():
            for b in ('beats', 'short'):
                self.assertEqual(sum(x[2] for x in t[b] or [[0, 0, 100]]), 100, (k, b))
            self.assertEqual(len(t['brief']), 4)
        self.assertEqual((len(beats_of(new_story('story', 30))), len(beats_of(new_story('story', 120)))), (4, 6))
        self.do('create', 400, id='nope', kind='film', type='tragedy')

    def test_plan_and_gates(self):
        id = self.begun()
        self.assertEqual([s['id'] for s in self.view(id)['steps']], ['story', 'script', 'board', 'stills', 'preview', 'draft', 'test', 'final'])
        s = self.step(id, 'story')
        self.do('approve', 400, project=id, step='story', key=s['key'], on=True)            # nothing in it yet
        h = self.plan(id)
        self.do('story', 409, project=id, hash='older', data=self.view(id)['story']['data'])
        self.do('story', 400, project=id, hash=h, data={'type': 'story', 'seconds': 'long'})
        self.assertIn('pictures and cuts', self.step(id, 'board')['gate'])
        self.do('script', project=id, hash=self.view(id)['script']['hash'], data={'lines': self.LINES})
        self.assertIn('Story is not approved', self.step(id, 'board')['gate'])
        self.assertIn('Storyboard is not approved', self.step(id, 'draft')['gate'])
        self.do('run', 400, project=id, step='board')
        self.do('approve', project=id, step='story', key=self.step(id, 'story')['key'], on=True)
        r = self.make(id, 'board')['result']
        self.assertEqual([(x['name'], x.get('cut')) for x in r['shots']], [('shot1', None), ('two', None), ('shot2', 'smash')])
        self.assertEqual((r['shots'][0]['first'], r['shots'][-1]['last']), (1, r['total']))
        self.assertTrue((TMP / 'videos' / id / '.studio/results' / r['key'] / 'voice.wav').stat().st_size > 1000)
        self.do('approve', project=id, step='board', key=r['key'], on=True)
        self.assertIsNone(self.step(id, 'draft')['gate'])

    def test_bad_shots(self):
        id = self.begun()
        for bad in ({'shots': [{'see': 'a', 'sound': 'creek'}]}, {'shots': [{'see': 'a', 'cut': 'spin'}]}, {'shots': [{'see': 'a', 'space': 'moon'}]}, {'shots': [{'see': 'a', 'at': 'not in it'}]}, {'shots': [{'name': 'x'}, {'name': 'x'}]}, {'shots': 3}, {'oops': 1}):
            self.do('script', 400, project=id, hash=self.view(id)['script']['hash'], data={'lines': [['He looks.', .4, bad]]})
        self.do('script', 400, project=id, hash=self.view(id)['script']['hash'], data={'lines': [['', .4]]})

    def test_pictures_do_not_change_the_voice(self):
        from app.story import spoken
        a, b = json.loads(json.dumps(self.LINES)), json.loads(json.dumps(self.LINES))
        b[0][2]['shots'][0]['see'] = 'something else'
        self.assertEqual(spoken(a), spoken(b))
        b[0][0] = 'He looks away.'
        self.assertNotEqual(spoken(a), spoken(b))
        old = [['a', .4], ['b', .4, 2]]
        self.assertEqual(spoken(old), old)                                  # or every older video would have to be made again

    def test_film_with_shots(self):
        id = self.begun('film', 'story', 70)
        v = self.view(id)['script']
        self.do('film_text', project=id, hash=v['hash'], data={'parts': [{'id': 's01', 'title': 'One', 'lines': self.LINES}, {'id': None, 'title': 'Two', 'lines': self.LINES}]})
        d = {**self.view(id)['story']['data'], 'idea': 'x', 'beats': [{'id': b, 'what': 'x'} for b in ('want', 'try1', 'turn')]}
        self.do('story', project=id, hash=self.view(id)['story']['hash'], data=d)
        self.do('approve', project=id, step='story', key=self.step(id, 'story')['key'], on=True)
        r = self.make(id, 'board')['result']
        self.assertEqual([x['scene'] for x in r['shots']], ['s01'] * 3 + ['s02'] * 3)
        for x, y in zip(r['shots'], r['shots'][1:]):
            self.assertEqual(x['last'] + 1, y['first'])
        self.assertEqual(self.step(id, 'draft')['gate'], 'Storyboard is not approved yet')

    def test_hints(self):
        from app.story import new_story, script_hints
        self.assertIn('stops in the middle of a sentence', ' '.join(script_hints(new_story('story', 60), [[['The most peaceful moment of his', .1]]])))
        t = script_hints(new_story('story', 60), [[['Imagine if you fall at 2,000 kilometers per hour. ' * 5, .1]]])
        slow = ' '.join(script_hints(new_story('experiment', 120), [[['The shovel breaks.', 30]]]))
        self.assertIn('words a minute', slow)
        from app.story import check_story, story_hints
        s = {**new_story('story', 120), 'idea': 'x', 'beats': [{'id': 'want', 'what': 'The shovel breaks.', 'change': 'y', 'link': ''}]}
        self.assertIn('No reason given in Want', ' '.join(story_hints(check_story(s))))
        s['beats'][0]['why'] = 'Rock is harder.'
        self.assertNotIn('No reason', ' '.join(story_hints(check_story(s))))
        for w in ('Worn-out', 'picture', 'silence', 'shot list'):
            self.assertTrue(any(w in x for x in t), (w, t))

    def test_old_video_gets_a_story(self):
        a = self.new('explainer', voice=False)
        self.assertNotIn('story', self.view(a))
        self.do('story', project=a, hash='-', data={'type': 'eerie', 'seconds': 60})
        self.assertEqual(self.view(a)['steps'][0]['id'], 'story')
