"""Used by roadmap.py multiplayer, one stage per call: setup, play, move, check, stop, finish.
Play mode as a listen server with a second player, in one process. Editor play settings are put back at the end."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)
from editor_toolset.toolsets.object import ObjectTools as O  # noqa: E402

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_mp.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
PLAY = u.find_object(None, "/Script/UnrealEd.Default__LevelEditorPlaySettings")   # its fields are private: ObjectTools reaches them
KEYS = ["PlayNumberOfClients", "PlayNetMode", "RunUnderOneProcess"]
result = c.ok(True, stage)


def mode(path):
    ed.get_editor_world().get_world_settings().set_editor_property("default_game_mode", u.load_object(None, path) if path else None)


def worlds():
    ws = u.EditorLevelLibrary.get_pie_worlds(False)
    server = [w for w in ws if u.SystemLibrary.is_server(w)]
    client = [w for w in ws if not u.SystemLibrary.is_server(w)]
    assert server and client, "need a server and a client world, got %d worlds" % len(ws)
    return server[0], client[0]


def pawns(w):
    return [a for a in u.GameplayStatics.get_all_actors_of_class(w, u.Character) if a.get_class().get_name() == "BP_PlayerCharacter_C"]


if stage == "setup":
    f = c.folder()
    old = ed.get_editor_world().get_world_settings().get_editor_property("default_game_mode")
    st = {"folder": f, "old_mode": old.get_path_name() if old else None, "old_play": json.loads(O.get_properties(PLAY, KEYS))}
    c.run("game/starter.py", {"folder": f})
    mode(f + "/BP_GameMode.BP_GameMode_C")
    O.set_properties(PLAY, json.dumps({"PlayNumberOfClients": 2, "PlayNetMode": "PIE_ListenServer", "RunUnderOneProcess": True}))
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "move":   # the server moves its own player 5 m; replication must carry that to the client
    s, cl = worlds()
    st["server_pawns"], st["client_pawns"] = len(pawns(s)), len(pawns(cl))
    p = u.GameplayStatics.get_player_pawn(s, 0)
    to = p.get_actor_location() + u.Vector(500, 0, 0)
    p.set_actor_location(to, False, True)
    st["to"] = [to.x, to.y]
elif stage == "check":
    s, cl = worlds()
    mine = u.GameplayStatics.get_player_pawn(cl, 0)
    other = [p for p in pawns(cl) if p != mine]
    st["gap"] = min(((p.get_actor_location().x - st["to"][0]) ** 2 + (p.get_actor_location().y - st["to"][1]) ** 2) ** 0.5 for p in other) if other else -1
elif stage == "finish":
    O.set_properties(PLAY, json.dumps(st["old_play"]))
    mode(st["old_mode"])
    c.cleanup(st["folder"])
    back = json.loads(O.get_properties(PLAY, KEYS)) == st["old_play"]
    good = st.get("server_pawns") == 2 and st.get("client_pawns") == 2 and 0 <= st.get("gap", -1) < 50 and back
    result = c.ok(good, "listen server and client: %s and %s players; server moved its player 5 m, client sees it %.0f cm from there; "
                  "play settings restored %s" % (st.get("server_pawns"), st.get("client_pawns"), st.get("gap", -1), back))
state_file.write_text(json.dumps(st))
