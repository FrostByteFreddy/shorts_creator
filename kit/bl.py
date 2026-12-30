"""kit/bl.py   shared Blender kit for the explainer videos: parts, materials, fast keyframes, voice-timed shots, light, render settings.
In a scene script:  sys.path.insert(0, ROOT + '/kit'); from bl import *"""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix
FPS = int(os.environ.get('REEL_FPS', 30)); sc = col = None
def start(video):
    """empty scene; returns the voice timing of this video"""
    global sc, col
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection; tm = json.load(open(f'{video}/audio/timing.json')); sc.frame_start, sc.frame_end = 1, round(tm['total'] * FPS); sc.render.fps = FPS; random.seed(4); return tm
def mat(n, c, rough=.45, metal=0., emit=0., hi=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    if hi:                                                                 # HI value 0..1 fades the part to glowing yellow
        v = nt.nodes.new('ShaderNodeValue'); v.name = 'HI'; v.outputs[0].default_value = 0; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*c, 1); mx.inputs['B'].default_value = (1, .36, 0, 1)
        nt.links.new(v.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Emission Color'].default_value = (1, .33, 0, 1); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .22; nt.links.new(v.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Emission Strength'])
    return m
def glass(m):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; v = nt.nodes.new('ShaderNodeValue'); v.name = 'GL'; v.outputs[0].default_value = 0; lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; q = nt.nodes.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = .93; q.inputs['To Max'].default_value = .25; mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; su = nt.nodes.new('ShaderNodeMath'); su.operation = 'SUBTRACT'; su.inputs[0].default_value = 1
    L = nt.links.new; L(lw.outputs['Facing'], q.inputs[0]); L(q.outputs[0], mu.inputs[0]); L(v.outputs[0], mu.inputs[1]); L(mu.outputs[0], su.inputs[1]); L(su.outputs[0], b.inputs['Alpha'])
def rockmat(n, c1, c2, scale, bump):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .9; g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (.3, .5, .2); mp.inputs['Scale'].default_value = (1, 1, 2.6)
    t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 7; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*c1, 1); mx.inputs['B'].default_value = (*c2, 1); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .35; r.inputs['From Max'].default_value = .68; bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .12
    L = nt.links.new; L(g.outputs['Position'], mp.inputs[0]); L(mp.outputs[0], t.inputs['Vector']); L(t.outputs['Fac'], r.inputs[0]); L(r.outputs[0], mx.inputs['Factor']); L(mx.outputs['Result'], b.inputs['Base Color']); L(t.outputs['Fac'], bu.inputs['Height']); L(bu.outputs[0], b.inputs['Normal']); return m
def empty(n, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(n, None); col.objects.link(o); o.parent = parent; o.location = loc; return o
def obj(n, v, f, m, parent=None, loc=(0, 0, 0), smooth=False, bevel=0.):
    me = bpy.data.meshes.new(n); me.from_pydata(v, [], f); me.validate(); me.update(); o = bpy.data.objects.new(n, me); col.objects.link(o); me.materials.append(m); o.parent = parent; o.location = loc
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    if bevel: b = o.modifiers.new('B', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return o
def box(n, s, loc, m, p=None, bevel=.03):
    x, y, z = (a / 2 for a in s); v = [(i * x, j * y, k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; return obj(n, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, p, loc, bevel=bevel)
def lathe(n, prof, m, p=None, loc=(0, 0, 0), axis='Z', seg=48, a0=0., a1=2 * math.pi):
    """closed profile [(radius, height)] turned round the axis"""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6; k = seg if full else seg + 1; v = []; f = []; q = len(prof)
    for i in range(k):
        a = a0 + (a1 - a0) * i / seg; c, s = math.cos(a), math.sin(a); v += [(r * c, r * s, h) if axis == 'Z' else (h, r * c, r * s) if axis == 'X' else (r * c, h, r * s) for r, h in prof]
    for i in range(seg):
        for j in range(q): f.append((i * q + j, i * q + (j + 1) % q, (i + 1) % k * q + (j + 1) % q, (i + 1) % k * q + j))
    if not full: f += [tuple(range(q)), tuple((k - 1) * q + j for j in reversed(range(q)))]
    return obj(n, v, f, m, p, loc, smooth=True)
def rod(n, r, h0, h1, m, p=None, loc=(0, 0, 0), axis='Z', seg=32, ch=.03): return lathe(n, [(1e-4, h0), (r - ch, h0), (r, h0 + ch), (r, h1 - ch), (r - ch, h1), (1e-4, h1)], m, p, loc, axis, seg)
def tube(n, p, q, r, m, parent=None, seg=16):
    """round bar between two points"""
    p, q = Vector(p), Vector(q); o = rod(n, r, 0, (q - p).length, m, parent, p, seg=seg, ch=min(.03, r * .3)); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (q - p).to_track_quat('Z', 'Y'); return o
def truss(n, bars, m, parent=None, loc=(0, 0, 0)):
    """many square bars [(p, q, width)] as ONE mesh, for lattice masts and frames"""
    v = []; f = []
    for p, q, w in bars:
        p, q = Vector(p), Vector(q); z = (q - p).normalized(); x = z.cross(Vector((0, 0, 1)) if abs(z.z) < .9 else Vector((1, 0, 0))).normalized() * w / 2; y = z.cross(x).normalized() * w / 2; k = len(v)
        v += [tuple(e + a * x + b * y) for e in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f += [(k, k + 3, k + 2, k + 1), (k + 4, k + 5, k + 6, k + 7)] + [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
    return obj(n, v, f, m, parent, loc)
def arrow(n, loc, d, p, m, k=1.):
    e = empty(n, loc, p); e.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); lathe(n, [(1e-4, 0), (.13 * k, 0), (.13 * k, .9 * k), (.36 * k, .9 * k), (1e-4, 1.55 * k)], m, e, seg=28); return e
KEYS = {}
def K(o, path, fr, idx=None):                                            # collect values, written in one go by flush(): far faster than keyframe_insert
    v = getattr(o, path); v = [v] if isinstance(v, float) else list(v); e = KEYS.setdefault((o, path), {})
    for i in ([idx] if idx is not None else range(len(v))): e.setdefault(i, []).append((fr, v[i]))
def flush():
    for (o, path), ch in KEYS.items():
        idb = o.id_data; dp = path if o == idb else o.path_from_id(path); ad = idb.animation_data or idb.animation_data_create()
        if not ad.action: ad.action = bpy.data.actions.new(idb.name)
        for i, pts in ch.items():
            fc = ad.action.fcurve_ensure_for_datablock(idb, dp, index=i); k = fc.keyframe_points; k.add(len(pts)); k.foreach_set('co', [x for q in pts for x in q]); k.foreach_set('interpolation', [1] * len(pts)); fc.update()
ss = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b - a))))
hump = lambda t, a, b, e=.35: ss(t, a, a + e) - ss(t, b - e, b)
def ramp(t, a, b, e=.35):
    """0..1 with constant speed and short soft ends"""
    d = b - a; e = min(e, d / 2.01); x = min(d, max(0, t - a)); return (x * x / (2 * e) if x < e else x - e / 2 if x < d - e else d - e - (d - x) ** 2 / (2 * e)) / (d - e)
def hi(name, v, fr, node='HI'): o = bpy.data.materials[name].node_tree.nodes[node].outputs[0]; o.default_value = max(0., min(1., v)); K(o, 'default_value', fr)
def scale(o, v, fr): o.scale = [v if v > .01 else 0] * 3; K(o, 'scale', fr)
def shots(S, total):
    """[(start s, from, to, look from, look to, lens)] -> one moving camera per shot, bound to timeline markers"""
    for i, (t0, p0, p1, l0, l1, lens) in enumerate(S):
        t1 = S[i + 1][0] if i + 1 < len(S) else total; c = bpy.data.objects.new(f'CAM{i}', bpy.data.cameras.new(f'CAM{i}')); col.objects.link(c); c.data.lens = lens; c.rotation_mode = 'QUATERNION'; f0, f1 = round(t0 * FPS) + 1, round(t1 * FPS)
        for fr in range(f0, f1 + 1):
            k = (fr - f0) / max(1, f1 - f0); p = Vector(p0).lerp(Vector(p1), k); c.location = p; c.rotation_quaternion = (Vector(l0).lerp(Vector(l1), k) - p).to_track_quat('-Z', 'Y'); K(c, 'location', fr); K(c, 'rotation_quaternion', fr)
        sc.timeline_markers.new(f'S{i}', frame=f0).camera = c
        if i == 0: sc.camera = c
def finish(out, lights, events, video, sky=(.035, .045, .06), exposure=.3):
    """lights [(place, look at, size, watt, colour)]; events go to the sound mix"""
    flush(); w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    for i, (loc, look, size, e, c) in enumerate(lights):
        l = bpy.data.lights.new(f'L{i}', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new(f'L{i}', l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1080, 1920; r.use_persistent_data = True; c = sc.cycles; c.samples = 32; c.use_light_tree = False; c.max_bounces = 5; c.use_denoising = True; c.denoising_use_gpu = True; c.device = 'GPU'; v = sc.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = exposure
    json.dump(events, open(f'{video}/audio/events.json', 'w'), indent=1); bpy.ops.wm.save_as_mainfile(filepath=out); print('KIT saved', len(bpy.data.objects), 'objects', sc.frame_end, 'frames')
