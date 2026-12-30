"""The jump, the Blender version of scene.js: same garden, same moves, same cameras. Only to compare both looks"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../../../../kit'); from bl import *
import bl; from cast import use; TM = bl.start(D); T = TM['total']; LN = TM['lines']; N = round(T * FPS); rad = math.radians; MAN = use('stickman')
H = 1.15; hexa = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)); M = lambda n, h, r=.9, e=0: mat(n, hexa(h), r, 0, e); rr = random.Random(5)
GR, RIM, LEAF, TRUNK, WALL, ROOF, DOOR, WHITE = M('grass', '#7cc04f', 1), M('rim', '#6a4630', 1), M('leaf', '#4fa04a'), M('trunk', '#7b5236'), M('wall', '#f7ead2'), M('roof', '#e2513f'), M('door', '#5a7fa8'), M('white', '#ffffff'); GLASS = M('glass', '#ffe9a8', .5, .4)
lathe('ground', [(H, 0), (90, 0), (90, -.3), (H, -.3)], GR, seg=128); lathe('rim', [(H - .02, .02), (H + .06, .09), (H + .3, .05), (H + .42, -.02), (H - .02, -.4)], RIM, seg=96)
z, i = 0, 0
while z < 140:
    h = 1.1 + rr.random() * 2.2 + z * .05; k = max(0, 1 - z / 75) ** 1.3; c = [x * k for x in hexa(('#a56b42', '#8a5535', '#9b6a4a', '#75482f', '#8c6146')[i % 5])]; lathe(f'ring{i}', [(H, -z - h), (H, -z), (H + .1, -z), (H + .1, -z - h)], mat(f'earth{i}', c, .95), seg=96); z += h; i += 1
def ball(n, r, m, loc, s=(1, 1, 1), p=None): o = lathe(n, [(max(1e-4, r * math.sin(math.pi * a / 16)), -r * math.cos(math.pi * a / 16)) for a in range(17)], m, p, loc, seg=32); o.scale = s; return o
def tree(x, y, s):
    tube('trunk', (x, y, 0), (x, y, 1.5 * s), .13 * s, TRUNK)
    for a, b, c, r in ((0, 0, 2.3, 1), (.55, .1, 1.9, .7), (-.5, -.2, 2, .75), (.05, -.35, 2.95, .62)): ball('leaf', r * s, LEAF, (x + a * s, y + b * s, c * s))
for a in ((-6.5, 6.5, 1.25), (-9.5, 3.4, 1), (11.5, 7, 1.5), (-3.6, 10, 1.1)): tree(*a)
HO = empty('house', (5.2, 5.4, 0)); HO.rotation_euler.z = -.42; box('walls', (4.6, 3.6, 2.6), (0, 0, 1.3), WALL, HO); obj('gable', [(x, y, z) for y in (-1.8, 1.8) for x, z in ((-2.3, 2.6), (2.3, 2.6), (0, 4.35))], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], WALL, HO)
for s in (-1, 1): box('roof', (3.35, 4.3, .18), (s * 1.32, 0, 3.42), ROOF, HO).rotation_euler.y = s * .651
box('chimney', (.5, .5, 1.4), (1.2, .6, 4.1), WALL, HO); box('door', (.95, .12, 1.8), (-.9, -1.82, .9), DOOR, HO); box('frame', (1.3, .1, 1.1), (.95, -1.81, 1.5), WHITE, HO); box('glass', (1.1, .1, .9), (.95, -1.84, 1.5), GLASS, HO); box('bar', (.07, .12, .9), (.95, -1.86, 1.5), WHITE, HO)
truss('fence', [((-13 + i * 1.05, 12.6, 0), (-13 + i * 1.05, 12.6, .95), .13) for i in range(26)] + [((-13.5, 12.66, z), (13.5, 12.66, z), .08) for z in (.3, .7)], WHITE)
FL = [M('f0', '#ffffff'), M('f1', '#ffd54a'), M('f2', '#f28aa5')]; STEM = M('stem', '#5fa03c')
for i in range(70):
    a, r = rr.random() * 6.283, 2.4 + rr.random() * 10; x, y = r * math.cos(a), r * math.sin(a) - 1
    if math.hypot(x, y) < 2.1 or math.hypot(x - 5.2, y - 5.4) < 3.6: continue
    tube('stem', (x, y, 0), (x, y, .16), .012, STEM, seg=6); ball('flower', .06, FL[i % 3], (x, y, .2))
for x, y, r, h, c in ((-32, 62, 30, 9, '#8fcf66'), (6, 74, 40, 13, '#7fc05c'), (44, 60, 30, 8, '#93d169')): ball('hill', 1, M(f'hill{x}', c, 1), (x, y, -1.5), (r, r * .5, h))
sk = MAN.skin(col=hexa('#f4f6fa')); ME = MAN.Man('me', sk); b = LN[1]['start'] - .15; c = LN[2]['start'] - .35; jump = b + 1.75; EDGE = -H - .42; v = MAN.SPEED['walk']; halt = b - .5; pull = lambda x: max(0, x)
for fr in range(1, N + 1):
    t = (fr - 1) / FPS; shot = 2 if t >= c else 1 if t >= b else 0
    if t < jump:
        x = EDGE - pull(halt - t) * v; peek = hump(t, b + .15, jump - .25, .4); dip = hump(t, jump - .42, jump + .1, .22)
        if ss(t, halt - .35, halt) < .5: ME.play('walk', fr, t - halt + 20 * math.pi / 6.2, (x, 0, 0), 90)
        else:
            a = dict(torso=2 + 26 * peek + 24 * dip, neck=18 * peek, armL=(-6 + 34 * dip, 10, 0), armR=(-6 + 34 * dip, -10, 0), elbL=-8, elbR=-8, legL=(-48 * dip, 5, 0), legR=(-48 * dip, -5, 0), kneL=88 * dip, kneR=88 * dip); up = (math.cos(rad(48 * dip)) + math.cos(rad(40 * dip))) * MAN.LEG
            ME.pose(fr, (EDGE, 0, up + ME.r), (0, 0, 90), **a); ME.look(fr, -22 * peek, 0, MAN.blink(t))
    else:
        q = t - jump; late = pull(t - c); w = math.sin(t * 7); s = ss(q, .1, .6)
        ME.pose(fr, (.12 * math.sin(t), .1 * math.cos(t * .8), -1.5 - 1.3 * late - .8 * late ** 2) if shot == 2 else (EDGE - min(1, q / .62) * EDGE, 0, MAN.LEG * 2 + 3.3 * q - 4.9 * q * q), (-58 + 8 * math.sin(t * .9), 10 * math.sin(t * .7), 30 + 34 * late) if shot == 2 else (-14 * s, 0, 90),
                torso=6, neck=-8, armL=(-20 - 60 * s, 95 * s + 9 * w, 0), armR=(-20 - 60 * s, -95 * s + 9 * w, 0), elbL=-20, elbR=-20, legL=(-26 * s + 9 * w, 14, 0), legR=(16 * s - 9 * w, -14, 0), kneL=40 * s, kneR=48 * s); ME.look(fr, 6 if shot == 2 else -10, 0, 1)
S = [(0, (11, -15, 9.5), (4.6, -9.6, 3.6), (1.5, 3, 1.2), (.2, 1, .9), 30), (b, (3.4, -6.3, 1.5), (2.9, -5.7, 1.7), (-.5, 0, .75), (-.4, 0, .7), 38), (c, (.2, -.6, 3.4), (.05, -.4, 1.7), (0, .15, -20), (0, 0, -20), 26)]; shots(S, T)
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3; sun.angle = rad(2.5); sun.color = (1, .93, .82); so = bpy.data.objects.new('sun', sun); bl.col.objects.link(so); so.rotation_euler = Vector((-9, -10, 15)).to_track_quat('Z', 'Y').to_euler()
lathe('end', [(1e-4, -z), (H + .1, -z), (H + .1, -z - 1), (1e-4, -z - 1)], M('end', '#000000')); finish(D + '/build/scene.blend', [((0, 0, -.6), (0, 0, -30), 1.2, 160, (1, .97, .92))], dict(shots=[s[0] for s in S], sound=[['wind', c, T, .16], ['psh', jump + .3, .12]]), D, sky=hexa('#8ecbf0'), exposure=-.3); l = bpy.data.objects['L0']; l.data.spread = rad(40)
bpy.context.scene.view_settings.view_transform = 'Standard'; bpy.context.scene.view_settings.look = 'None'; bpy.ops.wm.save_as_mainfile(filepath=D + '/build/scene.blend')
