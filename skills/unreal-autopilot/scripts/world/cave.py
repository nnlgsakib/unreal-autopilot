"""Builds a sea or lake cave from rock meshes: tunnel walls and roof, a roof opening with a sun shaft, an open far end,
ledges, water, sun, fog with light shafts, fixed exposure. Run in a new empty level; rerunning makes a fresh level.

python ue.py py world/cave.py '{"walls": ["/Game/Rocks/SM_Boulder_A", "/Game/Rocks/SM_Boulder_B"], "ledges": [...], "far": [...]}'

Rock meshes: round boulders work best for walls (Megascans boulders tested). Nothing is invented: give real meshes.
Tested on 5.8.4 against a reference photo of a sea cave. See references/environments.md, "Caves".
"""
import json
import math
import random
import sys

import unreal

CONFIG = {
    "level": "/Game/Cave/L_Cave",
    "walls": [],                 # big round rocks, scaled to rock_cm
    "ledges": [],                # small rocks along the water, default = walls
    "far": [],                   # rocks beyond the open end, default = walls
    "length_cm": 7400,           # tunnel runs along +X from -800
    "half_width_cm": 900, "height_cm": 1300,
    "rock_cm": [900, 1300],      # inner layer; an outer layer 1.5 times bigger closes the gaps
    "open_end_from_cm": 5600,    # no roof after this X, so daylight falls on the far rocks
    "sun": [-52, 72],            # pitch, yaw; the roof opening is cut along this line
    "hole": [2200, -150, 700, 300],   # x, y, z where the shaft enters the cave air, and its radius
    "tint": [1.0, 0.42, 0.26],   # rock BaseColor Tint (Megascans parameter); keep Saturation >= 1 or the tint washes out
    "water_colour": [0.004, 0.03, 0.028], "water_normal": "",   # any tiling normal texture for ripples
    "exposure_ev": -3.0,         # fixed EV100; lower is brighter
    "seed": 7,
}
CONFIG.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
c = CONFIG
assert c["walls"], "give wall rock meshes in walls"
random.seed(c["seed"])
A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL, E = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
load = lambda paths: [unreal.load_asset(p) for p in paths]
WALLS = load(c["walls"]); LEDGES = load(c["ledges"]) or WALLS; FAR = load(c["far"]) or WALLS
assert all(WALLS + LEDGES + FAR), "a mesh path did not load"
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level(c["level"] + str(random.randint(100, 999)))


def size(m):
    d = m.get_bounding_box().max - m.get_bounding_box().min
    return max(d.x, d.y, d.z)


def put(m, loc, want_cm, folder):
    """Scale by target size, never by a fixed factor: a 5 m boulder at 10x crosses the whole tunnel."""
    a = A.spawn_actor_from_object(m, unreal.Vector(*loc), unreal.Rotator(*(random.uniform(0, 360) for _ in range(3))))
    s = want_cm / size(m)
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.set_folder_path(folder)
    return a


lo, hi = c["rock_cm"]
for ry0, rz, rmin, rmax, step in ((c["half_width_cm"], c["height_cm"], lo, hi, 22),
                                  (c["half_width_cm"] + 600, c["height_cm"] + 600, lo * 1.5, hi * 1.5, 26)):
    for x in range(-800, int(c["length_cm"]) - 800, 450):
        ry = ry0 + 200 * math.sin(x / 1300.0)          # wobble so the tunnel is not a tube
        for deg in range(-20, 205, step):
            if x > c["open_end_from_cm"] and deg > 40:
                continue
            th = math.radians(deg + random.uniform(-8, 8))
            want = random.uniform(rmin, rmax)
            push = want * 0.42                          # inner face of the rock lands near the oval
            put(random.choice(WALLS), (x + random.uniform(-150, 150), ry * math.cos(th) + math.cos(th) * push,
                                       rz * math.sin(th) + math.sin(th) * push - 150), want, "Cave/Walls")
end = int(c["length_cm"]) - 800
for x in range(end + 200, end + 3200, 700):
    for side in (-1, 1):
        put(random.choice(FAR), (x, side * random.uniform(1100, 1500), random.uniform(0, 900)), random.uniform(1000, 1500), "Cave/Far")
for i in range(12):
    side = random.choice((-1, 1))
    put(random.choice(LEDGES), (random.uniform(400, end - 2000), side * random.uniform(560, 820), random.uniform(-40, 40)),
        random.uniform(250, 650), "Cave/Ledges")

# Roof opening: cast rays from the sun through the hole and delete every wall rock they hit. Rock pivots sit at their
# base, not their centre, so testing positions by maths missed; traces on the real collision work.
pitch, yaw = c["sun"]
d = unreal.Rotator(roll=0, pitch=pitch, yaw=yaw).get_forward_vector() * -1
hole, hole_r = unreal.Vector(*c["hole"][:3]), c["hole"][3]
side = d.cross(unreal.Vector(0, 0, 1)).normal(); up = side.cross(d).normal()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
removed = 0
for _ in range(80):
    hit = None
    for u in range(-2, 3):
        for v in range(-2, 3):
            o = hole + side * (u * hole_r / 2) + up * (v * hole_r / 2)
            h = unreal.SystemLibrary.line_trace_single(world, o + d * 9000, o, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                                                       unreal.DrawDebugTrace.NONE, True)
            a = h.to_tuple()[9] if h else None
            if a and str(a.get_folder_path()) == "Cave/Walls":
                hit = a
                break
        if hit:
            break
    if not hit:
        break
    hit.destroy_actor(); removed += 1

# Rock colour: one tinted copy per original material, originals untouched.
made = {}
for a in A.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and str(a.get_folder_path()).startswith("Cave/"):
        comp = a.static_mesh_component
        src = comp.get_material(0)
        if src.get_name() not in made:
            name = "MI_Cave_" + src.get_name()
            path = "/Game/Cave/Materials/" + name
            mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else T.create_asset(
                name, "/Game/Cave/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            assert mi, "could not make " + path
            mi.set_editor_property("parent", src)
            E.set_material_instance_vector_parameter_value(mi, "BaseColor Tint", unreal.LinearColor(*c["tint"], 1))
            E.set_material_instance_scalar_parameter_value(mi, "Brightness", 0.55)
            E.set_material_instance_scalar_parameter_value(mi, "Saturation", 1.15)
            E.update_material_instance(mi)
            made[src.get_name()] = mi
        comp.set_material(0, made[src.get_name()])

# Water: opaque, dark, mirror-like, two panning normals at low strength.
wpath = "/Game/Cave/Materials/M_CaveWater"
w = EAL.load_asset(wpath) if EAL.does_asset_exist(wpath) else None
if not w:
    w = T.create_asset("M_CaveWater", "/Game/Cave/Materials", unreal.Material, unreal.MaterialFactoryNew())
    assert w, "could not make water"
    P = unreal.MaterialProperty
    col = E.create_material_expression(w, unreal.MaterialExpressionVectorParameter, -600, -200)
    col.set_editor_property("parameter_name", "Colour"); col.set_editor_property("default_value", unreal.LinearColor(*c["water_colour"], 1))
    rough = E.create_material_expression(w, unreal.MaterialExpressionScalarParameter, -600, 0)
    rough.set_editor_property("parameter_name", "Roughness"); rough.set_editor_property("default_value", 0.035)
    E.connect_material_property(col, "", P.MP_BASE_COLOR); E.connect_material_property(rough, "", P.MP_ROUGHNESS)
    nrm = unreal.load_asset(c["water_normal"]) if c["water_normal"] else None
    if nrm:
        wp = E.create_material_expression(w, unreal.MaterialExpressionWorldPosition, -1600, 300)
        xy = E.create_material_expression(w, unreal.MaterialExpressionComponentMask, -1450, 300)
        xy.set_editor_property("r", True); xy.set_editor_property("g", True); xy.set_editor_property("b", False)
        E.connect_material_expressions(wp, "", xy, "")
        samples = []
        for i, (tile, sx, sy) in enumerate(((900.0, 0.012, 0.004), (1700.0, -0.006, 0.009))):
            div = E.create_material_expression(w, unreal.MaterialExpressionDivide, -1300, 200 + 200 * i)
            div.set_editor_property("const_b", tile); E.connect_material_expressions(xy, "", div, "A")
            pan = E.create_material_expression(w, unreal.MaterialExpressionPanner, -1150, 200 + 200 * i)
            pan.set_editor_property("speed_x", sx); pan.set_editor_property("speed_y", sy)
            E.connect_material_expressions(div, "", pan, "Coordinate")
            tex = E.create_material_expression(w, unreal.MaterialExpressionTextureSample, -950, 200 + 200 * i)
            tex.set_editor_property("texture", nrm); tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            E.connect_material_expressions(pan, "", tex, "UVs"); samples.append(tex)
        add = E.create_material_expression(w, unreal.MaterialExpressionAdd, -750, 300)
        E.connect_material_expressions(samples[0], "RGB", add, "A"); E.connect_material_expressions(samples[1], "RGB", add, "B")
        flat = E.create_material_expression(w, unreal.MaterialExpressionConstant3Vector, -750, 450)
        flat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
        lerp = E.create_material_expression(w, unreal.MaterialExpressionLinearInterpolate, -550, 350)
        lerp.set_editor_property("const_alpha", 0.25)   # 0 = mirror, 1 = full ripples
        E.connect_material_expressions(flat, "", lerp, "A"); E.connect_material_expressions(add, "", lerp, "B")
        E.connect_material_property(lerp, "", P.MP_NORMAL)
    E.recompile_material(w)
water = A.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"), unreal.Vector(c["length_cm"] / 2, 0, 0), unreal.Rotator())
water.set_actor_scale3d(unreal.Vector(c["length_cm"] / 40, 60, 1)); water.set_actor_label("Water"); water.set_folder_path("Cave")
water.static_mesh_component.set_material(0, w)

# Light: low sun intensity with a fixed exposure; fog thin and warm-dark so only the shafts glow.
sun = A.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
sun.set_actor_label("Sun"); lc = sun.light_component
lc.set_intensity(20); lc.set_editor_property("atmosphere_sun_light", True); lc.set_editor_property("volumetric_scattering_intensity", 6)
A.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector())
sky = A.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
sky.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sky.light_component.set_editor_property("real_time_capture", True); sky.light_component.set_intensity(0.5)   # less blue fill inside
fog = A.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector()).component
for k, v in (("enable_volumetric_fog", True), ("fog_density", 0.02), ("fog_height_falloff", 0.05),
             ("volumetric_fog_scattering_distribution", 0.7), ("volumetric_fog_extinction_scale", 2.0),
             ("fog_inscattering_luminance", unreal.LinearColor(0.02, 0.018, 0.015, 1)), ("volumetric_fog_albedo", unreal.Color(240, 230, 215, 255))):
    fog.set_editor_property(k, v)
pp = A.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector()); pp.set_editor_property("unbound", True)
s = pp.settings
for k, v in (("auto_exposure_min_brightness", c["exposure_ev"]), ("auto_exposure_max_brightness", c["exposure_ev"]), ("auto_exposure_bias", 0.0)):
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.settings = s
for a in (sun, sky, fog.get_owner(), pp):
    a.set_folder_path("Light")
# The user may be flying the viewport: put the camera at the cave mouth right before taking pictures.
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(unreal.Vector(-300, 150, 140), unreal.Rotator(roll=0, pitch=9, yaw=-2))
result = {"rocks_removed_for_shaft": removed, "materials": len(made), "level": world.get_path_name()}
