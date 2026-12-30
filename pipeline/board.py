"""python3 pipeline/board.py FILM      the storyboard: one simple picture per idea, timed to the voice -> FILM/build/board/NNN.svg, FILM/build/board.json
The pictures come from FILM/board.py, a list CARDS = [(scene id, first words of the line it starts with, what is seen and moves, svg)]. Without it, or for scenes it leaves out, the text itself is shown."""
import sys, os, json, shutil, re
from html import escape
D = sys.argv[1]; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + '/kit'); T = json.load(open(f'{D}/audio/timing.json')); OUT = f'{D}/build/board'; W, H = map(int, os.environ.get('REEL_SIZE', '1920x1080').split('x'))
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); cards = []; mine = []
if os.path.exists(f'{D}/board.py'): g = {'__file__': f'{D}/board.py', '__name__': 'board'}; exec(compile(open(f'{D}/board.py', encoding='utf-8').read(), f'{D}/board.py', 'exec'), g); mine = g['CARDS']
plain = lambda s: re.sub(r'\W+', ' ', s.lower()).strip()
def words(text):
    rows, row = [], ''
    for w in text.split():
        if len(row) + len(w) > 34: rows.append(row); row = ''
        row = (row + ' ' + w).strip()
    rows = (rows + [row])[:7]; return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080"><rect width="1920" height="1080" fill="#1b2130"/>' + ''.join(f'<text x="960" y="{575 + (i - (len(rows) - 1) / 2) * 92}" text-anchor="middle" font-family="sans-serif" font-size="68" fill="#e8ecf4">{escape(r)}</text>' for i, r in enumerate(rows)) + '</svg>'
for s in T['scenes']:
    L = [l for l in T['lines'] if l['scene'] == s['id']]; own = []
    for sid, first, what, svg in mine:
        if sid != s['id']: continue
        at = next((l['start'] for l in L if plain(first) in plain(l['text'])), None)
        if at is None: print(f'WARNING storyboard: no line in {sid} says "{first}", that picture is left out'); continue
        own.append([at, what, svg])
    own.sort(key=lambda c: c[0]); own = own or [[l['start'], 'text only', words(' '.join(x['text'] for x in L[i:i + 3]))] for i, l in enumerate(L) if i % 3 == 0]
    if own: own[0][0] = s['start']
    cards += [(max(s['start'], a - (.25 if i else 0)), s['id'], w, v) for i, (a, w, v) in enumerate(own)]
lost = {c[0] for c in mine} - {s['id'] for s in T['scenes']}
if lost: print(f'WARNING storyboard: pictures for scenes that do not exist: {", ".join(sorted(lost))}')
out = []
for i, (a, sid, what, svg) in enumerate(cards): open(f'{OUT}/{i + 1:03d}.svg', 'w', encoding='utf-8').write(svg); out.append(dict(file=f'{i + 1:03d}.svg', start=round(a, 3), end=round(cards[i + 1][0] if i + 1 < len(cards) else T['total'], 3), scene=sid, what=what))
json.dump(out, open(f'{D}/build/board.json', 'w'), indent=1); long = max(out, key=lambda c: c['end'] - c['start']); print(f"CHECK storyboard {len(out)} pictures, the longest stands {long['end'] - long['start']:.0f} s ({long['what']})")
