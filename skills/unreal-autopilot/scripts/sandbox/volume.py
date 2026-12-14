# Puts a PCG graph into the level as one volume and generates it. Save first; big maps can need many GB of memory.
# python ue.py script volume.py '{"graph": "/Game/PCG/PCG_Nature", "size_m": [300, 300, 300]}'
# Test a 300 m area first. For a whole map set "partition_cm", or the editor can run out of memory and close.
import json

CONFIG = {
    "graph": "/Game/PCG/PCG_Nature",
    "name": "PCG_Nature",
    "center_cm": [0, 0, 0],
    "size_m": [300, 300, 1000],
    "partition_cm": 0,          # 0 = one piece; 204800 worked for an 8 km forest of skinned trees
    "save": True,
}


def run():
    c = CONFIG
    O = "editor_toolset.toolsets.object.ObjectTools."
    S = "editor_toolset.toolsets.scene.SceneTools."

    def t(tool, **k):
        r = execute_tool(tool, json.dumps(k))
        return r["returnValue"] if "returnValue" in r else None

    xyz = lambda v, f=1: dict(zip("xyz", [a * f for a in v]))
    if t(S + "find_actors", name=c["name"], tag="", collision_channels=[]):
        raise ValueError("An actor called %s exists. Delete it first: resizing or stacking PCG volumes breaks the result." % c["name"])
    if c["partition_cm"]:
        for a in t(S + "find_actors", name="PCGWorldActor", tag="", collision_channels=[]):
            t(O + "set_properties", instance=a, values=json.dumps({"partitionGridSize": c["partition_cm"]}))
    actor = t("PCGToolset.PCGToolset.SpawnGraphInstance", graph={"refPath": c["graph"] + "." + c["graph"].rsplit("/", 1)[1]}, name=c["name"],
              transform={"location": xyz(c["center_cm"]), "rotation": {"pitch": 0, "yaw": 0, "roll": 0}, "scale": xyz(c["size_m"], 0.5)},
              jsonParams="{}")["actor"]   # a PCG volume is 2 m wide at scale 1
    if c["partition_cm"]:
        pcg = [x for x in t("editor_toolset.toolsets.actor.ActorTools.get_components", actor=actor) if x["refPath"].endswith("PCG Component")][0]
        t(O + "set_properties", instance=pcg, values=json.dumps({"bIsComponentPartitioned": True}))
    message = t("PCGToolset.PCGToolset.ExecuteGraphInstance", pCGVolume=actor)
    level = t(S + "get_current_level")
    if c["save"]:
        t("editor_toolset.toolsets.asset.AssetTools.save_assets", asset_paths=[level])
    return {"actor": actor, "message": str(message), "level": level}
