# Adds one kind of object to a PCG graph: points, optional density mask, random choice, transform, random mesh, spawner.
# Works on a landscape, or on ANY geometry: floors, tables, roofs, streets, cave floors, ceilings ("surface": "any").
# python ue.py script scatter.py '{"graph": "/Game/PCG/PCG_Props", "name": "Crates", "surface": "any", "area_m": [20, 20], "mask": "", ...}'
# Create the graph first with PCGToolset.CreateGraph. Afterwards spawn a volume with volume.py; for "any" use the same size as area_m,
# centred between floor and ceiling: rays start at the volume's centre height (tested 5.8.4, environments.md).
import json

CONFIG = {
    "graph": "/Game/PCG/PCG_Nature",
    "name": "Conifers",                     # must be new in this graph
    "surface": "landscape",                 # "landscape", or "any": a grid of points in the volume dropped by a ray onto whatever is there
    "area_m": [100, 100],                   # "any" only: width and depth of the area, the same as the PCG volume
    "ray": "down",                          # "any" only: "down" onto floors and tops, "up" onto ceilings (cave stalactites, lamps)
    "only_tag": "",                         # "any" only: hit only actors with this tag, for example "Floor"; empty = anything with collision
    "mask": "/Game/Textures/PCG_Trees",     # top-down density texture, white = full, red channel read; "" = no mask, even spread
    "half_world_cm": 400000,                # half the width the mask covers: PCG texture space runs from -1 to 1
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
    links = []
    if c["surface"] == "landscape":
        land = node("Get Landscape Data", "_Landscape", 0)
        points = node("Surface Sampler", "_Sampler", 300, pointsPerSquaredMeter=c["per_m2"], pointExtents=v(c["extent_cm"]), looseness=1,
                      bApplyDensityToPoints=False)
        links.append((land, points, "Surface"))
    else:   # grid in the volume, jittered so it is not a grid, then dropped onto the first thing the ray hits
        cell = 100 / c["per_m2"] ** 0.5
        up = c["ray"] == "up"
        grid = node("Create Points Grid", "_Grid", 0, gridExtents=v(c["area_m"][0] * 50, c["area_m"][1] * 50, 0), cellSize=v(cell, cell, 100),
                    coordinateSpace="LocalComponent", bCullPointsOutsideVolume=True, pointPosition="CellCenter")
        jitter = node("Transform Points", "_Jitter", 150, offsetMin=v(-cell / 2, -cell / 2, 0), offsetMax=v(cell / 2, cell / 2, 0), bAbsoluteOffset=True)
        query = {"bIgnorePCGHits": True}
        if c["only_tag"]:
            query.update(actorTagFilter="Require", actorTagsList=c["only_tag"])
        points = node("World Raycast", "_Drop", 300, rayDirection=v(0, 0, 1 if up else -1), raycastMode="Infinite",
                      bKeepOriginalPointOnMiss=False, worldQueryParams=query)
        links += [(grid, jitter, "In"), (jitter, points, "Origins")]
    if c["mask"]:
        # The defaults of this node are wrong for a mask: it would read Alpha (solid white) and follow the volume instead of the world.
        mask = node("Get Texture Data", "_Mask", 300, 200, texture=ref(c["mask"]), bUseAbsoluteTransform=True,
                    transform={"location": v(0), "rotation": rot(0), "scale": v(w, w, 1)},
                    bUseDensitySourceChannel=True, colorChannel="Red", bForceEditorOnlyCPUSampling=True)
        density = node("Sample Texture", "_SampleMask", 600, densityMergeFunction="Set")
        # Keep by probability: mask value minus a random 0..1 must stay above zero. A plain threshold gives hard forest edges.
        chance = node("Attribute Noise", "_Chance", 900, mode="Add", noiseMin=-1, noiseMax=0, bClampResult=True)
        keep = node("Density Filter", "_Keep", 1200, lowerBound=0.0001, upperBound=1)
        links += [(points, density, "Point"), (mask, density, "BaseTexture"), (density, chance, "In"), (chance, keep, "In")]
        points = keep
    flip = 180 if c["surface"] != "landscape" and c["ray"] == "up" and c["upright"] else 0   # upright meshes hang from the ceiling
    move = node("Transform Points", "_Transform", 1500, bAbsoluteRotation=c["upright"], rotationMin={"pitch": 0, "yaw": 0, "roll": flip},
                rotationMax={"pitch": 0, "yaw": 360, "roll": flip},
                scaleMin=v(c["scale"][0]), scaleMax=v(c["scale"][1]), bUniformScale=True,
                offsetMin=v(0, 0, c["sink_cm"][0]), offsetMax=v(0, 0, c["sink_cm"][1]), bAbsoluteOffset=True)
    meshes = node("Get Graph Parameter", "_Meshes", 1500, 200, propertyPath=n + "Meshes", outputAttributeName="Mesh")
    pick = node("Match And Set Attributes", "_PickMesh", 1800)
    spawn = node("Instanced Skinned Mesh Spawner" if c["skinned"] else "Static Mesh Spawner", "_Spawn", 2100)
    for a, b, pin in links + [(points, move, "In"), (move, pick, "In"), (meshes, pick, "Match Data"), (pick, spawn, "In")]:
        t("ConnectNodePins", fromNode=a, fromPinLabel="Out", toNode=b, toPinLabel=pin)
    if not c["skinned"]:   # the spawner must pick its mesh from the attribute "Mesh"; without this nothing spawns (tested 5.8.4)
        t("UpdateNode", node=spawn, nodeTitle="", jsonParams=json.dumps({"meshSelectorType": {"refPath": "/Script/PCG.PCGMeshSelectorByAttribute"}}))
        sel = t("GetNodeInfo", node=spawn)["paramOverrides"]["meshSelectorParameters"]
        execute_tool("editor_toolset.toolsets.object.ObjectTools.set_properties", json.dumps({"instance": sel, "values": json.dumps({"attributeName": "Mesh"})}))
    # Skinned spawner: check paramOverrides in the answer and set its mesh attribute the same way.
    return {"spawner": spawn, "info": t("GetNodeInfo", node=spawn)}
