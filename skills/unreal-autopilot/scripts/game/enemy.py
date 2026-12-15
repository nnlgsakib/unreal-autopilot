"""An enemy (or NPC) that walks to the player along the navigation mesh, Blueprint only.

python ue.py py game/enemy.py '{"folder": "/Game/MyGame/AI", "name": "Enemy", "mesh": "/Game/Hero/SK_Hero",
    "anim_bp": "/Game/Hero/ABP_Hero", "speed": 400, "chase_radius": 3000, "at": [800, 0, 100], "nav": [0, 0, 0, 5000]}'

Makes BP_<name>AI (an AI controller: every frame, if the player is within chase_radius cm, Move To the player) and
BP_<name> (a character that uses it, walking speed in cm/s). at: place one in the open level. nav: x, y, z, half size in
cm of a Nav Mesh Bounds Volume to add when the level has none; this changes the user's level, so ask first. Without a
navigation mesh the enemy does not move. Press P in the viewport to see the mesh (green).
Behavior Trees and State Trees cannot be edited from Python in 5.8; for richer behaviour, put more logic in the AI
controller's graph, or build the tree in the editor and start it with AI|RunBehaviorTree.
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Game/AI", "name": "Enemy", "mesh": "", "anim_bp": "", "speed": 400, "chase_radius": 3000, "at": None, "nav": None}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
F, EA, A = c["folder"], u.EditorAssetLibrary, u.get_editor_subsystem(u.EditorActorSubsystem)


def blueprint(name, parent):
    if EA.does_asset_exist(F + "/" + name):
        EA.delete_asset(F + "/" + name)
    f = u.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, F, u.Blueprint, f)
    assert bp, "could not make %s/%s; a deleted asset of that name may still be loaded: use another folder or restart" % (F, name)
    return bp


ai = blueprint("BP_%sAI" % c["name"], u.AIController)
# ponytail: Move To every frame is simple and cheap for a few enemies; use a timer or a Behavior Tree for crowds.
B.write_graph_dsl(B.get_graph(ai, "EventGraph"), """(event EventTick (DeltaSeconds)
  (bind player (Game|GetPlayerPawn 0))
  (if (< (Transformation|GetDistanceTo :self (Pawn|GetControlledPawn) :OtherActor player) %s)
    (AI|Navigation|MovetoActor :Goal player :AcceptanceRadius 100.0)))
""" % float(c["chase_radius"]))
B.compile_blueprint(ai, True)

body = blueprint("BP_" + c["name"], u.Character)
B.compile_blueprint(body)
d = u.get_default_object(body.generated_class())
d.set_editor_property("ai_controller_class", ai.generated_class())
d.set_editor_property("auto_possess_ai", u.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)
d.get_editor_property("character_movement").set_editor_property("max_walk_speed", float(c["speed"]))
if c["mesh"]:
    sk = d.get_editor_property("mesh")
    sk.set_editor_property("skeletal_mesh_asset", u.load_asset(c["mesh"]))
    sk.set_editor_property("relative_location", u.Vector(0, 0, -90))
    sk.set_editor_property("relative_rotation", u.Rotator(yaw=-90))
    if c["anim_bp"]:
        sk.set_editor_property("animation_mode", u.AnimationMode.ANIMATION_BLUEPRINT)
        sk.set_editor_property("anim_class", u.load_asset(c["anim_bp"]).generated_class())
B.compile_blueprint(body, True)
for bp in (ai, body):
    EA.save_loaded_asset(bp)

placed = nav = None
if c["at"]:
    a = A.spawn_actor_from_class(body.generated_class(), u.Vector(*c["at"]))
    a.set_actor_label(c["name"])
    placed = a.get_actor_label()
if c["nav"] and not [a for a in A.get_all_level_actors() if isinstance(a, u.NavMeshBoundsVolume)]:
    x, y, z, half = c["nav"]
    v = A.spawn_actor_from_class(u.NavMeshBoundsVolume, u.Vector(x, y, z))
    v.set_actor_scale3d(u.Vector(half / 100.0, half / 100.0, half / 100.0))   # the volume's brush is 200 cm wide
    v.set_actor_label("NavBounds")
    nav = v.get_actor_label()
    # A volume added from Python did not update the navigation mesh by itself (it stayed a 1.6 m patch): rebuild it.
    u.SystemLibrary.execute_console_command(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(), "RebuildNavigation")
result = {"controller": F + "/" + ai.get_name(), "character": F + "/" + body.get_name(), "placed": placed, "nav_added": nav}
