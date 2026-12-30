"""The stickman. Metres, stands on Z = 0, looks to -Y. V = the controls in reel.json"""
from bl import *
rad = math.radians; TALLNESS, BUILD, BIG = V['height'] / 176, V['build'] / 100, V['head'] / 100; LEG, BODY = .42 * TALLNESS, .55 * TALLNESS; R = .036 * BUILD
TALL = 2 * LEG + BODY + .335 * BIG + R


def ball(n, r, m, p=None, loc=(0, 0, 0), s=(1, 1, 1), seg=32):
    o = lathe(n, [(max(1e-4, r * math.sin(math.pi * i / 16)), -r * math.cos(math.pi * i / 16)) for i in range(17)], m, p, loc, seg=seg); o.scale = s; return o


def skin(prefix='', col=None):
    """His own colours. Every part has its own material, so a scene can let it glow: hi(prefix + 'arms', 0..1, frame)"""
    c = col or V['body']; q = {k: mat(prefix + k, c, .5, hi=True) for k in ('head', 'torso', 'arms', 'legs')}; q['eye'] = mat(prefix + 'eye', V['eyes'], .3); return q


class Man:
    """Joints are empties: + leans forward for torso and knee, - swings arms, legs and elbows forward. own = False: always 1.76 m, whatever his controls say (for shadows and crowds)"""
    def __init__(s, n, sk, r=None, own=True):
        k_, L, B = (BIG, LEG, BODY) if own else (1., .42, .55); s.r = r = r or (R if own else .036); s.leg = L; a_ = B / .55; head, t, a, l, eye = (sk[k] for k in ('head', 'torso', 'arms', 'legs', 'eye')); s.root = empty(n); s.j = {}
        def limb(name, parent, loc, length, m, up=False):
            e = empty(f'{n}_{name}', loc, parent); q = (0, 0, length if up else -length); tube(f'{n}_{name}_rod', (0, 0, 0), q, r, m, e); ball(f'{n}_{name}_end', r * 1.02, m, e, q, seg=16); s.j[name] = e; return e
        torso = limb('torso', s.root, (0, 0, 0), B, t, True); ball(n + '_hip', r * 1.1, t, s.root, seg=16)
        s.j['neck'] = empty(n + '_neck', (0, 0, B), torso); ball(n + '_head', .165 * k_, head, s.j['neck'], (0, 0, .17 * k_), seg=48); s.gaze = empty(n + '_gaze', (0, 0, .17 * k_), s.j['neck']); s.eyes = []
        for x in (-1, 1):
            e = empty(n + '_eye', (0, 0, 0), s.gaze); e.rotation_euler = (rad(-6), 0, rad(21 * x)); lid = empty(n + '_lid', (0, -.155 * k_, 0), e); ball(n + '_eyeball', .03 * k_, eye, lid, s=(1, .6, 1.5), seg=20); s.eyes.append(lid)
            k = 'LR'[x > 0]; u = limb('arm' + k, torso, (0, 0, .47 * a_), .3 * a_, a); limb('elb' + k, u, (0, 0, -.3 * a_), .28 * a_, a); u = limb('leg' + k, s.root, (0, 0, 0), L, l); limb('kne' + k, u, (0, 0, -L), L, l)
    def pose(s, fr, loc, rot, **a):
        s.root.location = loc; s.root.rotation_euler = [rad(v) for v in rot]; K(s.root, 'location', fr); K(s.root, 'rotation_euler', fr)
        for k, v in a.items(): e = s.j[k]; e.rotation_euler = [rad(x) for x in (v if isinstance(v, tuple) else (v, 0, 0))]; K(e, 'rotation_euler', fr)
    def look(s, fr, up, side, lids=1.):
        s.gaze.rotation_euler = (rad(-up), 0, rad(side)); K(s.gaze, 'rotation_euler', fr)
        for e in s.eyes: e.scale = (1, 1, max(.12, lids)); K(e, 'scale', fr)
    def play(s, move, fr, t, at=(0, 0, 0), turn=0.):
        """One of MOVES at second t. at = the ground under him, turn = degrees he is turned (0 looks to -Y). Walking and running need `at` to move with SPEED"""
        a = dict(globals()[move](t)); eyes = a.pop('eyes', (0, 0, blink(t))); lift = a.pop('lift', 0); flat = a.pop('flat', None)
        if flat is None:                                                   # the lower foot stands exactly on the ground
            x = lambda v: v[0] if isinstance(v, tuple) else v; down = max(math.cos(rad(x(a['leg' + q]))) + math.cos(rad(x(a['leg' + q]) + x(a['kne' + q]))) for q in 'LR') * s.leg; s.pose(fr, (at[0], at[1], at[2] + down + s.r * 1.02 + lift), (0, 0, turn), **a)
        else: s.pose(fr, (at[0], at[1], at[2] + s.r * 1.1 + lift), flat, **a)
        s.look(fr, *eyes)


def make(n, **kw): return Man(n, skin(), **kw)


# ------------------------------------------------------------ moves: second -> angles of the joints. eyes = (up, side, how far open)
blink = lambda t: 1 - .9 * hump(t % 2.6, 1.7, 1.86, .07)
REST = dict(armL=(-3, 8, 0), armR=(-3, -8, 0), elbL=-8, elbR=-8, legL=(0, 6, 0), legR=(0, -6, 0), kneL=0, kneR=0, torso=1, neck=0)
WALK, SWING = 6.2, 25.                                                    # steps: speed of the swing, degrees each way
SPEED = dict(walk=4 * LEG * math.sin(rad(SWING)) * WALK / math.pi, run=2.6 * TALLNESS)
def stand(t): return {**REST, 'torso': 1 + .8 * math.sin(t * 1.5), 'neck': .8 * math.sin(t * 1.5 + 1)}
def look_around(t):
    k = ss(t, .3, .8) - 2 * ss(t, 1.2, 1.8) + ss(t, 2.3, 2.7); return {**REST, 'neck': (3, 0, 48 * k), 'torso': (1, 0, 12 * k), 'eyes': (0, 16 * k, blink(t + .6))}
def walk(t):
    c, d = math.sin(t * WALK), math.cos(t * WALK); bend = lambda v: 5 + 46 * max(0, v) ** 1.4; return dict(torso=(4, 0, 5 * c), neck=(-2, 0, -5 * c), armL=(26 * c, 5, 0), armR=(-26 * c, -5, 0), elbL=-16 - 8 * max(0, -c), elbR=-16 - 8 * max(0, c), legL=-SWING * c, legR=SWING * c, kneL=bend(d), kneR=bend(-d))
def run(t, speed=9.5):
    """in the air: add .07 * abs(sin(t * speed)) to the height, play() does it by itself"""
    w = t * speed; c, d = math.sin(w), math.cos(w); return dict(torso=14, armL=42 * c, armR=-42 * c, elbL=-75, elbR=-75, legL=-14 - 44 * c, legR=-14 + 44 * c, kneL=38 + 34 * d, kneR=38 - 34 * d)
def wave(t):
    k = hump(t, .2, 2.5, .5); return {**REST, 'armR': (-3, -8 - 128 * k, 0), 'elbR': (-8 * (1 - k), (-26 + 24 * math.sin(t * 11)) * k, 0), 'neck': (0, 7 * k, 0)}
def lying(up=0., r=0., breath=0.):
    """on the back; up 0..1 sits up, r 0..1 rolls to the side. Root turned by (-90, -90 * r, 0)"""
    return dict(torso=((15 + breath) * (1 - r) + 68 * up, 15 * r, 0), neck=(4 * (1 - r) - 12 * up, 9 * r, 0),
                armL=(-3 - 40 * up - 62 * r, 17 * (1 - r), 0), armR=(-3 - 40 * up - 78 * r, -17 * (1 - r), 0), elbL=(-4 - 25 * up - 40 * r, 0, 0), elbR=(-4 - 25 * up - 30 * r, 0, 0),
                legL=(-1 - 38 * r, 7 * (1 - r), 0), legR=(-1 - 52 * r, -7 * (1 - r), 0), kneL=62 * r, kneR=74 * r)
def lie_down(t): return {**lying(1 - ss(t, .3, 1.3), 0, .9 * math.sin(t * 1.5)), 'flat': (-90, 0, 0), 'lift': .02, 'eyes': (-8, 0, 1 - .9 * ss(t, 1.6, 2.1))}
def sit_up(t): return {**lying(ss(t, .4, 1.3), 0, .9 * math.sin(t * 1.5)), 'flat': (-90, 0, 0), 'lift': .02, 'eyes': (-8, 0, .1 + .9 * ss(t, .1, .35))}
def roll_over(t): r = ss(t, .3, 1.8); return {**lying(0, r, .9 * math.sin(t * 1.5)), 'flat': (-90, -90 * r, 0), 'lift': .02 + .05 * hump(t, .3, 1.8, .6), 'eyes': (-8, 0, 1 - .9 * ss(t, 1.7, 2.1))}


MOVES = {'stand': ('Stand', 2.6, 0), 'look_around': ('Look around', 2.8, 0), 'walk': ('Walk', 3., SPEED['walk']), 'run': ('Run', 2., SPEED['run']), 'wave': ('Wave', 2.6, 0), 'lie_down': ('Lie down', 2.4, 0), 'sit_up': ('Sit up', 2., 0), 'roll_over': ('Roll over', 2.4, 0)}
FROM_SIDE = ('lie_down', 'sit_up', 'roll_over')
