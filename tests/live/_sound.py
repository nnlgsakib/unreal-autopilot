"""Used by roadmap.py game-audio, one stage per call: setup, play, check, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_sound.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
result = c.ok(True, stage)

if stage == "setup":
    f = c.folder()
    st = {"folder": f}
    c.run("game/sound.py", {"folder": f, "name": "Loop", "wave": "/Engine/EngineSounds/WhiteNoise", "loop": True, "volume": 0.05,
                            "falloff": [200, 2000], "at": [0, 0, 200]})
    c.run("game/sound.py", {"folder": f, "name": "Once", "wave": "/Engine/EngineSounds/1kSineTonePing", "loop": False, "volume": 0.05,
                            "at": [0, 0, 200]})
    st["once_seconds"] = u.load_asset("/Engine/EngineSounds/1kSineTonePing").get_editor_property("duration")
    st["att"] = bool(u.load_asset(f + "/MS_Loop").get_editor_property("attenuation_settings"))
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "check":
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    amb = {a.get_actor_label(): a for a in u.GameplayStatics.get_all_actors_of_class(w, u.AmbientSound)}
    st["loop_playing"] = amb["Sound_Loop"].audio_component.is_playing()
    st["once_playing"] = amb["Sound_Once"].audio_component.is_playing()
elif stage == "finish":
    c.cleanup(st["folder"], ["Sound_Loop", "Sound_Once"])
    good = st.get("loop_playing") is True and st.get("once_playing") is False and st.get("att") and st.get("once_seconds", 9) < 4
    result = c.ok(good, "after 4 s in Play: looping MetaSound playing %s, one-shot (%.1f s) stopped %s, 3D falloff on the loop %s"
                  % (st.get("loop_playing"), st.get("once_seconds", 0), st.get("once_playing") is False, st.get("att")))
state_file.write_text(json.dumps(st))
