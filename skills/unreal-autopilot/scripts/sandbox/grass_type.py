# Fills a Landscape Grass Type (create it first through the bridge, see the error text). Connect it to a Landscape Grass Output node in the landscape material afterwards.
# python ue.py script grass_type.py '{"asset": "/Game/Biomes/GT_Meadow", "varieties": [{"mesh": "/Game/Plants/SM_Grass", "density": 30}]}'
import json

CONFIG = {
    "asset": "/Game/Biomes/GT_Meadow",
    # density = plants per 10 x 10 m; cull_cm = where it disappears; scale = min and max; align = follow the slope (stones, moss)
    "varieties": [],
}
DEFAULTS = {"density": 30, "cull_cm": 9000, "scale": [0.7, 1.2], "align": False, "wind_cm": 20000, "shadow": True}


def run():
    c = CONFIG
    O = "editor_toolset.toolsets.object.ObjectTools."

    def t(tool, **k):
        r = execute_tool(tool, json.dumps(k))
        return r["returnValue"] if "returnValue" in r else None

    folder, name = c["asset"].rsplit("/", 1)
    g = {"refPath": c["asset"] + "." + name}
    if not t("editor_toolset.toolsets.asset.AssetTools.exists", path=c["asset"]):
        # No sandbox tool can make this type (DataAssetTools refuses it). One line through the bridge does:
        raise ValueError("Create it first: ue.py py with  unreal.AssetToolsHelpers.get_asset_tools().create_asset(%r, %r, "
                         "unreal.LandscapeGrassType, unreal.LandscapeGrassTypeFactory())  then run this again" % (name, folder))
    num = lambda x: {"default": x, "perPlatform": {}}
    qual = lambda x: {"default": x, "perQuality": {}}
    out = []
    for item in c["varieties"]:
        v = dict(DEFAULTS)
        v.update(item)
        m, s, end = v["mesh"], {"min": v["scale"][0], "max": v["scale"][1]}, v["cull_cm"]
        start = int(end * 0.8)   # fade over the last 20 %, and give varieties different distances so they do not pop together
        out.append({"grassMesh": {"refPath": m + "." + m.rsplit("/", 1)[1]}, "grassDensity": num(v["density"]), "grassDensityQuality": qual(v["density"]),
                    "bUseGrid": True, "placementJitter": 1.0, "startCullDistance": num(start), "startCullDistanceQuality": qual(start),
                    "endCullDistance": num(end), "endCullDistanceQuality": qual(end), "scaling": "Uniform", "scaleX": s, "scaleY": s, "scaleZ": s,
                    "randomRotation": True, "alignToSurface": v["align"], "bCastDynamicShadow": v["shadow"],
                    "instanceWorldPositionOffsetDisableDistance": v["wind_cm"]})
    t(O + "set_properties", instance=g, values=json.dumps({"grassVarieties": []}))   # the length only changes from an empty list
    t(O + "set_properties", instance=g, values=json.dumps({"grassVarieties": out}))
    n = len(json.loads(t(O + "get_properties", instance=g, properties=["grassVarieties"]))["grassVarieties"])
    t("editor_toolset.toolsets.asset.AssetTools.save_assets", asset_paths=[c["asset"]])
    return {"asset": c["asset"], "varieties": n, "wanted": len(out)}
