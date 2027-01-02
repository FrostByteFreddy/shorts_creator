"""./studio                      open the web page (keeps running in this terminal)
./studio serve [--port N] [--no-browser]
./studio list                 all videos and what is next
./studio status VIDEO         steps, results, open notes
./studio run VIDEO STEP [--frames f,f] [--force] [--fresh] [--no-wait]
./studio stop [VIDEO | JOB]   stop what is running or waiting, finished frames are kept
./studio notes VIDEO          open feedback of the user, with the picture it belongs to
./studio wait VIDEO           waits until the user sends feedback, then prints it
./studio working VIDEO NOTE   tell the page you are on it
./studio reply VIDEO NOTE "what you changed"
./studio save VIDEO ["name"]  save the current files as a version
./studio versions VIDEO       |   ./studio restore VIDEO N
./studio new VIDEO car|reel|explainer|film [--title T] [--from OTHER] [--no-voice] [--type story|experiment|mystery|explainer|documentary|eerie|wildlife|product|reel] [--seconds N]      car = the RS6, reel = small starter with cubes
./studio check VIDEO          what a program can say about story and script: silence, rhythm, cuts, sounds, numbers
./studio sounds               sounds a shot can have
./studio find VIDEO photo|audio "WORDS"      free photos and recordings, a list with licences
./studio get VIDEO photo|audio NAME NUMBER   one from that list -> videos/VIDEO/material/
./studio get VIDEO map|satellite NAME LAT LON KM   |   ./studio get VIDEO world NAME W S E N
./studio review VIDEO [NAME]  agy and codex rate the newest draft with the 50 rules of docs/rating_rules.md, and say what became of the old faults in faults.json
./studio compare VIDEO OLD NEW two rounds against each other, blind and in both orders. Only a clear win counts
./studio viewer VIDEO [NAME]  a fresh viewer answers the questions in quiz.json: does one understand the film?
./studio delete VIDEO         moves it to .studio/trash"""
import argparse, os, subprocess, sys, time
from . import feedback, jobs, story
from .core import ROOT, StudioError
from .project import READ, TEXT, Project, all_ids, create, delete, differences


def span(s):
    s = round(s)
    return f'{s} s' if s < 90 else f'{s // 60} min' if s < 5400 else f'{s // 3600} h {s % 3600 // 60} min'


def bar(done, total, width=24):
    n = int(width * done / total) if total else 0
    return '█' * n + '░' * (width - n)


def counted(j):                                                           # until rendering starts, 'frames' only holds the wished frame numbers
    return j['frames'] if isinstance(j.get('frames'), dict) else None


def line(j):
    fr, ph = counted(j), next((x for x in j.get('phases', []) if x['id'] == j.get('phase')), None)
    if j['status'] == 'waiting':
        return j.get('waiting', 'waiting')
    if ph and ph['id'].startswith('frames') and fr:
        left = f', about {span((fr["total"] - fr["done"]) * fr["rate"])} left' if fr.get('rate') and fr.get('measured') else ''
        return f'{bar(fr["done"], fr["total"])} {fr["done"]}/{fr["total"]} frames{left}'
    return ph['label'] if ph else j['status']


def follow(id):
    """Show progress until the job ends. Ctrl+C only stops watching."""
    old, tty = '', sys.stdout.isatty()
    try:
        while True:
            j = jobs.load(id)
            t = line(j)
            if j['status'] not in jobs.ACTIVE:
                break
            if tty:
                print(f'\r\033[K{t}', end='', flush=True)
            elif t != old and (not counted(j) or j['frames']['done'] % 25 == 0 or not j['phase'].startswith('frames')):
                print(t, flush=True)
            old = t
            time.sleep(.5)
    except KeyboardInterrupt:
        print(f'\nStill running. Stop it with: ./studio stop {id}')
        return 0
    if tty:
        print('\r\033[K', end='')
    for c in j.get('checks', []):
        print('CHECK', c)
    for w in j.get('warnings', []):
        print('WARNING', w)
    if j['status'] != 'done':
        print(f'{j["label"]} {j["status"]}: {j.get("error", "stopped by you, finished frames are kept")}\nlog: {jobs.job_dir(id) / "log.txt"}')
        return 1
    p = Project(j['project'], j.get('engine'))
    r = p.result(j['result'])
    for f in (r or {}).get('files', []):
        print('file:', os.path.relpath(p.result_dir(r['key']) / f, ROOT))
    if r and r.get('estimate'):
        print(f'one frame {r["rate"]:.1f} s, the whole final about {span(r["estimate"])}')
    return 0


def note_picture(p, i, r):
    """The file a note is about. From a video the marked frame is cut out, so there is a picture to look at."""
    d = p.result_dir(r['key'])
    if not r['files']:
        return d
    f = d / r['files'][0]
    if i.get('frame') is None:
        return f
    if f.suffix == '.mp4':
        pic = p.dir / '.studio/notes' / f'{i["id"]}.jpg'
        pic.parent.mkdir(parents=True, exist_ok=True)
        at = (i['frame'] - ((r.get('shots') or [{}])[0].get('first') or 1) + .5) / (r.get('fps') or p.set['fps'])
        ok = pic.exists() or subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{at:.3f}', '-i', str(f), '-frames:v', '1', '-update', '1', str(pic)], stdin=subprocess.DEVNULL, env=jobs.tool_env()).returncode == 0
        return pic if ok and pic.exists() else f
    card = next((s['file'] for s in r.get('shots') or [] if s.get('file') and s['first'] <= i['frame'] <= s['last']), None)
    if card:
        return d / card
    pic = d / f'{i["frame"]:04d}{f.suffix}'
    return pic if pic.exists() else f


def show_notes(p, status=('open', 'working')):
    items = [i for i in feedback.notes(p) if i['status'] in status]
    if not items:
        print('no open notes')
    for i in items:
        where = f'frame {i["frame"]}' if i.get('frame') is not None else ''
        if where and i['step'] in ('voice', 'mix', 'board'):
            where = f'{(i["frame"] - 1) / p.set["fps"]:.1f} s into the sound'
        if i.get('shot'):
            where += f' (shot {i["shot"]})'
        if i.get('pin'):
            where += f' at {i["pin"][0]:.0%} from the left, {i["pin"][1]:.0%} from the top'
        print(f'[{i["id"]}] {TEXT[i["step"]][0]}, version {i.get("version")}{", " + where if where else ""}\n    {i["text"]}')
        r = p.result(i['result']) if i.get('result') else None
        if r:
            print('    picture:', os.path.relpath(note_picture(p, i, r), ROOT))
        for x in i['replies']:
            print(f'    {x["who"]}: {x["text"]}')
    return items


def status(p):
    print(f'{p.title}  ({p.id}, {p.kind}, {p.set["width"]}x{p.set["height"]}, {p.set["fps"]} fps, {p.set["engine"]})  version {p.head()}')
    for m in p.missing():
        if not m['ok']:
            print('  MISSING', m['path'], '-', m.get('how') or m.get('fetch', ''))
    for s in p.step_ids():
        r, all_ = p.result(p.result_key(s)), p.results(s)
        word = 'approved' if r and r.get('approved') else 'ready to look at' if r else 'outdated' if all_ else 'to read' if s in READ else 'not made yet'
        why = differences(all_[-1]['inputs'], p.inputs(s))[:3] if all_ and not r else []
        print(f'  {TEXT[s][0]:12} {word}' + (f'  ({"; ".join(why)})' if why else ''))


def main(argv):
    if argv and argv[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return 0
    cmd, rest = (argv[0], argv[1:]) if argv else ('serve', [])
    a = argparse.ArgumentParser(prog=f'./studio {cmd}')
    if cmd == 'serve':
        a.add_argument('--port', type=int, default=4173)
        a.add_argument('--no-browser', action='store_true')
        o = a.parse_args(rest)
        from .server import serve
        return serve(o.port, not o.no_browser)
    if cmd == 'list':
        for i in all_ids():
            p = Project(i)
            todo = next((s for s in p.step_ids() if not (p.result(p.result_key(s)) or {}).get('approved')), None)
            print(f'{i:28} {p.kind:10} {"next: " + TEXT[todo][0] if todo else "finished"}')
        return 0
    if cmd == 'stop':
        a.add_argument('job', nargs='?')
        o = a.parse_args(rest)
        run = jobs.active()
        pick = [j for j in run if o.job in (None, j['id'], j['project'])]
        if not pick:
            raise StudioError('Nothing is running.' if not run else f'{o.job} is not running. Running or waiting: ' + ', '.join(f'{j["project"]} {j["label"]} ({j["id"]})' for j in run))
        if not o.job and len(run) > 1:
            raise StudioError('Several jobs, say which video: ' + ', '.join(f'{j["project"]} {j["label"]} ({j["id"]})' for j in run))
        for j in pick:
            jobs.stop(j['id'])
        end = time.time() + 25                                             # only say "stopped" once it is true
        while time.time() < end and any(jobs.load(j['id'])['status'] in jobs.ACTIVE for j in pick):
            time.sleep(.2)
        left = [j for j in pick if jobs.load(j['id'])['status'] in jobs.ACTIVE]
        for j in pick:
            print(f'{j["project"]} {j["label"]}: ' + ('still stopping' if j in left else 'stopped, finished frames are kept'))
        if left:
            return 1
        return 0
    if cmd in ('compare', 'viewer') and rest:                              # blind: which round is better. Does a viewer understand it
        return subprocess.run([sys.executable, str(ROOT / f'pipeline/{cmd}.py'), str(Project(rest[0]).dir), *rest[1:]]).returncode if cmd == 'viewer' or len(rest) == 3 else print('./studio compare VIDEO OLD NEW') or 1
    if cmd == 'review' and rest:                                           # both reviewers rate the newest draft: pipeline/review.py
        return subprocess.run([sys.executable, str(ROOT / 'pipeline/review.py'), str(Project(rest[0]).dir), *rest[1:]]).returncode
    if cmd in ('find', 'get'):                                             # photos, recordings, maps: pipeline/fetch.py
        if len(rest) < 3:
            from runpy import run_path
            print(run_path(str(ROOT / 'pipeline/fetch.py'))['__doc__'])
            return 1
        return subprocess.run([sys.executable, str(ROOT / 'pipeline/fetch.py'), str(Project(rest[0]).dir), cmd, *rest[1:]]).returncode
    a.add_argument('video')
    if cmd == 'run':
        a.add_argument('step')
        a.add_argument('--frames')
        a.add_argument('--force', action='store_true')
        a.add_argument('--fresh', action='store_true')
        a.add_argument('--no-wait', action='store_true')
        o = a.parse_args(rest)
        try:
            frames = [int(x) for x in o.frames.split(',')] if o.frames else None
        except ValueError:
            raise StudioError('--frames needs numbers like 100,700,1500')
        why = Project(o.video).gate(o.step) if not o.force else None
        if why:
            raise StudioError(f'{why}. The user approves it on the page, open it with ./studio')
        id = jobs.start(o.video, o.step, os.environ.get('ENGINE') or None, frames, o.force, o.fresh)
        print('job', id, flush=True)
        return 0 if o.no_wait else follow(id)
    if cmd == 'sounds':
        for k, v in story.SOUNDS.items():
            print(f'{k:10} {v[0]}{", goes on for a while" if v[2:] else ""}')
        return 0
    if cmd == 'new':
        a.add_argument('kind', nargs='?', default='explainer')
        a.add_argument('--title', default='')
        a.add_argument('--from', dest='source')
        a.add_argument('--no-voice', action='store_true')
        a.add_argument('--type')
        a.add_argument('--seconds', type=float)
        o = a.parse_args(rest)
        print('made videos/' + create(o.video, o.kind, o.title, o.source, not o.no_voice, plan=story.new_story(o.type, o.seconds) if o.type else None).id)
        return 0
    if cmd in ('working', 'reply'):
        a.add_argument('note')
    if cmd == 'reply':
        a.add_argument('text')
    if cmd == 'save':
        a.add_argument('name', nargs='?')
    if cmd == 'restore':
        a.add_argument('n', type=int)
    if cmd not in ('status', 'notes', 'wait', 'working', 'reply', 'save', 'versions', 'restore', 'delete', 'check'):
        print(__doc__)
        return 1
    o = a.parse_args(rest)
    p = Project(o.video)
    if cmd == 'delete':
        print('moved to', delete(o.video))
    elif cmd == 'check':
        from .server import project_view
        v = project_view(p.id)
        if not p.story:
            print('This video was begun without a type of script. Set one on the page: menu Image, Begin with a Story.')
        for name, k in (('Story', (v.get('story') or {}).get('hints')), ('Script', v.get('script_hints'))):
            for h in k or []:
                print(f'{name}: {h}')
    elif cmd == 'status':
        status(p)
        show_notes(p)
    elif cmd == 'notes':
        show_notes(p)
    elif cmd == 'wait':
        try:
            while not any(i['status'] == 'open' for i in feedback.notes(p)):
                feedback.listen(p)
                time.sleep(2)
        finally:
            feedback.listen(p, False)
        show_notes(p)
    elif cmd == 'working':
        feedback.set_status(p, o.note, 'working')
    elif cmd == 'reply':
        with p.lock():
            n = p.snapshot()
        feedback.reply(p, o.note, o.text)
        print(f'answered, the files are version {n}')
    elif cmd == 'save':
        with p.lock():
            n = p.snapshot(o.name)
        if o.name:
            p.name_version(n, o.name)
        print('version', n)
    elif cmd == 'versions':
        for v in p.versions():
            print(f'{"*" if v["n"] == p.head() else " "} {v["n"]:3}  {time.strftime("%Y-%m-%d %H:%M", time.localtime(v["made"]))}  {v.get("note") or ", ".join(v["changed"][:4]) or "first version"}')
    elif cmd == 'restore':
        print(f'version {o.n} is back. What you had before is version {p.restore(o.n)}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except StudioError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    except BrokenPipeError:
        sys.exit(1)
