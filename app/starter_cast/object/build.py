"""An object. Metres, stands on Z = 0, front to -Y. V = the controls in reel.json"""
from bl import *
S = V['size'] / 100; TALL = S


class Thing:
    def __init__(s, n):
        s.root = empty(n); box(n + '_part', (S, S, S), (0, 0, S / 2), mat(n, V['color'], .4), s.root, bevel=.06 * S)


def make(n, **kw): return Thing(n)
