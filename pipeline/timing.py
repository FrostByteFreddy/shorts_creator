"""python3 pipeline/timing.py VIDEO   timing of a video without a voice -> audio/timing.json. A line is [text, pause] (time from the number of words) or [text, pause, seconds]"""
import sys, json, os
D = sys.argv[1]; S = json.load(open(f'{D}/script.json')); t = .25; T = []; os.makedirs(f'{D}/audio', exist_ok=True)
for l in S['lines']: d = float(l[2]) if len(l) > 2 else max(1.2, len(l[0].split()) / 2.6); T.append(dict(text=l[0], start=round(t, 3), end=round(t + d, 3))); t += d + float(l[1])
json.dump(dict(total=round(t, 3), lines=T), open(f'{D}/audio/timing.json', 'w'), indent=1); print('CHECK timing', len(T), 'lines', round(t, 1), 's')
