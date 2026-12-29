"""blender -b build/rs6_black.blend --python-exit-code 1 --python scripts/rs6_detail.py    plates, tyre tread with snow, working lamps -> build/rs6_ready.blend"""
import bpy,bmesh,math
from mathutils import Matrix,Vector
C=bpy.data.collections['CAR']
import numpy as np
def mat(n,col,rough,coat=0,metal=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(*col,1); b['Roughness'].default_value=rough; b['Coat Weight'].default_value=coat; b['Metallic'].default_value=metal; return m
FR=mat('PLATE_FRAME',(.006,)*3,.28,.3)
def add(o,M): C.objects.link(o); o.matrix_world=M@o.matrix_world; return o
def plate(tag,w,h,M):                                                       # pressed sheet: the relief is real geometry, colour from scripts/swiss_plate.py
    Z=np.load(f'assets/rs6/plate_{tag}_h.npy'); H,W=Z.shape; x=((np.arange(W)+.5)/W-.5)*w; y=((np.arange(H)+.5)/H-.5)*h; X,Y=np.meshgrid(x,y); co=np.stack([X,Y,Z*.0024],-1).reshape(-1,3).astype('f4'); i=np.arange(W*H).reshape(H,W); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    c=co[q[:,0],:2]; rad=.009; d=np.maximum(np.abs(c)-np.array([w/2-rad,h/2-rad]),0); q=q[np.hypot(d[:,0],d[:,1])<rad]
    me=bpy.data.meshes.new('PLATE_'+tag); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index',q.ravel().astype('i4')); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    m=mat('PLATE_'+tag,(1,1,1),.34,.55); t=m.node_tree; N=t.nodes.new; L=t.links.new; b=t.nodes['Principled BSDF'].inputs; b['Coat Roughness'].default_value=.12; im=N('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'//../assets/rs6/plate_{tag}.png'); im.interpolation='Cubic'; mu=N('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; L(im.outputs[0],mu.inputs[6])
    g=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=8; n.inputs['Roughness'].default_value=.7; L(g.outputs['Object'],n.inputs['Vector']); rp=N('ShaderNodeMapRange'); rp.inputs[1].default_value=.35; rp.inputs[2].default_value=.75; rp.inputs[3].default_value=.86; rp.inputs[4].default_value=.62; L(n.outputs[0],rp.inputs[0]); gy,gx=np.gradient(Z); sl=np.hypot(gx,gy); at=me.attributes.new('edge','FLOAT','POINT'); at.data.foreach_set('value',np.clip(sl/sl.max(),0,1).astype('f4').ravel()); ea=N('ShaderNodeAttribute'); ea.attribute_name='edge'; em=N('ShaderNodeMath'); em.operation='MULTIPLY_ADD'; L(ea.outputs['Fac'],em.inputs[0]); em.inputs[1].default_value=-.42; em.inputs[2].default_value=1; e2=N('ShaderNodeMath'); e2.operation='MULTIPLY'; L(rp.outputs[0],e2.inputs[0]); L(em.outputs[0],e2.inputs[1]); L(e2.outputs[0],mu.inputs[7]); L(mu.outputs[2],b['Base Color']); assert b['Base Color'].links,'plate has no colour'   # grime collects along the pressed edges    # thin road film
    v=N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=1600; L(g.outputs['Object'],v.inputs['Vector']); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0002; bp.inputs['Strength'].default_value=.12; L(v.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b['Normal'])   # reflective foil grain
    uv=me.uv_layers.new(); uv.data.foreach_set('uv',(co[q.ravel(),:2]/np.array([w,h])+.5).astype('f4').ravel()); chk=np.empty(len(q)*8,'f4'); me.uv_layers[0].data.foreach_get('uv',chk); assert chk.max()>.95 and chk.min()<.05,'plate colours not mapped'; me.materials.append(m); add(bpy.data.objects.new('PLATE_'+tag,me),M)
    cu=bpy.data.curves.new('PLATE_FRAME_'+tag,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0042; cu.bevel_resolution=5; s=cu.splines.new('POLY'); rr=.012; hw,hh=w/2+.0015,h/2+.0015; P=[(sx*(hw-rr)+rr*math.cos(a),sy*(hh-rr)+rr*math.sin(a)) for sx,sy,a0 in((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)) for a in [(a0+i/10)*math.pi/2 for i in range(11)]]; s.points.add(len(P)-1); s.use_cyclic_u=True
    for p,(px,py) in zip(s.points,P): p.co=(px,py,.0004,1)
    cu.materials.append(FR); add(bpy.data.objects.new('PLATE_FRAME_'+tag,cu),M); print('CHECK plate',tag,len(q),'faces, relief',round(float(co[:,2].max())*1000,2),'mm')
R=Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))                         # local X to the car's -X, Y up, face to +Y (rear)
plate('rear',.5,.11,Matrix.Translation((0,2.324,.806))@Matrix.Rotation(math.atan(.29),4,'X')@R)
F=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
plate('front',.3,.08,Matrix.Translation((0,-2.458,.375))@F)
# ---- tyres: grooves, blocks and packed snow, all from the position on the wheel
o=[o for o in C.objects if o.name.endswith('tire_0')]; ty=[sum((v.y for v in(p.matrix_world@Vector(c) for c in p.bound_box)))/8 for p in o]; ty.sort(); print('CHECK axles y',[round(y,3) for y in ty])
m=bpy.data.materials['tire']; t=m.node_tree; N=t.nodes.new; L=t.links.new
b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); g=N('ShaderNodeNewGeometry'); x=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],x.inputs[0])
def ma(op,a,b_=None,c=None):
    n=N('ShaderNodeMath'); n.operation=op
    for i,v in enumerate((a,b_,c)):
        if v is None: continue
        if hasattr(v,'links'): L(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]
yc=ma('ADD',ma('MULTIPLY',ma('GREATER_THAN',x.outputs[1],0),ty[1]-ty[0]),ty[0]); dy=ma('SUBTRACT',x.outputs[1],yc); dz=ma('SUBTRACT',x.outputs[2],.342); r=ma('SQRT',ma('ADD',ma('MULTIPLY',dy,dy),ma('MULTIPLY',dz,dz))); an=ma('ARCTAN2',dz,dy); ax=ma('ABSOLUTE',x.outputs[0])
tread=ma('SMOOTH_MIN',ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',r,.327),0),160),1,.1); wave=lambda f,w: ma('LESS_THAN',ma('PINGPONG',f,.5),w)
lon=wave(ma('DIVIDE',ma('SUBTRACT',ax,.8),.042),.075); lat=wave(ma('ADD',ma('MULTIPLY',an,64/math.tau),ma('MULTIPLY',ax,14)),.11); gro=ma('MULTIPLY',ma('MAXIMUM',lon,lat),tread)
rib=ma('MULTIPLY',ma('LESS_THAN',ma('ABSOLUTE',ma('SUBTRACT',r,.300)),.012),wave(ma('MULTIPLY',an,150/math.tau),.2)); ring=ma('ADD',ma('LESS_THAN',ma('ABSOLUTE',ma('SUBTRACT',r,.284)),.0012),ma('LESS_THAN',ma('ABSOLUTE',ma('SUBTRACT',r,.316)),.0012))
hgt=ma('ADD',ma('SUBTRACT',ma('MULTIPLY',ring,.12),ma('MULTIPLY',gro,1)),ma('MULTIPLY',rib,.06)); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.006; bp.inputs['Strength'].default_value=.9; L(hgt,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=38; nz.inputs['Detail'].default_value=6; L(g.outputs['Position'],nz.inputs['Vector']); nn=nz.outputs[0]
sn=ma('MULTIPLY',gro,ma('GREATER_THAN',nn,.40)); dust=ma('MULTIPLY',ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',r,.305),0),20),ma('MINIMUM',ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',nn,.52),0),9),1)); cov=ma('MINIMUM',ma('ADD',ma('MULTIPLY',sn,.9),dust),.95)
mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(cov,mx.inputs[0]); mx.inputs[6].default_value=(.012,.012,.012,1); mx.inputs[7].default_value=(.78,.81,.85,1)
for l in list(b.inputs['Base Color'].links): t.links.remove(l)
L(mx.outputs[2],b.inputs['Base Color'])
# ---- lamps: strengths sit in value nodes HEAD / TAIL so they can be animated
def lamp(n,col,s,tag):
    m=bpy.data.materials[n]; t=m.node_tree; b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED').inputs; v=t.nodes.new('ShaderNodeValue'); v.name=tag; v.outputs[0].default_value=s; im=next((q for q in t.nodes if q.type=='TEX_IMAGE'),None); b['Emission Color'].default_value=(*col,1)
    if im and tag=='TAIL': h=t.nodes.new('ShaderNodeRGBToBW'); mu=t.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; t.links.new(im.outputs[0],h.inputs[0]); t.links.new(h.outputs[0],mu.inputs[0]); t.links.new(v.outputs[0],mu.inputs[1]); t.links.new(mu.outputs[0],b['Emission Strength'])
    else: t.links.new(v.outputs[0],b['Emission Strength'])
lamp('head_light',(1,.93,.82),55,'HEAD'); lamp('tail_light_lod0',(1,.014,.001),14,'TAIL')
# xenon: clear glass lens with a small hot core and a faint cool rim, never one flat white disc
import numpy as np
def nd(t,k,**kw):
    n=t.nodes.new(k); [setattr(n,a,v) for a,v in kw.items()]; return n
def mth(t,op,*v):
    n=nd(t,'ShaderNodeMath',operation=op)
    for i,x in enumerate(v): (t.links.new(x,n.inputs[i]) if hasattr(x,'links') else setattr(n.inputs[i],'default_value',x))
    return n.outputs[0]
bell=lambda t,d,r: mth(t,'EXPONENT',mth(t,'MULTIPLY',mth(t,'POWER',mth(t,'DIVIDE',d,r),2.),-1.))
t=bpy.data.materials['head_light'].node_tree; L=t.links.new; b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED').inputs; v=t.nodes['HEAD'].outputs[0]; g=nd(t,'ShaderNodeNewGeometry'); ab=nd(t,'ShaderNodeVectorMath',operation='ABSOLUTE'); L(g.outputs['Position'],ab.inputs[0]); ds=nd(t,'ShaderNodeVectorMath',operation='DISTANCE'); ds.inputs[1].default_value=(.648,2.076,.636); L(ab.outputs[0],ds.inputs[0]); d=ds.outputs['Value']
core=bell(t,d,.0075); st=mth(t,'ADD',mth(t,'MULTIPLY',core,3.),mth(t,'ADD',mth(t,'MULTIPLY',bell(t,d,.017),.022),.0015)); L(mth(t,'MULTIPLY',v,st),b['Emission Strength']); mx=nd(t,'ShaderNodeMix',data_type='RGBA'); L(core,mx.inputs[0]); mx.inputs[6].default_value=(.62,.80,1,1); mx.inputs[7].default_value=(1,.96,.90,1); L(mx.outputs[2],b['Emission Color'])
for l in list(b['Base Color'].links): t.links.remove(l)
b['Base Color'].default_value=(.03,.035,.045,1); b['Roughness'].default_value=.04; b['Coat Weight'].default_value=1
# ten LEDs per side: pin-point light, the cup around it glows from the inside out
def isl(o):
    me=o.data; P=np.array([o.matrix_world@q.co for q in me.vertices]); par=list(range(len(P)))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    ky={}
    for i,q in enumerate(np.round(P,4)): par[f(i)]=f(ky.setdefault(tuple(q),i))
    for e in me.edges: par[f(e.vertices[0])]=f(e.vertices[1])
    gr={}
    for i in range(len(P)): gr.setdefault(f(i),[]).append(i)
    return P,list(gr.values())
dm=bpy.data.materials.new('DRL_LED'); dm.use_nodes=True; v=nd(dm.node_tree,'ShaderNodeValue'); v.name='HEAD'; v.outputs[0].default_value=170; b=dm.node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value=(.90,.95,1,1); dm.node_tree.links.new(v.outputs[0],b['Emission Strength'])
cm=bpy.data.materials.new('DRL_CUP'); cm.use_nodes=True; t=cm.node_tree; b=t.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(.75,.78,.82,1); b['Metallic'].default_value=1; b['Roughness'].default_value=.22; b['Emission Color'].default_value=(.86,.93,1,1); v=nd(t,'ShaderNodeValue'); v.name='HEAD'; v.outputs[0].default_value=4.2; at=nd(t,'ShaderNodeAttribute',attribute_name='led_d'); dd=at.outputs['Fac']; t.links.new(mth(t,'MULTIPLY',v.outputs[0],mth(t,'ADD',bell(t,dd,.0085),mth(t,'MULTIPLY',bell(t,dd,.022),.16))),b['Emission Strength'])
for side in 'LR':
    o=next(o for o in C.all_objects if f'headlight{side}_reflector__' in o.name); me=o.data; P,gr=isl(o); cups=[c for c in gr if len(c)==74]; assert len(cups)==10,len(cups); lm=bpy.data.meshes.new('DRL'); bm=bmesh.new(); D=np.full(len(P),9.); me.materials.append(cm); k=len(me.materials)-1; own=np.zeros(len(P),bool)
    for c in cups:
        lo,hi=P[c].min(0),P[c].max(0); ce=(lo+hi)/2; ce[1]=lo[1]+(hi[1]-lo[1])*.55; D[c]=np.linalg.norm((P[c]-ce)*(1,.6,1),axis=1); own[c]=True; bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=.0024,matrix=Matrix.Translation(ce))
    for q in me.polygons:
        if own[q.vertices[0]]: q.material_index=k
    me.attributes.new('led_d','FLOAT','POINT').data.foreach_set('value',D.astype('f4'))
    for q in bm.faces: q.smooth=True
    bm.to_mesh(lm); bm.free(); lm.materials.append(dm); C.objects.link(bpy.data.objects.new(f'DRL_{side}',lm))
    o=next(o for o in C.all_objects if f'headlight{side}_detail_glass_clear__' in o.name); P,gr=isl(o); bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); kill=[bm.verts[i] for c in gr if len(c)<=5 for i in c]; bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(o.data); bm.free()      # slanted lines in front of the lamp, the real glass is clear
print('CHECK plate and LEDs: 2 x 10 LEDs')
for s in(1,-1):
    l=bpy.data.lights.new('HEADSPOT','SPOT'); l.energy=420; l.color=(1,.90,.74); l.spot_size=math.radians(62); l.spot_blend=1; l.shadow_soft_size=.03; q=bpy.data.objects.new(f'HEADSPOT_{s}',l); C.objects.link(q); q.location=(s*.645,-2.24,.635); q.rotation_euler=(math.radians(-83),0,0); q.visible_glossy=False
    l=bpy.data.lights.new('TAILGLOW','AREA'); l.energy=2.5; l.color=(1,.012,.004); l.shape='RECTANGLE'; l.size=.42; l.size_y=.16; l.spread=math.radians(170); q=bpy.data.objects.new(f'TAILGLOW_{s}',l); C.objects.link(q); q.location=(s*.6,2.40,.80); q.rotation_euler=(math.radians(70),0,0); q.visible_camera=False; q.visible_glossy=False
pc=bpy.data.collections.new('PLATES'); [pc.objects.link(o) for o in C.objects if o.name.startswith('PLATE_')]
def pl(n,loc,to,W,col,sx,sy):                                               # small lamps that only light the plates, from above, so the relief shows
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=W; l.color=col; o=bpy.data.objects.new(n,l); C.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_volume_scatter=False; o.light_linking.receiver_collection=pc; o.light_linking.blocker_collection=pc
for sd in(1,-1): pl(f'PLATELAMP_{sd}',(sd*.10,2.352,.905),(sd*.10,2.318,.79),.05,(1,.95,.86),.035,.012)
pl('PLATE_FRONT_SKY',(.25,-2.75,.95),(0,-2.46,.375),1.0,(.78,.87,1),.25,.08)
no=bpy.data.collections.new('NOT_BY_HEADLIGHTS'); no.children.link(C)       # the beam starts at the lens, it must not light the bumper
for s in(1,-1): q=bpy.data.objects[f'HEADSPOT_{s}']; q.light_linking.receiver_collection=no; q.light_linking.blocker_collection=no
for k in no.collection_children: k.light_linking.link_state='EXCLUDE'
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath='build/rs6_ready.blend')
