"""Starter: cameras, movement and cuts. With a tempo set, every shot lasts BEATS beats of the song -> build/cut.blend"""
import bpy, os
from mathutils import Vector
s = bpy.context.scene; env = os.environ
FPS, BPM, BEATS, SHOTS = int(env.get('REEL_FPS', 30)), float(env.get('REEL_BPM', 0)), 4, 3
shot = BEATS * 60 / BPM if BPM else 1.5                                              # seconds
s.render.fps = FPS; s.render.resolution_x, s.render.resolution_y = map(int, env.get('REEL_SIZE', '1080x1920').split('x'))
s.frame_start, s.frame_end = 1, round(SHOTS * shot * FPS)
for i in range(SHOTS):
    a, b = 1 + round(i * shot * FPS), round((i + 1) * shot * FPS)
    c = bpy.data.objects.new(f'CAM{i}', bpy.data.cameras.new(f'CAM{i}')); s.collection.objects.link(c); c.data.angle = .75; aim = Vector((i * 20, 0, 1))
    for f, x in ((a, 4.2), (b, 5.2)):                                               # slow drive past the subject
        c.location = (i * 20 + x, -6.5, 3); c.rotation_euler = (aim - c.location).to_track_quat('-Z', 'Y').to_euler(); c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    s.timeline_markers.new(f'S{i + 1}', frame=a).camera = c
    if i == 0: s.camera = c
    o = bpy.data.objects[f'CUBE{i}']; o.keyframe_insert('rotation_euler', frame=a); o.rotation_euler.z = .5; o.keyframe_insert('rotation_euler', frame=b)
s.render.engine = 'CYCLES'; s.cycles.samples = 32; s.cycles.use_denoising = True
bpy.ops.wm.save_as_mainfile(filepath='build/cut.blend'); print('CHECK shots', SHOTS, 'of', round(shot, 3), 's')
