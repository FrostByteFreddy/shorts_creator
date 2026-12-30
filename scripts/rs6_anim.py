"""blender -b build/rs6_forest.blend --python-exit-code 1 --python scripts/rs6_anim.py     parked RS6 cut to CIGARETTES -> build/rs6_anim.blend
144 BPM, song starts at 5.439 s, DROP = beat 19. Every cut sits on a beat with an audible hit (nothing sounds on 0,7,15,17)."""
import bpy,math,os,numpy as np
from mathutils import Vector as V,Quaternion,noise
from mathutils.bvhtree import BVHTree
S=bpy.context.scene; ob=bpy.data.objects; rad=math.radians; FPS=int(os.environ.get('REEL_FPS',30)); BEAT=60/float(os.environ.get('REEL_BPM',144)); END=60; fr=lambda b:1+int(b*BEAT*FPS+.5); NF=fr(END)-1
L=lambda a,b,t:V(a).lerp(V(b),t); pu=lambda u:.55*(1-(1-u)**4)+.45*u          # pu: shoots off on the hit, then keeps drifting to the cut
def mv(a,b,ta,tb,lens,ra,rb,fst,foc=None,k=lambda u:.25*(1-(1-u)**3)+.75*u): return lambda u:(L(a,b,k(u)),L(ta,tb,k(u)),lens,ra+(rb-ra)*k(u),fst,V(foc) if foc else L(ta,tb,k(u)))
calm=lambda u:u
SH=[ # name, beat, move
('01_Tracks',0,mv((.80,11.2,.34),(.80,8.7,.28),(.15,2.3,.88),(.1,2.3,.80),40,-1.5,1,4,(0,2.3,.8))),
('02_SnowGlass',5,mv((-1.15,3.05,1.62),(-.65,2.80,1.70),(.05,1.45,1.16),(.05,1.2,1.23),42,3,-1,3.2,(0,1.6,1.15))),
('03_Badge',10,mv((-.92,-3.35,.73),(-.58,-3.24,.67),(-.20,-2.4,.55),(-.12,-2.4,.56),56,-3,0,2.8,(-.22,-2.4,.56))),
('04_Above',14,mv((2.3,-12.3,5.2),(1.75,-10.4,3.9),(0,-.6,.6),(0,-.6,.65),34,-1.5,.5,8,(0,-1.5,.6))),
('05_DROP',19,mv((-2.25,-6.9,.66),(-1.55,-5.5,.48),(0,-1.0,.70),(0,-1.1,.64),30,2,-.5,5.6,(-.5,-2.3,.6))),                # lights come up on the hit, then it holds
('06_WheelF',25,mv((1.95,-3.25,.46),(1.89,-2.60,.41),(.92,-1.50,.36),(.92,-1.47,.35),45,4,0,3.2)),
('07_Beams',29,mv((0,-2.1,7.8),(0,-2.6,6.5),(0,-2.2,0),(0,-2.65,0),24,12,5,8,(0,-1,1.2))),
('08_Tail',33,mv((1.75,3.65,.76),(1.25,3.72,.85),(.50,2.25,.81),(.38,2.3,.82),48,-4,0,3.2,(.58,2.3,.84))),
('09_OverHood',37,mv((.38,.6,1.98),(.12,.0,1.84),(.1,-4.6,.35),(0,-5.6,.25),24,4,0,8,(0,-2,.9))),
('10_Exhaust',41,mv((-1.50,3.75,.46),(-1.15,3.55,.42),(-.50,2.3,.56),(-.42,2.3,.55),38,4,0,3.5,(-.57,2.33,.5))),
('11_HeadOn',45,mv((.50,-8.4,.72),(.18,-6.1,.55),(0,-1.8,.68),(0,-1.8,.63),37,-2,.5,5.6,(0,-2.4,.6))),
('12_Leave',49,mv((-2.2,5.8,1.0),(-2.8,8.1,3.0),(0,.7,.75),(0,-.5,.8),29,3,0,8,(0,1.5,.9)))]
HITS={19,21,22,24,25,26,27,29,30,32,33,34,35,37,38,40,41,42,43,45,46,48,49,50,51,53,54,56,57}|set(range(1,7))|set(range(8,15))|{16,18}; assert all(b in HITS or b==0 for _,b,_ in SH),'cut without a hit'
WHIP={}
# ---- obstacles
vs,fs=[],[]
for o in bpy.data.collections['CAR'].all_objects:
    if o.type=='MESH' and not o.name.startswith('PLATE_'):
        n0=len(vs); vs+=[o.matrix_world@v.co for v in o.data.vertices]; fs+=[[n0+i for i in p.vertices] for p in o.data.polygons]
BV=BVHTree.FromPolygons(vs,fs); RO=ob['ROAD']; carn={o.name for o in bpy.data.collections['CAR'].all_objects}; dg=bpy.context.evaluated_depsgraph_get(); bad=[]
fl=ob['FLAKES']; fl.hide_viewport=True; ob['MIST'].hide_viewport=True; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
C=bpy.data.collections.new('CAMERAS'); S.collection.children.link(C); S.timeline_markers.clear(); [ob.remove(o) for o in list(ob) if o.type=='CAMERA']
for i,(n,b0,fn) in enumerate(SH):
    b1=SH[i+1][1] if i+1<len(SH) else END; f0,f1=fr(b0),fr(b1); c=bpy.data.cameras.new('CAM_'+n); c.clip_start=.03; c.clip_end=400; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.dof.use_dof=True; c.dof.aperture_blades=9; o=ob.new('CAM_'+n,c); C.objects.link(o); o.rotation_mode='QUATERNION'; last=None
    for f in range(f0,f1):
        b=(f-1)/FPS/BEAT; u=(f-f0)/(f1-f0); loc,tg,lens,roll,fst,fp=fn(u); t=f/FPS; loc=loc+V([.006*noise.noise(V((t*1.3,i*3.1,k))) for k in(1.5,2.5,3.5)]); q=(tg-loc).to_track_quat('-Z','Y')@Quaternion((0,0,1),rad(roll+.35*noise.noise(V((t,i,9)))))
        if b1 in WHIP: w=min(1.,max(0.,(b-b1+.5)/.5))**2.6; q=Quaternion((0,0,1),rad(-WHIP[b1][0]*w))@q@Quaternion((1,0,0),rad(WHIP[b1][1]*w))
        if BV.find_nearest(loc,.25)[0]: bad.append((n,f,'too close to car'))
        h=RO.ray_cast(loc+V((0,0,6)),V((0,0,-1))); 
        if loc.z-h[1].z<.12: bad.append((n,f,'ground %.2f'%(loc.z-h[1].z)))
        if (f-f0)%6==0:
            hit=S.ray_cast(dg,loc,(fp-loc).normalized(),distance=(fp-loc).length-.12)
            if hit[0] and hit[4].name not in carn: bad.append((n,f,'blocked by '+hit[4].name))
        if last and q.dot(last)<0: q.negate()
        last=q.copy(); o.location=loc; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); c.dof.focus_distance=(fp-loc).length; c.dof.keyframe_insert('focus_distance',frame=f)
    c.lens=lens; c.dof.aperture_fstop=fst; S.timeline_markers.new(n,frame=f0).camera=o
    if i==0: S.camera=o
print('CHECK problems',len(bad),{n:sorted({x[2] for x in bad if x[0]==n})[:3] for n in {x[0] for x in bad}}); print('CHECK cuts',[fr(b) for _,b,_ in SH],'frames',NF); fl.hide_viewport=False; ob['MIST'].hide_viewport=False
# ---- light cues, steady inside a shot
def keys(d,attr,idb,ks):
    for f,x in ks: setattr(d,attr,x); d.keyframe_insert(attr,frame=f)
    for l in idb.animation_data.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for c in cb.fcurves:
                    for k in c.keyframe_points: k.interpolation='LINEAR'
def cue(on,off): return [(1,0.),(fr(19)-1,0.),(fr(19),on*.45),(fr(19)+5,on),(fr(off),on),(fr(off+1),0.)]          # on with the drop, no flash; soft off
seen=[]
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            for tag,off,bl in(('HEAD',54,0),('TAIL',56,0)):
                if n.type=='VALUE' and tag in(n.name,n.label): v=n.outputs[0].default_value; keys(n.outputs[0],'default_value',m.node_tree,cue(v,off)); seen.append((m.name,tag,v))
print('CHECK lamp materials',seen); assert {t for _,t,_ in seen}=={'HEAD','TAIL'}
for o in list(ob):
    if o.type!='LIGHT': continue
    e=o.data.energy
    if o.name.startswith(('HEADSPOT','HEADBEAM')): keys(o.data,'energy',o.data,cue(e,54))
    if o.name.startswith('TAILGLOW'): keys(o.data,'energy',o.data,cue(e*.28,56))                          # less, on snow it turned pink
    if o.name.startswith('PLATELAMP'): keys(o.data,'energy',o.data,cue(e,56))
x0=S.view_settings.exposure; vsn=S.view_settings
for f,x in [(1,x0),(fr(57),x0),(NF,-9)]: vsn.exposure=x; vsn.keyframe_insert('exposure',frame=f)
# ---- snow that really falls: points wrap from bottom to top, sway a little, never inside the car
rng=np.random.default_rng(4); k=60000; P=np.stack([rng.uniform(-9,9,k),rng.uniform(-14,15,k),rng.uniform(0,8,k)],-1); me=bpy.data.meshes.new('FALL'); me.vertices.add(k); me.vertices.foreach_set('co',P.astype('f4').ravel())
for n,a in(('spd',rng.uniform(.50,.95,k)),('ph',rng.uniform(0,6.283,k)),('siz',rng.uniform(.0045,.0105,k))): me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a.astype('f4'))
sm=fl.data.materials[0]; ob.remove(fl); F=ob.new('FLAKES',me); bpy.data.collections['GROUND'].objects.link(F); G=bpy.data.node_groups.new('FALL','GeometryNodeTree'); G.interface.new_socket('g',in_out='INPUT',socket_type='NodeSocketGeometry'); G.interface.new_socket('g',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=G.nodes.new; K=G.links.new
def ma(op,*v):
    n=N('ShaderNodeMath'); n.operation=op
    for i,x in enumerate(v): (K(x,n.inputs[i]) if hasattr(x,'links') else setattr(n.inputs[i],'default_value',x))
    return n.outputs[0]
def at(n): a=N('GeometryNodeInputNamedAttribute'); a.data_type='FLOAT'; a.inputs['Name'].default_value=n; return a.outputs[0]
gi,go=N('NodeGroupInput'),N('NodeGroupOutput'); T=N('GeometryNodeInputSceneTime').outputs['Seconds']; po=N('GeometryNodeInputPosition'); sx=N('ShaderNodeSeparateXYZ'); K(po.outputs[0],sx.inputs[0]); X,Y,Z=sx.outputs; ph=at('ph'); sp=at('spd')
z=ma('FLOORED_MODULO',ma('SUBTRACT',Z,ma('MULTIPLY',T,sp)),8.); x=ma('ADD',X,ma('ADD',ma('MULTIPLY',ma('SINE',ma('ADD',ma('MULTIPLY',T,1.1),ph)),.10),ma('MULTIPLY',z,-.10))); y=ma('ADD',Y,ma('MULTIPLY',ma('COSINE',ma('ADD',ma('MULTIPLY',T,.8),ph)),.09)); cv=N('ShaderNodeCombineXYZ'); [K(s,cv.inputs[i]) for i,s in enumerate((x,y,z))]
sp_=N('GeometryNodeSetPosition'); K(gi.outputs[0],sp_.inputs['Geometry']); K(cv.outputs[0],sp_.inputs['Position']); ins=ma('MULTIPLY',ma('MULTIPLY',ma('LESS_THAN',ma('ABSOLUTE',X),1.12),ma('LESS_THAN',ma('ABSOLUTE',Y),2.55)),ma('LESS_THAN',Z,1.48)); de=N('GeometryNodeDeleteGeometry')
K(sp_.outputs[0],de.inputs['Geometry']); K(ins,de.inputs['Selection']); ic=N('GeometryNodeMeshIcoSphere'); ic.inputs['Radius'].default_value=1; ic.inputs['Subdivisions'].default_value=2; se=N('GeometryNodeSetMaterial'); se.inputs['Material'].default_value=sm; sh=N('GeometryNodeSetShadeSmooth'); K(ic.outputs[0],sh.inputs[0]); K(sh.outputs[0],se.inputs['Geometry']); ip=N('GeometryNodeInstanceOnPoints'); m2p=N('GeometryNodeMeshToPoints'); K(de.outputs[0],m2p.inputs[0]); K(m2p.outputs[0],ip.inputs['Points']); K(se.outputs[0],ip.inputs['Instance']); K(at('siz'),ip.inputs['Scale']); K(ip.outputs[0],go.inputs[0]); F.modifiers.new('fall','NODES').node_group=G
# position is read again after it moved, so X,Y,Z in the delete test are already the new ones
S.frame_set(100); bpy.context.view_layer.update(); d=bpy.context.evaluated_depsgraph_get(); q=[i.matrix_world.translation.copy() for i in d.object_instances if i.is_instance and i.parent and i.parent.name=='FLAKES']; print('CHECK flakes',len(q),'inside car',sum(abs(p.x)<1 and abs(p.y)<2.4 and p.z<1.4 for p in q),'z',round(min(p.z for p in q),2),round(max(p.z for p in q),2))
S.render.fps=FPS; S.frame_start,S.frame_end=1,NF; se_=S.sequence_editor_create(); se_.strips.new_sound('song',os.environ.get('REEL_SONG') or bpy.path.abspath('//../assets/music/cigarettes_cut.wav'),1,1); S.sync_mode='AUDIO_SYNC'; S.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath='build/rs6_anim.blend'); print('CHECK saved')
