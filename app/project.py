"""One video = one folder in videos/. Knows its steps, what they depend on, its results and its versions.

A result belongs to the exact inputs it was made from (scripts, settings, songs, Blender version). Its key is the
hash of those inputs. So "outdated" is never guessed from file times, and going back to an old version makes the
old results current again without rendering anything."""
import json, os, re, shutil, time
from pathlib import Path
from . import settings as st, story
from .core import (CAST, ID_RE, ROOT, STATE, VIDEOS, FileLock, StudioError, big_file_sign, data_hash, file_hash, is_locked,
                   link_or_copy, now, read_json, tool_version, write_json, sync)

PART = '--'                                                              # FILM--s01 is a scene inside videos/FILM/scenes/s01
SOURCE_EXT = {'.py', '.js', '.json', '.md', '.txt', '.sh'}
NOT_SOURCE = {'work', 'build', 'out', 'audio', 'refs', '__pycache__'}
RENDER_CODE = ['pipeline/frames.py', 'kit/cycles_gpu.py']
THREE_CODE = ['pipeline/three_frames.py']                                  # look_over.js only looks, it never changes a picture
UNREAL_CODE = ['unreal/render.sh', 'unreal/helper.py', 'unreal/export_scene.py', 'unreal/build_level.py', 'unreal/queue.py']
CAR_TEMPLATE = {
    'kind': 'car', 'music': {'file': 'assets/music/cigarettes_cut.wav', 'bpm': 144}, 'plate': ['BE', '5806'],
    'needs': [
        {'path': 'assets/sketchfab/rs6_c6/rs6.glb', 'what': 'Car model', 'how': 'Download as GLB with a free Sketchfab account. Not for commercial use.', 'url': 'https://sketchfab.com/3d-models/2009-audi-rs6-63719bba5217434c94fed1ee7a985142'},
        {'path': 'assets/polyhaven/fir_tree_01', 'what': 'Trees', 'fetch': 'blend:fir_tree_01:2k'},
        {'path': 'assets/polyhaven/fir_sapling_medium', 'what': 'Small trees', 'fetch': 'blend:fir_sapling_medium:2k'},
        {'path': 'assets/polyhaven/snow_02', 'what': 'Snow', 'fetch': 'blend:snow_02:4k'},
        {'path': 'assets/polyhaven/snow_05', 'what': 'Snow', 'fetch': 'blend:snow_05:4k'},
        {'path': 'assets/polyhaven/rural_winter_roadside', 'what': 'Sky', 'fetch': 'hdri:rural_winter_roadside:4k'}],
    'chain': [
        {'id': 'arms', 'label': 'Coat of arms', 'script': 'scripts/swiss_arms.py', 'plain': True, 'out': ['assets/rs6/ch.png', 'assets/rs6/be.png']},
        {'id': 'plate', 'label': 'Number plates', 'script': 'scripts/swiss_plate.py', 'plain': True, 'args': '$plate', 'out': ['assets/rs6/plate_rear.png', 'assets/rs6/plate_front.png', 'assets/rs6/plate_rear_h.npy', 'assets/rs6/plate_front_h.npy']},
        {'id': 'car', 'label': 'Car', 'script': 'scripts/rs6_car.py', 'out': 'build/rs6_black.blend'},
        {'id': 'detail', 'label': 'Details', 'script': 'scripts/rs6_detail.py', 'on': 'build/rs6_black.blend', 'out': 'build/rs6_ready.blend'},
        {'id': 'forest', 'label': 'Forest and road', 'script': 'scripts/rs6_forest.py', 'on': 'build/rs6_ready.blend', 'out': 'build/rs6_forest.blend'},
        {'id': 'anim', 'label': 'Cameras and cuts', 'script': 'scripts/rs6_anim.py', 'on': 'build/rs6_forest.blend', 'out': 'build/rs6_anim.blend'},
        {'id': 'play', 'label': 'Light preview scene', 'script': 'scripts/rs6_play.py', 'on': 'build/rs6_anim.blend', 'out': 'build/rs6_play.blend', 'after': 'anim', 'side': True},
        {'id': 'snow', 'label': 'Snow', 'script': 'scripts/rs6_snow.py', 'on': 'build/rs6_anim.blend', 'out': 'build/rs6_snow.blend', 'after': 'anim'},
        {'id': 'look', 'label': 'Light and colour', 'script': 'scripts/rs6_look.py', 'on': 'build/rs6_snow.blend', 'out': 'build/rs6_final.blend'}],
    'timing_from': 'anim', 'preview_from': 'play', 'final_from': 'look',
}
REEL_TEMPLATE = {                                                          # a small one of the same kind: cubes, no assets to get
    'kind': 'car', 'music': {'file': 'music/industrial_cinematic.mp3', 'bpm': None},
    'chain': [
        {'id': 'scene', 'label': 'Scene', 'script': 'scripts/scene.py', 'out': 'build/scene.blend'},
        {'id': 'cut', 'label': 'Cameras and cuts', 'script': 'scripts/cut.py', 'on': 'build/scene.blend', 'out': 'build/cut.blend'}],
    'timing_from': 'cut', 'preview_from': 'cut', 'final_from': 'cut',
}
TEXT = {  # step -> label, what it is for
    'story': ('Story', 'What kind of video, what happens in it, and why anybody would watch'),
    'script': ('Script', 'What is said, and the sources for it'), 'voice': ('Voice', 'Speech and word timing'),
    'preview': ('Motion', 'Rough moving version: judge cuts and cameras'), 'stills': ('Look', 'One real picture per shot: judge light, colour, details'),
    'mix': ('Sound', 'Voice, music and effects together'), 'draft': ('Draft', 'The whole video, small and quick'),
    'test': ('Test frames', 'A few frames in final quality: the real render time'), 'final': ('Final', 'Full quality'),
    'board': ('Storyboard', 'Voice, cuts and sound with simple pictures. Is it interesting, or not yet')}
WHAT = {'character': 'Character', 'object': 'Object', 'room': 'Room'}         # kinds of cast members
ASKS = re.compile(r'''\bcast\b|import\s*\{[^}]*\buse\b[^}]*\}\s*from\s*['"]kit['"]''')      # Python takes use() from kit/cast.py, three.js scenes from the kit
USES = re.compile(r'''\buse\(\s*['"]([A-Za-z0-9][A-Za-z0-9_-]*)['"]''')
ORDER = {'film': ['story', 'script', 'board', 'draft', 'final'], 'cast': ['stills', 'preview'], 'car': ['story', 'preview', 'stills', 'draft', 'test', 'final'], 'explainer': ['story', 'script', 'voice', 'board', 'stills', 'mix', 'preview', 'draft', 'test', 'final']}
READ = {'story', 'script'}                                                  # written, not made
NO_GPU = {'story', 'script', 'voice', 'mix', 'board'}


def home(id):
    """The folder an id stands for."""
    film, _, part = id.partition(PART)
    return VIDEOS / film / 'scenes' / part if part else CAST / id if (CAST / id).is_dir() else VIDEOS / id


class Stage:
    """One building block: script in, files out. Paths are relative to the video folder."""

    def __init__(self, id, label, deps, own, outputs, cmd, gpu=False, cwd=None, scene=None):
        self.id, self.label, self.deps, self.own, self.outputs, self.cmd, self.gpu, self.cwd, self.scene = id, label, deps, own, outputs, cmd, gpu, cwd, scene


def all_ids():
    if not VIDEOS.is_dir():
        return []
    return sorted(p.name for p in VIDEOS.iterdir() if p.is_dir() and ID_RE.fullmatch(p.name) and ((p / 'reel.json').is_file() or (p / 'script.json').is_file()))


def every_id():
    """All videos and the scenes of all films."""
    out = []
    for v in all_ids():
        out.append(v)
        try:
            out += [f'{v}{PART}{s}' for s in (read_json(VIDEOS / v / 'reel.json') or {}).get('scenes') or []]
        except StudioError:
            pass
    return out


def cast_ids():
    return sorted(p.name for p in CAST.iterdir() if p.is_dir() and ID_RE.fullmatch(p.name) and (p / 'reel.json').is_file()) if CAST.is_dir() else []


def control_values(data):
    """What the sliders and colours of a cast member stand on, with the defaults for the rest."""
    own = data.get('values') or {}
    return {c['id']: own.get(c['id'], c['default']) for c in data.get('controls') or []}


def cast_sign(folder, web=False):
    """What a cast member looks like: its code and the values of its controls. Title and comments do not count. build.py is for Blender, build.js for three.js"""
    return data_hash([file_hash(folder / ('build.js' if web else 'build.py')), control_values(read_json(folder / 'reel.json') or {})])


class Project:
    def __init__(self, id, engine=None):
        if not isinstance(id, str) or not ID_RE.fullmatch(id):
            raise StudioError('a video name may only contain letters, numbers, - and _')
        self.id, self.dir, self.film = id, home(id), id.partition(PART)[0] if PART in id else None
        self.data = read_json(self.dir / 'reel.json') or {}
        self.script = read_json(self.dir / 'script.json') or {}
        self.story = read_json(self.dir / 'story.json') if PART not in id else None      # only videos that were begun with a type of script. The others work as before
        if not self.data and not self.script:
            raise StudioError(f'there is no video called {id}')
        if not isinstance(self.data, dict) or not isinstance(self.script, dict):
            raise StudioError(f'{id}: reel.json and script.json must be JSON objects')
        self.kind = self.data.get('kind') or 'explainer'
        if self.kind not in ORDER:
            raise StudioError(f'{id}: unknown kind {self.kind!r} in reel.json')
        self.title = self.data.get('title') or self.script.get('title') or id
        above = (read_json(VIDEOS / self.film / 'reel.json') or {}) if self.film else {}
        self.set, self.set_from = st.merged(self.kind, self.data.get('settings'), engine, {**({'width': 1920, 'height': 1080}), **(above.get('settings') or {})} if self.film else None)
        own = [(self.dir / f).is_file() for f in ('scene.js', 'scene.py')] if self.kind == 'explainer' else [False, True]
        self.web = own[0] and (self.set['engine'] == 'three' or not own[1])      # drawn by three.js. Without a scene.js there is nothing it could draw
        if self.kind != 'film' and self.web != (self.set['engine'] == 'three'):
            self.set['engine'] = 'three' if self.web else 'blender'
        self.meta = self.dir / '.studio'
        self.voice_on = self.kind in ('explainer', 'film') and (above if self.film else self.data).get('voice', True) is not False
        self._stages = self._cast = self._scenes = None
        self.hold = {}                                                     # cast versions a running job works with

    # ---- places
    @property
    def work(self):
        """Car scripts run in work/, which looks like the project root to them: own build/ and scripts/, shared assets."""
        return self.dir / 'work' if self.kind == 'car' else self.dir

    def path(self, p):
        """A path from reel.json. Must stay inside the project."""
        q = os.path.normpath(os.path.join(ROOT, str(p)))
        if not q.startswith(str(ROOT) + os.sep):
            raise StudioError(f'{p} is outside the project folder')
        return ROOT / os.path.relpath(q, ROOT)

    def prepare_work(self):
        if self.kind != 'car':
            (self.dir / 'build').mkdir(exist_ok=True)
            (self.dir / 'audio').mkdir(exist_ok=True)
            return
        w = self.work
        for d in ('build', 'renders', 'assets'):
            (w / d).mkdir(parents=True, exist_ok=True)
        own = {o.split('/')[1] for c in self.data.get('chain', []) for o in _list(c.get('out')) if o.startswith('assets/')}
        links = {'scripts': self.dir / 'scripts', 'kit': ROOT / 'kit', 'fonts': ROOT / 'fonts', 'music': ROOT / 'music'}
        if (ROOT / 'assets').is_dir():
            links.update({f'assets/{p.name}': p for p in (ROOT / 'assets').iterdir() if p.name not in own})
        for o in own:
            (w / 'assets' / o).mkdir(exist_ok=True)
        for name, target in links.items():
            a = w / name
            if a.is_symlink() and os.readlink(a) != os.path.relpath(target, a.parent):
                a.unlink()
            if not a.is_symlink() and not a.exists():
                a.symlink_to(os.path.relpath(target, a.parent))

    # ---- what scripts can read
    def env(self):
        s, m = self.set, self.music()
        e = {'REEL_FPS': str(s['fps']), 'REEL_SIZE': f'{s["width"]}x{s["height"]}'}
        if m:
            e['REEL_SONG'] = str(self.path(m['file']))
            if m.get('bpm'):
                e['REEL_BPM'] = f'{float(m["bpm"]):g}'
        ids = [self.id] if self.kind == 'cast' else self.cast_used()
        if ids:
            e['REEL_CAST'] = json.dumps({i: str(self.dir if i == self.id else self.cast_dir(i)) for i in ids})
        return e

    # ---- characters, objects and rooms from cast/
    def cast_used(self):
        """Ids of the cast members the scripts of this video ask for with use('...')."""
        if self._cast is None:
            files = [] if self.kind == 'cast' else [self.dir / ('scene.js' if self.web else 'scene.py')] if self.kind == 'explainer' else sorted((self.dir / 'scripts').glob('*.py'))
            self._cast = sorted({i for f in files if f.is_file() for i in cast_in(f.read_text(encoding='utf-8', errors='replace'))})
        return self._cast

    def pins(self):
        """Versions this video keeps because something was approved with them: {id: {'n': 3}}. 'was' = the one before the last update."""
        return read_json(self.meta / 'cast.json') or {}

    def cast_version(self, id):
        """The kept version, or None = always the newest."""
        return self.hold.get(id) or (self.pins().get(id) or {}).get('n')

    def cast_dir(self, id):
        if id not in cast_ids():
            raise StudioError(f'{self.id} uses "{id}", but there is no cast/{id}')
        n = self.cast_version(id)
        return Project(id).version_dir(n) / 'files' if n else CAST / id

    def cast_state(self, id):
        """Which version this video uses, and whether the newest one looks different."""
        m, pin = Project(id), self.pins().get(id) or {}
        old = bool(pin.get('n')) and cast_sign(self.cast_dir(id), self.web) != cast_sign(m.dir, self.web)
        return dict(id=id, title=m.title, what=m.data.get('what'), n=pin.get('n'), newest=m.head(), old=old, was=pin.get('was'))

    def cast_pin(self, id, n):
        """n = keep this version, None = follow the newest one again."""
        if id not in self.cast_used():
            raise StudioError(f'{self.title} does not use {id}')
        if n is not None:
            Project(id).version_dir(n)
        with self.lock():
            pins = self.pins()
            was = (pins.get(id) or {}).get('n')
            pins[id] = {k: v for k, v in dict(n=n, was=None if n else was).items() if v}
            write_json(self.meta / 'cast.json', pins)

    def _pin_approved(self, r):
        """Call with the lock held, after an approval was given or taken back."""
        pins = self.pins()
        if r.get('approved'):
            pins.update({i: {'n': n} for i, n in (r.get('cast') or {}).items()})
        else:
            left = [x for x in self.results() if x.get('approved') and x['key'] == self.result_key(x['step'])]
            for i in r.get('cast') or {}:
                if not any(i in (x.get('cast') or {}) for x in left):
                    pins.pop(i, None)
        write_json(self.meta / 'cast.json', pins)

    def cast_hold(self):
        """Save the cast members this video uses as versions, so a job builds from copies nobody changes meanwhile."""
        for c in self.scenes() if self.kind == 'film' else []:
            c.cast_hold()
        for i in self.cast_used():
            if not self.cast_version(i):
                m = Project(i)
                with m.lock():
                    self.hold[i] = m.snapshot()
        self._stages = None
        return {i: self.cast_version(i) for i in self.cast_used()}

    def music(self):
        m = self.data.get('music')
        if not m and self.script.get('music'):
            m = {'file': self.script['music']}
        if m and (not isinstance(m, dict) or not isinstance(m.get('file'), str)):
            raise StudioError(f'{self.id}: "music" in reel.json needs a "file"')
        return m

    def _script_inputs(self, path):
        """The script itself, shared kit files it uses, and those settings it really mentions."""
        out, name = {self._name(path): file_hash(path)}, str(path)
        try:
            text = Path(name).read_text(encoding='utf-8')
        except OSError:
            raise StudioError(f'missing: {self._name(path)}')
        used = [] if self.kind == 'cast' else cast_in(text)
        if name.endswith('.js'):
            out.update({f'kit/{p.name}': file_hash(p) for p in sorted((ROOT / 'kit').glob('*.js'))})
            out.update({n: file_hash(self.dir / n) for n in sorted(set(re.findall(r'material/[a-z0-9_]+\.(?:js|jpg|png)', text))) if (self.dir / n).exists()})
            for p in sorted(VIDEOS.joinpath(self.film).glob('*.js')) if self.film else []:      # what the scenes of a film share: import ... from 'film/NAME.js'
                if f'film/{p.name}' in text:
                    out[p.name] = file_hash(p)
        elif '/kit' in text or 'from bl import' in text:
            out.update({f'kit/{p.name}': file_hash(p) for p in sorted((ROOT / 'kit').glob('*.py')) if p.name != 'draw.py' and (used or self.kind == 'cast' or p.name != 'cast.py')})
        for i in used:
            out[f'Cast: {Project(i).title}' if i in cast_ids() else f'Cast: {i}'] = cast_sign(self.cast_dir(i), self.web)
        env = self.env()
        for k in sorted(set(re.findall(r'REEL_[A-Z]+', text + ''.join(p.read_text(encoding='utf-8') for p in (ROOT / 'kit').glob('*.py') if f'kit/{p.name}' in out)))):
            if k == 'REEL_SONG' and k in env:
                out[_env_name(k)] = f'{self.music()["file"]} {big_file_sign(env[k])}'
            elif k in env and k != 'REEL_CAST':                            # only says where the files are
                out[_env_name(k)] = env[k]
        return out

    def _name(self, path):
        try:
            return str(path.relative_to(self.dir))
        except ValueError:
            return str(path.relative_to(ROOT))

    # ---- stages
    def stages(self):
        if self._stages is None:
            self._stages = {s.id: s for s in {'film': self._film, 'car': self._car, 'explainer': self._explainer, 'cast': self._member}[self.kind]()}
        return self._stages

    def _blender(self, script, on=None, *args):
        return ['blender', '-b', *([on] if on else ['--factory-startup']), '--python-exit-code', '1', '--python', script, *(['--', *args] if args else [])]

    def _info(self, dep, blend, cwd):
        out = 'build/scene.json'
        return Stage('info', 'Read shots', [dep], {'pipeline/info.py': file_hash(ROOT / 'pipeline/info.py')}, [out], self._blender(str(ROOT / 'pipeline/info.py'), blend, out), cwd=cwd)

    def _car(self):
        out, prev, needed = [], None, {n['path']: big_file_sign(self.path(n['path'])) for n in self.needs() if not n.get('song')}
        for c in self.data.get('chain') or []:
            if not isinstance(c, dict) or not ID_RE.fullmatch(str(c.get('id'))) or not str(c.get('script', '')).startswith('scripts/') or '..' in c['script'] or c['id'] == 'info':
                raise StudioError(f'{self.id}: every "chain" entry in reel.json needs an "id" and a "script" in scripts/')
            outs = _list(c.get('out'))
            if not outs or any(os.path.isabs(o) or '..' in o.split('/') or o.split('/')[0] not in ('build', 'assets') for o in outs):
                raise StudioError(f'{self.id}: "out" of {c["id"]} must be in build/ or assets/')
            args = [str(a) for a in (self.data.get(c['args'][1:], []) if isinstance(c.get('args'), str) and c['args'].startswith('$') else _list(c.get('args')))]
            own = self._script_inputs(self.dir / c['script'])
            if args:
                own[f'{c.get("label", c["id"])}: values'] = ' '.join(args)
            if not c.get('plain'):
                own['Blender'] = tool_version('blender') or '-'
            text = (self.dir / c['script']).read_text(encoding='utf-8')
            for f in sorted((self.dir / 'scripts').glob('*.py')):           # helpers it imports or reads
                if self._name(f) not in own and re.search(rf'\b{re.escape(f.stem)}\b', text):
                    own[self._name(f)] = file_hash(f)
            for n in self.needs():
                if not n.get('song') and re.search(rf'\b{re.escape(Path(n["path"]).stem)}\b', text):
                    own[n['path']] = needed.pop(n['path'], None) or big_file_sign(self.path(n['path']))
            dep = c.get('after') or prev
            cmd = ['python3', c['script'], *args] if c.get('plain') else self._blender(c['script'], c.get('on'), *args)
            if c.get('side'):
                cmd += [] if '--' in cmd else ['--']
            out.append(Stage(c['id'], c.get('label', c['id']), [dep] if dep else [], own, outs, cmd, gpu=not c.get('plain'), cwd='work', scene=outs[0] if outs[0].endswith('.blend') else None))
            if not c.get('side'):
                prev = c['id']
        if out:
            out[0].own.update(needed)                                      # no script names them: better build once too often
        ids = [s.id for s in out]
        if len(set(ids)) != len(ids):
            raise StudioError(f'{self.id}: two "chain" entries have the same id')
        for i, s in enumerate(out):
            if s.deps and s.deps[0] not in ids[:i]:
                raise StudioError(f'{self.id}: {s.id} waits for {s.deps[0]}, which does not come before it')
        for k in ('timing_from', 'preview_from', 'final_from'):
            if self.data.get(k) not in ids or not next(s for s in out if s.id == self.data[k]).scene:
                raise StudioError(f'{self.id}: "{k}" in reel.json must name a "chain" entry that saves a .blend')
        t = next(s for s in out if s.id == self.data['timing_from'])
        return out + [self._info(t.id, t.scene, 'work')]

    # ---- a film: scenes that are small videos of their own
    def scenes(self):
        if self._scenes is None:
            self._scenes = [Project(f'{self.id}{PART}{s}') for s in self.data.get('scenes') or []]
        return self._scenes

    def _of_scenes(self, inputs):
        """What the scenes are made of, for one list: {'2. Title: file': hash}"""
        return {f'{i + 1}. {s.title}: {k}': v for i, s in enumerate(self.scenes()) for k, v in inputs(s).items()}

    def _film(self):
        code = lambda *f: {x: file_hash(ROOT / x) for x in f}
        ids = self.data.get('scenes') or []
        own = {'Order of the scenes': ', '.join(ids), 'Frames per second': str(self.set['fps']), **self._of_scenes(lambda s: s.stage_inputs('voice'))}
        v, m, cut = str(self.dir), self.music(), any(story.has_shots(s.script.get('lines')) for s in self.scenes())
        out = [Stage('voice', 'Join the voices', [], {**own, **code('pipeline/narration.py')}, ['audio/voice.wav', 'audio/timing.json'], ['python3', 'pipeline/narration.py', v, *ids])]
        if self.voice_on and self.set['captions'] and any(l[0].strip() for s in self.scenes() for l in s.script.get('lines') or []):
            out.append(Stage('captions', 'Captions', ['voice'], {'Script: key words': data_hash(self.script.get('key_words')), 'Resolution': self.env()['REEL_SIZE'], **code('pipeline/subs.py')}, ['audio/subs.ass'], [str(ROOT / 'tools/whisper/bin/python'), '-W', 'ignore', 'pipeline/subs.py', v]))
        out.append(Stage('events', 'Collect the sounds', ['voice'], {**self._of_scenes(lambda s: s.stage_inputs('scene')), **code('pipeline/film_sound.py')}, ['audio/events.json'], ['python3', 'pipeline/film_sound.py', v]))
        if cut:
            return [*out, *self._cut(['voice'], self._of_scenes(lambda s: {'Shot list': data_hash(s.script.get('lines'))}), ['--film', v, *ids])]
        out.append(Stage('sound', 'Sound mix', ['events'], {'Song': f'{m["file"]} {big_file_sign(self.path(m["file"]))}' if m else 'none', **code('pipeline/mix.py')}, ['audio/mix.wav'], ['python3', 'pipeline/mix.py', v]))
        pics = {'Pictures': file_hash(self.dir / 'board.py') if (self.dir / 'board.py').is_file() else 'text only', **code('pipeline/board.py', 'kit/draw.py')}
        return [*out, Stage('board', 'Draw the pictures', ['voice'], pics, ['build/board.json'], ['python3', 'pipeline/board.py', v])]

    def _cut(self, deps, lists, args):
        """What a video with a shot list has: the list with real times, storyboard with sound, and the mix."""
        v, m = str(self.dir), self.music()
        code = lambda *f: {x: file_hash(ROOT / x) for x in f}
        song = {'Song': f'{m["file"]} {big_file_sign(self.path(m["file"]))}' if m else 'none', 'Own sounds': data_hash([[f.name, big_file_sign(f)] for f in sorted((ROOT / 'assets/sounds').glob('*.*'))]), **({'Script: music of the studio': data_hash(self.script['bed']), **code('pipeline/bed.py')} if self.script.get('bed') and not m else {}), **code('pipeline/sound.py', 'pipeline/sounds.json')}
        pics = {'Pictures': file_hash(self.dir / 'board.py') if (self.dir / 'board.py').is_file() else 'text only', 'Resolution': self.env()['REEL_SIZE'], **code('pipeline/animatic.py', 'kit/draw.py')}
        return [Stage('shots', 'Shot list', deps, {**lists, **code('pipeline/shots.py')}, ['audio/shots.json'], ['python3', 'pipeline/shots.py', *args]),
                Stage('guide', 'Sound for the storyboard', ['shots'], song, ['audio/guide.wav'], ['python3', 'pipeline/sound.py', v, '--guide']),
                Stage('board', 'Draw the pictures', ['guide'], pics, ['build/board.json'], ['python3', 'pipeline/animatic.py', v]),
                Stage('sound', 'Sound mix', ['shots', 'events' if self.kind == 'film' else 'scene'], song, ['audio/mix.wav'], ['python3', 'pipeline/sound.py', v])]

    def text_hash(self):
        """All text of a film: who edits it must have seen the same."""
        return data_hash([self.data.get('scenes'), self.script, [[s.title, s.script.get('lines')] for s in self.scenes()]])

    def save_text(self, parts, more):
        """The whole text of a film from the page. A part without an id is a new scene. Scenes that are gone move to the trash."""
        ids = self.data.get('scenes') or []
        if len({q.get('id') for q in parts if q.get('id')}) != sum(bool(q.get('id')) for q in parts) or any(q.get('id') and q['id'] not in ids for q in parts):
            raise StudioError('These scenes do not belong to this film.')
        with self.lock():
            self.snapshot()
            for i in set(ids) - {q.get('id') for q in parts}:
                d = STATE / 'trash' / f'{self.id}{PART}{i}_{time.strftime("%Y%m%d-%H%M%S")}'
                d.parent.mkdir(parents=True, exist_ok=True)
                os.replace(self.dir / 'scenes' / i, d)
            script, order = {**self.script, **more}, []
            for q in parts:
                i = q.get('id')
                if not i:
                    n = 1 + max([int(m.group(1)) for x in [*ids, *order, *(d.name for d in (self.dir / 'scenes').glob('*'))] if (m := re.fullmatch(r's(\d+)', x))] or [0])
                    i = f's{n:02d}'
                    (self.dir / 'scenes' / i).mkdir(parents=True)
                    if self.set['engine'] == 'three':
                        shutil.copy2(ROOT / 'app/starter_scene.js', self.dir / 'scenes' / i / 'scene.js')
                    else:
                        (self.dir / 'scenes' / i / 'scene.py').write_text((ROOT / 'app/starter_scene.py').read_text(encoding='utf-8').replace('/../../kit', '/../../../../kit'), encoding='utf-8')
                order.append(i)
                d = self.dir / 'scenes' / i
                write_json(d / 'reel.json', {**(read_json(d / 'reel.json') or {'kind': 'explainer'}), 'title': q['title']})
                write_json(d / 'script.json', {**(read_json(d / 'script.json') or {}), 'title': q['title'], **{k: script[k] for k in ('voice', 'speed', 'key_words') if k in script}, 'lines': q['lines']})
            write_json(self.dir / 'script.json', {k: v for k, v in script.items() if k != 'lines'})
            data = read_json(self.dir / 'reel.json')
            data['scenes'] = order
            write_json(self.dir / 'reel.json', data)

    def _member(self):
        """A character, object or room shows itself: pipeline/cast_scene.py puts it on a stage and lets it do every move."""
        if self.data.get('what') not in WHAT:
            raise StudioError(f'{self.id}: "what" in reel.json must be {", ".join(WHAT)}')
        own = {**self._script_inputs(ROOT / 'pipeline/cast_scene.py'), **self._script_inputs(self.dir / 'build.py'), 'Kind': self.data['what'], 'Blender': tool_version('blender') or '-'}
        for c in self.data.get('controls') or []:
            own[c['label']] = json.dumps(control_values(self.data)[c['id']])
        scene = Stage('scene', 'Scene', [], own, ['build/scene.blend'], self._blender('pipeline/cast_scene.py', None, str(self.dir), self.data['what']), gpu=True, scene='build/scene.blend')
        info = self._info('scene', str(self.dir / 'build/scene.blend'), None)
        info.cmd[-1] = str(self.dir / 'build/scene.json')
        return [scene, info]

    def _explainer(self):
        v, S, py, out = str(self.dir), self.script, str(ROOT / 'tools/voice/bin/python'), []
        code = lambda *f: {x: file_hash(ROOT / x) for x in f}
        cut = story.has_shots(S.get('lines'))
        plain = all(isinstance(l, list) and l and str(l[0]).strip() and not (len(l) > 2 and isinstance(l[2], dict)) for l in S.get('lines') or [])
        said, own_voice = {'Script: spoken lines': data_hash(story.spoken(S.get('lines')))}, str(S.get('voice')).startswith('own:')
        if not plain or own_voice and self.voice_on:
            own = {**said, **({'Script: how names sound': data_hash(S['say'])} if S.get('say') else {}), **code('pipeline/speak.py'), **({'Script: voice': str(S.get('voice')), 'Script: speed': str(S.get('speed'))} if self.voice_on else {'Voice': 'off'}), **({'Recordings of the voice': file_hash(ROOT / 'assets/voices' / S['voice'][4:] / 'voice.json'), 'Script: ways of speaking': data_hash([l[2].get('tone') if len(l) > 2 and isinstance(l[2], dict) else None for l in S.get('lines') or []]), **code('pipeline/own_voice.py', 'voice/say.py')} if own_voice and self.voice_on else {})}
            out.append(Stage('voice', 'Speech' if self.voice_on else 'Timing', [], own, [*(['audio/voice.wav'] if self.voice_on else []), 'audio/timing.json'], [py if self.voice_on else 'python3', 'pipeline/speak.py', v, *([] if self.voice_on else ['--silent'])]))
        elif self.voice_on:
            out.append(Stage('voice', 'Speech', [], {**said, 'Script: voice': str(S.get('voice')), 'Script: speed': str(S.get('speed')), **code('pipeline/voice.py')}, ['audio/voice.wav', 'audio/timing.json'], [py, 'pipeline/voice.py', v]))
        else:
            out.append(Stage('voice', 'Timing', [], {**said, 'Voice': 'off', **code('pipeline/timing.py')}, ['audio/timing.json'], ['python3', 'pipeline/timing.py', v]))
        if self.voice_on and self.set['captions'] and any(str(l[0]).strip() for l in S.get('lines') or [] if l):
            out.append(Stage('captions', 'Captions', ['voice'], {'Script: key words': data_hash(S.get('key_words')), 'Resolution': self.env()['REEL_SIZE'], **code('pipeline/subs.py')}, ['audio/subs.ass'], [str(ROOT / 'tools/whisper/bin/python'), '-W', 'ignore', 'pipeline/subs.py', v]))
        more = self._cut(['voice'], {'Shot list': data_hash(S.get('lines'))}, [v]) if cut else []
        out += more[:1]
        if self.web:
            out.append(Stage('scene', 'Scene', ['shots' if cut else 'voice'], {**self._script_inputs(self.dir / 'scene.js'), 'Frames per second': str(self.set['fps']), **code('pipeline/three_frames.py')}, ['build/scene.three', 'build/scene.json', 'audio/events.json'], ['python3', 'pipeline/three_frames.py', 'build', v], gpu=True, scene='build/scene.three'))
        else:
            out.append(Stage('scene', 'Scene', ['shots' if cut else 'voice'], {**self._script_inputs(self.dir / 'scene.py'), 'Blender': tool_version('blender') or '-'}, ['build/scene.blend', 'audio/events.json'], self._blender(str(self.dir / 'scene.py')), gpu=True, scene='build/scene.blend'))
            out.append(self._info('scene', str(self.dir / 'build/scene.blend'), None))
            out[-1].cmd[-1] = str(self.dir / 'build/scene.json')
        if cut:
            return [*out, *more[1:]]
        m = self.music()
        own = {'Song': f'{m["file"]} {big_file_sign(self.path(m["file"]))}' if m else 'none', **code('pipeline/mix.py')}
        out.append(Stage('sound', 'Sound mix', ['scene'], own, ['audio/mix.wav'], ['python3', 'pipeline/mix.py', v]))
        return out

    def with_deps(self, ids):
        """Stages in building order, everything they need included."""
        S, seen = self.stages(), []
        def add(i):
            for d in S[i].deps:
                add(d)
            if i not in seen:
                seen.append(i)
        for i in ids:
            if i in S:
                add(i)
        return [S[i] for i in S if i in seen]

    def stage_inputs(self, id):
        out = {}
        for s in self.with_deps([id]):
            out.update(s.own)
        return out

    def stage_key(self, id):
        return data_hash([id, self.stage_inputs(id)])

    def stage_file(self, s, name):
        return (self.work if s.cwd == 'work' else self.dir) / name

    def built(self, s):
        """True when the files on disk are exactly what the current scripts would make."""
        mark = read_json(self.meta / 'built' / f'{s.id}.json') or {}
        return mark.get('key') == self.stage_key(s.id) and all(big_file_sign(self.stage_file(s, o)) == mark['files'].get(o) != '-' for o in s.outputs)

    # ---- steps
    def step_ids(self):
        return [s for s in ORDER[self.kind] if self.enabled(s)]

    def enabled(self, step):
        if self.film and step in ('script', 'voice'):                      # text and voice belong to the film
            return False
        if step == 'story':
            return bool(self.story)
        if step == 'board' and self.kind == 'explainer' or step in ('voice', 'mix') and self.story:      # the storyboard has the voice and the sound in it
            return bool(self.story) == (step == 'board')
        if step == 'voice':
            return self.voice_on
        return step not in (self.data.get('skip') or [])

    def step_stages(self, step):
        """Building stages a step needs."""
        car, S = self.kind == 'car', self.stages()
        audio = [] if car else ['sound', 'captions']
        if self.kind == 'film':
            return {'story': [], 'board': ['board'], 'draft': [i for i in ('captions', 'sound') if i in S], 'final': [i for i in ('captions', 'sound') if i in S]}.get(step, [])
        ids = {'story': [], 'script': [], 'board': ['board'], 'voice': ['voice', 'captions'], 'mix': ['sound'],
               'preview': [self.data.get('preview_from') if car else 'scene', 'info', *audio],
               'stills': [self.data.get('final_from') if car else 'scene', 'info'],
               'test': [self.data.get('final_from') if car else 'scene', 'info']}.get(step, [self.data.get('final_from') if car else 'scene', 'info', *audio])
        return [i for i in ids if i in S]

    def scene_stage(self, step):
        if step in NO_GPU or self.kind == 'film':
            return None
        return self.stages()[('scene' if self.kind != 'car' else self.data['preview_from' if step == 'preview' else 'final_from'])]

    def frame_spec(self, step):
        """How frames of this step are rendered."""
        s = self.set
        q = {'preview': ('preview', 0), 'stills': ('stills', s['stills_samples']), 'draft': ('draft', s['draft_samples'])}.get(step, ('final', s['final_samples']))
        engine = 'blender' if step == 'preview' and s['engine'] != 'three' else s['engine']
        fmt = s['final_format'] if q[0] == 'final' and engine != 'unreal' else 'jpg'
        return dict(size=[s['width'], s['height']], percent=s[f'{q[0]}_percent'], samples=q[1] if engine != 'three' else 0, engine=engine, format=fmt, fast=(s['preview_look'] if step == 'preview' and engine != 'three' else ''), fps=s['fps'])

    def frame_inputs(self, step):
        return {**self.stage_inputs(self.scene_stage(step).id), **self.look_inputs(step)}

    def look_inputs(self, step):
        """How a frame is rendered, without what is in the scene."""
        spec = self.frame_spec(step)
        code = THREE_CODE if spec['engine'] == 'three' else RENDER_CODE + (UNREAL_CODE if spec['engine'] == 'unreal' else [])
        return {'Resolution': f'{spec["size"][0]}x{spec["size"][1]}', 'Frames per second': str(spec['fps']), 'Size': f'{spec["percent"]}%', 'Samples': str(spec['samples']),
                'Engine': spec['engine'], 'Frame files': spec['format'], **({'Look': spec['fast']} if spec['fast'] else {}), **{c: file_hash(ROOT / c) for c in code}}

    def frame_key(self, step):
        """Test frames share the folder with the final, so the final does not render them again."""
        return data_hash([self.scene_stage(step).id, self.frame_inputs(step)])

    def look_key(self, step):
        """Frames of two scene versions can only be swapped when this is the same."""
        return data_hash([self.look_inputs(step), self.stage_inputs(self.scene_stage(step).id).get('Blender'), file_hash(ROOT / 'pipeline/prints.py')])

    def frame_dir(self, step):
        return self.meta / 'frames' / f'{"final" if step == "test" else step}-{self.frame_key(step)}'

    def inputs(self, step):
        if step == 'story':
            return {'story.json': file_hash(self.dir / 'story.json')}
        if step == 'script':
            text = {n: file_hash(self.dir / n) for n in ('script.json', 'facts.md') if (self.dir / n).exists()}
            return {**text, 'Scenes': self.text_hash()} if self.kind == 'film' else text
        out = {}
        for i in self.step_stages(step):
            out.update(self.stage_inputs(i))
        if step not in NO_GPU:
            out.update(self._of_scenes(lambda s: s.frame_inputs(step)) if self.kind == 'film' else self.frame_inputs(step))
        if step == 'stills':
            out['Chosen frames'] = ','.join(map(str, self.data.get('stills_frames') or [])) or 'one per shot'
        if step == 'test':
            out['Test frames'] = str(self.set['test_frames'])
        if step in ('preview', 'draft', 'final'):
            m = self.music()
            out['Film grain'] = str(self.set['grain'] if step != 'preview' else 0)
            out['Captions'] = str(bool(self.voice_on and self.set['captions']))
            out['Song'] = f'{m["file"]} {big_file_sign(self.path(m["file"]))} {m.get("bpm", "")}' if m else 'none'
            if step != 'preview':
                out['Compression'] = str(self.set[f'{step}_crf'])
        return out

    def result_key(self, step):
        return f'{step}-{data_hash(self.inputs(step))}'

    def needs(self):
        """Files the user has to supply, song included."""
        out = [n for n in self.data.get('needs') or [] if isinstance(n, dict) and n.get('path')]
        m = self.music()
        if m and all(n['path'] != m['file'] for n in out):
            out.append({'path': m['file'], 'what': 'Song', 'song': True, 'how': 'Your own song, cut so it starts on a beat. Drop the file here.'})
        return out

    def missing(self):
        def there(p):
            return p.is_file() and p.stat().st_size > 0 or p.is_dir() and any(p.iterdir())
        return [{**n, 'ok': there(self.path(n['path']))} for n in self.needs()]

    # ---- results
    def result_dir(self, key):
        return self.meta / 'results' / key

    def result(self, key):
        return read_json(self.result_dir(key) / 'result.json')

    def results(self, step=None):
        d = self.meta / 'results'
        out = []
        for p in d.iterdir() if d.is_dir() else []:
            if step is None or p.name.rsplit('-', 1)[0] == step:
                r = read_json(p / 'result.json')
                if r:
                    out.append(r)
        return sorted(out, key=lambda r: r['made'])

    def approve(self, step, key, on):
        """key comes from the page: approving something the user did not look at must fail."""
        with self.lock():
            if step == 'story' and on and not story.ready(self.story):
                raise StudioError('Write the idea in one sentence and what happens first.')
            if step in READ:
                if key != self.result_key(step):
                    raise StudioError('The text changed in the meantime. Read it again before you approve it.')
                version = self.snapshot()
                write_json(self.result_dir(key) / 'result.json', dict(key=key, step=step, made=now(), inputs=self.inputs(step), files=[], version=version, checks=[], warnings=[]))
            r = self.result(key)
            if not r or r['step'] != step:
                raise StudioError('This result no longer exists.')
            r['approved'] = now() if on else None
            write_json(self.result_dir(key) / 'result.json', r)
            if r.get('cast') and (not on or key == self.result_key(step)):
                self._pin_approved(r)
            if self.kind == 'film' and (on and key == self.result_key(step) or not on and not any(x.get('approved') and x.get('cast_in') for x in self.results())):
                for c in self.scenes():                                    # the characters stay as they were approved, scene by scene
                    if used := (r.get('cast_in') or {}).get(c.id):
                        with c.lock():
                            c._pin_approved({'approved': r['approved'], 'cast': used})

    def gate(self, step):
        """Reason why a step may not start yet, or None."""
        if step == 'board' and self.story and not any(story.has_shots(q.script.get('lines')) for q in (self.scenes() if self.kind == 'film' else [self])):
            return 'The script says nothing about pictures and cuts yet'
        mode, ids = self.set['approval'], self.step_ids()
        if mode == 'never' or step not in ids:
            return None
        before = [s for s in ids[:ids.index(step)] if s != 'test']
        if mode == 'final':
            before = ['draft'] if step == 'final' and 'draft' in before else ['board'] if step != 'final' and self.story and 'board' in before else ['story'] if step not in READ and step != 'final' and 'story' in before else []
        for s in before:
            r = self.result(self.result_key(s))
            if not r or not r.get('approved'):
                return f'{TEXT[s][0]} is not approved yet' + (' in its current state' if r is None and self.results(s) else '')
        return None

    # ---- versions
    def lock(self):
        return FileLock(self.meta / 'project.lock')

    def source_files(self):
        out = []
        for base, dirs, files in os.walk(self.dir):
            dirs[:] = sorted(d for d in dirs if d not in NOT_SOURCE and not d.startswith('.') and not os.path.islink(os.path.join(base, d)))
            for f in sorted(files):
                p = os.path.join(base, f)
                if os.path.splitext(f)[1] in SOURCE_EXT and not f.startswith('.') and not os.path.islink(p) and f != 'feedback.json':
                    out.append(os.path.relpath(p, self.dir))
        return out

    def source_hash(self):
        return data_hash({f: file_hash(self.dir / f) for f in self.source_files()})

    def versions(self):
        d = self.meta / 'versions'
        out = [read_json(p / 'version.json') for p in d.iterdir()] if d.is_dir() else []
        return sorted((v for v in out if v), key=lambda v: v['n'])

    def snapshot(self, note=None):
        """Save the current source files as a version. The same state is never saved twice. Call with the lock held."""
        h, vs = self.source_hash(), self.versions()
        for v in reversed(vs):
            if v['hash'] == h:
                self._head(v['n'])
                return v['n']
        n, head = (vs[-1]['n'] if vs else 0) + 1, self.head()
        d = self.meta / 'versions' / f'v{n:04d}'
        tmp = d.with_name(f'.new_{d.name}')
        shutil.rmtree(tmp, ignore_errors=True)
        files = {}
        for f in self.source_files():
            dst = tmp / 'files' / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.dir / f, dst)                            # real copies: editors may write into the original
            sync(dst)
            files[f] = file_hash(dst)
        if data_hash(files) != h:
            shutil.rmtree(tmp)
            raise StudioError('Files changed while the version was being saved. Try again.')
        write_json(tmp / 'version.json', dict(n=n, hash=h, parent=head, made=now(), note=note, files=files, settings=self.set, changed=self._changed(files, head)))
        os.replace(tmp, d)
        sync(d.parent)
        self._head(n)
        return n

    def _changed(self, files, parent):
        old = (read_json(self.meta / 'versions' / f'v{parent:04d}' / 'version.json') or {}).get('files', {}) if parent else {}
        return [f for f in sorted(set(files) | set(old)) if files.get(f) != old.get(f)] if old else []

    def head(self):
        return (read_json(self.meta / 'head.json') or {}).get('n')

    def _head(self, n):
        if self.head() != n:
            write_json(self.meta / 'head.json', {'n': n})

    def version_dir(self, n):
        d = self.meta / 'versions' / f'v{int(n):04d}'
        if not (d / 'version.json').is_file():
            raise StudioError(f'there is no version {n}')
        return d

    def restore(self, n):
        """Bring the source files of version n back. What is there now is saved first, so nothing is ever lost."""
        d = self.version_dir(n)
        with self.lock():
            if is_locked(self.meta / 'building.lock'):
                raise StudioError('This video is being built right now. Wait for it or stop it, then go back.')
            if self.kind == 'film' and any(is_locked(s.meta / 'building.lock') for s in self.scenes()):
                raise StudioError('A scene of this film is being built right now. Wait for it or stop it, then go back.')
            v = read_json(d / 'version.json')
            for f, h in v['files'].items():                           # look before anything is touched
                if file_hash(d / 'files' / f) != h:
                    raise StudioError(f'Version {n} is damaged: {f} is not what was saved. Nothing was changed.')
            saved = self.snapshot('Saved before going back')
            for f in v['files']:
                dst = self.dir / f
                dst.parent.mkdir(parents=True, exist_ok=True)
                tmp = dst.with_name(f'.tmp_{dst.name}')
                shutil.copy2(d / 'files' / f, tmp)
                os.replace(tmp, dst)
            for f in self.source_files():
                if f not in v['files']:
                    (self.dir / f).unlink()                            # is in the version saved above
            self._head(v['n'])
            pins = self.pins()                                             # what was approved with this version used these cast versions
            for r in self.results():
                if r.get('approved') and r.get('version') == v['n']:
                    pins.update({i: {'n': k} for i, k in (r.get('cast') or {}).items()})
            if pins:
                write_json(self.meta / 'cast.json', pins)
            return saved

    def name_version(self, n, note):
        d = self.version_dir(n)
        v = read_json(d / 'version.json')
        v['note'] = str(note).strip()[:200] or None
        write_json(d / 'version.json', v)

    # ---- keeping older scene files
    def cache_dir(self, stage, key):
        return self.meta / 'cache' / f'{stage}-{key}'

    def mark_built(self, s, key):
        write_json(self.meta / 'built' / f'{s.id}.json', dict(key=key, files={o: big_file_sign(self.stage_file(s, o)) for o in s.outputs}))
        d = self.cache_dir(s.id, key)
        for o in s.outputs:
            link_or_copy(self.stage_file(s, o), d / o)
        write_json(d / 'cache.json', dict(stage=s.id, key=key, made=now()))

    def from_cache(self, s, key):
        d = self.cache_dir(s.id, key)
        if not (d / 'cache.json').is_file() or not all((d / o).is_file() for o in s.outputs):
            return False
        for o in s.outputs:
            link_or_copy(d / o, self.stage_file(s, o))
        write_json(self.meta / 'built' / f'{s.id}.json', dict(key=key, files={o: big_file_sign(self.stage_file(s, o)) for o in s.outputs}))
        return True

    def prune_cache(self):
        keep = {(i, k) for r in self.results() if r.get('approved') for i, k in (r.get('stages') or {}).items()}
        by = {}
        for p in (self.meta / 'cache').iterdir() if (self.meta / 'cache').is_dir() else []:
            c = read_json(p / 'cache.json')
            if c:
                by.setdefault(c['stage'], []).append((c['made'], c['key'], p))
        for stage, items in by.items():
            current = (read_json(self.meta / 'built' / f'{stage}.json') or {}).get('key')
            spare = [x for x in sorted(items, reverse=True) if x[1] != current and (stage, x[1]) not in keep]
            for _, _, p in spare[self.set['keep_builds']:]:
                shutil.rmtree(p, ignore_errors=True)


def differences(old, new):
    """Why a result is outdated, in words."""
    out = []
    for k in sorted(set(old) | set(new)):
        if old.get(k) != new.get(k):
            a, b = old.get(k), new.get(k)
            plain = lambda x: x is not None and len(x) <= 24 and not re.fullmatch(r'[0-9a-f]{16}|\d+:\d+|-', x)
            if re.sub(r'^\d+\. .*?: ', '', k).startswith(('pipeline/', 'unreal/', 'kit/')):
                if 'The studio was updated' not in out:
                    out.append('The studio was updated')
                continue
            out.append(f'{k}: {a} → {b}' if plain(a) and plain(b) else f'{k} changed' if a and b else f'{k} is new' if b else f'{k} is gone')
    return out


def cast_in(text):
    return sorted(set(USES.findall(text))) if ASKS.search(text) else []


def used_in(id):
    """Videos with this cast member, and which version each one uses."""
    out = []
    for v in every_id():
        try:
            p = Project(v)
            if id in p.cast_used():
                s = p.cast_state(id)
                out.append(dict(id=v, title=p.title, n=s['n'], old=s['old'], was=s['was']))
        except StudioError:
            pass                                                           # the video itself shows what is wrong with it
    return out


def check_values(p, values):
    """Values of the controls from the page. None = back to the default."""
    by, out = {c['id']: c for c in p.data.get('controls') or []}, {}
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x == x
    for k, v in values.items():
        c = by.get(k)
        if not c:
            raise StudioError(f'{p.title} has no control called {k}')
        if v is not None:
            if c['type'] == 'color' and not (isinstance(v, list) and len(v) == 3 and all(number(x) and 0 <= x <= 1 for x in v)):
                raise StudioError(f'{c["label"]} must be a colour')
            if c['type'] == 'number' and not (number(v) and c['min'] <= v <= c['max']):
                raise StudioError(f'{c["label"]} must be between {c["min"]} and {c["max"]}')
            if c['type'] == 'choice' and v not in c['choices']:
                raise StudioError(f'{c["label"]} must be one of {", ".join(c["choices"])}')
        out[k] = v
    return out


def create(id, kind, title='', source=None, voice=True, what='character', plan=None):
    """New video folder: a copy of another one, or from the built-in example. kind cast: a new cast member in cast/. plan: type of script and length, see app/story.py"""
    if not isinstance(id, str) or not ID_RE.fullmatch(id):
        raise StudioError('Use only letters, numbers, - and _ for the folder name (no spaces).')
    if PART in id or source and PART in source:
        raise StudioError('Use a folder name without -- in it.' if PART in id else 'A scene of a film cannot be copied into a video of its own yet.')
    if source:
        kind = Project(source).kind
    home = CAST if kind == 'cast' else VIDEOS
    dst = home / id
    with FileLock(STATE / 'create.lock'):
        for d in (VIDEOS / id, CAST / id):                                 # the page and all commands know them by this name only
            if d.exists():
                raise StudioError(f'{d.relative_to(ROOT)} already exists')
        tmp = home / f'.new_{id}'
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            if source:
                src = Project(source)
                for f in src.source_files():
                    (tmp / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src.dir / f, tmp / f)
                data = dict(src.data) or {'kind': src.kind}
            elif kind == 'car':
                (tmp / 'scripts').mkdir(parents=True)
                for p in [*sorted((ROOT / 'scripts').glob('rs6_*.py')), ROOT / 'scripts/swiss_arms.py', ROOT / 'scripts/swiss_plate.py']:
                    shutil.copy2(p, tmp / 'scripts' / p.name)
                data = dict(CAR_TEMPLATE)
            elif kind == 'reel':
                shutil.copytree(ROOT / 'app/starter_reel', tmp / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
                data = dict(REEL_TEMPLATE)
            elif kind == 'explainer':
                tmp.mkdir(parents=True)
                data = {'kind': 'explainer'}
                write_json(tmp / 'script.json', dict(title=title or id, voice='am_michael', speed=1.05, music='music/industrial_cinematic.mp3', key_words=[], lines=[['Write the first sentence here.', .4]]))
                (tmp / 'facts.md').write_text('# Sources\n\n', encoding='utf-8')
                name = 'scene.js' if st.user_defaults().get('engine') == 'three' else 'scene.py'      # the other engine can be added later, a video may have both
                shutil.copy2(ROOT / 'app' / f'starter_{name}', tmp / name)
            elif kind == 'film':
                write_json(tmp / 'script.json', dict(title=title or id, voice='am_michael', speed=1.05, key_words=[]))
                (tmp / 'facts.md').write_text('# Sources\n\n', encoding='utf-8')
                data = {'kind': 'film', 'scenes': []}
            elif kind == 'cast':
                if what not in WHAT:
                    raise StudioError(f'Choose {", ".join(WHAT)}.')
                src = CAST / 'stickman' if what == 'character' else ROOT / 'app/starter_cast' / what
                if not src.is_dir():
                    raise StudioError('New characters start from the stickman, but cast/stickman is gone.')
                shutil.copytree(src, tmp, ignore=shutil.ignore_patterns('__pycache__', '.*', 'build', 'audio', 'out', 'feedback.json'))
                data = read_json(tmp / 'reel.json')
            else:
                raise StudioError('Choose car, reel, explainer, film or cast.')
            data['title'] = title or id
            if not voice and data['kind'] in ('explainer', 'film'):
                data['voice'] = False
            if source and (tmp / 'script.json').exists():
                write_json(tmp / 'script.json', {**read_json(tmp / 'script.json'), 'title': title or id})
            if plan and data['kind'] in ('explainer', 'film', 'car'):
                write_json(tmp / 'story.json', plan)
            write_json(tmp / 'reel.json', data)
            os.replace(tmp, dst)
            if kind == 'film' and not source:
                Project(id).save_text([dict(title='Beginning', lines=[['Write the first sentence here.', .4]])], {})
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    return Project(id)


def to_film(id):
    """An explainer becomes a film with one scene. Where the next scenes begin is set in the text afterwards."""
    from . import jobs
    p = Project(id)
    if p.kind != 'explainer' or p.film:
        raise StudioError('Only a video with a text can become a film.')
    if jobs.active(id):
        raise StudioError('This video is being rendered or waits for it. Stop that first.')
    with p.lock():
        p.snapshot('Before it became a film')
        d = p.dir / 'scenes/s01'
        d.mkdir(parents=True, exist_ok=True)
        s = read_json(p.dir / 'script.json') or {}
        write_json(d / 'script.json', {k: v for k, v in s.items() if k != 'music'})
        write_json(d / 'reel.json', {'kind': 'explainer', 'title': 'Beginning'})
        for f in ('scene.py', 'scene.js'):
            if (p.dir / f).is_file():
                (d / f).write_text((p.dir / f).read_text(encoding='utf-8').replace("D + '/../../kit'", "D + '/../../../../kit'"), encoding='utf-8')
                (p.dir / f).unlink()                                       # is in the version saved above
        write_json(p.dir / 'script.json', {k: v for k, v in s.items() if k != 'lines'})
        write_json(p.dir / 'reel.json', {**p.data, 'kind': 'film', 'title': p.title, 'scenes': ['s01']})
    return Project(id)


def delete(id):
    """Move a video to .studio/trash, so a wrong click costs nothing. Returns where it is."""
    from . import jobs
    p = Project(id)
    if p.kind == 'cast' and used_in(id):
        raise StudioError(f'{p.title} is used in {", ".join(u["title"] for u in used_in(id))}. Take it out there first.')
    with FileLock(STATE / 'start.lock'):                                   # no job can start in between
        if p.film:
            raise StudioError('Take a scene out in the text of the film: remove its heading or all its lines.')
        if any(j['project'] == id or j['project'].startswith(id + PART) for j in jobs.active()):
            raise StudioError('This video is being rendered or waits for it. Stop that first.')
        d, n = STATE / 'trash' / f'{id}_{time.strftime("%Y%m%d-%H%M%S")}', 2
        while d.exists():
            d, n = d.with_name(f'{d.name}_{n}'), n + 1
        d.parent.mkdir(parents=True, exist_ok=True)
        os.replace(p.dir, d)
    return d


def _list(v):
    return [] if v is None else list(v) if isinstance(v, (list, tuple)) else [v]


def _env_name(k):
    return {'REEL_FPS': 'Frames per second', 'REEL_SIZE': 'Resolution', 'REEL_SONG': 'Song', 'REEL_BPM': 'Tempo'}.get(k, k)
