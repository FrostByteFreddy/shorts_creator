"""runs inside Unreal (started by unreal/render.sh): src/scene.json + glb files -> level, materials, camera cuts, movement. Result in Saved/build.txt"""
import unreal, json, math, os, traceback
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/unreal/'; os.makedirs(R + 'Saved', exist_ok=True); LOG = open(R + 'Saved/build.txt', 'w'); SRC = os.environ['REEL_SRC'] + '/'
def log(*a): print(*a, file=LOG, flush=True)
eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); V = '/Game/Reel'; MP = unreal.MaterialProperty; ML = unreal.MathLibrary
def fresh(n, c, f, d=V):
    if eal.does_asset_exist(f'{d}/{n}'): eal.delete_asset(f'{d}/{n}')
    return at.create_asset(n, d, c, f)
def ex(m, c, x=-600, y=0, **k):
    e = mel.create_material_expression(m, getattr(unreal, 'MaterialExpression' + c), x, y); [e.set_editor_property(a, b) for a, b in k.items()]; return e
col = lambda c: unreal.LinearColor(*c, 1)
def material(n, d, mpc):
    m = fresh('M_' + n, unreal.Material, unreal.MaterialFactoryNew(), V + '/mat'); put = lambda e, p: mel.connect_material_property(e, '', p); base = ex(m, 'Constant3Vector', constant=col(d['base'])); emit = ex(m, 'Constant3Vector', y=200, constant=col(d['emit']))
    if 'hi' in d:                                                          # highlight: one number per material, animated in the sequence
        p = ex(m, 'CollectionParameter', -900, 100); p.set_editor_property('collection', mpc); p.set_editor_property('parameter_name', n)
        def lerp(a, c, y):
            l = ex(m, 'LinearInterpolate', -300, y); b = ex(m, 'Constant3Vector', -600, y + 100, constant=col(c)); ok = [mel.connect_material_expressions(a, '', l, 'A'), mel.connect_material_expressions(b, '', l, 'B'), mel.connect_material_expressions(p, '', l, 'Alpha')]; assert all(ok), (n, ok); return l
        base = lerp(base, d['hi'], 0); emit = lerp(emit, d['glow'], 200)
    put(base, MP.MP_BASE_COLOR); put(emit, MP.MP_EMISSIVE_COLOR); put(ex(m, 'Constant', y=400, r=d['rough']), MP.MP_ROUGHNESS); put(ex(m, 'Constant', y=500, r=d['metal']), MP.MP_METALLIC); m.set_editor_property('two_sided', True); mel.recompile_material(m); eal.save_loaded_asset(m); return m
# Blender (metres, right-handed) to Unreal (cm, left-handed): mirror Y
def rot(q): w, x, y, z = q; return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
def loc(x): return unreal.Vector(x[0] * 100, -x[1] * 100, x[2] * 100)
def robj(x): M = rot(x[3:7]); return ML.make_rot_from_xz(unreal.Vector(M[0][0], -M[1][0], M[2][0]), unreal.Vector(M[0][2], -M[1][2], M[2][2]))
def raim(x): M = rot(x[3:7]); return ML.make_rot_from_xz(unreal.Vector(-M[0][2], M[1][2], -M[2][2]), unreal.Vector(M[0][1], -M[1][1], M[2][1]))
def main():
    D = json.load(open(SRC + 'scene.json')); f0, f1 = D['first'], D['last']
    if eal.does_directory_exist(V): unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level('/Temp/Empty'); eal.delete_directory(V)
    ts = []
    for k in ('env', 'car'):
        if os.path.exists(f'{SRC}{k}.glb'): t = unreal.AssetImportTask(); t.filename = f'{SRC}{k}.glb'; t.destination_path = f'{V}/{k}'; t.automated = t.replace_existing = t.save = True; ts.append(t)
    at.import_asset_tasks(ts); mpc = fresh('HI', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    P = []
    for n in D['hi']: q = unreal.CollectionScalarParameter(); q.set_editor_property('parameter_name', n); q.set_editor_property('default_value', 0.); P.append(q)
    mpc.set_editor_property('scalar_parameters', P); eal.save_loaded_asset(mpc)
    O = {n: material(n, d, mpc) for n, d in D['mats'].items() if not d.get('picture')}; meshes = {}
    for p in [p for k in ('env', 'car') for p in eal.list_assets(f'{V}/{k}', True)]:
        a = eal.find_asset_data(p)
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        s = a.get_asset(); meshes[s.get_name()] = s; ch = False
        for i, k in enumerate(s.static_materials):
            n = ''.join(c if c.isalnum() and c.isascii() else '_' for c in str(k.material_slot_name))
            if n in O: s.set_material(i, O[n]); ch = True
            elif not D['mats'].get(n, {}).get('picture'): log('no material for slot', n)
        if ch: eal.save_loaded_asset(s)
    for k, names in (('env', {s['mesh'] for s in D['still']}), ('car', {g['mesh'] for g in D['groups']})):      # a file with a single mesh: Unreal names it like the file
        if len(names) == 1 and k in meshes: meshes.setdefault(names.pop(), meshes[k])
    log('meshes', len(meshes), 'materials', len(O)); LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LS.new_level(V + '/L_Reel'); MOV = unreal.ComponentMobility.MOVABLE; miss = 0
    def put(s, x, label, folder, mov=False):
        a = EA.spawn_actor_from_class(unreal.StaticMeshActor, loc(x), robj(x)); a.set_actor_label(label); a.set_folder_path(folder); c = a.static_mesh_component; mov and c.set_mobility(MOV); c.set_static_mesh(s); a.set_actor_scale3d(unreal.Vector(*x[7:10])); return a
    for s in D['still']:
        k = meshes.get(s['mesh']); miss += k is None
        if k: a = put(k, s['xf'], s['src'], 'Still'); s['seen'] or a.set_actor_hidden_in_game(True)
    MO = []
    for g in D['groups']:
        k = meshes.get(g['mesh']); miss += k is None
        if k: MO.append((put(k, g['keys'][0], g['src'], 'Moving', True), g['keys']))
    log('missing meshes', miss)
    if miss: log('LOST', miss, 'objects did not arrive in Unreal')
    LI = []
    for l in D['lights']:
        x = l['keys'][0]; t = l['type']; a = EA.spawn_actor_from_class(dict(AREA=unreal.RectLight, SPOT=unreal.SpotLight, SUN=unreal.DirectionalLight).get(t, unreal.PointLight), loc(x), raim(x)); a.set_actor_label(l['name']); a.set_folder_path('Lights'); c = a.light_component; c.set_mobility(MOV); c.set_light_color(col(l['color'])); mul = 1 if t == 'SUN' else 1 / math.pi if t == 'AREA' else 1 / 4 / math.pi
        if t != 'SUN': c.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS); c.set_attenuation_radius(30000)
        c.set_editor_property('intensity', x[10] * mul)
        if t == 'AREA': c.set_source_width(l['size'][0] * 100); c.set_source_height(l['size'][1] * 100); c.set_barn_door_angle(90); c.set_barn_door_length(0)
        if t == 'SPOT': h = math.degrees(l['spot'][0]) / 2; c.set_outer_cone_angle(h); c.set_inner_cone_angle(h * (1 - l['spot'][1]))
        LI.append((a, c, l['keys'], mul))
    if max(D['world']) > 0:                                                # plain sky: a light from everywhere plus a big dome the camera sees
        a = EA.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 0)); c = a.light_component; c.set_mobility(MOV); c.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property('cubemap', unreal.load_asset('/Engine/EngineResources/GrayLightTextureCube')); c.set_editor_property('lower_hemisphere_is_black', False); top = max(D['world']); c.set_light_color(col([x / top for x in D['world']])); c.set_editor_property('intensity', top * float(os.environ.get('REEL_SKY', 2)))
        m = fresh('M_SkyDome', unreal.Material, unreal.MaterialFactoryNew(), V + '/mat'); m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True); mel.connect_material_property(ex(m, 'Constant3Vector', constant=col(D['world'])), '', MP.MP_EMISSIVE_COLOR); mel.recompile_material(m); eal.save_loaded_asset(m)
        a = put(unreal.load_asset('/Engine/BasicShapes/Sphere'), [0, 0, 0, 1, 0, 0, 0, 4000, 4000, 4000], 'SkyDome', 'Lights', True); c = a.static_mesh_component; c.set_material(0, m); c.set_cast_shadow(False); c.set_editor_property('affect_dynamic_indirect_lighting', False)
    # ---- sequence
    q = fresh('S_Reel', unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); q.set_display_rate(unreal.FrameRate(round(D['fps']), 1)); q.set_playback_start(f0); q.set_playback_end(f1 + 1); LIN = unreal.MovieSceneKeyInterpolation.LINEAR; DR = unreal.MovieSceneTimeUnit.DISPLAY_RATE; nk = 0
    def keys(ch, vals, first):                                             # only where something changes, both ends of every still stretch
        nonlocal nk; n = len(vals)
        for i, v in enumerate(vals):
            if i in (0, n - 1) or vals[i - 1] != v or vals[i + 1] != v: ch.add_key(unreal.FrameNumber(first + i), float(v), 0., DR, LIN); nk += 1
    def near(r, p):                                                        # same rotation written so it stays closest to the frame before: no jumps while something spins
        best = None
        for c in ((r.roll, r.pitch, r.yaw), (r.roll + 180, 180 - r.pitch, r.yaw + 180)):
            c = [v + 360 * round((o - v) / 360) for v, o in zip(c, p)] if p else list(c); e = sum((v - o) ** 2 for v, o in zip(c, p)) if p else 0
            if best is None or e < best[0]: best = (e, c)
        return best[1]
    def animate(a, xs, turn, first):
        b = q.add_possessable(a)
        if len(xs) > 1 and any(x[:10] != xs[0][:10] for x in xs):
            s = b.add_track(unreal.MovieScene3DTransformTrack).add_section(); s.set_range(first, first + len(xs)); p = None; rows = []; old = None
            for x in xs:
                if x[3:7] != old: p = near(turn(x), p); old = x[3:7]
                l = loc(x); rows.append([l.x, l.y, l.z, *p, *x[7:10]])
            for c, v in zip(s.get_all_channels(), zip(*rows)): keys(c, v, first)
        return b
    def number(b, name, path, vals, first):
        t = b.add_track(unreal.MovieSceneFloatTrack); t.set_property_name_and_path(name, path); s = t.add_section(); s.set_range(first, first + len(vals)); keys(s.get_all_channels()[0], vals, first)
    for a, k in MO: animate(a, k, robj, f0)
    for a, c, k, mul in LI:
        if any(x != k[0] for x in k): animate(a, k, raim, f0); number(q.add_possessable(c), 'Intensity', 'Intensity', [x[10] * mul for x in k], f0)
    if D['hi']:
        t = q.add_track(unreal.MovieSceneMaterialParameterCollectionTrack); t.set_editor_property('mpc', mpc); s = t.add_section(); s.set_range(f0, f1 + 1)
        for n in D['hi']: s.add_scalar_parameter_key(n, unreal.FrameNumber(0), 0.)
        ch = {str(c.channel_name): c for c in s.get_all_channels()}; log('highlight channels', list(ch))
        for n, v in D['hi'].items():
            c = ch[n]; [c.remove_key(k) for k in c.get_keys()]; keys(c, v, f0)
    cuts = q.add_track(unreal.MovieSceneCameraCutTrack)
    EV = float(os.environ.get('REEL_EXPOSURE', -.3))
    for S in D['shots']:
        K = S['keys']; cam = EA.spawn_actor_from_class(unreal.CineCameraActor, loc(K[0]), raim(K[0])); cam.set_actor_label(S['name']); cam.set_folder_path('Cameras'); cc = cam.get_cine_camera_component(); W, H = D['size']
        def part(name, **kw): p = cc.get_editor_property(name); [p.set_editor_property(a, b) for a, b in kw.items()]; cc.set_editor_property(name, p)
        part('filmback', sensor_height=S['sensor'], sensor_width=S['sensor'] * W / H); part('lens_settings', min_focal_length=1, max_focal_length=2000, min_f_stop=.1, max_f_stop=64); part('focus_settings', focus_method=unreal.CameraFocusMethod.MANUAL if S['dof'] else unreal.CameraFocusMethod.DISABLE, manual_focus_distance=K[0][11] * 100); cc.set_editor_property('current_focal_length', K[0][10]); cc.set_editor_property('current_aperture', K[0][12]); pp = cc.get_editor_property('post_process_settings')
        for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=K[0][13] + EV, motion_blur_amount=float(D['blur']), motion_blur_max=60., bloom_intensity=.3, vignette_intensity=0., reflection_method=unreal.ReflectionMethod.LUMEN, lumen_reflection_quality=2., lumen_final_gather_quality=2.).items():
            try: pp.set_editor_property('override_' + k, True); pp.set_editor_property(k, v)
            except Exception as e: log('post setting skipped', k, str(e)[:90])
        cc.set_editor_property('post_process_settings', pp); b = animate(cam, K, raim, S['first']); kb = q.add_possessable(cc)
        for name, path, i, mul in (('CurrentFocalLength', 'CurrentFocalLength', 10, 1), ('ManualFocusDistance', 'FocusSettings.ManualFocusDistance', 11, 100)):
            if any(k[i] != K[0][i] for k in K): number(kb, name, path, [k[i] * mul for k in K], S['first'])
        if any(k[13] != K[0][13] for k in K): number(kb, 'AutoExposureBias', 'PostProcessSettings.AutoExposureBias', [k[13] + EV for k in K], S['first'])      # fades
        s = cuts.add_section(); s.set_range(S['first'], S['last'] + 1); s.set_camera_binding_id(q.get_binding_id(b))
    eal.save_loaded_asset(q); log('keys', nk, 'level saved', LS.save_current_level()); log('ALL DONE')
try: main()
except Exception: log(traceback.format_exc())
LOG.close()
