"""Used by roadmap.py destruction-vehicles, one stage per call: setup, play, before, hit, after, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_destruct.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
result = c.ok(True, stage)


def comp():
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    a = [x for x in u.GameplayStatics.get_all_actors_of_class(w, u.GeometryCollectionActor) if x.get_actor_label() == "Breakable_Cube"]
    assert a, "no Breakable_Cube in Play mode"
    return a[0].geometry_collection_component


if stage == "setup":
    f = c.folder()
    st = {"folder": f}
    r = c.run("game/destructible.py", {"folder": f, "pieces": [12, 12], "at": [0, 0, -40000]})   # far below, in the air
    a = [x for x in c.A.get_all_level_actors() if x.get_actor_label() == r["placed"]][0]
    st["parts"] = len(a.geometry_collection_component.get_initial_local_rest_transforms())
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "before":
    st["broken_before"] = comp().is_root_broken()
elif stage == "hit":
    comp().crumble_active_clusters()
elif stage == "after":
    st["broken_after"] = comp().is_root_broken()
elif stage == "finish":
    c.cleanup(st["folder"], ["Breakable_Cube"])
    good = st.get("parts") == 13 and st.get("broken_before") is False and st.get("broken_after") is True
    result = c.ok(good, "cube fractured into %s parts (12 asked); in Play whole at first %s, broken after Crumble %s"
                  % ((st.get("parts") or 1) - 1, st.get("broken_before") is False, st.get("broken_after")))
state_file.write_text(json.dumps(st))
