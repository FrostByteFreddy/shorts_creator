"""The bedroom. Metres, Z up, bed along Y with the head at the back wall (y 1.35), window on the left (x -2.3), switch right of the bed. V = the controls in reel.json"""
from bl import *
rad = math.radians; BED = .6; SX, SZ = .98, 1.62                           # top of the mattress; the light switch
NIGHT = V['time'] == 'night'
# sky colour and strength outside, light through the window (watt, colour), light from the front (watt, colour), lamp (watt), sky in the room, exposure
OUT, GLOW, WIN, FRONT, LAMP, SKY, EXPOSURE = {'night': ((.32, .5, 1), 1.6, (95, (.55, .7, 1)), (95, (.55, .8, 1)), 30, (.012, .018, .035), .25), 'dawn': ((1, .5, .3), 1.8, (170, (1, .62, .4)), (120, (.75, .72, .9)), 24, (.04, .035, .045), .25), 'day': ((.55, .76, 1), 3.2, (330, (1, .95, .86)), (260, (.92, .96, 1)), 40, (.12, .13, .15), .2)}[V['time']]
VIEWS = [('Whole room', (2.3, -5.6, 2.7), (1.9, -5.2, 2.6), (-.5, 0, 1.2), (-.5, 0, 1.2), 30), ('Bed', (1.5, -3.6, 2.4), (1.2, -3.3, 2.2), (0, .1, .6), (0, .1, .6), 38), ('Window', (1.4, -1.6, 1.7), (1.1, -1.5, 1.7), (-2.3, -.3, 1.7), (-2.3, -.3, 1.7), 34), ('Light switch', (1.5, -.5, 1.75), (1.35, -.3, 1.7), (SX, 1.33, SZ), (SX, 1.33, SZ), 50)]


def ball(n, r, m, loc, seg=32): return lathe(n, [(max(1e-4, r * math.sin(math.pi * i / 16)), -r * math.cos(math.pi * i / 16)) for i in range(17)], m, None, loc, seg=seg)


class Room:
    """toggle = the switch, turn it round X from -24 (off) to 24 (on) degrees; hi('switch', 0..1, frame) lets it glow"""


def make():
    WALL = mat('wall', V['wall'], .9); FLOOR = mat('floor', (.07, .06, .065), .7); WOOD = mat('wood', V['wood'], .5); SHEET = mat('sheet', V['sheet'], .9); PILLOW = mat('pillow', V['pillow'], .9); FRAME = mat('frame', (.5, .53, .6)); AIR = mat('sky', OUT, .5, 0, GLOW); MOON = mat('moon', (1, .96, .84), .5, 0, 7); SW = mat('switch', (.6, .62, .66), .35, hi=True); PLATE = mat('plate', (.75, .77, .8), .4)
    box('floor', (12, 14, .2), (2, -3, -.1), FLOOR, bevel=0); box('wall_back', (12, .2, 6.4), (3.7, 1.45, 3.2), WALL, bevel=0)
    for q in (((.2, 5.2, 1.), (-2.4, -1.15, .5)), ((.2, 5.2, 3.6), (-2.4, -1.15, 4.6)), ((.2, 2.75, 1.8), (-2.4, -2.375, 1.9)), ((.2, 1.05, 1.8), (-2.4, .925, 1.9))): box('wall_left', *q, WALL, bevel=0)      # window from y -1 to .4
    box('night', (.02, 9, 9), (-6, 0, 2.4), AIR, bevel=0)
    if NIGHT: ball('moon', .34, MOON, (-5.6, -.05, 2.55))
    for a, b in (((.12, 1.5, .07), (-2.3, -.3, 1.)), ((.12, 1.5, .07), (-2.3, -.3, 2.8)), ((.12, .07, 1.8), (-2.3, -1., 1.9)), ((.12, .07, 1.8), (-2.3, .4, 1.9)), ((.06, .05, 1.8), (-2.3, -.3, 1.9)), ((.06, 1.4, .05), (-2.3, -.3, 1.9))): box('window', a, b, FRAME, bevel=.01)
    box('bed', (1.3, 2.3, .22), (0, 0, .22), WOOD, bevel=.04); box('mattress', (1.2, 2.2, .3), (0, 0, BED - .15), SHEET, bevel=.08); box('headboard', (1.35, .1, 1.05), (0, 1.2, .52), WOOD, bevel=.05); box('pillow', (.72, .42, .15), (0, .74, BED + .045), PILLOW, bevel=.07)
    for x in (-.55, .55):
        for y in (-1.05, 1.05): rod('foot', .045, 0, .15, WOOD, loc=(x, y, 0))
    box('plate', (.36, .04, .56), (SX, 1.33, SZ), PLATE, bevel=.03); r = Room(); r.toggle = empty('toggle', (SX, 1.3, SZ)); box('toggle_part', (.13, .2, .13), (0, -.09, 0), SW, r.toggle, .03); return r


def lights():
    """for finish(): through the window, from the front, warm lamp"""
    return [((-1.9, -.3, 2.1), (.4, .1, .5), 1.3, *WIN), ((2.8, -5, 4.6), (0, .4, .9), 3, *FRONT), ((3.4, .2, 3.4), (0, .2, .7), 1.6, LAMP, (1, .82, .66))]
