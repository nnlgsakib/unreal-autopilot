"""Used by roadmap.py abilities, one stage per call: setup, play, use, check, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_gas.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
SET = "/Script/GameplayAbilities.AbilitySystemTestAttributeSet"
result = c.ok(True, stage)


def mode(path):
    ed.get_editor_world().get_world_settings().set_editor_property("default_game_mode", u.load_object(None, path) if path else None)


def asc_health():
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    asc = u.GameplayStatics.get_player_pawn(w, 0).get_component_by_class(u.AbilitySystemComponent)
    assert asc, "the player has no Ability System Component"
    a = u.GameplayAttribute()
    a.import_text('(AttributeName="Health",Attribute=%s:Health,AttributeOwner="%s")' % (SET, SET))
    value, found = asc.get_gameplay_attribute_value(a)
    assert found, "Health not found on the player"
    return asc, value


if stage == "setup":
    f = c.folder()
    old = ed.get_editor_world().get_world_settings().get_editor_property("default_game_mode")
    st = {"folder": f, "old_mode": old.get_path_name() if old else None}
    c.run("game/starter.py", {"folder": f})
    c.run("game/ability.py", {"folder": f, "name": "Hurt", "attribute": "AbilitySystemTestAttributeSet.Health", "amount": -10,
                              "character": f + "/BP_PlayerCharacter"})
    mode(f + "/BP_GameMode.BP_GameMode_C")
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "use":
    asc, st["before"] = asc_health()
    st["activated"] = asc.try_activate_ability_by_class(u.load_object(None, st["folder"] + "/GA_Hurt.GA_Hurt_C"))
elif stage == "check":
    st["after"] = asc_health()[1]
elif stage == "finish":
    mode(st["old_mode"])
    c.cleanup(st["folder"])
    good = st.get("activated") is True and abs(st.get("before", 0) - st.get("after", 0) - 10) < 0.01
    result = c.ok(good, "player got the ability at BeginPlay; activated %s; Health %s then %s (effect: -10)"
                  % (st.get("activated"), st.get("before"), st.get("after")))
state_file.write_text(json.dumps(st))
