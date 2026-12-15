"""Used by roadmap.py ui-umg, one stage per call: setup, play, hud, stop, menu_mode, play, menu, quitcheck, stop, finish."""
import importlib
import json
import pathlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
stage = sys.argv[1]
state_file = pathlib.Path(u.Paths.project_saved_dir()).resolve() / "Autopilot/roadmap_ui.json"
st = json.loads(state_file.read_text()) if state_file.exists() and stage != "setup" else {}
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
result = c.ok(True, stage)


def mode(path):
    ed.get_editor_world().get_world_settings().set_editor_property("default_game_mode", u.load_object(None, path) if path else None)


def widgets(name):
    w = ed.get_game_world()
    assert w, "Play mode is not running"
    return [x for x in u.WidgetLibrary.get_all_widgets_of_class(w, u.load_asset(st["ui"] + "/" + name).generated_class(), False)]


if stage == "setup":
    f = c.folder()
    old = ed.get_editor_world().get_world_settings().get_editor_property("default_game_mode")
    st = {"folder": f, "ui": f + "/UI", "old_mode": old.get_path_name() if old else None}
    c.run("game/starter.py", {"folder": f})
    level = ed.get_editor_world().get_path_name().split(".")[0]
    c.run("game/ui.py", {"folder": st["ui"], "hud_for": f + "/BP_GameMode", "menu": {"title": "Test", "play_level": level}})
    mode(f + "/BP_GameMode.BP_GameMode_C")
elif stage == "play":
    u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_begin_play()
elif stage == "stop":
    if ed.get_game_world():
        u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
elif stage == "hud":
    h = widgets("WBP_HUD")
    st["hud_count"], st["hud_shown"] = len(h), bool(h) and h[0].is_in_viewport()
    if h:
        h[0].call_method("SetScore", (7.0,))
        h[0].call_method("SetHealth", (0.25,))
        st["score_text"] = str(h[0].get_editor_property("ScoreText").get_text())
        st["health"] = round(h[0].get_editor_property("HealthBar").get_editor_property("percent"), 3)
elif stage == "menu_mode":
    mode(st["ui"] + "/BP_MenuGameMode.BP_MenuGameMode_C")
elif stage == "menu":
    m = widgets("WBP_MainMenu")
    pc = u.GameplayStatics.get_player_controller(ed.get_game_world(), 0)
    st["menu_shown"], st["cursor"] = bool(m) and m[0].is_in_viewport(), pc.get_editor_property("show_mouse_cursor")
    st["pawn"] = bool(u.GameplayStatics.get_player_pawn(ed.get_game_world(), 0))
    if m:
        m[0].get_editor_property("QuitButton").on_clicked.broadcast()   # the click event, as the button sends it
elif stage == "quitcheck":
    st["quit_worked"] = ed.get_game_world() is None
elif stage == "finish":
    mode(st["old_mode"])
    c.cleanup(st["folder"])
    good = (st.get("hud_shown") and st.get("hud_count") == 1 and "7" in st.get("score_text", "") and st.get("health") == 0.25
            and st.get("menu_shown") and st.get("cursor") and not st.get("pawn") and st.get("quit_worked"))
    result = c.ok(good, "HUD on screen %s, SetScore(7) shows '%s', SetHealth(0.25) bar %s; menu on screen %s, cursor %s, "
                  "no body %s, Quit button ends the game %s" % (st.get("hud_shown"), st.get("score_text"), st.get("health"),
                  st.get("menu_shown"), st.get("cursor"), not st.get("pawn"), st.get("quit_worked")))
state_file.write_text(json.dumps(st))
