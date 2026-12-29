"""blender -b build/rs6_anim.blend --python-exit-code 1 --python scripts/rs6_snow.py    snow as real geometry: fine ground with pressed tread, loose lumps, grains on the car, crystal flakes -> build/rs6_snow.blend"""
import bpy,bmesh,math,time,numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
SHEET=0      # 1 = closed layer of snow on the car (rejected 30 Dec: car should stay black), 0 = light dusting only
T0=time.time(); S=bpy.context.scene; ob=bpy.data.objects; rng=np.random.default_rng(11)
src=open('scripts/rs6_forest.py').read(); i=src.index('def vn('); j=src.index('def axis('); exec(src[i:j]); i=src.index('def height('); j=src.index('H=height('); exec(src[i:j].replace('*.10*np.maximum','*.025*np.maximum'))      # same road shape as before, without the cloth-like folds
def grid(d,step,lim,grow,cap):
    a=[0.]; st=step
    while a[-1]<lim: st=step if a[-1]<d else min(st*grow,cap); a.append(a[-1]+st)
    return np.array(a)
xa=grid(1.25,.0045,55,1.022,1.2); xs=np.concatenate([-xa[:0:-1],xa]); yf=grid(12.5,.0055,75,1.03,1.5); yb=grid(12.0,.0055,60,1.03,1.5); ys=np.concatenate([-yb[:0:-1],yf]); nx,ny=len(xs),len(ys); print('CHECK grid',nx,ny,round(nx*ny/1e6,1),'M points',flush=True)
def fine(U,Y,XW):
    H=height(U,Y,XW).astype('f4'); a=np.abs(U); near=1-sst(5,9,a)
    wh=lambda c,w:(1-sst(w/2-.010,w/2+.004,np.abs(U-c)+.030*(vn(U,Y,.050,51)-.5)+.013*(vn(U,Y,.016,52)-.5)+.006*(vn(U,Y,.008,57)-.5)))
    fresh=sst(-1.60,-1.52,Y); tr=np.maximum(wh(-.80,.262),wh(.80,.262))*fresh; old=(1-sst(-3.2,-2.2,Y)); oc=.05*np.sin(Y*.23)+.12; to=np.maximum(wh(-.80+oc,.24),wh(.80+oc,.24))*old*.9
    t2=np.maximum(wh(-1.02+.10*np.sin(Y*.17+1),.23),wh(.63+.10*np.sin(Y*.17+1),.23))*sst(2.8,4.2,Y)*.7*(1-tr); T=np.maximum(np.maximum(tr,to),t2)
    # tread: snow squeezed up in the grooves of a winter tyre
    u=(np.abs(U)-.80); lug=np.abs(((Y+np.abs(u)*.62)/.036)%1-.5); r1=1-sst(.10,.20,lug); lon=np.abs(((u+.0)/.058)%1-.5); r2=1-sst(.055,.12,lon); sip=1-sst(.04,.12,np.abs(((Y-np.abs(u)*.3)/.009)%1-.5)); tread=np.maximum(r1,r2)*.0125+sip*.0008; br=vn(U,Y,.05,53)*.6+vn(U,Y,.013,54)*.5; tread=tread*np.clip(1.5*br,.15,1.05)
    H+=(tr*tread+(to*.35+t2*.25)*tread).astype('f4')
    loose=1-T*.88
    H+=(near*loose*(.011*(fbm(XW,Y,.11,3,60)-.5)+.0055*(vn(XW,Y,.021,63)-.5)+.0042*(vn(XW,Y,.009,64)-.5)+.004*np.maximum(vn(XW,Y,.016,65)-.72,0)*3.4)).astype('f4')+(near*T*.0016*(vn(XW,Y,.008,66)-.5)).astype('f4')
    under=(a<1.0)&(np.abs(Y)<2.45); return np.where(under,np.minimum(H,.056),H),T
H=np.empty((nx,ny),'f4'); TT=np.empty((nx,ny),'f4')
for k in range(0,ny,700):
    X,Y=np.meshgrid(xs,ys[k:k+700],indexing='ij'); h,t=fine(X,Y,X+bend(Y)); H[:,k:k+700]=h; TT[:,k:k+700]=t
print('CHECK heights',round(time.time()-T0),'s',flush=True); X,Y=np.meshgrid(xs.astype('f4'),ys.astype('f4'),indexing='ij'); co=np.stack([X+bend(Y).astype('f4'),Y,H],-1).reshape(-1,3); ix=np.arange(nx*ny,dtype='i4').reshape(nx,ny); q=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,4)
me=bpy.data.meshes.new('ROAD_FINE'); me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index',q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i4')); me.update(calc_edges=True); me.attributes.new('press','FLOAT','POINT').data.foreach_set('value',TT.ravel())
R=ob['ROAD']; R.data=me; print('CHECK mesh',round(time.time()-T0),'s',flush=True)
# ---- snow material: light goes into it, pressed parts are denser, darker and a little shiny
m=bpy.data.materials.new('SNOW_REAL'); m.use_nodes=True; t=m.node_tree; N=t.nodes.new; L=t.links.new; b=t.nodes['Principled BSDF'].inputs
at=N('ShaderNodeAttribute'); at.attribute_name='press'; pr=at.outputs['Fac']; ge=N('ShaderNodeNewGeometry').outputs['Position']
def noi(sc,det=2): n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; L(ge,n.inputs['Vector']); return n.outputs[0]
def mr(x,a,b_,c,d): n=N('ShaderNodeMapRange'); L(x,n.inputs[0]); [setattr(n.inputs[k],'default_value',v) for k,v in((1,a),(2,b_),(3,c),(4,d))]; return n.outputs[0]
def mixc(f,A,B): n=N('ShaderNodeMix'); n.data_type='RGBA'; L(f,n.inputs[0]); [L(v,n.inputs[k]) if hasattr(v,'links') else setattr(n.inputs[k],'default_value',v) for k,v in((6,A),(7,B))]; return n.outputs[2]
c=mixc(mr(noi(1.3,5),.35,.7,0,1),(.88,.90,.92,1),(.80,.825,.85,1)); c=mixc(pr,c,(.64,.68,.73,1)); L(c,b['Base Color']); L(mr(pr,0,1,.72,.42),b['Roughness']); b['Specular IOR Level'].default_value=.3; b['Subsurface Weight'].default_value=.85; b['Subsurface Radius'].default_value=(.010,.014,.020); b['Subsurface Scale'].default_value=1
bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0016; bp.inputs['Strength'].default_value=.7; L(noi(420,3),bp.inputs['Height']); L(bp.outputs[0],b['Normal']); me.materials.append(m)
# ---- helpers: irregular lumps and point clouds that instance them
ic=bmesh.new(); bmesh.ops.create_icosphere(ic,subdivisions=3,radius=1); IV=np.array([v.co for v in ic.verts]); IF=[[v.index for v in f.verts] for f in ic.faces]; ic.free(); ic=bmesh.new(); bmesh.ops.create_icosphere(ic,subdivisions=1,radius=1); GV=np.array([v.co for v in ic.verts]); GF=[[v.index for v in f.verts] for f in ic.faces]; ic.free()
def kit(name,meshes,mat):
    c=bpy.data.collections.new(name)
    for k,(v,f) in enumerate(meshes): d=bpy.data.meshes.new(f'{name}_{k}'); d.from_pydata(np.asarray(v).tolist(),[],f); d.materials.append(mat); d.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); c.objects.link(ob.new(f'{name}_{k}',d))
    return c
def lump(s):
    r=np.random.default_rng(s); v=IV.copy(); 
    for _ in range(15): n=r.normal(size=3); n/=np.linalg.norm(n); d=r.uniform(.38,.8); p=v@n; v-=np.maximum(p-d,0)[:,None]*n*.85                # broken faces
    w=sum(np.sin(v@r.normal(size=(3,))*k*3+r.random()*6)*.06/k**.6 for k in range(2,9)); return v*(1+w)[:,None]*r.uniform(.7,1.1,3),IF
def cloud(name,P,siz,col,flat=1.):
    d=bpy.data.meshes.new(name); d.vertices.add(len(P)); d.vertices.foreach_set('co',P.astype('f4').ravel()); d.attributes.new('siz','FLOAT','POINT').data.foreach_set('value',siz.astype('f4')); o=ob.new(name,d); bpy.data.collections['GROUND'].objects.link(o); g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('g',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('g',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=g.nodes.new; l=g.links.new; gi,go=n('NodeGroupInput'),n('NodeGroupOutput'); ci=n('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=col; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True; ip=n('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value=True; rv=n('FunctionNodeRandomValue'); rv.data_type='FLOAT_VECTOR'; rv.inputs['Max'].default_value=(6.283,)*3; er=n('FunctionNodeEulerToRotation'); l(rv.outputs[0],er.inputs[0]); a=n('GeometryNodeInputNamedAttribute'); a.data_type='FLOAT'; a.inputs['Name'].default_value='siz'; mp=n('GeometryNodeMeshToPoints'); l(gi.outputs[0],mp.inputs[0]); l(mp.outputs[0],ip.inputs['Points']); l(ci.outputs[0],ip.inputs['Instance']); l(er.outputs[0],ip.inputs['Rotation']); l(a.outputs[0],ip.inputs['Scale']); l(ip.outputs[0],go.inputs[0]); o.modifiers.new('g','NODES').node_group=g; return o
SOFT=m.copy(); SOFT.name='SNOW_LOOSE'                                          # no pressed parts on loose snow, the attribute reads 0 there
# ---- loose lumps: along the track edges, at the foot of the banks, a few anywhere
def gh(u,y): return H[np.clip(np.searchsorted(xs,u),0,nx-1),np.clip(np.searchsorted(ys,y),0,ny-1)]
def edge(n,cs,y0,y1,w): c=rng.choice(cs,n); s=rng.choice((-1,1),n); return c+s*(w/2+.012+np.abs(rng.normal(0,.05,n))),rng.uniform(y0,y1,n)
A=[]; u,y=edge(26000,(-.80,.80),-1.5,14,.262); A.append((u,y,rng.lognormal(math.log(.0045),.55,len(u)).clip(.0018,.020))); u,y=edge(13000,(-.68,.92),-14,-3,.24); A.append((u,y,rng.lognormal(math.log(.0045),.55,len(u)).clip(.0018,.018)))
n=16000; u=rng.choice((-1,1),n)*(1.75+np.abs(rng.normal(0,.42,n))); A.append((u,rng.uniform(-15,16,n),rng.lognormal(math.log(.010),.65,n).clip(.003,.055))); n=9000; A.append((rng.uniform(-2.2,2.2,n),rng.uniform(-13,14,n),rng.lognormal(math.log(.0032),.5,n).clip(.0014,.012)))
u,y,s=(np.concatenate(k) for k in zip(*A)); ok=~((np.abs(u)<1.0)&(np.abs(y)<2.45)); ok&=~((s>.006)&(np.abs(np.abs(u)-.8)<.125)&(y>-1.5)); u,y,s=u[ok],y[ok],s[ok]; cloud('LUMPS',np.stack([u+bend(y),y,gh(u,y)+s*.35],-1),s,kit('LUMP',[lump(k) for k in range(7)],SOFT)); print('CHECK lumps',len(u))
# ---- grains lying on the car: only on faces that see the sky
vs,fs,P,No,Ar=[],[],[],[],[]
for o in bpy.data.collections['CAR'].all_objects:
    if o.type!='MESH' or o.name.startswith(('PLATE','DRL')): continue
    d=o.data; d.calc_loop_triangles(); mw=np.array(o.matrix_world); v=np.empty(len(d.vertices)*3,'f4'); d.vertices.foreach_get('co',v); v=v.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]; tr=np.empty(len(d.loop_triangles)*3,'i4'); d.loop_triangles.foreach_get('vertices',tr); tr=tr.reshape(-1,3); k=len(vs) and sum(map(len,vs)); vs.append(v); fs.append(tr+k)
    if d.materials and d.materials[0] and d.materials[0].name.split('.')[0] in('body','window','black_glass','plastic2'): P.append(v[tr])
BV=BVHTree.FromPolygons(np.concatenate(vs).tolist(),np.concatenate(fs).tolist()); P=np.concatenate(P); cr=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(cr,axis=1)/2; nz=np.abs(cr[:,2])/np.maximum(2*ar,1e-12); w=ar*np.clip((nz-.80)/.15,0,1); n=1500000; f=rng.choice(len(P),n,p=w/w.sum()); r1,r2=np.sqrt(rng.random(n)),rng.random(n); p=P[f,0]*(1-r1)[:,None]+P[f,1]*(r1*(1-r2))[:,None]+P[f,2]*(r1*r2)[:,None]
# a real layer: height of the car seen from above, plus 0-9 mm of snow that bridges the gaps; the warm bonnet keeps only patches
gx=np.arange(-1.0,1.0001,.003); gy=np.arange(-2.5,2.5001,.003); Z=np.full((len(gx),len(gy)),-1.,'f4'); NZ=np.zeros_like(Z); dn=V((0,0,-1))
for a_,x in enumerate(gx.tolist()):
    for b_,y in enumerate(gy.tolist()):
        h=BV.ray_cast(V((x,y,3)),dn)
        if h[0] is not None: Z[a_,b_]=h[0].z; NZ[a_,b_]=abs(h[1].z)
def mor(A,r,f):
    for ax in(0,1): A=f(np.stack([np.roll(A,k_,ax) for k_ in range(-r,r+1)]),axis=0)
    return A
ZC=mor(mor(Z,3,np.max),3,np.min); gap=(ZC-Z>.001)&(ZC>.62); NC=mor(NZ,3,np.max); Z=np.where(gap,ZC,Z); NZ=np.where(gap,NC,NZ)      # snow lies across the narrow panel gaps
def blur(A,r,n=2):
    for _ in range(n):
        for ax in(0,1): k_=2*r+1; c_=np.cumsum(np.pad(A,[(r+1,r) if q==ax else (0,0) for q in(0,1)],mode='edge'),axis=ax,dtype='f8'); A=((np.take(c_,range(k_,c_.shape[ax]),ax)-np.take(c_,range(0,c_.shape[ax]-k_),ax))/k_).astype('f4')
    return A
GX,GY=np.meshgrid(gx,gy,indexing='ij'); fl=np.clip((NZ-.74)/.13,0,1)*(Z>.62); fl=blur(fl.astype('f4'),2,1); zs=np.maximum(Z,blur(Z,2,1)); zs=np.where(np.abs(zs-Z)>.02,Z,zs); step=np.maximum(np.abs(np.gradient(Z,axis=0)),np.abs(np.gradient(Z,axis=1))); ms=((step<.0075)&(fl>.25)&(Z>.70)&(GY>-2.17)&~((GY>1.9)&(Z<.955))).astype('f4'); fl*=np.clip((blur(ms,3,2)-.62)/.38,0,1)          # runs out to nothing towards every edge
warm=sst(-2.35,-2.1,GY)*(1-sst(-1.25,-1.0,GY)); amt=(fbm(GX+3,GY,.62,4,71)-.5)*2.3+.50-warm*.50-.12*sst(-1.12,-.95,GY)*(1-sst(-.45,-.3,GY))+(fbm(GX,GY,.035,4,72)-.5)*.55; TH=np.clip(amt,0,1)**.9*fl*(.0080+.0025*(vn(GX,GY,.09,73)-.5)); TH+=np.where(TH>.0012,.0034*(vn(GX,GY,.055,76)-.5)+.0022*(vn(GX,GY,.021,74)-.5)+.0010*(vn(GX,GY,.009,75)-.5),0); TH=blur(TH.astype('f4'),1,1)*SHEET; keep=TH>.00025
zz=zs+TH-.0003; iy=np.arange(Z.size).reshape(Z.shape); q=np.stack([iy[:-1,:-1],iy[1:,:-1],iy[1:,1:],iy[:-1,1:]],-1); zq=np.stack([zz[:-1,:-1],zz[1:,:-1],zz[1:,1:],zz[:-1,1:]],-1); ok=(keep[:-1,:-1]&keep[1:,:-1]&keep[1:,1:]&keep[:-1,1:])&(zq.max(-1)-zq.min(-1)<.012); q=q[ok]; us,inv=np.unique(q,return_inverse=True); 
if SHEET: sm_=bpy.data.meshes.new('CAR_LAYER'); sm_.from_pydata(np.stack([GX,GY,zz],-1).reshape(-1,3)[us].tolist(),[],inv.reshape(-1,4).tolist()); sm_.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); sm_.materials.append(SOFT); bpy.data.collections['GROUND'].objects.link(ob.new('CAR_LAYER',sm_))
print('CHECK grains layer',len(q),'faces, covers',round(len(q)*.000009,2),'m2',flush=True)
cx=np.clip(((p[:,0]+1)/.003).round().astype(int),0,len(gx)-1); cy=np.clip(((p[:,1]+2.5)/.003).round().astype(int),0,len(gy)-1); th=TH[cx,cy]; am=np.clip(amt[cx,cy],0,1); top=np.abs(p[:,2]-Z[cx,cy])<.012; ok=top&(rng.random(n)<np.where(th>.0022,.0,np.where(th>.0002,.9,.016))); p=p[ok]; th=th[ok]; s=rng.lognormal(math.log(.00085),.40,len(p)).clip(.0004,.0026); p[:,2]+=np.maximum(th-.0003,0)+s*.25
def grain(k): r=np.random.default_rng(k); return GV*(1+.55*(r.random((len(GV),1))-.5))*r.uniform((.8,.6,.25),(1.25,1.,.55)),GF
GM=bpy.data.materials.new('SNOW_GRAIN'); GM.use_nodes=True; t=GM.node_tree; o_=t.nodes['Material Output']; d_=t.nodes.new('ShaderNodeBsdfDiffuse'); l_=t.nodes.new('ShaderNodeBsdfTranslucent'); x_=t.nodes.new('ShaderNodeMixShader'); x_.inputs[0].default_value=.35; un=t.nodes.new('ShaderNodeVectorMath'); un.operation='NORMALIZE'; ge_=t.nodes.new('ShaderNodeNewGeometry'); ad_=t.nodes.new('ShaderNodeVectorMath'); ad_.inputs[1].default_value=(0,0,.9); t.links.new(ge_.outputs['Normal'],ad_.inputs[0]); t.links.new(ad_.outputs[0],un.inputs[0]); t.links.new(un.outputs[0],d_.inputs['Normal'])      # lit mostly like the layer below, no coarse bump
for q_ in(d_,l_): q_.inputs[0].default_value=(.93,.95,.97,1)
t.links.new(d_.outputs[0],x_.inputs[1]); t.links.new(l_.outputs[0],x_.inputs[2]); t.links.new(x_.outputs[0],o_.inputs[0])
# ---- driven, not parked: spray packed into the grille and intakes, thrown up along the lower edges, fine film on the tail
Q=[]
for o in bpy.data.collections['CAR'].all_objects:
    if o.type!='MESH' or o.name.startswith(('PLATE','DRL')) or 'cockpit' in o.name or any(k_ in o.name for k_ in('headlight','glass','taillight','emblem','exhaust','wheel','rotor','caliper')): continue
    d=o.data; d.calc_loop_triangles(); mw=np.array(o.matrix_world); v=np.empty(len(d.vertices)*3,'f4'); d.vertices.foreach_get('co',v); v=v.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]; tr=np.empty(len(d.loop_triangles)*3,'i4'); d.loop_triangles.foreach_get('vertices',tr); Q.append(v[tr.reshape(-1,3)])
Q=np.concatenate(Q); cr=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]); ar=np.linalg.norm(cr,axis=1)/2; nn=cr/np.maximum(2*ar,1e-12)[:,None]; ce=Q.mean(1)
def spray(n,sel,dens,ray,size,hi,pack):                                       # n candidates on the chosen faces, kept by density, only where the spray direction reaches them
    w=ar*sel; f=rng.choice(len(Q),n,p=w/w.sum()); r1,r2=np.sqrt(rng.random(n)),rng.random(n); p=Q[f,0]*(1-r1)[:,None]+Q[f,1]*(r1*(1-r2))[:,None]+Q[f,2]*(r1*r2)[:,None]; D=np.clip(dens(p),0,1); ok=rng.random(n)<D; p,D,f=p[ok],D[ok],f[ok]; dr=V(ray).normalized(); ok=np.array([BV.ray_cast(V(q)+dr*.004,dr)[0] is None for q in p.tolist()],bool); p,D,f=p[ok],D[ok],f[ok]
    s=rng.lognormal(math.log(size),.45,len(p)).clip(.0004,hi)*(.6+.6*D); out=nn[f]*np.sign((nn[f]@np.array(ray))+1e-9)[:,None]; p=p+out*(s*.3+pack*rng.random(len(p))**1.4*D**2)[:,None]; return p,s
front=(ce[:,1]<-1.95)&(ce[:,2]<.72); lim=np.abs(ce[:,0]); gr=(lim<.42)&(ce[:,1]<-2.2)
nz3=lambda p,sc,seed: fbm(p[:,0]+p[:,1]*.7+5,p[:,2]+p[:,1]*.3+5,sc,4,seed)
grille=lambda p: (nz3(p,.16,81)-.5)*3.2+(nz3(p,.03,82)-.5)*1.1+.52-1.5*np.clip(p[:,2]-.36,0,1)-.9*((np.abs(p[:,0])<.19)&(np.abs(p[:,2]-.375)<.075))-.55*((np.abs(p[:,0])<.31)&(p[:,2]>.52))          # packed low, thinner higher up; plate, rings and RS6 badge stay readable
bump_=lambda p: (nz3(p,.13,83)-.5)*4.2+(nz3(p,.02,84)-.5)*1.4+.52-2.7*np.clip(p[:,2]-.17,0,1)
tail=lambda p: ((nz3(p,.35,85)-.5)*1.0+.30-.55*np.clip(p[:,2]-.25,0,1))*(1-.95*((np.abs(p[:,0])<.29)&(p[:,2]>.70)))
side=lambda p: (nz3(p,.18,86)-.5)*1.6+.62-3.0*np.clip(p[:,2]-.14,0,1)
# snow only rests where it finds a ledge: cell floors low in the grille, slats, intake edges, splitter lip (after refs in renders/rs6/refs)
up=V((0,0,1))
def ledge(n,sel,dens,hmax,size=.00105,hi=.0034):
    up_=np.abs(nn[:,2]); w=ar*sel*np.clip((up_-.30)/.35,0,1); f=rng.choice(len(Q),n,p=w/w.sum()); r1,r2=np.sqrt(rng.random(n)),rng.random(n); p=Q[f,0]*(1-r1)[:,None]+Q[f,1]*(r1*(1-r2))[:,None]+Q[f,2]*(r1*r2)[:,None]; D=np.clip(dens(p),0,1); ok=rng.random(n)<np.clip(D*2.2,0,1)*(D>.02); p,D=p[ok],D[ok]
    ok=np.array([BV.ray_cast(V(q)+V((0,0,.0025)),up)[0] is None or BV.ray_cast(V(q)+V((0,0,.0025)),up)[3]>.007 for q in p.tolist()],bool)&np.array([BV.ray_cast(V(q)+V((0,-.002,.003)),V((0,-1,.10)).normalized())[0] is None for q in p.tolist()],bool); p,D=p[ok],D[ok]
    h=hmax*D*(.35+1.1*nz3(p,.010,90))*rng.random(len(p))**.8; p[:,2]+=.0004+h; p[:,1]-=rng.uniform(0,.0022,len(p))*D; return p,rng.lognormal(math.log(size),.42,len(p)).clip(.0004,hi)
patch=lambda p,sc,sd,t: np.clip((nz3(p,sc,sd)-t)*5.,0,1)
gdens=lambda p:(lambda edge: np.clip((.285-p[:,2])/.05,0,1)*(.35+.65*patch(p,.05,91,.40))+np.clip(edge,0,1)*np.clip((.46-p[:,2])/.20,0,1)*patch(p,.045,92,.42)+.55*patch(p,.028,93,.64)*np.clip((.60-p[:,2])/.2,0,1))((np.abs(p[:,0])-.235)/.07)
bdens=lambda p: patch(p,.085,94,.47)*np.clip((.47-p[:,2])/.05,0,1)*(.55+.45*patch(p,.02,95,.35))
A=[ledge(1500000,(ce[:,1]<-2.18)&(lim<.42)&(ce[:,2]<.60)&(ce[:,2]>.19),gdens,.013),ledge(1100000,(ce[:,1]<-1.95)&((lim>.36)|(ce[:,2]<.22))&(ce[:,2]<.50),bdens,.012),
   spray(260000,front,lambda p:.05+.10*np.clip((.34-p[:,2])/.2,0,1)+.16*patch(p,.09,96,.55)*np.clip((.42-p[:,2])/.15,0,1),(0,-1,.05),.00055,.0015,.0004),spray(260000,(ce[:,1]>2.02)&(ce[:,2]<1.0),lambda p:tail(p)*.6,(0,1,.1),.00055,.0014,.0004)]+[spray(200000,(lim>.78)&(ce[:,2]<.40)&(ce[:,0]*sd>0)&(np.abs(ce[:,1])<2.0),lambda p:side(p)*.55,(sd,0,.05),.00065,.0022,.0016) for sd in(1,-1)]
# melted drops on the paint
dp,_=spray(420000,((ce[:,1]<-1.0)|(lim>.75)|(ce[:,1]>2.0))&(ce[:,2]<.95)&(ce[:,2]>.18),lambda p:.10+.22*patch(p,.12,97,.42),(0,-.5,.8),.001,.002,0.); WM=bpy.data.materials.new('WATER_DROP'); WM.use_nodes=True; b_=WM.node_tree.nodes['Principled BSDF'].inputs; b_['Base Color'].default_value=(.004,.005,.006,1); b_['Roughness'].default_value=.02; b_['Specular IOR Level'].default_value=.6; b_['Coat Weight'].default_value=1
cloud('DROPS',dp,rng.lognormal(math.log(.00095),.45,len(dp)).clip(.0004,.0026),kit('DROP',[(IV*.8,IF)],WM)); print('CHECK grains drops',len(dp))
print('CHECK grains spray',[len(k[0]) for k in A]); p=np.concatenate([p]+[k[0] for k in A]); s=np.concatenate([s]+[k[1] for k in A])
cloud('CAR_SNOW',p,s,kit('GRAIN',[grain(k) for k in range(8)],GM)); print('CHECK grains on car',len(p),round(time.time()-T0),'s',flush=True)
# ---- flakes: loose clumps of thin crystal arms, soft and see-through, smaller the closer they get to the lens
fm=bpy.data.materials.new('FLAKE'); fm.use_nodes=True; t=fm.node_tree; o=t.nodes['Material Output']; df=t.nodes.new('ShaderNodeBsdfDiffuse'); tl=t.nodes.new('ShaderNodeBsdfTranslucent'); mx=t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.5; [n_.inputs[0].__setattr__('default_value',(.93,.95,.98,1)) for n_ in(df,tl)]; t.links.new(df.outputs[0],mx.inputs[1]); t.links.new(tl.outputs[0],mx.inputs[2]); em=t.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(.75,.85,1,1); em.inputs[1].default_value=.12; ad=t.nodes.new('ShaderNodeAddShader'); t.links.new(mx.outputs[0],ad.inputs[0]); t.links.new(em.outputs[0],ad.inputs[1]); t.links.new(ad.outputs[0],o.inputs[0]); fm.cycles.emission_sampling='NONE'
def flake(k):
    r=np.random.default_rng(100+k); v=[]; f=[]
    for _ in range(r.integers(9,17)):                                       # crystals
        c=r.normal(0,.38,3)*(1.25,.9,.75); M=np.linalg.qr(r.normal(size=(3,3)))[0]; R=r.uniform(.28,.6); wd=R*.13
        for a in range(3): an=a*math.pi/3; e=np.array([math.cos(an),math.sin(an),0]); q=np.array([-e[1],e[0],0]); b0=len(v); v+=[c+M@(e*x*R+q*y_*wd) for x,y_ in((-1,-.5),(0,-1),(1,-.5),(1,.5),(0,1),(-1,.5))]; f.append([b0+i for i in range(6)])
    return v,f
FK=kit('CRYSTAL',[flake(k) for k in range(9)],fm); G=bpy.data.node_groups['FALL']; n=G.nodes.new; l=G.links.new; ip=next(q for q in G.nodes if q.type=='INSTANCE_ON_POINTS'); ci=n('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=FK; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True; l(ci.outputs[0],ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value=True
def gm(op,*v):
    q=n('ShaderNodeMath'); q.operation=op
    for i,x in enumerate(v): (l(x,q.inputs[i]) if hasattr(x,'links') else setattr(q.inputs[i],'default_value',x))
    return q.outputs[0]
def ga(k): a=n('GeometryNodeInputNamedAttribute'); a.data_type='FLOAT'; a.inputs['Name'].default_value=k; return a.outputs[0]
tm=n('GeometryNodeInputSceneTime').outputs['Seconds']; ph=ga('ph'); cx=n('ShaderNodeCombineXYZ'); l(gm('ADD',ph,gm('MULTIPLY',tm,.9)),cx.inputs[0]); l(gm('MULTIPLY',ph,2.7),cx.inputs[1]); l(gm('ADD',gm('MULTIPLY',ph,5.1),gm('MULTIPLY',tm,1.4)),cx.inputs[2]); er=n('FunctionNodeEulerToRotation'); l(cx.outputs[0],er.inputs[0]); l(er.outputs[0],ip.inputs['Rotation']); ca=n('GeometryNodeInputActiveCamera'); oi=n('GeometryNodeObjectInfo'); l(ca.outputs[0],oi.inputs['Object']); di=n('ShaderNodeVectorMath'); di.operation='DISTANCE'; po=n('GeometryNodeInputPosition'); l(po.outputs[0],di.inputs[0]); l(oi.outputs['Location'],di.inputs[1]); mp=n('ShaderNodeMapRange'); l(di.outputs['Value'],mp.inputs[0]); mp.inputs[1].default_value=.7; mp.inputs[2].default_value=1.6; l(gm('MULTIPLY',ga('siz'),mp.outputs[0]),ip.inputs['Scale'])
F=ob['FLAKES'].data; k=len(F.vertices); F.attributes['siz'].data.foreach_set('value',rng.lognormal(math.log(.0060),.40,k).clip(.0026,.0125).astype('f4'))
S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
for o in ob: 
    if o.type=='MESH' and o.name not in('FLAKES',): o.cycles.use_motion_blur=False                 # only camera and flakes move
bpy.ops.wm.save_as_mainfile(filepath='build/rs6_snow.blend'); print('CHECK snow saved',round(time.time()-T0),'s')
