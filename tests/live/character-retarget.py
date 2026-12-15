import importlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

f = c.folder()
try:
    r = c.run("character/retarget.py", {"source": c.TUT + "TutorialTPP", "target": c.second_mesh(f),
                                       "anims": [c.TUT + "Tutorial_Walk_Fwd", c.TUT + "Tutorial_Idle"], "folder": f})
    made = [p for p in r["made"] if c.u.EditorAssetLibrary.does_asset_exist(p)]
    result = c.ok(r["source_known"] and len(made) == 2 and not r["chains_without_partner"],
                  "skeleton recognised: %s, animations made: %d of 2, unmatched chains: %d" % (r["source_known"], len(made), len(r["chains_without_partner"])))
finally:
    c.cleanup(f)
