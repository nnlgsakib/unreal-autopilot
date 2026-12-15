"""Used by roadmap.py vehicles, one stage per call: setup, play, start, sample, check, stop, finish.
Needs the Vehicle content pack in /Game/Vehicles and the ChaosVehiclesPlugin plugin."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_vehicle.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
result = c.ok(True, stage)


def mode(path):
    ed.get_editor_world().get_world_settings().set_editor_property("default_game_mode", u.load_object(None, path) if path else None)


def car():
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    p = u.GameplayStatics.get_player_pawn(w, 0)
    assert p and p.get_class().get_name() == "BP_Car_C", "the player is not the car: %s" % p
    return w, p


if stage == "setup":
    f = c.folder()
    old = ed.get_editor_world().get_world_settings().get_editor_property("default_game_mode")
    st = {"folder": f, "old_mode": old.get_path_name() if old else None}
    c.run("game/vehicle.py", {"folder": f})
    mode(f + "/BP_CarGameMode.BP_CarGameMode_C")
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.SystemLibrary.execute_console_command(ed.get_game_world(), "Input.-key W")
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "start":   # the car has settled on its wheels: note where, then hold W
    w, p = car()
    st["from"] = [p.get_actor_location().x, p.get_actor_location().y]
    u.SystemLibrary.execute_console_command(w, "Input.+key W")
elif stage in ("sample", "check"):   # top speed over the samples: the test level has walls a few metres ahead
    w, p = car()
    st["speed"] = max(st.get("speed", 0), p.get_editor_property("vehicle_movement_component").get_forward_speed() / 100.0)   # m/s
    at = p.get_actor_location()
    st["moved"] = ((at.x - st["from"][0]) ** 2 + (at.y - st["from"][1]) ** 2) ** 0.5 / 100.0
    if stage == "check":
        u.SystemLibrary.execute_console_command(w, "Input.-key W")
elif stage == "finish":
    mode(st["old_mode"])
    c.cleanup(st["folder"])
    good = st.get("speed", 0) > 3 and st.get("moved", 0) > 3
    result = c.ok(good, "car holding W for 4 s: top speed %.1f m/s (%.0f km/h), moved %.1f m"
                  % (st.get("speed", 0), st.get("speed", 0) * 3.6, st.get("moved", 0)))
state_file.write_text(json.dumps(st))
