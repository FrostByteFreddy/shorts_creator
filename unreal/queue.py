"""runs inside Unreal (started by unreal/render.sh): one render job per stretch of missing frames -> Saved/MovieRenderPipeline/QueueManifest.utxt"""
import unreal, os, traceback
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/unreal/'; E = os.environ; L = open(R + 'Saved/queue.txt', 'w'); V = '/Game/Reel'
try:
    q = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem).get_queue(); [q.delete_job(j) for j in q.get_jobs()]
    for r in E['REEL_RUNS'].split(','):
        a, b = map(int, r.split('-')); j = q.allocate_new_job(unreal.MoviePipelineExecutorJob); j.sequence = unreal.SoftObjectPath(V + '/S_Reel.S_Reel'); j.map = unreal.SoftObjectPath(V + '/L_Reel.L_Reel'); j.job_name = r; c = j.get_configuration(); W, H = map(int, E['REEL_SIZE'].split('x'))
        o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.output_directory = unreal.DirectoryPath(E['REEL_OUT']); o.file_name_format = '{frame_number}'; o.output_resolution = unreal.IntPoint(W, H); o.override_existing_output = True; o.zero_pad_frame_numbers = 4; o.use_custom_playback_range = True; o.custom_start_frame = a; o.custom_end_frame = b + 1
        c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_JPG); s = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); s.spatial_sample_count = int(E['REEL_SAMPLES']); s.temporal_sample_count = 1; s.override_anti_aliasing = True; s.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_TSR; s.engine_warm_up_count = 32; s.render_warm_up_count = 32; s.use_camera_cut_for_warm_up = False
    print('manifest', unreal.MoviePipelineEditorLibrary.save_queue_to_manifest_file(q), file=L); print('ALL DONE', file=L)
except Exception: print(traceback.format_exc(), file=L)
L.close()
