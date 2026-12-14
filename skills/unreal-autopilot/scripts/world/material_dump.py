"""Writes the full wiring of a material to a text file: nodes, inputs, custom code, outputs, instance values. Read it before any edit.

python ue.py py material_dump.py /Game/Materials/M_Ground C:/full/path/out.txt [/Game/Materials/MI_Ground]
"""
import sys

import unreal as u

M = u.MaterialEditingLibrary
m = u.load_asset(sys.argv[1])
lines = []


def label(e):
    s = type(e).__name__.replace("MaterialExpression", "")
    for p in ("parameter_name", "desc", "description"):
        try:
            v = str(e.get_editor_property(p))
        except Exception:   # not every node has every property
            continue
        if v and v != "None":
            s += "[%s]" % v
    if isinstance(e, u.MaterialExpressionTextureBase) and e.get_editor_property("texture"):
        s += "{%s}" % e.get_editor_property("texture").get_name()
    return s + "#" + e.get_name().split("_")[-1]


package = m.get_outermost().get_name()
for e in u.ObjectIterator(u.MaterialExpression):
    if e.get_outermost().get_name() != package:
        continue
    names = [str(x) for x in M.get_material_expression_input_names(e)]
    lines.append("%s <- %s" % (label(e), [(names[i] if i < len(names) else i, label(x))
                                          for i, x in enumerate(M.get_inputs_for_material_expression(m, e)) if x]))
    if isinstance(e, u.MaterialExpressionCustom):
        lines.append("    CODE " + e.get_editor_property("code").replace("\n", " | "))
for n in ("BASE_COLOR", "ROUGHNESS", "SPECULAR", "NORMAL", "AMBIENT_OCCLUSION", "METALLIC", "EMISSIVE_COLOR", "OPACITY"):
    x = M.get_material_property_input_node(m, getattr(u.MaterialProperty, "MP_" + n))
    lines.append("OUT %s %s" % (n, label(x) if x else "nothing connected (engine default)"))
if len(sys.argv) > 3:
    mi = u.load_asset(sys.argv[3])
    for n in M.get_scalar_parameter_names(mi):
        lines.append("S %s %.4f" % (n, M.get_material_instance_scalar_parameter_value(mi, n)))
    for n in M.get_vector_parameter_names(mi):
        c = M.get_material_instance_vector_parameter_value(mi, n)
        lines.append("V %s %.4f %.4f %.4f %.4f" % (n, c.r, c.g, c.b, c.a))
    for n in M.get_texture_parameter_names(mi):
        t = M.get_material_instance_texture_parameter_value(mi, n)
        lines.append("T %s %s" % (n, t.get_path_name() if t else None))
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines))
result = {"lines": len(lines), "file": sys.argv[2]}
