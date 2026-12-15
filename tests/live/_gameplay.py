"""Used by roadmap.py gameplay-basics, one stage per call: setup, play, push, check, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_gameplay.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)


def player():
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    return w, u.GameplayStatics.get_player_pawn(w, 0), u.GameplayStatics.get_player_controller(w, 0)


def console(command):
    u.SystemLibrary.execute_console_command(player()[0], command)


# Real keys, forced each frame by the engine's Enhanced Input commands: tests key bindings, modifiers and movement.
KEYS = ("W", "Mouse2D X=5 Y=0")


if stage == "setup":
    f = c.folder()
    ws = ed.get_editor_world().get_world_settings()
    old = ws.get_editor_property("default_game_mode")
    st = {"folder": f, "old_mode": old.get_path_name() if old else None}
    c.run("game/starter.py", {"folder": f, "use_in_level": True, "save": {"Score": "float", "Name": "string"}})
    # a floor under the player start, far from the level's own things
    st["start"] = [0, 0, 100000]
    floor = c.A.spawn_actor_from_object(u.load_asset("/Engine/BasicShapes/Cube"), u.Vector(0, 0, 100000 - 100))
    floor.set_actor_scale3d(u.Vector(100, 100, 1))
    floor.set_actor_label("RoadmapFloor")
    ps = c.A.spawn_actor_from_class(u.PlayerStart, u.Vector(0, 0, 100000 + 100))
    ps.set_actor_label("RoadmapStart")
    result = c.ok(True, "made")
elif stage == "play":
    ls = u.get_editor_subsystem(u.LevelEditorSubsystem)
    ls.editor_request_begin_play()
    result = c.ok(True, "play requested")
elif stage == "push":
    w, pawn, pc = player()
    st["pawn_class"] = pawn.get_class().get_name()
    st["at"] = [pawn.get_actor_location().x, pawn.get_actor_location().y]
    st["yaw"] = pc.get_control_rotation().yaw
    for k in KEYS:
        console("Input.+key " + k)
    result = c.ok(True, "pushing")
elif stage == "check":
    w, pawn, pc = player()
    for k in KEYS:
        console("Input.-key " + k.split()[0])
    loc = pawn.get_actor_location()
    st["moved"] = ((loc.x - st["at"][0]) ** 2 + (loc.y - st["at"][1]) ** 2) ** 0.5
    st["turned"] = abs(pc.get_control_rotation().yaw - st["yaw"])
    result = c.ok(True, "checked")
elif stage == "stop":   # Play mode ends on the next frame, and the editor world is not reachable until then
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
    result = c.ok(True, "stop requested")
elif stage == "finish":
    try:   # save game: write, read back, delete
        cls = u.load_asset(st["folder"] + "/BP_SaveData").generated_class()
        s = u.GameplayStatics.create_save_game_object(cls)
        s.set_editor_property("Score", 42.5)
        s.set_editor_property("Name", "roadmap")
        u.GameplayStatics.save_game_to_slot(s, "RoadmapTest", 0)
        back = u.GameplayStatics.load_game_from_slot("RoadmapTest", 0)
        st["saved"] = bool(back) and back.get_editor_property("Score") == 42.5 and back.get_editor_property("Name") == "roadmap"
        u.GameplayStatics.delete_game_in_slot("RoadmapTest", 0)
    except Exception as e:
        st["saved"], st["save_error"] = False, str(e)[:150]
    finally:
        ws = ed.get_editor_world().get_world_settings()
        ws.set_editor_property("default_game_mode", u.load_object(None, st["old_mode"]) if st["old_mode"] else None)
        c.cleanup(st["folder"], ["RoadmapFloor", "RoadmapStart"])
    good = st.get("pawn_class", "").startswith("BP_PlayerCharacter") and st.get("moved", 0) > 100 and st.get("turned", 0) > 5 and st["saved"]
    result = c.ok(good, "player %s; W held 2 s moved it %.0f cm; mouse turned it %.0f deg; save game %s"
                  % (st.get("pawn_class"), st.get("moved", 0), st.get("turned", 0), "ok" if st["saved"] else "failed " + st.get("save_error", "")))
state_file.write_text(json.dumps(st))
