"""blender -b build/rs6_anim.blend --python-exit-code 1 --python scripts/rs6_play.py -- [OUTDIR f1,f2,..]     light copy for live playback -> build/rs6_play.blend"""
import bpy,sys,os,time,numpy as np
S=bpy.context.scene; ob=bpy.data.objects; a=sys.argv[sys.argv.index('--')+1:]; rng=np.random.default_rng(1)
for c in bpy.data.collections:                                              # trees: trunk hint plus few, larger snow clumps
    if not c.name.startswith('K_'): continue
    for o in list(c.objects):
        me=o.data
        if not o.name.endswith('_snow'): 
            tr=[i for i,m in enumerate(me.materials) if m and 'twig' not in m.name]; mi=np.empty(len(me.polygons),'i4'); me.polygons.foreach_get('material_index',mi); keep=np.isin(mi,tr); cn=np.empty(len(mi)*3,'f4'); me.polygons.foreach_get('center',cn); co=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); top=co[:,2].max(); r=.012*top; n=8; an=np.arange(n)*6.283/n; v=np.concatenate([np.stack([np.cos(an)*r,np.sin(an)*r,an*0],-1),[[0,0,top*.95]]]); nm=bpy.data.meshes.new('trunk'); nm.from_pydata(v.tolist(),[],[(i,(i+1)%n,n) for i in range(n)]); nm.materials.append(me.materials[tr[0]]); o.data=nm; continue
        co=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,12,3); k=min(len(co),900); pk=rng.choice(len(co),k,replace=False); co=co[pk]; m=co.mean(1,keepdims=True); co=m+(co-m)*2.6; f=np.empty(len(me.polygons)*3,'i4'); me.polygons.foreach_get('vertices',f); f=f.reshape(-1,20,3)[0]; nm=bpy.data.meshes.new('clumps'); nm.from_pydata(co.reshape(-1,3).tolist(),[],(f[None]+np.arange(k)[:,None,None]*12).reshape(-1,3).tolist()); nm.materials.append(me.materials[0]); o.data=nm
for n in('ROAD','PLATE_rear','PLATE_front'):
    o=ob[n]; d=o.modifiers.new('d','DECIMATE'); d.ratio=.12 if n=='ROAD' else .02; m=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=m; print('CHECK',n,len(m.polygons))
ob.remove(ob['MIST']); [ob.remove(o) for o in list(ob) if o.name.startswith('HEADBEAM')]
for i in bpy.data.images:
    if i.source=='FILE' and i.size[0]>=4096 and i.size[0]!=2*i.size[1]: i.scale(1024,1024); i.pack()
r=S.render; r.engine='BLENDER_EEVEE'; r.use_motion_blur=False
for k,v in(('taa_samples',4),('taa_render_samples',12),('use_raytracing',False),('shadow_ray_count',1),('shadow_step_count',4)):
    if hasattr(S.eevee,k): setattr(S.eevee,k,v)
for s in bpy.data.screens:
    for ar in s.areas:
        if ar.type=='VIEW_3D': p=ar.spaces.active; p.shading.type='RENDERED'; p.overlay.show_overlays=False; p.show_gizmo=False; p.region_3d.view_perspective='CAMERA'
S.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath='build/rs6_play.blend'); print('CHECK play saved')
if a:
    os.makedirs(a[0],exist_ok=True); r.resolution_percentage=25; r.image_settings.file_format='JPEG'
    for f in map(int,a[1].split(',')): t=time.time(); S.frame_set(f); S.camera=max((m for m in S.timeline_markers if m.frame<=f),key=lambda m:m.frame).camera; r.filepath=f'{a[0]}/{f:04d}.jpg'; bpy.ops.render.render(write_still=True); print('CHECK frame',f,round(time.time()-t,2))
