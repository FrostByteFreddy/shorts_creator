"""blender -b build/rs6_ready.blend --python-exit-code 1 --python scripts/rs6_forest.py    snowy forest road around the parked RS6 -> build/rs6_forest.blend
car stands at the origin, nose -Y, it came from +Y. Fresh tyre tracks behind it, older half-filled ones ahead."""
import bpy,math,time
import numpy as np
from mathutils import Vector,Matrix
T0=time.time(); S=bpy.context.scene; rng=np.random.default_rng(6); PH=bpy.path.abspath('//../assets/polyhaven/'); lin=bpy.data.materials
def coll(n): c=bpy.data.collections.new(n); S.collection.children.link(c); return c
ENV,TREES,LIB=coll('GROUND'),coll('TREES'),bpy.data.collections.new('TREE_PARTS')
def vn(x,y,sc,seed):                                                      # smooth value noise 0..1
    g=np.random.default_rng(seed).random((257,257)); x=x/sc+97.3; y=y/sc+61.7; i=np.floor(x).astype(int); j=np.floor(y).astype(int); u=x-i; v=y-j; u=u*u*(3-2*u); v=v*v*(3-2*v); i%=256; j%=256
    return (g[i,j]*(1-u)+g[i+1,j]*u)*(1-v)+(g[i,j+1]*(1-u)+g[i+1,j+1]*u)*v
fbm=lambda x,y,sc,o,seed: sum(vn(x,y,sc/2**k,seed+k)*.5**k for k in range(o))/sum(.5**k for k in range(o))
sst=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
bend=lambda y: np.where(y>9,(np.maximum(y-9,0)**2)*.0060,0)-np.where(y<-12,(np.maximum(-12-y,0)**2)*.0045,0)
def axis(d,step,lim,grow): 
    a=list(np.arange(0,d,step)); st=step
    while a[-1]<lim: st*=grow; a.append(a[-1]+st)
    return np.array(a)
xa=axis(2.7,.018,55,1.045); xs=np.concatenate([-xa[:0:-1],xa]); yf=axis(10,.028,75,1.03); yb=axis(9,.028,60,1.03); ys=np.concatenate([-yb[:0:-1],yf])
X,Y=np.meshgrid(xs,ys,indexing='ij'); U=X; XW=X+bend(Y); a=np.abs(U)          # U = distance from the road centre
def height(U,Y,XW,det=True):
    a=np.abs(U); road=.052+.020*(fbm(XW,Y,.9,3,1)-.5)+.012*(fbm(XW,Y,.16,3,5)-.5); edge=1.95+.35*(fbm(XW*.3,Y,2.2,3,9)-.5)
    bank=sst(edge,edge+.75,a)*(.30+.22*(fbm(XW,Y,1.7,3,13)-.5))+.14*np.exp(-((a-edge-.55)/.42)**2)*(.5+fbm(XW,Y,.5,3,17)); lumps=sst(edge-.25,edge+.3,a)*(1-sst(edge+1.2,edge+2.6,a))*.10*np.maximum(fbm(XW,Y,.22,3,21)-.48,0)*3
    wild=sst(edge+.8,edge+3.5,a)*(.35*(fbm(XW,Y,5,4,25)-.5)+.10*(fbm(XW,Y,1.1,3,29)-.5))+np.maximum(a-9,0)*.035
    h=road+bank+lumps+wild
    def track(h,c,w,floor,m,berm):                                        # pressed groove with a crumbly raised lip
        d=np.abs(U-c)+.010*(vn(U,Y,.05,33)-.5); k=(1-sst(w/2-.012,w/2+.018,d))*m; lip=np.exp(-((d-w/2-.035)/.026)**2)*berm*m*(.45+1.1*vn(U,Y,.09,37)); return h*(1-k)+floor*k+lip
    old=(1-sst(-3.2,-2.2,Y)); oc=.05*np.sin(Y*.23)+.12
    for c in(-.80,.80): h=track(h,c+oc,.25,.026+.012*(fbm(U,Y,.3,3,41)-.5),old*.92,.022)
    for c in(-1.02,.63): h=track(h,c+.10*np.sin(Y*.17+1),.24,.030+.012*(fbm(U,Y,.3,3,43)-.5),sst(2.8,4.2,Y)*.8,.016)
    fresh=sst(-1.60,-1.52,Y)                                               # behind the front tyres
    for c in(-.80,.80): h=track(h,c,.272,.004,fresh,.020)
    # no snow higher than the car's belly
    under=(1-sst(.95,1.1,a))*(1-sst(2.3,2.7,np.abs(Y))); return np.where(under>.5,np.minimum(h,.056),h)
H=height(U,Y,XW); nx,ny=X.shape; co=np.stack([XW,Y,H],-1).reshape(-1,3).astype('f4')
i=np.arange(nx*ny).reshape(nx,ny); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
me=bpy.data.meshes.new('ROAD'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index',q.ravel().astype('i4')); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
at=me.attributes.new('road_u','FLOAT','POINT'); at.data.foreach_set('value',U.ravel().astype('f4')); g=bpy.data.objects.new('ROAD',me); ENV.objects.link(g); print('CHECK ground',len(co),'points, height under tyres',round(float(H[np.argmin(abs(xs-.8)),np.argmin(abs(ys-1.37))]),4))
# ---- snow material: two scans mixed, tyre print in the fresh tracks
def nodes(m): m.use_nodes=True; return m.node_tree
m=bpy.data.materials.new('SNOW'); t=nodes(m); N=t.nodes.new; L=t.links.new; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.62; b.inputs['Specular IOR Level'].default_value=.35
def ma(op,*v,cl=False):
    n=N('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
    for k,x in enumerate(v): (L(x,n.inputs[k]) if hasattr(x,'links') else setattr(n.inputs[k],'default_value',x))
    return n.outputs[0]
def tex(n,scale,cs='Non-Color'):
    i=N('ShaderNodeTexImage'); i.image=bpy.data.images.load(PH+n); i.image.colorspace_settings.name=cs; mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/scale,)*3; L(geo.outputs['Position'],mp.inputs[0]); L(mp.outputs[0],i.inputs[0]); return i.outputs[0]
import glob,os
def mid(n,cs='Non-Color'):                                                 # snow_05 has tractor tracks at its sides: use only the strip between them, mirrored back and forth
    i=N('ShaderNodeTexImage'); i.image=bpy.data.images.load(PH+n); i.image.colorspace_settings.name=cs; cv=N('ShaderNodeCombineXYZ'); L(ma('ADD',.29,ma('MULTIPLY',ma('PINGPONG',ma('DIVIDE',ma('ADD',sx.outputs[0],50.3),1.05),1),.40)),cv.inputs[0]); L(ma('DIVIDE',sx.outputs[1],2.6),cv.inputs[1]); L(cv.outputs[0],i.inputs[0]); return i.outputs[0]
f=lambda d,k: os.path.relpath(glob.glob(PH+d+'/textures/*'+k+'*4k*')[0],PH)
geo=N('ShaderNodeNewGeometry'); sx=N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'],sx.inputs[0]); ru=N('ShaderNodeAttribute'); ru.attribute_name='road_u'; au=ma('ABSOLUTE',ru.outputs['Fac'])
def srgb(n): return 'sRGB'
d2=tex(f('snow_02','_diff'),2.2,'sRGB'); d5=mid(f('snow_05','_diff'),'sRGB'); h2=tex(f('snow_02','_disp'),2.2); h5=mid(f('snow_05','_disp'))
onroad=ma('SUBTRACT',1,ma('MULTIPLY',ma('SUBTRACT',au,1.6),2,cl=True)); hs=lambda c,sat,val: (lambda n:(L(c,n.inputs['Color']),n.inputs['Saturation'].__setattr__('default_value',sat),n.inputs['Value'].__setattr__('default_value',val),n.outputs[0])[-1])(N('ShaderNodeHueSaturation'))
def mix(fac,A,B):
    n=N('ShaderNodeMix'); n.data_type='RGBA'; L(fac,n.inputs[0]) if hasattr(fac,'links') else setattr(n.inputs[0],'default_value',fac)
    for k,v in((6,A),(7,B)): L(v,n.inputs[k]) if hasattr(v,'links') else setattr(n.inputs[k],'default_value',v)
    return n.outputs[2]
clean=mix(.55,hs(d2,.3,1.15),(.80,.83,.87,1)); dirty=mix(.60,hs(d5,.45,1.15),(.70,.73,.77,1)); intr=ma('LESS_THAN',ma('ABSOLUTE',ma('SUBTRACT',au,.80)),.128); fr=ma('GREATER_THAN',sx.outputs[1],-1.5); trk=ma('MULTIPLY',intr,fr)
col=mix(ma('MULTIPLY',onroad,.75),clean,dirty); col=mix(ma('MULTIPLY',trk,.35),col,(.52,.56,.62,1)); L(col,b.inputs['Base Color']); L(ma('SUBTRACT',.66,ma('MULTIPLY',trk,.26)),b.inputs['Roughness'])
wv=lambda v,w: ma('LESS_THAN',ma('PINGPONG',v,.5),w); lon=wv(ma('DIVIDE',ma('SUBTRACT',au,.8),.042),.075); lat=wv(ma('ADD',ma('MULTIPLY',sx.outputs[1],64/(math.tau*.342)),ma('MULTIPLY',au,14)),.13); far=ma('SUBTRACT',1,ma('DIVIDE',ma('ABSOLUTE',sx.outputs[1]),16),cl=True); cdn=N('ShaderNodeCameraData'); near=ma('SUBTRACT',1,ma('DIVIDE',ma('SUBTRACT',cdn.outputs['View Distance'],4.5),4.5,cl=True),cl=True); pr=ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ma('MAXIMUM',lon,lat),trk),far),near)   # fine print fades out where it would shimmer
hh=ma('ADD',ma('ADD',ma('MULTIPLY',h2,.030),ma('MULTIPLY',ma('MULTIPLY',h5,.020),onroad)),ma('MULTIPLY',pr,.008)); nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=170; nz.inputs['Detail'].default_value=4; L(geo.outputs['Position'],nz.inputs['Vector']); hh=ma('ADD',hh,ma('MULTIPLY',nz.outputs[0],.0022)); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=1; bp.inputs['Strength'].default_value=.85; L(hh,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); me.materials.append(m)
SN=bpy.data.materials.new('TREE_SNOW'); t2=nodes(SN); bb=t2.nodes['Principled BSDF'].inputs; bb['Base Color'].default_value=(.82,.85,.90,1); bb['Roughness'].default_value=.7; bb['Specular IOR Level'].default_value=.25
# ---- trees: real firs plus clumps of snow sitting on the upper side of the branches
PARTS=[]
for fn,names in(('fir_tree_01/fir_tree_01_2k.blend',['fir_tree_01_a_LOD0','fir_tree_01_b_LOD0']),('fir_sapling_medium/fir_sapling_medium_2k.blend',['fir_sapling_medium_a_LOD0','fir_sapling_medium_b_LOD0','fir_sapling_medium_c_LOD0'])):
    with bpy.data.libraries.load(PH+fn) as (A,B): B.objects=[n for n in A.objects if n in names]
    for o in B.objects: PARTS.append(o)
v,fc=None,None
import bmesh
bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1); bm.verts.ensure_lookup_table(); IV=np.array([p.co for p in bm.verts]); IF=np.array([[p.index for p in f.verts] for f in bm.faces]); bm.free()
KIT=[]
for o in PARTS:
    me=o.data; n=len(me.polygons); ar=np.empty(n,'f4'); me.polygons.foreach_get('area',ar); no=np.empty(n*3,'f4'); me.polygons.foreach_get('normal',no); no=no.reshape(-1,3); ce=np.empty(n*3,'f4'); me.polygons.foreach_get('center',ce); ce=ce.reshape(-1,3); mi=np.empty(n,'i4'); me.polygons.foreach_get('material_index',mi)
    tw=np.array(['twig' in(x.name if x else '') for x in me.materials])[mi]; top=ce[:,2].max(); big=top>10; w=ar*np.where(tw,1,0)*np.clip(np.abs(no[:,2])-.35,0,1)
    k=42000 if big else 15000; pk=rng.choice(n,k,p=w/w.sum()); P=ce[pk]; r=rng.lognormal(math.log(.036),.45,k).clip(.012,.10)*(1.15 if big else 1); an=rng.random(k)*6.283; ca,sa=np.cos(an),np.sin(an); st=1+rng.random(k)*.9
    J=IV[None]*(1+.42*(rng.random((k,len(IV),1))-.5)); x=J[...,0]*r[:,None]*st[:,None]; y=J[...,1]*r[:,None]; z=J[...,2]*r[:,None]*.40; vv=np.stack([x*ca[:,None]-y*sa[:,None],x*sa[:,None]+y*ca[:,None],z+r[:,None]*.18],-1)+P[:,None]; ff=(IF[None]+np.arange(k)[:,None,None]*len(IV)).reshape(-1,3)
    sm=bpy.data.meshes.new(o.name+'_snow'); sm.vertices.add(k*len(IV)); sm.vertices.foreach_set('co',vv.astype('f4').ravel()); sm.loops.add(ff.size); sm.loops.foreach_set('vertex_index',ff.ravel().astype('i4')); sm.polygons.add(len(ff)); sm.polygons.foreach_set('loop_start',np.arange(0,ff.size,3,dtype='i4')); sm.update(calc_edges=True); sm.polygons.foreach_set('use_smooth',np.ones(len(ff),bool)); sm.materials.append(SN)
    c=bpy.data.collections.new('K_'+o.name); so=bpy.data.objects.new(sm.name,sm); o.location=(0,0,0); c.objects.link(o); c.objects.link(so); KIT.append((c,big,top)); print('CHECK tree',o.name,n,'faces, twig share',round(float(tw.mean()),2),'snow',len(ff))
for m in bpy.data.materials:                                                # powder on every upward side of needles and bark
    if not m.name.startswith('fir_') or not m.node_tree: continue
    t=m.node_tree; pb=[n for n in t.nodes if n.type=='BSDF_PRINCIPLED']
    for b in pb:
        N=t.nodes.new; L=t.links.new; g=N('ShaderNodeNewGeometry'); s=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],s.inputs[0]); nn=N('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=3.5; nn.inputs['Detail'].default_value=5; L(g.outputs['Position'],nn.inputs['Vector']); a1=ma('ADD',ma('ABSOLUTE',s.outputs[2]) if 'twig' in m.name else s.outputs[2],ma('MULTIPLY',ma('SUBTRACT',nn.outputs[0],.5),1.1)); fac=ma('MULTIPLY',ma('SUBTRACT',a1,.42),2.6,cl=True); fac=ma('MULTIPLY',fac,.82); src=b.inputs['Base Color'].links[0].from_socket; dk=N('ShaderNodeHueSaturation'); dk.inputs['Value'].default_value=.62; dk.inputs['Saturation'].default_value=.75; L(src,dk.inputs['Color']); L(mix(fac,dk.outputs[0],(.80,.84,.89,1)),b.inputs['Base Color'])
pts=[]
def put(kind,u,y,s):
    x=float(u+bend(np.array(y))); 
    for a_,b_,r_ in pts:
        if (a_-x)**2+(b_-y)**2<((r_+(1.55 if kind else 1.1))*.8)**2: return
    c=[k for k in KIT if k[1]==kind]; c=c[rng.integers(len(c))]; h=float(height(np.array([[u]]),np.array([[y]]),np.array([[x]]))[0,0]); e=bpy.data.objects.new('T',None); e.instance_type='COLLECTION'; e.instance_collection=c[0]; e.empty_display_size=.3; e.location=(x,y,h-.12); e.rotation_euler=(rng.normal(0,.02),rng.normal(0,.02),rng.random()*6.283); e.scale=(s,)*3; TREES.objects.link(e); pts.append((x,y,1.55 if kind else 1.1))
for y in np.arange(-52,66,2.1):
    for sd in(1,-1):
        if rng.random()<.42: put(False,sd*(3.7+rng.random()*1.6),y+rng.random()*1.5,.40+rng.random()*.38)
for _ in range(1500):
    y=rng.uniform(-55,70); d=4.9+rng.random()**1.5*28; put(rng.random()<.80,rng.choice((1,-1))*d,y,rng.uniform(.8,1.25) if d>6 else rng.uniform(.75,1.0))
print('CHECK trees',len(TREES.objects),'closest to road centre',round(min(abs(x-float(bend(np.array(y)))) for x,y,_ in pts),2),'m')
# ---- light powder lying on the car
for n in('body','window','black_glass','plastic2'):
    m=bpy.data.materials[n]; t=m.node_tree; N=t.nodes.new; L=t.links.new; o=next(q for q in t.nodes if q.type=='OUTPUT_MATERIAL' and q.inputs[0].links); src=o.inputs[0].links[0].from_socket; g=N('ShaderNodeNewGeometry'); s=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],s.inputs[0]); z=ma('MULTIPLY',ma('SUBTRACT',s.outputs[2],.84),7,cl=True)
    big=N('ShaderNodeTexNoise'); big.inputs['Scale'].default_value=2.6; big.inputs['Detail'].default_value=4; L(g.outputs['Position'],big.inputs['Vector']); fine=N('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value=800; fine.inputs['Detail'].default_value=3; L(g.outputs['Position'],fine.inputs['Vector'])
    k=ma('ADD',ma('MULTIPLY',ma('SUBTRACT',big.outputs[0],.5),.8),fine.outputs[0]); fac=ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',k,.44),5,cl=True),z),.10); d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.82,.85,.9,1); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.004; L(k,bp.inputs['Height']); L(bp.outputs[0],d.inputs['Normal']); mx=N('ShaderNodeMixShader'); L(fac,mx.inputs[0]); L(src,mx.inputs[1]); L(d.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0])
# ---- evening sky, thin mist, soft light along the car
w=bpy.data.worlds.new('EVENING'); S.world=w; w.use_nodes=True; t=w.node_tree; e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(glob.glob(PH+'rural_winter_roadside/*4k*')[0]); hv=t.nodes.new('ShaderNodeHueSaturation'); hv.inputs['Saturation'].default_value=.8; tn=t.nodes.new('ShaderNodeMix'); tn.data_type='RGBA'; tn.blend_type='MULTIPLY'; tn.inputs[0].default_value=1; tn.inputs[7].default_value=(.74,.86,1.06,1); bg=t.nodes['Background']; t.links.new(e.outputs[0],hv.inputs['Color']); t.links.new(hv.outputs[0],tn.inputs[6]); t.links.new(tn.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.72
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,5,9)); fog=bpy.context.object; fog.name='MIST'; fog.scale=(110,140,20); m=bpy.data.materials.new('MIST'); m.use_nodes=True; t=m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); vs=t.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value=(.86,.92,1,1); vs.inputs['Density'].default_value=.008; vs.inputs['Anisotropy'].default_value=.45; t.links.new(vs.outputs[0],t.nodes['Material Output'].inputs['Volume']); fog.data.materials.append(m)
def area(n,loc,to,sx,sy,W,col):
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=W; l.color=col; o=bpy.data.objects.new(n,l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_volume_scatter=False; o.light_linking.receiver_collection=bpy.data.collections['CAR']
area('SIDE_L',(7.5,0,3.6),(0,0,.7),10,1.3,260,(.70,.82,1)); area('SIDE_R',(-7.5,0,3.6),(0,0,.7),10,1.3,180,(.70,.82,1))
for sd in(1,-1):                                                          # full beam on the snow, only a faint one in the mist, otherwise the haze greys out the black nose
    q=bpy.data.objects[f'HEADSPOT_{sd}']; q.visible_volume_scatter=False; h=q.copy(); h.data=q.data.copy(); h.name=f'HEADBEAM_{sd}'; h.data.energy=q.data.energy*.13; h.visible_volume_scatter=True; h.visible_diffuse=False; h.visible_glossy=False; bpy.data.collections['CAR'].objects.link(h)
# ---- falling flakes (frozen here, they move in the animation)
k=9000; P=np.stack([rng.uniform(-9,9,k),rng.uniform(-10,14,k),rng.uniform(.1,8,k)],-1); keep=~((np.abs(P[:,0])<1.05)&(np.abs(P[:,1])<2.55)&(P[:,2]<1.5)); P=P[keep]; k=len(P); r=rng.uniform(.003,.0075,k); O=IV; F=IF; sm=bpy.data.meshes.new('FLAKES'); sm.from_pydata((O[None]*r[:,None,None]+P[:,None]).reshape(-1,3).tolist(),[],(F[None]+np.arange(k)[:,None,None]*len(O)).reshape(-1,3).tolist()); sm.polygons.foreach_set('use_smooth',np.ones(len(sm.polygons),bool)); sm.materials.append(SN); ENV.objects.link(bpy.data.objects.new('FLAKES',sm))
S.render.engine='CYCLES'; c=S.cycles; c.device='GPU'; c.samples=96; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_light_tree=False; c.transparent_max_bounces=24; c.max_bounces=6; c.volume_bounces=0; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.45; S.render.resolution_x=1080; S.render.resolution_y=1920
bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
bpy.ops.wm.save_as_mainfile(filepath='build/rs6_forest.blend'); print('CHECK saved after',round(time.time()-T0),'s')
