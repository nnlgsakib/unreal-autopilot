"""Used by roadmap.py open-worlds, one stage per call: setup, play, check, stop, finish.
Makes a partitioned level with Data Layers; the layer "Night" starts unloaded. The level open before is reopened at the end."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_world.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
les = u.get_editor_subsystem(u.LevelEditorSubsystem)
result = c.ok(True, stage)


def meshes(w):
    return sorted(a.static_mesh_component.static_mesh.get_name() for a in u.GameplayStatics.get_all_actors_of_class(w, u.StaticMeshActor))


if stage == "setup":
    f = c.folder()
    st = {"folder": f, "old_level": ed.get_editor_world().get_path_name().split(".")[0]}
    les.save_current_level()
    level = f + "/L_World"
    c.run("game/open_world.py", {"level": level, "layers": ["Day", "Night"], "unloaded": ["Night"],
                                 "actors": [["/Engine/BasicShapes/Cube", 0, 0, 0, "Day"], ["/Engine/BasicShapes/Cone", 300, 0, 0, "Night"],
                                            ["/Engine/BasicShapes/Sphere", 600, 0, 0, ""]]})
    D = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
    st["layers"] = len(D.get_all_data_layers())
    ext = pathlib.Path(u.Paths.project_content_dir()).resolve() / "__ExternalActors__" / level.replace("/Game/", "")
    st["actor_files"] = len(list(ext.rglob("*.uasset")))
    st["editor_meshes"] = meshes(ed.get_editor_world())
elif stage == "play":
    les.editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        les.editor_request_end_play()
elif stage == "check":
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    st["play_meshes"] = meshes(w)
elif stage == "finish":
    if st.get("old_level"):
        les.load_level(st["old_level"])
    c.cleanup(st["folder"])
    for sub in ("__ExternalActors__", "__ExternalObjects__"):   # the level's one-file-per-actor folders
        d = pathlib.Path(u.Paths.project_content_dir()).resolve() / sub / st["folder"].replace("/Game/", "")
        u.EditorAssetLibrary.delete_directory("/Game/%s/%s" % (sub, st["folder"].replace("/Game/", "")))
        __import__("shutil").rmtree(d, ignore_errors=True)
    good = (st.get("layers") == 2 and st.get("actor_files", 0) >= 3 and st.get("editor_meshes") == ["Cone", "Cube", "Sphere"]
            and st.get("play_meshes") == ["Cube", "Sphere"])
    result = c.ok(good, "partitioned level: %s Data Layers, %s actor files (one per actor); editor shows %s, Play shows %s (Night layer off)"
                  % (st.get("layers"), st.get("actor_files"), st.get("editor_meshes"), st.get("play_meshes")))
state_file.write_text(json.dumps(st))
