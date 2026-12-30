"""Storyboard: (scene, first words of the line, what is seen and moves, picture)"""
from draw import *
from draw import C as O
SKY, GRASS, SOIL, HOT, SEA, SNOW = '#8fc1e3', '#6fa84f', '#7a5238', '#ff8a2b', '#2f6f9f', '#e9f1f8'
walk = dict(arms=((-30, -10), (28, 40)), legs=((-24, -30), (22, 8))); fly = dict(arms=((-100, -120), (100, 120)), legs=((-20, -40), (20, 40)))
def garden(*e): return pic(R(0, 700, 1920, 380, GRASS, 0), R(1200, 470, 420, 230, '#e8d6b8', 4), D('M1160 480 L1410 300 L1660 480Z', RED, 6, RED), f'<ellipse cx="760" cy="820" rx="190" ry="46" fill="{DARK}"/>', *e, bg=SKY)
def globe(x=960, y=540, r=430, cut=True): return O(x, y, r, SEA) + (O(x, y, r * .95, '#9a5b3a') + O(x, y, r * .55, '#e07a2c') + O(x, y, r * .2, '#ffe08a') if cut else D(f'M{x - r * .5} {y - r * .5} q{r * .4} {-r * .3} {r * .6} 0 q{r * .1} {r * .5} {-r * .3} {r * .5} q{-r * .4} 0 {-r * .3} {-r * .5}Z', GRASS, 4, GRASS))
def shaft(c='#5d4030', *e): return pic(R(0, 0, 640, 1080, c, 0), R(1280, 0, 640, 1080, c, 0), *e, bg=DARK)
def pole(*e): return pic(R(0, 720, 1920, 360, SNOW, 0), f'<ellipse cx="960" cy="850" rx="200" ry="46" fill="{DARK}"/>', *e, bg='#a9cbe6')
CARDS = [
 ('s01', 'There is a hole', 'Garden with a house, camera sinks to a round hole', garden()),
 ('s01', 'You do what anyone', 'Stickman walks up, looks in, jumps', garden(man(760, 640, 380, **fly))),
 ('s01', 'How long do you fall', 'From above: he gets small in the dark, title', pic(O(960, 540, 420, '#5d4030'), O(960, 540, 330, DARK), G(man(0, 60, 160, **fly), x=960, y=540, r=20), T('?', 1560, 640, 300, YEL))),
 ('s02', 'First, the exit', 'Globe with a pin, a red cross over China', pic(globe(cut=False), tag('China?', 1420, 330, 80, RED), P([(1250, 220), (1590, 400)], RED, 14))),
 ('s02', 'Dig down from almost', 'Line through the globe from the USA, comes out in the sea, splash', pic(globe(), arrow(700, 180, 1210, 900), T('USA', 600, 150, 80), T('Indian Ocean', 1500, 960, 70, BLU))),
 ('s02', 'But dig in Spain', 'New line, a sheep looks into the hole', pic(globe(), arrow(960, 90, 960, 990), T('Spain', 1130, 110, 80), T('New Zealand', 1210, 1010, 70, GRN))),
 ('s02', 'So our garden', 'The garden sits on top of the globe', pic(globe(y=900, r=620, cut=False), man(960, 280, 220), tag('Spain', 1240, 200))),
 ('s03', 'Nobody has ever', 'Side view of the ground, a tiny digger', pic(R(0, 300, 1920, 780, SOIL, 0), man(960, 300, 160), bg=SKY)),
 ('s03', 'The deepest hole', 'Drill tower in the snow, the pipe turns', pic(R(0, 300, 1920, 780, SOIL, 0), R(0, 270, 1920, 40, SNOW, 0), P([(860, 270), (960, 40), (1060, 270)], INK, 14), P([(960, 40), (960, 700)], PALE, 8), bg='#a9cbe6')),
 ('s03', 'It goes down twelve', 'Camera pulls back: the hole is a scratch on the globe', pic(globe(), P([(960, 110), (960, 128)], YEL, 8), T('12 km', 1130, 130, 70, YEL), T('6371 km', 1200, 560, 70), P([(960, 110), (960, 540)], INK, 4, dash='4 22'))),
 ('s03', 'Down there', 'Drill head in glowing rock that closes round it', shaft('#a8452a', P([(960, 0), (960, 620)], PALE, 40), O(960, 680, 70, PALE), T('180 °C', 1580, 560, 110, YEL))),
 ('s04', 'So let us cheat', 'A clean lined tunnel slides over the rough hole', shaft('#46536e', R(640, 0, 24, 1080, YEL, 0), R(1256, 0, 24, 1080, YEL, 0))),
 ('s04', 'After one minute', 'He falls, depth marks race past, 12 km sign', shaft('#5d4030', man(960, 640, 340, **fly), tag('12 km', 1460, 400), T('2000 km/h', 420, 600, 90))),
 ('s04', 'And you feel nothing', 'Everything calm, he floats, turns slowly, hat beside him', shaft('#46536e', man(960, 500, 340, r=70, **fly))),
 ('s05', 'Then you hit the wall', 'Bonk. He slides along the wall', shaft('#5d4030', man(1200, 640, 340, r=20, eyes='pin', **fly), tag('bonk', 1500, 330, 90, RED))),
 ('s05', 'The Earth is turning', 'Turning globe from above, long arrow outside, short one inside', pic(globe(cut=False), arrow(960, 70, 1380, 70, YEL, 16), arrow(960, 340, 1130, 340, RED, 12))),
 ('s05', 'Only one tunnel', 'Axis lights up from pole to pole', pic(globe(), P([(960, 20), (960, 1060)], YEL, 16))),
 ('s05', 'So we move', 'The house lands in the snow, he shivers', pole(R(1300, 520, 330, 200, '#e8d6b8', 4), D('M1270 530 L1465 390 L1660 530Z', RED, 6, RED), man(620, 850, 330))),
 ('s06', 'After nineteen', 'He falls into a glowing cave of light', pic(O(960, 540, 500, HOT), O(960, 540, 300, '#ffd76a'), man(960, 640, 260, **fly), bg='#7a2413')),
 ('s06', 'It is about as hot', 'Sun and core side by side, same colour', pic(O(600, 540, 300, '#ffd76a'), O(1320, 540, 300, '#ffd76a'), T('sun', 600, 960, 80), T('core', 1320, 960, 80))),
 ('s06', 'The whole planet pulls', 'Arrows from all sides, equal, he hangs still', pic(man(960, 700, 300), *[arrow(960 + 520 * math.cos(a), 540 + 440 * math.sin(a), 960 + 260 * math.cos(a), 540 + 230 * math.sin(a)) for a in [i * math.pi / 4 for i in range(8)]], bg='#7a2413')),
 ('s06', 'And you do not', 'Whoosh, straight through, speed lines', pic(*[P([(300 + i * 190, 0), (300 + i * 190, 1080)], HOT, 6 + i % 3 * 8, o=.6) for i in range(8)], man(960, 640, 300, **fly), T('10 km/s', 1500, 560, 120, YEL), bg='#7a2413')),
 ('s07', 'From here on', 'He rises feet first, numbers count down', shaft('#5d4030', man(960, 640, 340, r=180, **fly), arrow(1500, 800, 1500, 300))),
 ('s07', 'After thirty-eight', 'Pops out in the snow in front of penguins, hangs in the air', pole(man(960, 560, 330, **fly), *[O(x, 700, 44, DARK) + O(x, 716, 28, '#fff') for x in (400, 500, 1480, 1590)])),
 ('s07', 'Now grab', 'Close: hand at the edge of the ice', pole(man(960, 1000, 330, arms=((-120, -170), (120, 170))))),
 ('s07', 'Because if you miss', 'Globe, a dot swings through and back', pic(globe(), P([(960, 90), (960, 990)], INK, 8), O(960, 300, 34, YEL), T('forever', 1530, 560, 100))),
 ('s08', 'And here is', 'Globe turns, line tilts away from the middle', pic(globe(), P([(640, 260), (1340, 340)], YEL, 14))),
 ('s08', 'The tunnel does not', 'Train slides into the straight tunnel', pic(globe(), P([(640, 260), (1340, 340)], YEL, 14), R(700, 230, 150, 60, INK, 20), T('London', 480, 200, 70), T('New York', 1530, 330, 70))),
 ('s08', 'Without friction', 'Train rolls down and up again, stops exactly at the end', pic(globe(), P([(640, 260), (1340, 340)], YEL, 14), R(1180, 280, 150, 60, INK, 20), T('40 min', 960, 200, 90, YEL))),
 ('s08', 'Any two cities', 'More and more lines, all with the same clock', pic(globe(), *[P([(960 + 430 * math.cos(a), 540 + 430 * math.sin(a)), (960 + 430 * math.cos(b), 540 + 430 * math.sin(b))], YEL, 8) for a, b in ((3.6, 5.8), (4, .3), (2, 5), (3, 1), (.5, 2.4))])),
 ('s08', 'So, that hole', 'Garden again, he drags a lid over the hole and sits on it', garden(f'<ellipse cx="760" cy="812" rx="210" ry="50" fill="#9aa5ba"/>', man(760, 800, 300))),
]
