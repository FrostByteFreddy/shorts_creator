"""kit/cuts.py   the shot list of the script for a scene.py: from cuts import cuts; C = cuts(D); C['ticket'].start, C['ticket'].end   (seconds). three.js scenes get the same as `cut`"""
import json, os
from types import SimpleNamespace
def cuts(D):
    with open(os.path.join(D, 'audio/shots.json'), encoding='utf-8') as f: return {s['name']: SimpleNamespace(**s) for s in json.load(f)}
