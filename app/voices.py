"""Own voices: somebody reads sentences on the page ("My Voice"), films can then speak with that voice.
assets/voices/ID/voice.json {name, clips: {"calm-0": {seconds, notes}}} and ID/calm-0.wav. Nothing of it leaves this PC: the container that speaks has no network (pipeline/own_voice.py)."""
import array, hashlib, math, re, shutil, subprocess, sys, threading, time, unicodedata, wave
from .core import ROOT, StudioError, read_json, write_json

DIR, IMAGE = ROOT / 'assets/voices', 'studio-voice:1'
_change, _speaking = threading.Lock(), threading.Lock()                       # the server answers several requests at once
# Four ways of speaking. A cloned voice copies the mood of the recording, so every mood needs its own.
TONES = [
    dict(id='calm', label='Calm', how='As if you tell a friend something odd that happened. Relaxed, not slow.', lines=[
        'There is a small town by the sea where nobody locks their door at night.',
        'For almost forty years, the same bus has stopped there every morning at ten past six.',
        'The driver knows everybody by name, and most of them by the way they walk.',
        'One winter, the road was closed for three weeks, and the bus simply did not come.',
        'People still stood at the stop, because that is where they always met.',
        'Somebody brought coffee, somebody else brought a chair, and by Friday there was a table.',
        'When the bus finally came back, it had to wait until everybody had finished breakfast.',
        'The driver did not mind, and that is why the bus is never on time.']),
    dict(id='tense', label='Tense', how='Quieter and closer. Something is about to go wrong, and you know it already.', lines=[
        'At four in the morning, the noise stopped.',
        'That was the first thing that was wrong, because it had never stopped before.',
        'She put her hand on the wall, and the wall was warm.',
        'Nobody had been in that room since the spring.',
        'Then the lights went out, one after the other, and each one was a little closer.',
        'There was only one way out, and the water was already up to her knees.',
        'She counted to ten, and did not hear anything.',
        'On eleven, something knocked back.']),
    dict(id='dry', label='Dry', how='Completely serious. The sentence is funny, you are not.', lines=[
        'The plan had one small problem, which was the plan.',
        'He had read the manual twice, and it was for a different machine.',
        'The safety inspector wrote a very long letter, and then moved to another country.',
        'In the end they used tape, and the tape is still there today.',
        'The goat was not part of the experiment, but it did better than most of us.',
        'They tried again on Tuesday, with a bigger hammer.',
        'It worked perfectly, for about a second.',
        'Nobody was hurt, except for the piano.']),
    dict(id='bright', label='Curious', how='You have just found out something great, and you want to explain it.', lines=[
        'So how does a tree drink water, when it has no heart to pump it up?',
        'The answer is hidden in the leaves, and it is far stranger than you would think.',
        'Every leaf has thousands of tiny holes, and water slips out of them all day long.',
        'Each drop that leaves pulls the next one behind it, like a chain.',
        'That chain goes all the way down, through the trunk, into the ground.',
        'And here is the beautiful part: the tree does not have to do anything for it.',
        'The sun does all the work, from a hundred and fifty million kilometres away.',
        'Cut the chain once, anywhere, and the whole branch dries out.'])]
WORDS = {f'{t["id"]}-{i}': l for t in TONES for i, l in enumerate(t['lines'])}


def folder(id):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,39}', str(id)):
        raise StudioError('no such voice')
    return DIR / id


def check_clip(f, text):
    """What one can measure without listening. -> seconds, notes (not good enough), or an error when it is not a recording at all."""
    try:
        with wave.open(str(f)) as w:
            if w.getsampwidth() != 2 or w.getnchannels() != 1 or w.getframerate() < 16000:
                raise StudioError('The recording has an unknown form.')
            sr, a = w.getframerate(), array.array('h')
            if w.getnframes() > sr * 60:
                raise StudioError('The recording is longer than a minute. Read only the one sentence.')
            b = w.readframes(w.getnframes())
            a.frombytes(b[:len(b) // 2 * 2])                               # a file that was cut off can end in the middle of a value
    except (wave.Error, EOFError):
        raise StudioError('This is not a sound recording.')
    if sys.byteorder == 'big':
        a.byteswap()
    n = max(1, sr // 50)
    loud = [20 * math.log10(math.sqrt(sum(x * x for x in a[i:i + n:2]) / (n / 2)) / 32768 + 1e-6) for i in range(0, len(a) - n, n)]
    if len(loud) < 10:
        raise StudioError('The recording is too short.')
    rank = sorted(loud)
    voice, room = rank[int(len(rank) * .85)], rank[int(len(rank) * .06)]
    spoken = [i for i, v in enumerate(loud) if v > max(voice - 24, room + 6)]
    seconds, words, notes = (spoken[-1] - spoken[0] + 1) / 50 if spoken else 0, len(text.split()), []
    if voice < -50 or not spoken:
        notes.append('I hear nothing. Is the right microphone chosen?')
    else:
        if sum(abs(x) > 32500 for x in a) > 8:
            notes.append('Too loud, it crackles. Move back a little.')
        elif voice < -36:
            notes.append('Very quiet. Move closer to the microphone.')
        if voice - room < 22:
            notes.append('Too much noise behind the voice. Close the window, switch off fans.')
        if words / seconds > 5.2:
            notes.append('That was very short. Was the whole sentence in it?')
        elif words / seconds < 1.1:
            notes.append('That took very long. Read it in one go.')
        if spoken[0] < 3:
            notes.append('The beginning is cut off. Wait a moment after you press record.')
        if spoken[-1] > len(loud) - 4:
            notes.append('The end is cut off. Wait a moment before you stop.')
    return round(seconds, 2), notes


def one(id):
    d = folder(id)
    v = read_json(d / 'voice.json')
    if not v:
        raise StudioError('no such voice')
    clips = {k: c for k, c in (v.get('clips') or {}).items() if k in WORDS and (d / f'{k}.wav').is_file()}
    good = [k for k, c in clips.items() if not c['notes']]
    ready = [t['id'] for t in TONES if sum(clips[k]['seconds'] for k in good if k.rsplit('-', 1)[0] == t['id']) >= 12]
    return dict(id=id, name=v['name'], clips=clips, tones=ready, ready=bool(ready))


def every():
    out = []
    for f in sorted(DIR.glob('*/voice.json')):
        try:
            out.append(one(f.parent.name))
        except (StudioError, KeyError, TypeError, AttributeError, ValueError):      # one damaged file must not take the whole page down
            pass
    return out


_seen = [0, None]


def engine():
    """Is the container there? ready, image (not built yet), docker (not running), denied (no right to use Docker), missing (no Docker). Asked at most every 20 seconds."""
    if time.time() - _seen[0] > 20:
        try:
            r = subprocess.run(['docker', 'image', 'inspect', IMAGE], capture_output=True, timeout=8)
            said = r.stderr.lower()
            _seen[:] = [time.time(), 'ready' if r.returncode == 0 else 'image' if b'no such image' in said else 'denied' if b'permission denied' in said else 'docker']
        except FileNotFoundError:
            _seen[:] = [time.time(), 'missing']
        except (OSError, subprocess.TimeoutExpired):
            _seen[:] = [time.time(), 'docker']
    return _seen[1]


def info():
    return dict(voices=every(), tones=TONES, engine=engine(), command='./setup.sh myvoice')


def create(name, own):
    name = ' '.join(str(name).split())[:60]
    if not name:
        raise StudioError('Please give the voice a name.')
    if own is not True:
        raise StudioError('Only your own voice, or one whose owner said yes.')
    base = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-')[:34] or 'voice'
    id, n = base, 2
    with _change:
        while (DIR / id).exists():
            id, n = f'{base}-{n}', n + 1
        (DIR / id).mkdir(parents=True)
        write_json(DIR / id / 'voice.json', dict(name=name, made=time.strftime('%Y-%m-%d'), clips={}))
    return one(id)


def save_clip(id, key, data):
    """A new take replaces the one before, but only when it is a recording."""
    d = folder(id)
    with _change:
        v = read_json(d / 'voice.json')
        if not v or key not in WORDS:
            raise StudioError('no such sentence')
        tmp = d / f'.{key}.new'
        tmp.write_bytes(data)
        try:
            seconds, notes = check_clip(tmp, WORDS[key])
            tmp.replace(d / f'{key}.wav')
        finally:
            tmp.unlink(missing_ok=True)
        # "take" changes with every recording, also when length and notes stay the same: films compare voice.json to know what to speak again
        v.setdefault('clips', {})[key] = dict(seconds=seconds, notes=notes, take=hashlib.sha256(data).hexdigest()[:16])
        write_json(d / 'voice.json', v)
        return one(id)


def delete(id):
    d = folder(id)
    with _change:
        if not d.is_dir() or d.is_symlink():
            raise StudioError('no such voice')
        shutil.rmtree(d)


def sample(id, tone, text):
    """Speak one sentence. -> name of the sound file"""
    v, text = one(id), ' '.join(str(text).split())[:300]
    if tone not in v['tones'] or not text:
        raise StudioError('This way of speaking is not recorded yet.')
    if (e := engine()) != 'ready':
        raise StudioError({'missing': 'Docker is not installed. The voice needs it.', 'docker': 'Docker is not running.', 'denied': 'You have no right to use Docker. Your user must be in the group "docker".'}.get(e, 'The voice model is not installed yet. In the terminal: ./setup.sh myvoice'))
    if not _speaking.acquire(blocking=False):
        raise StudioError('The voice is still busy with the last sentence.')
    try:
        p = subprocess.Popen([sys.executable, str(ROOT / 'pipeline/own_voice.py'), id, tone, text, str(folder(id) / 'try.wav')], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
        try:
            err = p.communicate(timeout=400)[1]
        except subprocess.TimeoutExpired:
            p.terminate()                                                  # not kill: own_voice.py still has to remove its container
            try:
                p.communicate(timeout=40)
            except subprocess.TimeoutExpired:
                p.kill()
                p.communicate()
            raise StudioError('The voice took too long and was stopped.')
    finally:
        _speaking.release()
    if p.returncode:
        raise StudioError((err.strip().splitlines() or ['The voice did not answer.'])[-1].removeprefix('error: ')[:300])
    return 'try.wav'
