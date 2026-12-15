# Adds one species to a PCG graph: landscape, sampler, density mask, random choice, transform, random mesh, spawner.
# python ue.py script scatter.py '{"graph": "/Game/PCG/PCG_Nature", "name": "Spruce", ...}'
# Create the graph first with PCGToolset.CreateGraph. Afterwards spawn a volume with volume.py.
import json

CONFIG = {
    "graph": "/Game/PCG/PCG_Nature",
    "name": "Conifers",                     # must be new in this graph
    "mask": "/Game/Textures/PCG_Trees",     # white = full density; red channel is read
    "half_world_cm": 400000,                # half the landscape width: PCG texture space runs from -1 to 1
    "meshes": [],                           # asset paths, one is picked at random per point
    "skinned": False,                       # True for Nanite skeletal trees (needs Nanite Foliage enabled in the project)
    "per_m2": 0.01,
    "extent_cm": 150,                       # half the space a point claims, so twice this is about the minimum distance
    "scale": [0.7, 1.3],
    "upright": True,                        # False follows the slope, good for rocks
    "sink_cm": [-20, -5],
}


def run():
    c = CONFIG
    P = "PCGToolset.PCGToolset."
    ref = lambda p: {"refPath": p + "." + p.rsplit("/", 1)[1]}
    g, n = ref(c["graph"]), c["name"]

    def t(tool, **k):
        r = execute_tool(P + tool, json.dumps(k))
        return r["returnValue"] if "returnValue" in r else None

    def node(kind, suffix, x, y=0, **p):
        return t("AddNode", graph=g, nativeNodeType=kind, nodeName=n + suffix, jsonParams=json.dumps(p), nodeTitle="", nodeComment="",
                 xPositionIdx=x, yPositionIdx=y)

    v = lambda a, b=None, z=None: {"x": a, "y": a if b is None else b, "z": a if z is None else z}
    rot = lambda yaw: {"pitch": 0, "yaw": yaw, "roll": 0}
    if not c["meshes"]:
        raise ValueError("CONFIG meshes is empty")
    if any(x["name"].startswith(n + "_") for x in t("GetGraphStructure", graph=g)["nodes"]):
        raise ValueError(n + " is already in this graph")
    t("SetGraphParams", graph=g, params=[{"name": n + "Meshes", "type": "SoftObjectPath", "description": n + " meshes, picked at random",
                                          "containerType": "Array", "defaultValueJson": json.dumps([ref(m) for m in c["meshes"]])}])
    w = c["half_world_cm"]
    land = node("Get Landscape Data", "_Landscape", 0)
    points = node("Surface Sampler", "_Sampler", 300, pointsPerSquaredMeter=c["per_m2"], pointExtents=v(c["extent_cm"]), looseness=1,
                  bApplyDensityToPoints=False)
    # The defaults of this node are wrong for a mask: it would read Alpha (solid white) and follow the volume instead of the world.
    mask = node("Get Texture Data", "_Mask", 300, 200, texture=ref(c["mask"]), bUseAbsoluteTransform=True,
                transform={"location": v(0), "rotation": rot(0), "scale": v(w, w, 1)},
                bUseDensitySourceChannel=True, colorChannel="Red", bForceEditorOnlyCPUSampling=True)
    density = node("Sample Texture", "_SampleMask", 600, densityMergeFunction="Set")
    # Keep by probability: mask value minus a random 0..1 must stay above zero. A plain threshold gives hard forest edges.
    chance = node("Attribute Noise", "_Chance", 900, mode="Add", noiseMin=-1, noiseMax=0, bClampResult=True)
    keep = node("Density Filter", "_Keep", 1200, lowerBound=0.0001, upperBound=1)
    move = node("Transform Points", "_Transform", 1500, bAbsoluteRotation=c["upright"], rotationMin=rot(0), rotationMax=rot(360),
                scaleMin=v(c["scale"][0]), scaleMax=v(c["scale"][1]), bUniformScale=True,
                offsetMin=v(0, 0, c["sink_cm"][0]), offsetMax=v(0, 0, c["sink_cm"][1]), bAbsoluteOffset=True)
    meshes = node("Get Graph Parameter", "_Meshes", 1500, 200, propertyPath=n + "Meshes", outputAttributeName="Mesh")
    pick = node("Match And Set Attributes", "_PickMesh", 1800)
    spawn = node("Instanced Skinned Mesh Spawner" if c["skinned"] else "Static Mesh Spawner", "_Spawn", 2100)
    for a, b, pin in ((land, points, "Surface"), (points, density, "Point"), (mask, density, "BaseTexture"), (density, chance, "In"),
                      (chance, keep, "In"), (keep, move, "In"), (move, pick, "In"), (meshes, pick, "Match Data"), (pick, spawn, "In")):
        t("ConnectNodePins", fromNode=a, fromPinLabel="Out", toNode=b, toPinLabel=pin)
    if not c["skinned"]:   # the spawner must pick its mesh from the attribute "Mesh"; without this nothing spawns (tested 5.8.4)
        t("UpdateNode", node=spawn, nodeTitle="", jsonParams=json.dumps({"meshSelectorType": {"refPath": "/Script/PCG.PCGMeshSelectorByAttribute"}}))
        sel = t("GetNodeInfo", node=spawn)["paramOverrides"]["meshSelectorParameters"]
        execute_tool("editor_toolset.toolsets.object.ObjectTools.set_properties", json.dumps({"instance": sel, "values": json.dumps({"attributeName": "Mesh"})}))
    # Skinned spawner: check paramOverrides in the answer and set its mesh attribute the same way.
    return {"spawner": spawn, "info": t("GetNodeInfo", node=spawn)}
