"""Jobs: what the page and the command line start, and the separate process that does the work.

Every job is a folder in .studio/jobs with job.json (what), state.json (progress) and log.txt. The worker is its own
process, so closing the page or restarting the studio never stops a render. While it lives it holds alive.lock."""
import os, re, shlex, shutil, signal, subprocess, sys, threading, time
from pathlib import Path
from .core import ROOT, STATE, FileLock, StudioError, is_locked, link_or_copy, now, read_json, tool_env, tool_version, write_json
from .project import NO_GPU, READ, TEXT, Project

JOBS = STATE / 'jobs'
ACTIVE = ('starting', 'waiting', 'running', 'stopping')
STATS = STATE / 'stats.json'


# ---------------------------------------------------------------- used by the page and the command line
def job_dir(id):
    if not re.fullmatch(r'\d{8}-\d{6}-\d{3,6}', str(id)):
        raise StudioError('unknown job')
    return JOBS / str(id)


def load(id):
    d = job_dir(id)
    j, s = read_json(d / 'job.json'), read_json(d / 'state.json') or {}
    if not j:
        return None
    out = {**j, 'status': 'starting', **s}
    if out['status'] in ACTIVE and not is_locked(d / 'alive.lock') and now() - j['created'] > 5:
        s = read_json(d / 'state.json') or {}                              # it may have finished between the two looks
        out.update(s)
        if out['status'] in ACTIVE:
            out.update(status='failed', error='The worker stopped without a word (PC restarted or it was killed). Finished frames are kept, just start it again.')
    return out


def listing(limit=60):
    if not JOBS.is_dir():
        return []
    ids = sorted((p.name for p in JOBS.iterdir() if re.fullmatch(r'\d{8}-\d{6}-\d{3,6}', p.name)), reverse=True)[:limit]
    return [j for j in map(load, ids) if j]


def active(project=None):
    return [j for j in listing() if j['status'] in ACTIVE and (project is None or j['project'] == project)]


def start(project, step, engine=None, frames=None, force=False, fresh=False):
    """Check everything that can be known now, then start the worker."""
    p = Project(project, engine)
    step = {TEXT[s][0].lower(): s for s in p.step_ids()}.get(step.lower(), step)          # the name on the page works too
    if step not in p.step_ids() or step in READ:
        raise StudioError(f'{p.title} has no step called {step}. There are: ' + ', '.join(s for s in p.step_ids() if s not in READ))
    lost = [m for m in p.missing() if not m['ok']]
    if lost:
        raise StudioError('Missing: ' + ', '.join(m['path'] for m in lost))
    if not force and p.gate(step):
        raise StudioError(p.gate(step))
    engines = {q.set['engine'] for q in (p.scenes() if p.kind == 'film' else [p])} if step not in NO_GPU else set()
    if 'three' in engines and not (ROOT / 'tools/three/build/three.module.js').is_file():
        raise StudioError('three.js is not installed. Run ./setup.sh')
    if engines - {'three'} and not tool_version('blender'):
        raise StudioError('Blender is not installed. Run ./setup.sh')
    if 'unreal' in engines and step != 'preview' and not p.set['unreal_root']:
        raise StudioError('The engine is Unreal, but its folder is not set. See Settings.')
    if step == 'voice' and not (ROOT / 'tools/voice/bin/python').exists():
        raise StudioError('The voice is not installed. Run ./setup.sh voice')
    if frames is not None:
        if step != 'stills' or not frames or not all(isinstance(f, int) and not isinstance(f, bool) and 0 < f < 10 ** 6 for f in frames) or len(frames) > 60:
            raise StudioError('Frames must be up to 60 frame numbers, and only stills can use them.')
    with FileLock(STATE / 'start.lock'):
        for j in active(project):
            if j['step'] == step:
                raise StudioError(f'{TEXT[step][0]} is already running or waiting')
        t = time.time()
        while True:
            id = time.strftime('%Y%m%d-%H%M%S', time.localtime(t)) + f'-{int(t * 1000) % 1000:03d}'
            d = JOBS / id
            try:
                d.mkdir(parents=True)
                break
            except FileExistsError:
                t += .001
        write_json(d / 'job.json', dict(id=id, project=project, title=p.title, step=step, label=TEXT[step][0], engine=engine, frames=frames, force=force, fresh=fresh, created=now(), gpu=step not in NO_GPU or step != 'story' and p.voice_on and str(p.script.get('voice')).startswith('own:')))    # the own voice needs most of the graphics card, so it waits like a render
        with open(d / 'log.txt', 'ab') as log:
            w = subprocess.Popen([sys.executable, '-m', 'app.jobs', id], cwd=ROOT, env={**tool_env(), 'STUDIO_ROOT': str(ROOT), 'PYTHONPATH': str(Path(__file__).resolve().parent.parent)}, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
        threading.Thread(target=w.wait, daemon=True).start()               # no zombies in a studio that runs for days
    return id


def stop(id):
    j = load(id)
    if not j or j['status'] not in ACTIVE:
        raise StudioError('This job is not running any more.')
    (job_dir(id) / 'stop').touch()


def skip_wait(id):
    (job_dir(id) / 'go').touch()


def foreign_renders():
    """Blender or Unreal renders the studio did not start. One -o per column and ww: the ps of a Mac reads "pid=,ppid=" as a title and cuts long lines."""
    try:
        out = subprocess.run(['ps', '-axww', '-o', 'pid=', '-o', 'ppid=', '-o', 'args='], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    rows = {}
    for line in out.splitlines():
        a = line.split(None, 2)
        if len(a) == 3:
            rows[int(a[0])] = (int(a[1]), a[2])
    found = []
    for pid, (parent, args) in rows.items():
        first = args.split()
        name = os.path.basename(first[0]).lower()
        if not (name.startswith('blender') and any(x in ('-b', '--background') for x in first[1:]) or (name.startswith('unrealeditor') or '/MacOS/UnrealEditor ' in args) and '-game' in first):      # on a Mac it lies in "Epic Games", with a space
            continue
        q, ours = parent, False
        while q in rows and q > 1:
            if ' app.jobs ' in rows[q][1] + ' ':
                ours = True
                break
            q = rows[q][0]
        if not ours:
            found.append(dict(pid=pid, what=args[:160]))
    return found


# ---------------------------------------------------------------- the worker
class Stopped(Exception):
    pass


class Failed(Exception):
    pass


class Worker:
    def __init__(self, id):
        self.id, self.dir = id, job_dir(id)
        self.job = read_json(self.dir / 'job.json')
        self.state = dict(status='waiting', started=now(), phases=[], checks=[], warnings=[], frames=None, pinned=False)
        self.child, self.lock, self.last_save = None, threading.RLock(), 0
        self.stats = read_json(STATS, {}) or {}
        self.env, self.nice, self.shots, self.part = tool_env(), 0, [], None

    # ---- telling the world
    def save(self, force=True):
        with self.lock:
            if force or time.time() - self.last_save > .4:
                self.last_save = time.time()
                self.state['updated'] = now()
                write_json(self.dir / 'state.json', self.state)

    def log(self, text):
        print(text, flush=True)

    def stopped(self):
        return (self.dir / 'stop').exists()

    # ---- running programs
    def run(self, cmd, cwd=ROOT, env=None, watch=None, ok=(0,), polite=True):
        """Run one program, its output goes to the log. watch() is called about twice a second."""
        if polite and self.nice:
            cmd = ['nice', '-n', str(self.nice), *cmd]
        self.log('$ ' + shlex.join(map(str, cmd)))
        try:
            self.child = subprocess.Popen(list(map(str, cmd)), cwd=cwd, env={**self.env, **(env or {})}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, text=True, errors='replace')
        except FileNotFoundError:
            raise Failed(f'{cmd[0]} is not installed. Run ./setup.sh check')
        lines, done = [], threading.Event()

        def read():
            for line in self.child.stdout:
                line = line.rstrip()
                if self.noise(line):
                    continue
                self.log(line)
                lines.append(line)
                del lines[:-60]
                self.notice(line)
            done.set()
        t = threading.Thread(target=read, daemon=True)
        t.start()
        try:
            while self.child.poll() is None:
                if self.stopped():
                    raise Stopped
                if watch:
                    watch()
                self.save(force=False)
                try:
                    self.child.wait(.4)
                except subprocess.TimeoutExpired:
                    pass
        except BaseException:
            self.kill()
            raise
        done.wait(5)
        code = self.child.returncode
        self.child = None
        if watch:
            watch()
        if self.stopped():
            raise Stopped
        if code not in ok:
            why = [l for l in lines if re.search(r'error|assert|no space|out of memory|missing|not found', l, re.I)]
            raise Failed((why or lines or [f'{cmd[0]} ended with code {code}'])[-1][:400])
        return code, lines

    def kill(self):
        c = self.child
        if not c:
            return
        for sig, wait in ((signal.SIGTERM, 12), (signal.SIGKILL, 5)):       # the whole group: a script must not restart its renderer
            try:
                os.killpg(c.pid, sig)
            except (ProcessLookupError, PermissionError):                  # a Mac says "not permitted" when it has just ended by itself
                break
            try:
                c.wait(wait)
            except subprocess.TimeoutExpired:
                continue
            end = time.time() + 3
            while time.time() < end:
                try:
                    os.killpg(c.pid, 0)
                except (ProcessLookupError, PermissionError):
                    break
                time.sleep(.1)
            else:
                continue
            break
        self.child = None

    NOISE = re.compile(r'^(Fra:|Saved:|Time:|\s*$|\d\d:\d\d\.\d+\s+(render|reports)\s+\|)|HIPEW init|use_nodes. is deprecated|Warning: .*datablock')

    def noise(self, line):
        m = re.search(r'Sample (\d+)/(\d+)', line)
        if m and self.state['frames']:
            self.state['frames']['sample'] = [int(m[1]), int(m[2])]
        return bool(m or self.NOISE.search(line))

    def notice(self, line):
        """Lines the scripts print for people."""
        m = re.fullmatch(r'SHOT \d+ ([\d.]+)', line)
        if m:
            self.shots.append(float(m[1]))
        with self.lock:
            if m := re.match(r'WARNING (storyboard|sound): ', line):
                self.state['warnings'].append(line[m.end():][:400])
            if line.startswith('WARNING look: '):                          # the scene counts its own seconds, the page those of the whole film
                self.state['warnings'].append(re.sub(r'\bat ([\d.]+) s$', lambda m: f'at {float(m[1]) + self.look_from:.1f} s', line[14:])[:400] + '.')
            if line.startswith(('LOST', 'EXPORT LOST')) and line not in self.state['warnings']:
                self.state['warnings'].append(line[:400])
            elif line.startswith('CHECK') and not re.match(r'CHECK (\d+|frame \d+) ', line):
                self.state['checks'].append(line[6:400])
                if re.match(r'CHECK problems [1-9]', line):
                    self.state['warnings'].append('The camera check found problems: ' + line[6:400])
            elif line.startswith('NO graphics card'):
                self.state['warnings'].append(line)
            del self.state['checks'][:-80], self.state['warnings'][:-80]

    # ---- progress
    def plan(self, phases):
        self.state['phases'] = [dict(id=i, label=l, status='todo', expect=self.stats.get(k), key=k) for i, l, k in phases]
        self.save()

    def phase(self, id):
        if self.part and id == 'frames':                                   # a film: every scene has a line of its own
            id = f'frames-{self.part}'
        return next(p for p in self.state['phases'] if p['id'] == id)

    def begin(self, id):
        p = self.phase(id)
        p.update(status='running', started=now())
        self.state['phase'] = p['id']
        self.save()
        return p

    def end(self, id, status='done', remember=True):
        p = self.phase(id)
        p.update(status=status, ended=now())
        if remember and status == 'done' and p.get('started'):
            self.remember(p['key'], round(p['ended'] - p['started'], 1))
        self.save()

    def remember(self, key, value):
        with FileLock(STATE / 'stats.lock'):
            s = read_json(STATS, {}) or {}
            s[key] = value
            write_json(STATS, s)

    # ---- waiting for the graphics card
    def wait_turn(self, p):
        """One GPU job at a time, oldest first."""
        self.gpu = FileLock(STATE / 'gpu.lock')
        while True:
            if self.stopped():
                raise Stopped
            reason = None
            older = [j for j in active() if j['gpu'] and j['id'] < self.id]
            if older:
                reason = f'Waiting for {older[-1]["title"]}: {older[-1]["label"]}'
            elif p.set['wait_foreign'] and not (self.dir / 'go').exists():
                other = foreign_renders()
                if other:
                    reason = 'Waiting: another render is running on this PC'
                    self.state['foreign'] = other[0]['what']
            if not reason:
                if self.gpu.acquire():
                    self.state.pop('foreign', None)
                    break
                reason = 'Waiting for the graphics card'
            self.state.update(status='waiting', waiting=reason)
            self.save()
            time.sleep(2)
        self.state.pop('waiting', None)

    def awake(self):
        """Stops sleep while we live. Not being able to is fine."""
        for cmd in (['caffeinate', '-i', '-w', str(os.getpid())], ['systemd-inhibit', '--what=sleep:idle', '--who=Shorts Studio', '--why=Rendering', 'tail', f'--pid={os.getpid()}', '-f', '/dev/null']):
            try:
                subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                continue

    # ---- the job itself
    def main(self):
        self.alive = FileLock(self.dir / 'alive.lock')
        if not self.alive.acquire():
            return
        signal.signal(signal.SIGTERM, lambda *_: (self.dir / 'stop').touch())
        self.save()
        try:
            self.work()
            self.state['status'] = 'done'
        except Stopped:
            self.state['status'] = 'stopped'
        except (Failed, StudioError) as e:
            self.state.update(status='failed', error=str(e))
        except Exception as e:
            import traceback
            self.log(traceback.format_exc())
            self.state.update(status='failed', error=f'{type(e).__name__}: {e}')
        for ph in self.state['phases']:
            if ph['status'] == 'running':
                ph.update(status=self.state['status'], ended=now())
        self.state['ended'] = now()
        self.save()

    def work(self):
        j = self.job
        step = j['step']
        p = Project(j['project'], j['engine'])
        if j['frames']:
            p.data['stills_frames'] = j['frames']
        self.nice = p.set['nice']
        if p.set['keep_awake']:
            self.awake()
        if j['gpu']:
            self.wait_turn(p)
            p = Project(j['project'], j['engine'])                          # it may have changed while waiting
            if j['frames']:
                p.data['stills_frames'] = j['frames']
        if not j['force'] and p.gate(step):
            raise Failed(p.gate(step))
        self.state.update(status='running', running_since=now())
        building = FileLock(p.meta / 'building.lock')
        while not building.acquire():
            self.state.update(status='waiting', waiting='Waiting for another step of this video')
            self.save()
            if self.stopped():
                raise Stopped
            time.sleep(1)
        self.state.update(status='running')
        self.state.pop('waiting', None)
        p = Project(j['project'], j['engine'])                              # settings may have changed while another step was working
        if j['frames']:
            p.data['stills_frames'] = j['frames']
        try:
            if not j['force'] and p.gate(step):
                raise Failed(p.gate(step))
            self.build(p, step, building)
        finally:
            building.release()

    def build(self, p, step, building):
        with p.lock():
            version = p.snapshot()
        cast = p.cast_hold()
        inputs, key = p.inputs(step), p.result_key(step)
        self.state.update(version=version, result=key, engine=p.frame_spec(step)['engine'] if step not in NO_GPU else None)
        stages = p.with_deps(p.step_stages(step))
        keys = {s.id: p.stage_key(s.id) for s in stages}
        scenes = p.scenes() if p.kind == 'film' else []
        phases = [(f'say-{c.id}', f'Voice: {c.title}', f'{c.id}/stage/voice') for c in scenes]
        for s in stages:
            if s.id == 'events':
                phases += [(f'frames-{c.id}', c.title, f'{c.id}/shoot/{step}') for c in scenes]
            phases.append((s.id, s.label, f'{p.id}/stage/{s.id}'))
        self.rate_key = self.rate_name(p, step) if step not in NO_GPU else None
        if step not in NO_GPU and p.kind != 'film':
            if self.can_compare(p, step):
                phases.append(('compare', 'Find what changed', f'{p.id}/compare'))
            phases.append(('frames', 'Render frames', self.rate_key))
        if step in ('preview', 'draft', 'final'):
            phases.append(('video', 'Make the video', f'{p.id}/video/{step}'))
            if self.beat(p):
                phases.append(('beat', 'Check the beat', f'{p.id}/beat/{step}'))
        self.plan(phases)
        p.prepare_work()
        env = {**p.env(), 'REEL_VOICE': '1' if p.voice_on else '0', 'UNREAL_ROOT': p.set['unreal_root']}
        fresh = self.job['fresh']
        for c in scenes:
            self.say(p, c, fresh)
        for s in stages:
            if s.id == 'events':
                for c in scenes:
                    self.shoot(p, c, step, fresh)
            if not fresh and p.built(s) or not fresh and p.from_cache(s, keys[s.id]):
                self.end(s.id, 'kept')
                continue
            self.begin(s.id)
            self.build_stage(p, s, env)
            q = Project(p.id, self.job['engine'])
            q.hold = p.hold                                                # a change to a character only counts for the next job
            for a, b in zip(q.scenes() if p.kind == 'film' else [], scenes):
                a.hold = b.hold
            if q.stage_key(s.id) != keys[s.id]:
                raise Failed(f'The files of "{s.label}" were changed while it was being built. Start again to use the new ones.')
            p.mark_built(s, keys[s.id])
            self.end(s.id)
        result = p.result_dir(key)
        tmp = result.with_name(f'.new_{key}')
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        r = dict(key=key, step=step, version=version, job=self.id, inputs=inputs, stages=keys, cast={i: n for i, n in cast.items() if any(k.startswith("Cast: ") for k in inputs)}, files=[], checks=[], warnings=[])
        try:
            if step == 'voice':
                self.take(p, tmp, r, 'audio/voice.wav', 'voice.wav')
                self.take(p, tmp, r, 'audio/subs.ass', 'captions.ass')
                r['timing'] = read_json(p.dir / 'audio/timing.json')
            elif step == 'board':
                r.update(self.board(p, tmp, r))
            elif step == 'mix':
                self.take(p, tmp, r, 'audio/mix.wav', 'mix.wav')
            elif p.kind == 'film':
                self.join(p, step, tmp, r)
            else:
                self.pictures(p, step, tmp, r, building, env)
            r.update(made=now(), checks=self.state['checks'], warnings=self.state['warnings'], seconds=round(now() - self.state['running_since'], 1))
            write_json(tmp / 'result.json', r)
            with p.lock():
                old = p.result(key)
                if old and old.get('approved') and not fresh:
                    r['approved'] = old['approved']
                    write_json(tmp / 'result.json', r)
                shutil.rmtree(result, ignore_errors=True)
                os.replace(tmp, result)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        with p.lock():
            p.prune_cache()

    def say(self, p, c, fresh):
        """The voice of one scene of a film. Only spoken again when its own text changed."""
        s, id = c.stages()['voice'], f'say-{c.id}'
        key = c.stage_key('voice')
        with FileLock(c.meta / 'building.lock'):
            if not fresh and (c.built(s) or c.from_cache(s, key)):
                self.cuts(c)
                return self.end(id, 'kept')
            self.begin(id)
            c.prepare_work()
            self.build_stage(c, s, c.env())
            if Project(c.id).stage_key('voice') != key:
                raise Failed(f'The text of "{c.title}" was changed while it was being spoken. Start again to use the new one.')
            c.mark_built(s, key)
            self.cuts(c)
            self.end(id)

    def cuts(self, c):
        """The shot list of a scene, with the times of its voice. Takes no time, so it has no line of its own."""
        s = c.stages().get('shots')
        if s and not c.built(s) and not c.from_cache(s, c.stage_key('shots')):
            c.prepare_work()
            self.build_stage(c, s, c.env())
            c.mark_built(s, c.stage_key('shots'))

    @staticmethod
    def rate_name(p, step):
        q = p.frame_spec(step)
        return f'{p.id}/frame/{step if step != "test" else "final"}/{q["engine"]}/{p.set["width"]}x{p.set["height"]}@{q["percent"]}/{q["samples"] or q["fast"]}'

    look_from = 0

    def look_over(self, c, step, env, start=0):
        """Limbs through things, hands that miss, jumps, and all hands and faces enlarged in build/look.jpg. Only advice, never a reason to stop."""
        if not c.web or step not in ('draft', 'final') or not c.scene_stage(step).outputs[0].endswith('.three'):
            return
        self.look_from = start
        try:
            self.run(['python3', ROOT / 'pipeline/three_frames.py', 'look', c.dir], env=env)
        except Failed:
            self.state['warnings'].append(f'"{c.title}" could not be looked over for blunders, see the log.')

    def shoot(self, p, c, step, fresh):
        """All pictures of one scene of a film. Sound and captions belong to the film, so changing them never costs a frame."""
        self.part, self.shots, self.rate_key = c.id, [], self.rate_name(c, step)
        spec, out, env = c.frame_spec(step), c.frame_dir(step), {**c.env(), 'REEL_VOICE': '1' if c.voice_on else '0', 'UNREAL_ROOT': c.set['unreal_root']}
        part = next(x for x in read_json(p.dir / 'audio/timing.json')['scenes'] if c.id.endswith('--' + x['id']))
        want = part['frames']
        if self.state.get('frames'):
            self.state['frames'] = {**self.state['frames'], 'done': 0, 'total': want, 'before': 0}       # the counter of the scene before is over
        with FileLock(c.meta / 'building.lock'):
            c.prepare_work()
            for s in c.with_deps(['scene', 'info']):
                key = c.stage_key(s.id)
                if not fresh and (c.built(s) or c.from_cache(s, key)):
                    continue
                self.begin('frames')
                self.build_stage(c, s, env)
                q = Project(c.id)
                q.hold = c.hold
                if q.stage_key(s.id) != key:
                    raise Failed(f'The files of "{c.title}" were changed while it was being built. Start again to use the new ones.')
                c.mark_built(s, key)
            info = read_json(c.dir / 'build/scene.json')
            if (info['first'], info['last'], info['fps']) != (1, want, p.set['fps']):
                raise Failed(f'"{c.title}" has frames {info["first"]} to {info["last"]} at {info["fps"]:g} per second, but the film needs exactly {want} at {p.set["fps"]}. The length comes from the voice, do not set it in the scene.')
            self.look_over(c, step, env, part['start'])
            scene = c.stage_file(c.scene_stage(step), c.scene_stage(step).outputs[0])
            pin = scene.with_name(f'pinned_{self.id}{scene.suffix}')
            link_or_copy(scene, pin)
        frames = list(range(1, want + 1))
        out.mkdir(parents=True, exist_ok=True)
        if fresh and step != 'final':
            for f in frames:
                (out / f'{f:04d}.{spec["format"]}').unlink(missing_ok=True)
        try:
            if self.can_compare(c, step):
                self.reuse(c, step, pin, out, spec['format'], frames, info, env)
            self.render(c, pin, out, spec, frames, env)
            if not self.proven(out, spec['format']):
                self.render(c, pin, out, spec, frames, env)
        finally:
            pin.unlink(missing_ok=True)
        self.done = [*getattr(self, 'done', []), dict(project=c, dir=out, ext=spec['format'], info=info, engine=spec['engine'], percent=spec['percent'], rate=self.state['frames'].get('rate'))]
        self.part = None

    def join(self, p, step, tmp, r):
        """One video from the pictures of all scenes, squeezed only once."""
        fps, shots, scenes, at, S = p.set['fps'], [], [], 0, self.done
        for d in S:
            n = d['info']['last']
            scenes.append(dict(id=d['project'].id.split('--')[1], title=d['project'].title, first=at + 1, last=at + n))
            shots += [dict(name=f'{d["project"].title}: {x["name"]}', first=x['first'] + at, last=x['last'] + at) for x in d['info']['shots']]
            at += n
        pc = p.set[f'{step}_percent']
        size = [int(p.set[k] * pc / 100) // 2 * 2 for k in ('width', 'height')]
        engines = sorted({d['engine'] for d in S})
        r.update(shots=shots, scenes=scenes, fps=fps, total=at, size=size, engine=engines[0] if len(engines) == 1 else 'mixed', timing=read_json(p.dir / 'audio/timing.json'), cast_in={d['project'].id: d['project'].hold | {i: v['n'] for i, v in d['project'].pins().items() if v.get('n')} for d in S if d['project'].cast_used()})
        subs = None
        if p.voice_on and p.set['captions']:
            subs = self.dir / 'captions.ass'
            shutil.copy2(p.dir / 'audio/subs.ass', subs)
        self.begin('video')
        self.encode(p, step, [(d['dir'], d['ext'], 1, d['info']['last']) for d in S], fps, p.dir / 'audio/mix.wav', subs, tmp / f'{step}.mp4', size)
        r['files'].append(f'{step}.mp4')
        r['bytes'] = (tmp / f'{step}.mp4').stat().st_size
        first = S[0]
        self.run(['ffmpeg', '-y', '-v', 'error', '-i', first['dir'] / f'{first["info"]["last"] // 2 + 1:04d}.{first["ext"]}', '-vf', 'scale=360:-2', '-frames:v', '1', '-update', '1', tmp / 'poster.jpg'])
        link_or_copy(tmp / f'{step}.mp4', p.dir / 'out' / f'{step}.mp4')
        self.end('video')

    def board(self, p, tmp, r):
        """The storyboard is not a video: the page shows the pictures while it plays the voice."""
        t, cards, fps = read_json(p.dir / 'audio/timing.json'), read_json(p.dir / 'build/board.json'), p.set['fps']
        self.take(p, tmp, r, 'audio/guide.wav' if 'guide' in p.stages() else 'audio/voice.wav', 'voice.wav')
        for c in cards:
            self.take(p, tmp, r, f'build/board/{c["file"]}', c['file'])
        at = lambda s: round(s * fps) + 1
        if p.kind != 'film':
            return dict(timing=t, fps=fps, total=round(t['total'] * fps), size=[p.set['width'], p.set['height']], shots=[{**self.card(c), 'name': c['name'], 'first': at(c['start']), 'last': at(c['end']) - 1} for c in cards])
        names = {c.id.split('--')[1]: c.title for c in p.scenes()}
        return dict(timing=t, fps=fps, total=round(t['total'] * fps), size=[p.set['width'], p.set['height']], scenes=[dict(id=s['id'], title=names[s['id']], first=at(s['start']), last=at(s['end']) - 1) for s in t['scenes']],
                    shots=[dict(self.card(c), name=f'{names[c["scene"]]}: {c.get("name") or c["what"]}', first=at(c['start']), last=at(c['end']) - 1, scene=c['scene']) for c in cards])

    def card(self, c):
        return {k: v for k, v in c.items() if k not in ('start', 'end', 'drawn')}

    def take(self, p, tmp, r, src, name):
        if (p.dir / src).exists():
            link_or_copy(p.dir / src, tmp / name)
            r['files'].append(name)

    def build_stage(self, p, s, env):
        """Old outputs are moved aside, not overwritten: older results still share them, and they come back if this fails."""
        aside = []
        if p.set['threads'] and s.cmd[0] == 'blender':
            s.cmd[2:2] = ['-t', str(p.set['threads'])]
        try:
            for o in s.outputs:
                f = p.stage_file(s, o)
                f.parent.mkdir(parents=True, exist_ok=True)
                if f.exists():
                    b = f.with_name(f'.old_{f.name}')
                    os.replace(f, b)
                    aside.append((b, f))
            self.run(s.cmd, cwd=p.work if s.cwd == 'work' else ROOT, env=env)
            lost = [o for o in s.outputs if not p.stage_file(s, o).is_file()]
            if lost:
                raise Failed(f'{s.label} did not write {", ".join(lost)}')
        except BaseException:
            for b, f in aside:
                os.replace(b, f)
            raise
        for b, _ in aside:
            b.unlink(missing_ok=True)

    def beat(self, p):
        m = p.music()
        return p.kind == 'car' and m and m.get('bpm')

    def pictures(self, p, step, tmp, r, building, env):
        info = read_json(p.work / 'build/scene.json')
        self.look_over(p, step, env)
        spec, frames = p.frame_spec(step), self.choose(p, step, info)
        out, ext = p.frame_dir(step), spec['format']
        out.mkdir(parents=True, exist_ok=True)
        if self.job['fresh'] and step != 'final':
            for f in frames:
                (out / f'{f:04d}.{ext}').unlink(missing_ok=True)
        # from here on everything is pinned: scripts may change, a new build may run, this render keeps its own files
        stage = p.scene_stage(step)
        scene = p.stage_file(stage, stage.outputs[0])
        pin = scene.with_name(f'pinned_{self.id}{scene.suffix}')
        link_or_copy(scene, pin)                                           # same folder, because textures are found relative to it
        audio, subs = None, None
        if step in ('preview', 'draft', 'final'):
            m = p.music()
            src = p.dir / 'audio/mix.wav' if p.kind == 'explainer' else p.path(m['file']) if m else None
            if src:
                audio = self.dir / ('audio' + src.suffix)
                long = self.seconds(src)
                video = (info['last'] - info['first'] + 1) / info['fps']
                if p.kind == 'car' and long and long < video - .1:
                    self.state['warnings'].append(f'The song is {long:.1f} s long, the video {video:.1f} s: the end is silent.')
                shutil.copy2(src, audio)                                   # a real copy: nobody can change it while we render
            if p.voice_on and p.set['captions']:
                subs = self.dir / 'captions.ass'
                shutil.copy2(p.dir / 'audio/subs.ass', subs)
        building.release()
        self.state['pinned'] = True
        try:
            if self.can_compare(p, step):
                self.reuse(p, step, pin, out, ext, frames, info, env)
            self.render(p, pin, out, spec, frames, env)
            if not self.proven(out, ext):
                self.render(p, pin, out, spec, frames, env)
        finally:
            pin.unlink(missing_ok=True)
        got = [f for f in frames if self.good(out / f'{f:04d}.{ext}')]
        r.update(shots=info['shots'], fps=info['fps'], total=info['last'] - info['first'] + 1, size=[int(x * spec['percent'] / 100) // (1 if step in ('stills', 'test') else 2) * (1 if step in ('stills', 'test') else 2) for x in spec['size']], engine=spec['engine'], frame_dir=out.name)
        rate = self.state['frames'].get('rate') or (read_json(STATS, {}) or {}).get(self.rate_key)
        r['rate'] = rate
        if step in ('stills', 'test'):
            for f in got:
                link_or_copy(out / f'{f:04d}.{ext}', tmp / f'{f:04d}.{ext}')
                r['files'].append(f'{f:04d}.{ext}')
            if step == 'test' and rate:
                r['estimate'] = round(rate * r['total'])
            return
        self.begin('video')
        name = f'{step}.mp4'
        self.encode(p, step, [(out, ext, frames[0], len(frames))], info['fps'], audio, subs, tmp / name)
        r['files'].append(name)
        r['bytes'] = (tmp / name).stat().st_size
        mid = frames[len(frames) // 3]
        self.run(['ffmpeg', '-y', '-v', 'error', '-i', out / f'{mid:04d}.{ext}', '-vf', 'scale=360:-2', '-frames:v', '1', '-update', '1', tmp / 'poster.jpg'])
        self.end('video')
        if self.beat(p):
            self.begin('beat')
            cuts = [s['first'] - info['first'] + 1 for s in info['shots'][1:]]
            if cuts:
                code, lines = self.run(['python3', ROOT / '.claude/skills/beat-synced-video/scripts/beat_check.py', tmp / name, '--bpm', p.music()['bpm'], '--cuts', ','.join(map(str, cuts))], ok=(0, 1))
                r['beat'] = dict(ok=code == 0, lines=[l for l in lines if l.startswith(('cut ', 'worst '))])
                if code:
                    self.state['warnings'].append('Beat check: ' + (lines[-1] if lines else 'could not be done'))
            self.end('beat')
        if step != 'preview':                                              # an easy to find copy for people
            link_or_copy(tmp / name, p.dir / 'out' / f'{step}_{spec["engine"]}.mp4')

    def choose(self, p, step, info):
        F, L = info['first'], info['last']
        if step == 'stills':
            own = p.data.get('stills_frames')
            if own:
                bad = [f for f in own if not isinstance(f, int) or not F <= f <= L]
                if bad:
                    raise Failed(f'Frame {bad[0]} does not exist, this video has frames {F} to {L}')
                return sorted(set(own))
            return [round(s['first'] + (s['last'] - s['first']) * .6) for s in info['shots']]
        if step == 'test':
            n = min(p.set['test_frames'], L - F + 1)
            return sorted({round(F + (L - F) * (i + .5) / n) for i in range(n)})
        return list(range(F, L + 1))

    def seconds(self, f):
        t = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True, env=self.env).stdout.strip()
        return float(t) if re.fullmatch(r'[\d.]+', t) else None

    @staticmethod
    def good(f):
        """A finished picture file, not one cut off by a crash."""
        try:
            with open(f, 'rb') as x:
                x.seek(0, 2)
                if x.tell() < 200:
                    return False
                x.seek(-12, 2)
                end = x.read()
        except OSError:
            return False
        return end[4:8] == b'IEND' if str(f).endswith('.png') else end.endswith(b'\xff\xd9')

    # ---- frames that look the same as in an earlier version are taken over
    def can_compare(self, p, step):
        return step in ('preview', 'draft', 'test', 'final') and p.frame_spec(step)['engine'] == 'blender' and not self.job['fresh']

    def reuse(self, p, step, scene, out, ext, frames, info, env):
        """Every frame has a fingerprint of all that is in it. Where an earlier version has the same one, its picture is linked. Two of them are rendered anyway, see proven()."""
        need = [f for f in frames if not self.good(out / f'{f:04d}.{ext}')]
        if not need:
            return self.end('compare', 'kept') if not self.part else None
        self.begin('compare' if not self.part else 'frames')
        look, file = p.look_key(step), out / 'prints.json'
        mine = read_json(file) or {}
        if mine.get('look') != look:
            tmp = self.dir / 'prints.json'
            try:
                self.run(['blender', '-b', scene, '--python-exit-code', '1', '--python', ROOT / 'pipeline/prints.py', '--', tmp, f'{info["first"]}-{info["last"]}'], env=env)
                mine = dict(look=look, **(read_json(tmp) or {}))
            except Failed as x:                                            # then everything is rendered, as without fingerprints
                self.log(f'no fingerprints: {x}')
                return self.end('compare', remember=False) if not self.part else None
            write_json(file, mine)
        have = mine.get('frames') or {}
        if have and not (out / 'reused.json').exists():
            for d in sorted((d for d in out.parent.glob(out.name.rsplit('-', 1)[0] + '-*') if d != out), key=lambda d: d.stat().st_mtime, reverse=True):
                old = read_json(d / 'prints.json') or {}
                if old.get('look') != look:
                    continue
                same = [f for f in need if have.get(str(f)) and have[str(f)] == (old.get('frames') or {}).get(str(f)) and self.good(d / f'{f:04d}.{ext}')]
                if len(same) < 4:
                    continue
                probe = [same[len(same) // 3], same[len(same) * 2 // 3]]
                take = [f for f in same if f not in probe]
                write_json(out / 'reused.json', dict(source=d.name, take=take, probe=probe))      # first the note, then the pictures: a stop in between is checked later
                for f in take:
                    link_or_copy(d / f'{f:04d}.{ext}', out / f'{f:04d}.{ext}')
                self.log(f'{len(take)} of {len(frames)} frames look the same as in {d.name}')
                break
        if not self.part:
            self.end('compare')

    def proven(self, out, ext):
        """The two frames that were rendered although they should look the same really do. If not, none of the taken over ones can be trusted."""
        note = read_json(out / 'reused.json')
        if not note:
            return True
        old, worst = out.parent / note['source'], 0
        for f in note['probe']:
            a, b = old / f'{f:04d}.{ext}', out / f'{f:04d}.{ext}'
            t = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', str(a), '-i', str(b), '-lavfi', 'psnr', '-f', 'null', '-'], capture_output=True, text=True, stdin=subprocess.DEVNULL, env=self.env)
            m = re.search(r'average:(inf|[\d.]+)', t.stderr)
            worst = max(worst, 0 if m and m[1] == 'inf' else 1 / float(m[1]) if m and float(m[1]) else 1)
        ok = worst < 1 / 38                                                # noise of the same scene is far above 38 dB
        if not ok:
            self.log('the check frames differ, all frames are rendered again')
            for f in note['take']:
                (out / f'{f:04d}.{ext}').unlink(missing_ok=True)
        (out / 'reused.json').unlink()
        return ok

    def render(self, p, scene, out, spec, frames, env):
        ext = spec['format']
        name = lambda f: out / f'{f:04d}.{ext}'
        for f in frames:
            if name(f).exists() and not self.good(name(f)):
                name(f).unlink()
        have = {f for f in frames if name(f).exists()}
        known = self.stats.get(self.rate_key)
        fr = self.state['frames'] = dict(total=len(frames), done=len(have), before=len(have), rate=known, measured=False, dir=out.name, project=p.id, last=max(have, default=None))
        if len(have) == len(frames):
            self.end('frames', 'kept')
            return
        self.begin('frames')
        first = []                                                         # (time, count) once the first new frame is there: loading is not render time

        def look():
            n = {f for f in frames if name(f).exists()}
            parts = [q for d in out.glob('.part_*') if d.is_dir() for q in d.glob('*.jp*g')]        # Unreal collects them at the end
            done = min(len(frames), len(n) + len(parts))
            if done != fr['done']:
                new = n - have
                have.update(new)
                fr.update(done=done, sample=None)
                if new:
                    fr['last'] = max(new)
                first.append((time.time(), done))
                while len(first) > 2 and first[0][0] < time.time() - 90:          # speed of the last minute and a half, loading and saving included
                    first.pop(0)
                if len(first) > 3 or not self.shots:
                    fr.update(rate=round((first[-1][0] - first[0][0]) / (done - first[0][1]), 3), measured=True) if done > first[0][1] else None
                elif len(self.shots) > 1:
                    fr.update(rate=round(sum(self.shots[1:]) / len(self.shots[1:]), 3), measured=True)
        e = {**env, 'REEL_FORMAT': ext}
        if spec['fast']:
            e['REEL_FAST'] = spec['fast']
        for t in range(1, 9):
            todo = [f for f in frames if not self.good(name(f))]
            if not todo:
                break
            whole = len(frames) > 1 and frames == list(range(frames[0], frames[-1] + 1))
            pick = f'{frames[0]}-{frames[-1]}' if whole else ','.join(map(str, frames))
            begun, before = time.time(), len(todo)
            try:
                if spec['engine'] == 'three':
                    self.run(['python3', ROOT / 'pipeline/three_frames.py', 'frames', scene, out, spec['percent'], pick], env=e, watch=look)
                elif spec['engine'] == 'unreal':
                    self.run([ROOT / 'unreal/render.sh', scene, out, spec['percent'], 1 if spec['samples'] < 32 else 4, pick], env=e, watch=look)
                else:
                    th = ['-t', str(p.set['threads'])] if p.set['threads'] else []
                    self.run(['blender', '-b', *th, scene, '--python-exit-code', '1', '--python', ROOT / 'pipeline/frames.py', '--', out, spec['percent'], spec['samples'], pick], env=e, watch=look)
            except Failed as x:
                left = len([f for f in frames if not self.good(name(f))])
                if left == before and (e.get('REEL_KEEP') == '0' or spec['engine'] != 'blender' or spec['fast']):      # no progress at all, also with less memory
                    raise
                self.log(f'restart {t} after: {x}')
                e['REEL_KEEP'] = '0'                                       # needs less memory
                continue
        todo = [f for f in frames if not self.good(name(f))]
        if todo:
            raise Failed(f'{len(todo)} frames are still missing after several tries')
        look()
        if self.shots and len(frames) < 40:                                # few frames: their own times are the most exact, the first one also loads the scene
            use = self.shots[1:] or self.shots
            fr.update(rate=round(sum(use) / len(use), 3), measured=True)
        elif len(frames) - fr['before'] > 40 and len(first) > 3 and self.shots:   # the whole run counts for the next estimate
            fr.update(rate=round((now() - self.phase('frames')['started']) / (len(frames) - fr['before']), 3))
        if fr['measured']:
            self.remember(self.rate_key, fr['rate'])
        self.end('frames', remember=False)

    def encode(self, p, step, parts, fps, audio, subs, out, size=None):
        """parts = [(folder, ending, first frame, how many)], one after the other."""
        HD = 'out_color_matrix=bt709:out_range=tv'                         # the colours of HD video, and said so in the file. Without it jpg pictures get other ones, and players show them too bright
        s, total = p.set, sum(n for *_, n in parts)
        vf = [f'scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos:{HD}', 'setsar=1']
        if subs:                                                           # run inside the job folder, so no path needs quoting inside the filter
            link = self.dir / 'fonts'
            if not link.exists():
                link.symlink_to(ROOT / 'fonts')
            vf.append('subtitles=captions.ass:fontsdir=fonts')
        if step != 'preview' and s['grain']:
            vf.append(f'noise=alls={s["grain"]}:allf=t')
        vf += ['format=yuv420p', 'setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709']
        crf = s[f'{step}_crf'] if step != 'preview' else 23
        pics = [x for d, ext, first, n in parts for x in ('-framerate', f'{fps:g}', '-start_number', first, '-t', f'{n / fps:.4f}', '-i', d / f'%04d.{ext}')]
        same = ''.join(f'[{i}:v]scale={size[0]}:{size[1]}:flags=lanczos:{HD},setsar=1,format=yuv444p[p{i}];' for i in range(len(parts))) if size else ''
        graph = (same + ''.join(f'[p{i}]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0,' if size else '[0:v]') + ','.join(vf) + '[v]'
        part = out.with_name('.part.mp4')
        self.run(['ffmpeg', '-y', '-v', 'error', *pics, *(['-i', audio] if audio else []), '-filter_complex', graph, '-map', '[v]', '-c:v', 'libx264', '-crf', crf, '-preset', 'slow' if step == 'final' else 'medium' if step == 'draft' else 'veryfast',
                  *(['-c:a', 'aac', '-b:a', '256k', '-map', f'{len(parts)}:a'] if audio else []), '-frames:v', total, '-t', f'{total / fps:.4f}', '-movflags', '+faststart', part], cwd=self.dir)
        n = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', str(part)], capture_output=True, text=True, env=self.env).stdout.strip().strip(',')
        if n != str(total):
            raise Failed(f'The video has {n} frames instead of {total}')
        os.replace(part, out)


if __name__ == '__main__':
    Worker(sys.argv[1]).main()
