"""blender -b X.blend --python-exit-code 1 --python pipeline/frames.py -- OUTDIR PERCENT SAMPLES f,f,f | FIRST-LAST      test frames, resumable
REEL_SIZE=1080x1920 sets the full size, REEL_FAST=lit the quick EEVEE look, REEL_FAST=solid plain colours without light, REEL_FORMAT=png lossless files, SAMPLES 0 keeps the value of the scene"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; r = sc.render; D = os.path.abspath(a[0]); os.makedirs(D, exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../kit'); from cycles_gpu import use_gpu; use_gpu()
E = os.environ; X = E.get('REEL_FORMAT', 'jpg')
if E.get('REEL_SIZE'): r.resolution_x, r.resolution_y = map(int, E['REEL_SIZE'].split('x'))
def plain(sock, deep=0):
    """One colour that stands for whatever is plugged in: a picture, a ramp, a mix. None = no idea"""
    if not sock.is_linked: return tuple(sock.default_value)[:3] if sock.type == 'RGBA' else None
    n = sock.links[0].from_node; avg = lambda cs: tuple(sum(x) / len(cs) for x in zip(*cs)) if cs else None
    if deep > 8: return None
    if n.type == 'RGB': return tuple(n.outputs[0].default_value)[:3]
    if n.type == 'VALTORGB': return avg([tuple(e.color)[:3] for e in n.color_ramp.elements])
    if n.type == 'TEX_IMAGE' and n.image:
        try: q = n.image.copy(); q.scale(8, 8); p = list(q.pixels); g = 1 if q.is_float or q.colorspace_settings.is_data else 2.2; bpy.data.images.remove(q); k = [p[i:i + 3] for i in range(0, len(p), 4) if p[i + 3] > .5]; return tuple(x ** g for x in avg(k)) if k else None
        except Exception: return None
    if n.type == 'GROUP' and n.node_tree:
        o = next((x for x in n.node_tree.nodes if x.type == 'GROUP_OUTPUT' and x.is_active_output), None); i = o and o.inputs.get(sock.links[0].from_socket.name); return plain(i, deep + 1) if i else None
    return avg([c for c in (plain(s, deep + 1) for s in n.inputs if s.type == 'RGBA' and s.enabled) if c])
if E.get('REEL_FAST') == 'solid':
    r.engine = 'BLENDER_WORKBENCH'; r.use_motion_blur = False; d = sc.display; d.render_aa = '5'; d.shading.light = 'STUDIO'; d.shading.color_type = 'MATERIAL'; d.shading.show_cavity = True; d.shading.show_shadows = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0
    for m in bpy.data.materials:                                          # plain colours come from the viewport colour, take the real one
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
        c = b and plain(b.inputs['Base Color'])
        if c: m.diffuse_color = (*(min(1, max(x, .03)) for x in c), 1)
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
