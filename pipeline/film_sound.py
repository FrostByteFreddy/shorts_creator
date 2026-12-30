"""python3 pipeline/film_sound.py FILM      sounds and cuts of all scenes at their times in the film -> FILM/audio/events.json, for pipeline/mix.py"""
import sys, json, os
D = sys.argv[1]; T = json.load(open(f'{D}/audio/timing.json')); shots = []; sound = []
SPANS = [k for k, v in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/sounds.json')).items() if v[2:]]      # those have a beginning and an end, the others only a beginning
for s in T['scenes']:
    E = json.load(open(f'{D}/scenes/{s["id"]}/audio/events.json')); t = s['start']; shots += [round(t + x, 3) for x in E['shots']]
    for k, a, *more in E['sound']: sound.append([k, round(a + t, 3), *([round(more[0] + t, 3), *more[1:]] if k in SPANS else more)])
json.dump(dict(shots=shots, sound=sound), open(f'{D}/audio/events.json', 'w'), indent=1); print(f'CHECK sound {len(sound)} sounds, {len(shots)} shots')
