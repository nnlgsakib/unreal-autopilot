"""Saves render presets (Draft 1080p, 4K, and two clay looks in 4K) next to the sequence and fills the Movie Render Queue. It never starts a render.

python ue.py py make_render_presets.py <shots.py> [FRAME]
FRAME continues a stopped 4K render from that frame and adds a small job for the sound of the whole film. Use the first frame of a shot.
Needs the Movie Render Queue plugin ("MovieRenderPipeline"). Run it again after every editor restart: the queue window starts empty.
"""
import os
import sys

import unreal as u

if not hasattr(u, "MoviePipelinePrimaryConfig"):
    raise RuntimeError("Movie Render Queue is off. Ask the user to enable the MovieRenderPipeline plugin (PluginToolset.SetPluginEnabled) and restart the editor.")

ground = lambda x, y: 0.0   # poses do not matter here
ahead = lambda p, yaw, d: p
on_ground = lambda p, up, pitch, yaw: (*p, up, pitch, yaw)
ASPECT = (16, 9)
exec(compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec"))   # SEQUENCE, MAP, FPS
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "film_quality.py"), encoding="utf-8").read())   # CINE
START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
END = u.load_asset(SEQUENCE).get_playback_end()
assert 0 <= START < END, "the sequence ends at frame %d" % (END - 1)
P, REEL = SEQUENCE.rsplit("/", 1)
OUT = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + "MovieRenders/"
result = []
tools = u.AssetToolsHelpers.get_asset_tools()
presets = {}
def size(short):   # short side in pixels, the long side from ASPECT, both even
    lo, hi = sorted(ASPECT)
    long = round(short * hi / lo / 2) * 2
    return (long, short) if ASPECT[0] >= ASPECT[1] else (short, long)


# Clay: grey models with the real light, like Blender's clay view. ClayWater keeps the water's colour and reflections.
PRESETS = (("MRQ_Draft", size(1080), 4, u.MoviePipelineDeferredPassBase), ("MRQ_4K", size(2160), 8, u.MoviePipelineDeferredPassBase),
           ("MRQ_Clay", size(2160), 8, u.MoviePipelineDeferredPass_LightingOnly), ("MRQ_ClayWater", size(2160), 8, u.MoviePipelineDeferredPass_DetailLighting))
for name, (w, h), samples, look in PRESETS:
    path = P + "/" + name
    c = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else tools.create_asset(name, P, u.MoviePipelinePrimaryConfig, None)
    get = c.find_or_add_setting_by_class
    o = get(u.MoviePipelineOutputSetting)
    o.output_directory = u.DirectoryPath(OUT + name)
    o.file_name_format = "reel.{frame_number}"
    o.output_resolution = u.IntPoint(w, h)
    o.use_custom_frame_rate, o.output_frame_rate = True, u.FrameRate(FPS, 1)
    o.override_existing_output = True
    for x in list(c.get_all_settings()):   # one look per preset; never path tracing: heavy foliage can hang the graphics card
        if isinstance(x, u.MoviePipelineDeferredPassBase) and type(x) is not look:
            c.remove_setting(x)
    get(look)
    get(u.MoviePipelineImageSequenceOutput_PNG).write_alpha = False
    get(u.MoviePipelineWaveOutput)
    # No MP4: the engine gives it the sound only at the end, so Windows keeps every frame in memory until then (33 MB each in 4K).
    mp4 = c.find_setting_by_class(u.MoviePipelineMP4EncoderOutput)
    if mp4:
        c.remove_setting(mp4)
    a = get(u.MoviePipelineAntiAliasingSetting)
    a.spatial_sample_count, a.temporal_sample_count = 1, samples
    a.override_anti_aliasing, a.anti_aliasing_method = True, u.AntiAliasingMethod.AAM_TSR
    # Warm-up frames are rendered, so mist, light and wind have settled on the first frame of every shot.
    a.engine_warm_up_count, a.render_warm_up_count, a.render_warm_up_frames = 60, 32, True
    g = get(u.MoviePipelineGameOverrideSetting)
    # The engine's one-click cinematic switch also raises view distance and PCG quality, so film_quality.py lists the values instead.
    g.cinematic_quality_settings = False
    g.texture_streaming = u.MoviePipelineTextureStreamingMethod.NONE
    g.use_lod_zero = False
    g.use_high_quality_shadows = False
    # The defaults here are 50, which grows grass on the whole map and fills all memory.
    g.override_view_distance_scale, g.view_distance_scale = True, 1
    g.override_grass_cull_distance_scale, g.grass_cull_distance_scale = True, 1.0
    g.flush_grass_streaming = True
    v = get(u.MoviePipelineConsoleVariableSetting)
    for k, x in CINE.items():
        v.add_or_update_console_variable(k, x)
    presets[name] = c
    result.append("preset %s saved=%s samples=%d" % (path, u.EditorAssetLibrary.save_asset(path, False), samples))

q = u.get_editor_subsystem(u.MoviePipelineQueueSubsystem).get_queue()
for j in list(q.get_jobs()):
    if str(j.job_name).startswith(REEL + " "):   # other people's jobs stay
        q.delete_job(j)
# The draft job is switched off; tick it and untick the other for a quick test.
for name, on in (("MRQ_Draft", False), ("MRQ_4K", True), ("MRQ_Clay", False), ("MRQ_ClayWater", False)):
    j = q.allocate_new_job(u.MoviePipelineExecutorJob)
    j.job_name = REEL + " " + name[4:]
    j.map = u.SoftObjectPath(MAP + "." + MAP.rsplit("/", 1)[1])
    j.sequence = u.SoftObjectPath(SEQUENCE + "." + REEL)
    j.set_graph_preset(None)
    j.set_preset_origin(presets[name])
    j.set_is_enabled(on)
    if START and on:   # set_configuration, because a job with a preset origin is reset to the saved preset when the render starts
        j.set_configuration(presets[name])
        c = j.get_configuration()
        o = c.find_setting_by_class(u.MoviePipelineOutputSetting)
        o.use_custom_playback_range, o.custom_start_frame, o.custom_end_frame = True, START, END
        c.remove_setting(c.find_setting_by_class(u.MoviePipelineWaveOutput))
        j.job_name += " from frame %d" % START
if START:   # the sound of the whole film, as a tiny render that saves no pictures
    j = q.allocate_new_job(u.MoviePipelineExecutorJob)
    j.job_name = REEL + " sound only"
    j.map = u.SoftObjectPath(MAP + "." + MAP.rsplit("/", 1)[1])
    j.sequence = u.SoftObjectPath(SEQUENCE + "." + REEL)
    j.set_graph_preset(None)
    j.set_configuration(presets["MRQ_Draft"])
    c = j.get_configuration()
    c.remove_setting(c.find_setting_by_class(u.MoviePipelineImageSequenceOutput_PNG))
    o = c.find_setting_by_class(u.MoviePipelineOutputSetting)
    o.output_directory, o.output_resolution = u.DirectoryPath(OUT + "MRQ_4K"), u.IntPoint(640, 360)
    a = c.find_setting_by_class(u.MoviePipelineAntiAliasingSetting)
    a.temporal_sample_count, a.engine_warm_up_count, a.render_warm_up_count = 1, 0, 0
    c.find_setting_by_class(u.MoviePipelineGameOverrideSetting).flush_grass_streaming = False
    j.set_is_enabled(True)
for j in q.get_jobs():
    r = j.get_configuration().find_setting_by_class(u.MoviePipelineOutputSetting).output_resolution
    result.append("job %s enabled=%s %dx%d" % (j.job_name, j.is_enabled(), r.x, r.y))

# Keep a copy of the queue, so it can be loaded again after a restart.
QP = P + "/MRQ_Queue"
qa = u.load_asset(QP) if u.EditorAssetLibrary.does_asset_exist(QP) else tools.create_asset("MRQ_Queue", P, u.MoviePipelineQueue, None)
qa.copy_from(q)
result.append("queue copy %s saved=%s" % (QP, u.EditorAssetLibrary.save_asset(QP, False)))
