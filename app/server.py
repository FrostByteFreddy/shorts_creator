"""The web server. Only reachable from this PC, and only with the key that ./studio puts into the link."""
import hashlib, hmac, json, mimetypes, os, re, secrets, shutil, subprocess, sys, threading, time, unicodedata, webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from . import feedback, jobs, story, voices
from . import settings as st
from .core import ROOT, STATE, FileLock, StudioError, disk_use, file_hash, now, read_json, sync, tool_version, write_json, write_text
from .project import ORDER, READ, TEXT, Project, all_ids, cast_ids, check_values, control_values, create, delete, differences, to_film, used_in

WEB = Path(__file__).parent / 'web'
AUDIO = {'.wav', '.mp3', '.flac', '.m4a', '.ogg', '.aac'}
MEDIA = {'.jpg', '.png', '.svg', '.mp4', '.wav'} | AUDIO


def load_key():
    f = STATE / 'key'
    try:
        k = f.read_text().strip()
        if len(k) >= 32:
            return k
    except FileNotFoundError:
        pass
    STATE.mkdir(exist_ok=True)
    k = secrets.token_urlsafe(32)
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as x:
        x.write(k)
    return k


# ---------------------------------------------------------------- what the page shows
class Monitor:
    """GPU, CPU, memory, disk. Only measured while a page is open."""

    def __init__(self):
        self.data, self.asked, self.cpu = {}, 0, None
        threading.Thread(target=self.loop, daemon=True).start()

    def get(self):
        self.asked = time.time()
        return self.data

    def loop(self):
        while True:
            if time.time() - self.asked < 15:
                try:
                    self.data = self.measure()
                except Exception as e:                                     # numbers are nice to have, never a reason to stop
                    self.data = {'error': str(e)}
            time.sleep(2)

    def measure(self):
        d = shutil.disk_usage(ROOT)
        out = dict(disk=dict(free=d.free, total=d.total), cores=os.cpu_count(), load=round(os.getloadavg()[0], 1), foreign=jobs.foreign_renders())
        if shutil.which('nvidia-smi'):
            q = subprocess.run(['nvidia-smi', '--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5).stdout.splitlines()
            if q:
                v = [x.strip() for x in q[0].split(',')]
                num = lambda x: float(x) if re.fullmatch(r'[\d.]+', x) else None
                out['gpu'] = dict(name=v[0], use=num(v[1]), mem=num(v[2]), mem_total=num(v[3]), temp=num(v[4]), watt=num(v[5]))
        if os.path.exists('/proc/stat'):
            a = [int(x) for x in Path('/proc/stat').read_text().split('\n', 1)[0].split()[1:9]]
            t, idle = sum(a), a[3] + a[4]
            if self.cpu and t > self.cpu[0]:
                out['cpu'] = round(100 * (1 - (idle - self.cpu[1]) / (t - self.cpu[0])))
            self.cpu = (t, idle)
            m = {l.split(':')[0]: int(l.split()[1]) * 1024 for l in Path('/proc/meminfo').read_text().splitlines() if ':' in l}
            out['ram'] = dict(used=m['MemTotal'] - m['MemAvailable'], total=m['MemTotal'])
        return out


def eta(j):
    """Seconds left, only from times measured on this PC. None = not known."""
    left, sure = 0, True
    fr = j.get('frames')
    drawn = [x['ended'] - x['started'] for x in j.get('phases', []) if x['id'].startswith('frames-') and x['status'] == 'done' and x.get('started') and x.get('ended')]
    for ph in j.get('phases', []):
        if ph['status'] in ('done', 'kept'):
            continue
        if ph['id'].startswith('frames-') and ph['status'] != 'running':   # a scene of a film that is still to come: as long as last time
            t = ph.get('expect') or (sum(drawn) / len(drawn) if drawn else None)                    # never drawn before: like the other scenes in this run
            if t is None:
                return None
            left += t
        elif ph['id'].startswith('frames'):
            rate, n = (fr or {}).get('rate') or ph.get('expect'), (fr or {}).get('total')
            if not rate or not n:
                return None
            left += rate * (n - fr['done'])
        elif ph.get('expect') is None:
            sure = False
        else:
            left += max(0, ph['expect'] - (now() - ph['started'] if ph['status'] == 'running' and ph.get('started') else 0))
    return round(left) if left and (sure or fr) else None


def job_view(j):
    return {**j, 'eta': eta(j) if j['status'] == 'running' else None}


def step_view(p, step, jobs_):
    key, all_ = p.result_key(step), p.results(step)
    r = p.result(key)
    last = next((j for j in jobs_ if j['step'] == step), None)
    run = last if last and last['status'] in jobs.ACTIVE else None
    state = 'running' if run and run['status'] != 'waiting' else 'waiting' if run else 'approved' if r and r.get('approved') else 'ready' if r else 'outdated' if all_ else 'todo'
    if step in READ and not r:
        state = 'ready'
    failed = last if last and last['status'] == 'failed' and (not r or r['made'] < last['created']) else None
    left = None
    if step in ('preview', 'draft', 'test', 'final', 'stills') and not r:                  # frames that are already there from a stopped run
        ds = [d for q in (p.scenes() if p.kind == 'film' else [p]) if (d := q.frame_dir(step)).is_dir()]
        left = sum(1 for d in ds for f in os.listdir(d) if re.fullmatch(r'\d{4,}\.(jpg|png)', f)) or None
    est = None
    if step == 'final':
        t = p.result(p.result_key('test')) if 'test' in p.step_ids() else None
        est = t.get('estimate') if t else None
    said = {(v.get('stages') or {}).get('voice'): v['timing'] for v in p.results('voice') if v.get('timing')} if step == 'mix' else {}      # which line the mix is at, from the voice inside it
    slim = lambda x: {k: v for k, v in x.items() if k not in ('inputs', 'stages')} | ({'timing': t} if (t := said.get((x.get('stages') or {}).get('voice'))) else {})
    return dict(id=step, label=TEXT[step][0], about=TEXT[step][1], state=state, key=key, result=slim(r) if r else None, older=[slim(x) for x in reversed(all_) if x['key'] != key][:30],
                why=differences(all_[-1]['inputs'], p.inputs(step)) if all_ and not r else [], gate=p.gate(step), failed=dict(id=failed['id'], error=failed.get('error')) if failed else None, frames_there=left, estimate=est)


def project_view(id):
    p = Project(id)
    js = [job_view(j) for j in jobs.listing() if j['project'] == id]
    with_v = {}
    for r in p.results():
        with_v.setdefault(r.get('version'), []).append(dict(step=r['step'], key=r['key'], approved=bool(r.get('approved')), files=r['files'][:1]))
    h, head = p.source_hash(), p.head()
    vs = p.versions()
    cur = next((v for v in vs if v['n'] == head), None)
    versions = [dict(n=v['n'], parent=v.get('parent'), made=v['made'], note=v.get('note'), changed=v.get('changed', []), results=with_v.get(v['n'], [])) for v in reversed(vs)]
    info = read_json(p.work / 'build/scene.json')
    out = dict(id=id, title=p.title, kind=p.kind, voice=p.voice_on, music=p.music(), plate=p.data.get('plate'), settings=p.set, settings_from=p.set_from, own_settings=p.data.get('settings') or {}, needs=p.missing(),
               steps=[step_view(p, s, js) for s in p.step_ids()], skipped=[s for s in ORDER[p.kind] if s not in p.step_ids()], versions=versions, head=head, unsaved=not cur or cur['hash'] != h, jobs=js[:12], notes=feedback.notes(p), listening=feedback.listening(p), info=info)
    if p.kind == 'cast':
        out['member'] = dict(what=p.data['what'], about=p.data.get('about') or '', controls=p.data.get('controls') or [], values=control_values(p.data), own=sorted(p.data.get('values') or {}), used=used_in(id))
    else:
        out['cast'] = [p.cast_state(i) for i in p.cast_used()]
    if p.kind == 'film':
        kids = p.scenes()
        out['scenes'] = [card(c.id) for c in kids]
        out['script'] = dict(data={**p.script, 'parts': [dict(id=c.id.split('--')[1], title=c.title, lines=c.script.get('lines') or []) for c in kids]}, hash=p.text_hash(), facts=(p.dir / 'facts.md').read_text(encoding='utf-8', errors='replace') if (p.dir / 'facts.md').exists() else '')
    if p.story:
        out['story'] = dict(data=story.check_story(p.story), hash=file_hash(p.dir / 'story.json'), hints=story.story_hints(story.check_story(p.story)), ready=story.ready(p.story))
        if p.kind != 'car':
            parts = [q.script.get('lines') or [] for q in (p.scenes() if p.kind == 'film' else [p])]
            t = next((r['timing'] for r in reversed(p.results('board')) if r.get('timing')), None)
            try:
                for q in parts:
                    story.check_lines([[*l] for l in q] if q else [['', 1, {}]])
                out['script_hints'] = story.script_hints(out['story']['data'], parts, t)
            except (StudioError, TypeError) as e:                          # someone is just editing the file by hand
                out['script_hints'] = [f'script.json has a mistake: {e}']
    if p.film:
        out['film'] = dict(id=p.film, title=Project(p.film).title)
    if p.kind == 'explainer':
        out['script'] = dict(data=p.script, hash=file_hash(p.dir / 'script.json'), facts=(p.dir / 'facts.md').read_text(encoding='utf-8', errors='replace') if (p.dir / 'facts.md').exists() else '')
    return out


def card(id):
    """One line in the list of videos."""
    try:
        p = Project(id)
        rs, best = [(s, p.result(p.result_key(s)), bool(p.results(s))) for s in p.step_ids()], None
        for r in sorted(p.results(), key=lambda r: (ORDER[p.kind].index(r['step']) if r['step'] in ORDER[p.kind] else 0, r['made'])):
            pic = 'poster.jpg' if r['step'] in ('preview', 'draft', 'final') else next((f for f in r['files'] if f.endswith(('.jpg', '.png', '.svg'))), None)
            if pic:
                best = f'{r["key"]}/{pic}'
        return dict(id=id, title=p.title, kind=p.kind, what=p.data.get('what'), scenes=[dict(id=c.id, title=c.title) for c in p.scenes()] if p.kind == 'film' else [], dots=['approved' if r and r.get('approved') else 'ready' if r else 'outdated' if any_ else 'todo' for _, r, any_ in rs], poster=best, notes=sum(i['status'] == 'answered' for i in feedback.notes(p)), missing=sum(not m['ok'] for m in p.missing()))
    except StudioError as e:
        return dict(id=id, title=id, kind='broken', error=str(e), dots=[], notes=0, missing=0)


_web = {}


def web_code():
    """Sign of the files the page is made of. The page compares it with the one it was loaded with, and so notices that it is old."""
    try:
        files = sorted(f for f in WEB.iterdir() if f.is_file() and not f.name.startswith('.'))
        state = tuple((f.name, s.st_size, s.st_mtime_ns) for f in files for s in [f.stat()])
        if _web.get('state') != state:
            h = hashlib.sha256()
            for f in files:
                h.update(f.name.encode() + b'\0' + f.read_bytes() + b'\0')
            _web.update(state=state, code=h.hexdigest()[:16])
    except OSError:                                                        # a file is being replaced right now, the next look finds it
        pass
    return _web.get('code', '')


def snapshot(project, monitor):
    out = dict(code=web_code(), projects=[card(i) for i in all_ids()], cast=[card(i) for i in cast_ids()], jobs=[job_view(j) for j in jobs.active()], system=monitor.get(), defaults=st.merged(None, None)[0], defaults_own=st.user_defaults(), now=now())
    if project:
        try:
            out['project'] = project_view(project)
        except StudioError as e:
            out['error'] = str(e)
    return out


def setup_info():
    return dict(schema=st.SCHEMA, presets=st.PRESETS, kinds=st.KIND, types=story.TYPES, links=story.LINKS, shots=story.CHOICES, sounds={k: v[0] for k, v in story.SOUNDS.items()}, steps={k: v[0] for k, v in TEXT.items()}, tools={t: tool_version(t) for t in ('blender', 'ffmpeg')}, voice=(ROOT / 'tools/voice/bin/python').exists(), captions=(ROOT / 'tools/whisper/bin/python').exists(),
                voices=sorted(p.stem for p in (ROOT / 'tools/kokoro/voices').glob('*.bin')) + [f'own:{v["id"]}' for v in voices.every() if v['ready']], own={f'own:{v["id"]}': v['name'] for v in voices.every()}, songs=songs())


def songs():
    return [f'{d}/{p.name}' for d in ('assets/music', 'music') if (ROOT / d).is_dir() for p in sorted((ROOT / d).iterdir()) if p.suffix.lower() in AUDIO]


_peaks = {}


def peaks(path, n=900):
    """Loudness outline of the sound for the timeline."""
    key = (str(path), file_hash(path))
    if key not in _peaks:
        import array
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', '4000', '-f', 's16le', '-'], capture_output=True, stdin=subprocess.DEVNULL, env=jobs.tool_env(), timeout=60).stdout
        a = array.array('h', r[:len(r) // 2 * 2])
        step = max(1, len(a) // n)
        _peaks[key] = dict(seconds=len(a) / 4000, peaks=[round(max(map(abs, a[i:i + step])) / 32768, 3) for i in range(0, len(a) - step + 1, step)])
    return _peaks[key]


def storage(p):
    """What can be deleted without losing anything that cannot be made again."""
    used = {r.get('frame_dir') for r in p.results() if r.get('frame_dir')}
    now_ = {p.frame_dir(s).name for s in p.step_ids() if p.scene_stage(s)}
    busy = {(j.get('frames') or {}).get('dir') for j in jobs.active(p.id)}
    frames = []
    d = p.meta / 'frames'
    for f in sorted(d.iterdir()) if d.is_dir() else []:
        frames.append(dict(name=f.name, bytes=disk_use(f), current=f.name in now_, finished=f.name in used, busy=f.name in busy))
    return dict(frames=frames, cache=disk_use(p.meta / 'cache') if (p.meta / 'cache').is_dir() else 0, results=disk_use(p.meta / 'results') if (p.meta / 'results').is_dir() else 0, total=disk_use(p.dir))


# ---------------------------------------------------------------- what the page can do
def save_reel(p, fn):
    """Change reel.json under the lock, read fresh, so nothing the agent wrote meanwhile gets lost."""
    with p.lock():
        data = read_json(p.dir / 'reel.json') or {'kind': p.kind, 'title': p.title}
        fn(data)
        write_json(p.dir / 'reel.json', data)


class Conflict(StudioError):
    """Someone else was faster. The page asks what to keep."""


class Actions:
    def run(self, b):
        return dict(job=jobs.start(b['project'], b['step'], frames=b.get('frames'), force=bool(b.get('force')), fresh=bool(b.get('fresh'))))

    def stop(self, b):
        jobs.stop(b['job'])

    def voice_new(self, b):
        return voices.create(b['name'], b.get('own'))

    def voice_delete(self, b):
        voices.delete(b['id'])

    def voice_try(self, b):
        if jobs.active():
            raise StudioError('Something is being rendered right now. Try the voice when it is done, both need the graphics card.')
        return dict(file=voices.sample(b['id'], b['tone'], b['text']))

    def go(self, b):
        jobs.skip_wait(b['job'])

    def approve(self, b):
        Project(b['project']).approve(b['step'], b['key'], bool(b['on']))

    def restore(self, b):
        return dict(saved=Project(b['project']).restore(int(b['n'])))

    def save_version(self, b):
        p = Project(b['project'])
        with p.lock():
            n = p.snapshot()
        if b.get('note'):
            p.name_version(n, b['note'])
        return dict(n=n)

    def name_version(self, b):
        Project(b['project']).name_version(b['n'], b.get('note') or '')

    def note(self, b):
        return feedback.add(Project(b['project']), b['step'], b['text'], b.get('result'), b.get('frame'), b.get('x'), b.get('y'))

    def note_status(self, b):
        feedback.set_status(Project(b['project']), b['id'], b['status'])

    def note_reply(self, b):
        feedback.reply(Project(b['project']), b['id'], b['text'], 'open', 'you')

    def note_delete(self, b):
        feedback.remove(Project(b['project']), b['id'])

    def notes_send(self, b):
        return dict(sent=feedback.send(Project(b['project'])))

    def defaults(self, b):
        st.save_defaults(b['values'])

    def settings(self, b):
        p, values = Project(b['project']), st.check(b['values'])

        def go(d):
            s = {**(d.get('settings') or {}), **values}
            d['settings'] = {k: v for k, v in s.items() if v is not None}
        save_reel(p, go)
        p = Project(b['project'])
        if 'engine' in values and p.kind == 'explainer':                   # the chosen engine needs a scene it can draw, else the other one would take over without a word
            wish = values['engine'] or st.merged(p.kind, p.data.get('settings'))[0]['engine']      # not p.set: that one already gave in to the scene files
            name = 'scene.js' if wish == 'three' else 'scene.py'
            if not p.film and not (p.dir / name).exists():
                shutil.copy2(ROOT / 'app' / f'starter_{name}', p.dir / name)

    def video(self, b):
        """Title, song, tempo, voice, plate, skipped steps."""
        p = Project(b['project'])

        def go(d):
            if 'title' in b:
                t = str(b['title']).strip()
                if not t or len(t) > 200:
                    raise StudioError('A title needs 1 to 200 letters.')
                d['title'] = t
            if 'song' in b:
                if b['song'] not in songs():
                    raise StudioError('This song does not exist.')
                d['music'] = {**(d.get('music') or {}), 'file': b['song']}
            if 'bpm' in b:
                if b['bpm'] is not None and not (isinstance(b['bpm'], (int, float)) and 40 <= b['bpm'] <= 300):
                    raise StudioError('Tempo must be between 40 and 300 BPM.')
                m = d.setdefault('music', dict(p.music() or {}))
                m['bpm'] = b['bpm']
            if 'voice' in b:
                d['voice'] = bool(b['voice'])
            if 'plate' in b:
                if not (isinstance(b['plate'], list) and len(b['plate']) == 2 and re.fullmatch(r'[A-Z]{2}', str(b['plate'][0])) and re.fullmatch(r'\d{1,6}', str(b['plate'][1]))):
                    raise StudioError('A plate needs two capital letters and 1 to 6 digits.')
                d['plate'] = b['plate']
            if 'skip' in b:
                if not isinstance(b['skip'], list) or not set(b['skip']) <= {'preview', 'stills', 'test', 'draft'}:
                    raise StudioError('This step cannot be skipped.')
                d['skip'] = b['skip']
        save_reel(p, go)
        if 'song' in b and p.kind == 'explainer':
            with p.lock():
                write_json(p.dir / 'script.json', {**read_json(p.dir / 'script.json'), 'music': b['song']})

    def controls(self, b):
        """Colours and sliders of a cast member."""
        p = Project(b['project'])
        if p.kind != 'cast':
            raise StudioError('Only characters, objects and rooms have controls.')
        values = check_values(p, b['values'])

        def go(d):
            v = {**(d.get('values') or {}), **values}
            d['values'] = {k: x for k, x in v.items() if x is not None}
        save_reel(p, go)

    def cast_update(self, b):
        """Scenes let go of the version they were approved with and use the newest again."""
        n = 0
        for v in b['videos']:
            p = Project(v)
            if p.cast_state(b['member'])['n']:
                p.cast_pin(b['member'], None)
                n += 1
        return dict(updated=n)

    def cast_keep(self, b):
        """Back to the version from before the update."""
        p = Project(b['project'])
        was = p.cast_state(b['member'])['was']
        if not was:
            raise StudioError('There is no version to go back to.')
        p.cast_pin(b['member'], was)

    def script(self, b):
        p, s = Project(b['project']), b['data']
        if not isinstance(s, dict):
            raise StudioError('There is no text yet.')
        story.check_lines(s.get('lines'))
        if p.film:
            raise StudioError('The text of a scene is changed in the film it belongs to.')
        with p.lock():
            if file_hash(p.dir / 'script.json') != b['hash']:
                raise Conflict('The text was changed by someone else (probably Claude) while you were writing.')
            write_json(p.dir / 'script.json', {**read_json(p.dir / 'script.json'), **{k: s[k] for k in ('lines', 'voice', 'speed', 'key_words', 'title') if k in s}})
        return dict(hash=file_hash(p.dir / 'script.json'))

    def story(self, b):
        """The plan: type, length, answers, idea, beats. Also turns it on for a video that was begun without."""
        p, s = Project(b['project']), story.check_story(b['data'])
        if p.film or p.kind == 'cast':
            raise StudioError('Only a whole video has a story.')
        with p.lock():
            if file_hash(p.dir / 'story.json') != b.get('hash', '-'):
                raise Conflict('The story was changed by someone else (probably Claude) while you were writing.')
            write_json(p.dir / 'story.json', s)
        return dict(hash=file_hash(p.dir / 'story.json'))

    def film_text(self, b):
        """The whole text of a film: parts with a title and lines."""
        p, s = Project(b['project']), b['data']
        parts = s.get('parts') if isinstance(s, dict) else None
        if p.kind != 'film':
            raise StudioError('This is not a film.')
        if not isinstance(parts, list) or not parts or len(parts) > 60 or not all(isinstance(q, dict) and isinstance(q.get('title'), str) and 0 < len(q['title'].strip()) <= 80 for q in parts):
            raise StudioError('Every scene needs a title and at least one line.')
        for q in parts:
            story.check_lines(q.get('lines'))
        with FileLock(STATE / 'start.lock'):                               # no job can start in between
            if any(j['project'] == p.id or j['project'].startswith(p.id + '--') for j in jobs.active()):
                raise StudioError('This film is being made right now. Wait for it or stop it, then save the text. It stays in the page until then.')
            if p.text_hash() != b['hash']:
                raise Conflict('The text was changed by someone else (probably Claude) while you were writing.')
            p.save_text([dict(id=q.get('id') or None, title=q['title'].strip(), lines=q['lines']) for q in parts], {k: s[k] for k in ('voice', 'speed', 'key_words') if k in s})
        return dict(hash=Project(p.id).text_hash())

    def to_film(self, b):
        to_film(b['project'])

    def create(self, b):
        return dict(id=create(b['id'], b.get('kind'), str(b.get('title') or '').strip()[:200], b.get('source') or None, bool(b.get('voice', True)), str(b.get('what') or 'character'), story.new_story(b['type'], b.get('seconds')) if b.get('type') else None).id)

    def delete(self, b):
        return dict(where=str(delete(b['project']).relative_to(ROOT)))

    def clean(self, b):
        """Delete frame folders by name. Finished videos stay."""
        p, freed = Project(b['project']), 0
        with FileLock(STATE / 'start.lock'):                               # no job can start in between
            if any(j['gpu'] for j in jobs.active(p.id)):
                raise StudioError('This video is being rendered right now. Clean up afterwards.')
            known = {f['name']: f for f in storage(p)['frames']}
            for n in b['names']:
                f = known.get(n)
                if not f:
                    raise StudioError('These frames are already gone.')
                if f['current'] or f['busy']:
                    raise StudioError('Some of these frames are needed again since you opened this. Look again.')
                shutil.rmtree(p.meta / 'frames' / n)
                freed += f['bytes']
        return dict(freed=freed)

    def open_folder(self, b):
        p = Project(b['project'])
        d = p.dir / 'out' if (p.dir / 'out').is_dir() else p.dir
        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(d)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version, sys_version = 'ShortsStudio', ''

    def log_message(self, *_):
        pass

    # ---- who may talk to us
    def trusted_host(self):
        """A foreign website that points its own name at 127.0.0.1 still sends its own name here."""
        return self.headers.get('Host', '') in self.server.names

    def allowed(self):
        c = dict(x.strip().partition('=')[::2] for x in self.headers.get('Cookie', '').split(';'))
        return hmac.compare_digest(c.get(self.server.cookie, '').encode(), self.server.key.encode())

    def head(self, code, kind='application/json', size=None, extra=()):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        if size is not None:
            self.send_header('Content-Length', str(size))
        for k, v in (('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'), ('Cross-Origin-Resource-Policy', 'same-origin'),
                     ('Content-Security-Policy', "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"), *extra):
            self.send_header(k, v)
        self.end_headers()

    def reply(self, data, code=200, extra=()):
        b = json.dumps(data, ensure_ascii=False).encode()
        self.head(code, 'application/json; charset=utf-8', len(b), (('Cache-Control', 'no-store'), *extra))
        if self.command != 'HEAD':
            self.wfile.write(b)

    def fail(self, text, code=400):
        self.close_connection = True
        self.reply(dict(error=text), code, (('Connection', 'close'),))

    # ---- reading
    def do_GET(self):
        try:
            self.get()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except StudioError as e:
            self.fail(str(e))
        except Exception as e:
            self.trouble(e)

    do_HEAD = do_GET

    def trouble(self, e):
        import traceback
        traceback.print_exc()
        try:
            self.fail(f'Something went wrong in the studio: {type(e).__name__}: {e}', 500)
        except OSError:
            pass

    def get(self):
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        path = unquote(u.path)
        if not self.trusted_host():
            return self.fail('wrong address', 403)
        if path == '/' and 'key' in q:
            if not hmac.compare_digest(q['key'].encode(), self.server.key.encode()):
                return self.fail('This link is old. Start ./studio again and use the new one.', 403)
            return self.head(302, size=0, extra=(('Location', '/'), ('Set-Cookie', f'{self.server.cookie}={self.server.key}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000')))
        if not self.allowed():
            b = b'<!doctype html><meta charset=utf-8><title>Shorts Studio</title><body style="font:16px system-ui;background:#111;color:#ddd;padding:4rem"><h1>Please open the link from the terminal</h1><p>Type <b>./studio</b> in the project folder. It opens this page with your personal key.'
            return self.head(403, 'text/html; charset=utf-8', len(b)) or self.wfile.write(b)
        if path == '/':
            code = web_code()                                              # taken before the page is read: if a file changes in between, the page counts as old, never as new
            b = (WEB / 'index.html').read_text(encoding='utf-8').replace('<html lang="en">', f'<html lang="en" data-code="{code}">', 1).encode()
            self.head(200, 'text/html; charset=utf-8', len(b), (('Cache-Control', 'no-store'),))
            return self.wfile.write(b) if self.command != 'HEAD' else None
        if path.startswith('/static/'):
            return self.file(WEB / os.path.basename(path), cache=False)
        if path == '/api/setup':
            return self.reply(setup_info())
        if path == '/api/voice':
            return self.reply(voices.info())
        m = re.fullmatch(r'/voice/([a-z0-9_-]+)/([a-z]+(?:-\d+)?\.wav)', path)
        if m:
            return self.file(voices.folder(m[1]) / m[2])
        if path == '/api/state':
            return self.reply(snapshot(q.get('project'), self.server.monitor))
        if path == '/api/events':
            return self.events(q.get('project'))
        if path == '/api/log':
            return self.log_part(q)
        if path == '/api/storage':
            return self.reply(storage(Project(q.get('project'))))
        if path == '/api/peaks':
            p = Project(q.get('project'))                                 # the sound of the video itself, an older one may have another song
            r = p.result(q.get('result', ''))
            v = next((f for f in (r or {}).get('files', []) if f.endswith(('.mp4', '.wav'))), None)
            f = p.result_dir(r['key']) / v if v else None
            return self.reply(peaks(f) if f and f.is_file() else dict(seconds=0, peaks=[]))
        m = re.fullmatch(r'/media/([\w-]+)/(results|frames)/([\w-]+)/([\w-]+\.\w+)', path)
        if m:
            p = Project(m[1])
            f = p.meta / m[2] / m[3] / m[4]
            if f.suffix.lower() not in MEDIA:
                return self.fail('no such file', 404)
            return self.file(f, name=f'{p.id}_{m[4]}' if 'download' in q else None)
        self.fail('no such page', 404)

    def file(self, f, cache=True, name=None):
        """Send a file, in parts when the browser asks for it (needed to jump around in videos)."""
        try:
            x = open(f, 'rb')
        except OSError:
            return self.fail('no such file', 404)
        with x:
            s = os.fstat(x.fileno())
            tag = f'"{s.st_ino:x}-{s.st_size:x}-{s.st_mtime_ns:x}"'
            kind = mimetypes.guess_type(str(f))[0] or 'application/octet-stream'
            extra = [('ETag', tag), ('Accept-Ranges', 'bytes'), ('Cache-Control', 'private, no-cache')]
            if kind.startswith('text/') or kind.endswith('javascript'):
                kind += '; charset=utf-8'
            if name:
                extra.append(('Content-Disposition', f'attachment; filename="{name}"'))
            if self.headers.get('If-None-Match') == tag:
                return self.head(304, kind, extra=extra)
            a, b, code = 0, s.st_size - 1, 200
            m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
            if m and (m[1] or m[2]) and self.headers.get('If-Range', tag) == tag:
                a, b = (int(m[1]), min(b, int(m[2])) if m[2] else b) if m[1] else (max(0, s.st_size - int(m[2])), b)
                if a > b:
                    return self.head(416, kind, 0, [('Content-Range', f'bytes */{s.st_size}')])
                code = 206
                extra.append(('Content-Range', f'bytes {a}-{b}/{s.st_size}'))
            self.head(code, kind, b - a + 1, extra)
            if self.command == 'HEAD':
                return
            x.seek(a)
            left = b - a + 1
            while left:
                block = x.read(min(left, 1 << 18))
                if not block:
                    self.close_connection = True
                    break
                self.wfile.write(block)
                left -= len(block)

    def log_part(self, q):
        """The log from a byte position on, so the page only fetches what is new."""
        f = jobs.job_dir(q.get('job', '')) / 'log.txt'
        at = int(q.get('from', 0)) if q.get('from', '0').isdigit() else 0
        size = f.stat().st_size if f.exists() else 0
        if at > size:
            at = 0
        if size - at > 200_000:
            at = size - 200_000
        with open(f, 'rb') as x:
            x.seek(at)
            data = x.read(200_000)
        self.reply(dict(at=at + len(data), text=data.decode('utf-8', 'replace')))

    def events(self, project):
        """Live updates: the whole state, sent again whenever something in it changed."""
        self.close_connection = True
        self.head(200, 'text/event-stream; charset=utf-8', extra=(('Cache-Control', 'no-store'), ('Connection', 'close')))
        old, quiet = None, 0
        while not self.server.closing:
            try:
                data = snapshot(project, self.server.monitor)
            except Exception as e:                                         # a half-written script must not end the live view
                data = dict(error=f'{type(e).__name__}: {e}')
            same = json.dumps({k: v for k, v in data.items() if k != 'now'}, ensure_ascii=False)
            if same != old:
                self.wfile.write(f'data: {json.dumps(data, ensure_ascii=False)}\n\n'.encode())
                self.wfile.flush()
                old, quiet = same, 0
            else:
                quiet += 1
                if quiet % 15 == 0:
                    self.wfile.write(b': still here\n\n')
                    self.wfile.flush()
            time.sleep(1)

    # ---- doing
    def do_POST(self):
        try:
            origin = self.headers.get('Origin')
            if not self.trusted_host() or not self.allowed() or origin not in {f'http://{n}' for n in self.server.names}:
                return self.fail('not allowed', 403)
            u = urlsplit(self.path)
            size = self.headers.get('Content-Length', '')
            if not size.isdigit():
                return self.fail('no length', 411)
            if u.path == '/api/upload':
                return self.upload({k: v[0] for k, v in parse_qs(u.query).items()}, int(size))
            if u.path == '/api/voice_clip':
                if not 1000 < int(size) < 20_000_000:
                    return self.fail('The recording is empty or too long.')
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                return self.reply(voices.save_clip(q.get('id'), q.get('key'), self.rfile.read(int(size))))
            name = u.path.removeprefix('/api/')
            fn = getattr(Actions(), name, None) if re.fullmatch(r'[a-z]+(_[a-z]+)*', name) else None
            if not fn:
                return self.fail('no such action', 404)
            if int(size) > 2_000_000 or not self.headers.get('Content-Type', '').startswith('application/json'):
                return self.fail('bad request')
            body = json.loads(self.rfile.read(int(size)))
            if not isinstance(body, dict):
                return self.fail('bad request')
            self.reply(fn(body) or {})
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except StudioError as e:
            self.fail(str(e), 409 if isinstance(e, Conflict) else 400)
        except json.JSONDecodeError:
            self.fail('bad request')
        except KeyError as e:
            self.fail(f'missing: {e.args[0]}')
        except (TypeError, ValueError) as e:
            self.fail(f'wrong kind of value: {e}')
        except Exception as e:
            self.trouble(e)

    def upload(self, q, size):
        """A song, or one of the files a video says it needs. Never replaces an existing file."""
        if not 0 < size <= 4 << 30:
            return self.fail('The file is empty or bigger than 4 GB.')
        p, name = Project(q.get('project')), os.path.basename(q.get('name', ''))
        if q.get('path'):
            n = next((n for n in p.needs() if n['path'] == q['path'] and not n.get('fetch')), None)
            if not n or Path(name).suffix.lower() != Path(n['path']).suffix.lower():
                return self.fail(f'A {Path(q["path"]).suffix} file is needed here.')
            dst = p.path(n['path'])
        else:
            if Path(name).suffix.lower() not in AUDIO:
                return self.fail('Songs can be ' + ', '.join(sorted(AUDIO)) + '.')
            name = re.sub(r"[^\w .()&+,'-]+", '_', unicodedata.normalize('NFC', name)).lstrip(' .-')[-150:]
            dst = ROOT / 'assets/music' / name
        if dst.exists():
            return self.fail(f'{dst.relative_to(ROOT)} is already there. Rename your file, or delete the old one yourself.')
        if shutil.disk_usage(ROOT).free < size + (1 << 30):
            return self.fail('Not enough space on the disk.')
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(f'.upload_{secrets.token_hex(4)}')
        try:
            with open(tmp, 'xb') as f:
                left = size
                while left:
                    b = self.rfile.read(min(left, 1 << 20))
                    if not b:
                        raise StudioError('The upload was cut off.')
                    f.write(b)
                    left -= len(b)
            sync(tmp)
            os.link(tmp, dst)                                              # fails if someone else was faster, instead of replacing it
        finally:
            tmp.unlink(missing_ok=True)
        self.reply(dict(path=str(dst.relative_to(ROOT))))


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_server(port):
    s = Server(('127.0.0.1', port), Handler)
    port = s.server_address[1]
    s.key, s.cookie, s.names, s.closing, s.monitor = load_key(), f'studio_{port}', {f'127.0.0.1:{port}', f'localhost:{port}'}, False, Monitor()
    s.renew = False
    return s


def renewed(s):
    """Waits until the code of the studio changed, then ends the server so that serve() can start the new code. A half-written file does not count."""
    def state():
        return {f: f.stat().st_mtime_ns for f in (ROOT / 'app').glob('*.py')}
    old = state()
    while not s.closing:
        time.sleep(2)
        try:
            new = state()
            if new == old:
                continue
            time.sleep(1)
            if state() != new:                                             # still being written
                continue
            for f in new:
                compile(f.read_text(encoding='utf-8'), str(f), 'exec')
        except (OSError, SyntaxError, ValueError):
            continue
        s.renew = s.closing = True
        s.shutdown()


def serve(port, browser):
    one = FileLock(STATE / 'server.lock')
    info = STATE / 'server.json'
    if not one.acquire():
        url = (read_json(info) or {}).get('url', '')
        print(f'The studio is already running: {url}')
        if browser and url:
            webbrowser.open(url)
        return 0
    try:
        s = make_server(port)
    except OSError:
        print(f'Port {port} is taken by another program, using a free one.')
        s = make_server(0)
    url = f'http://127.0.0.1:{s.server_address[1]}/?key={s.key}'
    write_json(info, dict(url=url, pid=os.getpid()))
    os.chmod(info, 0o600)
    print(f'\n  Shorts Studio\n  {url}\n\n  Ctrl+C closes the page. Renders keep running.\n', flush=True)
    if browser:
        threading.Timer(.4, webbrowser.open, [url]).start()
    threading.Thread(target=renewed, args=(s,), daemon=True).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        s.closing = True
        s.server_close()
        info.unlink(missing_ok=True)
    if s.renew:
        print('  The code of the studio changed, starting again.\n', flush=True)
        os.execv(sys.executable, [sys.executable, '-m', 'app', 'serve', '--port', str(s.server_address[1]), '--no-browser'])
    return 0
