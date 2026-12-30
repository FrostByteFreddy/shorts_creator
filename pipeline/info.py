"""blender -b X.blend --python-exit-code 1 --python pipeline/info.py -- OUT.json      frame range, fps and shots (timeline markers) of any scene"""
import bpy, sys, json
s = bpy.context.scene; F, L = s.frame_start, s.frame_end; m = sorted((k for k in s.timeline_markers if k.camera), key=lambda k: k.frame)
shots = [dict(name=k.name, first=max(F, k.frame), last=min(L, m[i + 1].frame - 1 if i + 1 < len(m) else L)) for i, k in enumerate(m)] or [dict(name=s.camera.name if s.camera else 'shot', first=F, last=L)]
json.dump(dict(first=F, last=L, fps=s.render.fps / s.render.fps_base, shots=[x for x in shots if x['last'] >= x['first']]), open(sys.argv[-1], 'w'), indent=1); print('CHECK shots', len(shots), 'frames', L - F + 1)
