"""./studio compare VIDEO OLD NEW     two reviewed rounds against each other, blind: Gemini (agy) sees film 1 and film 2, twice, the second time in the other order.
Only what wins in BOTH orders counts, everything else is "no difference". The films come from .studio/reviews/NAME/see/film.mp4. -> .studio/reviews/compare_OLD_NEW.json
OLD and NEW may be the same round: then an honest judge says "same" nearly everywhere. That tests the judge, not the film.
Both films are encoded anew and differently each time: the first judge compared checksums instead of watching.
Films of the same length: only the parts that changed are shown, because in the whole film the judge missed new close-ups completely. Written at the start: which seconds."""
import json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ASK = dict(watch='Which one would you rather keep watching to the end?', clear='In which one does somebody who sees it once understand better what happened and why?', alive='In which one do people and things act more, instead of standing still?',
           sound='Which one sounds better: voice easy to follow, sounds that fit, music, quiet moments?', trust='In which one do you believe the facts more?', faults='Which one has FEWER visible mistakes (things cut off, jumping, going through each other, empty pictures)?', whole='All in all, which one is the better film?')
Q = """In this folder are two versions of the same documentary, 1.mp4 and 2.mp4. Really watch both from beginning to end, with sound. You do not know which is older, and it does not matter. The numbers mean nothing.
Judge with your eyes and ears only: comparing the files themselves (checksums, sizes, pixel by pixel) is not allowed.
Judge what is on the screen and in the sound, not what you suspect was intended. If you see no clear difference, say 0: that is a good answer, guessing is not. Change no files.
Answer with exactly one line per question and nothing else:
WORD | 1, 2 or 0 | the strongest proof, with the time in both films, at most 25 words
""" + '\n'.join(f'{k}: {q}' for k, q in ASK.items()) + """
Then three lines:
KEEP1 | what only 1.mp4 does well
KEEP2 | what only 2.mp4 does well
WORST | the worst fault of the better film, with time"""

NOTE = "\n\nBoth files show only the parts of the film that differ, one after the other, so the voice jumps between them. That happens in both and is no fault. Look closely at how near one is to the people, what they do, and what the things do."


def answers(t):
    out = {}
    for l in t.splitlines():
        m = re.match(r'\W*(\w+)\W*\|\s*\**([012])\**\s*\|\s*(.*)', l)
        if m and m[1].lower() in ASK: out[m[1].lower()] = int(m[2]), m[3].strip()
    return out


def verdict(one, two):
    """one: the OLD film was 1. two: the OLD film was 2. -> per question 'new', 'old' or 'same'"""
    side = lambda a, k, new: {0: 'same', new: 'new', 3 - new: 'old'}[a[k][0]] if k in a else None
    out = {}
    for k in ASK:
        x, y = side(one, k, 2), side(two, k, 1)
        if x and y: out[k] = x if x == y else 'same'
    return out


def tiny(film):
    """two small grey pictures per second"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(film), '-vf', 'fps=2,scale=48:27,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, check=True).stdout
    return [raw[i:i + 1296] for i in range(0, len(raw) - 1295, 1296)]


def changed(a, b, least=25, dots=6, pad=1.5):
    """seconds [from, to] where two films of the same length look different. None = compare them whole. dots = how many of the 1296 must differ: a small thing in a wide picture counts too"""
    if abs(len(a) - len(b)) > 1: return None
    hit = [i / 2 for i, (x, y) in enumerate(zip(a, b)) if sum(abs(p - q) > least for p, q in zip(x, y)) >= dots]; end = min(len(a), len(b)) / 2; out = []
    for s in hit:
        f, to = max(0, s - pad), min(end, s + .5 + pad)
        if out and f <= out[-1][1] + 1: out[-1][1] = to
        else: out.append([f, to])
    return out if out and sum(y - x for x, y in out) < .7 * end else None


def copy(film, to, quality, parts=None):
    cut = '+'.join(f'between(t,{a},{b})' for a, b in parts or []); v, s = (f"select='{cut}',setpts=N/FRAME_RATE/TB,", ['-af', f"aselect='{cut}',asetpts=N/SR/TB"]) if cut else ('', [])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(film), '-map_metadata', '-1', '-vf', v + 'scale=960:-2', *s, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(quality), '-c:a', 'aac', '-b:a', f'{100 + quality}k', str(to)], check=True)


def main(d, old, new):
    R = Path(d).resolve() / '.studio/reviews'
    for n in (old, new):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', n) or not (R / n / 'see/film.mp4').is_file(): raise SystemExit(f'error: there is no reviewed round called {n}')
    if not shutil.which('agy'): raise SystemExit('error: agy is not installed, and only it can watch films')
    small = [tiny(R / n / 'see/film.mp4') for n in (old, new)]; parts = changed(*small)
    print('shown:', ', '.join(f'{int(a // 60)}:{a % 60:04.1f} to {int(b // 60)}:{b % 60:04.1f}' for a, b in parts) if parts else 'the whole films', flush=True)
    with tempfile.TemporaryDirectory(prefix='compare_') as tmp:            # a neutral folder, its name says nothing
        jobs = []
        for i, (a, b) in enumerate(((old, new), (new, old))):
            w = Path(tmp) / f'c{i}'; w.mkdir(); copy(R / a / 'see/film.mp4', w / '1.mp4', 22 + i, parts); copy(R / b / 'see/film.mp4', w / '2.mp4', 23 - i, parts)
            jobs.append((subprocess.Popen(['agy', '--mode', 'accept-edits', '--model', 'gemini-helium-high', '--add-dir', str(w), '-p', Q + (NOTE if parts else '')], cwd=w, stdin=subprocess.DEVNULL, stdout=open(w / 'out.md', 'w'), stderr=subprocess.DEVNULL), w / 'out.md'))
        end, said = time.time() + 1200, []
        for p, f in jobs:
            try: p.wait(max(1, end - time.time()))
            except subprocess.TimeoutExpired: p.kill(); print('the judge took too long')
            said.append(f.read_text(encoding='utf-8', errors='replace'))
    one, two = map(answers, said); v = verdict(one, two)
    (R / f'compare_{old}_{new}.json').write_text(json.dumps(dict(old=old, new=new, parts=parts, verdict=v, old_first=said[0], new_first=said[1]), indent=1, ensure_ascii=False), encoding='utf-8')
    if not v: raise SystemExit('error: the judge did not answer usably in both orders, and one order alone does not count. Try again')
    for k, q in ASK.items():
        if k in v: print(f'{ {"new": new, "old": old, "same": "no difference"}[v[k]]:14} {q}' + ('' if one[k][0] and two[k][0] and v[k] != 'same' or not (one[k][0] or two[k][0]) else '   (the two orders disagree)'))
    print('KEEP:', new if v.get('whole') == 'new' else f'{old}, the new one did not clearly win')


if __name__ == '__main__': main(*sys.argv[1:4])
