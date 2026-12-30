"""python3 pipeline/shots.py SCENE_DIR                 the shot list of script.json with real times -> audio/shots.json
python3 pipeline/shots.py --film FILM SCENE...     the same for a whole film, from the lists of its scenes
A shot sits in the third part of a line: ["What is said", pause, {"shots": [{"see": ..., "size": ..., "cut": ..., "sound": "rip .4, wind 0-3"}]}]. Storyboard, scene and sound all take their times from here, so they always fit together."""
import difflib, json, re, sys
from pathlib import Path

SOUNDS = json.loads((Path(__file__).parent / 'sounds.json').read_text(encoding='utf-8'))      # name: what it is, dB against the voice, 1 = goes on for a while
WPS = 2.6                                                                  # words per second, only until the real voice is there


class ShotError(ValueError):
    pass


def more(l):
    """The third part of a line: {'shots': [...], 'pace': .9, 'seconds': 2, 'beat': 'want'}. Older videos have only the seconds there."""
    return l[2] if len(l) > 2 and isinstance(l[2], dict) else {'seconds': l[2]} if len(l) > 2 else {}


def sounds(text):
    """'rip .4, wind 0-3, step 1 soft' -> [(name, start, end or None, dB)]. Seconds count from the start of the shot, no end = to the end of the shot."""
    out = []
    for part in filter(None, (p.strip() for p in str(text or '').split(','))):
        m = re.fullmatch(r'([a-z]+)(?:\s+(\d*\.?\d+))?(?:\s*-\s*(\d*\.?\d+))?(?:\s+(soft|loud))?', part)
        if not m or m[1] not in SOUNDS:
            near = difflib.get_close_matches(part.split()[0], SOUNDS, 1, .6) if part.split()[0] not in SOUNDS else []
            raise ShotError(f'"{part}": do you mean {near[0]}?' if near else f'"{part}" is not a sound the studio knows. Write for example: {", ".join(list(SOUNDS)[:4])} 0.5, wind 0-3 soft')
        a, b = float(m[2] or 0), float(m[3]) if m[3] else None
        if b is not None and b <= a:
            raise ShotError(f'"{part}": a sound has to end after it begins.')
        out.append((m[1], a, b, {'soft': -7, 'loud': 5}.get(m[4], 0)))
    return out


def place(text, words):
    """How far into a line these words begin, 0 to 1. None = not in it."""
    plain = lambda s: re.sub(r'[^\w]+', ' ', s.lower()).strip()
    a, b = plain(text), plain(words)
    i = f' {a} '.find(f' {b}') if b else -1
    return None if i < 0 else i / max(1, len(a))


def has_shots(lines):
    return any(more(l).get('shots') for l in lines or [])


def spoken(lines):
    """What the voice needs to know. Pictures and cuts are left out, so changing them does not record the voice again."""
    return [l if len(l) < 3 or not isinstance(l[2], dict) else [l[0], l[1], {k: v for k, v in l[2].items() if k in ('pace', 'seconds')}] for l in lines or []]


def guess(lines, speed=1):
    """Times of the lines before there is a voice."""
    t, out = .25, []
    for l in lines:
        x = more(l)
        d = float(x.get('seconds') or (len(l[0].split()) / WPS / x.get('pace', 1) if l[0].strip() else 0))
        out.append(dict(text=l[0], start=t, end=t + d))
        t += d + l[1]
    return dict(total=t, lines=out)


def cut_up(lines, timing):
    """When every shot begins and ends. A line without shots belongs to the shot before it."""
    out = []
    for l, q in zip(lines, timing['lines']):
        S, stop = more(l).get('shots', []), q['end'] + l[1]
        for i, s in enumerate(S):
            a, at = q['start'], s.get('at')
            if at == 'end':
                a = q['end'] + .05
            elif isinstance(at, str):
                a += (place(l[0], at) or 0) * (q['end'] - q['start']) - .06
            elif at is not None:
                a += at
            elif i:
                a += (stop - q['start']) * i / len(S)
            out.append({**s, 'start': a})
    out.sort(key=lambda s: s['start'])
    if out:
        out[0]['start'] = 0
    for i, s in enumerate(out):
        s['start'] = round(max(0, s['start']), 3)
        s['end'] = round(out[i + 1]['start'] if i + 1 < len(out) else timing['total'], 3)
    return [s for s in out if s['end'] - s['start'] > .08]


def main(a):
    if a[0] == '--film':
        d, T, out = Path(a[1]), json.loads((Path(a[1]) / 'audio/timing.json').read_text()), []
        for s in T['scenes']:
            f = d / 'scenes' / s['id'] / 'audio/shots.json'
            for q in json.loads(f.read_text()) if s['id'] in a[2:] and f.exists() else []:
                out.append({**q, 'scene': s['id'], 'start': round(q['start'] + s['start'], 3), 'end': round(min(q['end'] + s['start'], s['end']), 3)})
    else:
        d = Path(a[0])
        out = cut_up(json.loads((d / 'script.json').read_text(encoding='utf-8'))['lines'], json.loads((d / 'audio/timing.json').read_text()))
    (d / 'audio/shots.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'CHECK shot list {len(out)} shots' + (f', {min(s["end"] - s["start"] for s in out):.1f} to {max(s["end"] - s["start"] for s in out):.1f} s' if out else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
