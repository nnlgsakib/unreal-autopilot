#!/usr/bin/env python3
"""Control a running Unreal Editor from any shell. Python 3.9+, standard library only.

Through MCP (needs only the editor's MCP server):
  status                         is the editor running, is MCP answering, is the bridge on, is a render running
  toolsets                       list every toolset
  describe TOOLSET               tools of one toolset, with their inputs
  call TOOLSET TOOL [JSON]       call one tool; pictures are saved next to --out
  script FILE [JSON]             run a sandbox script (many tool calls in one go); JSON replaces its CONFIG values
  bridge                         start the bridge inside the editor
  ui windows|find|click|type|key|select|hover|drag|shot|wait ...
                                 the editor window itself, like a person with mouse and keyboard (see `ui -h`)

Through the bridge (full Unreal Python, results come back as JSON):
  py FILE [ARGS...]              run a Python file inside the editor
  console "COMMAND"              run a console command
  frame N                        jump the open Level Sequence to frame N, seen through its camera cuts
  shot OUT.png [--size 1920x1080] [--wait 10]   settle, then save a clean picture
  quality on|off                 film quality in the viewport, and back to the values from before
  bridge-stop

Without the editor's help:
  log [REGEX] [-n 20]            newest project log, filtered
  front                          bring the editor window to the front (Windows)
  engine                         engine folder, version, and where its source and tool code are
  build [--config Development]   compile the project's C++ with the editor closed (with it open: Live Coding)
  plugin NAME [--off]            switch a plugin on or off in the .uproject (ask the user first; works after a restart)

The project is found from --project, UNREAL_PROJECT, the current folder, or the running editor.
"""
import argparse
import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

URL = os.environ.get("UNREAL_MCP_URL", "http://127.0.0.1:8000/mcp")
HERE = pathlib.Path(__file__).resolve().parent
SLATE = "SlateInspectorToolset.SlateInspectorToolset"
SANDBOX = "editor_toolset.toolsets.programmatic.ProgrammaticToolset"


class Fail(Exception):
    pass


class Mcp:
    def __init__(self, url=URL, timeout=120):
        self.url, self.timeout, self.headers, self.n = url, timeout, {}, 0
        r = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "unreal-autopilot", "version": "1"}})
        self.headers["Mcp-Protocol-Version"] = r["protocolVersion"]
        self.rpc("notifications/initialized", notify=True)

    def rpc(self, method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.n += 1
            msg["id"] = self.n
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", **self.headers}
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url, json.dumps(msg).encode(), head), timeout=self.timeout) as r:
                self.headers.setdefault("Mcp-Session-Id", r.headers.get("Mcp-Session-Id") or "")
                kind, body = r.headers.get("Content-Type", ""), r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            raise Fail("MCP error %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))
        except TimeoutError:
            raise Fail("No answer in %s s. The editor may be busy, or a pop-up window is waiting for a click." % self.timeout)
        except OSError as e:
            raise Fail("Cannot reach %s (%s). Is Unreal open, and was ModelContextProtocol.StartServer run?" % (self.url, e))
        if notify or not body.strip():
            return None
        replies = [json.loads(body)] if "event-stream" not in kind else \
                  [json.loads(x[5:]) for x in body.splitlines() if x.startswith("data:") and x[5:].strip()]
        for m in replies:
            if m.get("id") == self.n:
                if "error" in m:
                    raise Fail(m["error"].get("message", str(m["error"])))
                return m["result"]
        raise Fail("MCP sent no reply to " + method)

    def tool(self, name, args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        text = "\n".join(c["text"] for c in r.get("content", []) if c.get("type") == "text")
        if r.get("isError"):
            raise Fail(text or "tool failed")
        return text, [c for c in r.get("content", []) if c.get("type") == "image"]

    def call(self, toolset, tool, args=None):
        return self.tool("call_tool", {"toolset_name": toolset, "tool_name": tool, "arguments": args or {}})

    def value(self, toolset, tool, args=None):
        text, _ = self.call(toolset, tool, args)
        try:
            v = json.loads(text)
        except ValueError:
            return text
        return v["returnValue"] if isinstance(v, dict) and "returnValue" in v else v


# ---- project, log, window

def editor_commands():
    """Command lines of running editors, as (program folder, command line)."""
    if os.name == "nt":
        ps = "Get-CimInstance Win32_Process -Filter \"Name like 'UnrealEditor%'\" | Where-Object Name -notlike '*Cmd*' | ForEach-Object { $_.ExecutablePath + '|' + $_.CommandLine }"
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
        return [(os.path.dirname(a), b) for a, _, b in (x.partition("|") for x in out.splitlines()) if b]
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return [(os.path.dirname(x.split(" ")[0]), x) for x in out.splitlines() if "UnrealEditor" in x and ".uproject" in x]


def project_from(folder, command):
    m = re.search(r'"([^"]+\.uproject)"|(\S+\.uproject)', command)
    return pathlib.Path(os.path.normpath(os.path.join(folder, m.group(1) or m.group(2)))).parent if m else None


def find_project(given=None):
    given = given or os.environ.get("UNREAL_PROJECT")
    if given:
        p = pathlib.Path(given).resolve()
        p = p.parent if p.suffix == ".uproject" else p
        if not list(p.glob("*.uproject")):
            raise Fail("No .uproject in %s" % p)
        return p
    for p in [pathlib.Path.cwd(), *pathlib.Path.cwd().parents]:
        if list(p.glob("*.uproject")):
            return p
    found = {x for x in (project_from(*e) for e in editor_commands()) if x}
    if len(found) == 1:
        return found.pop()
    raise Fail("Found %d open projects. Pass --project <folder>." % len(found))


def newest_log(project):
    # After a restart Unreal may write to <name>_2.log, so never trust the plain name.
    logs = [p for p in (project / "Saved/Logs").glob("*.log") if "-backup-" not in p.name]
    if not logs:
        raise Fail("No log in %s" % (project / "Saved/Logs"))
    return max(logs, key=lambda p: p.stat().st_mtime)


def read_log(project, pattern="", n=20):
    path = newest_log(project)
    lines = path.read_text("utf-8", "replace").splitlines()
    return path, [x for x in lines if re.search(pattern, x)][-n:]


def rendering(project):
    """True while Movie Render Queue is working, judged from the log."""
    _, lines = read_log(project, "LogMovieRenderPipeline", 100000)
    start = max((i for i, x in enumerate(lines) if "Initializ" in x), default=-1)
    end = max((i for i, x in enumerate(lines) if re.search("Movie Pipeline completed|has shut down|full shutdown", x)), default=-1)
    return start > end


FRONT = r"""Add-Type @'
using System; using System.Runtime.InteropServices;
public class F { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }
'@
$h=(Get-Process UnrealEditor | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1).MainWindowHandle
[F]::keybd_event(0x12,0,0,[UIntPtr]::Zero); [void][F]::SetForegroundWindow($h); [F]::keybd_event(0x12,0,2,[UIntPtr]::Zero)
Start-Sleep -Milliseconds 400; if ([F]::GetForegroundWindow() -eq $h) { 'ok' }"""


def front():
    if os.name != "nt":
        raise Fail("Only written for Windows. Click the Unreal window instead.")
    for _ in range(4):
        if "ok" in subprocess.run(["powershell", "-NoProfile", "-Command", FRONT], capture_output=True, text=True).stdout:
            return
    raise Fail("Windows refused. Click the Unreal window instead.")


# ---- engine

def engines():
    """Registered engines as {EngineAssociation: Engine folder}. Windows: registry and Epic launcher list."""
    found = {}
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Epic Games\Unreal Engine\Builds") as k:
                for i in range(winreg.QueryInfoKey(k)[1]):
                    name, value, _ = winreg.EnumValue(k, i)
                    found[name] = pathlib.Path(value) / "Engine"
        except OSError:
            pass
        dat = pathlib.Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Epic/UnrealEngineLauncher/LauncherInstalled.dat"
        if dat.exists():
            for x in json.loads(dat.read_text("utf-8")).get("InstallationList", []):
                if x.get("AppName", "").startswith("UE_"):
                    found[x["AppName"][3:]] = pathlib.Path(x["InstallLocation"]) / "Engine"
    return {k: v for k, v in found.items() if (v / "Build/Build.version").exists()}


def engine_root(project=None):
    """The Engine folder: UNREAL_ENGINE, else the running editor, else the project's EngineAssociation."""
    if os.environ.get("UNREAL_ENGINE"):
        e = pathlib.Path(os.environ["UNREAL_ENGINE"])
        return e / "Engine" if (e / "Engine/Build/Build.version").exists() else e
    for folder, _ in editor_commands():
        for p in pathlib.Path(folder).parents:
            if (p / "Build/Build.version").exists():
                return p
    if project:
        want = json.loads(next(project.glob("*.uproject")).read_text("utf-8-sig")).get("EngineAssociation", "")
        e = engines().get(want)
        if e:
            return e
        raise Fail("Engine %r of this project is not registered here. Set UNREAL_ENGINE to its folder." % want)
    if len(engines()) == 1:
        return next(iter(engines().values()))
    raise Fail("No editor running and no project given. Set UNREAL_ENGINE to the engine folder.")


def engine_info(e):
    v = json.loads((e / "Build/Build.version").read_text("utf-8"))
    return {"engine": str(e), "version": "%(MajorVersion)d.%(MinorVersion)d.%(PatchVersion)d" % v,
            "engine_source": str(e / "Source") if (e / "Source/Runtime").is_dir() else "not installed",
            "plugins": str(e / "Plugins"), "mcp_tool_code": str(e / "Plugins/Experimental/Toolsets"),
            "templates": str(e.parent / "Templates"),
            "symbols": "installed" if any((e / "Binaries/Win64").glob("UnrealEditor-Core.pdb")) else "not installed (call stacks show UnknownFunction)"}


def build_command(project, engine, config="Development"):
    targets = sorted((project / "Source").glob("*Editor.Target.cs"))
    if not targets:
        raise Fail("No Source/*Editor.Target.cs: this is a Blueprint-only project. See references/cpp.md to add C++.")
    target = targets[0].name[:-len(".Target.cs")]
    uproject = next(project.glob("*.uproject"))
    if os.name == "nt":
        return [str(engine / "Build/BatchFiles/Build.bat"), target, "Win64", config, "-Project=%s" % uproject, "-WaitMutex", "-FromMsBuild"]
    plat = "Mac" if sys.platform == "darwin" else "Linux"
    return [str(engine / "Build/BatchFiles" / plat / "Build.sh"), target, plat, config, "-Project=%s" % uproject, "-WaitMutex"]


def unmangle(x):
    """Git Bash turns /Game/X into C:/Program Files/Git/Game/X before Python sees it. Turn it back."""
    m = re.match(r"[A-Za-z]:[\\/].*?[\\/]((Game|Engine|Script)[\\/].*)", x)
    return "/" + m.group(1).replace("\\", "/") if os.environ.get("MSYSTEM") and m and not os.path.exists(x) else x


# ---- the editor window (Slate)

def find_widgets(snapshot, text, limit=40):
    """Lines of a Slate snapshot that contain text, each with its parent line, so the ref can be picked."""
    lines, out = snapshot.splitlines(), []
    for i, line in enumerate(lines):
        if text.lower() in line.lower():
            depth = len(line) - len(line.lstrip())
            parent = next((lines[j].strip() for j in range(i - 1, -1, -1) if len(lines[j]) - len(lines[j].lstrip()) < depth), "")
            out.append("%s   <in> %s" % (line.strip(), parent[:120]))
    return out[:limit] + (["... %d more, narrow it with a root ref" % (len(out) - limit)] if len(out) > limit else [])


UI_HELP = {"windows": "[select N | close N] (find, shot and wait read the front window)", "find": "TEXT [ROOT_REF] [--source] [--depth 60]", "click": "REF [--double] [--button right]",
           "type": "REF TEXT [--submit]", "key": "KEY, like Enter or Ctrl+S", "select": "COMBOBOX_REF OPTION_TEXT", "hover": "REF",
           "drag": "FROM_REF TO_REF", "shot": "[REF] [--out file.png]", "wait": "TEXT [--gone] (polls up to --timeout seconds)"}
UI_NEEDS = {"find": 1, "click": 1, "type": 2, "key": 1, "select": 2, "hover": 1, "drag": 2, "wait": 1}


def ui(mcp, a):
    S = lambda tool, args: mcp.value(SLATE, tool, args)
    x = a.args
    if a.action == "windows":
        return S("Windows", {"action": x[0], "index": int(x[1])} if len(x) == 2 else {"action": "list"})
    if a.action == "find":   # find TEXT [ROOT_REF]; --source adds the C++ file and line that made each widget
        snap = S("Snapshot", {"ref": x[1] if len(x) > 1 else "", "maxDepth": a.depth, "bIncludeSourceLocations": a.source})
        return find_widgets(snap if isinstance(snap, str) else json.dumps(snap, indent=1), x[0]) or "nothing with %r" % x[0]
    if a.action == "click":
        return S("Click", {"ref": x[0], "button": a.button, "doubleClick": a.double})
    if a.action == "type":
        return S("Type", {"ref": x[0], "text": x[1], "submit": a.submit})
    if a.action == "key":
        return S("PressKey", {"key": x[0]})
    if a.action == "select":
        return S("SelectOption", {"ref": x[0], "value": x[1]})
    if a.action == "hover":
        return S("Hover", {"ref": x[0]})
    if a.action == "drag":
        return S("Drag", {"startRef": x[0], "endRef": x[1]})
    if a.action == "shot":   # shot [REF]: the active window, or one widget
        v = S("Screenshot", {"ref": x[0] if x else ""})   # the picture comes back as the return value, not as MCP image content
        if not isinstance(v, dict) or not v.get("data"):
            raise Fail("No picture came back")
        pathlib.Path(a.out).write_bytes(base64.b64decode(v["data"]))
        return "saved %s" % pathlib.Path(a.out).resolve()
    if a.action == "wait":   # wait TEXT: until it shows up (or with --gone, until it is gone)
        end = time.time() + a.timeout
        while time.time() < end:
            snap = S("Snapshot", {"ref": "", "maxDepth": a.depth})
            seen = x[0].lower() in (snap if isinstance(snap, str) else json.dumps(snap)).lower()
            if seen != a.gone:
                return "gone" if a.gone else "there"
            time.sleep(1)
        raise Fail("Still %s after %d s" % ("there" if a.gone else "missing", a.timeout))


# ---- bridge

def bridge_alive(project):
    try:
        return time.time() - (project / "Saved/Autopilot/alive").stat().st_mtime < 15
    except OSError:
        return False


def ask(project, do, *args, timeout=600):
    d = project / "Saved/Autopilot"
    if not bridge_alive(project):
        raise Fail("The bridge is not running. Start it: python ue.py bridge")
    key = "%d-%s.json" % (time.time_ns(), uuid.uuid4().hex[:6])
    tmp = d / ("tmp-" + key)
    tmp.write_text(json.dumps({"do": do, "args": args}), "utf-8")
    os.replace(tmp, d / ("req-" + key))
    res, end = d / ("res-" + key), time.time() + timeout
    while not res.exists():
        if time.time() > end:
            raise Fail("No answer after %d s. Check the log and look for a pop-up window in Unreal." % timeout)
        time.sleep(0.1)
    r = json.loads(res.read_text("utf-8"))
    res.unlink()
    if not r["ok"]:
        raise Fail(r["error"])
    return r["value"]


def console_box(snapshot):
    """The ref of the console text box in a Slate snapshot. Refs change at every editor start."""
    m = re.search(r'text "(Cmd|Python[^"]*)"(?:(?!\n\s*button "Diagnostics").)*?\n\s*textbox[^\n]*\[ref=(\w+)\]', snapshot, re.S)
    if not m:
        raise Fail("Console box not found. Run this in the Unreal console: py \"%s\"" % (HERE / "bridge.py").as_posix())
    if m.group(1) != "Cmd":
        raise Fail("The console box is in Python mode. Switch it to Cmd at the bottom of the Unreal window.")
    return m.group(2)


def start_bridge(project, mcp):
    if rendering(project):
        raise Fail("A render is running. Wait until it ends.")
    box = console_box(mcp.value(SLATE, "Snapshot", {"ref": "", "maxDepth": 60}))
    mcp.call(SLATE, "Click", {"ref": box})
    mcp.call(SLATE, "Type", {"ref": box, "text": 'py "%s"' % (HERE / "bridge.py").as_posix(), "submit": True})
    end = time.time() + 30
    while time.time() < end:
        if bridge_alive(project):
            return
        time.sleep(0.5)
    raise Fail("The bridge did not start. See: python ue.py log \"LogPython|AUTOPILOT\"")


# ---- command line

def show(v):
    print(v if isinstance(v, str) else json.dumps(v, indent=1, ensure_ascii=False))


def with_config(source, text):
    """Replace keys of the CONFIG dictionary at the top of a sandbox script."""
    if not text:
        return source
    if "\ndef run(" not in source or "CONFIG" not in source:
        raise Fail("This script has no CONFIG to change")
    return source.replace("\ndef run(", "\nCONFIG.update(json.loads(%r))\n\n\ndef run(" % json.dumps(json.loads(text)), 1)


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="folder with the .uproject")
    ap.add_argument("--timeout", type=int, default=600)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def cmd(name, *args):
        p = sub.add_parser(name)
        for a in args:
            p.add_argument(a[0], **(a[1] if len(a) > 1 else {}))
    opt = {"nargs": "?"}
    for n in ("status", "toolsets", "bridge", "bridge-stop", "front", "engine"):
        cmd(n)
    cmd("build", ("--config", {"default": "Development"}))
    cmd("plugin", ("name",), ("--off", {"action": "store_true"}))
    cmd("ui", ("action", {"choices": ["windows", "find", "click", "type", "key", "select", "hover", "drag", "shot", "wait"]}),
        ("args", {"nargs": "*"}), ("--depth", {"type": int, "default": 60}), ("--source", {"action": "store_true"}),
        ("--button", {"default": "left"}), ("--double", {"action": "store_true"}), ("--submit", {"action": "store_true"}),
        ("--gone", {"action": "store_true"}), ("--out", {"default": "window.png"}), ("--timeout", {"type": int, "default": 30}))
    cmd("describe", ("toolset",))
    cmd("call", ("toolset",), ("tool",), ("json", opt), ("--out", {"default": "capture.png"}))
    cmd("script", ("file",), ("json", opt))
    cmd("py", ("file",), ("args", {"nargs": argparse.REMAINDER}))
    cmd("console", ("command",))
    cmd("frame", ("n", {"type": int}))
    cmd("shot", ("out",), ("--size", {"default": "1920x1080"}), ("--wait", {"type": float, "default": 10}))
    cmd("quality", ("state", {"choices": ["on", "off"]}))
    cmd("log", ("pattern", {"nargs": "?", "default": ""}), ("-n", {"type": int, "default": 20}))
    a = ap.parse_args(argv)
    proj = lambda: find_project(a.project)
    if a.cmd == "status":
        r = {"editors_running": len(editor_commands())}
        try:
            r["level"] = Mcp(timeout=20).value("editor_toolset.toolsets.scene.SceneTools", "get_current_level")   # empty during a render
            r["mcp"] = "answering"
        except Fail as e:
            r["mcp"] = "NOT ANSWERING: %s" % e
        try:
            p = proj()
            r.update(project=str(p), log=newest_log(p).name, bridge=bridge_alive(p), rendering=rendering(p))
        except Fail as e:
            r["project"] = str(e)
        show(r)
    elif a.cmd == "toolsets":
        show(Mcp().tool("list_toolsets", {})[0])
    elif a.cmd == "describe":
        show(Mcp().tool("describe_toolset", {"toolset_name": a.toolset})[0])
    elif a.cmd == "call":
        text, pics = Mcp(timeout=a.timeout).call(a.toolset, a.tool, json.loads(a.json or "{}"))
        if text:
            show(text)
        for i, c in enumerate(pics):
            out = pathlib.Path(a.out) if i == 0 else pathlib.Path(a.out).with_stem("%s_%d" % (pathlib.Path(a.out).stem, i))
            out.write_bytes(base64.b64decode(c["data"]))
            print("saved", out.resolve())
    elif a.cmd == "script":
        f = pathlib.Path(a.file)
        f = f if f.exists() else pathlib.Path(__file__).parent / "sandbox" / f.name   # bare names: the plugin's own scripts
        src = with_config(f.read_text("utf-8"), a.json)
        v = Mcp(timeout=a.timeout).value(SANDBOX, "execute_tool_script", {"script": src})
        try:
            v = json.loads(v) if isinstance(v, str) else v
        except ValueError:
            pass
        show(v)
    elif a.cmd == "bridge":
        p = proj()
        start_bridge(p, Mcp())
        print("bridge running in", p)
    elif a.cmd == "bridge-stop":
        ask(proj(), "stop")
    elif a.cmd == "py":
        # Unreal has another working folder, so files named on the command line must get their full path.
        rest = [pathlib.Path(x).resolve().as_posix() if os.path.isfile(x) else unmangle(x) for x in a.args]
        v = ask(proj(), "py", pathlib.Path(a.file).resolve().as_posix(), rest, timeout=a.timeout)
        if v["printed"]:
            print(v["printed"], end="")
        if v["result"] is not None:
            show(v["result"])
    elif a.cmd == "console":
        ask(proj(), "console", a.command, timeout=a.timeout)
    elif a.cmd == "frame":
        print("at frame", ask(proj(), "frame", a.n))
    elif a.cmd == "shot":
        w, h = map(int, a.size.lower().split("x"))
        out, p = pathlib.Path(a.out).resolve(), proj()
        out.parent.mkdir(parents=True, exist_ok=True)
        time.sleep(a.wait)
        ask(p, "shot", out.as_posix(), w, h)
        end = time.time() + 60
        while not (out.exists() and out.stat().st_size and time.time() - out.stat().st_mtime > 0.5):
            if time.time() > end:
                raise Fail("No picture. Unreal stops drawing in the background: run `ue.py front` first.")
            time.sleep(0.2)
        print("saved", out)
    elif a.cmd == "quality":
        if a.state == "on":
            scope = {}
            exec((HERE / "film/film_quality.py").read_text("utf-8"), scope)
            print("set", ask(proj(), "cvars", scope["CINE"]), "values")
        else:
            print("restored", ask(proj(), "restore"), "values")
    elif a.cmd == "log":
        path, lines = read_log(proj(), a.pattern, a.n)
        print("==", path)
        print("\n".join(x[:400] for x in lines))
    elif a.cmd == "front":
        front()
    elif a.cmd == "plugin":   # PluginToolset.SetPluginEnabled only changes memory and never writes the .uproject (5.8.4)
        f = next(proj().glob("*.uproject"))
        d = json.loads(f.read_text("utf-8"))
        d["Plugins"] = [x for x in d.get("Plugins", []) if x["Name"] != a.name] + [{"Name": a.name, "Enabled": not a.off}]
        f.write_text(json.dumps(d, indent="\t") + "\n", "utf-8")
        print("%s %s in %s. Restart the editor to load it." % (a.name, "off" if a.off else "on", f))
    elif a.cmd == "engine":
        try:
            p = proj()
        except Fail:
            p = None
        show(engine_info(engine_root(p)))
    elif a.cmd == "build":
        p = proj()
        open_ = [project_from(*e) for e in editor_commands()]
        if p in open_:
            raise Fail("The editor has this project open. Use Live Coding: ue.py call LiveCodingToolset.LiveCodingToolset CompileLiveCoding, "
                       "or ask the user to close the editor for a full build.")
        if open_:   # Live Coding in any open editor holds a lock that stops every build ("Unable to build while Live Coding is active")
            raise Fail("Another Unreal editor is open, and its Live Coding blocks all builds. Ask the user to save and close it first.")
        c = build_command(p, engine_root(p), a.config)
        netfx = pathlib.Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Windows Kits/NETFXSDK"
        if os.name == "nt" and not netfx.is_dir():
            print("WARNING: no .NET Framework SDK. Builds stop with 'Could not find NetFxSDK install dir'. "
                  "Fix: Visual Studio Installer, Modify, .NET desktop development, .NET Framework 4.8.1 development tools.", flush=True)
        print(" ".join('"%s"' % x if " " in x else x for x in c), flush=True)
        r = subprocess.run(c)
        if r.returncode:
            raise Fail("Build failed (exit %d). The first 'error' line above is the one to fix." % r.returncode)
    elif a.cmd == "ui":
        if len(a.args) < UI_NEEDS.get(a.action, 0):
            raise Fail("ui %s needs %d value(s): %s" % (a.action, UI_NEEDS[a.action], UI_HELP[a.action]))
        show(ui(Mcp(timeout=a.timeout), a))


if __name__ == "__main__":
    try:
        main()
    except Fail as e:
        sys.exit("ERROR: %s" % e)
