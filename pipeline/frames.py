"""blender -b X.blend --python-exit-code 1 --python pipeline/frames.py -- OUTDIR PERCENT SAMPLES f,f,f | FIRST-LAST      test frames, resumable
REEL_SIZE=1080x1920 sets the full size, REEL_FAST=1 the quick EEVEE look, REEL_FORMAT=png lossless files, SAMPLES 0 keeps the value of the scene"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; r = sc.render; D = os.path.abspath(a[0]); os.makedirs(D, exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../kit'); from cycles_gpu import use_gpu; use_gpu()
E = os.environ; X = E.get('REEL_FORMAT', 'jpg')
if E.get('REEL_SIZE'): r.resolution_x, r.resolution_y = map(int, E['REEL_SIZE'].split('x'))
if E.get('REEL_FAST'):
    r.engine = 'BLENDER_EEVEE'; r.use_motion_blur = False
    for k, v in (('taa_render_samples', 12), ('use_raytracing', False), ('shadow_ray_count', 1), ('shadow_step_count', 4)):
        if hasattr(sc.eevee, k): setattr(sc.eevee, k, v)
r.use_file_extension = False; r.resolution_percentage = int(a[1]); sc.cycles.samples = int(a[2]) or sc.cycles.samples; r.image_settings.file_format = 'PNG' if X == 'png' else 'JPEG'; r.image_settings.quality = 93; mk = sorted(((m.frame, m.camera) for m in sc.timeline_markers), key=lambda m: m[0]); F = range(int(a[3].split('-')[0]), int(a[3].split('-')[1]) + 1) if '-' in a[3] else [int(x) for x in a[3].split(',')]
for f in F:
    q = f'{D}/{f:04d}.{X}'
    if os.path.exists(q) and os.path.getsize(q): continue
    t = time.time(); sc.frame_set(f); cam = ([k for n, k in mk if n <= f and k] or [sc.camera])[-1]
    if sc.camera != cam: sc.camera = cam
    r.filepath = D + '/.part.' + X; bpy.ops.render.render(write_still=True); os.replace(D + '/.part.' + X, q); print('SHOT', f, round(time.time() - t, 1), flush=True)
