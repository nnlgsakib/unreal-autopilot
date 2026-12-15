"""A destructible version of a static mesh: a Chaos Geometry Collection broken into pieces, made with a Dataflow graph.

python ue.py py game/destructible.py '{"mesh": "/Game/Props/SM_Crate", "folder": "/Game/MyGame/Destruction", "pieces": [20, 30],
    "seed": 7, "at": [0, 0, 300]}'

Makes GC_<mesh name> from the engine's "GC Template StaticMesh" Dataflow template (static mesh, Uniform Fracture, Geometry
Collection terminal) and evaluates it. pieces: min and max Voronoi pieces. at: place a Geometry Collection Actor; it falls
and breaks on impact in Play mode. To break it from game logic: Apply External Strain or Crumble Active Clusters on its
Geometry Collection Component, or a Field System (radial falloff) for explosions.
"""
import json
import sys

import unreal as u

c = {"mesh": "/Engine/BasicShapes/Cube", "folder": "/Game/Game/Destruction", "pieces": [15, 25], "seed": 1, "at": None}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
F, EA = c["folder"], u.EditorAssetLibrary
mesh = u.load_asset(c["mesh"])
assert isinstance(mesh, u.StaticMesh), "not a Static Mesh: " + c["mesh"]
T = u.get_default_object(u.DataflowAgentToolset)
name = "GC_" + mesh.get_name().replace("SM_", "")
if EA.does_asset_exist(F + "/" + name):
    EA.delete_asset(F + "/" + name)
T.call_method("CreateDataflowCompatibleAssetFromTemplate", ("/Script/GeometryCollectionEngine.GeometryCollection", name, F,
              "/GeometryCollectionPlugin/DataflowTemplates/DF_GC_Template_StaticMesh.DF_GC_Template_StaticMesh"))
gc = u.load_asset(F + "/" + name)
assert gc, "could not make " + name
df = gc.get_dataflow_asset()
T.call_method("SetVariable", (df, "SourceStaticMesh", "/Script/Engine.StaticMesh'%s'" % mesh.get_path_name()))
frac = u.find_object(None, df.get_path_name() + ".UniformFracture")   # nodes are named sub-objects of the graph
assert frac, "Uniform Fracture node not found in the template"
T.call_method("UpdateNode", (frac, json.dumps({"MinVoronoiSites": int(c["pieces"][0]), "MaxVoronoiSites": int(c["pieces"][1]), "RandomSeed": int(c["seed"])})))
assert u.DataflowBlueprintLibrary.regenerate_asset_from_dataflow(gc, False), "the Dataflow graph did not evaluate"
EA.save_loaded_asset(gc)

placed = None
if c["at"]:
    a = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.GeometryCollectionActor, u.Vector(*c["at"]))
    a.geometry_collection_component.set_rest_collection(gc)
    a.set_actor_label(name.replace("GC_", "Breakable_"))
    placed = a.get_actor_label()
result = {"geometry_collection": F + "/" + name, "placed": placed}
