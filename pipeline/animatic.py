"""python3 pipeline/animatic.py DIR      the storyboard from the shot list: one simple picture per shot, with the real cuts -> DIR/build/board/NNN.svg, DIR/build/board.json
Pictures come from DIR/board.py: PICTURES = {'ticket': pic(...)}, by the name of the shot ('s02.ticket' if two scenes use the same name). A shot without one shows its description."""
import json, os, shutil, sys
from html import escape
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / 'kit')]
D = Path(sys.argv[1]); OUT = D / 'build/board'; T = json.loads((D / 'audio/timing.json').read_text()); S = json.loads((D / 'audio/shots.json').read_text(encoding='utf-8')); mine = {}
W, H = (int(x) for x in os.environ.get('REEL_SIZE', '1920x1080').split('x')); W, H = (1920, round(1920 * H / W)) if W >= H else (round(1920 * W / H), 1920)
shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
if (D / 'board.py').exists(): g = {'__file__': str(D / 'board.py'), '__name__': 'board'}; exec(compile((D / 'board.py').read_text(encoding='utf-8'), str(D / 'board.py'), 'exec'), g); mine = dict(g.get('PICTURES') or {})
def words(s):
    k = 68 if W >= H else 60; most = int(W * .84 / (k * .54)); rows = ['']
    for w in (s.get('see') or 'Nothing described yet').split():
        if len(rows[-1]) + len(w) > most and rows[-1]: rows.append('')
        rows[-1] = (rows[-1] + ' ' + w).strip()
    rows = rows[:8]; return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#1b2130"/>' + ''.join(f'<text x="{W / 2}" y="{H / 2 + (i - (len(rows) - 1) / 2) * k * 1.35}" text-anchor="middle" font-family="sans-serif" font-size="{k}" fill="#e8ecf4">{escape(r)}</text>' for i, r in enumerate(rows)) + '</svg>'
out, used = [], set()
for i, s in enumerate(S):
    key = next((k for k in (f'{s.get("scene")}.{s["name"]}', s['name']) if k in mine), None); used.add(key); f = f'{i + 1:03d}.svg'; (OUT / f).write_text(mine[key] if key else words(s), encoding='utf-8')
    out.append({**{k: s[k] for k in ('start', 'end', 'scene', 'name', 'size', 'move', 'cut', 'why', 'sound', 'music', 'text') if s.get(k) not in (None, '')}, 'file': f, 'what': s.get('see') or s['name'], 'drawn': bool(key)})
if lost := sorted(set(mine) - used): print(f'WARNING storyboard: pictures for shots that do not exist: {", ".join(lost)}')
(D / 'build/board.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8'); print(f'CHECK storyboard {len(out)} shots, {sum(c["drawn"] for c in out)} drawn')
