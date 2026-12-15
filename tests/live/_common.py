"""Shared by the live tests. They run inside the editor through the bridge and only touch their own folder and actors."""
import json
import pathlib
import runpy
import sys
import time

import unreal as u

SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "skills/unreal-autopilot/scripts"
TUT = "/Engine/Tutorial/SubEditors/TutorialAssets/Character/"   # UE4 mannequin with idle and walk, in every project
A = u.get_editor_subsystem(u.EditorActorSubsystem)


def folder():
    """A new folder each run: a name deleted earlier in the same editor session cannot be used again."""
    return "/Game/RoadmapTest/T%d" % int(time.time() * 1000)


def run(script, cfg):
    """Run a plugin script the way `ue.py py` does and return its result."""
    path = str(SCRIPTS / script)
    argv, sys.argv = sys.argv, [path, json.dumps(cfg)]
    try:
        return runpy.run_path(path, run_name="__main__").get("result")
    finally:
        sys.argv = argv


def second_mesh(f):
    """A copy of the tutorial mannequin under its own name, so two different meshes share one skeleton."""
    p = f + "/TPP_Copy"
    u.EditorAssetLibrary.duplicate_asset(TUT + "TutorialTPP", p)
    return p


def cleanup(f, labels=()):
    for a in A.get_all_level_actors():
        if a.get_actor_label() in labels:
            a.destroy_actor()
    u.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    u.EditorAssetLibrary.delete_directory(f)


def ok(cond, detail):
    return {"ok": bool(cond), "detail": detail}
