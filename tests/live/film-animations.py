import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
f = c.folder()
shots = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_shots.py"
try:
    a = c.A.spawn_actor_from_class(u.SkeletalMeshActor, u.Vector(0, 0, -50000))
    a.set_actor_label("RoadmapActor")
    a.skeletal_mesh_component.set_skeletal_mesh_asset(u.load_asset(c.TUT + "TutorialTPP"))
    level = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name().split(".")[0]
    shots.parent.mkdir(parents=True, exist_ok=True)
    shots.write_text("SEQUENCE = %r\nMAP = %r\nFPS = 30\nSHOTS = [('S1', 0, 60, 35, 4.0, [(0, 300)], (300, 0, -49900, 0, 180), (300, 0, -49900, 0, 180), 0)]\n"
                     "ANIMATIONS = [('RoadmapActor', %r, 0, 30), ('RoadmapActor', %r, 30, 60)]\n"
                     % (f + "/LS_Roadmap", level, c.TUT + "Tutorial_Walk_Fwd", c.TUT + "Tutorial_Idle"), encoding="utf-8")
    argv, sys.argv = sys.argv, [str(c.SCRIPTS / "film/build_reel.py"), str(shots)]
    try:
        import runpy
        runpy.run_path(sys.argv[0], run_name="__main__")
    finally:
        sys.argv = argv
    ls = u.load_asset(f + "/LS_Roadmap")
    sections = [s for b in ls.get_bindings() for t in b.get_tracks() if isinstance(t, u.MovieSceneSkeletalAnimationTrack) for s in t.get_sections()]
    anims = [s.get_editor_property("params").get_editor_property("animation").get_name() for s in sections]
    result = c.ok(anims == ["Tutorial_Walk_Fwd", "Tutorial_Idle"] or sorted(anims) == ["Tutorial_Idle", "Tutorial_Walk_Fwd"],
                  "animation sections in the shot: %s" % (", ".join(anims) or "none"))
finally:
    shots.unlink(missing_ok=True)
    c.cleanup(f, ["RoadmapActor"])
