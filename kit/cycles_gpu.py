"""picks the graphics card for Cycles: NVIDIA, AMD, Apple or Intel. Nothing found = CPU"""
import bpy
def use_gpu():
    p = bpy.context.preferences.addons['cycles'].preferences; gpu = None
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: p.compute_device_type = t; p.get_devices()
        except TypeError: continue                                         # this Blender does not know the type
        if any(d.type == t for d in p.devices): gpu = t; break
    for d in p.devices: d.use = d.type == gpu
    if gpu: bpy.context.scene.cycles.denoising_use_gpu = True              # else noise removal keeps all processor cores busy and takes longer
    if not gpu: bpy.context.scene.cycles.device = 'CPU'; print('NO graphics card found, rendering on the CPU: slow')
    print('GPU', gpu); return gpu
