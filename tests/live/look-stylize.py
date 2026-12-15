import importlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

u = c.u
bad = []
try:
    for look in ("toon", "painting", "pixel_art"):
        c.run("look/grade.py", {"look": look})
        v = [a for a in c.A.get_all_level_actors() if a.get_actor_label() == "AutopilotGrade"][0]
        for b in v.settings.weighted_blendables.array:
            m = b.object
            if not m:
                bad.append(look + ": empty pass")
                continue
            n = u.MaterialEditingLibrary.get_statistics(m.parent if hasattr(m, "parent") else m).num_pixel_shader_instructions
            if n <= 0:
                bad.append("%s: %s did not compile" % (look, m.get_name()))
    result = c.ok(not bad, "toon, painting, pixel art; problems: %s" % (", ".join(bad) or "none"))
finally:
    c.run("look/grade.py", {"off": True})
