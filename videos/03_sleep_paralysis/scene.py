"""Sleep paralysis with a stickman. Metres, Z up, bed along Y with the head at the back wall. Glowing body = muscles on, see facts.md"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../../kit'); from bl import *
import bl; TM = bl.start(D); T = TM['total']; LN = TM['lines']; N = round(T * FPS); rad = math.radians
st = lambda i, k=0.: (LN[i]['start'] - .1) * (1 - k) + (LN[i + 1]['start'] - .1 if i + 1 < len(LN) else T) * k      # moment k (0..1) inside sentence i
BED = .6                                                                  # top of the mattress
WALL = mat('wall', (.13, .17, .27), .9); FLOOR = mat('floor', (.07, .06, .065), .7); WOOD = mat('wood', (.16, .085, .05), .5); SHEET = mat('sheet', (.42, .47, .6), .9); PILLOW = mat('pillow', (.7, .74, .82), .9); FRAME = mat('frame', (.5, .53, .6)); SKY = mat('sky', (.32, .5, 1), .5, 0, 1.6); MOON = mat('moon', (1, .96, .84), .5, 0, 7)
PALE = (.62, .66, .74); HEAD = mat('head', PALE, .5, hi=True); TORSO = mat('torso', PALE, .5, hi=True); ARMS = mat('arms', PALE, .5, hi=True); LEGS = mat('legs', PALE, .5, hi=True); EYE = mat('eye', (.004, .004, .006), .3)
SHADE = mat('shade', (.003, .003, .005), .85); GLARE = mat('glare', (1, .12, .05), .5, 0, 9); DREAM = mat('dream', (1, .55, .12), .5, 0, 1.3); CLOUD = mat('cloud', (.035, .06, .17), .9, 0, .5); RIM = mat('rim', (.75, .85, 1), .5, 0, 1.6); SW = mat('switch', (.6, .62, .66), .35, hi=True); PLATE = mat('plate', (.75, .77, .8), .4); PAWN = mat('pawn', (.2, .24, .33), .6); EIGHT = mat('eight', (.2, .24, .33), .6, hi=True); DARK = mat('dark', (.02, .025, .04), .95)


def ball(n, r, m, p=None, loc=(0, 0, 0), s=(1, 1, 1), seg=32):
    o = lathe(n, [(max(1e-4, r * math.sin(math.pi * i / 16)), -r * math.cos(math.pi * i / 16)) for i in range(17)], m, p, loc, seg=seg); o.scale = s; return o


class Man:
    """Stands on Z, looks to -Y. Joints are empties: + leans forward for torso and knee, - swings arms, legs and elbows forward"""
    def __init__(s, n, body, head, eye, r=.036):
        t, a, l = body; s.root = empty(n); s.j = {}
        def limb(name, parent, loc, length, m, up=False):
            e = empty(f'{n}_{name}', loc, parent); q = (0, 0, length if up else -length); tube(f'{n}_{name}_rod', (0, 0, 0), q, r, m, e); ball(f'{n}_{name}_end', r * 1.02, m, e, q, seg=16); s.j[name] = e; return e
        torso = limb('torso', s.root, (0, 0, 0), .55, t, True); ball(n + '_hip', r * 1.1, t, s.root, seg=16)
        s.j['neck'] = empty(n + '_neck', (0, 0, .55), torso); ball(n + '_head', .165, head, s.j['neck'], (0, 0, .17), seg=48); s.gaze = empty(n + '_gaze', (0, 0, .17), s.j['neck']); s.eyes = []
        for x in (-1, 1):
            e = empty(n + '_eye', (0, 0, 0), s.gaze); e.rotation_euler = (rad(-6), 0, rad(21 * x)); lid = empty(n + '_lid', (0, -.155, 0), e); ball(n + '_eyeball', .03, eye, lid, s=(1, .6, 1.5), seg=20); s.eyes.append(lid)
            k = 'LR'[x > 0]; u = limb('arm' + k, torso, (0, 0, .47), .3, a); limb('elb' + k, u, (0, 0, -.3), .28, a); u = limb('leg' + k, s.root, (0, 0, 0), .42, l); limb('kne' + k, u, (0, 0, -.42), .42, l)
    def pose(s, fr, loc, rot, **a):
        s.root.location = loc; s.root.rotation_euler = [rad(v) for v in rot]; K(s.root, 'location', fr); K(s.root, 'rotation_euler', fr)
        for k, v in a.items(): e = s.j[k]; e.rotation_euler = [rad(x) for x in (v if isinstance(v, tuple) else (v, 0, 0))]; K(e, 'rotation_euler', fr)
    def look(s, fr, up, side, lids=1.):
        s.gaze.rotation_euler = (rad(-up), 0, rad(side)); K(s.gaze, 'rotation_euler', fr)
        for e in s.eyes: e.scale = (1, 1, max(.12, lids)); K(e, 'scale', fr)


# ------------------------------------------------------------ the room
box('floor', (12, 14, .2), (2, -3, -.1), FLOOR, bevel=0); box('wall_back', (12, .2, 6.4), (3.7, 1.45, 3.2), WALL, bevel=0)
for q in (((.2, 5.2, 1.), (-2.4, -1.15, .5)), ((.2, 5.2, 3.6), (-2.4, -1.15, 4.6)), ((.2, 2.75, 1.8), (-2.4, -2.375, 1.9)), ((.2, 1.05, 1.8), (-2.4, .925, 1.9))): box('wall_left', *q, WALL, bevel=0)      # window from y -1 to .4
box('night', (.02, 9, 9), (-6, 0, 2.4), SKY, bevel=0); ball('moon', .34, MOON, loc=(-5.6, -.05, 2.55))
for a, b in (((.12, 1.5, .07), (-2.3, -.3, 1.)), ((.12, 1.5, .07), (-2.3, -.3, 2.8)), ((.12, .07, 1.8), (-2.3, -1., 1.9)), ((.12, .07, 1.8), (-2.3, .4, 1.9)), ((.06, .05, 1.8), (-2.3, -.3, 1.9)), ((.06, 1.4, .05), (-2.3, -.3, 1.9))): box('window', a, b, FRAME, bevel=.01)
box('bed', (1.3, 2.3, .22), (0, 0, .22), WOOD, bevel=.04); box('mattress', (1.2, 2.2, .3), (0, 0, BED - .15), SHEET, bevel=.08); box('headboard', (1.35, .1, 1.05), (0, 1.2, .52), WOOD, bevel=.05); box('pillow', (.72, .42, .15), (0, .74, BED + .045), PILLOW, bevel=.07)
for x in (-.55, .55):
    for y in (-1.05, 1.05): rod('foot', .045, 0, .15, WOOD, loc=(x, y, 0))
SX, SZ = .98, 1.62; box('plate', (.36, .04, .56), (SX, 1.33, SZ), PLATE, bevel=.03); TOG = empty('toggle', (SX, 1.3, SZ)); box('toggle_part', (.13, .2, .13), (0, -.09, 0), SW, TOG, .03)
# ------------------------------------------------------------ people
ME = Man('me', (TORSO, ARMS, LEGS), HEAD, EYE); SH1 = Man('figure', (SHADE,) * 3, SHADE, GLARE, .045); SH2 = Man('weight', (SHADE,) * 3, SHADE, GLARE, .055)
BUB = empty('bubble', (.0, 1.02, 2.5)); o = lathe('cloud', [(1e-4, .1), (.74, .1), (.74, .14), (1e-4, .14)], CLOUD, BUB, axis='Y', seg=64); lathe('rim', [(.74 + .03 * math.cos(a), .1 + .03 * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]], RIM, BUB, axis='Y', seg=64)
RUN = Man('runner', (DREAM,) * 3, DREAM, EYE); RUN.root.parent = BUB; RUN.root.scale = (.62,) * 3
DOTS = [ball(f'dot{i}', r, RIM, loc=p, seg=20) for i, (r, p) in enumerate(((.035, (.02, .82, 1.12)), (.055, (.05, .9, 1.32)), (.08, (.04, .98, 1.55))))]
# ------------------------------------------------------------ one hundred people, eight of them lit
GX = 40; proto = None; lit = {7, 19, 32, 46, 51, 68, 84, 95}
for i in range(100):
    x, z = GX + (i % 10 - 4.5) * .5, (i // 10) * .82
    for m, on in ((PAWN, 0), (EIGHT, 1)):
        if (i in lit) != bool(on): continue
        e = empty(f'pawn{i}', (x, 0, z)); ball('p_head', .1, m, e, (0, 0, .6), seg=20)
        for a, b in (((0, 0, .5), (0, 0, .26)), ((0, 0, .27), (-.09, 0, 0)), ((0, 0, .27), (.09, 0, 0)), ((0, 0, .43), (-.14, 0, .27)), ((0, 0, .43), (.14, 0, .27))): tube('p_rod', a, b, .024, m, e, seg=8)
box('board', (14, .1, 16), (GX, .5, 4), DARK, bevel=0)
# ------------------------------------------------------------ timing, all bound to the sentences
off, wake, fig, wgt, gone, on, roll = st(2, .47), st(3, .22), st(4, .4), st(4, .7), st(5, .42), st(5, .74), st(6, .55)
CUT7 = st(6); low = 9.
for fr in range(1, N + 1):
    t = (fr - 1) / FPS; br = .9 * math.sin(t * 1.5)                       # breathing never stops
    # me: on the back, sits up when the muscles are back, then lies on the side
    up = ss(t, on + .25, on + 1.2) if t < CUT7 else 0; r = ss(t, roll, roll + 1.5); z = BED + .05 + .05 * hump(t, roll, roll + 1.5, .6)
    ME.pose(fr, (.0, -.1, z), (-90, -90 * r, 0), torso=((15 + br) * (1 - r) + 68 * up, 15 * r, 0), neck=(4 * (1 - r) - 12 * up, 9 * r, 0),
            armL=(-3 - 40 * up - 62 * r, 17 * (1 - r), 0), armR=(-3 - 40 * up - 78 * r, -17 * (1 - r), 0), elbL=(-4 - 25 * up - 40 * r, 0, 0), elbR=(-4 - 25 * up - 30 * r, 0, 0),
            legL=(-1 - 38 * r, 7 * (1 - r), 0), legR=(-1 - 52 * r, -7 * (1 - r), 0), kneL=62 * r, kneR=74 * r)
    asleep = t > st(2) - .02 and t < wake; opened = ss(t, .35, .8) * (0 if asleep else 1) if t < wake else ss(t, wake, wake + .25); late = ss(t, roll + 1.2, roll + 1.9)
    dart = 0 if asleep or t > on else 30 * (ss(t, 1.2, 1.4) - 2 * ss(t, 1.9, 2.1) + ss(t, 2.7, 2.9)) + 24 * (ss(t, wake + .7, wake + .9) - 2 * ss(t, wake + 1.5, wake + 1.7) + ss(t, wake + 2.2, wake + 2.4)) - 34 * (ss(t, fig + .1, fig + .3) - ss(t, wgt, wgt + .2))
    if t < CUT7: dart += 66 * ss(t, on + .8, on + 1.3)                     # relieved, he looks at us
    ME.look(fr, -22 * (1 - up) * (1 - r), dart, opened * (1 - late) - .85 * hump(t, on - .3, on - .1, .08))
    # muscles: on while awake or asleep and moving, off from the switch to the switch
    k = lambda d: 0 if t < st(2) - .02 else .75 * (1 - ss(t, off + d, off + d + .3)) if t < on - .3 else .75 * ss(t, on + d, on + d + .25)
    hi('torso', k(0), fr); hi('arms', k(.2), fr); hi('legs', k(.4), fr); hi('head', 0 if t < wake else .7 * ss(t, wake, wake + .4) * (1 - .8 * late), fr)
    s = 0 if t < st(2) - .02 else 1 - ss(t, off - .1, off + .06) if t < on - .3 else ss(t, on - .1, on + .06); TOG.rotation_euler.x = rad(-24 + 48 * s); K(TOG, 'rotation_euler', fr); hi('switch', .8 * s, fr)
    # the dream
    a, b = st(2, .06), st(3) - .14; grow = ss(t, a + .35, a + .9) * (1 - ss(t, b - .1, b + .12)); BUB.scale = [max(0, grow)] * 3; K(BUB, 'scale', fr)
    for i, q in enumerate(DOTS): scale(q, ss(t, a + .1 * i, a + .1 * i + .25) * (1 - ss(t, b - .1, b + .05)), fr)
    if st(2) - .1 < t < b + .2:
        w = t * 9.5; c, d = math.sin(w), math.cos(w); RUN.pose(fr, (0, 0, -.09 + .07 * abs(c)), (0, 0, 90), torso=14, armL=42 * c, armR=-42 * c, elbL=-75, elbR=-75, legL=-14 - 44 * c, legR=-14 + 44 * c, kneL=38 + 34 * d, kneR=38 - 34 * d)
    # what leaks out of it: a figure in the corner, a weight on the chest
    v = ss(t, fig - .15, fig + .5) * (1 - ss(t, gone, gone + .8)); SH1.root.scale = (1.3 * v, 1.3 * v, 1.45 * v) if v > .01 else (0, 0, 0); K(SH1.root, 'scale', fr)
    SH1.pose(fr, (-1.62, .72, 1.218 * v), (0, 0, 38), torso=(7 + 1.5 * math.sin(t * .9), 0, 0), neck=(14, 9 * math.sin(t * .7), 0), armL=(-6, 11, 0), armR=(-6, -11, 0), elbL=-12, elbR=-12, legL=(0, 5, 0), legR=(0, -5, 0))
    v = ss(t, wgt - .15, wgt + .3) * (1 - ss(t, gone, gone + .8)); scale(SH2.root, .92 * v, fr)
    SH2.pose(fr, (0, .04, BED + .24 + .9 * (1 - ss(t, wgt - .15, wgt + .3))), (0, 0, 180), torso=(26 + 2 * math.sin(t * 1.1), 0, 0), neck=(34, 0, -26), armL=(-38, 16, 0), armR=(-38, -16, 0), elbL=-12, elbR=-12, legL=(-125, 0, 34), legR=(-125, 0, -34), kneL=125, kneR=125)
    hi('eight', ss(t, st(1, .58), st(1, .66)), fr)
# ------------------------------------------------------------ checks: nobody sinks into the bed
flush(); bl.KEYS.clear(); dg = bpy.context.evaluated_depsgraph_get(); worst = {}; near = 9
parts = {m: [o for o in bl.col.all_objects if o.type == 'MESH' and o.name.startswith(m + '_')] for m in ('me', 'weight')}
for fr in [round(x * FPS) for x in (1, 5, 13, 19, wgt + .6, gone - .1, on + 1.4, roll + .4, roll + .8, roll + 1.2, T - .3)]:
    bl.sc.frame_set(fr); dg.update()
    if wgt + .4 < fr / FPS < gone:                                        # the weight sits on the body, never inside the head
        c = bpy.data.objects['me_head'].evaluated_get(dg).matrix_world.translation
        near = min([near] + [(e.matrix_world @ v.co - c).length for e in (o.evaluated_get(dg) for o in parts['weight']) for v in e.data.vertices])
    for m, L in parts.items():
        if m == 'weight' and not wgt + .4 < fr / FPS < gone: continue
        for o in L:
            e = o.evaluated_get(dg); z = min((e.matrix_world @ v.co).z for v in e.data.vertices)
            if z < worst.get(m, (9,))[0]: worst[m] = (z, o.name, fr)
for m, (z, n, fr) in worst.items(): print(f'CHECK {m}: lowest point {1000 * (z - BED):+.0f} mm from the mattress ({n}, frame {fr})'); assert z > BED - .012, 'sinks into the bed'
print(f'CHECK weight: {1000 * (near - .165):.0f} mm away from the head'); assert near > .17, 'touches the head'
print('CHECK order: off %.1f < awake %.1f < figure %.1f < weight %.1f < gone %.1f < on %.1f < rolls %.1f' % (off, wake, fig, wgt, gone, on, roll)); assert off + .7 < wake < fig < wgt < gone < on < roll
# ------------------------------------------------------------ shots, light, sound
S = [(0, (.25, -1.05, 2.15), (.12, -.55, 1.8), (0, .52, .8), (0, .6, .8), 42), (st(1), (1.9, -5.6, 3.1), (1.4, -5.2, 2.9), (-.1, .2, 1.05), (-.1, .3, 1.0), 46), (st(1, .27), (GX + .5, -11.8, 4.1), (GX - .3, -11.2, 4.), (GX, 0, 3.55), (GX, 0, 3.6), 38),
     (st(2), (.9, -5.5, 2.7), (.55, -5.0, 2.6), (.1, .5, 1.6), (.1, .6, 1.65), 36), (st(3), (1.15, -1.75, 2.35), (.8, -1.5, 2.2), (0, .25, .72), (0, .3, .72), 35), (st(4), (2.3, -4.7, 2.2), (1.9, -4.3, 2.1), (-.6, .3, 1.2), (-.65, .35, 1.2), 40),
     (st(4, .655), (3.5, -.9, 1.45), (3.1, -.75, 1.4), (-.1, .3, 1.05), (-.1, .3, 1.05), 40), (st(5), (2.75, 1.0, 1.75), (2.45, .95, 1.65), (-.2, .12, 1.0), (-.15, .15, 1.0), 27), (st(6), (1.5, -3.9, 3.0), (1.15, -3.5, 2.75), (0, .15, .8), (0, .2, .75), 36)]
shots(S, T)
snd = [['wind', 0, st(1), .05], ['hit', .3, .25, 60], ['psh', a + .35, .07], ['clink', off, .5], ['psh', wake, .16], ['wind', st(4), gone, .16], ['hit', fig, .5, 55], ['hit', wgt + .15, 1.3, 130], ['psh', gone, .12], ['clink', on, .5], ['motor', roll, roll + .9, .015, 60]]
finish(D + '/build/scene.blend', [((-1.9, -.3, 2.1), (.4, .1, .5), 1.3, 95, (.55, .7, 1)), ((2.8, -5, 4.6), (0, .4, .9), 3, 95, (.55, .8, 1)), ((3.4, .2, 3.4), (0, .2, .7), 1.6, 30, (1, .82, .66)), ((GX - 4, -9, 11), (GX, 0, 4), 5, 1500, (.8, .87, 1))], dict(shots=[round(q[0], 3) for q in S], sound=snd), D, sky=(.012, .018, .035), exposure=.25)
