"""All settings in one table. The web page builds its forms from it, the runner reads the values.
Order: built-in < kind of video < your defaults (.studio/settings.json, config.env) < this video (reel.json)."""
import shlex
from .core import ROOT, STATE, StudioError, read_json, write_json, write_text

ENGINES = ['blender', 'unreal', 'three']
# key, label, group, type, default, extra
_TABLE = [
    ('width', 'Width', 'Picture', 'int', 1080, dict(min=128, max=7680, even=True, unit='px')),
    ('height', 'Height', 'Picture', 'int', 1920, dict(min=128, max=7680, even=True, unit='px')),
    ('fps', 'Frames per second', 'Picture', 'choice', 30, dict(choices=[24, 25, 30, 50, 60], help='A change rebuilds the animation.')),
    ('engine', 'Engine', 'Picture', 'choice', 'blender', dict(choices=ENGINES, help='three = simple scenes in three.js, very quick, needs a scene.js. Unreal is faster than Blender but loses fog, calculated materials and some lights.')),
    ('grain', 'Film grain', 'Picture', 'int', 0, dict(min=0, max=30, help='0 = none. 5 looks like a clean camera.')),
    ('captions', 'Captions', 'Picture', 'bool', True, dict(help='Word by word, only for videos with a voice.')),
    ('preview_percent', 'Motion preview size', 'Preview', 'int', 25, dict(min=10, max=100, unit='%')),
    ('preview_look', 'Motion preview look', 'Preview', 'choice', 'lit', dict(choices=['solid', 'lit'], help='solid = plain colours without light, quick even for heavy scenes. lit = with lights and shadows, slow with many lights.')),
    ('stills_percent', 'Stills size', 'Preview', 'int', 40, dict(min=10, max=100, unit='%')),
    ('stills_samples', 'Stills samples', 'Preview', 'int', 16, dict(min=1, max=4096)),
    ('draft_percent', 'Draft size', 'Draft', 'int', 50, dict(min=10, max=100, unit='%')),
    ('draft_samples', 'Draft samples', 'Draft', 'int', 16, dict(min=1, max=4096)),
    ('draft_crf', 'Draft compression', 'Draft', 'int', 18, dict(min=0, max=40, help='Lower = better picture, bigger file.')),
    ('final_percent', 'Final size', 'Final', 'int', 100, dict(min=25, max=200, unit='%')),
    ('final_samples', 'Final samples', 'Final', 'int', 32, dict(min=0, max=4096, help='0 = use what the scene script sets.')),
    ('final_crf', 'Final compression', 'Final', 'int', 16, dict(min=0, max=40, help='Lower = better picture, bigger file.')),
    ('final_format', 'Final frame files', 'Final', 'choice', 'jpg', dict(choices=['jpg', 'png'], help='PNG loses nothing but needs far more space. Unreal always writes JPG.')),
    ('test_frames', 'Test frames before the final', 'Final', 'int', 3, dict(min=1, max=20)),
    ('approval', 'Approval needed', 'Workflow', 'choice', 'final', dict(choices=['final', 'every step', 'never'], help='final = only the final waits for an approved draft.')),
    ('wait_foreign', 'Wait for other renders', 'This PC', 'bool', True, dict(scope='global', help='Wait while a Blender or Unreal render from outside the studio is running.')),
    ('nice', 'Render priority', 'This PC', 'int', 10, dict(min=0, max=19, scope='global', help='19 = most polite to other programs, 0 = normal.')),
    ('threads', 'CPU threads for Blender', 'This PC', 'int', 0, dict(min=0, max=256, scope='global', help='0 = all of them.')),
    ('keep_awake', 'Keep the PC awake', 'This PC', 'bool', True, dict(scope='global', help='No sleep while a job is running.')),
    ('keep_builds', 'Older scene files to keep', 'This PC', 'int', 1, dict(min=0, max=20, scope='global', help='Per building stage. More makes going back faster but a car scene needs about 700 MB. Approved ones always stay.')),
    ('unreal_root', 'Unreal Engine folder', 'This PC', 'text', '', dict(scope='global', help='The folder that contains Engine/.')),
    ('video_type', 'What you want to make', 'This PC', 'text', '', dict(scope='global', help='Claude reads this.')),
]
SCHEMA = [dict(key=k, label=l, group=g, type=t, default=d, scope=x.pop('scope', 'video'), **x) for k, l, g, t, d, x in _TABLE]
BY_KEY = {s['key']: s for s in SCHEMA}
KIND = {'car': dict(preview_look='solid', draft_samples=12, final_samples=0, grain=5, final_format='png'), 'explainer': {}, 'film': dict(width=1920, height=1080, captions=False), 'cast': dict(width=1080, height=1080, stills_percent=60, preview_percent=40)}
PRESETS = [
    dict(name='Shorts, Reels, TikTok', width=1080, height=1920), dict(name='Vertical 1440p', width=1440, height=2560),
    dict(name='Vertical 4K', width=2160, height=3840), dict(name='Vertical 720p', width=720, height=1280),
    dict(name='Instagram feed 4:5', width=1080, height=1350), dict(name='Square', width=1080, height=1080),
    dict(name='YouTube 16:9', width=1920, height=1080),
]
_ENV_KEYS = {'VIDEO_TYPE': 'video_type', 'ENGINE': 'engine', 'UNREAL_ROOT': 'unreal_root'}
_ENV_TEXT = {'VIDEO_TYPE': 'what you want to make, Claude reads this', 'ENGINE': 'blender, unreal or three', 'UNREAL_ROOT': 'only for unreal: folder that contains Engine/'}
FILE = STATE / 'settings.json'


def check(values, scope='video'):
    """Clean values from the page or a file. None = back to the default."""
    out = {}
    for k, v in values.items():
        s = BY_KEY.get(k)
        if not s:
            raise StudioError(f'unknown setting: {k}')
        if scope == 'video' and s['scope'] == 'global':
            raise StudioError(f'{s["label"]} applies to the whole PC, not to one video')
        if v is None:
            out[k] = None
            continue
        if s['type'] == 'int':
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) > 1e9 or v != int(v):
                raise StudioError(f'{s["label"]} must be a whole number')
            v = int(v)
            if not s['min'] <= v <= s['max']:
                raise StudioError(f'{s["label"]} must be between {s["min"]} and {s["max"]}')
            if s.get('even') and v % 2:
                raise StudioError(f'{s["label"]} must be an even number, video files need that')
        elif s['type'] == 'bool':
            if not isinstance(v, bool):
                raise StudioError(f'{s["label"]} must be on or off')
        elif s['type'] == 'choice':
            if v not in s['choices']:
                raise StudioError(f'{s["label"]} must be one of {", ".join(map(str, s["choices"]))}')
        elif not isinstance(v, str) or any(ord(c) < 32 for c in v) or len(v) > 500:
            raise StudioError(f'{s["label"]} must be one line of text')
        out[k] = v
    return out


def _config_env():
    """config.env is shell code from setup.sh, but only plain NAME=value lines are read, nothing is run."""
    out = {}
    try:
        lines = (ROOT / 'config.env').read_text(encoding='utf-8').splitlines()
    except FileNotFoundError:
        return out
    for line in lines:
        name, eq, value = line.strip().partition('=')
        if eq and name in _ENV_KEYS:
            try:
                out[_ENV_KEYS[name]] = ' '.join(shlex.split(value, comments=True))
            except ValueError:
                pass
    if out.get('engine') not in ENGINES:
        out.pop('engine', None)
    return out


def user_defaults():
    """What the user set for all videos."""
    return {**check(read_json(FILE, {}), 'global'), **_config_env()}


def save_defaults(values):
    values = check(values, 'global')
    env, data = _config_env(), read_json(FILE, {})
    for k, v in values.items():
        target = env if k in _ENV_KEYS.values() else data
        if v is None:
            target.pop(k, None)
        else:
            target[k] = v
    write_json(FILE, data)
    if set(values) & set(_ENV_KEYS.values()):
        lines = ['# written by ./setup.sh and ./studio, change it any time']
        for name, key in _ENV_KEYS.items():
            lines += [f'# {_ENV_TEXT[name]}', f'{name}={shlex.quote(str(env.get(key, BY_KEY[key]["default"])))}']
        write_text(ROOT / 'config.env', '\n'.join(lines) + '\n')


def merged(kind, own, engine=None, film=None):
    """-> values, and where each one comes from."""
    values, source = {s['key']: s['default'] for s in SCHEMA}, {s['key']: 'built-in' for s in SCHEMA}
    for name, layer in (('kind', KIND.get(kind, {})), ('yours', user_defaults()), ('film', check(film or {})), ('video', check(own or {})), ('run', {'engine': engine} if engine else {})):
        for k, v in layer.items():
            if v is not None:
                values[k], source[k] = v, name
    if values['engine'] not in ENGINES:
        raise StudioError(f'ENGINE must be blender, unreal or three, not {values["engine"]!r}')
    return values, source
