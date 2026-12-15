"""Makes a volume material: a cloud bank for the first shot, seen through volumetric fog.

python ue.py py make_cloud.py /Game/Cinematics/M_OpeningCloud <camera pitch> <camera yaw>
The cloud is fixed to its box, so build_reel.py opens the view by sliding the box sideways.
The level needs an Exponential Height Fog with Volumetric Fog on, and its Volumetric Fog View Distance must reach past the cloud
(default 6000 cm = 60 m: a cloud 600 m away is invisible; 150000 works). `Density` and `Glow` are parameters.
"""
import math
import sys

import unreal as u

DIR, NAME = sys.argv[1].rsplit("/", 1)
PITCH, YAW = float(sys.argv[2]), float(sys.argv[3])
L, P = u.MaterialEditingLibrary, u.MaterialProperty
path = DIR + "/" + NAME
m = u.load_asset(path) if u.EditorAssetLibrary.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(NAME, DIR, u.Material, u.MaterialFactoryNew())
assert m, "could not make %s; the path must start with /Game/" % path   # a None material crashes the material editor functions
L.delete_all_material_expressions(m)
m.set_editor_property("material_domain", u.MaterialDomain.MD_VOLUME)
m.set_editor_property("blend_mode", u.BlendMode.BLEND_ADDITIVE)
row = [0]


def node(cls, **kw):
    row[0] += 1
    e = L.create_material_expression(m, cls, -1600 + 180 * row[0], 120 * (row[0] % 5))
    for k, v in kw.items():
        e.set_editor_property(k, v)
    return e


def custom(code, size, **inputs):
    ins = []
    for k in inputs:
        c = u.CustomInput(); c.set_editor_property("input_name", k); ins.append(c)
    e = node(u.MaterialExpressionCustom, code=code, inputs=ins, output_type=getattr(u.CustomMaterialOutputType, "CMOT_FLOAT%d" % size))
    for k, v in inputs.items():
        assert L.connect_material_expressions(v, "", e, k), k
    return e


def noise(pos, levels):
    e = node(u.MaterialExpressionNoise, noise_function=u.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU, levels=levels, scale=1.0, turbulence=False, output_min=0.0, output_max=1.0)
    assert L.connect_material_expressions(pos, "", e, "")
    return e


def par(n, v):
    return node(u.MaterialExpressionScalarParameter, parameter_name=n, default_value=v)


a, b = math.radians(PITCH), math.radians(YAW)
basis = "float3 f=float3(%f,%f,%f), r=float3(%f,%f,0); float3 v=cross(f,r);" % (
    math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a), -math.sin(b), math.cos(b))
world, obj, t = node(u.MaterialExpressionWorldPosition), node(u.MaterialExpressionObjectPositionWS), node(u.MaterialExpressionTime)
# metres inside the box: x right, y up, z away from the camera
q = custom(basis + " float3 d=(P-C)/100; return float3(dot(d,r),dot(d,v),dot(d,f));", 3, P=world, C=obj)
big = noise(custom("return float3(Q.x,Q.y*1.5,Q.z)/260+float3(3.1,7.7,T*0.02);", 3, Q=q, T=t), 3)
small = noise(custom("return Q/48+float3(T*0.03,B*1.5,T*0.05);", 3, Q=q, T=t, B=big), 4)
dens = custom("""float n=B*0.68+S*0.32;
float cover=lerp(0.78,0.40,smoothstep(-300,200,Q.x+Q.y*0.35));
float body=smoothstep(cover,cover+0.13,n);
float depth=smoothstep(-520,-330,Q.z)*(1-smoothstep(250,520,Q.z));
return D*body*lerp(0.35,1.0,S)*depth;""", 1, Q=q, B=big, S=small, D=par("Density", 0.012))
colour = node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(0.96, 0.96, 0.97, 1))
# compare with the noise 14 m nearer the sun (behind the camera, low): brighter where the sun side is open
toward = noise(custom("return (Q+float3(3.4,-8.8,-10.4))/48+float3(T*0.03,B*1.5,T*0.05);", 3, Q=q, T=t, B=big), 4)
glow = custom("return E*X*lerp(float3(0.30,0.36,0.55),float3(1.0,0.66,0.38),smoothstep(-0.10,0.14,S-N));", 3, E=par("Glow", 16.0), X=dens, S=small, N=toward)
L.connect_material_property(colour, "", P.MP_BASE_COLOR)
L.connect_material_property(dens, "", P.MP_SUBSURFACE_COLOR)
L.connect_material_property(glow, "", P.MP_EMISSIVE_COLOR)
L.recompile_material(m)
result = {"material": path, "saved": u.EditorAssetLibrary.save_asset(path, False)}
