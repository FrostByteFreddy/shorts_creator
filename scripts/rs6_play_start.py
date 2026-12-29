"""blender rs6_play.blend --python scripts/rs6_play_start.py      opens the camera view in live EEVEE; Space plays with music"""
import bpy, time
def go():
    w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height, default=None)
    if a is None: print('PLAYER no 3d view', flush=True); return
    sp = a.spaces.active; sp.region_3d.view_perspective = 'CAMERA'; sp.shading.type = 'RENDERED'; sp.overlay.show_overlays = False; sp.show_gizmo = False; r = next(r for r in a.regions if r.type == 'WINDOW'); sc = bpy.context.scene
    def speed():
        t = time.time(); fs = range(5, 745, 14)
        for f in fs: sc.frame_set(f); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
        return len(fs) / (time.time() - t)
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_center_camera(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
        speed(); best = speed(); log = ['full %.0f' % best]                      # first pass only warms up shaders
        for name, fn in (('half resolution', lambda: setattr(sc.render, 'preview_pixel_size', '2')), ('no soft shadows', lambda: setattr(sc.eevee, 'use_shadow_jitter_viewport', False) if hasattr(sc.eevee, 'use_shadow_jitter_viewport') else None), ('no blur', lambda: [setattr(c.dof, 'use_dof', False) for c in bpy.data.cameras])):
            if best >= 30: break
            fn(); best = speed(); log.append('%s %.0f' % (name, best))
        print('PLAYER ready, fps:', log, 'view', a.width, a.height, 'audio', len(sc.sequence_editor.strips), flush=True); sc.frame_set(1)
bpy.app.timers.register(go, first_interval=2)
