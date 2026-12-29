"""blender -b build/rs6_final.blend --python-exit-code 1 --python scripts/rs6_frames.py -- OUTDIR PERCENT SAMPLES f1,f2,a-b[/step]      renders frames, skips finished ones"""
import bpy,sys,os,time
O,pc,sm,fs=sys.argv[sys.argv.index('--')+1:][:4]; S=bpy.context.scene; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../kit'); from cycles_gpu import use_gpu; use_gpu()
F=[]
for q in fs.split(','):
    if '-' in q: r,_,st=q.partition('/'); a,b=map(int,r.split('-')); F+=range(a,b+1,int(st or 1))
    else: F.append(int(q))
os.makedirs(O,exist_ok=True); S.render.resolution_percentage=int(pc); S.cycles.samples=int(sm); S.render.image_settings.file_format='PNG'; M=sorted(S.timeline_markers,key=lambda m:m.frame)
for f in F:
    out=f'{O}/{f:04d}.png'
    if os.path.exists(out) and os.path.getsize(out)>1000: continue
    t=time.time(); S.frame_set(f); c=[m for m in M if m.frame<=f][-1].camera
    if S.camera!=c: S.camera=c
    S.render.filepath=out[:-4]+'.part.png'; bpy.ops.render.render(write_still=True); os.replace(out[:-4]+'.part.png',out); print('CHECK',f,round(time.time()-t,1),'s',flush=True)
