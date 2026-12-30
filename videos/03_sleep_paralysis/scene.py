"""Sleep paralysis with a stickman. Metres, Z up, bed along Y with the head at the back wall. Glowing body = muscles on, see facts.md"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../../kit'); from bl import *
import bl; from cast import use; TM = bl.start(D); T = TM['total']; LN = TM['lines']; N = round(T * FPS); rad = math.radians
st = lambda i, k=0.: (LN[i]['start'] - .1) * (1 - k) + (LN[i + 1]['start'] - .1 if i + 1 < len(LN) else T) * k      # moment k (0..1) inside sentence i
MAN = use('stickman'); ROOM = use('bedroom'); BED = ROOM.BED; ball = MAN.ball      # shared with other videos, see cast/
SHADE = mat('shade', (.003, .003, .005), .85); GLARE = mat('glare', (1, .12, .05), .5, 0, 9); DREAM = mat('dream', (1, .55, .12), .5, 0, 1.3); CLOUD = mat('cloud', (.035, .06, .17), .9, 0, .5); RIM = mat('rim', (.75, .85, 1), .5, 0, 1.6); PAWN = mat('pawn', (.2, .24, .33), .6); EIGHT = mat('eight', (.2, .24, .33), .6, hi=True); DARK = mat('dark', (.02, .025, .04), .95)

TOG = ROOM.make().toggle
# ------------------------------------------------------------ people
dark = lambda m, eye: {**dict.fromkeys(('head', 'torso', 'arms', 'legs'), m), 'eye': eye}; OWN = MAN.skin()
ME = MAN.Man('me', OWN); SH1 = MAN.Man('figure', dark(SHADE, GLARE), .045, own=False); SH2 = MAN.Man('weight', dark(SHADE, GLARE), .055, own=False)      # his body, but always the same size
BUB = empty('bubble', (.0, 1.02, 2.5)); o = lathe('cloud', [(1e-4, .1), (.74, .1), (.74, .14), (1e-4, .14)], CLOUD, BUB, axis='Y', seg=64); lathe('rim', [(.74 + .03 * math.cos(a), .1 + .03 * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]], RIM, BUB, axis='Y', seg=64)
RUN = MAN.Man('runner', dark(DREAM, OWN['eye'])); RUN.root.parent = BUB; RUN.root.scale = (.62,) * 3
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
    ME.pose(fr, (.0, -.1, z), (-90, -90 * r, 0), **MAN.lying(up, r, br))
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
        RUN.pose(fr, (0, 0, -.09 + .07 * abs(math.sin(t * 9.5))), (0, 0, 90), **MAN.run(t))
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
finish(D + '/build/scene.blend', [*ROOM.lights(), ((GX - 4, -9, 11), (GX, 0, 4), 5, 1500, (.8, .87, 1))], dict(shots=[round(q[0], 3) for q in S], sound=snd), D, sky=ROOM.SKY, exposure=ROOM.EXPOSURE)
