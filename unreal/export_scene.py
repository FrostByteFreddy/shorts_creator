"""blender -b SCENE.blend --python-exit-code 1 --python unreal/export_scene.py -- OUTDIR
Any .blend -> env.glb (still parts), car.glb (moving parts, one mesh per rigid group), scene.json (movement, cameras, lights, simple materials). Never saves the .blend"""
import bpy, sys, json, os, math, time
from mathutils import Matrix
OUT = os.path.abspath(sys.argv[-1]); os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene; F = range(sc.frame_start, sc.frame_end + 1); r = sc.render; T0 = time.time(); warn = []
if os.environ.get('REEL_SIZE'): r.resolution_x, r.resolution_y = map(int, os.environ['REEL_SIZE'].split('x'))
flat = lambda m: (lambda l, q, s: [round(x, 6) for x in (*l, *q, *s)])(*m.decompose())
safe = lambda n: ''.join(c if c.isalnum() and c.isascii() else '_' for c in n)
def moves(o):
    ad = o.animation_data; return bool((ad and (ad.action or ad.drivers or ad.nla_tracks)) or o.constraints or o.rigid_body)
def root(o):                                                               # nearest parent (or itself) that moves, None = stands still
    while o:
        if moves(o): return o
        if o.parent_type != 'OBJECT' and o.parent: return o
        o = o.parent
def inside(o, a):                                                          # place of o relative to a, independent of a's own scale (parts are often scaled to 0 to hide them)
    m = Matrix()
    while o != a: m = o.matrix_parent_inverse @ o.matrix_basis @ m; o = o.parent
    return m
obs = [o for o in sc.objects if o.type in ('MESH', 'CURVE', 'FONT', 'SURFACE') and not o.hide_render]; lights = [o for o in sc.objects if o.type == 'LIGHT' and not o.hide_render]
mk = sorted((m for m in sc.timeline_markers if m.camera), key=lambda m: m.frame); shots = [(m.camera, max(m.frame, F[0]) if i else F[0], (mk[i + 1].frame - 1) if i + 1 < len(mk) else F[-1]) for i, m in enumerate(mk)] or [(sc.camera, F[0], F[-1])]
shots = [s for s in shots if s[1] <= s[2]]; roots = {o: root(o) for o in obs}; groups = list(dict.fromkeys(g for g in roots.values() if g))
for o in obs:
    if any(m.type == 'ARMATURE' for m in o.modifiers) or (o.type == 'MESH' and o.data.shape_keys): warn.append(f'{o.name}: bending or shape keys are frozen')
    if o.particle_systems: warn.append(f'{o.name}: particles are left out')
if any(o.instance_type == 'COLLECTION' for o in sc.objects): warn.append('collection instances are left out, make them real first')
# ---- materials: plain ones are rebuilt in Unreal from these numbers, ones with a picture come through the glb
def value(s): v = s.default_value; return [round(x, 5) for x in v[:3]] if hasattr(v, '__len__') else round(v, 5)
mats = {}; hi = {}
for m in {s.material for o in obs for s in o.material_slots if s.material}:
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
    glow = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None) if m.node_tree and not b else None
    if glow: k = 1 if glow.inputs[1].is_linked else glow.inputs[1].default_value; mats[safe(m.name)] = dict(base=[0] * 3, rough=1, metal=0, emit=[x * k for x in value(glow.inputs[0])]); (glow.inputs[0].is_linked or glow.inputs[1].is_linked) and warn.append(f'material {m.name}: calculated glow is lost, plain glow instead'); continue
    if not b: warn.append(f'material {m.name}: no Principled shader, comes out grey'); mats[safe(m.name)] = dict(base=[.3] * 3, rough=.6, metal=0, emit=[0] * 3); continue
    I = b.inputs; e = I['Emission Strength'].default_value; d = dict(base=value(I['Base Color']), rough=value(I['Roughness']), metal=value(I['Metallic']), emit=[x * e for x in value(I['Emission Color'])])
    n = m.node_tree.nodes.get('HI'); link = I['Base Color'].links[0].from_node if I['Base Color'].links else None
    if n and link and link.type == 'MIX':                                  # highlight value of kit/bl.py
        d.update(base=value(link.inputs['A']), hi=value(link.inputs['B']), glow=[.22 * x for x in value(I['Emission Color'])], emit=[0] * 3); hi[safe(m.name)] = (n.outputs[0], [])
    elif link and link.type == 'TEX_IMAGE': d['picture'] = True
    elif link:                                                             # mixed from several pictures or calculated: average colour of its first colour picture
        im = next((x.image for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image and x.image.colorspace_settings.name == 'sRGB' and x.image.size[0]), None); d['base'] = [.18] * 3
        if im: t = im.copy(); t.scale(16, 16); px = list(t.pixels); d['base'] = [round((sum(px[i::4]) / 256) ** 2.2, 4) for i in range(3)]; bpy.data.images.remove(t)
        if I['Roughness'].is_linked: d['rough'] = .7
        warn.append(f'material {m.name}: mixed or calculated pattern is lost, plain colour instead')
    elif any(x.type == 'TEX_IMAGE' for x in m.node_tree.nodes): d['picture'] = True
    if I['Alpha'].is_linked: warn.append(f'material {m.name}: see-through fading is lost')
    mats[safe(m.name)] = d
# ---- movement, one pass over all frames
G = {g: [] for g in groups}; C = [[] for _ in shots]; LT = [[] for _ in lights]
for f in F:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for g in groups: G[g].append(flat(g.evaluated_get(dg).matrix_world))
    for k, o in enumerate(lights): e = o.evaluated_get(dg); LT[k].append([*flat(e.matrix_world), round(e.data.energy, 4)])
    for n, (s, v) in hi.items(): v.append(round(s.default_value, 4))
    for k, (c, a, b) in enumerate(shots):
        if a <= f <= b:
            e = c.evaluated_get(dg); d = e.data; fo = d.dof.focus_object; M = e.matrix_world
            C[k].append([*flat(M), d.lens, (fo.evaluated_get(dg).matrix_world.translation - M.translation).length if fo else d.dof.focus_distance, d.dof.aperture_fstop, round(sc.view_settings.exposure, 4)])
def sensor(d):                                                             # height of the picture on the sensor, mm
    x, y = r.resolution_x, r.resolution_y; fit = d.sensor_fit if d.sensor_fit != 'AUTO' else ('HORIZONTAL' if x >= y else 'VERTICAL'); size = d.sensor_height if d.sensor_fit == 'VERTICAL' else d.sensor_width; return size if fit == 'VERTICAL' else size * y / x
info = dict(fps=r.fps / r.fps_base, first=F[0], last=F[-1], size=[r.resolution_x, r.resolution_y], blur=r.motion_blur_shutter if r.use_motion_blur else 0, mats=mats, hi={n: v for n, (s, v) in hi.items()}, groups=[], still=[],
    shots=[dict(name=c.name, first=a, last=b, sensor=sensor(c.data), dof=c.data.dof.use_dof, keys=C[k]) for k, (c, a, b) in enumerate(shots)],
    lights=[dict(name=o.name, type=o.data.type, color=list(o.data.color), size=[o.data.size, o.data.size_y if o.data.shape in ('RECTANGLE', 'ELLIPSE') else o.data.size] if o.data.type == 'AREA' else None, spot=[o.data.spot_size, o.data.spot_blend] if o.data.type == 'SPOT' else None, keys=LT[k]) for k, o in enumerate(lights)])
if any(o.light_linking.receiver_collection for o in lights): warn.append('light linking is lost: helper lights shine on everything')
w = sc.world; bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) if w and w.node_tree else None; info['world'] = [x * bg.inputs[1].default_value for x in value(bg.inputs[0])] if bg else [0, 0, 0]
if bg and bg.inputs[0].is_linked: warn.append('sky picture is lost, plain colour instead')
if any(n.type in ('VOLUME_PRINCIPLED', 'VOLUME_SCATTER') for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes) or (w and w.node_tree and any(n.type.startswith('VOLUME') for n in w.node_tree.nodes)): warn.append('fog is lost')
# ---- meshes
sc.frame_set(F[0]); dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.scenes.new('EXPORT'); files = {'env': [], 'car': []}; cache = {}
def mesh(o): return bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
def add(me, n, k): me.name = n; x = bpy.data.objects.new(n, me); new.collection.objects.link(x); files[k].append(x); return x
def join(L, n):
    with bpy.context.temp_override(scene=new, view_layer=new.view_layers[0], active_object=L[0], object=L[0], selected_objects=L, selected_editable_objects=L): bpy.ops.object.join()
    L[0].name = L[0].data.name = n; return L[0]
for i, g in enumerate(groups):
    L = []
    for o in (o for o in obs if roots[o] == g):
        me = mesh(o)
        if not len(me.polygons): continue
        M = inside(o, g); me.transform(M)
        if M.determinant() < 0: me.flip_normals()
        x = bpy.data.objects.new('part', me); new.collection.objects.link(x); L.append(x)
    if L: files['car'].append(join(L, f'mov_{i:04d}') if len(L) > 1 else L[0]); files['car'][-1].name = files['car'][-1].data.name = f'mov_{i:04d}'; info['groups'].append(dict(mesh=f'mov_{i:04d}', src=g.name, keys=G[g]))
for o in (o for o in obs if not roots[o]):
    key = (o.data.name, o.name if o.modifiers else '', tuple(s.material.name if s.material else '' for s in o.material_slots))
    if key not in cache: me = mesh(o); cache[key] = f'env_{len(cache):04d}' if len(me.polygons) else None; cache[key] and add(me, cache[key], 'env')
    if cache[key]: info['still'].append(dict(mesh=cache[key], src=o.name, xf=flat(o.evaluated_get(dg).matrix_world), seen=o.visible_camera))
bpy.context.window.scene = new; tris = 0
for k, v in files.items():
    p = f'{OUT}/{k}.glb'
    if os.path.exists(p): os.remove(p)
    if not v: continue
    for x in new.collection.objects: x.select_set(x in v)
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, use_active_scene=True, export_animations=False, export_yup=True, export_apply=False); tris += sum(len(x.data.loops) - 2 * len(x.data.polygons) for x in v)
json.dump(info, open(f'{OUT}/scene.json', 'w')); json.dump(warn, open(f'{OUT}/lost.json', 'w'), indent=1)
print('EXPORT', len(info['still']), 'still', len(info['groups']), 'moving groups', len(shots), 'shots', len(lights), 'lights', f'{tris / 1e6:.2f} M triangles, {time.time() - T0:.0f} s')
for x in warn: print('LOST', x)
