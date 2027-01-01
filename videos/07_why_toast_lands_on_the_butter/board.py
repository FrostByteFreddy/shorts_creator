"""Simple pictures of the storyboard, upright"""
from draw import *
WOOD, BREAD, CRUST, BUT = '#8a5a34', '#e8c48a', '#a8743c', '#ffd95e'
def toast(x, y, r=0, k=1., but=True, B=False, o=1):   # from the side, butter on top at r = 0
    return G(R(-120, -22, 240, 44, CRUST, 14), R(-112, -18, 224, 30, BREAD, 10), R(-96, -34, 192, 18, BUT, 9) if but else '', T('B', 0, -30, 70, INK, w=800) if B else '', x=x, y=y, r=r, k=k, o=o)
def top(x, y, up, k=1.):   # from above
    return G(R(-95, -95, 190, 190, CRUST, 34), R(-80, -80, 160, 160, BREAD, 26), R(-58, -58, 116, 116, BUT, 30) if up else '', x=x, y=y, k=k)
table = lambda x=0, w=560, y=760, leg=1660: R(x, y, w, 50, WOOD, 10) + R(x + w - 90, y + 50, 44, leg - y - 50, '#6b4526', 6) + R(x + 60, y + 50, 44, leg - y - 50, '#6b4526', 6)
fl = R(0, 1660, 1080, 260, '#2d3650', 0)
down = [1, 1, 0, 1, 0, 1, 1, 0, 1, 0]
PICTURES = {
 'slip': tall(fl, table(), toast(560, 715, 14), toast(690, 1040, 100, o=.45), toast(720, 1625, 180)),
 'count': tall(*[top(330 + 420 * (i % 2), 330 + 310 * (i // 2), not v) for i, v in enumerate(down)], bg='#2d3650'),
 'suspect': tall(R(0, 1300, 1080, 620, WOOD, 0), G(toast(0, 0, 0, 2.6), x=540, y=1180), D('M420 1060 q40 -130 160 -120 q110 10 120 110 z', BUT, 0, BUT)),
 'letter': tall(fl, table(), toast(520, 715, 0, but=False, B=True), toast(720, 1638, 180, but=False, o=.5), T('B', 720, 1800, 90)),
 'tip': tall(R(0, 1060, 560, 90, WOOD, 6), G(toast(0, 0, 0, 2.6), x=600, y=990, r=16), arrow(900, 1120, 830, 1290)),
 'half': tall(fl, table(0, 420), *[toast(430 + 75 * i, 715 + 21 * i * i * 2.1, 36 * i, .8, o=.35 + .13 * i) for i in range(6)], T('½', 880, 620, 190, YEL)),
 'high': tall(fl, R(180, 780, 400, 880, '#7d5a3c', 6), C(530, 1230, 20, YEL), toast(760, 300, 0), arrow(760, 400, 760, 1350), toast(760, 1625, 360)),
 'tall': tall(fl, R(330, 360, 560, 34, WOOD, 8), R(370, 394, 26, 1266, '#6b4526', 4), R(826, 394, 26, 1266, '#6b4526', 4), toast(620, 336, 0, .5), R(120, 1480, 130, 18, PALE, 4), R(120, 1340, 16, 320, PALE, 4), R(234, 1490, 16, 170, PALE, 4)),
 'plan': tall(R(0, 1300, 1080, 620, WOOD, 0), G(toast(0, 0, 180, 2.6), x=540, y=1205)),
 'works': tall(fl, table(), toast(560, 715, 194), toast(690, 1040, 280, o=.45), toast(720, 1638, 360)),
 'smear': tall(R(0, 980, 760, 940, WOOD, 0), D('M60 1090 C240 1040 500 1130 760 1060', BUT, 66), C(820, 1250, 13, BREAD)),
}
