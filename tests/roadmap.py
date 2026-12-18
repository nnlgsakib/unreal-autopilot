"""Writes ROADMAP.md: the plugin's to-do list, where a box is ticked only when that feature's test passes.

python tests/roadmap.py                         offline checks; live results are kept from the last live run
python tests/roadmap.py --live PROJECT [ID ...] also run live tests in a THROWAWAY Unreal project (editor open, bridge on)
python tests/roadmap.py --live PROJECT --render also run tests that start a short render in that project

Add a test to tick a box:
- tests/live/<id>.py runs inside the editor and sets result = {"ok": True or False, "detail": "..."}.
  Make everything under a new folder from _common.folder() and delete it at the end.
- or a function in OFFLINE (no Unreal) or OUTSIDE (drives the editor from here, for pictures and renders).
A box stays empty while its test is missing or failing. Live tests only make and delete their own assets and actors.
"""
import argparse
import datetime
import json
import pathlib
import platform
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/unreal-autopilot/scripts"
LIVE = REPO / "tests/live"
RESULTS = REPO / "tests/roadmap_results.json"
LOCAL = REPO / "tests/roadmap_local.json"   # machine-only items, written to ROADMAP.local.md; both ignored by git
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

ITEMS = [   # section, id, title
    ("Done so far", "offline-tools", "Offline checks of ue.py, bridge, sandbox scripts and recipes"),
    ("Done so far", "character-retarget", "Retarget animations between skeletons (`character/retarget.py`)"),
    ("Done so far", "character-dress", "Costume parts follow the body (`character/dress.py`)"),
    ("Done so far", "film-animations", "Characters acting in film shots (`ANIMATIONS` in `build_reel.py`)"),
    ("Done so far", "look-stylize", "Stylize passes compile and attach: toon, painting, pixel art (`look/grade.py`)"),

    ("1. Finish what exists", "render-crash", "No editor crash when a render starts with the bridge on (Python crashed twice at render start)"),
    ("1. Finish what exists", "colour-looks", "Every colour look moves the picture the way its name says (measured with scopes)"),
    ("1. Finish what exists", "cloth", "Chaos Cloth on a costume part, live (5.8: the pin weight map is painted by hand)"),
    ("1. Finish what exists", "hair", "Groom hair and fur bound to a character, live (needs a groom asset: none ships with the engine)"),
    ("1. Finish what exists", "metahuman", "MetaHuman created and animated, live (needs Epic sign-in for rigging and the optional MetaHuman content)"),
    ("1. Finish what exists", "mutable", "Switchable outfits with Mutable, live (needs a Customizable Object made in the editor: Python cannot build its graph)"),
    ("1. Finish what exists", "motion-matching", "Motion Matching locomotion, live (5.8: the anim graph node is placed by hand)"),
    ("1. Finish what exists", "stylize-motion", "Stylized looks checked in a moving render (flicker, speed)"),
    ("1. Finish what exists", "platform-mac", "Works on macOS"),
    ("1. Finish what exists", "platform-linux", "Works on Linux"),
    ("1. Finish what exists", "engine-next", "Works on the next Unreal version after 5.8"),

    ("2. Game development", "gameplay-basics", "Gameplay basics: Enhanced Input, Game Mode, Player Controller, movement, cameras, save games"),
    ("2. Game development", "ui-umg", "Menus and HUD (UMG)"),
    ("2. Game development", "ai", "Enemies and NPCs: AI controller that chases the player along the navigation mesh"),
    ("2. Game development", "ai-trees", "Behavior Tree and StateTree editing (5.8: the editor rebuilds trees from its graph; StateTree tasks and compile are editor-only)"),
    ("2. Game development", "gas", "Abilities (Gameplay Ability System): effect, ability, granted to a character"),
    ("2. Game development", "game-audio", "Game sound: MetaSounds, 3D sound, music"),
    ("2. Game development", "destruction", "Destruction: meshes fractured into pieces that break in Play"),
    ("2. Game development", "vehicles", "Vehicles (Chaos Vehicles plugin)"),
    ("2. Game development", "multiplayer", "Multiplayer: replication, testing with several players"),
    ("2. Game development", "open-worlds", "Big open worlds: World Partition levels and Data Layers (HLOD build not tested)"),
    ("2. Game development", "performance", "Performance: Unreal Insights, GPU profiling, Nanite and Lumen budgets"),

    ("3. Shipping a game", "packaging", "Packaged playable build (Windows first, then Android and consoles)"),
    ("3. Shipping a game", "automated-tests", "Automation and Functional Tests, run on every change"),
    ("3. Shipping a game", "source-control", "Source control for Unreal: Git LFS or Perforce, file locking"),
    ("3. Shipping a game", "other-platforms", "Mobile, VR (OpenXR), localisation"),

    ("4. The plugin itself", "more-agents", "Specialist agents: level designer, gameplay programmer, technical artist, QA tester"),
    ("4. The plugin itself", "slash-commands", "Slash commands for common jobs: status, picture of the view, safe save"),
    ("4. The plugin itself", "live-suite", "Every live test passed in the last live run"),
    ("4. The plugin itself", "router", "Main skill routes each request to an area skill and agent; plan tasks name theirs"),
    ("4. The plugin itself", "scene-plan", "Scene plan: creative direction, breakdown by source, small tasks ticked only with proof"),
    ("4. The plugin itself", "changelog-install", "CHANGELOG.md and an install section in the README"),
]


def ok(cond, detail):
    return {"ok": bool(cond), "detail": detail}


def offline_tools():
    r = subprocess.run([sys.executable, str(REPO / "tests/test_tools.py")], capture_output=True, text=True)
    return ok(r.returncode == 0 and "all checks passed" in r.stdout, (r.stdout + r.stderr).strip().splitlines()[-1][:120])


def broken_refs(path):
    """Frontmatter with a description, and every guide or script a file names must exist."""
    import re
    text = path.read_text(encoding="utf-8")
    bad = [] if text.startswith("---\n") and "\ndescription: " in text.split("\n---", 1)[0] else ["frontmatter"]
    skill = REPO / "skills/unreal-autopilot"
    for ref in set(re.findall(r"references/[\w-]+\.md", text)):
        bad += [] if (skill / ref).exists() else [ref]
    for scr in set(re.findall(r"\b((?:game|project|film|look|character|world|sandbox)/[\w-]+\.py)", text)):
        bad += [] if (skill / "scripts" / scr).exists() else [scr]
    return ["%s: %s" % (path.name, b) for b in bad]


def more_agents():
    files = sorted((REPO / "agents").glob("*.md"))
    bad = [b for f in files for b in broken_refs(f)]
    return ok(len(files) >= 5 and not bad, "agents: %s; broken: %s" % (", ".join(f.stem for f in files), ", ".join(bad) or "none"))


def slash_commands():
    files = sorted((REPO / "commands").glob("*.md")) if (REPO / "commands").is_dir() else []
    bad = [b for f in files for b in broken_refs(f)]
    return ok(len(files) >= 3 and not bad, "commands: %s; broken: %s" % (", ".join(f.stem for f in files) or "none", ", ".join(bad) or "none"))


def changelog_install():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    return ok((REPO / "CHANGELOG.md").exists() and "\n## Install" in readme, "CHANGELOG.md %s, install section %s"
              % ("found" if (REPO / "CHANGELOG.md").exists() else "missing", "found" if "\n## Install" in readme else "missing"))


def scene_plan():
    """plan.py refuses ticks without proof and out of order; the guide, agent and command exist and point at real files."""
    files = [REPO / "skills/unreal-autopilot/references/scene-plan.md", REPO / "agents/art-director.md", REPO / "commands/unreal-plan.md"]
    bad = [b for f in files[1:] if f.exists() for b in broken_refs(f)] + [f.name + " missing" for f in files if not f.exists()]
    r = subprocess.run([sys.executable, "-c", "import sys, pathlib, tempfile; sys.path.insert(0, 'tests'); import test_tools as t; "
                        "d = tempfile.mkdtemp(); t.test_plan(pathlib.Path(d))"], cwd=REPO, capture_output=True, text=True)
    return ok(r.returncode == 0 and not bad, "plan check, next, proof required, order kept, blocked tasks skipped: %s; broken: %s"
              % ("pass" if r.returncode == 0 else r.stderr.strip().splitlines()[-1], ", ".join(bad) or "none"))


def router():
    """Every skill has a name matching its folder and working references; the router names every skill; every skill and
    agent named by the router or by plan.py's task kinds exists."""
    import re
    skills = {f.parent.name: f for f in (REPO / "skills").glob("*/SKILL.md")}
    agents = {f.stem for f in (REPO / "agents").glob("*.md")}
    bad = [b for f in skills.values() for b in broken_refs(f)]
    bad += ["%s: name" % n for n, f in skills.items() if "\nname: %s\n" % n not in f.read_text(encoding="utf-8").split("\n---", 1)[0] + "\n"]
    main = skills["unreal-autopilot"].read_text(encoding="utf-8")
    route = main[main.index("## Route every request"):]
    bad += ["router misses " + n for n in skills if n != "unreal-autopilot" and "`%s`" % n not in route]
    bad += ["router names unknown " + x for x in set(re.findall(r"`(unreal-[\w-]+)`", route)) - set(skills)]
    bad += ["router names unknown agent " + x for x in set(re.findall(r"`([a-z]+-[a-z-]+)`", route)) - set(skills) - agents if not x.startswith("unreal")]
    sys.path.insert(0, str(REPO / "skills/unreal-autopilot/scripts/project"))
    import plan
    for k, (_, _, sk, ag) in plan.KINDS.items():
        bad += ["kind %s: skill %s" % (k, sk)] if sk and sk not in skills else []
        bad += ["kind %s: agent %s" % (k, ag)] if ag and ag not in agents else []
    return ok(not bad, "%d skills (%s), %d agents, %d task kinds routed; broken: %s"
              % (len(skills), ", ".join(sorted(skills)), len(agents), len(plan.KINDS), ", ".join(bad) or "none"))


def live_suite(results):
    ids = live_ids()
    bad = [i for i in ids if not results.get(i, {}).get("ok") or results[i].get("how") != "live"]
    return ok(ids and not bad, "%d of %d live tests pass; still open: %s" % (len(ids) - len(bad), len(ids), ", ".join(bad) or "none"))


def source_control():
    """project/git_setup.py in a temporary project: real git must ignore Saved/ and send .uasset to LFS, lockable."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        (root / "Demo.uproject").write_text("{}", encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "project/git_setup.py"), str(root), "--init"], capture_output=True, text=True)
        if r.returncode:
            return ok(False, (r.stdout + r.stderr).strip()[-200:])
        git = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()  # noqa: E731
        attrs = git("check-attr", "filter", "lockable", "--", "Content/Maps/Main.umap")
        ignored = git("check-ignore", "Saved/Logs/x.log", "Intermediate/a", "Content/Maps/Main.umap").splitlines()
        good = "filter: lfs" in attrs and "lockable: set" in attrs and ignored == ["Saved/Logs/x.log", "Intermediate/a"]
        return ok(good, "git: .umap goes to LFS and is lockable: %s; Saved and Intermediate ignored, Content kept: %s"
                  % ("filter: lfs" in attrs and "lockable: set" in attrs, ignored == ["Saved/Logs/x.log", "Intermediate/a"]))


OFFLINE = {"offline-tools": offline_tools, "more-agents": more_agents, "slash-commands": slash_commands, "changelog-install": changelog_install, "source-control": source_control, "scene-plan": scene_plan, "router": router}


# --- tests that drive the editor from outside: pictures and renders --------------------------------------------------
def ue(project, *args, timeout=900):
    r = subprocess.run([sys.executable, str(SCRIPTS / "ue.py"), "--project", str(project), *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError((r.stdout + r.stderr).strip()[-400:])
    return r.stdout


def colour_looks(project, tmp):
    """Each colour look against the neutral picture from one camera. Expectations are only directions, never exact values."""
    cam = tmp / "cam.py"
    cam.write_text("import unreal as u\nu.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info("
                   "u.Vector(-600, -300, 300), u.Rotator(pitch=-15, yaw=25, roll=0))\n", encoding="utf-8")
    expect = {   # look: checks on (picture minus neutral)
        "warm_golden": lambda d: d["midtones"]["warm(+)/cool(-)"] > 3,
        "cold": lambda d: d["midtones"]["warm(+)/cool(-)"] < -3,
        "teal_orange": lambda d: d["shadows"]["warm(+)/cool(-)"] < 0,
        "noir": lambda d: d["picture saturation"] < 3,
        "bleach_bypass": lambda d: d["saturation"] < -5,
        "vivid": lambda d: d["saturation"] > 2,
        "pastel": lambda d: d["saturation"] < -3,
        "vintage": lambda d: d["saturation"] < 0,
        "cyberpunk": lambda d: d["saturation"] > 0,
        "film": lambda d: True, "dreamy": lambda d: True,   # bloom and curve looks: only "it applies without error"
    }
    sys.path.insert(0, str(SCRIPTS / "film"))
    grade = str(SCRIPTS / "look/grade.py")
    ue(project, "front")
    shots = {}
    for look in ["off"] + list(expect):
        ue(project, "py", grade, json.dumps({"off": True} if look == "off" else {"look": look}))
        ue(project, "py", str(cam))
        shots[look] = tmp / ("look_%s.png" % look)
        ue(project, "shot", str(shots[look]), "--size", "640x360", "--wait", "5")
    ue(project, "py", grade, json.dumps({"off": True}))
    measure = pictures_measure()
    base, failed = measure(shots["off"]), []
    for look, check in expect.items():
        m = measure(shots[look])
        d = {"saturation": m["saturation 0..100"] - base["saturation 0..100"], "picture saturation": m["saturation 0..100"]}
        for k in ("shadows", "midtones", "highlights"):
            if isinstance(m[k], dict) and isinstance(base[k], dict):
                d[k] = {kk: m[k][kk] - base[k][kk] for kk in ("warm(+)/cool(-)", "green(+)/magenta(-)")}
        try:
            if not check(d):
                failed.append(look)
        except KeyError:
            failed.append(look + " (scene lacks that range)")
    return ok(not failed, "%d looks measured; wrong: %s" % (len(expect), ", ".join(failed) or "none"))


def pictures_measure():
    src = (SCRIPTS / "film/pictures.py").read_text(encoding="utf-8")
    scope = {"__name__": "roadmap"}
    exec(compile(src.split("\na = ap.parse_args()")[0], "pictures.py", "exec"), scope)
    return scope["measure"]


def render_crash(project, tmp):
    """Starts a 30-frame 640x360 render with the bridge on, then watches for frames and a crash."""
    out = pathlib.Path(project) / "Saved/MovieRenders/RoadmapSmoke"
    for f in out.glob("*.png") if out.exists() else []:
        f.unlink()
    ue(project, "py", str(LIVE / "_render_smoke.py"))
    end = time.time() + 600
    while time.time() < end:
        time.sleep(10)
        alive = json.loads(ue(project, "status"))["editors_running"] > 0
        n = len(list(out.glob("*.png"))) if out.exists() else 0
        if not alive:
            return ok(False, "editor closed during the render after %d frames" % n)
        if n >= 30:
            return ok(True, "30 frames rendered, editor still running")
    return ok(False, "no crash, but only %d of 30 frames after 10 minutes" % n)


def staged(project, script, stages):
    """Run a Play mode test one stage per bridge call (Play mode starts and stops between frames), waiting after each.
    On an error it still stops Play mode and cleans up, then reports that first error."""
    g, err = str(LIVE / script), None
    try:
        for stage, wait in stages:
            ue(project, "py", g, stage)
            time.sleep(wait)
    except Exception as e:
        err = str(e).strip().splitlines()[-1][:200]
    ue(project, "py", g, "stop")
    time.sleep(5)
    r = json.loads(ue(project, "py", g, "finish"))
    return ok(r["ok"] and not err, (err + "; " if err else "") + r["detail"])


def gameplay_basics(project, tmp):
    """game/starter.py in Play mode: the player is our character, keys are bound, pushed input moves and turns it."""
    return staged(project, "_gameplay.py", [("setup", 0), ("play", 12), ("push", 2), ("check", 0)])


def ui_umg(project, tmp):
    """game/ui.py in Play mode: the HUD shows and its functions work; the menu shows, and its Quit button ends the game."""
    return staged(project, "_ui.py", [("setup", 0), ("play", 12), ("hud", 0), ("stop", 5), ("menu_mode", 0), ("play", 12),
                                      ("menu", 4), ("quitcheck", 0)])


def packaging(project, tmp):
    """project/package.py: a Development build of the test project that cooks, and starts a world without a window."""
    out = tmp / "package"
    r = subprocess.run([sys.executable, str(SCRIPTS / "project/package.py"), str(out), "--project", str(project)],
                       capture_output=True, text=True, timeout=7200)
    lines = (r.stdout + r.stderr).strip().splitlines()
    start = [x for x in lines if x.startswith("start check:")]
    return ok(r.returncode == 0 and start and "ok," in start[0], (start or lines[-1:] or ["no output"])[0][:200])


def automated_tests(project, tmp):
    """game/functional_test.py and project/run_tests.py: one test that must pass, one that must fail, read from the report."""
    level = "/Game/RoadmapTest/T%d/L_Tests" % int(time.time())
    run = [sys.executable, str(SCRIPTS / "project/run_tests.py"), "--project", str(project), "--out", str(tmp / "tests")]
    states = {}
    try:
        for name, cond in (("Good", "true"), ("Bad", "false")):
            r = subprocess.run(run + ["--setup", str(SCRIPTS / "game/functional_test.py"),
                                      json.dumps({"name": name, "level": level, "body": ['(Asserts|AssertTrue :Condition %s :Message "m")' % cond]})]
                               + (["--filter", "Project.Functional Tests." + level[6:].replace("/", ".")] if name == "Bad" else ["--filter", "None.Nothing"]),
                               capture_output=True, text=True, timeout=3600)
        for line in r.stdout.splitlines():
            if "FT_" in line:
                states[line.split("FT_")[1].split()[0]] = line.split()[0]
    finally:
        rm = tmp / "rm.py"
        rm.write_text("import unreal\nunreal.EditorAssetLibrary.delete_directory(%r)\n" % level.rsplit("/", 1)[0], encoding="utf-8")
        try:
            ue(project, "py", str(rm))
        except RuntimeError:
            pass   # no open editor: the folder stays, delete it by hand
    return ok(states == {"Good": "Success", "Bad": "Fail"}, "hidden editor ran the level's tests: %s" % (states or "no results"))


def ai(project, tmp):
    """game/enemy.py in Play mode: an enemy placed on a reachable point 4 to 15 m away walks to the player along the navigation mesh."""
    return staged(project, "_ai.py", [("setup", 15), ("place", 2), ("play", 3), ("first", 4), ("second", 0)])


def performance(project, tmp):
    """project/perf.py against a known frame rate: with t.MaxFPS 30 it must measure about 30 FPS."""
    perf = str(SCRIPTS / "project/perf.py")
    cv = tmp / "cv.py"
    cv.write_text("import unreal as u\nresult = u.SystemLibrary.get_console_variable_float_value('t.MaxFPS')\n", encoding="utf-8")
    old = json.loads(ue(project, "py", str(cv)))
    ue(project, "front")
    ue(project, "console", "t.MaxFPS 30")
    try:
        time.sleep(2)
        ue(project, "py", perf, "start")
        time.sleep(6)
        r = json.loads(ue(project, "py", perf, "stop"))
    finally:
        ue(project, "console", "t.MaxFPS %s" % old)
    fps = r["average_fps"]
    return ok(27 <= fps <= 33 and r["frames"] > 100, "capped at 30 FPS, measured %s FPS over %d frames (median %s ms, p99 %s ms)"
              % (fps, r["frames"], r["frame_ms"]["median"], r["frame_ms"]["p99"]))


def game_audio(project, tmp):
    """game/sound.py in Play mode: a looping MetaSound keeps playing, a one-shot one ends by itself, the loop is 3D."""
    return staged(project, "_sound.py", [("setup", 2), ("play", 4), ("check", 0)])


def multiplayer(project, tmp):
    """Listen server plus one client in Play mode: both have two players, and a move on the server reaches the client."""
    return staged(project, "_mp.py", [("setup", 0), ("play", 20), ("move", 3), ("check", 0)])


def destruction(project, tmp):
    """game/destructible.py: a cube fractured by a Dataflow graph is whole in Play mode and breaks when crumbled."""
    return staged(project, "_destruct.py", [("setup", 0), ("play", 6), ("before", 0), ("hit", 2), ("after", 0)])


def open_worlds(project, tmp):
    """game/open_world.py: a partitioned level with Data Layers; a layer set to start unloaded is missing in Play mode."""
    return staged(project, "_world.py", [("setup", 2), ("play", 8), ("check", 0)])


def abilities(project, tmp):
    """game/ability.py: the player is given the ability at BeginPlay; activating it applies the effect (Health -10)."""
    return staged(project, "_gas.py", [("setup", 0), ("play", 6), ("use", 2), ("check", 0)])


def vehicles(project, tmp):
    """game/vehicle.py: the car is the player; holding W in Play mode makes it drive off."""
    return staged(project, "_vehicle.py", [("setup", 0), ("play", 6), ("start", 1), ("sample", 1), ("sample", 1), ("sample", 1), ("check", 0)])


OUTSIDE = {"colour-looks": colour_looks, "render-crash": render_crash, "gameplay-basics": gameplay_basics, "ui-umg": ui_umg, "packaging": packaging, "automated-tests": automated_tests, "ai": ai, "performance": performance, "game-audio": game_audio, "multiplayer": multiplayer, "destruction": destruction, "open-worlds": open_worlds, "gas": abilities, "vehicles": vehicles}
RENDERS = {"render-crash"}


def live_ids():
    return sorted({p.stem for p in LIVE.glob("*.py") if not p.stem.startswith("_")} | set(OUTSIDE))


def run_live(project, ids, allow_render):
    import ue as uemod
    tmp = pathlib.Path(project) / "Saved/Autopilot/roadmap"
    tmp.mkdir(parents=True, exist_ok=True)
    version = engine_version(project)
    out = {}
    for i in ids:
        if i in RENDERS and not allow_render:
            print("skip", i, "(needs --render)")
            continue
        print("live", i, "...", flush=True)
        try:
            if i in OUTSIDE:
                r = OUTSIDE[i](project, tmp)
            else:
                v = uemod.ask(pathlib.Path(project), "py", (LIVE / (i + ".py")).as_posix(), [], timeout=1200)
                r = v["result"] or ok(False, "test set no result")
        except Exception as e:   # a failing test must not stop the others
            r = ok(False, "error: " + str(e).strip().splitlines()[-1][:200])
        r.update(how="live", unreal=version)
        print("  ", "PASS" if r["ok"] else "FAIL", r["detail"])
        out[i] = r
    return out


def engine_version(project):
    try:
        import ue as uemod
        b = json.loads((uemod.engine_root(pathlib.Path(project)) / "Build/Build.version").read_text("utf-8"))
        return "%d.%d.%d" % (b["MajorVersion"], b["MinorVersion"], b["PatchVersion"])
    except Exception:
        return "unknown"


def local_items():
    """Machine-only checks from tests/roadmap_local.json: {"id", "title", "gone": path} or {"id", "title", "lacks": [file, text]}."""
    if not LOCAL.exists():
        return [], {}
    items, res = [], {}
    for x in json.loads(LOCAL.read_text(encoding="utf-8")):
        items.append(("5. Cleanup on this machine (not committed)", x["id"], x["title"]))
        if "gone" in x:
            res[x["id"]] = ok(not pathlib.Path(x["gone"]).exists(), "gone" if not pathlib.Path(x["gone"]).exists() else "still there")
        else:
            f, text = x["lacks"]
            has = pathlib.Path(f).exists() and text in pathlib.Path(f).read_text(encoding="utf-8", errors="ignore")
            res[x["id"]] = ok(not has, "still has %s" % text if has else "done")
    return items, res


def write(results, local):
    items, local_res = local
    today = datetime.date.today().isoformat()
    lines = ["# Roadmap", "", "Ticked only by tests: `python tests/roadmap.py` (offline) and `python tests/roadmap.py --live PROJECT` "
             "(in a throwaway Unreal project). To tick a box, add its test (see the top of `tests/roadmap.py`), not an x.", ""]
    section = None
    done = total = 0
    for sec, i, title in ITEMS + items:
        if sec != section:
            lines += ["", "## " + sec, ""]
            section = sec
        r = local_res.get(i) or results.get(i)
        has_test = i in OFFLINE or i in OUTSIDE or (LIVE / (i + ".py")).exists() or i in local_res or i == "live-suite"
        total += 1
        if r and r["ok"]:
            done += 1
            how = "live, Unreal %s, %s, %s" % (r.get("unreal"), r.get("os"), r.get("when")) if r.get("how") == "live" else r.get("when", today)
            lines.append("- [x] %s. %s (%s)" % (title, r["detail"], how))
        elif r:
            lines.append("- [ ] %s. **Failing:** %s (%s)" % (title, r["detail"], r.get("when", today)))
        else:
            lines.append("- [ ] %s. %s" % (title, "Test written, not run live yet" if has_test else "No test yet"))
    lines[2:2] = ["%d of %d done." % (done, total), ""]
    (REPO / "ROADMAP.md").write_text("\n".join(lines).replace("\n\n\n", "\n\n") + "\n", encoding="utf-8", newline="\n")
    print("ROADMAP.md: %d of %d done" % (done, total))


def write_local(items, res):
    lines = ["# This machine (not committed)", ""] + ["- [%s] %s. %s" % ("x" if res[i]["ok"] else " ", t, res[i]["detail"]) for _, i, t in items]
    (REPO / "ROADMAP.local.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("ROADMAP.local.md: %d of %d done" % (sum(res[i]["ok"] for _, i, _ in items), len(items)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", metavar="PROJECT")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    stamp = {"when": datetime.date.today().isoformat(), "os": platform.system()}
    for i, f in OFFLINE.items():
        results[i] = {**f(), **stamp, "how": "offline"}
    if a.live:
        for i, r in run_live(a.live, a.ids or live_ids(), a.render).items():
            results[i] = {**r, **stamp}
    results["live-suite"] = {**live_suite(results), **stamp, "how": "offline"}
    RESULTS.write_text(json.dumps(results, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    write(results, ([], {}))
    items, res = local_items()
    if items:   # private paths: a separate file that git ignores
        write_local(items, res)


if __name__ == "__main__":
    main()
