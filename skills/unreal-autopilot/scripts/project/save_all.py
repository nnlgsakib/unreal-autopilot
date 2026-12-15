"""Save every changed asset and level, without dialogs. A level that was never saved (Untitled) is skipped: saving it
opens a Save As dialog, which blocks the bridge. python ue.py py project/save_all.py"""
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
untitled = world is None or world.get_path_name().startswith("/Temp/")
ok = u.EditorLoadingAndSavingUtils.save_dirty_packages(not untitled, True)
result = {"saved": bool(ok), "level": "skipped: never saved, use File > Save Current Level As" if untitled else world.get_path_name().split(".")[0]}
