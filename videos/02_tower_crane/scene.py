"""Tower crane that climbs one mast section. Metres, Z up, jib along +X. Procedure after the QTZ125 (TC6015) manual, see facts.md"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../../kit'); from bl import *
import bl; TM = bl.start(D); T = TM['total']; LN = TM['lines']; N = round(T * FPS); st = lambda i, k=0.: (LN[i]['start'] - .1) * (1 - k) + (LN[i + 1]['start'] - .1 if i + 1 < len(LN) else T) * k
S = 2.8; NS = 6; H = S * NS; W = .8                                       # section height, sections at the start, mast top, half width of the mast
WHITE = mat('white', (.72, .74, .76)); GREY = mat('grey', (.22, .24, .27)); DARK = mat('dark', (.035, .04, .05), .6); STEEL = mat('steel', (.62, .64, .67), .22, 1.); CONC = mat('concrete', (.2, .21, .23), .9); GROUND = mat('ground', (.05, .058, .068), .95); GLASS = mat('window', (.03, .05, .07), .08); ROPE = mat('rope', (.02, .02, .02))
MAST = mat('mast', (.6, .62, .65)); NEW = mat('newsec', (.6, .62, .65), hi=True); CAGE = mat('cage', (.09, .17, .3), hi=True); CYL = mat('cyl', (.62, .03, .03), .35, hi=True); CLAW = mat('claw', (.62, .03, .03), .35, hi=True); BOLT = mat('bolt', (.62, .64, .67), .3, 0, hi=True); TOP = mat('top', (.72, .74, .76), hi=True); CW = mat('counter', (.3, .31, .33), .8, hi=True); ARR = mat('arrow', (1, .34, 0), .5, 0, .75)
def section(n, m, parent=None, loc=(0, 0, 0)):
    e = empty(n, loc, parent); b = []; c = [(-W, -W), (W, -W), (W, W), (-W, W)]; b += [((x, y, .03), (x, y, S - .03), .17) for x, y in c]
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        for z in (.12, S / 2, S - .12): b.append(((*p, z), (*q, z), .09))
        b += [((*p, .12), (*q, S / 2), .07), ((*q, S / 2), (*p, S - .12), .07)]
    truss(n, b, m, e)
    for x, y in c:
        for z in (.05, S - .05): box('flange', (.27, .27, .09), (x, y, z), m, e, .01)
    for z in (.35, .35 + S / 2):                                         # step lugs at the back, the cylinder and the claws stand on them
        for y in (-.52, .52): box('lug', (.2, .5, .16), (-W - .14, y, z), m, e, .02)
    return e
box('ground', (90, 90, .4), (0, 0, -1.2), GROUND, bevel=0); box('foundation', (6.5, 6.5, 1.), (0, 0, -.5), CONC, bevel=.06)
for i in range(NS): section(f'mast{i}', MAST, None, (0, 0, i * S))
for fl in range(5):                                                       # the building it works on
    box('slab', (15, 10, .28), (3, 11.5, 2.4 + fl * 3.), CONC, bevel=.02)
    if fl < 4: [box('column', (.4, .4, 2.75), (x, y, 3.9 + fl * 3.), CONC, bevel=.02) for x in (-3.5, 1, 5, 9.5) for y in (7.3, 11.5, 15.7)]
# ------------------------------------------------------------ everything that is lifted (origin = joint between mast and crane)
UP = empty('UP', (0, 0, H)); box('bracket', (2.1, 2.1, .4), (0, 0, .22), TOP, UP, .04); lathe('slew_ring', [(.55, .42), (1.05, .42), (1.05, .78), (.55, .78)], STEEL, UP, seg=48); box('turntable', (2., 2., .35), (0, 0, .96), TOP, UP, .04)
sq = [(-.75, -.75), (.75, -.75), (.75, .75), (-.75, .75)]; b = [((x, y, 1.1), (x, y, 4.1), .16) for x, y in sq]
for i in range(4): p, q = sq[i], sq[(i + 1) % 4]; b += [((*p, 1.2), (*q, 2.6), .08), ((*q, 2.6), (*p, 4.), .08), ((*p, 4.), (*q, 4.), .1), ((*p, 2.6), (*q, 2.6), .08)]
b += [((x, y, 4.1), (0, y * .25, 9.6), .15) for x, y in sq] + [((-.5, -.55, 5.8), (.5, -.55, 5.8), .08), ((-.5, .55, 5.8), (.5, .55, 5.8), .08), ((-.3, -.4, 7.5), (.3, -.4, 7.5), .08), ((-.3, .4, 7.5), (.3, .4, 7.5), .08)]; truss('tower_head', b, TOP, UP); rod('sheave', .35, -.15, .15, GREY, UP, (0, 0, 9.65), 'Y')
box('cabin', (1.5, 1.25, 1.9), (1.75, -1.35, 2.15), TOP, UP, .08); box('cab_glass', (.06, 1.05, 1.25), (2.5, -1.35, 2.35), GLASS, UP, .01); box('cab_side', (1.1, .06, 1.), (1.8, -1.98, 2.4), GLASS, UP, .01); box('cab_floor', (1.7, 1.3, .1), (1.7, -1.35, 1.15), GREY, UP, .01)
JL = 26.; JZ = 3.9; b = []; n = 13; dx = (JL - .8) / n                      # jib: triangular lattice
for y in (-.55, .55): b.append(((.8, y, JZ), (JL, y, JZ), .13))
b.append(((.8, 0, JZ + 1.05), (JL - dx, 0, JZ + 1.05), .13))
for i in range(n):
    x = .8 + i * dx
    for y in (-.55, .55): b += [((x, y, JZ), (x + dx / 2, 0, JZ + 1.05), .06), ((x + dx / 2, 0, JZ + 1.05), (x + dx, y, JZ), .06)]
    b.append(((x, -.55, JZ), (x, .55, JZ), .06))
truss('jib', b, TOP, UP); truss('counterjib', [((-.8, y, JZ), (-11.5, y, JZ), .2) for y in (-.6, .6)] + [((-1.5 - 1.6 * i, -.6, JZ), (-1.5 - 1.6 * i, .6, JZ), .1) for i in range(7)], TOP, UP); box('deck', (7.5, 1., .06), (-5., 0, JZ + .12), GREY, UP, .01); box('winch', (1.6, 1., .9), (-6.6, 0, JZ + .6), GREY, UP, .06); rod('drum', .42, -.6, .6, STEEL, UP, (-5.2, 0, JZ + .6), 'Y')
for i in range(5): box('counterweight', (.42, 1.7, 2.5), (-9.2 - i * .5, 0, JZ - .75), CW, UP, .04)
for y in (-.12, .12): tube('tie', (0, y, 9.5), (9.5, y, JZ + 1.05), .045, STEEL, UP); tube('tie', (0, y, 9.5), (19, y, JZ + 1.05), .045, STEEL, UP); tube('tie', (0, y * 4, 9.5), (-9, y * 4.5, JZ + .1), .045, STEEL, UP)
# climbing cage: hangs under the crane, open to the jib side in its upper half
C = 1.32; cc = [(-C, -C), (C, -C), (C, C), (-C, C)]; Z0 = -6.2; b = [((x, y, Z0), (x, y, 0), .16) for x, y in cc]
for i in range(4):
    p, q = cc[i], cc[(i + 1) % 4]; front = i == 1
    for z in ((Z0, -4.7, -3.25, -.05) if front else (Z0, -4.7, -3.25, -1.7, -.05)): b.append(((*p, z), (*q, z), .12))
    b += [((*p, Z0), (*q, -4.7), .08), ((*q, -4.7), (*p, -3.25), .08)]
    if not front and i != 3: b += [((*p, -3.25), (*q, -1.7), .08), ((*q, -1.7), (*p, -.05), .08)]
truss('cage', b, CAGE, UP)
for z in (-3.3, -6.1):                                                    # work platforms with rails
    for y in (-1.85, 1.85): box('platform', (3.9, .85, .07), (0, y, z), GREY, UP, .01)
    box('platform', (.75, 4.5, .07), (-1.95, 0, z), GREY, UP, .01) if z < -5 else None
    truss('rail', [((x, y, z), (x, y, z + 1.05), .045) for y in (-2.25, 2.25) for x in (-1.9, -.6, .6, 1.9)] + [((-1.9, y, z + h), (1.9, y, z + h), .045) for y in (-2.25, 2.25) for h in (.55, 1.05)], CAGE, UP)
for x, y in cc:
    for z in (-6., -3.5): rod('guide_roller', .13, -.1, .1, STEEL, UP, (x * .8, y * .8 + (.0), z), 'Y', 20, .02)
RZ = -2.98                                                                # entry rail: two beams that carry the waiting section
for y in (-.95, .95): box('entry_rail', (4.6, .12, .2), (2.05, y, RZ), CAGE, UP, .015); tube('rail_stay', (4.2, y, RZ), (C, y * 1.35, -.2), .04, STEEL, UP)
truss('entry_brace', [((4.2, -.95, RZ), (4.2, .95, RZ), .1)], CAGE, UP)
# cylinder at the back: barrel hangs on the cage, rod stands on the cross beam, cross beam stands on the lugs of the mast
XC = -W - .3 - .28; BZ = -1.45; box('cyl_beam', (.34, 2.7, .34), (XC, 0, BZ), CAGE, UP, .04); BAR = empty('BAR', (XC, 0, BZ), UP); rod('barrel', .21, -2.05, -.15, CYL, BAR); rod('barrel_cap', .25, -2.12, -1.95, GREY, BAR)
FOOT = empty('FOOT', (XC, 0, 0)); rod('piston', .125, .1, 2.05, STEEL, FOOT); box('cross_beam', (.5, 1.0, .26), (.2, 0, .02), CYL, FOOT, .04)
CL = []                                                                   # claws on the cage that catch the lugs between the strokes
for y in (-.66, .66): e = empty('CLAW', (-C + .02, y, -5.07), UP); box('claw', (.5, .16, .3), (.12, 0, 0), CLAW, e, .04); rod('claw_pin', .1, -.12, .12, STEEL, e, (-.05, 0, 0), 'Y'); CL.append(e)
# new section, its slings, spare load, trolley and hook
SEC = section('SEC', NEW); ROLL = empty('ROLL', (0, 0, 0), SEC)
for x in (-.6, .6):
    for y in (-.95, .95): rod('wheel', .11, -.05, .05, STEEL, ROLL, (x, y, -.04), 'Y', 20, .015)
LOAD = section('LOAD', MAST); TRO = empty('TRO', (6, 0, JZ), UP); box('trolley', (1.3, 1.35, .22), (0, 0, -.2), GREY, TRO, .04); [rod('tw', .13, -.06, .06, STEEL, TRO, (x, y, -.04), 'Y', 20, .02) for x in (-.5, .5) for y in (-.62, .62)]
HOOK = empty('HOOK'); box('hook_block', (.5, .3, .62), (0, 0, 0), CYL, HOOK, .06); rod('hook', .1, -.62, -.3, STEEL, HOOK); ROPES = []
for x, y in ((-.2, -.1), (.2, -.1), (-.2, .1), (.2, .1)): r = rod('rope', .022, 0, 1, ROPE, None, seg=8, ch=.004); ROPES.append((r, x, y))
SL = empty('SLING', (0, 0, -.6), HOOK); [tube('sling', (0, 0, 0), (x * W, y * W, -1.3), .02, ROPE, SL, 8) for x in (-1, 1) for y in (-1, 1)]
# bolts: 8 at the joint crane/mast, 8 at the joint new section/old mast
def bolts(z):
    o = []
    for x in (-W, W):
        for y in (-W, W):
            for k in (-1, 1): e = empty('BOLT', (x + .2 * (k > 0) * (1 if x > 0 else -1), y + .2 * (k < 0) * (1 if y > 0 else -1), z)); rod('bolt', .055, -.36, .2, BOLT, e, seg=12, ch=.01); rod('nut', .105, -.27, -.12, BOLT, e, seg=6, ch=.012); o.append(e)
    return o
B0, B1, B2 = bolts(H), bolts(H), bolts(H + S)
A_UP = [arrow('lift', (x, y, 1.4), (0, 0, 1), UP, ARR, 1.3) for x, y in ((-3.6, 0), (4.4, 0))]; A_CW = arrow('w1', (-10.2, 0, JZ - 2.3), (0, 0, -1), UP, ARR, 1.9); A_LD = empty('w2', (0, 0, 0)); arrow('w2', (0, 0, -.5), (0, 0, -1), A_LD, ARR, 1.9)
# ------------------------------------------------------------ timing, all bound to the sentences
h1, h2 = 1.45, 2.95; tb = [st(5, .25), st(5, .75)]; l0, l1 = st(6, .1), st(6, .97); c0, c1 = st(7, .05), st(7, .28); f0, f1 = st(7, .36), st(7, .56); s0, s1 = st(7, .6), st(7, .97); r0, r1 = st(8, .28), st(8, .62); d1 = st(8, .74); q0, q1 = st(9, .12), st(9, .5); w0, w1 = st(9, .6), st(9, .92)
lift = lambda t: h1 * ramp(t, l0, l1) + .015 * 0 + (h2 - h1) * ramp(t, s0, s1) - .05 * ss(t, r1 + .1, d1) - .1 * ss(t, q0, q1)
LUG = [H - 2 * S + S / 2 + .35 + .19, H - S + .35 + .19]                # height of the cross beam on its first and second pair of lugs
foot = lambda t: LUG[0] + (LUG[1] - LUG[0]) * ss(t, f0, f1); a0, a1 = st(3, .08), st(3, .55); m0, m1 = st(3, .58), st(3, .95)
XW = 2.95; bal = lambda t: 5. + 5.5 * ss(t, st(4, .32), st(4, .8)) + .7 * (hump(t, st(4, .74), st(4, .92), .5)); X0 = 6.2
def trol(t): return X0 + (XW - X0) * ss(t, m0, m0 + (m1 - m0) * .6) if t < st(4) else bal(t)
secz = lambda t: 0 if t < a0 else (H + RZ + .15 + .5) * ss(t, a0, a1) - .5 * ss(t, m0 + (m1 - m0) * .62, m1)
bad = []; mx = [0, 9]
for fr in range(1, N + 1):
    t = (fr - 1) / FPS; h = lift(t); UP.location.z = H + h; K(UP, 'location', fr, 2); ft = foot(t); FOOT.location.z = ft; FOOT.location.x = XC - .32 * hump(t, f0 - .15, f1 + .15, .3); K(FOOT, 'location', fr)
    ln = H + h + BZ - ft; mx = [max(mx[0], ln), min(mx[1], ln)]             # cylinder length between its two ends
    k = ss(t, c0, c1) - ss(t, s0 + .2, s0 + .9)
    for e in CL: e.rotation_euler.y = math.radians(-62) * (1 - k); K(e, 'rotation_euler', fr, 1)
    # new section: ground -> rail -> rides up with the cage -> rolls in -> set down
    tr = trol(t); sx = tr if t < st(4) else XW * (1 - ss(t, r0, r1)); sz = secz(t) if t < st(4) else H + RZ + .15 + h
    if t >= d1: sz = H
    SEC.location = (sx, 0, sz); K(SEC, 'location', fr); scale(ROLL, 1 if t > st(3, .5) and t < d1 + .4 else 0, fr)
    hang = t < st(4) - .02; TRO.location.x = tr; K(TRO, 'location', fr, 0); jz = H + h + JZ - .3
    if hang: hz = sz + S + 1.9 if t >= a0 else S + 1.9
    else: hz = H + h - 6.5
    if t < st(4): hz += 1.2 * ss(t, m1 - .1, st(4))
    HOOK.location = (tr, 0, hz); K(HOOK, 'location', fr); LOAD.location = (tr, 0, hz - 1.9 - S); K(LOAD, 'location', fr); scale(LOAD, 0 if t < st(4) else 1, fr)
    for r, x, y in ROPES: r.location = (tr + x, y, hz + .3); r.scale = (1, 1, max(.01, jz - hz - .3)); K(r, 'location', fr); K(r, 'scale', fr)
    for i in range(8):
        out = ss(t, tb[0] + i * (tb[1] - tb[0]) / 8, tb[0] + (i + 1.2) * (tb[1] - tb[0]) / 8); B0[i].location.z = H - .55 * out; K(B0[i], 'location', fr, 2); scale(B0[i], 1 - out, fr)
        v = ss(t, st(8, .72) + i * .12, st(8, .72) + i * .12 + .4); B1[i].location.z = H - .5 * (1 - v); K(B1[i], 'location', fr, 2); scale(B1[i], v, fr)
        v = ss(t, w0 + i * (w1 - w0) / 8, w0 + (i + 1.2) * (w1 - w0) / 8); B2[i].location.z = H + S - .5 * (1 - v); K(B2[i], 'location', fr, 2); scale(B2[i], v, fr)
    hi('cyl', hump(t, st(1), st(2)) + hump(t, st(6), st(6, .55)) + hump(t, st(7, .32), st(8)), fr); hi('cage', hump(t, st(2), st(3)), fr); hi('newsec', hump(t, st(3), st(4)) + hump(t, st(8, .2), st(9)), fr); hi('bolt', hump(t, st(5), st(6)) + hump(t, st(8, .66), st(10)), fr); hi('claw', hump(t, st(7), st(7, .55)), fr); hi('counter', hump(t, st(4, .55), st(5)), fr); hi('top', 0, fr)
    for e in A_UP: scale(e, hump(t, l0, l1) * (t > st(6, .5)), fr)
    v = hump(t, st(4, .62), st(5)); scale(A_CW, v, fr); A_LD.location = (tr, 0, hz - 1.9 - S); K(A_LD, 'location', fr); scale(A_LD, v, fr)
print('CHECK cylinder length %.2f to %.2f m (barrel 2.05 + rod 2.05, needs 2.2 to 4.0)' % (mx[1], mx[0])); assert mx[1] > 2.15 and mx[0] < 4.0
z = lift(T); print('CHECK final lift %.3f m = one section %.3f' % (z, S)); assert abs(z - S) < 1e-3
g = lift(r0) - S; print('CHECK gap over the section when it rolls in %.3f m' % g); assert .05 < g < .3
print('CHECK bolts out before lift', tb[1] + .5 < l0 + .6, '| claws in before the foot moves', c1 <= f0, '| section down before crane settles', d1 <= q0, '| bolts after settling', q1 <= w0); assert tb[1] <= l0 and c1 <= f0 and s0 >= f1 and d1 <= q0 and q1 <= w0
lug = H - S + .35; cz = H + h1 - 5.07 - .15; near = min((H - i * S / 2 + .35 + .08 for i in range(1, 6)), key=lambda q: abs(q - cz)); print('CHECK claw underside %.3f sits on lug top %.3f' % (cz, near)); assert abs(cz - near) < .03
SH = [(0, (15, -27, 2.5), (11.5, -28.5, 4.5), (2.2, 0, 15), (2.2, 0, 15.6), 27), (st(1), (-8.5, -6.5, 14.2), (-7.2, -7.6, 13.8), (-.9, 0, 13.2), (-.9, 0, 13.2), 34), (st(2), (10.5, -9, 17.5), (8, -12, 16.8), (.4, 0, 13.6), (.4, 0, 13.6), 32),
 (st(3), (18, -19, 9), (16.5, -21, 12), (3, 0, 9.5), (3, 0, 13), 28), (st(3, .6), (11, -12.5, 18.5), (9.5, -13.5, 18), (2, 0, 14.6), (2, 0, 14.6), 32), (st(4), (2, -37, 21), (-.5, -37, 20), (.2, 0, 17.2), (.2, 0, 17.2), 27), (st(5), (3.4, -4.6, 15.9), (2.6, -5.1, 15.8), (.1, -.5, 16.6), (.1, -.5, 16.6), 38),
 (st(6), (-7.2, -6.8, 12.9), (-6.6, -7.6, 13.6), (-.8, 0, 13.4), (-.8, 0, 14.), 32), (st(6, .5), (17, -29, 12), (14.5, -30.5, 13.5), (.6, 0, 17), (.6, 0, 18), 27), (st(7), (-5.4, -4.4, 14.6), (-4.9, -4.9, 14.4), (-1., 0, 13.5), (-1., 0, 13.5), 34), (st(7, .56), (-7.6, -6.6, 14.6), (-7., -7.4, 15.4), (-.8, 0, 14.4), (-.8, 0, 15.2), 32),
 (st(8), (9.5, -9.5, 21), (7.8, -11, 20.4), (1., 0, 17.4), (.6, 0, 17.4), 32), (st(8, .68), (5., -5.6, 18.6), (4.4, -6., 18.4), (0, -.2, 17.2), (0, -.2, 17.2), 36), (st(9), (3.6, -4.8, 18.7), (2.8, -5.3, 18.6), (.1, -.5, 19.45), (.1, -.5, 19.45), 36), (st(10), (26, -27, 36), (21, -31, 37), (2, 0, 19), (2, 0, 19), 27), (st(11), (13, -25, 5), (17, -33, 3), (2, 0, 17), (2, 0, 16.5), 27)]
bl.shots(SH, T)
snd = [['motor', a0, a1], ['motor', m0, m1, .06, 120], ['clink', m1], ['motor', st(4, .32), st(4, .85), .07, 110], ['hyd', l0, l1], ['clink', c1, .4], ['hit', c1, .35, 120], ['psh', f0], ['hyd', f0, f1, False, .1], ['hyd', s0, s1], ['motor', r0, r1, .06, 130], ['hit', d1 - .05, .7, 95, [310, 487]], ['hyd', q0, q1, False, .1], ['hit', q1 - .1, .8, 80, [270, 410]], ['wind', st(10), st(11)], ['wind', 0, st(1), .1], ['hit', .02, .5, 60]] + [['clink', tb[0] + (i + 1) * (tb[1] - tb[0]) / 8] for i in range(8)] + [['clink', w0 + (i + 1.2) * (w1 - w0) / 8] for i in range(8)]
bl.finish(D + '/build/scene.blend', [((14, -26, 38), (0, 0, 15), 14, 15000, (1, .95, .88)), ((-24, 10, 30), (0, 0, 15), 14, 9000, (.7, .83, 1)), ((-14, -18, 8), (0, 0, 14), 8, 3200, (.85, .92, 1)), ((12, -14, 20), (0, 0, 15), 6, 1600, (1, .97, .93))], dict(shots=[round(a[0], 3) for a in SH], sound=snd), D)
print('KIT middle frames', ','.join(str(round((a[0] * .35 + (SH[i + 1][0] if i + 1 < len(SH) else T) * .65) * FPS)) for i, a in enumerate(SH)))
