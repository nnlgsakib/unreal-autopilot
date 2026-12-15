"""Copies animations from one character to another, whatever the skeletons (UE4 or UE5 mannequin, MetaHuman, Mixamo,
Daz, game characters). Makes an IK Rig for each mesh with Unreal's automatic setup, an IK Retargeter with chains mapped
by name, then retargeted copies of the animations. The originals are not changed.

python ue.py py character/retarget.py '{"source": "/Game/A/SK_Hero", "target": "/Game/B/SKM_Manny", "anims": ["/Game/A/Anims"], "folder": "/Game/Retargeted"}'

anims: animation sequences, blend spaces, montages or Animation Blueprints, or folders of them.
Returns the chains that found no partner: those limbs will not move. Look at one result next to the source playing on its own mesh.
Tested on 5.8.4: UE4 tutorial mannequin to UE5 Manny.
"""
import json
import sys

import unreal as u

c = {"folder": "/Game/Retargeted", "anims": [], "suffix": "_RT", "align": True}
c.update(json.loads(sys.argv[1]))
src, dst = u.load_asset(c["source"]), u.load_asset(c["target"])
for m, k in ((src, "source"), (dst, "target")):
    assert isinstance(m, u.SkeletalMesh), "%s is not a Skeletal Mesh: %s" % (k, c[k])
EA, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()


def fresh(name, cls, factory):   # rerunning replaces what the last run made
    path = c["folder"] + "/" + name
    if EA.does_asset_exist(path):
        EA.delete_asset(path)
    return tools.create_asset(name, c["folder"], cls, factory)


def rig(mesh):
    r = fresh("IK_" + mesh.get_name(), u.IKRigDefinition, u.IKRigDefinitionFactory())
    k = u.IKRigController.get_controller(r)
    k.set_skeletal_mesh(mesh)
    # False means Unreal did not recognise the skeleton; the chains then need setting by hand (add_retarget_chain).
    known = k.apply_auto_generated_retarget_definition()
    k.apply_auto_fbik()
    return r, known, sorted(str(ch.chain_name) for ch in k.get_retarget_chains())


(rs, ks, cs), (rt, kt, ct) = rig(src), rig(dst)
ret = fresh("RTG_%s_to_%s" % (src.get_name(), dst.get_name()), u.IKRetargeter, u.IKRetargetFactory())
k = u.IKRetargeterController.get_controller(ret)
S, T = u.RetargetSourceOrTarget.SOURCE, u.RetargetSourceOrTarget.TARGET
k.set_ik_rig(S, rs)
k.set_ik_rig(T, rt)
k.set_preview_mesh(S, src)
k.set_preview_mesh(T, dst)
k.add_default_ops()
k.assign_ik_rig_to_all_ops(S, rs)
k.assign_ik_rig_to_all_ops(T, rt)
k.auto_map_chains(u.AutoMapChainType.FUZZY, True)
# A-pose against T-pose lifts or drops every arm: line the target's limbs up with the source's rest pose.
if c["align"]:   # the default pose cannot be changed, so alignment goes into a new one
    k.set_current_retarget_pose(k.create_retarget_pose("Aligned", T), T)
    k.auto_align_all_bones(T)

assets = []
for p in c["anims"]:
    if EA.does_directory_exist(p):
        assets += [a for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(p, True)
                   if str(a.asset_class_path.asset_name) in ("AnimSequence", "BlendSpace", "BlendSpace1D", "AnimMontage", "AnimBlueprint")]
    else:
        assets.append(u.EditorAssetLibrary.find_asset_data(p))
made = []
if assets:
    i = u.IKRetargetBatchOperationInputs()
    i.assets_to_retarget, i.source_mesh, i.target_mesh, i.ik_retarget_asset = assets, src, dst, ret
    i.suffix, i.target_path = c["suffix"], c["folder"]
    i.overwrite_existing_files = True   # a rerun replaces its own results instead of adding copies named _RT1
    made = [str(a.package_name) for a in u.IKRetargetBatchOperation.run_batch_retarget(i)]
EA.save_directory(c["folder"], only_if_is_dirty=True, recursive=True)
result = {"retargeter": ret.get_path_name().split(".")[0], "source_known": ks, "target_known": kt,
          "chains_without_partner": sorted(set(cs) ^ set(ct)), "made": made}

