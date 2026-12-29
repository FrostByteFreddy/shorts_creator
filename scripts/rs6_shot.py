"""blender -b build/rs6_forest.blend --python-exit-code 1 --python scripts/rs6_shot.py -- OUT.png PERCENT SAMPLES x,y,z tx,ty,tz LENS [fstop]"""
import bpy,sys,os,time
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; s=bpy.context.scene; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../kit'); from cycles_gpu import use_gpu; use_gpu()
s.render.use_persistent_data=True
for i in range(0,len(a),7):
    out,pc,sm,l,t,f,fs=a[i:i+7]; l,t=(Vector(map(float,v.split(','))) for v in(l,t)); cd=bpy.data.cameras.new('c'); cd.lens=float(f); cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=400; o=bpy.data.objects.new('c',cd); s.collection.objects.link(o); o.location=l; o.rotation_euler=(t-l).to_track_quat('-Z','Y').to_euler(); cd.dof.use_dof=float(fs)>0; cd.dof.aperture_fstop=max(float(fs),.1); cd.dof.focus_distance=(t-l).length; s.camera=o; s.render.resolution_percentage=int(pc); s.cycles.samples=int(sm); s.render.filepath=out; t0=time.time(); bpy.ops.render.render(write_still=True); print('CHECK',out.split('/')[-1],round(time.time()-t0,1),'s')
