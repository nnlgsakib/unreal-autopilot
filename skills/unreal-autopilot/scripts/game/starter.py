"""A playable start for any project, Blueprint only: input actions and key bindings (Enhanced Input), a player character
with a camera, a player controller, a game mode and a save game class.

python ue.py py game/starter.py '{"folder": "/Game/Game", "camera": "third", "mesh": "/Game/Hero/SK_Hero",
    "anim_bp": "/Game/Hero/ABP_Hero", "save": {"Score": "float", "Level": "int"}, "use_in_level": true}'

Makes in folder: IA_<Name>_Move, _Look, _Jump (Name is the folder's last part), IMC_Default (WASD, arrows, mouse, space, gamepad), BP_PlayerController
(adds IMC_Default), BP_PlayerCharacter (move, look, jump), BP_GameMode, BP_SaveData.
camera: "third" (spring arm behind) or "first" (eye height). mesh, anim_bp: optional; without a mesh the player is an
invisible capsule. save: variables of BP_SaveData (bool int float string name text Vector Rotator Transform).
use_in_level: set BP_GameMode as the open level's GameMode Override (World Settings). This changes the user's level: ask.
Running it again replaces these assets. Change game logic afterwards with the graph language (blueprints.md).
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Game", "camera": "third", "mesh": "", "anim_bp": "", "save": {"Score": "float"}, "use_in_level": False}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
F, EA, tools = c["folder"], u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
sds, L = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary


def fresh(name, cls, factory):
    if EA.does_asset_exist(F + "/" + name):
        EA.delete_asset(F + "/" + name)
    a = tools.create_asset(name, F, cls, factory)
    assert a, "could not make %s/%s; a deleted asset of that name may still be loaded: use another folder or restart" % (F, name)
    return a


def blueprint(name, parent):
    f = u.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    return fresh(name, u.Blueprint, f)


def action(name, kind):
    a = fresh(name, u.InputAction, u.InputAction_Factory())
    a.set_editor_property("value_type", kind)
    return a


def modifier(cls, owner, **props):
    m = u.new_object(cls, owner)
    for k, v in props.items():
        m.set_editor_property(k, v)
    return m


# --- input ---------------------------------------------------------------------------------------------------------
A2 = u.InputActionValueType.AXIS2D
# Input event nodes are found by the action's name only: with two actions called IA_Move (the templates have one), the
# character silently listened to the other one. So the names carry the folder name, and the end checks the result.
P = "IA_" + "".join(ch for ch in F.rsplit("/", 1)[1] if ch.isalnum()) + "_"
move, look, jump = action(P + "Move", A2), action(P + "Look", A2), action(P + "Jump", u.InputActionValueType.BOOLEAN)
imc = fresh("IMC_Default", u.InputMappingContext, u.InputMappingContext_Factory())
swz, neg = (lambda: modifier(u.InputModifierSwizzleAxis, imc)), (lambda **k: modifier(u.InputModifierNegate, imc, **k))
dead = lambda: modifier(u.InputModifierDeadZone, imc)   # noqa: E731
BINDS = [   # action, key, modifiers: Move is (right, forward), so W and S swap the axis
    (move, "W", [swz]), (move, "S", [swz, neg]), (move, "A", [neg]), (move, "D", []),
    (move, "Up", [swz]), (move, "Down", [swz, neg]), (move, "Left", [neg]), (move, "Right", []),
    (move, "Gamepad_Left2D", [dead]), (look, "Mouse2D", [lambda: neg(x=False, y=True, z=False)]),
    (look, "Gamepad_Right2D", [dead]), (jump, "SpaceBar", []), (jump, "Gamepad_FaceButton_Bottom", []),
]
for a, key, _ in BINDS:
    k = u.Key()
    k.import_text(key)
    imc.map_key(a, k)
data = imc.get_editor_property("default_key_mappings")
maps = list(data.get_editor_property("mappings"))
for m, (_, key, mods) in zip(maps, BINDS):
    m.set_editor_property("modifiers", [f() for f in mods])
data.set_editor_property("mappings", maps)
imc.set_editor_property("default_key_mappings", data)

# --- player controller: adds the key bindings for the local player --------------------------------------------------
pc = blueprint("BP_PlayerController", u.PlayerController)
B.write_graph_dsl(B.get_graph(pc, "EventGraph"), """(event EventBeginPlay
  (Utilities|FlowControl|DelayUntilNextTick)
  (if (Pawn|IsLocalPlayerController)
    (Input|AddMappingContext (LocalPlayerSubsystems|GetEnhancedInputLocalPlayerSubsystem) "%s/IMC_Default.IMC_Default" 0 "(bIgnoreAllPressedKeysUntilRelease=True,bForceImmediately=False,bNotifyUserSettings=False)")))
""" % F)

# --- character: camera, mesh, input --------------------------------------------------------------------------------
ch = blueprint("BP_PlayerCharacter", u.Character)
root = sds.k2_gather_subobject_data_for_blueprint(ch)


def component(cls, name, parent):
    h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=ch))
    assert not str(fail), str(fail)
    sds.rename_subobject(h, name)
    return h, L.get_object(L.get_data(h))


capsule = root[1] if len(root) > 1 else root[0]
if c["camera"] == "third":
    arm_h, arm = component(u.SpringArmComponent, "CameraBoom", capsule)
    arm.set_editor_property("target_arm_length", 400.0)
    arm.set_editor_property("use_pawn_control_rotation", True)
    arm.set_editor_property("relative_location", u.Vector(0, 0, 60))
    _, cam = component(u.CameraComponent, "FollowCamera", arm_h)
else:
    _, cam = component(u.CameraComponent, "FirstPersonCamera", capsule)
    cam.set_editor_property("relative_location", u.Vector(0, 0, 64))
    cam.set_editor_property("use_pawn_control_rotation", True)
B.compile_blueprint(ch)
cdo = u.get_default_object(ch.generated_class())
if c["mesh"]:
    sk = cdo.get_editor_property("mesh")
    sk.set_editor_property("skeletal_mesh_asset", u.load_asset(c["mesh"]))
    sk.set_editor_property("relative_location", u.Vector(0, 0, -90))
    sk.set_editor_property("relative_rotation", u.Rotator(yaw=-90))
    if c["anim_bp"]:
        sk.set_editor_property("animation_mode", u.AnimationMode.ANIMATION_BLUEPRINT)
        sk.set_editor_property("anim_class", u.load_asset(c["anim_bp"]).generated_class())

# Input events are wired by hand: the graph language attaches event code only to a "then" exit, and input events have
# Triggered, Started, Completed. Engine nodes only: a call to the Blueprint's own function could pick a same-named
# function of another loaded Blueprint.
eg = B.get_graph(ch, "EventGraph")


def node(type_part, x, y):
    t = [t for t in B.find_node_types(eg, type_part) if t.endswith(type_part)]
    assert t, "node type not found: " + type_part
    return B._get_node_info(B.create_node(eg, t[0], u.IntPoint(x, y)))


def pin(info, name, out=True):
    ps = info.output_pins if out else info.input_pins
    p = [p for p in ps if p.name == name]
    assert p, "pin %s not on %s; it has %s" % (name, info.type_id, [p.name for p in ps])
    return p[0].pin_id


def wire(a, steps, y):
    """Triggered runs steps one after another; each step is (node, value input, X or Y, direction node or None)."""
    ev = node("EnhancedActionEvents|" + a.get_name(), 0, y)
    xy = node("Math|Vector2D|BreakVector2D", 250, y + 150)
    B.connect_pins(pin(ev, "ActionValue"), pin(xy, "InVec", False))
    last = pin(ev, "Triggered")
    for k, (fn, value_in, axis, direction) in enumerate(steps):
        n = node(fn, 500 + 300 * k, y)
        B.connect_pins(last, pin(n, "execute", False))
        B.connect_pins(pin(xy, axis), pin(n, value_in, False))
        if direction:
            B.connect_pins(pin(node(direction, 250 + 300 * k, y + 300), "ReturnValue"), pin(n, "WorldDirection", False))
        last = pin(n, "then")


wire(move, [("Pawn|Input|AddMovementInput", "ScaleValue", "Y", "Transformation|GetActorForwardVector"),
            ("Pawn|Input|AddMovementInput", "ScaleValue", "X", "Transformation|GetActorRightVector")], 0)
wire(look, [("Pawn|Input|AddControllerYawInput", "Val", "X", None), ("Pawn|Input|AddControllerPitchInput", "Val", "Y", None)], 600)
ev = node("EnhancedActionEvents|" + jump.get_name(), 0, 1100)
B.connect_pins(pin(ev, "Started"), pin(node("Character|Jump", 400, 1100), "execute", False))
B.connect_pins(pin(ev, "Completed"), pin(node("Character|StopJumping", 400, 1250), "execute", False))
B.compile_blueprint(ch, True)

# --- game mode and save game ---------------------------------------------------------------------------------------
gm = blueprint("BP_GameMode", u.GameModeBase)
B.compile_blueprint(gm)
g = u.get_default_object(gm.generated_class())
g.set_editor_property("default_pawn_class", ch.generated_class())
g.set_editor_property("player_controller_class", pc.generated_class())
sv = blueprint("BP_SaveData", u.SaveGame)
for name, kind in c["save"].items():
    B.add_variable(sv, name, kind)
    B.set_variable_instance_editable(sv, name, True)   # else code outside the Blueprint cannot set it
B.compile_blueprint(sv, True)
for bp in (gm, ch, pc):
    B.compile_blueprint(bp, True)
for a in (move, look, jump, imc, pc, ch, gm, sv):
    EA.save_loaded_asset(a)
ar = u.AssetRegistryHelpers.get_asset_registry()
ar.scan_paths_synchronous([F], True)   # the list of what an asset uses is updated only after a scan
deps = [str(d) for d in ar.get_dependencies(F + "/BP_PlayerCharacter", u.AssetRegistryDependencyOptions(include_hard_package_references=True)) or []]
wrong = [d for d in deps if "/IA_" in d and not d.startswith(F + "/")]
assert deps and not wrong, "the character's input events use other actions with the same names: %s. Use another folder name." % wrong
level = None
if c["use_in_level"]:
    w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    ws = w.get_world_settings()
    ws.set_editor_property("default_game_mode", gm.generated_class())
    level = w.get_path_name().split(".")[0]
result = {"folder": F, "game_mode": F + "/BP_GameMode", "character": F + "/BP_PlayerCharacter", "save_class": F + "/BP_SaveData",
          "set_in_level": level}
