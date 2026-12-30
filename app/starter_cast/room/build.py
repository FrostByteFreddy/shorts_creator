"""A room. Metres, Z up, floor at 0, open to -Y where the camera is. V = the controls in reel.json"""
from bl import *
SKY, EXPOSURE = (.05, .055, .065), .2
VIEWS = [('Whole room', (.6, -7.5, 2.4), (.2, -7.1, 2.3), (0, 0, 1.2), (0, 0, 1.2), 32), ('Corner', (1.5, -3.5, 1.8), (1.2, -3.3, 1.7), (-2, 1.6, 1), (-2, 1.6, 1), 32)]


class Room: pass


def make():
    w = mat('wall', V['wall'], .9); box('floor', (12, 14, .2), (0, -3, -.1), mat('floor', V['floor'], .7), bevel=0); box('wall_back', (6, .2, 3), (0, 2.1, 1.5), w, bevel=0); box('wall_left', (.2, 6, 3), (-3.1, -.8, 1.5), w, bevel=0); return Room()


def lights(): return [((2.6, -4.5, 4.4), (0, .4, .9), 2.5, 260, (1, .95, .88)), ((-1.6, -3.5, 3.6), (0, .5, 1), 3, 90, (.7, .82, 1))]
