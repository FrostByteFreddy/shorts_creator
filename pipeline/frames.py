"""blender -b X.blend --python-exit-code 1 --python pipeline/frames.py -- OUTDIR PERCENT SAMPLES f,f,f | FIRST-LAST      test frames, resumable"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; r = sc.render; D = os.path.abspath(a[0]); os.makedirs(D, exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../kit'); from cycles_gpu import use_gpu; use_gpu()
r.resolution_percentage = int(a[1]); sc.cycles.samples = int(a[2]); r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93; mk = sorted(((m.frame, m.camera) for m in sc.timeline_markers), key=lambda m: m[0]); F = range(int(a[3].split('-')[0]), int(a[3].split('-')[1]) + 1) if '-' in a[3] else [int(x) for x in a[3].split(',')]
for f in F:
    q = f'{D}/{f:04d}.jpg'
    if os.path.exists(q) and os.path.getsize(q): continue
    t = time.time(); sc.frame_set(f); cam = [k for n, k in mk if n <= f][-1]
    if sc.camera != cam: sc.camera = cam
    r.filepath = D + '/.part.jpg'; bpy.ops.render.render(write_still=True); os.replace(D + '/.part.jpg', q); print('SHOT', f, round(time.time() - t, 1), flush=True)
