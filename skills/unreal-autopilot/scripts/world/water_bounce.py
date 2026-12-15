"""Moving ripple light on cave walls and roof: sunlight bouncing off lit water. Finds where the sun lands on the water
(traces along the directional light), puts a spot light there pointing up, with a caustics light function projected
from that point. Tested on 5.8.4 in a sea cave with a Water plugin water body.

python ue.py py world/water_bounce.py '{"intensity": 220, "scale": 4, "max_x": 5200}'
intensity in candelas; scale = ripple size (bigger = finer lines); max_x ignores sunlit water beyond this X (outside the cave).
"""
import json
import sys

import unreal
C = {"intensity": 220, "scale": 4, "max_x": 5200}
C.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
E, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
path = "/Game/Cave/Materials/LF_WaterCaustics"
m = EAL.load_asset(path) if EAL.does_asset_exist(path) else T.create_asset("LF_WaterCaustics", "/Game/Cave/Materials", unreal.Material, unreal.MaterialFactoryNew())
assert m, "could not make " + path
E.delete_all_material_expressions(m)   # never delete the asset itself: a light using it makes Unreal open a dialog
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
wp = E.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, 0)
lp = E.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, 150)
lp.set_editor_property("parameter_name", "LightPos")
sc = E.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 300)
sc.set_editor_property("parameter_name", "Scale"); sc.set_editor_property("default_value", 1.2)
sp = E.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 400)
sp.set_editor_property("parameter_name", "Speed"); sp.set_editor_property("default_value", 0.35)
tm = E.create_material_expression(m, unreal.MaterialExpressionTime, -900, 500)
cu = E.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 200)
cu.set_editor_property("description", "Water caustics projected from the lit water patch")
ins = []
for n in ("WP", "LP", "Scale", "Speed", "Time"):
    i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
cu.set_editor_property("inputs", ins)
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
cu.set_editor_property("code", r'''
// Rays from the water patch upward: project the hit point back onto the water plane, like a projector.
float3 d = WP - LP.xyz;
float2 uv = d.xy / max(d.z, 50.0) * Scale;
float t = Time * Speed + 23.0;
float2 p = fmod(uv * 6.2831, 6.2831) - 250.0;
float2 i = p; float c = 1.0; float inten = 0.005;
for (int n = 0; n < 5; n++) {
    float tt = t * (1.0 - (3.5 / float(n + 1)));
    i = p + float2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));
    c += 1.0 / length(float2(p.x / (sin(i.x + tt) / inten), p.y / (cos(i.y + tt) / inten)));
}
c /= 5.0; c = 1.17 - pow(c, 1.4);
float lines = pow(abs(c), 8.0);
return saturate(lines * 1.6 + 0.04);
''')
for n, src in (("WP", wp), ("LP", lp), ("Scale", sc), ("Speed", sp), ("Time", tm)):
    E.connect_material_expressions(src, "", cu, n)
E.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
E.recompile_material(m); EAL.save_loaded_asset(m)

# where the sun beam lands on the water: trace from the sky along the sun through the roof opening
sun = next(a for a in A.get_all_level_actors() if isinstance(a, unreal.DirectionalLight))
d = sun.get_actor_forward_vector()
spots = []
for a in [x for x in A.get_all_level_actors() if x.get_actor_label().startswith("WaterBounce")]:
    a.destroy_actor()
for x in range(-600, 7000, 100):
    for y in range(-1200, 1300, 100):
        p = unreal.Vector(x, y, 0)
        h = unreal.SystemLibrary.line_trace_single(world, p - d * 20000, p + unreal.Vector(0, 0, 5), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        hit = h.to_tuple()[9] if h else None
        if not hit or "Water" in hit.get_class().get_name():
            spots.append(p)
inside = [p for p in spots if p.x < C["max_x"]]
print("sunlit water points inside the cave", len(inside))
if inside:
    cx = sum(p.x for p in inside) / len(inside); cy = sum(p.y for p in inside) / len(inside)
    loc = unreal.Vector(cx, cy, -30)
    L = A.spawn_actor_from_class(unreal.SpotLight, loc, unreal.Rotator(roll=0, pitch=90, yaw=0))
    L.set_actor_label("WaterBounce"); L.set_folder_path("Light")
    lc = L.spot_light_component if hasattr(L, "spot_light_component") else L.light_component
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    lc.set_intensity_units(unreal.LightUnits.CANDELAS) if hasattr(lc, "set_intensity_units") else None
    lc.set_intensity(C["intensity"])
    lc.set_light_color(unreal.LinearColor(0.75, 1.0, 0.92, 1))
    lc.set_editor_property("outer_cone_angle", 80); lc.set_editor_property("inner_cone_angle", 40)
    lc.set_editor_property("attenuation_radius", 3500)
    lc.set_editor_property("source_radius", 150)
    lc.set_editor_property("volumetric_scattering_intensity", 0)
    mi = T.create_asset("LFI_WaterCaustics", "/Game/Cave/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()) if not EAL.does_asset_exist("/Game/Cave/Materials/LFI_WaterCaustics") else EAL.load_asset("/Game/Cave/Materials/LFI_WaterCaustics")
    mi.set_editor_property("parent", m)
    E.set_material_instance_scalar_parameter_value(mi, "Scale", C["scale"])
    E.set_material_instance_vector_parameter_value(mi, "LightPos", unreal.LinearColor(loc.x, loc.y, loc.z, 0))
    E.update_material_instance(mi)
    lc.set_editor_property("light_function_material", mi)
    result = {"bounce_light": [round(v) for v in loc.to_tuple()], "sunlit_points": len(inside)}
