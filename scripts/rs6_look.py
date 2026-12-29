"""blender -b build/rs6_anim.blend --python-exit-code 1 --python scripts/rs6_look.py -- [key=value ..]    evening light, low fog -> build/rs6_final.blend"""
import bpy,sys,math
from mathutils import Vector as V
S=bpy.context.scene; ob=bpy.data.objects; P=dict(sky=.42,glow=.34,fog=.015,low=.075,side=1.0,beam=.10,front=.6,flake=.10)
for a in sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []: k,v=a.split('='); assert k in P; P[k]=float(v)
# sky: deep blue, a last warm strip low over the road the car looks down (-Y)
t=S.world.node_tree; bg=t.nodes['Background']; mx=bg.inputs[0].links[0].from_node; mx.inputs[7].default_value=(.60,.76,1.04,1); bg.inputs[1].default_value=P['sky']; N=t.nodes.new; L=t.links.new
def ma(op,*v,cl=False):
    n=N('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
    for i,x in enumerate(v): (L(x,n.inputs[i]) if hasattr(x,'links') else setattr(n.inputs[i],'default_value',x))
    return n.outputs[0]
tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],sx.inputs[0]); up=ma('POWER',ma('SUBTRACT',1,ma('DIVIDE',ma('ABSOLUTE',sx.outputs[2]),.42),cl=True),2.2); az=ma('POWER',ma('MULTIPLY',ma('SUBTRACT',0,sx.outputs[1]),1,cl=True),3); w=N('ShaderNodeEmission') if 0 else N('ShaderNodeBackground'); w.inputs[0].default_value=(1,.52,.33,1); L(ma('MULTIPLY',ma('MULTIPLY',up,az),P['glow']),w.inputs[1]); ad=N('ShaderNodeAddShader'); L(bg.outputs[0],ad.inputs[0]); L(w.outputs[0],ad.inputs[1]); out=next(n for n in t.nodes if n.type=='OUTPUT_WORLD'); L(ad.outputs[0],out.inputs[0])
# fog: even haze plus stacked thin layers near the ground (even density = fast to render)
ob['MIST'].data.materials[0].node_tree.nodes['Volume Scatter' if 'Volume Scatter' in ob['MIST'].data.materials[0].node_tree.nodes else 'Scatter Volume'].inputs['Density'].default_value=P['fog']
for i,(h,d) in enumerate(((.55,.30),(1.05,.30),(1.8,.25),(3.0,.15))):
    m=ob['MIST'].data.materials[0].copy(); m.name=f'FOG_{i}'; next(n for n in m.node_tree.nodes if n.type=='VOLUME_SCATTER').inputs['Density'].default_value=P['low']*d
    o=ob['MIST'].copy(); o.data=ob['MIST'].data.copy(); o.data.materials[0]=m; o.name=f'FOG_{i}'; o.scale=(108-i,138-i,h+3); o.location=(0,5,(h-3)/2); S.collection.objects.link(o)
def scale(o,k):
    d=o.data; d.energy*=k
    if d.animation_data:
        for l in d.animation_data.action.layers:
            for s in l.strips:
                for cb in s.channelbags:
                    for c in cb.fcurves:
                        if c.data_path=='energy':
                            for q in c.keyframe_points: q.co.y*=k
                            c.update()
for o in list(ob):
    if o.type!='LIGHT': continue
    if o.name.startswith('SIDE_'): scale(o,P['side'])
    if o.name.startswith('HEADBEAM'): scale(o,P['beam'])
    if o.name=='PLATE_FRONT_SKY': scale(o,P['front'])
    if o.name.startswith(('HEADSPOT','HEADBEAM')): o.data.color=(1,.88,.72); o.data.spot_size=math.radians(104 if 'SPOT' in o.name else 62)
def helper(n,at,to,W,f0,f1):                                               # soft light for two dark close-ups, steady through the shot, only on the car
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=1.6; l.size_y=.45; l.color=(.74,.85,1); o=ob.new(n,l); S.collection.objects.link(o); o.location=at; o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_volume_scatter=False; o.light_linking.receiver_collection=bpy.data.collections['CAR']
    for f,x in((1,0.),(f0,W),(f1,0.)): l.energy=x; l.keyframe_insert('energy',frame=f)
    for y in l.animation_data.action.layers:
        for s in y.strips:
            for cb in s.channelbags:
                for c in cb.fcurves:
                    for k in c.keyframe_points: k.interpolation='CONSTANT'
mk=sorted(S.timeline_markers,key=lambda m:m.frame); rng_=lambda n:next((m.frame,mk[i+1].frame) for i,m in enumerate(mk) if n in m.name)
helper('H_FRONT',(0,-7.5,5.2),(0,-2.3,.45),130,2,751); helper('H_BADGE',(-1.7,-4.1,1.7),(-.2,-2.4,.55),60,*rng_('Badge'))
for n_ in('SIDE_L','SIDE_R'):                                              # their mirror image is too hard in these two shots
    l=ob[n_].data; e=l.energy; ks=[(1,e)]+[k for t_,m in(('WheelF',.35),('Exhaust',.12)) for k in((rng_(t_)[0],e*m),(rng_(t_)[1],e))]
    for f,x in ks: l.energy=x; l.keyframe_insert('energy',frame=f)
    for y in l.animation_data.action.layers:
        for s_ in y.strips:
            for cb in s_.channelbags:
                for c in cb.fcurves:
                    for k in c.keyframe_points: k.interpolation='CONSTANT'
ob['H_FRONT'].data.size=6; ob['H_FRONT'].data.size_y=2.2
nl=bpy.data.collections.new('CAR_NO_LAMPS'); [nl.objects.link(o) for o in bpy.data.collections['CAR'].all_objects if o.type!='LIGHT' and 'headlight' not in o.name and 'glassLHL' not in o.name and 'glassRHL' not in o.name]
for n_ in('SIDE_L','SIDE_R','H_BADGE','H_FRONT'): ob[n_].light_linking.receiver_collection=nl                                  # no white softbox patches on the lamp glass
for n_ in('SIDE_L','SIDE_R','H_BADGE','H_FRONT'):                                      # soft-edged light: its mirror image in the paint fades out instead of being a white card
    l=ob[n_].data; l.use_nodes=True; t=l.node_tree; em=next(q for q in t.nodes if q.type=='EMISSION'); ge=t.nodes.new('ShaderNodeNewGeometry'); sx=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(ge.outputs['Parametric'],sx.inputs[0])
    def mm(op,a,b=0.):
        q=t.nodes.new('ShaderNodeMath'); q.operation=op
        for i_,x_ in enumerate((a,b)): (t.links.new(x_,q.inputs[i_]) if hasattr(x_,'links') else setattr(q.inputs[i_],'default_value',x_))
        return q.outputs[0]
    e1,e2=(mm('MULTIPLY',mm('MULTIPLY',x_,mm('SUBTRACT',1.,x_)),4.) for x_ in(sx.outputs[0],sx.outputs[1])); t.links.new(mm('MULTIPLY',mm('POWER',mm('MULTIPLY',e1,e2),1.6),1.5),em.inputs['Strength'])
for s_ in(1,-1):                                                           # weak wide spill of the lamps onto the snow right in front of the car
    h=ob[f'HEADSPOT_{s_}'].copy(); h.data=h.data.copy(); h.data.animation_data.action=h.data.animation_data.action.copy(); h.name=f'HEADSPILL_{s_}'; h.data.spot_size=math.radians(165); h.data.spot_blend=1; h.rotation_euler.x+=math.radians(38); bpy.data.collections['CAR'].objects.link(h); scale(h,.012)
for m_ in bpy.data.materials:                                                # winter dirt: salt film on the chrome, fine snow spray low on the paint
    if not m_.node_tree: continue
    b=next((q for q in m_.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None); t=m_.node_tree
    if b and m_.name in('material','outer_rim','inner_rim','body','plastic2'):
        ge=t.nodes.new('ShaderNodeNewGeometry'); no=t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=14; no.inputs['Detail'].default_value=8; no.inputs['Roughness'].default_value=.7; t.links.new(ge.outputs['Position'],no.inputs['Vector'])
        if m_.name in('body','plastic2'):
            o=next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL' and q.inputs[0].links); src=o.inputs[0].links[0].from_socket; sx=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(ge.outputs['Position'],sx.inputs[0]); lo=mm('MAXIMUM',mm('DIVIDE',mm('SUBTRACT',.46,sx.outputs[2]),.34),0.); f_=mm('MINIMUM',mm('MULTIPLY',mm('POWER',lo,1.7),mm('MULTIPLY',mm('MAXIMUM',mm('SUBTRACT',no.outputs[0],.36),0.),1.5)),.30); d=t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.62,.65,.69,1); x=t.nodes.new('ShaderNodeMixShader'); t.links.new(f_,x.inputs[0]); t.links.new(src,x.inputs[1]); t.links.new(d.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],o.inputs[0])
        else:
            mr=t.nodes.new('ShaderNodeMapRange'); t.links.new(no.outputs[0],mr.inputs[0]); [setattr(mr.inputs[k_],'default_value',v_) for k_,v_ in((1,.38),(2,.72),(3,.025),(4,.16))]; t.links.new(mr.outputs[0],b.inputs['Roughness'])
for s_ in(1,-1): q=ob[f'TAILGLOW_{s_}']; q.data.color=(1,.002,0); q.data.spread=math.radians(100); q.rotation_euler.x=math.radians(42); scale(q,.33)
g=bpy.data.node_groups.new('GLOW','CompositorNodeTree'); g.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); rl=g.nodes.new('CompositorNodeRLayers'); go_=g.nodes.new('NodeGroupOutput'); gl=g.nodes.new('CompositorNodeGlare')
for k_,v_ in(('Type','Bloom'),('Quality','High'),('Threshold',3.),('Smoothness',.4),('Strength',.32),('Size',.42),('Saturation',1.),('Clamp',True),('Maximum',45.)): gl.inputs[k_].default_value=v_
g.links.new(rl.outputs[0],gl.inputs['Image']); g.links.new(gl.outputs[0],go_.inputs[0]); S.compositing_node_group=g; S.render.use_compositing=True
c=S.cycles; c.samples=48; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_light_tree=False; c.max_bounces=5; c.volume_bounces=0; c.denoiser='OPTIX' if 0 else 'OPENIMAGEDENOISE'; c.denoising_use_gpu=True; S.render.use_persistent_data=True
bpy.ops.wm.save_as_mainfile(filepath='build/rs6_final.blend'); print('CHECK look saved',P)
