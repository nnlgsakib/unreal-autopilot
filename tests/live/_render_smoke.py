"""Used by roadmap.py render-crash: a 30-frame 640x360 render of a new one-shot sequence, started with the bridge on."""
import importlib
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
assert hasattr(u, "MoviePipelinePrimaryConfig"), "the Movie Render Queue plugin is off in this project"
f = c.folder()
level = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().split(".")[0]
shots = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_render.py"
shots.write_text("SEQUENCE = %r\nMAP = %r\nFPS = 30\nSHOTS = [('S1', 0, 30, 35, 4.0, [(0, 500)], (-500, 0, 200, -10, 0), (-400, 0, 200, -10, 0), 0)]\n"
                 % (f + "/LS_Smoke", level), encoding="utf-8")
import runpy  # noqa: E402
argv, sys.argv = sys.argv, [str(c.SCRIPTS / "film/build_reel.py"), str(shots)]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    sys.argv = argv
q = u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
for j in list(q.get_queue().get_jobs()):
    if str(j.job_name) == "RoadmapSmoke":
        q.get_queue().delete_job(j)
j = q.get_queue().allocate_new_job(u.MoviePipelineExecutorJob)
j.job_name = "RoadmapSmoke"
j.map = u.SoftObjectPath(level + "." + level.rsplit("/", 1)[1])
j.sequence = u.SoftObjectPath(f + "/LS_Smoke.LS_Smoke")
cfg = j.get_configuration()
o = cfg.find_or_add_setting_by_class(u.MoviePipelineOutputSetting)
o.output_directory = u.DirectoryPath(str(pathlib.Path(u.Paths.project_saved_dir()).resolve() / "MovieRenders/RoadmapSmoke"))
o.output_resolution = u.IntPoint(640, 360)
cfg.find_or_add_setting_by_class(u.MoviePipelineDeferredPassBase)
cfg.find_or_add_setting_by_class(u.MoviePipelineImageSequenceOutput_PNG)
q.render_queue_with_executor(u.MoviePipelinePIEExecutor)
result = c.ok(True, "render started")
