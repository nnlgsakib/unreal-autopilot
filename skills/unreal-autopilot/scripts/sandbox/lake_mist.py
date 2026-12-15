# Makes a volume material for low mist that lies on a flat height (lake, swamp, cave or dungeon floor, city street), drifts and forms banks,
# and puts it in the level as a box. water_cm is the height the mist lies on.
# The level needs an Exponential Height Fog with Volumetric Fog on, and its volumetric fog distance must reach the far shore.
# python ue.py script lake_mist.py '{"material": "/Game/Life/M_LakeMist", "water_cm": 10080, "center_cm": [0, 0], "size_m": 9000}'
import json

CONFIG = {
    "material": "/Game/Life/M_LakeMist",
    "actor": "LakeMist",
    "water_cm": 0,
    "center_cm": [0, 0],
    "size_m": 9000,
    "density": 0.07,
    "height_m": 20,
    "wind_cm_s": 180,      # along +X
    "fog_distance_cm": 150000,
}


def run():
    c = CONFIG
    M = "editor_toolset.toolsets.material.MaterialTools."
    O = "editor_toolset.toolsets.object.ObjectTools."
    S = "editor_toolset.toolsets.scene.SceneTools."
    A = "editor_toolset.toolsets.asset.AssetTools."

    def t(tool, **k):
        r = execute_tool(tool, json.dumps(k))
        r = r["returnValue"] if "returnValue" in r else None
        return json.loads(json.dumps(r))   # plain dictionaries are easier to use than the strict ones tools return

    def put(i, **d):
        t(O + "set_properties", instance=i, values=json.dumps(d))

    if t(A + "exists", path=c["material"]) or t(S + "find_actors", name=c["actor"], tag="", collision_channels=[]):
        raise ValueError("The material or the actor exists already. Delete it first or choose other names.")
    folder, name = c["material"].rsplit("/", 1)
    m = t(M + "create_material", folder_path=folder, asset_name=name)

    def add(cls, x, y, **p):
        e = t(M + "add_expression", material_or_function=m, expression_class={"refPath": "/Script/Engine.MaterialExpression" + cls}, x=x, y=y)
        if p:
            put(e, **p)
        return e

    def link(a, b, pin):
        t(M + "connect_expressions", from_expression=a, from_output_name="", to_expression=b, to_input_name=pin)

    def custom(text, code, kind, x, y, **ins):
        e = add("Custom", x, y)
        put(e, inputs=[])
        put(e, inputs=[{"inputName": i} for i in ins])
        put(e, code=code, outputType=kind, description=text)
        for i, s in ins.items():
            link(s, e, i)
        return e

    put(m, materialDomain="MD_Volume")
    put(m, blendMode="BLEND_Additive")
    wp, tm = add("WorldPosition", -1400, 0), add("Time", -1400, 150)
    wind = add("ScalarParameter", -1400, 250, parameterName="WindSpeed", defaultValue=c["wind_cm_s"])
    wisps = custom("Wisps drift with wind and curl", """float3 q=P; q.x-=T*W;
q.x+=900*sin(q.y*0.00041+T*0.11)+500*sin(P.z*0.0031+T*0.23);
q.y+=1100*sin(q.x*0.00037-T*0.09)+350*sin(q.x*0.0013+T*0.17);
q.z=q.z*2.2-T*25;
return q/5200;""", "CMOT_Float3", -1100, 0, P=wp, T=tm, W=wind)
    banks = custom("Large slow banks", """float3 p=P; p.x-=T*W*0.6; p.y+=4000*sin(p.x*0.00009+T*0.02); p.z=T*40;
return p/42000;""", "CMOT_Float3", -1100, 250, P=wp, T=tm, W=wind)
    noise = dict(scale=1, quality=1, noiseFunction="NOISEFUNCTION_GradientTex3D", bTurbulence=False, outputMin=0, outputMax=1)
    n1, n2 = add("Noise", -800, 0, levels=3, levelScale=2.3, **noise), add("Noise", -800, 250, levels=2, levelScale=2, **noise)
    link(wisps, n1, "World Position")
    link(banks, n2, "World Position")
    par = lambda k, v, y: add("ScalarParameter", -800, y, parameterName=k, defaultValue=v)
    mist = custom("Mist density per metre, hugging the water", """float h=(P.z-L)/100;
float bank=smoothstep(0.34,0.66,N2);
float top=H*lerp(0.35,1.0,bank)*lerp(0.55,1.35,N1);
float prof=saturate(1-h/max(top,0.5)); prof*=prof*saturate(h+1.5);
float wisp=lerp(0.12,1.0,smoothstep(0.36,0.68,N1));
return D*prof*wisp*lerp(0.15,1.0,bank);""", "CMOT_Float1", -400, 200, P=wp, L=par("WaterLevel", c["water_cm"], 700), H=par("HeightMetres", c["height_m"], 600),
                  D=par("Density", c["density"], 500), N1=n1, N2=n2)
    white = add("Constant3Vector", -400, 0, constant={"r": 0.95, "g": 0.96, "b": 1.0, "a": 1})
    t(M + "connect_to_output", expression=white, output_name="", material_property="MP_BaseColor")
    t(M + "connect_to_output", expression=mist, output_name="", material_property="MP_SubsurfaceColor")   # extinction
    t(M + "recompile", material_or_function=m)
    t(A + "save_assets", asset_paths=[c["material"]])
    x, y = c["center_cm"]
    tall = c["height_m"] * 2   # metres; the box starts just under the water
    box = t(S + "add_to_scene_from_asset", asset_path="/Engine/BasicShapes/Cube", name=c["actor"],
            xform={"location": {"x": x, "y": y, "z": c["water_cm"] + tall * 45}, "rotation": {"pitch": 0, "yaw": 0, "roll": 0},
                   "scale": {"x": c["size_m"], "y": c["size_m"], "z": tall}})
    mesh = [k for k in t("editor_toolset.toolsets.actor.ActorTools.get_components", actor=box) if "StaticMesh" in k["refPath"]][0]
    put(mesh, overrideMaterials=[m])
    put(mesh, castShadow=False)
    for fog in t(S + "find_actors", name="ExponentialHeightFog", tag="", collision_channels=[]):
        k = [x for x in t("editor_toolset.toolsets.actor.ActorTools.get_components", actor=fog) if "HeightFogComponent" in x["refPath"]][0]
        put(k, volumetricFogDistance=c["fog_distance_cm"], volumetricFogScatteringDistribution=0.6)
    return {"box": box, "mesh": mesh, "next": "Turn collision off on the box (mesh component, NO_COLLISION), or ground traces hit the mist. Then save the level."}
