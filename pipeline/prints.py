"""blender -b X.blend --python-exit-code 1 --python pipeline/prints.py -- OUT.json FIRST-LAST      a fingerprint per frame: two frames with the same one look the same
Everything that can change a picture goes in. When in doubt it is in: then a frame is rendered once too often, never once too few. Scenes it cannot judge (simulations, particles) end with 'unsure'."""
import bpy, sys, os, json, hashlib, struct, time
out, span = sys.argv[sys.argv.index('--') + 1:][:2]; F0, F1 = map(int, span.split('-')); sc = bpy.context.scene; began = time.time()
class Unsure(Exception): pass
SKIP = {'rna_type', 'session_uid', 'users', 'tag', 'is_evaluated', 'original', 'is_updated', 'is_updated_data', 'id_data', 'preview', 'asset_data', 'name_full', 'is_runtime_data', 'use_fake_user', 'use_extra_user', 'animation_data', 'library_weak_reference', 'depsgraph', 'bl_rna', 'select', 'show_expanded', 'frame_current', 'frame_current_final', 'frame_subframe', 'frame_float', 'filepath', 'is_dirty', 'is_saved', 'override_library'}
PLACE = {'location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle', 'scale', 'delta_location', 'delta_rotation_euler', 'delta_rotation_quaternion', 'delta_scale'}      # already in the matrix
OBJ = SKIP | PLACE | {'matrix_world', 'matrix_local', 'matrix_basis', 'matrix_parent_inverse', 'dimensions', 'bound_box', 'data', 'parent', 'children', 'children_recursive', 'users_collection', 'users_scene', 'hide_viewport', 'material_slots', 'active_material', 'active_material_index', 'mode', 'pose', 'particle_systems'}
points = set()                                                            # objects others look at: focus, mirrors, texture coordinates


def dump(x, h, skip=SKIP, deep=0, way=''):
    """All settings of a thing, down to everything that belongs to it. Another datablock only counts by name, it has its own print"""
    if deep > 12: raise Unsure('nested too deep: ' + way)
    h.update(x.bl_rna.identifier.encode())
    for p in x.bl_rna.properties:
        n = p.identifier
        if n in skip or n in SKIP: continue
        try: v = getattr(x, n)
        except Exception: continue                                        # not available in this state, for example a panel only setting
        h.update(n.encode())
        if p.type == 'POINTER':
            if v is None: continue
            if isinstance(v, bpy.types.ID) and not v.is_embedded_data:
                h.update(v.name.encode())
                if isinstance(v, bpy.types.Object): points.add(v)
            elif isinstance(v, bpy.types.Node): h.update(v.name.encode())                                   # wires go both ways, the name is enough
            elif isinstance(v, bpy.types.NodeSocket): h.update((v.node.name + v.identifier).encode())
            elif v != x: dump(v, h, SKIP, deep + 1, way + '/' + n)
        elif p.type == 'COLLECTION':
            for i in v:
                if isinstance(i, bpy.types.ID) and not i.is_embedded_data: h.update(i.name.encode())
                else: dump(i, h, SKIP, deep + 1, way + '/' + n)
        elif getattr(p, 'is_array', False): h.update(repr([tuple(r) if hasattr(r, '__len__') and not isinstance(r, str) else r for r in v]).encode())
        else: h.update(repr(sorted(v) if isinstance(v, set) else v).encode())


def mesh(m, h):
    import array
    def get(col, name, n, t):
        a = array.array(t, bytes(array.array(t).itemsize * n)); col.foreach_get(name, a); h.update(name.encode()); h.update(a)
    get(m.vertices, 'co', len(m.vertices) * 3, 'f'); get(m.edges, 'vertices', len(m.edges) * 2, 'i'); get(m.loops, 'vertex_index', len(m.loops), 'i'); get(m.polygons, 'loop_start', len(m.polygons), 'i'); get(m.corner_normals, 'vector', len(m.loops) * 3, 'f')
    for a in m.attributes:
        if a.name.startswith('.'): continue                               # selection and other things of the editor
        kind = {'FLOAT': ('value', 1, 'f'), 'INT': ('value', 1, 'i'), 'INT8': ('value', 1, 'i'), 'BOOLEAN': ('value', 1, 'b'), 'FLOAT_VECTOR': ('vector', 3, 'f'), 'FLOAT2': ('vector', 2, 'f'), 'FLOAT_COLOR': ('color', 4, 'f'), 'BYTE_COLOR': ('color', 4, 'f'), 'INT32_2D': ('value', 2, 'i'), 'INT16_2D': ('value', 2, 'i'), 'QUATERNION': ('value', 4, 'f')}.get(a.data_type)
        if not kind: raise Unsure(f'attribute {a.data_type}')
        h.update((a.name + a.domain).encode()); get(a.data, kind[0], len(a.data) * kind[1], kind[2])
    h.update(repr([(x.name if x else None) for x in m.materials]).encode())
    if m.shape_keys:
        for k in m.shape_keys.key_blocks: h.update(k.name.encode()); get(k.data, 'co', len(k.data) * 3, 'f')
        dump(m.shape_keys, h, SKIP | {'key_blocks'})
        for k in m.shape_keys.key_blocks: h.update(repr((k.value, k.mute, k.relative_key.name, k.vertex_group)).encode())


def image(i, h):
    dump(i, h, SKIP | {'pixels', 'packed_file', 'packed_files', 'bindcode', 'has_data'})
    f = bpy.path.abspath(i.filepath, library=i.library)
    if i.is_dirty: raise Unsure(f'unsaved picture {i.name}')
    if i.packed_file: h.update(i.packed_file.data)
    elif i.source in ('SEQUENCE', 'MOVIE'): raise Unsure('film as a texture')
    elif os.path.isfile(f): s = os.stat(f); h.update(f'{os.path.realpath(f)} {s.st_size} {s.st_mtime_ns}'.encode())


def curves(b):
    """Animated values of a datablock: [(path, index, curve)]"""
    a = b.animation_data
    if not a: return []
    if a.nla_tracks: raise Unsure('mixed animations')
    if not a.action: return []
    r = []
    for l in a.action.layers:
        for s in l.strips:
            for c in s.channelbags:
                if c.slot_handle == a.action_slot_handle: r += [(f.data_path, f.array_index, f) for f in c.fcurves]
    return r


def go():
    if sc.rigidbody_world or sc.use_nodes and getattr(sc, 'compositing_node_group', None): raise Unsure('physics or compositing')
    if bpy.app.handlers.frame_change_pre or bpy.app.handlers.frame_change_post: raise Unsure('scripts inside the scene')
    for g in bpy.data.node_groups:
        if any(n.bl_idname.startswith('GeometryNodeSimulation') for n in g.nodes): raise Unsure('simulation')
    sc.frame_set(F0)
    for o in sc.objects:
        if o.particle_systems or any(m.type in ('CLOTH', 'FLUID', 'SOFT_BODY', 'DYNAMIC_PAINT', 'COLLISION', 'OCEAN', 'MESH_CACHE', 'MESH_SEQUENCE_CACHE') for m in o.modifiers): raise Unsure(f'{o.name} is simulated')
        if o.hide_viewport and not o.hide_render: o.hide_viewport = False                                                                 # hidden while working, but in the picture
    base = hashlib.sha1()                                                 # what counts for every frame
    skip = SKIP | {'objects', 'collection', 'view_layers', 'timeline_markers', 'camera', 'cursor', 'tool_settings', 'keying_sets', 'keying_sets_all', 'sequence_editor', 'frame_start', 'frame_end', 'frame_preview_start', 'frame_preview_end', 'node_tree'}
    dump(sc, base, skip)
    for n in ('worlds', 'node_groups', 'collections', 'textures', 'volumes', 'armatures', 'metaballs', 'lattices', 'pointclouds', 'hair_curves', 'grease_pencils', 'lightprobes'):
        for b in getattr(bpy.data, n, ()): dump(b, base, SKIP | {'objects', 'children', 'all_objects'} if n == 'collections' else SKIP)
    linked = {c for o in sc.objects if getattr(o, 'light_linking', None) for c in (o.light_linking.receiver_collection, o.light_linking.blocker_collection) if c}
    for c in bpy.data.collections:                                        # who is inside only counts where that hides or lights something
        if c.hide_render or c in linked: base.update(repr((c.name, sorted(o.name for o in c.all_objects))).encode())
    def layers(l):
        base.update(repr((l.name, l.exclude, l.holdout, l.indirect_only)).encode())
        if l.exclude or l.holdout or l.indirect_only: base.update(repr(sorted(o.name for o in l.collection.all_objects)).encode())
        for x in l.children: layers(x)
    for v in sc.view_layers: dump(v, base, SKIP | {'objects', 'layer_collection', 'active_layer_collection'}); layers(v.layer_collection)
    if any(c.users_dupli_group for c in bpy.data.collections): raise Unsure('instanced collections')
    for i in bpy.data.images: image(i, base)
    own = {}                                                              # print of each material and shape, used by the objects that wear it
    def part(b):
        if b is None: return b'-'
        k = (b.bl_rna.identifier, b.name)
        if k not in own:
            h = hashlib.sha1(); own[k] = b''
            mesh(b, h) if isinstance(b, bpy.types.Mesh) else dump(b, h); own[k] = h.digest()
        return own[k]
    still = {}
    for o in sc.objects:
        h = hashlib.sha1(); dump(o, h, OBJ); h.update(part(o.data)); [h.update(part(s.material)) for s in o.material_slots]; still[o] = h.digest()
    cams = {o for o in sc.objects if o.type == 'CAMERA'}
    moving = []                                                           # animated values that are not a place: colours, light, lenses. A camera only counts while it films
    for n in ('objects', 'materials', 'worlds', 'lights', 'cameras', 'node_groups', 'shape_keys', 'curves', 'armatures', 'meshes', 'textures', 'scenes', 'collections', 'lattices', 'metaballs'):
        for b in getattr(bpy.data, n, ()):
            who = {b} if b in cams else {c for c in cams if c.data == b} if n == 'cameras' else None
            for q in {b, getattr(b, 'node_tree', None)} - {None}:
                if q.animation_data:
                    for d in q.animation_data.drivers: base.update(repr((b.name, d.data_path, d.array_index, d.driver.expression, [(v.name, v.type, [(t.id.name if t.id else None, t.data_path, t.bone_target, t.transform_type) for t in v.targets]) for v in d.driver.variables])).encode())
                for p, i, f in curves(q):
                    if 'hide_viewport' in p: raise Unsure('animated viewport')
                    if n == 'objects' and p in PLACE: continue
                    moving.append((who, f'{n}/{b.name}/{p}/{i}'.encode(), f))
    mk = sorted(((m.frame, m.camera) for m in sc.timeline_markers), key=lambda m: m[0]); prints = {}
    listed = [(o, o.name.encode(), o.type == 'LIGHT') for o in sc.objects if o not in cams and (o.type != 'EMPTY' or o in points or o.instance_type != 'NONE')]
    for f in range(F0, F1 + 1):
        sc.frame_set(f); h = base.copy(); cam = ([c for n, c in mk if n <= f and c] or [sc.camera])[-1]
        for o, n, light in [(cam, cam.name.encode(), True)] + [(c, c.name.encode(), True) for c in points if c in cams] + listed:
            if o.hide_render and o not in points: continue
            m = o.matrix_world; a = (*m[0], *m[1], *m[2])
            if not light and max(map(abs, a[:3] + a[4:7] + a[8:11])) < 1e-7: continue                                                     # shrunk to nothing
            h.update(n); h.update(still[o]); h.update(struct.pack('12f', *a))
        for who, n, c in moving:
            if who is None or cam in who: h.update(n); h.update(struct.pack('f', c.evaluate(f)))
        prints[f] = h.hexdigest()[:20]
    if sc.render.use_motion_blur: prints = {f: hashlib.sha1(''.join(prints.get(f + d, '-') for d in (-1, 0, 1)).encode()).hexdigest()[:20] for f in prints}
    return prints


try: r = dict(frames=go())
except Unsure as e: r = dict(frames={}, unsure=str(e))
json.dump(r, open(out, 'w')); print('PRINTS', len(r['frames']), r.get('unsure', ''), f'{time.time() - began:.1f} s', flush=True)
