"""blender -b --factory-startup --python pipeline/cast_scene.py -- cast/ID character|object|room      shows a cast member: from all sides, then every move or view
build.py gives: make(name) with .root (feet at 0, looks to -Y), TALL in metres, MOVES {id: (label, seconds, metres per second)} and .play(id, frame, t, at).
A room gives: make(), VIEWS [(label, from, to, look from, look to, lens)], lights(), SKY, EXPOSURE"""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + '/kit'); from bl import *
import bl; from cast import use
D, WHAT = sys.argv[-2:]; ID = os.path.basename(D.rstrip('/')); os.makedirs(D + '/audio', exist_ok=True); os.makedirs(D + '/build', exist_ok=True)
def begin(total): json.dump(dict(total=total, lines=[]), open(D + '/audio/timing.json', 'w')); bl.start(D)
names = []; begin(9); M = use(ID); SIDE = 1.2                               # one look at what it can do, then start again with the right length
if WHAT == 'room':
    parts = [(v[0], 2.) for v in M.VIEWS]
else:
    parts = [(n, SIDE) for n in ('Front', 'Half side', 'Side', 'Back')] + [(l, s) for l, s, *_ in getattr(M, 'MOVES', {}).values()]
T = sum(p[1] for p in parts); begin(T); M = use(ID); S = []; t0 = 0
if WHAT == 'room':
    M.make()
    for (label, sec), v in zip(parts, M.VIEWS): S.append((t0, *v[1:])); t0 += sec
    lights, look = M.lights(), dict(sky=M.SKY, exposure=M.EXPOSURE)
else:
    h = M.TALL; grey = mat('stage', (.2, .21, .23), .9); line = mat('stage_line', (.3, .31, .34), .9); box('stage', (60, 60, .2), (0, 0, -.1), grey, bevel=0)
    for i in range(-24, 25): box('stage_line', (60, .012, .004), (0, i * .5, .001), line, bevel=0)
    o = M.make(ID); mid = (0, 0, h * .5); far = h * 2.65; place = lambda deg, z=.62, k=1.: (far * k * math.sin(math.radians(deg)), -far * k * math.cos(math.radians(deg)), h * z); MV = list(getattr(M, 'MOVES', {}).items())
    for i, (label, sec) in enumerate(parts):
        f0, f1 = round(t0 * FPS) + 1, round((t0 + sec) * FPS)
        if i < 4:
            a = (0, 40, 90, 180)[i]; S.append((t0, place(a), place(a + 6), mid, mid, 50))
            if MV: [o.play(MV[0][0], fr, (fr - f0) / FPS, (0, 0, 0)) for fr in range(f0, f1 + 1)]
        else:
            m, (_, _, speed) = MV[i - 4]; way = speed * sec; A = Vector((0, way / 2, 0)); B = Vector((0, -way / 2, 0)); eye = Vector(place(62 if speed or m in getattr(M, 'FROM_SIDE', ()) else 24, .6, 1.12))
            for fr in range(f0, f1 + 1): t = (fr - f0) / FPS; o.play(m, fr, t, (0, way / 2 - speed * t, 0))
            S.append((t0, A + eye, B + eye, A + Vector(mid), B + Vector(mid), 50))
        t0 += sec
    lights, look = [((-h * 1.6, -h * 2.2, h * 2.4), mid, h * 1.2, 130 * h * h, (1, .96, .9)), ((h * 2.4, -h * .6, h * 1.4), mid, h, 60 * h * h, (.7, .82, 1)), ((h * .6, h * 2.2, h * 2.2), mid, h, 90 * h * h, (1, 1, 1))], dict(sky=(.05, .055, .065), exposure=.2)
shots(S, T)
for m, (label, _) in zip(sorted(bl.sc.timeline_markers, key=lambda m: m.frame), parts): m.name = label
finish(D + '/build/scene.blend', lights, dict(shots=[], sound=[]), D, **look)
