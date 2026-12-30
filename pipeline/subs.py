"""tools/whisper/bin/python pipeline/subs.py VIDEO   word-by-word captions (Whisper timing, known text, Anton)"""
import sys, os, json, re, whisper
from difflib import SequenceMatcher
from PIL import ImageFont
D = sys.argv[1]; A = f'{D}/audio'; FONT = 'fonts/Anton-Regular.ttf'; RW, RH = map(int, os.environ.get('REEL_SIZE', '1080x1920').split('x')); WIDE = RW > RH; SIZE = 104 if WIDE else 150          # wide pictures: smaller and lower, faces are in the middle
PX, PY = round(1080 * max(1, RW / RH)), round(1080 * max(1, RH / RW)); Y = round(PY * (.9 if WIDE else .75)); MAXW = PX * 5 // 6; HOLD = .6
KEY = set(json.load(open(f'{D}/script.json'))['key_words'])
T = json.load(open(f'{A}/timing.json')); script = ' '.join(l['text'] for l in T['lines']).split(); n = lambda w: re.sub(r'[^a-z0-9]', '', w.lower())
r = whisper.load_model('small', device='cpu').transcribe(f'{A}/voice.wav', word_timestamps=True, language='en', fp16=False); heard = [w for s in r['segments'] for w in s['words']]; out = []; bad = 0
for op, i1, i2, j1, j2 in SequenceMatcher(None, [n(w['word']) for w in heard], [n(w) for w in script], autojunk=False).get_opcodes():
    if op == 'equal': out += [[script[j1 + k], heard[i1 + k]['start'], heard[i1 + k]['end']] for k in range(i2 - i1)]
    elif j2 > j1:
        bad += j2 - j1; a = heard[i1]['start'] if i2 > i1 else out[-1][2]; b = heard[i2 - 1]['end'] if i2 > i1 else max(a + .1, heard[i1]['start'] if i1 < len(heard) else a + .3); s = (b - a) / (j2 - j1); out += [[script[j1 + k], a + k * s, a + (k + 1) * s] for k in range(j2 - j1)]
clean = lambda w: re.sub(r'^\W+|\W+$', '', w); W = [[clean(w), float(a), float(b)] for w, a, b in out]
for a, b in zip(W, W[1:]): a[2] = b[1] if b[1] - a[2] <= HOLD else a[2] + .25
i = 0
for l in T['lines']:                                                         # no word before its line, or it stands in the shot before
    if i < len(W) and l['text'].split() and len(W) == len(script): W[i][1] = max(W[i][1], l['start']); W[i][2] = max(W[i][2], W[i][1] + .08); i and W[i - 1].__setitem__(2, min(W[i - 1][2], W[i][1]))
    i += len(l['text'].split())
W[-1][2] += .5; tm = lambda t: f'{int(t // 3600)}:{int(t // 60 % 60):02d}:{t % 60:05.2f}'; f = ImageFont.truetype(FONT, SIZE); L = []
for w, a, b in W:
    k = min(100, int(100 * MAXW / f.getlength(w.upper()))); hi = w.lower() in KEY; z = round(k * (1.12 if hi else 1)); c = '&H0014FF39' if False else ('&H0033E0FF' if hi else '&H00FFFFFF')
    if b > a: L.append(rf'Dialogue: 0,{tm(a)},{tm(b)},C,,0,0,0,,{{\an5\pos({PX // 2},{Y})\fscx{z * 7 // 10}\fscy{z * 7 // 10}\t(0,90,\fscx{z * 11 // 10}\fscy{z * 11 // 10})\t(90,160,\fscx{z}\fscy{z})\c{c}&}}{w.upper()}')
open(f'{A}/subs.ass', 'w').write(f'''[Script Info]
ScriptType: v4.00+
PlayResX: {PX}
PlayResY: {PY}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Anton,{SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,2,0,1,8,4,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
''' + '\n'.join(L) + '\n'); print('SUBS', len(W), 'words, not heard as written:', bad, 'last', W[-1])
for l in T['lines']: q = min(W, key=lambda w: abs(w[1] - l['start'])); print(round(q[1] - l['start'], 2), q[0], end=' | ')
