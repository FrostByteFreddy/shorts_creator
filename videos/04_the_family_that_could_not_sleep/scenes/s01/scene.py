"""Starter scene, replace it with your own. Shows what a scene script needs: parts, movement, shots, light"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../../../../kit'); from bl import *
TM = start(D); T = TM['total']
box('floor', (40, 40, .2), (0, 0, -.1), mat('floor', (.05, .06, .07), .9), bevel=0)
part = box('part', (1.6, 1.6, 1.6), (0, 0, 1), mat('part', (.75, .3, .05), .35), bevel=.12)
for f in range(1, round(T * FPS) + 1): part.rotation_euler.z = f / FPS * .5; K(part, 'rotation_euler', f)
S = [(0, (6, -7, 3.4), (5, -7.6, 3), (0, 0, 1), (0, 0, 1), 40)] + ([(T / 2, (-5, -5, 1.6), (-4, -5.6, 1.9), (0, 0, 1), (0, 0, 1.1), 50)] if T > 3 else [])
shots(S, T)
finish(D + '/build/scene.blend', [((4, -5, 7), (0, 0, 1), 4, 900, (1, .95, .9)), ((-6, -2, 4), (0, 0, 1), 3, 300, (.6, .75, 1))], dict(shots=[s[0] for s in S], sound=[]), D)
