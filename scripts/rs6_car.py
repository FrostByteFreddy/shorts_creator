"""blender -b --factory-startup --python-exit-code 1 --python scripts/rs6_car.py    black RS6 C6 on chrome wheels -> build/rs6_black.blend (nose at -Y, tyres on z=0)"""
import bpy
from mathutils import Vector
LOW=.035
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='assets/sketchfab/rs6_c6/rs6.glb')
M=bpy.data.materials
def pbr(n,col,rough,metal=0,coat=0,emit=None,es=0,keep=False,mul=None,trans=0,ior=1.5,alpha=1):
    m=M.get(n)
    if not m: print('CHECK missing',n); return
    t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); i=b.inputs
    if not keep:
        for l in list(t.links):
            if l.to_node==b: t.links.remove(l)
        i['Base Color'].default_value=(*col,1); i['Alpha'].default_value=alpha
    i['Roughness'].default_value=rough; i['Metallic'].default_value=metal; i['Coat Weight'].default_value=coat; i['Coat Roughness'].default_value=.02; i['Transmission Weight'].default_value=trans; i['IOR'].default_value=ior
    if emit: i['Emission Color'].default_value=(*emit,1); i['Emission Strength'].default_value=es
    return m,t,b
K=(.0025,.0026,.003)
for n in('body','body_2'): pbr(n,K,.5,0,1)[2].inputs['Specular IOR Level'].default_value=0   # only the clear coat reflects, so black stays black
for n in('black','rubber_trim','wheel_black','solid','frame','bottom','bumper_frame','undercarriage'): pbr(n,(.006,.006,.006),.55)
pbr('plastic2',(.008,.008,.009),.3); pbr('misc',(.006,.006,.007),.25); pbr('weatherstrip',(.006,)*3,.6); pbr('matte_colors',(.006,)*3,.4)
pbr('black_glass',(.002,)*3,.03,0,1)
for n in('material','outer_rim'): pbr(n,(.93,.93,.94),.035,1)          # chrome wheels
pbr('inner_rim',(.55,.55,.56),.16,1)
pbr('tire',(.012,.012,.012),.75)
pbr('rotor',(.45,.45,.46),.28,1)
pbr('chrome',(.9,.9,.9),.05,1)
pbr('window',(.03,.032,.035),.0,0,0,alpha=1); m,t,b=pbr('window',(.02,.022,.025),.0)   # dark tint: thin tinted sheet, no refraction
g=t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.0; tr=t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.09,.095,.1,1); f=t.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.5; x=t.nodes.new('ShaderNodeMixShader')
o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); t.links.new(f.outputs[0],x.inputs[0]); t.links.new(tr.outputs[0],x.inputs[1]); t.links.new(g.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],o.inputs[0])
def clear(n,tint):
    m=M[n]; t=m.node_tree; t.nodes.clear(); g=t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.0; tr=t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*tint,1); f=t.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.45; x=t.nodes.new('ShaderNodeMixShader'); o=t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(f.outputs[0],x.inputs[0]); t.links.new(tr.outputs[0],x.inputs[1]); t.links.new(g.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],o.inputs[0])
clear('glass',(.93,.94,.95))
for n in('mirrorLeft','mirrorRight','mirrorMiddle'): pbr(n,(.9,.9,.9),.0,1)
# rings and window trim black, exhaust tips stay chrome
blk=M['chrome'].copy(); blk.name='chrome_black'; b=next(x for x in blk.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs; b['Base Color'].default_value=(.004,.004,.004,1); b['Metallic'].default_value=0; b['Roughness'].default_value=.12; b['Coat Weight'].default_value=1
for o in bpy.data.objects:
    if o.type=='MESH' and ('bumperFa_chrome' in o.name or 'trunk_chrome' in o.name): o.data.materials[0]=blk
# stand on z=0, body lowered over the wheels
ms=[o for o in bpy.data.objects if o.type=='MESH']; bpy.context.view_layer.update()
for o in ms: w=o.matrix_world.copy(); o.parent=None; o.matrix_world=w
for o in [o for o in bpy.data.objects if o.type!='MESH']: bpy.data.objects.remove(o)
bpy.context.view_layer.update(); W=[o for o in ms if any(k in o.name for k in('wheel_wheel','rotor','caliper'))]
z=min((o.matrix_world@v.co).z for o in W if 'tire_0' in o.name for v in o.data.vertices); col=bpy.data.collections.new('CAR'); bpy.context.scene.collection.children.link(col)
for o in ms:
    o.matrix_world.translation.z+=-z-(0 if o in W else LOW)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
bpy.context.view_layer.update()
for k in('_001_tire_0','tire__tire_0'):
    o=next(o for o in W if o.name.endswith(k)); V=[o.matrix_world@v.co for v in o.data.vertices]; print('CHECK',k,'lowest left/right',[round(min(p.z for p in V if s*p.x>0)*1000,1) for s in(1,-1)],'mm, radius',round((max(p.z for p in V))/2,3))
print('CHECK ground clearance',round(min((o.matrix_world@v.co).z for o in ms if o not in W for v in o.data.vertices),3),'m')
import bmesh
for o in W:                                                               # weld and re-smooth the wheels: chrome shows every facet
    if 'wheel_wheel' not in o.name: continue
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; n0=len(o.data.vertices); bpy.ops.mesh.customdata_custom_splitnormals_clear()
    b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.00015); b.to_mesh(o.data); b.free(); bpy.ops.object.shade_smooth_by_angle(angle=.6 if 'rim_0' in o.name else .7)
    if 'rim_0' in o.name:
        d=o.modifiers.new('WN','WEIGHTED_NORMAL'); d.keep_sharp=True; d.weight=80
    print('CHECK weld',o.name[-24:],n0,'->',len(o.data.vertices))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath='build/rs6_black.blend')
