"""Colour grade and stylize the whole view: ready looks, your own values, and stylizing post-process passes.

python ue.py py look/grade.py '{"look": "teal_orange", "strength": 0.8}'
python ue.py py look/grade.py '{"look": "film", "set": {"white_temp": 5800, "vignette_intensity": 0.5}}'
python ue.py py look/grade.py '{"look": "toon"}'                  # flat colour bands and ink outlines
python ue.py py look/grade.py '{"look": "neutral", "stylize": {"painterly": 4}}'
python ue.py py look/grade.py '{"off": true}'                    # remove the grade

It never edits the level's own Post Process Volumes. It adds one infinite volume, "AutopilotGrade", with a higher priority,
and rebuilds it on every run. Only the values a look sets override the level's; everything else still comes from the
level. Delete that actor, or run with "off", and the old look is back.
strength 0..1 blends the look with neutral. set: any PostProcessSettings field (colour fields take [r, g, b, all]).
stylize: {"posterize": bands, "outline": thickness px, "pixelate": pixel size px, "painterly": radius px}.
Stylize materials go to /Game/Autopilot/Looks (made once, reused). "looks" lists the looks.
"""
import json
import sys

import unreal as u

c = {"look": "neutral", "strength": 1.0, "set": {}, "stylize": None, "off": False, "priority": 10, "label": "AutopilotGrade"}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})

N = 1.0
LOOKS = {   # values at full strength; colour fields are [r, g, b, all]. white_temp above 6500 warms the picture, below cools it (measured)
    "neutral": {},
    "film": {"color_contrast": [1, 1, 1, 1.08], "color_saturation": [1, 1, 1, 0.95], "film_toe": 0.6, "film_shoulder": 0.3,
             "color_offset_shadows": [-0.002, 0.0, 0.004, 0], "film_grain_intensity": 0.15, "vignette_intensity": 0.35},
    "warm_golden": {"white_temp": 7600, "color_gain_highlights": [1.05, 1.0, 0.9, 1], "color_saturation": [1, 1, 1, 1.08], "vignette_intensity": 0.3},
    "cold": {"white_temp": 5200, "color_saturation": [1, 1, 1, 0.85], "color_gain_shadows": [0.92, 1.0, 1.1, 1]},
    "teal_orange": {"color_gain_shadows": [0.88, 1.0, 1.1, 1], "color_offset_shadows": [-0.004, 0.002, 0.008, 0],
                    "color_gain_highlights": [1.1, 1.0, 0.86, 1], "color_saturation_midtones": [1, 1, 1, 1.12], "color_contrast": [1, 1, 1, 1.1]},
    "bleach_bypass": {"color_saturation": [1, 1, 1, 0.5], "color_contrast": [1, 1, 1, 1.3], "film_grain_intensity": 0.25, "vignette_intensity": 0.4},
    "noir": {"color_saturation": [1, 1, 1, 0.0], "color_contrast": [1, 1, 1, 1.35], "film_toe": 0.65, "film_grain_intensity": 0.35, "vignette_intensity": 0.6},
    "vintage": {"color_saturation": [1, 1, 1, 0.78], "color_contrast": [1, 1, 1, 0.9], "color_offset": [0.02, 0.014, 0.0, 0],
                "color_gain_highlights": [1.04, 1.0, 0.9, 1], "film_grain_intensity": 0.3, "vignette_intensity": 0.5},
    "dreamy": {"bloom_intensity": 2.0, "color_contrast": [1, 1, 1, 0.9], "color_gain_highlights": [1.05, 0.98, 1.03, 1], "film_shoulder": 0.15},
    "pastel": {"color_saturation": [1, 1, 1, 0.7], "color_gamma": [1, 1, 1, 1.1], "color_contrast": [1, 1, 1, 0.85], "color_offset": [0.015, 0.015, 0.02, 0]},
    "vivid": {"color_saturation": [1, 1, 1, 1.25], "color_contrast": [1, 1, 1, 1.1]},
    "cyberpunk": {"color_gain_highlights": [1.1, 0.88, 1.15, 1], "color_gain_shadows": [0.85, 1.0, 1.12, 1], "color_saturation": [1, 1, 1, 1.25],
                  "color_contrast": [1, 1, 1, 1.15], "bloom_intensity": 1.5, "scene_fringe_intensity": 1.0},
    "toon": {"color_saturation": [1, 1, 1, 1.3], "color_contrast": [1, 1, 1, 1.1], "_stylize": {"posterize": 5, "outline": 1.5}},
    "anime": {"color_saturation": [1, 1, 1, 1.2], "color_gamma": [1, 1, 1, 1.05], "bloom_intensity": 1.2, "_stylize": {"outline": 1.0}},
    "pixel_art": {"color_saturation": [1, 1, 1, 1.2], "_stylize": {"pixelate": 6, "posterize": 8}},
    "painting": {"color_saturation": [1, 1, 1, 1.1], "_stylize": {"painterly": 4}},
}
NEUTRAL = {"white_temp": 6500, "film_toe": 0.55, "film_shoulder": 0.26, "bloom_intensity": 0.675}
A = u.get_editor_subsystem(u.EditorActorSubsystem)


def main():
    if c["look"] == "looks":
        return sorted(LOOKS)
    for a in A.get_all_level_actors():
        if a.get_actor_label() == c["label"]:
            a.destroy_actor()
    if c["off"]:
        return "grade removed"
    return grade()


def grade():
    assert c["look"] in LOOKS, "unknown look %s; looks: %s" % (c["look"], ", ".join(sorted(LOOKS)))
    look = dict(LOOKS[c["look"]])
    style = dict(look.pop("_stylize", {}))
    style.update(c["stylize"] or {})
    look.update(c["set"])
    k = float(c["strength"])

    s = u.PostProcessSettings()
    for name, v in look.items():
        if isinstance(v, list):   # blend each part with 1 (gains, contrast...) or 0 (offsets)
            base = 0.0 if "offset" in name else 1.0
            v = [base + (x - base) * k for x in v]
            val = u.LinearColor(*v[:3], v[3]) if name.endswith("tint") else u.Vector4(*v)
        elif name in NEUTRAL:
            val = NEUTRAL[name] + (v - NEUTRAL[name]) * k
        else:
            val = v * k if isinstance(v, (int, float)) and not isinstance(v, bool) else v
        s.set_editor_property(name, val)
        s.set_editor_property("override_" + name, True)
    return finish(s, style, look, k)


def get_or_make(name, cls, factory):
    """(asset, made now). A name deleted earlier in this editor session cannot be made again until a restart, and
    such a name can also load as nothing: then the next free name (_1, _2...) is used."""
    folder = "/Game/Autopilot/Looks"
    for k in range(20):
        path = "%s/%s%s" % (folder, name, "_%d" % k if k else "")
        if u.EditorAssetLibrary.does_asset_exist(path):
            a = u.load_asset(path)
            if a:
                return a, False
            continue
        a = u.AssetToolsHelpers.get_asset_tools().create_asset(path.rsplit("/", 1)[1], folder, cls, factory)
        if a:
            return a, True
    raise RuntimeError("could not make %s; restart the editor" % name)


def stylize_material(kind):
    """A post-process material per stylize pass, with its size as the parameter 'Amount'."""
    m, new = get_or_make("M_PP_" + kind.capitalize() + "_v2", u.Material, u.MaterialFactoryNew())   # bump v2 when the code changes
    if not new:
        return m
    m.set_editor_property("material_domain", u.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", u.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    L = u.MaterialEditingLibrary
    st = L.create_material_expression(m, u.MaterialExpressionSceneTexture, -600, 0)   # lets the code read the picture
    st.set_editor_property("scene_texture_id", u.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    amt = L.create_material_expression(m, u.MaterialExpressionScalarParameter, -600, 200)
    amt.set_editor_property("parameter_name", "Amount")
    amt.set_editor_property("default_value", {"posterize": 5, "outline": 1.5, "pixelate": 6, "painterly": 4}[kind])
    cu = L.create_material_expression(m, u.MaterialExpressionCustom, -300, 0)
    cu.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for n in ("Amount", "Unused"):
        i = u.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    cu.set_editor_property("inputs", ins)
    # Screen reads go through the engine's helpers: raw screen positions read the wrong part of the buffer.
    pre = ("float2 B = GetDefaultSceneTextureUV(Parameters, PPI_PostProcessInput0); float2 px = GetSceneTextureBufferSize(PPI_PostProcessInput0).zw;\n"
           "#define C(o) SceneTextureLookup(ClampSceneTextureUV(B + (o) * px, PPI_PostProcessInput0), PPI_PostProcessInput0, false).rgb\n"
           "#define D(o) SceneTextureLookup(ClampSceneTextureUV(GetDefaultSceneTextureUV(Parameters, PPI_SceneDepth) + (o) * GetSceneTextureBufferSize(PPI_SceneDepth).zw, PPI_SceneDepth), PPI_SceneDepth, false).r\n")
    code = {
        # flat colour bands, hue kept: quantise brightness only
        "posterize": "float3 c = C(0); float l = max(dot(c, float3(0.299, 0.587, 0.114)), 1e-4);\n"
                     "float q = (floor(l * Amount) + 0.5) / Amount; return c * (q / l);",
        # ink lines where depth jumps, relative to distance so far edges do not turn solid black
        "outline": "float d = D(0); float e = 0;\n"
                   "e = max(e, abs(D(float2(Amount, 0)) - d)); e = max(e, abs(D(float2(-Amount, 0)) - d));\n"
                   "e = max(e, abs(D(float2(0, Amount)) - d)); e = max(e, abs(D(float2(0, -Amount)) - d));\n"
                   "return C(0) * (1 - smoothstep(0.02, 0.06, e / max(d, 1)));",
        # big square pixels
        "pixelate": "float2 g = Amount * View.ViewSizeAndInvSize.zw; float2 v = (floor(GetViewportUV(Parameters) / g) + 0.5) * g;\n"
                    "return SceneTextureLookup(ViewportUVToSceneTextureUV(v, PPI_PostProcessInput0), PPI_PostProcessInput0, false).rgb;",
        # Kuwahara filter: each pixel takes the calmest of four neighbouring squares, which looks like brush strokes
        "painterly": "int r = (int)Amount; float best = 1e9; float3 res = C(0);\n"
                     "for (int q = 0; q < 4; q++) { float2 s = float2(q % 2 ? 1 : -1, q < 2 ? 1 : -1); float3 m = 0, m2 = 0; float n = 0;\n"
                     "  for (int y = 0; y <= r; y++) for (int x = 0; x <= r; x++) { float3 v = C(float2(x, y) * s); m += v; m2 += v * v; n++; }\n"
                     "  m /= n; float var = dot(m2 / n - m * m, 1); if (var < best) { best = var; res = m; } }\nreturn res;",
    }[kind]
    cu.set_editor_property("code", pre + code)
    L.connect_material_expressions(amt, "", cu, "Amount")
    L.connect_material_expressions(st, "Color", cu, "Unused")
    L.connect_material_property(cu, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    L.recompile_material(m)
    u.EditorAssetLibrary.save_loaded_asset(m)
    return m



def finish(s, style, look, k):
    passes = []
    order = ["painterly", "pixelate", "posterize", "outline"]   # brush first, ink last
    for kind in sorted(style, key=order.index):
        m = stylize_material(kind)
        mi = u.MaterialEditingLibrary   # one saved instance per pass and size
        inst, new = get_or_make("MI%s_%s" % (m.get_name()[1:], str(style[kind]).replace(".", "_")), u.MaterialInstanceConstant,
                                u.MaterialInstanceConstantFactoryNew())   # named after its material, so a new material gets new instances
        if new or inst.parent != m:
            mi.set_material_instance_parent(inst, m)
            mi.set_material_instance_scalar_parameter_value(inst, "Amount", float(style[kind]))
            u.EditorAssetLibrary.save_loaded_asset(inst)
        b = u.WeightedBlendable()   # positional arguments left the material empty
        b.set_editor_property("weight", 1.0)
        b.set_editor_property("object", inst)
        passes.append(b)
    if passes:
        w = u.WeightedBlendables()
        w.set_editor_property("array", passes)
        s.set_editor_property("weighted_blendables", w)

    v = A.spawn_actor_from_class(u.PostProcessVolume, u.Vector(0, 0, 0))
    v.set_actor_label(c["label"])
    v.set_editor_property("unbound", True)
    v.set_editor_property("priority", float(c["priority"]))
    v.set_editor_property("settings", s)
    return {"look": c["look"], "strength": k, "values": sorted(look), "stylize": style, "volume": c["label"]}


result = main()
