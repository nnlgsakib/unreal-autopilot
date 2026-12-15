import importlib
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import _common as c  # noqa: E402
importlib.reload(c)

f = c.folder()
try:
    r = c.run("character/dress.py", {"name": "BP_RoadmapHero", "folder": f, "body": c.TUT + "TutorialTPP",
                                    "parts": [c.second_mesh(f)], "anim": c.TUT + "Tutorial_Idle", "at": [0, 0, -50000, 0]})
    a = [x for x in c.A.get_all_level_actors() if x.get_actor_label() == r["placed"]][0]
    body = a.skeletal_mesh_component
    part = [x for x in a.get_components_by_class(c.u.SkeletalMeshComponent) if x != body][0]
    lead = part.get_editor_property("leader_pose_component")
    gap = (part.get_socket_location("hand_r") - body.get_socket_location("hand_r")).length()
    result = c.ok(lead == body and gap < 0.5, "part follows body: %s, hand gap %.2f cm" % (lead == body, gap))
finally:
    c.cleanup(f, ["RoadmapHero"])
