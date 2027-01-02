"""What makes a script good: the types (formats.json), the plan of a video (story.json), the shot list in the lines, and checks a program can do.
The checks are hints, never a reason to stop. They catch what nearly always goes wrong: no silence, slideshow rhythm, numbers nobody can picture."""
import json, re, statistics
from pathlib import Path
from pipeline.shots import SOUNDS, ShotError, cut_up, guess, has_shots, more, place, sounds, spoken
from .core import StudioError

TYPES = json.loads((Path(__file__).parent / 'formats.json').read_text(encoding='utf-8'))
SIZES = {'wide': 'Wide', 'medium': 'Medium', 'close': 'Close', 'detail': 'Detail'}
MOVES = {'still': 'Still', 'drift': 'Drifts', 'push': 'Moves in', 'pull': 'Moves out', 'pan': 'Pans', 'follow': 'Follows', 'rise': 'Rises', 'fall': 'Sinks'}
CUTS = {'cut': 'Hard cut', 'action': 'On movement', 'match': 'Match cut', 'smash': 'Smash cut', 'sound': 'Sound comes first', 'whip': 'Whip pan', 'black': 'From black', 'fade': 'Fade'}
MUSIC = {'start': 'starts', 'low': 'low', 'full': 'full', 'stop': 'stops dead', 'out': 'fades out'}
LINKS = {'': 'Start', 'but': 'But', 'therefore': 'Therefore', 'meanwhile': 'Meanwhile', 'and then': 'And then'}
SPACES = {'open': 'Outside', 'hall': 'Big hall', 'close': 'Close, no echo', 'under': 'Under water'}          # echo of the sounds, pipeline/sound.py
CHOICES = dict(size=SIZES, move=MOVES, cut=CUTS, music=MUSIC, space=SPACES)
NAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,30}')
STALE = ['imagine if', 'imagine a world', 'have you ever wondered', 'did you know', 'in a world', 'what if i told you', 'buckle up', "let's dive", 'dive into', 'little did', "here's the thing", 'in this video', 'mind-blowing', 'game-changer', 'game changer', 'revolutionary', 'the truth is', "you won't believe", 'at the end of the day', 'but wait', 'think about that']
UNITS = re.compile(r'\b(km/?h|kph|mph|kilomet(?:er|re)s? (?:per|an) hour|miles (?:per|an) hour|(?:meters|metres) per second|bar|pascals?|megapascals?|gigapascals?|newtons?|joules?|kelvin)\b', re.I)
NUMBER = re.compile(r'\b\d[\d,.]*\b|\b(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion)(?:[- ](?:one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|billion))*\b', re.I)
SMALL = set('the a an and or but so of to in on at is it he she they his her its their this that with for from as by into over out up down not no you your i we was were are be been has have had then there here just one'.split())

ACTS = re.compile(r'\b(?:(?:come|go|run|walk|fall|sink|rise|climb|fly|float|drift|slide|roll|turn|spin|swing|tip|lean|jump|drop|pull|push|throw|catch|grab|carry|pour|flow|spread|grow|shrink|melt|burn|explode|collapse|burst|shake|nod|point|wade|drive|chase|reach|arrive|disappear|vanish|appear|pop|shoot|land|hit|tear|snap|follow|move|travel|swim|blink|yawn|race|crawl|bounce)(?:s|es|ing)?'
                  r'|goes|flies|carries|tears|opens|closes|breaks|stops|starts|begins|gets|becomes|changes|leaves|puts|takes|picks|writes|lifts|(?:runn|slid|ris|driv|tipp|dropp|swimm|shrink|shak|com|mov|danc|writ|clos|chas|rac)ing|(?:is|are|gets?) (?:\w+ )?(?:pushed|pulled|lifted|thrown|torn|dropped|moved|carried|opened|closed|typed|marked))\b', re.I)
NOBODY = re.compile(r"\b(?:no|not|nothing|nobody|none|never|without|motionless)\b|n't\b", re.I)


def number(x, a, b):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and a <= x <= b


# ---------------------------------------------------------------- lines and shots
def check_lines(lines):
    """Raises with words a person understands. Names for shots that have none are filled in."""
    if not isinstance(lines, list) or not lines or len(lines) > 2000:
        raise StudioError('There is no text yet.')
    for l in lines:
        if not isinstance(l, list) or not 2 <= len(l) <= 3 or not isinstance(l[0], str) or not number(l[1], 0, 600) or len(l) > 2 and not isinstance(l[2], dict) and not number(l[2], 0, 600):
            raise StudioError('Every line needs text and a pause (0 to 600 seconds).')
        x = more(l)
        if not l[0].strip() and not (len(l) > 2 and isinstance(l[2], dict) and l[1] >= .2):
            raise StudioError('Every line needs text and a pause (0 to 600 seconds). A silent moment needs at least 0.2 seconds.')
        if not set(x) <= {'shots', 'pace', 'seconds', 'beat', 'tone'} or not number(x.get('pace', 1), .5, 1.6) or not number(x.get('seconds', 0), 0, 600) or not isinstance(x.get('beat', ''), str) or not isinstance(x.get('tone', ''), str) or not isinstance(x.get('shots', []), list):
            raise StudioError(f'Something is wrong with the details of "{l[0][:40]}".')
        for s in x.get('shots', []):
            if not isinstance(s, dict) or not set(s) <= {'name', 'see', 'size', 'move', 'cut', 'why', 'sound', 'space', 'music', 'text', 'at'} or not all(isinstance(v, str) and len(v) <= 600 for k, v in s.items() if k != 'at'):
                raise StudioError(f'Something is wrong with a shot of "{l[0][:40]}".')
            if any(s.get(k) and s[k] not in c for k, c in CHOICES.items()):
                raise StudioError(f'Shot "{s.get("see", "")[:40]}": unknown size, movement, cut or music.')
            if s.get('name') and not NAME.fullmatch(s['name']):
                raise StudioError(f'Shot name "{s["name"]}": small letters, numbers, - and _ only.')
            if not (number(s.get('at', 0), 0, 600) or isinstance(s.get('at'), str)):
                raise StudioError('A shot starts after some seconds, at words of the line, or at "end".')
            if isinstance(s.get('at'), str) and s['at'] != 'end' and place(l[0], s['at']) is None:
                raise StudioError(f'A shot should start at "{s["at"]}", but these words are not in "{l[0][:60]}".')
            try:
                sounds(s.get('sound'))
            except ShotError as e:
                raise StudioError(str(e))
    used = [s['name'] for l in lines for s in more(l).get('shots', []) if s.get('name')]
    if len(used) != len(set(used)):
        raise StudioError(f'Two shots are both called "{next(n for n in used if used.count(n) > 1)}".')
    n = 0
    for l in lines:
        for s in more(l).get('shots', []):
            while not s.get('name'):
                n += 1
                if f'shot{n}' not in used:
                    s['name'] = f'shot{n}'
    return lines


# ---------------------------------------------------------------- the plan
def beats_of(story):
    t = TYPES[story['type']]
    return t['short'] if t['short'] and story.get('seconds', 120) < 60 else t['beats']


def new_story(type, seconds=None):
    if type not in TYPES:
        raise StudioError(f'Choose one of these: {", ".join(TYPES)}.')
    if seconds is None:
        a, b = TYPES[type]['seconds']
        seconds = min(b, max(a, 30 if type == 'reel' else 120))
    if not number(seconds, 5, 3600):
        raise StudioError('A video lasts 5 seconds to 60 minutes.')
    return dict(type=type, seconds=seconds, brief={}, ideas=[], idea='', beats=[])


def check_story(s):
    if not isinstance(s, dict) or s.get('type') not in TYPES:
        raise StudioError('This type of script does not exist.')
    text = lambda v, n=2000: isinstance(v, str) and len(v) <= n
    if not number(s.get('seconds'), 5, 3600):
        raise StudioError('A video lasts 5 seconds to 60 minutes.')
    if not text(s.get('idea', '')) or not isinstance(s.get('brief', {}), dict) or not all(text(k, 40) and text(v) for k, v in s.get('brief', {}).items()) or not isinstance(s.get('ideas', []), list) or len(s.get('ideas', [])) > 12 or not all(text(i) for i in s.get('ideas', [])):
        raise StudioError('The answers must be text.')
    if not isinstance(s.get('beats', []), list) or not all(isinstance(b, dict) and set(b) <= {'id', 'what', 'why', 'change', 'link'} and all(text(v) for v in b.values()) and b.get('link', '') in LINKS for b in s.get('beats', [])):
        raise StudioError('Something is wrong with the beats.')
    return {k: s.get(k, d) for k, d in new_story(s['type'], s['seconds']).items()}


def ready(s):
    """There is something to approve: an idea and at least half of what happens."""
    B = {b['id'] for b in s.get('beats', []) if b.get('what', '').strip()}
    return bool(s.get('idea', '').strip()) and 2 * len(B & {b[0] for b in beats_of(s)}) >= len(beats_of(s))


def story_hints(s):
    t, out = TYPES[s['type']], []
    a, b = t['seconds']
    if not a <= s['seconds'] <= b:
        out.append(f'{t["label"]} works best between {length(a)} and {length(b)}.')
    empty = [q for k, q in t['brief'] if not s['brief'].get(k, '').strip()]
    if empty:
        out.append(f'Not answered yet: {" ".join(empty)}')
    if not s['idea'].strip():
        out.append('There is no idea in one sentence yet. If it does not fit into one, it is not clear enough.')
    elif len(s['idea'].split()) > 40:
        out.append('The idea needs more than 40 words. Make it one sentence.')
    B, have = {b['id']: b for b in s['beats']}, beats_of(s)
    if s['beats']:
        dull = [n for i, n, *_ in have if B.get(i, {}).get('link') == 'and then']
        if dull:
            out.append(f'"And then" before {", ".join(dull)}: nothing causes it. Find a but or a therefore, or leave it out.')
        gaps = [n for i, n, *_ in have if not B.get(i, {}).get('what', '').strip()]
        if gaps:
            out.append(f'Empty: {", ".join(gaps)}.')
        if s['type'] not in ('reel', 'product'):
            bare = [n for i, n, *_ in have if B.get(i, {}).get('what', '').strip() and not B[i].get('why', '').strip()]
            if bare:
                out.append(f'No reason given in {", ".join(bare)}. Why does it happen? Without that the story jumps.')
        same = [n for i, n, *_ in have if B.get(i, {}).get('what', '').strip() and not B[i].get('change', '').strip()]
        if same:
            out.append(f'Nothing changes in {", ".join(same)}. A beat after which everything is as before can go.')
    return out


length = lambda s: f'{s:g} s' if s < 90 else f'{round(s / 60, 1):g} min'
words = lambda s: [w for w in re.findall(r"[a-z']+", s.lower()) if w not in SMALL and len(w) > 2]
quote = lambda s: f'"{s[:48].rstrip()}{"…" if len(s) > 48 else ""}"'


def takes(shots):
    """Shots joined by "On movement" are stations of one camera path, so they count as one take. A new scene always begins a new one.
    The list cannot tell a real cut on a movement from a camera that travels on, nor whether two shots show the same place."""
    out = []
    for s in shots:
        if out and s.get('cut') == 'action' and s.get('part') == out[-1][-1].get('part'):
            out[-1].append(s)
        else:
            out.append([s])
    return out


def acts(see):
    """The words name a movement. Only a list of common verbs: False means that none was found, not that nothing happens."""
    return any(ACTS.search(c) and not NOBODY.search(c) for c in re.split(r'[.,;:!?]', see))


def script_hints(story, parts, timing=None):
    """parts = [lines of a scene, ...]. timing = the real one when the voice is recorded. Every hint is one sentence that says where."""
    t, out = TYPES[story['type']], []
    lines = [l for p in parts for l in p]
    T = timing if timing and [q['text'] for q in timing['lines']] == [l[0] for l in lines] else None
    if not T:
        at, L = 0, []
        for p in parts:
            g = guess(p)
            L += [{**q, 'start': q['start'] + at, 'end': q['end'] + at} for q in g['lines']]
            at += g['total']
        T = dict(total=at, lines=L)
    marked = [[*l[:2], {**more(l), 'shots': [{**s, 'part': i} for s in more(l).get('shots', [])]}] for i, p in enumerate(parts) for l in p]
    total, shots, text = T['total'], cut_up(marked, T), ' '.join(l[0] for l in lines)
    said = [(q['start'], q['end'], q['text']) for q in T['lines'] if q['text'].strip()]
    share = sum(b - a for a, b, _ in said) / max(1, total)
    lo, hi = t['voice']
    if share > hi + .02:
        out.append(f'The voice talks {share:.0%} of the time. For this type {lo:.0%} to {hi:.0%} is good: cut sentences the picture already tells.' if hi > .1 else f'A {t["label"].lower()} has no voice, but there are {len(said)} spoken lines.')
    elif share < lo - .05 and said:
        out.append(f'The voice talks only {share:.0%} of the time, usual are {lo:.0%} to {hi:.0%}. Fine if the pictures carry it.')
    pace = len(text.split()) / max(1, total) * 60
    if said and t.get('pace') and pace < t['pace']:
        out.append(f'Only {pace:.0f} words a minute. Films that explain something well have 130 to 200. Are all the reasons in it?')
    runs, start = [], None                                                 # stretches without a real pause
    for i, (a, b, s) in enumerate(said):
        start = start or (a, s)
        if i + 1 == len(said) or said[i + 1][0] - b >= .7:
            runs.append((b - start[0], start[1]))
            start = None
    if runs and t['talk'] and max(runs)[0] > t['talk'] * 1.15:
        many = [r for r in runs if r[0] > t['talk'] * 1.15]
        out.append(f'{len(many)} times the voice goes on for more than {t["talk"]} s without a pause, the longest is {max(runs)[0]:.0f} s from {quote(max(runs)[1])}.')
    gaps = [b[0] - a[1] for a, b in zip(said, said[1:])] + ([total - said[-1][1], said[0][0]] if said else [])
    if said and t['silence'] and max(gaps) < t['silence']:
        out.append(f'The longest silence is {max(gaps):.1f} s. This type needs at least one of {t["silence"]:g} s, best at the turning point.')
    if abs(total - story['seconds']) > story['seconds'] * .2:
        out.append(f'It is {length(round(total))} long, planned were {length(story["seconds"])}.')
    for s in re.split(r'(?<=[.!?])\s+', text):
        if len(s.split()) > 22:
            out.append(f'{len(s.split())} words in one sentence: {quote(s)}. Nobody can follow that by ear.')
    for l in lines:
        if l[0].strip() and not re.search(r'[.!?…:;,"”\')]$', l[0].strip()):
            out.append(f'{quote(l[0])} stops in the middle of a sentence. The computer voice cannot act that, it sounds like a mistake.')
    low = text.lower().replace('’', "'")
    if worn := [w for w in STALE if w in low]:
        out.append(f'Worn-out phrases: {", ".join(worn)}.')
    if u := sorted({m[0].lower() for m in UNITS.finditer(text)}):
        out.append(f'Nobody can picture {", ".join(u)}. Compare it with something people know, or leave it out.')
    n = len(NUMBER.findall(text))
    if n > max(2, total / 60 * 3):
        out.append(f'{n} numbers in {length(round(total))}. More than about three a minute do not stay.')
    where = {}
    for l, q in zip(lines, T['lines']):
        if b := more(l).get('beat'):
            where.setdefault(b, q['start'])
    if where:
        B = beats_of(story)
        known = [b for b in B if b[0] in where]
        if missing := [n for i, n, *_ in B if i not in where]:
            out.append(f'These beats are not in the text yet: {", ".join(missing)}.')
        for i, b in enumerate(known):
            d = (where[known[i + 1][0]] if i + 1 < len(known) else total) - where[b[0]]
            if d < 0:
                out.append(f'"{b[1]}" comes after "{known[i + 1][1]}" in the text. That can be right, but check it.')
            elif not missing and not b[2] / 2.2 <= 100 * d / total <= b[2] * 1.9:
                out.append(f'"{b[1]}" takes {d:.0f} s, that is {d / total:.0%} of the video. Usual are about {b[2]} %.')
    if not shots:
        return out + (['There is no shot list yet: what is seen, how it is cut and what one hears.'] if lines else [])
    K, D = takes(shots), [s['end'] - s['start'] for s in shots]
    E = [k[-1]['end'] - k[0]['start'] for k in K]
    even = lambda x: len(x) > 4 and statistics.pstdev(x) / statistics.mean(x) < .4
    if even(D) and even(E):
        out.append(f'All {"takes" if len(K) < len(shots) else "shots"} are about equally long ({statistics.mean(E):.1f} s). That feels like a slideshow: mix long calm ones with a few short ones.')
    slow = [s for s, d in zip(shots, D) if d > (14 if story['type'] in ('eerie', 'documentary') else 9) and s.get('move', 'still') == 'still' and not acts(s.get('see', ''))]
    if slow:
        out.append(f'Long, the camera stands still, and the text names no movement: {", ".join(quote(s.get("see", s["name"])) for s in slow[:3])}. Who or what acts there?')
    twins = [b[0] for a, b in zip(K, K[1:]) if a[-1].get('size') and a[-1].get('size') == b[0].get('size') and b[0].get('cut', 'cut') in ('cut', 'action')]
    if len(twins) > len(K) / 5:
        out.append(f'{len(twins)} times a hard cut goes to a shot of the same size, for example at {quote(twins[0].get("see", ""))}. If the place stays the same, that looks like a mistake: change the size or let the camera travel on.')
    odd = [s for s in shots[1:] if s.get('cut') in ('match', 'smash', 'sound') and not s.get('why', '').strip()]
    if odd:
        out.append(f'What carries across this cut? {", ".join(quote(s.get("see", "")) for s in odd[:3])}')
    if len(shots) > 6 and not any(s.get('cut') in ('match', 'smash', 'sound', 'action', 'black') for s in shots):
        out.append('Every cut is a plain hard cut. Is there no moment for a match cut, a smash cut or a sound that comes first?' + ('' if story['type'] == 'reel' else ' Where the place stays the same, let the camera travel on (On movement).'))
    mute = [s for s in shots if not s.get('sound')]
    if len(mute) > len(shots) * .4 and story['type'] != 'reel':
        out.append(f'{len(mute)} of {len(shots)} shots have no sound of their own.')
    if blind := [s for s in shots if not s.get('see', '').strip()]:
        out.append(f'{len(blind)} shots do not say what is seen.')
    for l in lines:
        see = set(words(' '.join(s.get('see', '') for s in more(l).get('shots', []))))
        say = set(words(l[0]))
        if len(say) >= 4 and len(say & see) / len(say) > .6:
            out.append(f'{quote(l[0])} says what one sees anyway.')
    return out
