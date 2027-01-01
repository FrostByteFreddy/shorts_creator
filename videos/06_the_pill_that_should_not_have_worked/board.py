"""Storyboard: one simple picture per shot, by the name of the shot in the script"""
from draw import *
NIGHT, LAB, RED_, WHT, YEL_, BLU_, ORA = '#111a2c', '#39506b', '#d8483c', '#eef2f8', '#f2c94c', '#4f8fd0', '#f08a3c'
NINE, TWO = ['#4f8fd0', '#9cc4ea', '#2f62a5', '#9cc4ea'], ['#d8483c', '#f2a79f', '#a32c24']
def chrom(x, y, h=260, cols=('#c9d2e2',), r=0, w=40, gap=8):
    a = ''
    for s in (-1, 1):
        n = len(cols)
        for i, c in enumerate(cols): a += R(s * (w / 2 + gap / 2) - w / 2, -h / 2 + i * h / n, w, h / n + 1, c, 14 if n == 1 else 6)
    return G(a, x=x, y=y, r=r)
def cell(x, y, r=90, c=WHT, core='#c3cddd'): return C(x, y, r, c, '#ffffff', 5, .9) + C(x, y, r * .42, core)
def bench(*e): return pic(R(0, 800, 1920, 280, '#26364a', 0), *e, bg=LAB)
def coat(x, y, h=560, **k): return man(x, y, h, **k) + G(R(-46, -h * .6, 92, h * .36, '#ffffff', 14, '#c9d2e2', 4), x=x, y=y)
def switch(x=960, y=560, k=1., on=True, tail='', slot='', back=False, body='#8fa3bf', block=''):
    e = [R(-240, -200, 480, 400, body, 60), C(150, -110, 40, '#5be08a' if on else '#45536b', WHT, 8)]
    if on: e.append(C(150, -110, 74, '#5be08a', o=.25))
    e.append(R(-70, -205, 140, 150, NIGHT, 14) if not back else C(-10, 40, 74, NIGHT, YEL_, 8))
    if slot: e.append(slot)
    if tail: e.append(tail)
    if block: e.append(R(-240, 196, 480, 110, BLU_, 30))
    return G(*e, x=x, y=y, k=k)
PILL = lambda x, y, k=1.: G(R(-70, -40, 140, 80, ORA, 40), P([(0, -38), (0, 38)], '#c9682a', 5), x=x, y=y, k=k)
KEY = D('M-52 -70 H52 V10 H26 V46 H-30 V10 H-52Z', '#ffffff', 6, '#ffffff')
TAP = lambda: G(R(-60, 0, 420, 60, '#b9c6d8', 20), R(-60, 0, 64, 170, '#b9c6d8', 20), R(190, -90, 30, 100, '#b9c6d8', 8), R(140, -110, 130, 34, RED_, 14), x=900, y=230)
def grid(f): return [f(i, 330 + (i % 9) * 158, 190 + (i // 9) * 150) for i in range(54)]
mini = lambda x, y, c: C(x, y - 34, 17, c) + P([(x, y - 14), (x, y + 26)], c, 12) + P([(x - 22, y + 8), (x, y - 8), (x + 22, y + 8)], c, 8) + P([(x - 14, y + 58), (x, y + 26), (x + 14, y + 58)], c, 8)
PICTURES = {
 'scope': pic(C(960, 540, 500, '#dfe6ee'), *[chrom(960 + 330 * math.cos(i * .9 + .3), 540 + 300 * math.sin(i * .9 + .3), 190, ('#7a869b',), i * 47) for i in range(7)], chrom(960, 540, 66, ('#7a869b',), 10), bg='#05070c'),
 'lab': bench(coat(760, 960, 620, lean=14, arms=((40, 70), (40, 70)), look=1), coat(1380, 960, 600, arms=((-14, -8), (40, 120)), look=-1), R(900, 560, 50, 240, DARK, 10), R(860, 780, 200, 30, DARK, 8), P([(925, 560), (880, 450)], DARK, 50)),
 'pairs': pic(*[chrom(300 + i * 230 + s * 48, 560, 380 - i * 42, ('#c9d2e2',), 0, 26, 6) for i in range(6) for s in (-1, 1) if not (i == 5 and s == 1)], chrom(1498, 600, 70, (RED_,), 0, 26, 6), P([(1498, 380), (1498, 520)], YEL_, 10), bg=NIGHT),
 'wool': pic(C(960, 540, 380, '#9fc0dd', '#fff', 10, .3), *[D(f'M{760 + i * 31} {420 + i * 53 % 240} C{700 + i * 67 % 500} {300 + i * 41 % 200} {1200 - i * 43 % 400} {800 - i * 59 % 300} {1160 - i * 29} {480 + i * 47 % 260}', '#dfe6f2', 16) for i in range(13)], bg=NIGHT),
 'tap': pic(TAP(), C(874, 520, 20, '#8fd0ff'), C(874, 640, 20, '#8fd0ff'), R(660, 820, 430, 26, '#cfe6ff', 6, o=.8), bg=LAB),
 'swell': pic(C(960, 540, 480, '#9fc0dd', '#fff', 10, .25), *[chrom(960 + 330 * math.cos(i * .785), 540 + 330 * math.sin(i * .785), 170, ('#dfe6f2',), i * 40) for i in range(8)], chrom(960, 540, 60, ('#dfe6f2',)), bg=NIGHT),
 'small': pic(chrom(760, 560, 460, ('#c9d2e2',), 0, 60), chrom(1180, 700, 130, (RED_,), 0, 60), bg='#05070c'),
 'lost': pic(chrom(860, 480, 260, ('#c9d2e2',), 0, 70), chrom(1040, 860, 220, ('#c9d2e2',), 28, 70, 8), arrow(1120, 900, 1330, 980, INK), bg='#05070c'),
 'dining': pic(R(0, 820, 1920, 260, '#3b2a22', 0), P([(960, 0), (960, 180)], DARK, 10), D('M820 260 L880 170 H1040 L1100 260Z', YEL_, 6, YEL_), man(960, 1000, 560, arms=((-50, -20), (50, 20)), look=0), R(430, 720, 1060, 46, '#8a5f3c', 10), *[R(520 + i * 150, 690, 90, 34, '#ffffff', 4) for i in range(6)], bg='#2b2130'),
 'stripes': pic(*[chrom(420 + i * 360, 540, 480, c, 0, 62) for i, c in enumerate([NINE, TWO + TWO[:1], ['#57b88a', '#b9e3cf', '#2f8a5f'], ('#c9d2e2',)])], bg='#8a5f3c'),
 'compare': pic(chrom(680, 540, 680, NINE + TWO[1:], 0, 66), chrom(1240, 700, 150, TWO[:1], 0, 66), T('9', 680, 990, 80), T('22', 1240, 990, 80), bg=NIGHT),
 'swap': pic(chrom(620, 420, 420, NINE, 0, 66), chrom(1300, 420, 200, TWO[:1], 0, 66), chrom(620, 860, 200, TWO[1:], 0, 66), chrom(1300, 800, 90, NINE[:1], 0, 66), arrow(1180, 720, 800, 860, RED_), arrow(740, 720, 1180, 800, BLU_), bg=NIGHT),
 'gene': pic(R(260, 440, 700, 200, BLU_, 30), R(960, 440, 700, 200, RED_, 30), D('M960 430 L930 490 L985 540 L935 600 L960 650', '#fff', 14), bg=NIGHT),
 'divide': pic(cell(700, 540, 230), cell(1220, 540, 230), switch(700, 540, .3), switch(1220, 540, .3), bg=NIGHT),
 'brake': pic(switch(on=False, back=True, tail=D('M-230 150 C-420 260 -420 -60 -10 40', YEL_, 54) + C(-10, 40, 40, YEL_)), bg=NIGHT),
 'cut': pic(switch(back=True, block=1), D('M420 760 C340 860 420 980 560 960', YEL_, 54), P([(640, 690), (720, 780)], '#fff', 12), bg=NIGHT),
 'flood': pic(*[cell(140 + (i % 8) * 235 + (i // 8 % 2) * 110, 130 + (i // 8) * 205, 104, RED_, '#8d241d') for i in range(40)], bg=NIGHT),
 'mouse': pic(f'<ellipse cx="960" cy="700" rx="280" ry="150" fill="{WHT}"/>', C(1210, 620, 110, WHT), C(1160, 510, 60, '#f0c9c9'), C(1250, 600, 12, DARK), P([(690, 740), (500, 790), (380, 700)], '#f0c9c9', 16), C(930, 690, 40, RED_), C(930, 690, 76, RED_, o=.3), bg='#05070c'),
 'slot': pic(switch(560, 600, 1.05, slot=C(0, -120, 48, YEL_)), switch(1360, 600, 1.05, on=False, slot=G(KEY, y=-120)), C(1490, 230, 48, YEL_), bg=NIGHT),
 'basel': bench(coat(560, 960, 580, arms=((-14, -8), (60, 110)), look=1), *[D(f'M{820 + i * 120} 800 L{850 + i * 120} 640 H{880 + i * 120} L{910 + i * 120} 800Z', '#9fd6c8', 6, '#9fd6c8') for i in range(2)], *[man(1280 + i * 180, 960, 540, arms=((-50, 70), (50, -70)), look=-1, eyes='closed') for i in range(3)]),
 'field': pic(*[switch(200 + (i % 7) * 255, 170 + (i // 7) * 190, .34, on=i < 20) for i in range(35)], bg=NIGHT),
 'dark': pic(G(man(0, 0, 560, eyes='closed', r=82), x=700, y=880), R(0, 900, 1920, 180, '#1b2536', 0), bg='#0a0f1a'),
 'tinker': pic(*[G(D(d, '#fff', 6, '#fff'), x=340 + i * 400, y=420, k=1.7) for i, d in enumerate(['M-60 -60 H60 V60 H-60Z', 'M-60 -60 H60 V10 H0 V60 H-60Z', 'M-30 -60 H50 V0 H30 V60 H-60 V20Z'])], G(KEY, x=1540, y=420, k=1.7), R(1400, 600, 280, 260, '#8fa3bf', 20), bg=NIGHT),
 'differ': pic(*[switch(380 + i * 580, 600, .9, on=False, slot=s) for i, s in enumerate([R(-70, -205, 140, 70, '#8fa3bf', 0), G(KEY, y=-120), R(20, -205, 50, 150, '#8fa3bf', 0)])], bg=NIGHT),
 'doctor': pic(R(0, 840, 1920, 240, '#3a4b60', 0), coat(760, 980, 620, arms=((-14, -8), (70, 90)), look=1), R(1120, 700, 560, 60, WHT, 16), R(1140, 760, 30, 180, '#8fa3bf', 4), R(1630, 760, 30, 180, '#8fa3bf', 4), man(1310, 940, 520, arms=((-60, -90), (20, 10)), look=-1), PILL(1060, 620, .4), bg=LAB),
 'people': pic(*grid(lambda i, x, y: mini(x, y, RED_)), bg=NIGHT),
 'green': pic(*grid(lambda i, x, y: mini(x, y, RED_ if i == 40 else WHT)), bg=NIGHT),
 'alone': pic(*[cell(330 + i % 4 * 420, 300 + i // 4 * 480, 150) for i in range(8) if i != 5], cell(750, 780, 70, RED_, '#8d241d'), bg=NIGHT),
 'walk': pic(R(0, 820, 1920, 260, '#6f9a56', 0), C(1500, 560, 120, '#ffd98a'), G(R(-16, -160, 32, 160, '#6b4732'), C(0, -230, 110, '#47823c'), x=420, y=860), man(960, 960, 480, arms=((-40, -20), (40, 60)), legs=((-26, -34), (26, 16))), bg='#f0b27a'),
 'back': pic(*[cell(330 + i % 4 * 420, 300 + i // 4 * 480, 150) for i in range(8) if i != 5], cell(750, 780, 150, '#9a2344', '#571026'), bg=NIGHT),
 'bump': pic(R(300, 500, 1320, 580, '#8fa3bf', 40), R(760, 500, 400, 380, NIGHT, 10), R(1060, 700, 110, 180, '#9a2344', 14), G(KEY, x=950, y=330, k=2.6, r=14), bg=NIGHT),
 'same': pic(switch(960, 700, 1.5, slot=R(20, -140, 50, 90, '#9a2344', 6)), *[G(R(-50, -50, 100, 100, c, r), x=520 + i * 440, y=180, r=12) for i, (c, r) in enumerate([(ORA, 10), (BLU_, 50), ('#57b88a', 26)])], bg=NIGHT),
 'around': pic(switch(960, 560, 1.7, back=True), D('M420 900 C700 1040 1200 1040 1480 900', INK, 8), bg=NIGHT),
 'ghost': pic(switch(960, 560, 1.7, back=True, tail=G(D('M-230 150 C-420 260 -420 -60 -10 40', YEL_, 54), C(-10, 40, 40, YEL_), o=.4)), bg=NIGHT),
 'tuck': pic(switch(960, 560, 1.7, on=False, back=True, tail=C(-10, 40, 56, YEL_)), bg=NIGHT),
 'many': pic(*[G(switch(0, 0, .42, on=i % 3 != 0, body=['#8fa3bf', '#b08a7a', '#7fa08f', '#a58fb5'][i % 4]), x=230 + (i % 5) * 365, y=190 + (i // 5) * 340, r=(i * 37) % 50 - 25) for i in range(15)], bg=NIGHT),
 'tap2': pic(TAP(), P([(874, 410), (874, 800)], '#8fd0ff', 30), D('M760 640 L785 930 H965 L990 640', '#cfe6ff', 10, 'none'), D('M774 790 L785 926 H965 L976 790Z', '#8fd0ff', 0, '#8fd0ff', .7), bg='#e9dcc8'),
 'pill': pic(R(0, 640, 1920, 440, '#b98a5c', 0), PILL(900, 660, 1.8), P([(1900, 420), (1240, 600)], WHT, 90), P([(1240, 600), (1090, 650)], WHT, 40), bg='#e9dcc8'),
 'drink': pic(man(760, 960, 560, arms=((-20, 60), (70, 150)), look=1), R(560, 720, 1000, 44, '#b98a5c', 10), R(1180, 610, 70, 110, '#8fd0ff', 8, WHT, 6), R(600, 690, 260, 30, '#ffffff', 4), R(0, 1000, 1920, 80, '#a98f74', 0), bg='#e9dcc8'),
}
# things instead of people (round 6), and the second and third picture of the fast cuts
GLASS = lambda x, y, k=1., full=.8: G(D('M-60 -170 L-48 0 H48 L60 -170', WHT, 8), D(f'M{-48 - 12 * full} {-165 * full} L-44 -6 H44 L{48 + 12 * full} {-165 * full}Z', '#8fd0ff', 0, '#8fd0ff', .7), x=x, y=y, k=k)
MUG = lambda x, y: G(R(-50, -110, 100, 110, '#3f6a78', 10), D('M50 -85 H85 V-35 H50', '#3f6a78', 16), P([(-10, -140), (8, -175), (-8, -210)], '#dfe6f2', 8, o=.5), x=x, y=y)
JAR = lambda x, y: G(R(-70, -210, 140, 210, '#b5601c', 20), R(-60, -250, 120, 50, WHT, 8), R(-70, -150, 140, 90, '#f4f1e6', 0), T('STI571', 0, -92, 34, DARK, w=700), x=x, y=y)
CUT = lambda n, x, y, h, cols: R(x - 90, y - 230, 180, 440, '#fbfaf4', 4) + chrom(x, y - 40, h, cols, 0, 40) + T(n, x, y + 190, 60, RED_, w=700)
tree = lambda x, c: G(R(-16, -160, 32, 160, '#6b4732'), C(0, -230, 110, c), x=x, y=860)
def zoom(name, k, x, y):
    """The same picture, k times as close, looking at x, y"""
    a = PICTURES[name]; i, j = a.index('/>') + 2, a.rindex('</svg>'); return a[:i] + G(a[i:j], x=960 - k * x, y=540 - k * y, k=k) + a[j:]
BARS = ['#8b8b90', '#202126', '#b9b9bc', '#202126', '#8b8b90']
PICTURES.update({
 'lab': pic(R(0, 800, 1920, 280, '#5b3b26', 0), R(1200, 200, 260, 420, '#aeb8c0', 50), C(1330, 190, 12, YEL_), P([(480, 800), (480, 500), (380, 440)], YEL_, 14), D('M280 470 L340 390 H430 L470 470Z', GRN, 4, GRN), R(820, 760, 260, 40, DARK, 8), P([(1040, 760), (1060, 520), (960, 420)], DARK, 34), R(840, 640, 220, 20, DARK, 4), R(915, 330, 56, 270, '#c2954c', 8), C(940, 636, 14, '#fff3d8'), MUG(1560, 800), T('Philadelphia, 1960', 240, 1000, 48), bg='#1a2436'),
 'dining': pic(R(0, 300, 1920, 780, '#6b4128', 0), R(300, 340, 1320, 420, '#efe7d3', 4), *[chrom(400 + (i % 11) * 112, 440 + (i // 11) * 190, 90 - i, ('#5a5344',), 0, 14, 4) for i in range(22)], CUT('9', 840, 800, 250, BARS), CUT('22', 1060, 800, 110, BARS[:3]), T('Chicago, 1972', 220, 1020, 48), bg='#2b2130'),
 'mouse': pic(*[G(f'<ellipse cx="0" cy="0" rx="210" ry="110" fill="none" stroke="{WHT}" stroke-width="6"/>', C(230, -40, 70, 'none', WHT), C(200, -120, 34, 'none', WHT), P([(-200, 20), (-330, 70), (-400, 20)], WHT, 6), P([(-150, -30), (0, -60), (150, -30)], RED_ if s else WHT, 14), P([(-130, -20), (-110, 110)], RED_ if s else WHT, 14), P([(110, -20), (120, 110)], RED_ if s else WHT, 14), x=480 + 960 * s, y=620) for s in (0, 1)], T('without the gene', 480, 360, 48), T('with the gene', 1440, 360, 48, RED_), bg='#05070c'),
 'basel': pic(R(200, 120, 1520, 420, '#4c7f9f', 0), R(480, 700, 960, 340, '#26364a', 20), *[C(540 + (i % 12) * 76, 750 + (i // 12) * 62, 24, GRN if i == 30 else RED_) for i in range(60)], *[D('M-60 0 L-30 -52 H30 L60 0 L30 52 H-30Z M60 0 H130', WHT, 8).replace('<path', f'<path transform="translate({620 + i * 340} 330)"') for i in range(3)], *[P([(520 + i * 340, 250), (760 + i * 340, 410)], RED_, 14) + P([(760 + i * 340, 250), (520 + i * 340, 410)], RED_, 14) for i in range(2)], T('Basel, 1990s', 220, 1020, 48), bg=NIGHT),
 'doctor': pic(R(160, 80, 1600, 600, '#dfe8ea', 0), *[R(180 + i * 160, 300 + (i * 97) % 180, 120, 380 - (i * 97) % 180, '#8ea3b4', 0) for i in range(10)], R(0, 760, 1920, 320, '#8a6a4c', 0), JAR(660, 860), D('M1010 780 L1030 870 H1120 L1140 780Z', WHT, 4, WHT), GLASS(1360, 860), PILL(890, 890, .4), T('1998', 160, 1020, 48), bg='#4a5a62'),
 'walk': pic(R(0, 820, 1920, 260, '#6f9a56', 0), D('M900 820 H1020 L1260 1080 H660Z', '#b98f66', 0, '#b98f66'), C(960, 560, 120, '#ffd98a'), *[tree(x, c) for x, c in ((260, '#47823c'), (620, '#c9762e'), (1300, '#eef2f8'), (1660, '#47823c'))], bg='#f0b27a'),
 'pill': pic(R(0, 560, 1920, 520, '#b98a5c', 0), PILL(700, 800, 1.6), GLASS(1260, 800, 2.2), bg='#e9dcc8'),
 'drink': pic(R(300, 80, 1320, 420, '#fff3cf', 0), D('M300 500 V400 Q600 300 960 400 T1620 380 V500Z', '#8ba36c', 0, '#8ba36c'), R(0, 700, 1920, 380, '#b98a5c', 0), MUG(620, 860), GLASS(1260, 860, 1.3, .35), R(700, 930, 420, 70, '#ffffff', 4), bg='#e9dcc8')})
PICTURES['swap_3'] = PICTURES['swap']; PICTURES['swap'] = pic(chrom(620, 560, 620, NINE, 0, 66), chrom(1300, 400, 300, TWO, 0, 66), bg=NIGHT)
PICTURES['swap_2'] = pic(chrom(960, 250, 700, NINE, 0, 150), chrom(960, 860, 200, NINE[:1], 0, 150), *[C(960 + 260 * math.cos(i), 680 + 60 * math.sin(i * 2), 9, WHT) for i in range(14)], bg=NIGHT)
PICTURES.update({'tap_2': zoom('tap', 2.2, 874, 760), 'flood_2': zoom('flood', 2.2, 960, 540), 'flood_3': PICTURES['flood'], 'field_2': pic(switch(on=False, k=1.5), bg=NIGHT), 'field_3': zoom('field', .8, 960, 540), 'tinker_2': zoom('tinker', 1.5, 960, 480), 'tinker_3': zoom('tinker', 2.2, 960, 480), 'green_2': zoom('green', 3.2, 1120, 800), 'green_3': PICTURES['green'], 'same_2': zoom('same', 1.5, 960, 480), 'same_3': zoom('same', 1.25, 960, 540)})

# the narrator and the blood tubes (round 7)
DROP = lambda x, y, k=1.: G(D('M0 -190 C20 -110 90 -60 90 10 A90 90 0 0 1 -90 10 C-90 -60 -20 -110 0 -190Z', WHT, 5, '#2f9fe0'), *[C(a * 32, -10, 24, WHT) + C(a * 32 + 5, -8, 12, DARK) for a in (-1, 1)], C(0, 48, 13, DARK), x=x, y=y, k=k)
def add(name, *e): PICTURES[name] = PICTURES[name].replace('</svg>', ''.join(e) + '</svg>')
def TUBE(x, y, sick, k=1.): a, b = (34, 32) if sick else (52, 4); return G(R(-20, -60, 40, 124 - a - b, '#e0b040', 0), R(-20, 64 - a - b, 40, b, '#f2e6d4', 0), R(-20, 64 - a, 40, a, '#8e0f1c', 8), R(-24, -84, 48, 26, '#6a4fa0', 5), x=x, y=y, k=k)
PICTURES['people'] = pic(*grid(lambda i, x, y: TUBE(x, y, True)), bg=NIGHT); PICTURES['green'] = PICTURES['green_3'] = pic(*grid(lambda i, x, y: TUBE(x, y, i == 40)), T('53 of 54', 960, 84, 70), bg=NIGHT); PICTURES['green_2'] = zoom('green', 3.2, 962, 790)
PICTURES['dark'] = pic(*[C(960 + sx * (26 + 26 * math.sin(i * 2.4)), y, 7, '#8fd8ff', o=.8) for i in range(34) for sx, y in ((1, 260 + i * 17), (-1, 265 + i * 17), (4.2 - i * .03, 380 + i * 11), (-4.2 + i * .03, 385 + i * 11))], *[C(960 + 62 * math.cos(i * .63), 200 + 74 * math.sin(i * .63), 7, '#8fd8ff') for i in range(10)], C(972, 440, 34, RED_, o=.8), P([(0, 900), (500, 900), (560, 760), (610, 960), (660, 900), (1920, 900)], GRN, 9), bg='#03070f')
for n, x, y in (): add(n, DROP(x, y, .8))      # the drop is switched off, see NARRATOR in parts.js
HAND = lambda x, y, r=0: G(R(-60, 90, 120, 260, '#8c3f58', 20), R(-50, 0, 100, 130, '#c98a68', 40), R(-40, -80, 26, 120, '#c98a68', 13), x=x, y=y, r=r)
add('dining', HAND(820, 960, 8), HAND(1120, 960, -8)); add('pill', G(HAND(0, 0), x=480, y=560, r=110))
