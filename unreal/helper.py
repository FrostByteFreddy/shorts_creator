"""small jobs for unreal/render.sh:   helper.py sum FILE.. TEXT   |   helper.py missing SCENE.json OUTDIR PERCENT FRAMES"""
import sys, os, json, hashlib
if sys.argv[1] == 'sum':
    h = hashlib.sha256(sys.argv[-1].encode())
    for f in sys.argv[2:-1]:
        with open(f, 'rb') as x:
            for c in iter(lambda: x.read(1 << 20), b''): h.update(c)
    print(h.hexdigest()[:16])
else:
    js, o, pc, fs = sys.argv[2:]; d = json.load(open(js)); F = range(int(fs.split('-')[0]), int(fs.split('-')[1]) + 1) if '-' in fs else sorted({int(x) for x in fs.split(',')}); R = []
    M = [f for f in F if d['first'] <= f <= d['last'] and not (os.path.exists(f'{o}/{f:04d}.jpg') and os.path.getsize(f'{o}/{f:04d}.jpg'))]
    for f in M:
        if R and R[-1][1] == f - 1: R[-1][1] = f
        else: R.append([f, f])
    print(len(M), ','.join(f'{a}-{b}' for a, b in R) or '-', 'x'.join(str(int(x * int(pc) / 100) // 2 * 2) for x in (map(int, os.environ['REEL_SIZE'].split('x')) if os.environ.get('REEL_SIZE') else d['size'])))
