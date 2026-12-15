"""Used by roadmap.py ai, one stage per call: setup, place, play, first, second, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_ai.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
result = c.ok(True, stage)


def mode(path):
    ed.get_editor_world().get_world_settings().set_editor_property("default_game_mode", u.load_object(None, path) if path else None)


def gap():
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    enemy = [a for a in u.GameplayStatics.get_all_actors_of_class(w, u.Character) if a.get_class().get_name() == "BP_Enemy_C"]
    assert enemy, "no enemy in Play mode"
    return u.GameplayStatics.get_player_pawn(w, 0).get_distance_to(enemy[0])


if stage == "setup":
    f = c.folder()
    old = ed.get_editor_world().get_world_settings().get_editor_property("default_game_mode")
    st = {"folder": f, "old_mode": old.get_path_name() if old else None}
    c.run("game/starter.py", {"folder": f})
    mode(f + "/BP_GameMode.BP_GameMode_C")
    start = [a for a in c.A.get_all_level_actors() if isinstance(a, u.PlayerStart)][0].get_actor_location()
    st["start"] = [start.x, start.y, start.z]
    r = c.run("game/enemy.py", {"folder": f + "/AI", "nav": [start.x, start.y, start.z, 3000]})
    st["nav_added"] = r["nav_added"]
elif stage == "place":   # after the navigation mesh is built: the farthest reachable point found within 15 m
    w, start = ed.get_editor_world(), u.Vector(*st["start"])
    origin = u.NavigationSystemV1.project_point_to_navigation(w, start, None, None, u.Vector(300, 300, 1000))
    assert origin, "no navigation mesh at the player start"
    pts = [u.NavigationSystemV1.get_random_reachable_point_in_radius(w, origin, 1500) for _ in range(300)]
    p = max([q for q in pts if q], key=lambda q: (q - origin).length())
    assert (p - origin).length() > 400, "the reachable area at the player start is under 4 m wide"
    e = c.A.spawn_actor_from_class(u.load_asset(st["folder"] + "/AI/BP_Enemy").generated_class(), p + u.Vector(0, 0, 100))
    e.set_actor_label("Enemy")
    st["placed"] = (p - origin).length()
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "first":
    st["first"] = gap()
elif stage == "second":
    st["second"] = gap()
elif stage == "finish":
    mode(st["old_mode"])
    c.cleanup(st["folder"], ["Enemy"] + ([st["nav_added"]] if st.get("nav_added") else []))
    p0, a, b = st.get("placed", 0), st.get("first", 0), st.get("second", 0)
    result = c.ok(p0 > 400 and a and b and b < p0 - 200 and b <= a + 50, "placed %.0f cm from the player; in Play %.0f cm, 4 s later %.0f cm "
                  "(nav volume %s)" % (p0, a, b, "added by the test" if st.get("nav_added") else "already in the level"))
state_file.write_text(json.dumps(st))
