"""Checks that need no Unreal: python tests/test_tools.py

The MCP server, the `unreal` module and the sandbox are small stand-ins. Tool inputs below were copied from UE 5.8.4 schemas.
"""
import builtins
import http.server
import json
import io
import contextlib
import os
import pathlib
import sys
import tempfile
import threading
import time
import types

ROOT = pathlib.Path(__file__).resolve().parents[1] / "skills/unreal-autopilot/scripts"
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import ue  # noqa: E402

TOOLS = {   # tool: (required, optional)
    # Niagara names follow the C++ inputs (System becomes system), like the PCG ones; not yet copied from a live schema
    "NiagaraToolset_System.GetSystemSummary": ("system", ""), "NiagaraToolset_System.GetSystemCompileState": ("system", ""),
    "NiagaraToolset_System.GetStackIssues": ("system", ""),
    "SceneTools.add_to_scene_from_asset": ("asset_path name xform", "parent snap_to_ground"),
    "SceneTools.find_actors": ("name tag collision_channels", "root actor_type bounds"),
    "SceneTools.get_current_level": ("", ""),
    "AssetTools.save_assets": ("asset_paths", ""), "AssetTools.exists": ("path", ""),
    "MaterialTools.recompile": ("material_or_function", ""), "MaterialTools.create_material": ("folder_path asset_name", ""),
    "MaterialTools.add_expression": ("material_or_function expression_class x y", ""),
    "MaterialTools.connect_to_output": ("expression output_name material_property", ""),
    "MaterialTools.connect_expressions": ("from_expression from_output_name to_expression to_input_name", ""),
    "ObjectTools.set_properties": ("instance values", ""), "ObjectTools.get_properties": ("instance properties", ""),
    "ActorTools.get_components": ("actor", "component_type"),
    "DataAssetTools.create": ("folder_path asset_name asset_type", ""),
    "PCGToolset.SpawnGraphInstance": ("graph name transform jsonParams", ""), "PCGToolset.GetNodeInfo": ("node", ""), "PCGToolset.UpdateNode": ("node jsonParams nodeTitle", ""),
    "PCGToolset.GetGraphStructure": ("graph", ""), "PCGToolset.ExecuteGraphInstance": ("pCGVolume", ""),
    "PCGToolset.AddNode": ("graph nativeNodeType nodeName jsonParams nodeTitle nodeComment", "xPositionIdx yPositionIdx"),
    "PCGToolset.ConnectNodePins": ("fromNode fromPinLabel toNode toPinLabel", ""), "PCGToolset.SetGraphParams": ("graph params", ""),
}


def sandbox(name, config, scene=()):
    """Run a recipe against fake tools that reject wrong input names. Returns its answer and the calls it made."""
    calls, store = [], {}

    def execute_tool(tool, text):
        short, args = ".".join(tool.split(".")[-2:]), json.loads(text)
        need, may = (set(x.split()) for x in TOOLS[short])
        assert need <= set(args) <= need | may, (short, set(args) ^ need)
        calls.append((short, args))
        r = {"refPath": "/Fake/%s_%d" % (short, len(calls))}
        if short == "ObjectTools.set_properties":
            store.setdefault(args["instance"]["refPath"], {}).update(json.loads(args["values"]))
        return {"returnValue": {
            "SceneTools.find_actors": [{"refPath": "/Lvl:" + n} for n in scene if args.get("name") and args["name"] in n], "AssetTools.exists": "/GT_" in args.get("path", ""),   # grass types must exist already
            "PCGToolset.GetGraphStructure": {"nodes": []}, "PCGToolset.GetNodeInfo": {"paramOverrides": {"meshSelectorParameters": {"refPath": "/Fake/Sel"}}}, "PCGToolset.SpawnGraphInstance": {"actor": r},
            "ActorTools.get_components": [{"refPath": "/Lvl:a.StaticMeshComponent0"}, {"refPath": "/Lvl:a.PCG Component"}, {"refPath": "/Lvl:a.HeightFogComponent0"}],
            "ObjectTools.get_properties": json.dumps(store.get(args.get("instance", {}).get("refPath"), {})),
            "NiagaraToolset_System.GetStackIssues": {"issues": [{"severity": "Info"}, {"severity": "Error"}]},
            "SceneTools.get_current_level": "/Game/Map"}.get(short, r)}
    scope = {"execute_tool": execute_tool}
    exec(ue.with_config((ROOT / "sandbox" / name).read_text("utf-8"), json.dumps(config)), scope)
    return scope["run"](), calls


def test_recipes():
    _, calls = sandbox("scatter.py", {"meshes": ["/Game/A/SM_Tree"], "name": "Pine"})
    assert ("ObjectTools.set_properties", {"instance": {"refPath": "/Fake/Sel"}, "values": '{"attributeName": "Mesh"}'}) in calls
    assert sum(c[0] == "PCGToolset.ConnectNodePins" for c in calls) == 9
    mask = next(json.loads(a["jsonParams"]) for n, a in calls if a.get("nativeNodeType") == "Get Texture Data")
    assert mask["colorChannel"] == "Red" and mask["bUseAbsoluteTransform"] and mask["transform"]["scale"]["x"] == 400000
    _, calls = sandbox("scatter.py", {"meshes": ["/Game/A/SM_Crate"], "name": "Crates", "surface": "any", "area_m": [20, 10], "mask": "",
                                      "ray": "up", "only_tag": "Ceiling", "per_m2": 0.25})
    kinds = [json.loads(a["jsonParams"]) | {"k": a["nativeNodeType"]} for n, a in calls if n == "PCGToolset.AddNode"]
    assert [k["k"] for k in kinds][:3] == ["Create Points Grid", "Transform Points", "World Raycast"] and not any(k["k"] == "Get Texture Data" for k in kinds)
    assert kinds[0]["gridExtents"] == {"x": 1000, "y": 500, "z": 0} and kinds[0]["cellSize"]["x"] == 200
    assert kinds[2]["rayDirection"]["z"] == 1 and kinds[2]["worldQueryParams"]["actorTagsList"] == "Ceiling"
    links = [(a["fromNode"]["refPath"], a["toNode"]["refPath"]) for n, a in calls if n == "PCGToolset.ConnectNodePins"]
    assert len(links) == 6, links
    r, _ = sandbox("grass_type.py", {"varieties": [{"mesh": "/Game/A/SM_G"}, {"mesh": "/Game/A/SM_H", "density": 3}]})
    assert r["varieties"] == r["wanted"] == 2
    _, calls = sandbox("volume.py", {"partition_cm": 204800, "size_m": [8000, 8000, 1600]}, ["PCGWorldActor_0"])
    assert next(a for n, a in calls if n == "PCGToolset.SpawnGraphInstance")["transform"]["scale"]["x"] == 4000
    try:
        sandbox("volume.py", {}, ["PCG_Nature"])
        raise AssertionError("stacked a second volume")
    except ValueError:
        pass
    _, calls = sandbox("lake_mist.py", {"water_cm": 10080}, ["ExponentialHeightFog_0"])
    assert any("volumetricFogDistance" in a.get("values", "") for n, a in calls)
    r, calls = sandbox("niagara_inspect.py", {"system": "/Game/FX/NS_Fire.NS_Fire"})
    assert r["issues"] == [{"severity": "Error"}]
    assert [n for n, _ in calls] == ["NiagaraToolset_System.GetSystemSummary", "NiagaraToolset_System.GetSystemCompileState",
                                     "NiagaraToolset_System.GetStackIssues"] and calls[0][1]["system"]["refPath"] == "/Game/FX/NS_Fire.NS_Fire"


def test_mcp():
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            m, stream = q["method"], False
            if m != "initialize":
                assert self.headers["Mcp-Session-Id"] == "s1" and self.headers["Mcp-Protocol-Version"] == "2025-06-18"
            if m == "initialize":
                r = {"protocolVersion": "2025-06-18"}
            elif m == "tools/call":
                a = q["params"]["arguments"]
                if a.get("tool_name") == "Bad":
                    r = {"isError": True, "content": [{"type": "text", "text": "no such tool"}]}
                else:
                    stream = True
                    r = {"content": [{"type": "text", "text": json.dumps({"returnValue": a})}, {"type": "image", "data": "aGk="}]}
            else:
                self.send_response(202); self.send_header("Content-Length", "0"); self.end_headers(); return
            b = json.dumps({"jsonrpc": "2.0", "id": q["id"], "result": r}).encode()
            b = b'data: {"jsonrpc":"2.0","method":"notifications/progress"}\n\ndata: ' + b + b"\n\n" if stream else b
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
            self.send_header("Mcp-Session-Id", "s1"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = ue.Mcp("http://127.0.0.1:%d/mcp" % srv.server_port)
    assert c.value("T", "Good", {"a": 1}) == {"toolset_name": "T", "tool_name": "Good", "arguments": {"a": 1}}
    assert len(c.call("T", "Good")[1]) == 1
    try:
        c.call("T", "Bad")
        raise AssertionError("error hidden")
    except ue.Fail as e:
        assert "no such tool" in str(e)
    srv.shutdown()


def test_bridge(tmp):
    """The real bridge.py and the real client, with a fake `unreal` whose editor tick is a thread."""
    (tmp / "P.uproject").write_text("{}")
    ticks, ran, cv = {}, [], {"r.Fog": "1"}

    def console(_, c):
        ran.append(c)
        k, _, v = c.partition(" ")
        if k in cv:
            cv[k] = v
    u = types.SimpleNamespace(
        Paths=types.SimpleNamespace(project_saved_dir=lambda: str(tmp / "Saved"), convert_relative_path_to_full=lambda p: p),
        UnrealEditorSubsystem=0, get_editor_subsystem=lambda _: types.SimpleNamespace(get_editor_world=lambda: "world", get_game_world=lambda: None), log=lambda s: None,
        SystemLibrary=types.SimpleNamespace(execute_console_command=console, get_console_variable_string_value=lambda k: cv.get(k, "")),
        register_slate_post_tick_callback=lambda f: ticks.setdefault(len(ran) + id(f), f) and len(ran) + id(f), unregister_slate_post_tick_callback=lambda h: ticks.pop(h))
    sys.modules["unreal"] = u
    src, code = ROOT / "bridge.py", None
    code = compile(src.read_text("utf-8"), str(src), "exec")
    exec(code, {"__name__": "__main__"})
    exec(code, {"__name__": "__main__"})   # starting twice must leave one bridge
    assert len(ticks) == 1
    on = [True]

    def loop():
        while on[0]:
            for f in list(ticks.values()):
                f(0)
            time.sleep(0.02)
    threading.Thread(target=loop, daemon=True).start()
    time.sleep(0.3)
    assert ue.bridge_alive(tmp) and ue.ask(tmp, "ping", timeout=5) == "pong"
    f = tmp / "a b.py"
    f.write_text("import sys\nprint('hi')\nresult = {'argv': sys.argv[1:], 'f': __file__}\n")
    r = ue.ask(tmp, "py", str(f), ["x", "y"], timeout=5)
    assert r["printed"] == "hi\n" and r["result"]["argv"] == ["x", "y"]
    f.write_text("raise SystemExit('stop')")
    try:
        ue.ask(tmp, "py", str(f), [], timeout=5)
        raise AssertionError("error hidden")
    except ue.Fail as e:
        assert "SystemExit" in str(e)
    ue.ask(tmp, "cvars", {"r.Fog": 4}, timeout=5); ue.ask(tmp, "cvars", {"r.Fog": 8}, timeout=5)
    assert cv["r.Fog"] == "8" and ue.ask(tmp, "restore", timeout=5) == 1 and cv["r.Fog"] == "1"
    ue.ask(tmp, "stop", timeout=5)
    assert not ticks and not ue.bridge_alive(tmp) and not hasattr(builtins, "_autopilot")
    on[0] = False


def test_small_things(tmp):
    snap = 'button "x"\n text "Cmd" [pos=1]\n image [ref=i9]\n textbox [pos=335,1368 size=284,15] [ref=tb4]\n text [ref=x1]\n button "Diagnostics" [ref=b1]'
    assert ue.console_box('textbox "Search" [ref=tb1]\n' + snap) == "tb4"
    for bad in (snap.replace("Cmd", "Python"), "nothing"):
        try:
            ue.console_box(bad)
            raise AssertionError("typed into the wrong box")
        except ue.Fail:
            pass
    p = ue.project_from(os.path.join(str(tmp), "UE", "Bin"), '"x/UnrealEditor.exe" "../../My Game/G.uproject" -log')
    assert p == pathlib.Path(tmp) / "My Game", p
    logs = tmp / "Saved/Logs"
    logs.mkdir(parents=True)
    (tmp / "P.uproject").write_text("{}")
    (logs / "P.log").write_text("LogMovieRenderPipeline: Initializing overall Movie Pipeline\n")
    old = time.time() - 100
    os.utime(logs / "P.log", (old, old))
    (logs / "P_2.log").write_text("LogMovieRenderPipeline: Initializing overall Movie Pipeline\n")
    assert ue.newest_log(tmp).name == "P_2.log" and ue.rendering(tmp)
    with open(logs / "P_2.log", "a") as f:
        f.write("LogMovieRenderPipeline: Movie Pipeline completed. Duration: 1\n")
    assert not ue.rendering(tmp) and ue.find_project(str(tmp)) == tmp


def test_new_things(tmp):
    os.environ["MSYSTEM"] = "MINGW64"
    assert ue.unmangle("C:/Program Files/Git/Game/Test/M_X") == "/Game/Test/M_X" and ue.unmangle("-10") == "-10"
    del os.environ["MSYSTEM"]
    assert ue.unmangle("C:/Program Files/Git/Game/Test/M_X") == "C:/Program Files/Git/Game/Test/M_X"
    snap = 'window "Main"\n panel "Import"\n  button "Import" [ref=b7]\n  textbox "Heightmap File" [ref=tb2]\n panel "Other"\n  text "Imported 3"'
    hits = ue.find_widgets(snap, "import")
    assert hits[1].startswith('button "Import" [ref=b7]') and hits[1].endswith('panel "Import"') and len(hits) == 3, hits
    assert len(ue.find_widgets("\n".join("a%d" % i for i in range(99)), "a", 5)) == 6
    # a fake engine with the two blank templates, then a C++ project made from it
    eng = tmp / "UE/Engine"
    (eng / "Build").mkdir(parents=True)
    (eng / "Build/Build.version").write_text('{"MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 4}')
    t = tmp / "UE/Templates/TP_Blank"
    (t / "Source/TP_Blank").mkdir(parents=True)
    (t / "Config").mkdir()
    (t / "Media").mkdir()
    (t / "TP_Blank.uproject").write_text('{"EngineAssociation": "", "Modules": [{"Name": "TP_Blank"}], "Plugins": []}')
    (t / "Source/TP_BlankEditor.Target.cs").write_text('ExtraModuleNames.Add("TP_Blank");')
    (t / "Source/TP_Blank/TP_Blank.h").write_text("TP_BLANK_API tp_blank")
    (t / "Config/DefaultEngine.ini").write_text("[/Script/Engine.RendererSettings]\nr.ReflectionMethod=0\nr.Other=1\n")
    (t / "Config/TemplateDefs.ini").write_text("x")
    (t / "Media/a.png").write_text("x")
    sys.path.insert(0, str(ROOT / "project"))
    import new_project
    os.environ["UNREAL_ENGINE"] = str(tmp / "UE")
    try:
        assert ue.engine_root() == eng and ue.engine_info(eng)["version"] == "5.8.4"
        d = new_project.main(["Demo", str(tmp / "out"), "--cpp"])
    finally:
        del os.environ["UNREAL_ENGINE"]
    files = sorted(x.relative_to(d).as_posix() for x in d.rglob("*") if x.is_file())
    assert files == ["Config/DefaultEditorPerProjectUserSettings.ini", "Config/DefaultEngine.ini", "Config/DefaultGame.ini", "Demo.uproject",
                     "Source/Demo/Demo.h", "Source/DemoEditor.Target.cs"], files
    up = json.loads((d / "Demo.uproject").read_text())
    assert up["Modules"][0]["Name"] == "Demo" and up["EngineAssociation"] == "5.8"
    assert {"ModelContextProtocol", "AllToolsets", "LiveCodingToolset"} <= {x["Name"] for x in up["Plugins"]}
    assert (d / "Source/Demo/Demo.h").read_text() == "DEMO_API demo"
    ini = (d / "Config/DefaultEngine.ini").read_text()
    assert ini.count("r.ReflectionMethod") == 1 and "r.ReflectionMethod=1" in ini and "r.Other=1" in ini
    for bad in ("Demo", "9lives", "a" * 21):
        try:
            new_project.main([bad, str(tmp / "out")])
            raise AssertionError("made " + bad)
        except ue.Fail:
            pass
    c = ue.build_command(d, eng)
    assert c[1:4] == ["DemoEditor", "Win64" if os.name == "nt" else c[2], "Development"] and c[4].endswith("Demo.uproject"), c



def test_plan(tmp):
    sys.path.insert(0, str(ROOT / "project"))
    import plan
    d = {"mood": "calm", "time": "sunset", "light": "low sun left", "palette": "teal, orange", "camera": "170 cm, 35 mm",
         "story": "left in a hurry", "eye_first": ["hut", "boat"]}
    p = {"title": "Hut", "direction": d, "tasks": [
        {"id": "B1", "kind": "blockout", "what": "hut", "check": "trace"},
        {"id": "F1", "kind": "fab", "what": "boat", "check": "placed"},
        {"id": "C1", "kind": "camera", "what": "camera", "check": "picture", "after": ["B1"]}]}
    f = tmp / "hut.plan.json"
    f.write_text(json.dumps(p))

    def run(*a):
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                plan.main(list(a))
        except SystemExit as e:
            return "EXIT " + str(e.code)
        return out.getvalue()

    assert run("check", str(f)).startswith("ok, 3 tasks")
    page = (tmp / "hut.plan.md").read_text(encoding="utf-8")
    assert "## Waiting on you" in page and "F1 boat" in page and "## Get from Fab" in page and "0 of 3" in page, page
    assert run("next", str(f)).startswith("B1 [blockout]")
    assert "no proof" in run("done", str(f), "B1")
    assert "does not exist" in run("done", str(f), "B1", str(tmp / "missing.png"))
    assert "comes after B1" in run("done", str(f), "C1", "picture")
    (tmp / "b1.png").write_text("x")
    assert run("done", str(f), "B1", str(tmp / "b1.png")).startswith("B1 done")
    assert run("next", str(f)).startswith("ASK THE USER: F1")
    run("block", str(f), "F1", "waiting for the download")
    assert run("next", str(f)).startswith("C1 [camera]") and "skill: unreal-film" in run("next", str(f))
    bad = dict(p, tasks=p["tasks"] + [{"id": "X", "kind": "magic", "what": "x", "check": "", "after": ["Q"]}])
    f.write_text(json.dumps(bad))
    out = run("check", str(f))
    assert "kind must be" in out and "X: no check" in out and "after Q" in out, out


if __name__ == "__main__":
    for path in ROOT.rglob("*.py"):
        compile(path.read_text("utf-8"), str(path), "exec")
    test_recipes()
    test_mcp()
    for t in (test_bridge, test_small_things, test_new_things, test_plan):
        with tempfile.TemporaryDirectory() as d:
            t(pathlib.Path(d).resolve())
    print("all checks passed")
