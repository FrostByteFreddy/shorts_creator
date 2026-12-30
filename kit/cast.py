"""kit/cast.py   characters, objects and rooms that several videos share. In a scene script, after bl.start():
from cast import use; MAN = use('stickman'); ME = MAN.make('me')
The studio says where each one lies (REEL_CAST), so a finished video keeps the version it was approved with."""
import json, os, types
def use(id):
    where = json.loads(os.environ.get('REEL_CAST') or '{}').get(id)
    if not where: raise SystemExit(f"cast: {id} is not known here. Write use('{id}') with the name in quotes and render through ./studio")
    d = json.load(open(f'{where}/reel.json', encoding='utf-8')); own = d.get('values') or {}; m = types.ModuleType(f'cast_{id}'); m.__file__ = f'{where}/build.py'
    m.V = {c['id']: own.get(c['id'], c['default']) for c in d.get('controls') or []}          # build.py reads its controls from V
    exec(compile(open(m.__file__, encoding='utf-8').read(), m.__file__, 'exec'), m.__dict__); print(f'CAST {id}', json.dumps(m.V)); return m
