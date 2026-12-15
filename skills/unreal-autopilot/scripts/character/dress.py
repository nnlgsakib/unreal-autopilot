"""Builds a character Blueprint from a body and costume parts (hair, shirt, trousers, shoes, armour, hat) that move with
the body. Parts must be skinned to the body's skeleton or to one with the same bone names. Everything follows the body's
pose (Leader Pose, set in the construction script), so one animation moves the whole costume.

python ue.py py character/dress.py '{"name": "BP_Hero", "folder": "/Game/Characters", "body": "/Game/Hero/SK_Body",
    "parts": ["/Game/Hero/SK_Shirt", "/Game/Hero/SK_Boots"], "anim": "/Game/Hero/Anims/Idle", "at": [0, 0, 0, 90]}'

anim (optional): an animation that loops in Play mode (in the editor, look at motion through Sequencer). Leave it out to drive the body from Sequencer
or an Animation Blueprint ("anim_bp"). at (optional): x, y, z, yaw to place one in the level.
For loose props (sword, backpack, glasses) use a socket instead: SkeletalMeshTools.add_socket, then attach a Static Mesh there.
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Characters", "parts": [], "anim": "", "anim_bp": "", "at": None}
c.update(json.loads(sys.argv[1]))
EA, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
sds, L = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
body = u.load_asset(c["body"])
assert isinstance(body, u.SkeletalMesh), "body is not a Skeletal Mesh: " + c["body"]
for p in c["parts"]:
    assert isinstance(u.load_asset(p), u.SkeletalMesh), "part is not a Skeletal Mesh: " + p

path = c["folder"] + "/" + c["name"]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    if a.get_class().get_path_name().startswith(path + "."):
        a.destroy_actor()   # placed copies of the old version
if EA.does_asset_exist(path):
    EA.delete_asset(path)
f = u.BlueprintFactory()
f.set_editor_property("parent_class", u.SkeletalMeshActor)
bp = tools.create_asset(c["name"], c["folder"], u.Blueprint, f)
root = sds.k2_gather_subobject_data_for_blueprint(bp)
names = []
for i, p in enumerate(c["parts"]):
    h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root[1] if len(root) > 1 else root[0],
                                                            new_class=u.SkeletalMeshComponent, blueprint_context=bp))
    assert not str(fail), str(fail)
    name = "Part" + "".join(ch for ch in u.load_asset(p).get_name() if ch.isalnum())   # getter nodes drop other characters
    sds.rename_subobject(h, name)
    L.get_object(L.get_data(h)).set_editor_property("skeletal_mesh_asset", u.load_asset(p))
    names.append(name)
B.compile_blueprint(bp)

# Leader Pose cannot be stored as a default value, so the construction script sets it every time the actor is built.
g = B.get_graph(bp, "UserConstructionScript")
lead = [t for t in B.find_node_types(g, "SetLeaderPoseComponent") if t.endswith("SetLeaderPoseComponent")]
assert lead, "SetLeaderPoseComponent node not found"
body_get = "(Variables|SkeletalMeshActor|GetSkeletalMeshComponent)"
lines = "\n  ".join("(%s :self (Variables|Default|Get%s) :NewLeaderBoneComponent %s)" % (lead[0], n, body_get) for n in names)
if names:
    B.write_graph_dsl(g, "(fn ConstructionScript ()\n  %s)" % lines)   # the graph language calls UserConstructionScript this

cdo = u.get_default_object(bp.generated_class())
sk = cdo.skeletal_mesh_component
sk.set_editor_property("skeletal_mesh_asset", body)
if c["anim"]:
    sk.set_editor_property("animation_mode", u.AnimationMode.ANIMATION_SINGLE_NODE)
    d = sk.get_editor_property("animation_data")
    d.set_editor_property("anim_to_play", u.load_asset(c["anim"]))
    d.set_editor_property("saved_looping", True)
    d.set_editor_property("saved_playing", True)
    sk.set_editor_property("animation_data", d)
elif c["anim_bp"]:
    sk.set_editor_property("animation_mode", u.AnimationMode.ANIMATION_BLUEPRINT)
    sk.set_editor_property("anim_class", u.load_asset(c["anim_bp"]).generated_class())
B.compile_blueprint(bp, True)
EA.save_loaded_asset(bp)
placed = None
if c["at"]:
    x, y, z, yaw = c["at"]
    a = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(bp.generated_class(), u.Vector(x, y, z), u.Rotator(yaw=yaw))
    a.set_actor_label(c["name"][3:] if c["name"].startswith("BP_") else c["name"])
    placed = a.get_actor_label()
result = {"blueprint": path, "parts": names, "placed": placed}

