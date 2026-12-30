"""python3 tests/real_cubes.py [NAME ..]      the whole way with the real Blender, but tiny: a cube, thumbnails, about 40 frames, few threads.
Works in a temporary folder, your videos are not touched. --keep leaves it there to look at."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KEEP = '--keep' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
TMP = Path(tempfile.mkdtemp(prefix='studio_cubes_'))
os.environ['STUDIO_ROOT'] = str(TMP)
sys.path.insert(0, str(REPO))
fails = []


def check(name, ok, more=''):
    print(('  ok    ' if ok else '  FAIL  ') + name + (f'   {more}' if more and not ok else ''), flush=True)
    if not ok:
        fails.append(name)


def sh(*cmd):
    from app.core import tool_env
    return subprocess.run(list(map(str, cmd)), capture_output=True, env=tool_env(), check=True).stdout


def colour(video, second):
    """Average colour of the middle of one picture."""
    d = sh('ffmpeg', '-v', 'error', '-ss', second, '-i', video, '-frames:v', '1', '-vf', 'crop=iw/6:ih/8,scale=1:1,format=rgb24', '-f', 'rawvideo', '-')
    return tuple(d)


def setup():
    for d in ('pipeline', 'kit', 'fonts', 'app', 'scripts', '.claude/skills/beat-synced-video'):
        shutil.copytree(REPO / d, TMP / d, ignore=shutil.ignore_patterns('__pycache__'))
    if (REPO / 'tools').is_dir():
        (TMP / 'tools').symlink_to(REPO / 'tools')
    for d in ('videos', 'music', '.studio'):
        (TMP / d).mkdir()
    (TMP / '.studio/settings.json').write_text(json.dumps(dict(wait_foreign=False, keep_awake=False, nice=19, threads=4)))
    # a kick on every beat, 120 BPM
    sh('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', "aevalsrc='.9*sin(2*PI*60*mod(t,.5))*exp(-18*mod(t,.5))+.0005*random(0)':s=44100:d=4", TMP / 'music/kick.wav')


def reel(id, **settings):
    """The built-in small music reel, with the test song and tiny pictures. 4 beats of 480 BPM = shots of half a second."""
    from app.project import Project, create
    from app.core import read_json, write_json
    p = create(id, 'reel', id)
    write_json(p.dir / 'reel.json', {**read_json(p.dir / 'reel.json'), 'music': dict(file='music/kick.wav', bpm=480),
               'settings': {**dict(width=270, height=480, stills_samples=2, stills_percent=50, draft_samples=2, final_samples=4, grain=0), **settings}})
    return Project(id)


def run(id, step, **k):
    from app import jobs
    from app.project import Project
    j = jobs.start(id, step, **k)
    end = time.time() + 180
    while time.time() < end:
        s = jobs.load(j)
        if s['status'] not in jobs.ACTIVE:
            break
        time.sleep(.2)
    check(f'{id}: {step} done', s['status'] == 'done', s.get('error', s['status']))
    if s['status'] != 'done':
        print((jobs.job_dir(j) / 'log.txt').read_text()[-1500:])
        return None, None, s
    p = Project(id)
    r = p.result(s['result'])
    print(f'        {r["seconds"]} s, {r.get("rate")} s per frame')
    return r, p.result_dir(r['key']), s


def video(id, r, d, name, w, h, fps, n, colours=True):
    v = json.loads(sh('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_frames,duration,color_space,color_range,pix_fmt', '-of', 'json', d / name))['streams']
    pic, snd = next(x for x in v if x['codec_type'] == 'video'), next((x for x in v if x['codec_type'] == 'audio'), None)
    got = (pic['width'], pic['height'], pic['r_frame_rate'], int(pic['nb_frames']))
    check(f'{id}: {name} is {w}x{h}, {fps} fps, {n} frames', got == (w, h, f'{fps}/1', n), got)
    check(f'{id}: {name} sound is as long as the picture', bool(snd) and abs(float(snd['duration']) - n / fps) < .06, snd)
    check(f'{id}: {name} has the colours of HD video', (pic.get('color_space'), pic.get('color_range'), pic['pix_fmt']) == ('bt709', 'tv', 'yuv420p'), pic)
    if colours:
        for i, c in enumerate('red green blue'.split()):
            rgb = colour(d / name, .5 * i + .2)
            check(f'{id}: {name} shot {i + 1} shows the {c} cube', max(rgb) == rgb[i] and max(rgb) > 40, rgb)


def portrait():
    p = reel('portrait')
    r, d, _ = run(p.id, 'preview')
    if r:
        video(p.id, r, d, 'preview.mp4', 66, 120, 30, 45)
        check('portrait: beat check passes', r.get('beat', {}).get('ok') is True, r.get('beat'))
    r, d, _ = run(p.id, 'stills')
    if r:
        check('portrait: one still per shot', len(r['files']) == 3, r['files'])
    r, d, _ = run(p.id, 'stills', frames=[2, 40])
    if r:
        check('portrait: chosen frames', r['files'] == ['0002.jpg', '0040.jpg'], r['files'])
    from app import jobs
    from app.core import StudioError
    try:
        jobs.start(p.id, 'final')
        check('portrait: final waits for the approved draft', False)
    except StudioError:
        check('portrait: final waits for the approved draft', True)
    r, d, _ = run(p.id, 'draft')
    if r:
        video(p.id, r, d, 'draft.mp4', 134, 240, 30, 45)
        p.approve('draft', r['key'], True)
    run(p.id, 'test')
    r, d, s = run(p.id, 'final')
    if r:
        video(p.id, r, d, 'final.mp4', 270, 480, 30, 45)
        check('portrait: the final keeps the test frames', s['frames']['before'] == 3, s['frames'])
        check('portrait: easy copy in out/', (p.dir / 'out/final_blender.mp4').is_file())


def wide():
    p = reel('wide', width=480, height=270, fps=24, preview_look='lit', final_format='jpg', grain=5)
    r, d, _ = run(p.id, 'preview')
    if r:
        video(p.id, r, d, 'preview.mp4', 120, 66, 24, 36)
    r, d, _ = run(p.id, 'draft')
    if r:
        video(p.id, r, d, 'draft.mp4', 240, 134, 24, 36)


def square():
    p = reel('square', width=256, height=256, fps=60)
    r, d, _ = run(p.id, 'draft')
    if r:
        video(p.id, r, d, 'draft.mp4', 128, 128, 60, 90)
        check('square: beat check passes', r.get('beat', {}).get('ok') is True, r.get('beat'))


def silent():
    """Explainer without a voice, from the built-in starter."""
    from app.project import create
    p = create('silent', 'explainer', 'Silent', voice=False)
    s = json.loads((p.dir / 'script.json').read_text())
    s.update(lines=[['A cube turns.', .2]], music='music/kick.wav')
    (p.dir / 'script.json').write_text(json.dumps(s))
    j = json.loads((p.dir / 'reel.json').read_text())
    j['settings'] = dict(width=270, height=480, draft_samples=2)
    (p.dir / 'reel.json').write_text(json.dumps(j))
    r, d, _ = run(p.id, 'mix')
    r, d, _ = run(p.id, 'draft')
    if r:
        video(p.id, r, d, 'draft.mp4', 134, 240, 30, r['total'], colours=False)


def changed():
    """After a change only the frames where it shows are rendered, and the picture is the same as if all were."""
    from app.project import Project
    p = reel('changed')
    r, d, s = run('changed', 'draft')
    f = p.dir / 'scripts/scene.py'
    text = f.read_text()
    hide = """
import bpy
c = bpy.data.objects['CUBE1']                                             # only there in the middle
for fr, k in ((1, 0), (14, 0), (15, 1), (30, 1), (31, 0)):
    c.scale = (k, k, k); c.keyframe_insert('scale', frame=fr)
for l in c.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for q in l.keyframe_points: q.interpolation = 'CONSTANT'
"""
    at = text.rindex('bpy.ops.wm.save_as_mainfile') if 'bpy.ops.wm.save_as_mainfile' in text else len(text)
    at = text.rfind('\n', 0, at) + 1
    for more in ('', "bpy.data.materials['cube1'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .11\n"):
        f.write_text(text[:at] + hide + more + text[at:])
        r, d, s = run('changed', 'draft')
        if not r:
            return
    n = r['total']
    check('changed: only the middle was rendered again', n - 16 - 3 <= s['frames']['before'] <= n - 16, s['frames'])
    d = Project('changed').frame_dir('draft')
    keep = TMP / 'kept'
    shutil.copytree(d, keep)
    r, _, s = run('changed', 'draft', force=True, fresh=True)
    check('changed: fresh renders all', s['frames']['before'] == 0, s['frames'])
    from app.core import tool_env
    t = subprocess.run(['ffmpeg', '-v', 'error', '-i', keep / '%04d.jpg', '-i', d / '%04d.jpg', '-lavfi', 'psnr=stats_file=-', '-f', 'null', '-'], capture_output=True, text=True, env=tool_env()).stdout
    worst = min(float(x.split('psnr_avg:')[1].split()[0]) for x in t.splitlines() if 'psnr_avg' in x)
    check('changed: kept frames look like freshly rendered ones', worst > 38, worst)


def film():
    """Two scenes, one drawn by Blender and one by three.js, joined to one video without a lost or doubled frame."""
    from app.core import read_json, write_json
    from app.project import Project, create
    p = create('film', 'film', 'film', voice=False)
    write_json(p.dir / 'reel.json', {**read_json(p.dir / 'reel.json'), 'settings': dict(width=480, height=270, draft_samples=2, draft_percent=100)})
    one = Project('film').scenes()[0]
    Project('film').save_text([dict(id=one.id.split('--')[1], title='One', lines=[['a', .117, .5]]), dict(id=None, title='Two', lines=[['b', .083, .6]])], {})
    for c, col in zip(Project('film').scenes(), ('(.8, .02, .02)', "'#1030ff'")):
        three = c.id.endswith('s02')
        if three:
            shutil.copy2(REPO / 'app/starter_scene.js', c.dir / 'scene.js')
            (c.dir / 'scene.py').unlink()
        f = c.dir / ('scene.js' if three else 'scene.py')
        f.write_text(f.read_text().replace("'#e07a2c'" if three else '(.75, .3, .05)', col))
        if three:                                                          # an arm that sticks in the cube: has to be found
            f.write_text(f.read_text().replace('import { box,', 'import { tube, group, box,').replace('  const shots', "  tube('elbL rod', [-2, 0, 1], [0, 0, 1], .05, mat('arm', '#1030ff'), group('him'))\n  const shots"))
    r, d, _ = run('film', 'draft')
    if r:
        n = r['total']
        check('film: 26 + 28 frames', [x['last'] - x['first'] + 1 for x in r['scenes']] == [26, 28], r['scenes'])
        video('film', r, d, 'draft.mp4', 480, 270, 30, n, colours=False)
        a, b = colour(d / 'draft.mp4', 25 / 30 - .01), colour(d / 'draft.mp4', 26 / 30 - .01)
        check('film: the cut is on the exact frame', a[0] > a[2] and b[2] > b[0], (a, b))
        found = [w for w in r['warnings'] if 'goes through part' in w]
        check('film: the arm in the cube is found, with its second in the film', len(found) == 1 and .85 < float(found[0].split(' at ')[1].split(' s')[0]) < 1.85, r['warnings'])
        check('film: enlarged pictures are there', (Project('film').scenes()[1].dir / 'build/look.jpg').is_file())
        check('film: both programs drew', r['engine'] == 'mixed', r['engine'])


ALL = dict(film=film, changed=changed, portrait=portrait, wide=wide, square=square, silent=silent)
if __name__ == '__main__':
    t = time.time()
    try:
        setup()
        for n in ONLY or ALL:
            ALL[n]()
    finally:
        print(f'{"FAILED: " + "; ".join(fails) if fails else "all good"}   {time.time() - t:.0f} s' + (f'   {TMP}' if KEEP else ''))
        if not KEEP:
            shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(bool(fails))
