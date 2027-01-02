"""Paths, safe file writes, hashing and locks shared by everything in app/."""
import fcntl, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

ROOT = Path(os.environ.get('STUDIO_ROOT') or Path(__file__).resolve().parent.parent)
VIDEOS = ROOT / 'videos'
CAST = ROOT / 'cast'                                                      # characters, objects and rooms that several videos share
STATE = ROOT / '.studio'
ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$')


class StudioError(Exception):
    """A problem to show to the user as it is."""


def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise StudioError(f'{rel(path)} is not valid JSON: {e}')


def write_text(path, text):
    """Replace a file in one go, so readers never see half of it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.tmp_')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())                                           # really on the disk before it replaces the old one
        os.chmod(tmp, (path.stat().st_mode & 0o777) if path.exists() else 0o644)
        os.replace(tmp, path)
        sync(path.parent)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def sync(path):
    """Force a file or folder onto the disk, so a power cut right after cannot take it away."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def write_json(path, data):
    write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + '\n')


def rel(path):
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


_hashes, _hash_lock = {}, threading.Lock()


def file_hash(path):
    """Content hash, remembered until size or time change. Missing file = '-'."""
    try:
        s = os.stat(path)
    except OSError:
        return '-'
    key = (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    with _hash_lock:
        hit = _hashes.get(str(path))
    if hit and hit[0] == key:
        return hit[1]
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    with _hash_lock:
        _hashes[str(path)] = (key, h.hexdigest()[:16])
    return h.hexdigest()[:16]


_signs = {}


def big_file_sign(path):
    """Models and songs can be huge: size, exact time and a sample of the content are enough to notice a change. A folder counts with all its files."""
    try:
        s = os.stat(path)
        if os.path.isdir(path):
            parts = []
            for base, dirs, files in os.walk(path):
                dirs.sort()
                parts += [(os.path.relpath(os.path.join(base, f), path), big_file_sign(os.path.join(base, f))) for f in sorted(files)]
            return data_hash(parts)
        now_, hit = (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns), _signs.get(str(path))
        if hit and hit[0] == now_:
            return hit[1]
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for at in sorted({0, s.st_size // 3, s.st_size * 2 // 3, max(0, s.st_size - 65536)}):
                f.seek(at)
                h.update(f.read(65536))
        _signs[str(path)] = (now_, f'{s.st_size}:{s.st_mtime_ns}:{h.hexdigest()[:8]}')
        return _signs[str(path)][1]
    except OSError:
        return '-'


def data_hash(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def link_or_copy(src, dst):
    """Hard link where possible: no extra space, and the content stays even when the original is replaced."""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def disk_use(path):
    """Bytes really used below path, hard links inside it counted once."""
    seen, total = set(), 0
    for base, _, files in os.walk(path):
        for f in files:
            try:
                s = os.lstat(os.path.join(base, f))
            except OSError:
                continue
            if s.st_ino not in seen:
                seen.add(s.st_ino)
                total += s.st_size
    return total


class FileLock:
    """Advisory lock that vanishes with its process, so a crash never leaves it behind."""

    def __init__(self, path):
        self.path, self.f = Path(path), None

    def acquire(self, wait=False):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        f = open(self.path, 'a+')
        try:
            fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except OSError:
            f.close()
            return False
        self.f = f
        return True

    def release(self):
        if self.f:
            self.f.close()
            self.f = None

    def __enter__(self):
        self.acquire(wait=True)
        return self

    def __exit__(self, *_):
        self.release()


def is_locked(path):
    if not os.path.exists(path):
        return False
    probe = FileLock(path)
    if probe.acquire():
        probe.release()
        return False
    return True


def tool_env():
    """PATH as env.sh would set it, without needing a shell each time."""
    env, extra = dict(os.environ), []
    if sys.platform == 'darwin':
        extra = [p for p in ('/opt/homebrew/opt/ffmpeg-full/bin', '/usr/local/opt/ffmpeg-full/bin', '/opt/homebrew/bin', '/usr/local/bin') if os.path.isdir(p)]
    if (ROOT / 'tools/base/bin').is_dir():
        extra.insert(0, str(ROOT / 'tools/base/bin'))
    extra.append(os.path.expanduser('~/.local/bin'))
    last = ['/Applications/Blender.app/Contents/MacOS'] if sys.platform == 'darwin' and os.path.isdir('/Applications/Blender.app/Contents/MacOS') else []
    env['PATH'] = os.pathsep.join(extra + [env.get('PATH', '')] + last)
    env['PYTHONUNBUFFERED'] = '1'
    return env


_versions = {}


def tool_version(name):
    """First line of `name --version`, asked again only when the program file changed."""
    exe = shutil.which(name, path=tool_env()['PATH'])
    if not exe:
        return None
    real = os.path.realpath(exe)
    key = (real, big_file_sign(real))
    if name not in _versions or _versions[name][0] != key:
        flag = '-version' if name.startswith('ff') else '--version'
        try:
            out = subprocess.run([exe, flag], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL).stdout
        except (OSError, subprocess.TimeoutExpired):
            out = ''
        m = re.search(r'\d+(\.\d+)+', out)
        _versions[name] = (key, m.group(0) if m else 'unknown')
    return _versions[name][1]


def now():
    return round(time.time(), 1)
