"""Make a new, empty Unreal project from the engine's Blank template, ready for Claude: MCP and all toolsets switched on.

python new_project.py NAME PARENT_FOLDER [--cpp] [--engine ENGINE_FOLDER]

--cpp    a C++ project (template TP_Blank) with one game module; otherwise Blueprint only (TP_BlankBP).
It copies the template the way the New Project window does: same renames, same render defaults
(Lumen, virtual shadow maps, DX12, ray tracing, Substrate), a new ProjectID. Other templates
(Third Person, ...) need shared content packs: make those in Unreal's New Project window instead.
It never overwrites: the project folder must not exist yet.
"""
import argparse
import json
import pathlib
import re
import shutil
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ue  # noqa: E402

TEXT = {".cpp", ".h", ".ini", ".cs"}
SKIP = {"Media", "Binaries", "Build", "Intermediate", "Saved", "DerivedDataCache"}
RENDER = {   # GameProjectUtils.cpp, UE 5.8: what the New Project window writes
    "r.AllowStaticLighting": "0", "r.GenerateMeshDistanceFields": "True", "r.DynamicGlobalIlluminationMethod": "1",
    "r.ReflectionMethod": "1", "r.Shadow.Virtual.Enable": "1",
    "r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange": "True",
    "r.DefaultFeature.LocalExposure.HighlightContrastScale": "0.8", "r.DefaultFeature.LocalExposure.ShadowContrastScale": "0.8",
    "r.SkinCache.CompileShaders": "True", "r.RayTracing": "True", "r.RayTracing.RayTracingProxies.ProjectEnabled": "True",
    "r.Substrate": "True", "r.Substrate.ProjectGBufferFormat": "0",
}
MCP_INI = """[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]
bAutoStartServer=True
ServerPortNumber=8000
ServerUrlPath=/mcp
"""


def set_ini(path, section, values):
    """Put key=value lines into one section, replacing the same keys anywhere in the file."""
    text = path.read_text("utf-8-sig") if path.exists() else ""
    lines = [x for x in text.splitlines() if x.split("=", 1)[0].strip() not in values]
    new = ["%s=%s" % kv for kv in values.items()]
    head = "[%s]" % section
    if head in lines:
        i = lines.index(head) + 1
        lines[i:i] = new
    else:
        lines += ["", head] + new
    path.write_text("\n".join(lines).strip("\n") + "\n", "utf-8")


def association(engine):
    """The EngineAssociation value Unreal uses for this engine folder: the name it is registered under."""
    for name, folder in ue.engines().items():
        if folder.resolve() == engine.resolve():
            return name
    v = json.loads((engine / "Build/Build.version").read_text("utf-8"))
    return "%d.%d" % (v["MajorVersion"], v["MinorVersion"])


def make(name, parent, cpp, engine):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,19}", name):
        raise ue.Fail("Name: a letter first, then letters, digits or _, at most 20 characters")
    template = "TP_Blank" if cpp else "TP_BlankBP"
    src, dest = engine.parent / "Templates" / template, pathlib.Path(parent).resolve() / name
    if not src.is_dir():
        raise ue.Fail("No template at %s" % src)
    if dest.exists():
        raise ue.Fail("%s already exists. Pick another name or folder." % dest)
    swaps = [(template.upper(), name.upper()), (template.lower(), name.lower()), (template, name)]
    for f in sorted(src.rglob("*")):
        rel = f.relative_to(src)
        if f.is_dir() or rel.parts[0] in SKIP or rel.as_posix() in ("Config/TemplateDefs.ini", template + ".uproject"):
            continue
        out = dest / rel.as_posix().replace(template, name)
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix.lower() in TEXT:
            s = f.read_text("utf-8-sig")
            for a, b in swaps:
                s = s.replace(a, b)
            out.write_text(s, "utf-8")
        else:
            shutil.copy2(f, out)
    p = json.loads((src / (template + ".uproject")).read_text("utf-8-sig"))
    p["EngineAssociation"] = association(engine)
    for m in p.get("Modules", []):
        m["Name"] = m["Name"].replace(template, name)
    have = {x["Name"] for x in p.setdefault("Plugins", [])}
    for plugin in ["ModelContextProtocol", "AllToolsets"] + (["LiveCodingToolset"] if cpp else []):
        if plugin not in have:
            p["Plugins"].append({"Name": plugin, "Enabled": True})
    (dest / (name + ".uproject")).write_text(json.dumps(p, indent="\t") + "\n", "utf-8")
    cfg = dest / "Config"
    set_ini(cfg / "DefaultEngine.ini", "/Script/Engine.RendererSettings", RENDER)
    set_ini(cfg / "DefaultEngine.ini", "/Script/WindowsTargetPlatform.WindowsTargetSettings", {"DefaultGraphicsRHI": "DefaultGraphicsRHI_DX12"})
    set_ini(cfg / "DefaultGame.ini", "/Script/EngineSettings.GeneralProjectSettings", {"ProjectID": uuid.uuid4().hex.upper()})
    (cfg / "DefaultEditorPerProjectUserSettings.ini").write_text(MCP_INI, "utf-8")
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("parent")
    ap.add_argument("--cpp", action="store_true")
    ap.add_argument("--engine")
    a = ap.parse_args(argv)
    engine = pathlib.Path(a.engine).resolve() if a.engine else ue.engine_root()
    engine = engine / "Engine" if (engine / "Engine/Build/Build.version").exists() else engine
    dest = make(a.name, a.parent, a.cpp, engine)
    print("made", dest / (a.name + ".uproject"))
    if a.cpp:
        print("next: python ue.py --project \"%s\" build   (compiles the editor module; then open the .uproject)" % dest)
    return dest


if __name__ == "__main__":
    try:
        main()
    except ue.Fail as e:
        sys.exit("ERROR: %s" % e)
