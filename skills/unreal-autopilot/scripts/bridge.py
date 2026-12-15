"""Runs inside Unreal. Watches <Project>/Saved/Autopilot for requests from ue.py and answers them.

Start it with `python ue.py bridge`, or in the Unreal console: py "<path>/bridge.py"
Anything that can write to that folder can run code in the editor, so it lives in the project's own Saved folder only.
"""
import builtins
import contextlib
import io
import json
import os
import sys
import time
import traceback

import unreal as u

DIR = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()), "Autopilot")
OLD_CVARS = os.path.join(DIR, "cvars_before.json")


def world():
    """The Play mode world while playing, else the editor world. In Play mode get_editor_world() returns None, and a
    console command given no world crashed the editor (Input.+key reads the world's player)."""
    ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    w = ed.get_game_world() or ed.get_editor_world()
    if w is None:
        raise RuntimeError("no world to run the command in")
    return w


def console(command):
    u.SystemLibrary.execute_console_command(world(), command)


def raising():
    """Toolset calls (BlueprintTools and others) only log their errors and return an empty value when called from Python:
    a failed write_graph_dsl looked like success. With this they raise, so the script stops at the real error."""
    try:
        import toolset_registry
        return toolset_registry.tool_raising_exceptions()
    except (ImportError, AttributeError):
        return contextlib.nullcontext()


def run_python(path, args):
    """Run a file like `python file.py args`. What it prints, and a variable called `result`, go back to the caller."""
    scope = {"__name__": "__main__", "__file__": path}
    argv, sys.argv = sys.argv, [path] + args
    out = io.StringIO()
    try:
        with open(path, encoding="utf-8") as f, contextlib.redirect_stdout(out), raising():
            exec(compile(f.read(), path, "exec"), scope)
    finally:
        sys.argv = argv
    return {"printed": out.getvalue(), "result": scope.get("result")}


def jump(frame):
    """Move the open Level Sequence to a frame and look through its Camera Cuts track."""
    lib = u.LevelSequenceEditorBlueprintLibrary
    p = u.MovieSceneSequencePlaybackParams()
    p.frame = u.FrameTime(u.FrameNumber(frame))
    p.update_method = u.UpdatePositionMethod.JUMP
    lib.set_lock_camera_cut_to_viewport(True)
    lib.set_global_position(p, u.MovieSceneTimeUnit.DISPLAY_RATE)
    return lib.get_global_position(u.MovieSceneTimeUnit.DISPLAY_RATE).frame.frame_number.value


def set_cvars(values):
    """Apply console variables and remember the first old value of each, so restore_cvars can undo it."""
    old = json.load(open(OLD_CVARS)) if os.path.exists(OLD_CVARS) else {}
    for k in values:
        old.setdefault(k, u.SystemLibrary.get_console_variable_string_value(k))
    with open(OLD_CVARS, "w") as f:
        json.dump(old, f)
    for k, v in values.items():
        console("%s %s" % (k, v))
    return len(values)


def restore_cvars():
    if not os.path.exists(OLD_CVARS):
        return 0
    old = json.load(open(OLD_CVARS))
    for k, v in old.items():
        if v != "":
            console("%s %s" % (k, v))
    os.remove(OLD_CVARS)
    return len(old)


def screenshot(path, width, height):
    if os.path.exists(path):
        os.remove(path)
    u.AutomationLibrary.take_high_res_screenshot(width, height, path)
    return path  # written a few frames later; ue.py waits for it


def stop():
    u.unregister_slate_post_tick_callback(builtins._autopilot)
    del builtins._autopilot
    with contextlib.suppress(OSError):
        os.remove(os.path.join(DIR, "alive"))


ACTIONS = {"console": console, "py": run_python, "frame": jump, "cvars": set_cvars, "restore": restore_cvars,
           "shot": screenshot, "stop": stop, "ping": lambda: "pong"}
state = {"next": 0.0, "beat": 0.0}


def tick(_):
    now = time.time()
    # A popup inside a running script keeps the editor ticking; running Python again inside it crashed the editor.
    if now < state["next"] or state.get("busy"):
        return
    state["busy"] = True
    try:
        serve(now)
    finally:
        state["busy"] = False


def serve(now):
    state["next"] = now + 0.1
    if now > state["beat"]:
        state["beat"] = now + 1
        with open(os.path.join(DIR, "alive"), "w") as f:
            f.write(str(now))
    for name in sorted(n for n in os.listdir(DIR) if n.startswith("req-") and n.endswith(".json")):
        path = os.path.join(DIR, name)
        with open(path, encoding="utf-8") as f:
            req = json.load(f)
        os.remove(path)
        try:
            res = {"ok": True, "value": ACTIONS[req["do"]](*req.get("args", []))}
        except BaseException:  # a script's sys.exit must not stop the bridge either
            res = {"ok": False, "error": traceback.format_exc()}
        done = os.path.join(DIR, name.replace("req-", "res-"))
        with open(done + ".tmp", "w", encoding="utf-8") as f:
            json.dump(res, f, default=str)
        os.replace(done + ".tmp", done)


os.makedirs(DIR, exist_ok=True)
for stale in os.listdir(DIR):
    if stale.startswith(("req-", "res-")):
        os.remove(os.path.join(DIR, stale))
if hasattr(builtins, "_autopilot"):  # started twice: replace the old one
    u.unregister_slate_post_tick_callback(builtins._autopilot)
builtins._autopilot = u.register_slate_post_tick_callback(tick)
u.log("AUTOPILOT bridge ready in %s" % DIR)
