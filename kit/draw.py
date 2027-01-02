"""kit/draw.py   simple flat pictures for storyboards, 1920 x 1080 (tall() = 1080 x 1920), as SVG text. In a film's board.py: from draw import *"""
import math
from html import escape
BG, INK, DIM, YEL, RED, BLU, GRN, DARK, PALE = '#1b2130', '#e6ebf5', '#8b98b3', '#f2b632', '#e2604f', '#6d9be0', '#79c08d', '#10141f', '#b9c4d8'
def pic(*e, bg=BG, w=1920, h=1080): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" stroke-linecap="round" stroke-linejoin="round"><rect width="{w}" height="{h}" fill="{bg}"/>' + ''.join(e) + '</svg>'
def tall(*e, bg=BG): return pic(*e, bg=bg, w=1080, h=1920)   # for upright videos
def T(s, x, y, size=60, c=INK, a='middle', w=400, o=1): return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" font-weight="{w}" text-anchor="{a}" fill="{c}" opacity="{o}">{escape(str(s))}</text>'
def R(x, y, w, h, c, r=8, s='none', sw=4, o=1): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{s}" stroke-width="{sw}" opacity="{o}"/>'
def C(x, y, r, c='none', s='none', sw=6, o=1): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{s}" stroke-width="{sw}" opacity="{o}"/>'
def P(pts, c=INK, sw=10, f='none', o=1, dash=''): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{f}" stroke="{c}" stroke-width="{sw}" opacity="{o}" stroke-dasharray="{dash}"/>'
def D(d, c=INK, sw=10, f='none', o=1): return f'<path d="{d}" fill="{f}" stroke="{c}" stroke-width="{sw}" opacity="{o}"/>'
def G(*e, x=0, y=0, k=1., r=0, o=1): return f'<g transform="translate({x} {y}) rotate({r}) scale({k})" opacity="{o}">' + ''.join(e) + '</g>'
def arrow(x0, y0, x1, y1, c=YEL, sw=9):
    a = math.atan2(y1 - y0, x1 - x0); return P([(x0, y0), (x1, y1)], c, sw) + P([(x1 - 30 * math.cos(a + s), y1 - 30 * math.sin(a + s)) for s in (.5,)] + [(x1, y1)] + [(x1 - 30 * math.cos(a - .5), y1 - 30 * math.sin(a - .5))], c, sw)
def floor(y=880, c='#262e42'): return R(0, y, 1920, 1080 - y, c, 0)
def man(x, y, h=420, arms=((-14, -8), (14, 8)), legs=((-9, -9), (9, 9)), lean=0, eyes='open', c=INK, r=0, look=0, hat=''):
    """x, y = between the feet. Angles in degrees from straight down, + to the right: arms and legs are (upper, lower). r turns the whole man round his hip"""
    u = h / 420; L, A, B = 88 * u, 62 * u, 128 * u; w = 17 * u; go = lambda p, a, n: (p[0] + n * math.sin(math.radians(a)), p[1] + n * math.cos(math.radians(a))); hip = (0, 0); neck = go(hip, 180 - lean, B); sh = go(hip, 180 - lean, B * .86); head = go(hip, 180 - lean, B + 44 * u); e = [P([hip, neck], c, w)]
    for a, b in legs: k = go(hip, a, L); e.append(P([hip, k, go(k, b, L)], c, w))
    for a, b in arms: k = go(sh, a, A); e.append(P([sh, k, go(k, b, A)], c, w))
    e.append(C(*head, 46 * u, c)); down = max(go(go(hip, a, L), b, L)[1] for a, b in legs)
    for s in (-1, 1):
        ex, ey = head[0] + s * 15 * u + look * 12 * u, head[1] - 2 * u
        if eyes == 'open': e.append(f'<ellipse cx="{ex}" cy="{ey}" rx="{6 * u}" ry="{10 * u}" fill="{DARK}"/>')
        elif eyes == 'closed': e.append(P([(ex - 8 * u, ey), (ex, ey + 4 * u), (ex + 8 * u, ey)], DARK, 4 * u))
        elif eyes == 'pin': e.append(C(ex, ey, 11 * u, '#fff') + C(ex, ey, 3 * u, DARK))
    if hat == 'hair': e.append(D(f'M{head[0] - 46 * u} {head[1] - 8 * u} A{46 * u} {46 * u} 0 0 1 {head[0] + 46 * u} {head[1] - 8 * u} Q{head[0]} {head[1] - 44 * u} {head[0] - 46 * u} {head[1] - 8 * u}Z', RED, 2, RED))
    if hat == 'long': e.insert(0, D(f'M{head[0] - 50 * u} {head[1] + 62 * u} Q{head[0] - 66 * u} {head[1] - 56 * u} {head[0]} {head[1] - 56 * u} Q{head[0] + 66 * u} {head[1] - 56 * u} {head[0] + 50 * u} {head[1] + 62 * u}Z', '#7d5a46', 2, '#7d5a46'))
    if hat == 'cross': e.append(R(neck[0] - 40 * u, neck[1] + 22 * u, 80 * u, 92 * u, '#fff', 8, o=.92) + P([(neck[0], neck[1] + 45 * u), (neck[0], neck[1] + 80 * u)], RED, 9 * u) + P([(neck[0] - 17 * u, neck[1] + 62 * u), (neck[0] + 17 * u, neck[1] + 62 * u)], RED, 9 * u))
    if hat == 'bow': e.append(D(f'M{neck[0]} {neck[1] + 10 * u} l{-20 * u} {-11 * u} v{22 * u} l{40 * u} {-22 * u} v{22 * u}z', RED, 2, RED))
    return G(*e, x=x, y=y - (down if not r else 0), r=r)
def bed(x, y, w=720, sheet=BLU, iron=False):
    c = '#8a93a8' if iron else '#6b4732'; return R(x - 14, y - 190, 26, 300, c, 6) + R(x + w - 12, y - 90, 24, 200, c, 6) + R(x, y, w, 46, c, 6) + R(x + 8, y - 62, w - 16, 66, sheet, 22) + R(x + 26, y - 104, 150, 54, '#dfe6f3', 24)
def sleeper(x, y, eyes='closed', c=INK, h=420, **k): return man(x + 330, y - 82, h, r=-90, eyes=eyes, c=c, **{'arms': ((-10, -4), (10, 4)), 'legs': ((-3, -3), (3, 3)), **k})
def window(x, y, w=240, h=300, sky='#30466f', moon=True): return R(x, y, w, h, sky, 6, PALE, 12) + (C(x + w * .68, y + h * .3, 34, '#fdf3cf') if moon else '') + P([(x + w / 2, y), (x + w / 2, y + h)], PALE, 7) + P([(x, y + h / 2), (x + w, y + h / 2)], PALE, 7)
def book(x, y, w=620, h=400, *inside): return R(x - w / 2, y - h / 2, w, h, '#e9dfc6', 10) + P([(x, y - h / 2), (x, y + h / 2)], '#b7a987', 6) + ''.join(inside)
def brain(x, y, k=1., c='#c9a6ae', hole=None): return G(D('M-250 40 C-300 -60 -250 -170 -140 -190 C-90 -250 60 -250 110 -200 C220 -200 290 -100 265 0 C290 70 230 130 150 125 C110 170 20 170 -20 130 C-110 160 -230 130 -250 40Z', '#8d6b75', 10, c), D('M-180 -60 C-130 -110 -90 -60 -50 -100 M-10 -170 C20 -120 90 -150 100 -90 M150 -110 C200 -80 180 -30 220 -20 M-190 50 C-140 20 -120 70 -80 50 M110 70 C150 40 170 80 210 50', '#8d6b75', 9), D('M60 130 C70 190 60 230 80 270 L130 262 C110 210 120 180 130 124Z', '#8d6b75', 8, c), f'<ellipse cx="20" cy="-10" rx="62" ry="44" fill="{hole or YEL}" stroke="{DARK}" stroke-width="7"/>', x=x, y=y, k=k)
def wave(x, y, w, amp, n, c=YEL, sw=8, jag=0): return P([(x + w * i / 400, y - amp * (math.sin(2 * math.pi * n * i / 400) + jag * math.sin(2 * math.pi * n * 2.7 * i / 400 + 1) + jag * .7 * math.sin(2 * math.pi * n * 6.1 * i / 400))) for i in range(401)], c, sw)
def fold(x, y, k=1., bad=False): return G(D('M-90 20 C-90 -60 -20 -80 0 -20 C20 40 80 10 60 -40 C40 -90 100 -90 110 -30 C120 40 40 90 -20 70 C-60 60 -90 60 -90 20', BLU, 20) if not bad else P([(-90, 70), (-50, -70), (-20, 70), (20, -70), (50, 70), (90, -70)], RED, 20), x=x, y=y, k=k)
def tag(s, x, y, size=50, c=YEL): w = len(s) * size * .56 + 50; return R(x - w / 2, y - size * .95, w, size * 1.4, 'none', 12, c, 5) + T(s, x, y + size * .08, size, c)

def from_scene(folder, at=.62, width=960):
    """Storyboard from the real pictures of scene.js, one per shot. For flat three.js videos, where the scene is quick to draw: PICTURES = from_scene(Path(__file__).parent). at = how far into the shot, or {'shot': .3, '*': .62}"""
    import base64, json, os, shutil, subprocess, sys, tempfile
    from pathlib import Path
    d, root = Path(folder).resolve(), Path(__file__).resolve().parent.parent; W, H = (int(x) for x in os.environ.get('REEL_SIZE', '1920x1080').split('x')); fps = int(os.environ.get('REEL_FPS', 30))
    with tempfile.TemporaryDirectory(prefix='studio_board_') as q:
        q = Path(q) / d.name; (q / 'audio').mkdir(parents=True)
        for f in ('scene.js', 'script.json', 'audio/timing.json', 'audio/shots.json', 'audio/voice.wav'):
            if (d / f).exists(): shutil.copy2(d / f, q / f)
        if (d / 'material').exists(): shutil.copytree(d / 'material', q / 'material', ignore=shutil.ignore_patterns('.find', '*.wav'))      # photos and maps of ./studio get
        run = lambda *a: subprocess.run([sys.executable, str(root / 'pipeline/three_frames.py'), *map(str, a)], check=True, stdout=subprocess.DEVNULL, cwd=root, env={**os.environ, 'REEL_FORMAT': 'jpg'})
        shots = json.loads((q / 'audio/shots.json').read_text(encoding='utf-8')); pos = lambda n: at.get(n, at.get('*', .62)) if isinstance(at, dict) else at
        F = {s['name']: round((s['start'] + (s['end'] - s['start']) * pos(s['name'])) * fps) + 1 for s in shots}; run('build', q); run('frames', q / 'build/scene.three', q / 'o', round(100 * width / W), ','.join(map(str, sorted(set(F.values())))))
        return {n: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/jpeg;base64,{base64.b64encode(next((q / "o").glob(f"{f:04d}.*")).read_bytes()).decode()}"/></svg>' for n, f in F.items()}
