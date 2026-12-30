"""blender -b X.blend --python-exit-code 1 --python pipeline/frames.py -- OUTDIR PERCENT SAMPLES f,f,f | FIRST-LAST      test frames, resumable
REEL_SIZE=1080x1920 sets the full size, REEL_FAST=lit the quick EEVEE look, REEL_FAST=solid plain colours without light, REEL_FORMAT=png lossless files, SAMPLES 0 keeps the value of the scene"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; r = sc.render; D = os.path.abspath(a[0]); os.makedirs(D, exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../kit'); from cycles_gpu import use_gpu; use_gpu()
E = os.environ; X = E.get('REEL_FORMAT', 'jpg')
if E.get('REEL_SIZE'): r.resolution_x, r.resolution_y = map(int, E['REEL_SIZE'].split('x'))
if E.get('REEL_FAST') == 'solid':
    r.engine = 'BLENDER_WORKBENCH'; r.use_motion_blur = False; d = sc.display; d.render_aa = '5'; d.shading.light = 'STUDIO'; d.shading.color_type = 'MATERIAL'; d.shading.show_cavity = True; d.shading.show_shadows = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0
    for m in bpy.data.materials:                                          # plain colours come from the viewport colour, take the real one
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
        if b and not b.inputs['Base Color'].is_linked: c = b.inputs['Base Color'].default_value; m.diffuse_color = (*(max(x, .03) for x in c[:3]), 1)
    for o in sc.objects:                                                  # fog boxes would hide everything
        if o.type == 'MESH' and o.data.materials and all(m and m.node_tree and any(l.to_socket.name == 'Volume' for l in m.node_tree.links) for m in o.data.materials): o.hide_render = True
elif E.get('REEL_FAST'):
    r.engine = 'BLENDER_EEVEE'; r.use_motion_blur = False
    for k, v in (('taa_render_samples', 12), ('use_raytracing', False), ('shadow_ray_count', 1), ('shadow_step_count', 4)):
        if hasattr(sc.eevee, k): setattr(sc.eevee, k, v)
r.use_persistent_data = E.get('REEL_KEEP') != '0'                         # keeps the scene on the card between frames: same picture, far less waiting. Off after a crash
r.use_file_extension = False; r.resolution_percentage = int(a[1]); sc.cycles.samples = int(a[2]) or sc.cycles.samples; r.image_settings.file_format = 'PNG' if X == 'png' else 'JPEG'; r.image_settings.quality = 93; mk = sorted(((m.frame, m.camera) for m in sc.timeline_markers), key=lambda m: m[0]); F = range(int(a[3].split('-')[0]), int(a[3].split('-')[1]) + 1) if '-' in a[3] else [int(x) for x in a[3].split(',')]
for f in F:
    q = f'{D}/{f:04d}.{X}'
    if os.path.exists(q) and os.path.getsize(q): continue
    t = time.time(); sc.frame_set(f); cam = ([k for n, k in mk if n <= f and k] or [sc.camera])[-1]
    if sc.camera != cam: sc.camera = cam
    r.filepath = D + '/.part.' + X; bpy.ops.render.render(write_still=True); os.replace(D + '/.part.' + X, q); print('SHOT', f, round(time.time() - t, 1), flush=True)
