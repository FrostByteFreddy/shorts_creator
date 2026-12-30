"""Starter: everything that stands in the scene. Replace the cubes with your own -> build/scene.blend"""
import bpy, os
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene


def mat(name, colour, rough=.4):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = rough
    return m


bpy.ops.mesh.primitive_plane_add(size=200); bpy.context.object.name = 'FLOOR'; bpy.context.object.data.materials.append(mat('floor', (.05, .06, .07), .8))
for i, c in enumerate(((.8, .02, .02), (.02, .55, .02), (.02, .06, .9))):           # one subject per shot
    bpy.ops.mesh.primitive_cube_add(location=(i * 20, 0, 1)); o = bpy.context.object; o.name = f'CUBE{i}'; o.data.materials.append(mat(f'cube{i}', c))
    b = o.modifiers.new('B', 'BEVEL'); b.width = .08; b.segments = 3
bpy.ops.object.light_add(type='SUN', rotation=(.7, .2, .5)); bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = .1
s.world = bpy.data.worlds.new('World'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .08, 1)
os.makedirs('build', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath='build/scene.blend'); print('CHECK subjects 3')
