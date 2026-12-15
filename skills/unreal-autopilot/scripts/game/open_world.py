"""A big-world level with World Partition (it streams in parts of the world near the player) and Data Layers (groups of
actors that can be loaded or hidden together, like "Night" or "Quest2").

python ue.py py game/open_world.py '{"level": "/Game/Maps/L_World", "layers": ["Gameplay", "Night"],
    "actors": [["/Engine/BasicShapes/Cube", 0, 0, 0, "Gameplay"], ["/Engine/BasicShapes/Cone", 200000, 0, 0, "Night"]]}'
It closes the open level WITHOUT saving it and opens the new one: save first. Needs the open editor; in a hidden editor
the Data Layer subsystem does not exist.

layers: Data Layer assets (DL_<name>, next to the level) and their instances in the level. actors: static mesh, x, y, z,
and a layer name or "" for none. unloaded: layers that start switched off in the game. Each actor is saved as its own file (One File Per Actor), so several people can edit one
level. HLODs (simple far versions of streamed-out parts) are built with the WorldPartitionHLODsBuilder commandlet.
"""
import json
import sys

import unreal as u

c = {"level": "/Game/Maps/L_World", "layers": [], "actors": [], "unloaded": []}
if len(sys.argv) > 1:
    c.update(json.loads(open(sys.argv[1], encoding="utf-8").read() if sys.argv[1].endswith(".json") else sys.argv[1]))
les, A, EA = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem), u.EditorAssetLibrary
D = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
assert not EA.does_asset_exist(c["level"]), "level exists already: " + c["level"]
assert D, "no Data Layer subsystem: run this in the open editor, not a hidden one"
assert les.new_level(c["level"], True), "could not make the level"
folder = c["level"].rsplit("/", 1)[0]
wdl = [a for a in A.get_all_level_actors() if isinstance(a, u.WorldDataLayers)]
assert wdl, "the new level has no World Data Layers actor: is it partitioned?"
layer = {}
for name in c["layers"]:
    asset = u.AssetToolsHelpers.get_asset_tools().create_asset("DL_" + name, folder, u.DataLayerAsset, u.DataLayerFactory())
    EA.save_loaded_asset(asset)
    p = u.DataLayerCreationParameters()
    p.set_editor_property("data_layer_asset", asset)
    p.set_editor_property("world_data_layers", wdl[0])
    layer[name] = D.create_data_layer_instance(p)
    assert layer[name], "could not add Data Layer " + name
    # the engine default is Unloaded: nothing in the layer would appear in the game. Game logic switches layers with
    # SetDataLayerInstanceRuntimeState
    D.set_data_layer_initial_runtime_state(layer[name], u.DataLayerRuntimeState.UNLOADED if name in c["unloaded"] else u.DataLayerRuntimeState.ACTIVATED)
for mesh, x, y, z, name in c["actors"]:
    a = A.spawn_actor_from_object(u.load_asset(mesh), u.Vector(x, y, z))
    if name:
        D.add_actor_to_data_layer(a, layer[name])
les.save_current_level()
result = {"level": c["level"], "layers": ["DL_" + n for n in c["layers"]], "actors": len(c["actors"])}
print(json.dumps(result))
