"""Game screens: an in-game HUD and a main menu, Blueprint only.

python ue.py py game/ui.py '{"folder": "/Game/MyGame/UI", "hud_for": "/Game/MyGame/BP_GameMode",
    "menu": {"play_level": "/Game/Maps/Level1", "title": "My Game"}}'

HUD: WBP_HUD with a score text and a health bar, and functions SetScore(Value) and SetHealth(Percent) for game logic
(call them from any Blueprint: Get HUD widget, or keep a reference where it is made). BP_GameHUD (an Unreal HUD class)
puts it on screen. hud_for: a game mode Blueprint whose HUD Class becomes BP_GameHUD; its own graphs are not changed.
menu (optional): WBP_MainMenu with a title, Play (opens play_level) and Quit, plus BP_MenuHUD and BP_MenuGameMode (no
player body, mouse cursor on). Set BP_MenuGameMode as GameMode Override in the menu level's World Settings.
Change the look afterwards with UMGToolSet tools or in the widget editor. Running it again replaces these assets.
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Game/UI", "hud_for": "", "menu": None}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
F, EA, tools = c["folder"], u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
T = u.get_default_object(u.UMGToolSet)


def fresh_path(name):
    if EA.does_asset_exist(F + "/" + name):
        EA.delete_asset(F + "/" + name)
    return name


def widget_bp(name):
    w = T.call_method("CreateWidgetBlueprint", (F, fresh_path(name), u.UserWidget))
    assert w, "could not make %s/%s; a deleted asset of that name may still be loaded: use another folder or restart" % (F, name)
    return w


def add(wbp, cls, name, parent=None, **props):
    info = T.call_method("AddWidget", (wbp, cls, name, parent, -1))
    assert info.widget, "could not add %s to %s" % (name, wbp.get_name())
    for k, v in props.items():
        info.widget.set_editor_property(k, v)
    return info


def place(info, anchor, offset, size=None, align=(0, 0)):
    s = info.slot   # a CanvasPanelSlot
    s.set_anchors(u.Anchors(minimum=u.Vector2D(*anchor), maximum=u.Vector2D(*anchor)))
    s.set_alignment(u.Vector2D(*align))
    s.set_position(u.Vector2D(*offset))
    if size:
        s.set_size(u.Vector2D(*size))
    else:
        s.set_auto_size(True)


def text(t, size=24):
    f = u.SlateFontInfo()
    f.set_editor_property("font_object", u.load_object(None, "/Engine/EngineFonts/Roboto.Roboto"))
    f.set_editor_property("typeface_font_name", "Bold")
    f.set_editor_property("size", size)
    return {"text": u.Text(t), "font": f}


def blueprint(name, parent):
    fresh_path(name)
    f = u.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    bp = tools.create_asset(name, F, u.Blueprint, f)
    assert bp, "could not make %s/%s" % (F, name)
    return bp


def function(bp, name, param, body):
    g = B.add_function_graph(bp, name)
    B.add_function_param(g, param, "float", True)
    B.write_graph_dsl(g, "(fn %s (%s)\n  %s)" % (name, param, body))


def compile_widget(wbp):
    ok = T.call_method("CompileWidgetBlueprint", (wbp,))
    assert ok, "%s did not compile" % wbp.get_name()


made = []

# --- HUD -----------------------------------------------------------------------------------------------------------
hud = widget_bp("WBP_HUD")
root = add(hud, u.CanvasPanel, "Root")
score = add(hud, u.TextBlock, "ScoreText", root.widget, **text("Score: 0"))
place(score, (0, 0), (40, 30))
bar = add(hud, u.ProgressBar, "HealthBar", root.widget, percent=1.0)
place(bar, (0, 0), (40, 80), (300, 24))
for w in (score.widget, bar.widget):
    T.call_method("ToggleWidgetAsVariable", (hud, w, True))
compile_widget(hud)
function(hud, "SetScore", "Value", '(Widget|SetText(Text) :self (Variables|WBP_HUD|GetScoreText) :InText '
         '(Utilities|Text|ToText(String) (Utilities|String|Append :A "Score: " :B (Utilities|String|ToString(Float) Value))))')
function(hud, "SetHealth", "Percent", "(Class|ProgressBar|SetPercent :self (Variables|WBP_HUD|GetHealthBar) :Percent Percent)")
compile_widget(hud)
made.append(F + "/WBP_HUD")


def screen_hud(name, widget, menu):
    """An Unreal HUD class that puts the widget on screen when the game starts."""
    h = blueprint(name, u.HUD)
    lines = ['(bind w (UserInterface|CreateWidget "%s" (HUD|GetOwningPlayerController)))' % widget.generated_class().get_path_name(),
             "(UserInterface|Viewport|AddtoViewport w)"]
    if menu:
        lines += ["(Class|PlayerController|SetShowMouseCursor :self (HUD|GetOwningPlayerController) :bShowMouseCursor true)",
                  "(Input|SetInputModeUIOnly (HUD|GetOwningPlayerController) w)"]
    B.write_graph_dsl(B.get_graph(h, "EventGraph"), "(event EventBeginPlay\n  %s)" % "\n  ".join(lines))
    B.compile_blueprint(h, True)
    made.append(F + "/" + name)
    return h


game_hud = screen_hud("BP_GameHUD", hud, False)
if c["hud_for"]:
    gm = u.load_asset(c["hud_for"])
    u.get_default_object(gm.generated_class()).set_editor_property("hud_class", game_hud.generated_class())
    B.compile_blueprint(gm, True)
    EA.save_loaded_asset(gm)

# --- main menu -----------------------------------------------------------------------------------------------------
if c["menu"]:
    m = {"title": "My Game", "play_level": ""}
    m.update(c["menu"])
    menu = widget_bp("WBP_MainMenu")
    root = add(menu, u.CanvasPanel, "Root")
    box = add(menu, u.VerticalBox, "Items", root.widget)
    place(box, (0.5, 0.5), (0, 0), align=(0.5, 0.5))
    add(menu, u.TextBlock, "Title", box.widget, **text(m["title"], 48))
    for name, label in (("PlayButton", "Play"), ("QuitButton", "Quit")):
        b = add(menu, u.Button, name, box.widget)
        add(menu, u.TextBlock, name + "Label", b.widget, **text(label))
        T.call_method("ToggleWidgetAsVariable", (menu, b.widget, True))
    compile_widget(menu)
    g = B.get_graph(menu, "EventGraph")
    for name in ("PlayButton", "QuitButton"):
        T.call_method("BindToEventProperty", (menu, "OnClicked", name, u.Button))
    # Bound events are named like OnClicked(PlayButton): quoted, or the brackets break the graph language.
    names = {n: '"OnClicked(%s)"' % n for n in ("PlayButton", "QuitButton")}
    level = m["play_level"].rsplit("/", 1)[-1]
    play = '(Game|OpenLevel(byName) :LevelName "%s")' % level if level else '(Development|PrintString "set play_level")'
    B.write_graph_dsl(g, "(event %s\n  %s)\n\n(event %s\n  (Game|QuitGame))\n" % (names["PlayButton"], play, names["QuitButton"]))
    compile_widget(menu)
    made.append(F + "/WBP_MainMenu")
    menu_hud = screen_hud("BP_MenuHUD", menu, True)
    mgm = blueprint("BP_MenuGameMode", u.GameModeBase)
    B.compile_blueprint(mgm)
    d = u.get_default_object(mgm.generated_class())
    d.set_editor_property("hud_class", menu_hud.generated_class())
    d.set_editor_property("default_pawn_class", None)   # no body in the menu
    B.compile_blueprint(mgm, True)
    made.append(F + "/BP_MenuGameMode")

for p in made:
    EA.save_loaded_asset(u.load_asset(p))
result = {"made": made, "hud_on": c["hud_for"] or None}
