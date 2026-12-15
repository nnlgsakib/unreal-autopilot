"""A drivable car with Chaos Vehicles (plugin ChaosVehiclesPlugin), Blueprint only.

python ue.py py game/vehicle.py '{"folder": "/Game/MyGame/Car", "name": "Car", "mesh": "/Game/Vehicles/SportsCar/SKM_SportsCar",
    "front": ["Phys_Wheel_FL", "Phys_Wheel_FR"], "rear": ["Phys_Wheel_BL", "Phys_Wheel_BR"], "radius": 35, "width": 20,
    "torque": 500, "max_rpm": 6000, "use_in_level": false}'

mesh: a skeletal mesh with one bone per wheel and a physics asset (one body for the car). The Vehicle content pack
(Content Browser > Add > Add Feature or Content Pack > Vehicle) has two: /Game/Vehicles/SportsCar/SKM_SportsCar and
/Game/Vehicles/OffroadCar/SKM_Offroad. front, rear: wheel bone names; front wheels steer, rear wheels have the handbrake,
all four drive. Makes in folder:
- BP_<name>WheelFront and BP_<name>WheelRear (wheel radius and width in cm)
- BP_<name> (the car, with a camera behind it)
- IA_<Folder>_Throttle, _Brake, _Steer, _Handbrake, IMC_<name> (W/S/A/D, arrows, space, gamepad)
- BP_<name>Controller and BP_<name>GameMode (the car as the player)
use_in_level: set BP_<name>GameMode as the open level's GameMode Override. This changes the user's level: ask first.
Wheels turn in the physics; to see them spin and steer, give the mesh an Animation Blueprint of class
VehicleAnimationInstance with a Wheel Controller node (the content pack's meshes need one; made in the editor).
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Game/Car", "name": "Car", "mesh": "/Game/Vehicles/SportsCar/SKM_SportsCar",
     "front": ["Phys_Wheel_FL", "Phys_Wheel_FR"], "rear": ["Phys_Wheel_BL", "Phys_Wheel_BR"], "radius": 35.0, "width": 20.0,
     "torque": 500.0, "max_rpm": 6000.0, "use_in_level": False}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
assert hasattr(u, "WheeledVehiclePawn"), "turn on the ChaosVehiclesPlugin plugin first (ue.py plugin ChaosVehiclesPlugin, then restart)"
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
F, EA, tools, n = c["folder"], u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools(), c["name"]
mesh = u.load_asset(c["mesh"])
assert isinstance(mesh, u.SkeletalMesh) and mesh.get_editor_property("physics_asset"), "need a skeletal mesh with a physics asset: " + c["mesh"]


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


# --- wheels ------------------------------------------------------------------------------------------------------------
def wheel(name, steer, handbrake):
    w = blueprint(name, u.ChaosVehicleWheel)
    B.compile_blueprint(w)
    d = u.get_default_object(w.generated_class())
    for k, v in (("wheel_radius", float(c["radius"])), ("wheel_width", float(c["width"])), ("affected_by_steering", steer),
                 ("affected_by_handbrake", handbrake), ("affected_by_engine", True), ("max_steer_angle", 40.0 if steer else 0.0)):
        d.set_editor_property(k, v)
    return w


front, rear = wheel("BP_%sWheelFront" % n, True, False), wheel("BP_%sWheelRear" % n, False, True)

# --- input -------------------------------------------------------------------------------------------------------------
P = "IA_" + "".join(ch for ch in F.rsplit("/", 1)[1] if ch.isalnum()) + "_"   # unique names: input events match by name


def action(name, kind=u.InputActionValueType.AXIS1D):
    a = fresh(P + name, u.InputAction, u.InputAction_Factory())
    a.set_editor_property("value_type", kind)
    return a


throttle, brake, steer, handbrake = action("Throttle"), action("Brake"), action("Steer"), action("Handbrake", u.InputActionValueType.BOOLEAN)
imc = fresh("IMC_" + n, u.InputMappingContext, u.InputMappingContext_Factory())
BINDS = [(throttle, "W", False), (throttle, "Up", False), (throttle, "Gamepad_RightTriggerAxis", False),
         (brake, "S", False), (brake, "Down", False), (brake, "Gamepad_LeftTriggerAxis", False),
         (steer, "D", False), (steer, "Right", False), (steer, "A", True), (steer, "Left", True), (steer, "Gamepad_LeftX", False),
         (handbrake, "SpaceBar", False), (handbrake, "Gamepad_FaceButton_Bottom", False)]
for a, key, _ in BINDS:
    k = u.Key()
    k.import_text(key)
    imc.map_key(a, k)
data = imc.get_editor_property("default_key_mappings")
maps = list(data.get_editor_property("mappings"))
for m, (_, _, negate) in zip(maps, BINDS):
    m.set_editor_property("modifiers", [u.new_object(u.InputModifierNegate, imc)] if negate else [])
data.set_editor_property("mappings", maps)
imc.set_editor_property("default_key_mappings", data)

# --- car ---------------------------------------------------------------------------------------------------------------
car = blueprint("BP_" + n, u.WheeledVehiclePawn)
sds, L = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
root = sds.k2_gather_subobject_data_for_blueprint(car)


def component(cls, name, parent):
    h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=car))
    assert not str(fail), str(fail)
    sds.rename_subobject(h, name)
    return h, L.get_object(L.get_data(h))


body = [h for h in root if isinstance(L.get_object(L.get_data(h)), u.SkeletalMeshComponent)]
arm_h, arm = component(u.SpringArmComponent, "CameraBoom", body[0] if body else root[0])
arm.set_editor_property("target_arm_length", 650.0)
arm.set_editor_property("relative_location", u.Vector(0, 0, 150))
arm.set_editor_property("relative_rotation", u.Rotator(pitch=-12))
arm.set_editor_property("enable_camera_rotation_lag", True)
component(u.CameraComponent, "Camera", arm_h)
B.compile_blueprint(car)
d = u.get_default_object(car.generated_class())
sk = d.get_editor_property("mesh")
sk.set_editor_property("skeletal_mesh_asset", mesh)
bi = sk.get_editor_property("body_instance")
bi.set_editor_property("simulate_physics", True)   # the movement component pushes the body; without physics it stays put
sk.set_editor_property("body_instance", bi)
mc = d.get_editor_property("vehicle_movement_component")
setups = []
for bones, w in ((c["front"], front), (c["rear"], rear)):
    for bone in bones:
        s = u.ChaosWheelSetup()
        s.set_editor_property("wheel_class", w.generated_class())
        s.set_editor_property("bone_name", bone)
        setups.append(s)
mc.set_editor_property("wheel_setups", setups)
es = mc.get_editor_property("engine_setup")
# the default torque curve is empty, and torque = curve x MaxTorque: no power at all without keys
assert es.import_text("(TorqueCurve=(EditorCurveData=(Keys=((Time=0,Value=0.6),(Time=0.6,Value=1),(Time=1,Value=0.8)))),"
                      "MaxTorque=%f,MaxRPM=%f)" % (float(c["torque"]), float(c["max_rpm"]))), "could not set the engine"
mc.set_editor_property("engine_setup", es)

eg = B.get_graph(car, "EventGraph")


def node(type_part, x, y):
    t = [t for t in B.find_node_types(eg, type_part) if t.endswith(type_part)]
    assert t, "node type not found: " + type_part
    return B._get_node_info(B.create_node(eg, t[0], u.IntPoint(x, y)))


def pin(info, name, out=True):
    ps = info.output_pins if out else info.input_pins
    p = [p for p in ps if p.name == name]
    assert p, "pin %s not on %s; it has %s" % (name, info.type_id, [p.name for p in ps])
    return p[0].pin_id


# Input events are wired by hand (the graph language attaches code only to a "then" exit). Triggered sends the value
# every frame; Completed sends 0 when the key is let go.
for k, (a, setter, value_pin) in enumerate(((throttle, "SetThrottleInput", "Throttle"), (brake, "SetBrakeInput", "Brake"),
                                             (steer, "SetSteeringInput", "Steering"), (handbrake, "SetHandbrakeInput", "bNewHandbrake"))):
    y = k * 500
    ev = node("EnhancedActionEvents|" + a.get_name(), 0, y)
    for exit_pin, dy, value in (("Triggered", 0, None), ("Completed", 200, 0)):
        s = node("Game|Components|ChaosVehicleMovement|" + setter, 450, y + dy)
        B.connect_pins(pin(ev, exit_pin), pin(s, "execute", False))
        B.connect_pins(pin(node("Variables|Vehicle|GetVehicleMovementComponent", 200, y + dy + 100), "VehicleMovementComponent"), pin(s, "self", False))
        if value is None:
            B.connect_pins(pin(ev, "ActionValue"), pin(s, value_pin, False))
B.compile_blueprint(car, True)

# --- controller and game mode ------------------------------------------------------------------------------------------
pc = blueprint("BP_%sController" % n, u.PlayerController)
B.write_graph_dsl(B.get_graph(pc, "EventGraph"), """(event EventBeginPlay
  (Utilities|FlowControl|DelayUntilNextTick)
  (if (Pawn|IsLocalPlayerController)
    (Input|AddMappingContext (LocalPlayerSubsystems|GetEnhancedInputLocalPlayerSubsystem) "%s/IMC_%s.IMC_%s" 0 "(bIgnoreAllPressedKeysUntilRelease=True,bForceImmediately=False,bNotifyUserSettings=False)")))
""" % (F, n, n))
B.compile_blueprint(pc, True)
gm = blueprint("BP_%sGameMode" % n, u.GameModeBase)
B.compile_blueprint(gm)
g = u.get_default_object(gm.generated_class())
g.set_editor_property("default_pawn_class", car.generated_class())
g.set_editor_property("player_controller_class", pc.generated_class())
for bp in (front, rear, car, pc, gm):   # compile all last: one left needing it is rebuilt at Play start, and the game mode lost its pawn
    B.compile_blueprint(bp, True)
for a in (front, rear, throttle, brake, steer, handbrake, imc, car, pc, gm):
    EA.save_loaded_asset(a)
level = None
if c["use_in_level"]:
    w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    w.get_world_settings().set_editor_property("default_game_mode", gm.generated_class())
    level = w.get_path_name().split(".")[0]
result = {"car": F + "/BP_" + n, "game_mode": F + "/BP_%sGameMode" % n, "set_in_level": level}
